// Development-only probe for proposal P01. No product source is included/copied.
// Uses the exact seeded 16-taxon/32-site masks from sequence_branch_tests.cpp.
// Both local fits use the same EdgeLikelihood + maximize_bounded schedule;
// only the selected branch set differs. This does NOT reproduce search_joint's
// Newton schedule or establish RF/general inference improvement.
#include "aioi/search.hpp"
#include "aioi/optimize.hpp"
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <random>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
constexpr std::uint64_t seed=2026101612ULL;
constexpr double check_tolerance=1e-7;
std::string shape(unsigned a,unsigned b,bool ladder) {
    if(b-a==1) return "g"+std::to_string(a);
    const auto m=ladder?b-1:(a+b)/2;
    return "("+shape(a,m,ladder)+","+shape(m,b,ladder)+")";
}
void require(bool condition,const char* message) {
    if(!condition) throw std::runtime_error(message);
}
struct Fit {
    aioi::Tree tree;
    double score=0,reference_error=0,profile_error=0;
    std::size_t trials=0,branch_updates=0,full_evaluations=0;
};
Fit fit(aioi::Tree tree,const std::vector<aioi::NodeId>& ids,unsigned passes,
        const aioi::Alignment& alignment,const aioi::Patterns& patterns,
        const aioi::Substitution& substitution) {
    Fit result;result.tree=std::move(tree);
    aioi::SequenceLikelihood sequence(alignment,substitution);
    result.score=sequence.evaluate(result.tree);++result.full_evaluations;
    auto check=[&] {
        const double reference=aioi::reference_sequence_log_likelihood(result.tree,patterns,substitution);
        require(std::isfinite(reference)&&std::isfinite(result.score),"Nonfinite verified full likelihood");
        const double error=std::abs(reference-result.score);
        result.reference_error=std::max(result.reference_error,error);
        require(error<check_tolerance,"Full likelihood disagrees with independent pruning");
    };
    check();
    aioi::EdgeLikelihood profile;
    // Fixed pass count for both conditions: no data-dependent stopping rule.
    for(unsigned pass=0;pass<passes;++pass) for(const auto id:ids) {
        if(id==result.tree.root) continue;
        const double original=result.tree.nodes[id].length.value_or(.1);
        sequence.prepare_edge_likelihood(result.tree,id,profile);
        const double at_original=profile.evaluate(original);
        require(std::isfinite(at_original),"Nonfinite profile at incumbent");
        result.profile_error=std::max(result.profile_error,std::abs(at_original-result.score));
        require(std::abs(at_original-result.score)<check_tolerance,"Profile disagrees at incumbent");
        const auto maximum=aioi::maximize_bounded(0.,10.,original,result.score,
            [&](double length,double& value) {
                ++result.trials;
                value=length==original?result.score:profile.evaluate(length);
                return true;
            },1e-7,30);
        require(maximum.complete,"Unexpected incomplete scalar fit");
        if(maximum.value>result.score+1e-8&&maximum.x!=original) {
            // This uses the public mutation path; set_branch_length/branch_scope
            // are private, and the probe deliberately does not bypass them.
            result.tree.nodes[id].length=maximum.x;
            const double verified=sequence.evaluate(result.tree);++result.full_evaluations;
            require(std::isfinite(verified),"Nonfinite proposed full likelihood");
            result.profile_error=std::max(result.profile_error,std::abs(verified-maximum.value));
            require(std::abs(verified-maximum.value)<check_tolerance,"Trial profile failed full verification");
            if(verified>result.score+1e-8) {result.score=verified;++result.branch_updates;check();}
            else {result.tree.nodes[id].length=original;}
        }
    }
    const double final_full=sequence.evaluate(result.tree);++result.full_evaluations;
    require(std::abs(final_full-result.score)<check_tolerance,"Final cached score mismatch");
    result.score=final_full;check();return result;
}
std::vector<aioi::NodeId> changed(const aioi::Tree& parent,const aioi::Tree& candidate,bool expanded) {
    require(parent.nodes.size()==candidate.nodes.size(),"Unexpected NNI node count");
    std::vector<unsigned char> direct(candidate.nodes.size(),0);
    for(aioi::NodeId id=0;id<candidate.nodes.size();++id)
        direct[id]=parent.nodes[id].parent!=candidate.nodes[id].parent||
                   parent.nodes[id].children!=candidate.nodes[id].children||
                   parent.nodes[id].length!=candidate.nodes[id].length;
    // Root is marked above even though its own branch is never optimized.
    std::vector<aioi::NodeId> result;
    for(const auto id:aioi::postorder(candidate)) if(id!=candidate.root) {
        const auto p=candidate.nodes[id].parent;
        if(direct[id]||(expanded&&p&&direct[*p])) result.push_back(id);
    }
    return result;
}
void ids_json(std::ostream& output,const std::vector<aioi::NodeId>& ids) {
    output<<'[';for(std::size_t i=0;i<ids.size();++i) {if(i) output<<',';output<<ids[i];}output<<']';
}
std::string row_json(const char* model,bool ladder,unsigned prefit,aioi::NniMove move,
                     const aioi::Tree& parent,const aioi::Tree& candidate,
                     const std::vector<aioi::NodeId>& old_ids,
                     const std::vector<aioi::NodeId>& expanded_ids,
                     const Fit& old_fit,const Fit& expanded_fit) {
    std::ostringstream output;output<<std::setprecision(17);
    output<<"{\"model\":\""<<model<<"\",\"shape\":\""<<(ladder?"ladder":"balanced")
          <<"\",\"parent_prefit_passes\":"<<prefit<<",\"local_passes\":2,\"move_child\":"<<move.child
          <<",\"move_which\":"<<move.which<<",\"legacy_ids\":";ids_json(output,old_ids);
    output<<",\"expanded_ids\":";ids_json(output,expanded_ids);
    output<<",\"legacy_log_likelihood\":"<<old_fit.score
          <<",\"expanded_log_likelihood\":"<<expanded_fit.score
          <<",\"delta_log_likelihood\":"<<expanded_fit.score-old_fit.score
          <<",\"legacy_trials\":"<<old_fit.trials<<",\"expanded_trials\":"<<expanded_fit.trials
          <<",\"legacy_full_evaluations\":"<<old_fit.full_evaluations
          <<",\"expanded_full_evaluations\":"<<expanded_fit.full_evaluations
          <<",\"legacy_branch_updates\":"<<old_fit.branch_updates
          <<",\"expanded_branch_updates\":"<<expanded_fit.branch_updates
          <<",\"maximum_reference_error\":"<<std::max(old_fit.reference_error,expanded_fit.reference_error)
          <<",\"maximum_profile_error\":"<<std::max(old_fit.profile_error,expanded_fit.profile_error)
          <<",\"parent_newick\":\""<<aioi::canonical_newick(parent)
          <<"\",\"candidate_start_newick\":\""<<aioi::canonical_newick(candidate)
          <<"\",\"legacy_final_newick\":\""<<aioi::canonical_newick(old_fit.tree)
          <<"\",\"expanded_final_newick\":\""<<aioi::canonical_newick(expanded_fit.tree)<<"\"}";
    return output.str();
}
}
int main() {try {
    std::cout<<std::setprecision(17);
    std::mt19937_64 rng(seed);
    std::size_t rows=0,raw_wins=0,prefit_wins=0,losses=0,ties=0;
    double maximum_reference_error=0,maximum_profile_error=0,best_delta=0,best_prefit_delta=0;
    std::string witness="null",prefit_witness="null";
    std::cout<<"{\"schema\":\"aioi-accuracy12-p01-probe-1\",\"seed\":"<<seed
             <<",\"sites\":32,\"taxa\":16,\"scalar_interval\":[0,10],\"scalar_iterations\":30,"
               "\"claim_scope\":\"local branch-set omission only; no RF or whole-search improvement established\",\"rows\":[\n";
    for(const auto* name:{"JC","HKY","GTR+G4+I"}) {
        // Identical model order, parameters and RNG consumption to the fixture.
        aioi::SubstitutionParameters parameters;
        if(std::string(name)!="JC") parameters.frequencies={.17,.23,.29,.31};
        parameters.exchangeabilities={.4,1.2,.6,1.7,.8,1};parameters.kappa=3.1;
        const auto substitution=aioi::make_substitution(aioi::parse_model(name,aioi::Datatype::dna),aioi::Datatype::dna,parameters);
        aioi::Alignment alignment;alignment.sites=alignment.columns=32;
        for(unsigned i=0;i<16;++i) {
            auto& masks=alignment.masks["g"+std::to_string(i)];
            for(unsigned j=0;j<32;++j) masks.push_back(std::uint64_t{1}<<(rng()%4));
        }
        const auto patterns=aioi::compress_patterns(alignment);
        for(const bool ladder:{false,true}) for(const unsigned prefit:{0U,2U}) {
            auto parent=aioi::parse_newick(shape(0,16,ladder)+";",false);
            for(const auto id:aioi::postorder(parent)) if(id!=parent.root) parent.nodes[id].length=.05;
            if(prefit) parent=fit(parent,aioi::postorder(parent),prefit,alignment,patterns,substitution).tree;
            aioi::NniCandidates candidates(parent);
            while(candidates.next()) {
                const auto candidate=candidates.tree();
                const auto old_ids=changed(parent,candidate,false),expanded_ids=changed(parent,candidate,true);
                require(expanded_ids.size()>=old_ids.size(),"Expanded branch set shrank");
                for(const auto id:old_ids) require(std::find(expanded_ids.begin(),expanded_ids.end(),id)!=expanded_ids.end(),"Expanded set omitted an old branch");
                const auto old_fit=fit(candidate,old_ids,2,alignment,patterns,substitution);
                const auto expanded_fit=fit(candidate,expanded_ids,2,alignment,patterns,substitution);
                const double delta=expanded_fit.score-old_fit.score;
                maximum_reference_error=std::max({maximum_reference_error,old_fit.reference_error,expanded_fit.reference_error});
                maximum_profile_error=std::max({maximum_profile_error,old_fit.profile_error,expanded_fit.profile_error});
                const auto row=row_json(name,ladder,prefit,candidates.move(),parent,candidate,old_ids,expanded_ids,old_fit,expanded_fit);
                if(rows++) std::cout<<",\n";std::cout<<row;
                if(delta>1e-6) {if(prefit) ++prefit_wins;else ++raw_wins;}
                else if(delta< -1e-6) ++losses;else ++ties;
                if(delta>best_delta) {best_delta=delta;witness=row;}
                if(prefit&&delta>best_prefit_delta) {best_prefit_delta=delta;prefit_witness=row;}
            }
        }
    }
    std::cout<<"\n],\"summary\":{\"row_count\":"<<rows<<",\"raw_parent_wins\":"<<raw_wins
             <<",\"prefit_parent_wins\":"<<prefit_wins<<",\"losses\":"<<losses<<",\"ties\":"<<ties
             <<",\"best_delta_log_likelihood\":"<<best_delta<<",\"best_prefit_delta_log_likelihood\":"<<best_prefit_delta
             <<",\"maximum_reference_error\":"<<maximum_reference_error<<",\"maximum_profile_error\":"<<maximum_profile_error
             <<"},\"best_witness\":"<<witness<<",\"best_prefit_witness\":"<<prefit_witness<<"}\n";
    // Exit 2 means the registered fixture did not establish a >1e-6 witness;
    // it is not permission to silently search different fixture seeds.
    return raw_wins+prefit_wins?0:2;
}catch(const std::exception& error) {std::cerr<<"P01 probe: "<<error.what()<<'\n';return 1;}}
