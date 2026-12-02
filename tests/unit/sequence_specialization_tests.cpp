// Focused public-API regression for compact tips and exact zero-rate kernels.
// Independent scaled pruning supplies scores and finite-difference derivatives.
#include "aioi/search.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>

namespace {
std::size_t checks=0;
void expect(bool value,const char* reason) {
    ++checks;
    if(!value) throw std::runtime_error(reason);
}
void close(double actual,double expected,double tolerance,const char* reason) {
    expect(std::isfinite(actual)&&std::isfinite(expected),"Nonfinite score or derivative");
    expect(std::abs(actual-expected)<=tolerance,reason);
}
aioi::NodeId tip(const aioi::Tree& tree,const std::string& label) {
    for(auto id:aioi::postorder(tree)) if(tree.nodes[id].leaf()&&tree.nodes[id].label==label) return id;
    throw std::runtime_error("Missing regression tip");
}
double reference(const aioi::Tree& tree,const aioi::Patterns& patterns,const aioi::Substitution& substitution) {
    const auto score=aioi::reference_sequence_log_likelihood(tree,patterns,substitution);
    expect(std::isfinite(score),"Independent scaled pruning is nonfinite");
    return score;
}
void binary_state(aioi::SequenceLikelihood& cached,aioi::SequenceLikelihood& uncached,
                  const aioi::Tree& tree,const aioi::Patterns& patterns,
                  const aioi::Substitution& substitution,bool derivatives) {
    const auto expected=reference(tree,patterns,substitution);
    close(cached.evaluate(tree),expected,1e-8,"Cached BEAGLE differs from scaled pruning");
    close(uncached.evaluate(tree),expected,1e-8,"Uncached BEAGLE differs from scaled pruning");
    const auto edge=tip(tree,"a");
    const auto prepared=cached.edge_likelihood(tree,edge);
    const auto full=uncached.edge_likelihood(tree,edge);
    for(double length:{0.,std::numeric_limits<double>::denorm_min(),1e-12,.17}) {
        auto changed=tree;changed.nodes[edge].length=length;
        const auto score=reference(changed,patterns,substitution);
        close(prepared.evaluate(length),score,1e-8,"Cached native edge differs from scaled pruning");
        close(full.evaluate(length),score,1e-8,"Uncached native edge differs from scaled pruning");
    }
    if(derivatives) {
        constexpr double length=.17,h=1e-4;
        auto changed=tree;
        const auto score=[&](double x) {changed.nodes[edge].length=x;return reference(changed,patterns,substitution);};
        const double low=score(length-h),center=score(length),high=score(length+h);
        const auto values=prepared.derivatives(length);
        close(values[0],center,1e-8,"Derivative score differs from scaled pruning");
        close(values[1],(high-low)/(2*h),1e-4,"Gradient differs from independent finite difference");
        close(values[2],(high-2*center+low)/(h*h),2e-3,"Hessian differs from independent finite difference");
    }
}
void run(bool aa) {
    const auto datatype=aa?aioi::Datatype::aa:aioi::Datatype::dna;
    const std::string symbols=aa?"ARNDBZJX?-":"ACGTRN?-";
    const auto singleton=aioi::parse_fasta(">a\n"+symbols+"\n",aa?"aa":"dna");
    const auto alignment=aioi::parse_fasta(aa?
        ">a\nARNDBZJX?-\n>b\nVRNDDQILMV\n>c\nARNDNEIX?-\n>d\nVRNDQELKIV\n":
        ">a\nACGTRN?-\n>b\nACGTACGT\n>c\nTCGTNN?-\n>d\nACGTTGCA\n",aa?"aa":"dna");
    aioi::SubstitutionParameters parameters;
    parameters.frequencies={.17,.23,.29,.31};parameters.gamma_shape=.63;parameters.invariant_fraction=.27;
    const auto model=aioi::parse_model(aa?"LG+G4+I":"GTR+G4+I",datatype);
    const auto original=aioi::make_substitution(model,datatype,parameters);
    expect(original.rates.front()==0&&original.weights.front()>0,"Missing invariant regression category");

    // A single tip must retain its complete ambiguity mask in root integration.
    const auto single_tree=aioi::parse_newick("a;",false);
    const auto single_patterns=aioi::compress_patterns(singleton);
    aioi::SequenceLikelihood single(singleton,original);
    close(single.evaluate(single_tree),reference(single_tree,single_patterns,original),1e-8,"Singleton ambiguity integration");
    single.release_workspace();
    close(single.evaluate(single_tree),reference(single_tree,single_patterns,original),1e-8,"Singleton recreation");
    // Exact singleton tips used to enter the compact path, which cannot serve
    // BEAGLE's root partial integration. Exercise this separately from ambiguity.
    const auto exact_singleton=aioi::parse_fasta(aa?">a\nARNDCQEG\n":">a\nACGT\n",aa?"aa":"dna");
    const auto exact_patterns=aioi::compress_patterns(exact_singleton);
    aioi::SequenceLikelihood exact_single(exact_singleton,original);
    close(exact_single.evaluate(single_tree),reference(single_tree,exact_patterns,original),1e-8,"Exact singleton root");
    exact_single.release_workspace();
    close(exact_single.evaluate(single_tree),reference(single_tree,exact_patterns,original),1e-8,"Exact singleton recreation");

    const auto patterns=aioi::compress_patterns(alignment);
    const auto tree=aioi::parse_newick("((a:0,b:0.23):0.13,(c:1e-12,d:0.29):0.17);",false);
    aioi::SequenceLikelihood cached(alignment,original),uncached(alignment,original,false);
    binary_state(cached,uncached,tree,patterns,original,true);
    auto swapped=tree;std::swap(swapped.nodes[swapped.root].children[0],swapped.nodes[swapped.root].children[1]);
    binary_state(cached,uncached,swapped,patterns,original,false);
    const auto neighbors=aioi::nni_neighbors(tree);
    expect(!neighbors.empty(),"Missing NNI regression candidate");
    binary_state(cached,uncached,neighbors.front(),patterns,original,false);
    binary_state(cached,uncached,tree,patterns,original,false);

    // Same-width model changes must invalidate numeric caches; category-count
    // changes remain an explicitly unsupported public API operation.
    parameters.frequencies={.31,.29,.23,.17};parameters.kappa=3.7;
    parameters.gamma_shape=1.7;parameters.invariant_fraction=0;
    const auto replacement=aioi::make_substitution(
        aioi::parse_model(aa?"WAG+G4+I":"HKY+G4+I",datatype),datatype,parameters);
    const auto wrong_categories=aioi::make_substitution(
        aioi::parse_model(aa?"WAG+G8+I":"HKY+G8+I",datatype),datatype,parameters);
    bool rejected=false;
    try {cached.set_substitution(wrong_categories);}
    catch(const aioi::Error& error) {rejected=error.code()==aioi::ExitCode::unsupported;}
    expect(rejected,"Category-count change must stay explicitly unsupported");
    binary_state(cached,uncached,tree,patterns,original,false);
    cached.set_substitution(replacement);uncached.set_substitution(replacement);single.set_substitution(replacement);
    close(single.evaluate(single_tree),reference(single_tree,single_patterns,replacement),1e-8,"Singleton model invalidation");
    binary_state(cached,uncached,tree,patterns,replacement,true);
    cached.release_workspace();uncached.release_workspace();
    binary_state(cached,uncached,tree,patterns,replacement,false);
    cached.set_substitution(original);uncached.set_substitution(original);
    binary_state(cached,uncached,tree,patterns,original,false);

    if(aa) {
        const auto lg=aioi::make_substitution(aioi::parse_model("LG+R4",datatype),datatype);
        const auto wag=aioi::make_substitution(aioi::parse_model("WAG+R4",datatype),datatype);
        auto flipped=lg;
        // An eigenvector's sign is arbitrary. Reusing the old transpose
        // after this change would flip just one factor of its outer product.
        for(std::size_t state=0;state<lg.states;++state)
            flipped.eigenvectors[state*lg.states+1]*=-1;
        aioi::SequenceLikelihood fitted(alignment,lg),fresh(alignment,lg,false);
        for(const auto* basis:std::array<const aioi::Substitution*,4>{&lg,&flipped,&wag,&lg}) {
            fitted.set_substitution(*basis);fresh.set_substitution(*basis);
            binary_state(fitted,fresh,tree,patterns,*basis,false);
        }
    }

    // Exact zero-rate categories give a length-independent, finite likelihood
    // when every tip has the same singleton/ambiguity/missing observations.
    std::string identical;
    for(char label:{'a','b','c','d'}) {identical+='>';identical+=label;identical+='\n';identical+=symbols;identical+='\n';}
    const auto identity_alignment=aioi::parse_fasta(identical,aa?"aa":"dna");
    const auto identity_patterns=aioi::compress_patterns(identity_alignment);
    auto identity=original;std::fill(identity.rates.begin(),identity.rates.end(),0.);
    aioi::SequenceLikelihood zero(identity_alignment,identity),zero_full(identity_alignment,identity,false);
    binary_state(zero,zero_full,tree,identity_patterns,identity,false);
    const auto profile=zero.edge_likelihood(tree,tip(tree,"a"));
    for(double length:{0.,1e-12,.17}) {
        const auto values=profile.derivatives(length);
        close(values[0],reference(tree,identity_patterns,identity),1e-8,"Zero-rate derivative score");
        close(values[1],0,0,"Zero-rate gradient must be exactly zero");
        close(values[2],0,0,"Zero-rate Hessian must be exactly zero");
    }
}
}
int main() {
    try {run(false);run(true);std::cout<<checks<<" compact-tip/zero-rate lifecycle checks passed\n";}
    catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 1;}
}
