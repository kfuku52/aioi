#include "aioi/search.hpp"
#include "aioi/timing.hpp"
#include <cmath>
#include <iostream>
#include <random>
#include <stdexcept>

namespace {
std::size_t checks=0;
void expect(bool ok,const char* message) {++checks;if(!ok) throw std::runtime_error(message);}
std::string balanced(const char* prefix,unsigned a,unsigned b) {
    if(b-a==1) return std::string(prefix)+std::to_string(a);const auto m=(a+b)/2;
    return "("+balanced(prefix,a,m)+","+balanced(prefix,m,b)+")";
}
void identical(const aioi::Tree& a,const aioi::Tree& b) {
    expect(a.root==b.root&&a.unrooted==b.unrooted&&a.nodes.size()==b.nodes.size(),"NNI layout differs");
    for(std::size_t i=0;i<a.nodes.size();++i) {const auto& x=a.nodes[i];const auto& y=b.nodes[i];expect(x.label==y.label&&x.children==y.children&&x.parent==y.parent&&x.length==y.length,"NNI ordered nodes differ");}
}
void stream(const aioi::Tree& tree) {
    const auto old=aioi::nni_neighbors(tree);aioi::NniCandidates next(tree);std::size_t i=0;
    while(next.next()) {expect(i<old.size(),"Extra NNI");identical(next.tree(),old[i++]);auto t=tree;aioi::apply_nni(t,next.move());identical(t,next.tree());}
    expect(i==old.size()&&!next.next(),"Missing NNI/exhausted iterator restarted");
    identical(next.tree(),tree);
    // Copy a live iterator between proposals: each copy owns its rollback.
    aioi::NniCandidates original(tree);
    if(original.next()) {auto copy=original;while(original.next()) {expect(copy.next(),"Copied NNI stream ended early");identical(copy.tree(),original.tree());}expect(!copy.next(),"Copied NNI stream has extra candidates");identical(copy.tree(),tree);}
    auto source=tree;aioi::NniCandidates owned(source);source=aioi::parse_newick("(x,y);",false);i=0;while(owned.next()) identical(owned.tree(),old[i++]);
}
}
int main() {try {
    std::mt19937 rng(2026122101);auto t=aioi::parse_newick("(((a,b),c),(d,(e,f)));",false);
    for(unsigned i=0;i<1000;++i) {
        stream(t);const auto moves=i%2?aioi::spr_neighbors(t,3):aioi::root_candidates(t);t=moves[rng()%moves.size()];
        if(i%17==0) t=aioi::parse_newick(aioi::canonical_newick(t),false);
        for(std::size_t j=0;j<t.nodes.size();++j) if((j+i)%3==0) t.nodes[j].length.reset();else t.nodes[j].length=double(i+j)/123;
    }
    for(const auto& text:{"a;","(a,b);","((a:0,b:10),(c,d));"}) stream(aioi::parse_newick(text,false));
    auto duplicate=aioi::parse_newick("((a,b),(c,d));",false);for(auto& node:duplicate.nodes) if(node.leaf()) node.label="same";stream(duplicate);
    auto aliases=aioi::parse_newick("(((a,b)internal,c),(d,(e,f)));",false);for(auto& node:aliases.nodes) if(node.label=="e"||node.label=="c") node.label="a";stream(aliases);
    stream(aioi::parse_newick(balanced("g",0,64)+";",false));
    {aioi::TimingSession clock(true);const auto big=aioi::parse_newick(balanced("g",0,1000)+";",false);aioi::NniCandidates next(big);
        expect(next.next(),"Missing large prefix");expect(clock.counters()[static_cast<std::size_t>(aioi::TimingCounter::nni_candidates)]==1,"Generated unvisited NNI candidates");}
    // Same species context/initialization, different exceptional-row operator.
    for(unsigned ns:{8U,32U,64U}) {
        const auto s=aioi::parse_newick(balanced("S",0,ns)+";",true),g=aioi::parse_newick(balanced("g",0,48)+";",false);
        aioi::QualityResult q;std::map<std::string,std::string> m;
        for(unsigned i=0;i<ns;++i) q.species["S"+std::to_string(i)].detection=.2+.1*(i%8);
        for(unsigned i=0;i<48;++i) m["g"+std::to_string(i)]="S"+std::to_string((i*7)%ns);
        for(unsigned config=0;config<2;++config) {
            const aioi::DtlParameters rates{.02,config?.01:0,.3};const auto origin=config?"crown":"uniform";
            aioi::UndatedDtl fast(s,q,m,rates,origin),old(s,q,m,rates,origin,true,true,true,aioi::RecipientAggregation::explicit_sum,aioi::ReferenceSolve::scalar,aioi::OptimizedRecipients::legacy),dense(s,q,m,rates,origin,true,false);
            expect(fast.extinction()==old.extinction()&&fast.biological_extinction()==old.biological_extinction()&&fast.finite_process_bound()==old.finite_process_bound(),"Initialization arithmetic changed");
            aioi::RootInsideReuse fs(&fast,g),os(&old,g);aioi::RootCandidates roots(g);
            while(roots.next()) for(double eta:{0.,.3,1.}) {
                const auto a=fast.evaluate(roots.tree(),eta),b=old.evaluate(roots.tree(),eta),c=dense.evaluate(roots.tree(),eta);
                expect(std::abs(a.log_likelihood-b.log_likelihood)<1e-9&&std::abs(a.log_likelihood-c.log_likelihood)<1e-9,"Positive exceptions changed root likelihood");
                expect(a.bilinear_operations==b.bilinear_operations,"Positive exceptions changed logical joins");
            }
            auto a=fast.with_parameters({.01,.02,.2}),b=old.with_parameters({.01,.02,.2});
            expect(std::abs(a->evaluate(g,.4).log_likelihood-b->evaluate(g,.4).log_likelihood)<1e-9,"Rate generation lost recipient policy");
        }
    }
    // Search retains only move descriptors until refinement, including stall
    // rescoring. Compare every result/counter/trace against materialized NNI.
    const auto s=aioi::parse_newick("((A,B),(C,D));",true),g=aioi::parse_newick("((a,c),(b,d));",false);
    const auto alignment=aioi::parse_fasta(">a\nACGTNRACGTAC\n>b\nACGTR?ACGTTC\n>c\nTCGTN-ACGTGC\n>d\nTCGTNYACGTGC\n","dna");
    aioi::QualityResult q;for(const auto& label:s.leaf_labels()) q.species[label].detection=.8;
    const std::map<std::string,std::string> m{{"a","A"},{"b","B"},{"c","C"},{"d","D"}};
    for(unsigned config=0;config<8;++config) for(std::size_t cap:{1U,9U,80U,600U}) {
        const auto substitution=aioi::make_substitution(aioi::parse_model(config%2?"GTR+G4":"JC",aioi::Datatype::dna),aioi::Datatype::dna);
        aioi::SequenceLikelihood old_sequence(alignment,substitution),new_sequence(alignment,substitution);
        aioi::UndatedDtl old_dtl(s,q,m,{.02,.01,.3}),new_dtl(s,q,m,{.02,.01,.3});
        aioi::SearchModel a{old_sequence,config%3==2?nullptr:&old_dtl,.3,{},{}},b{new_sequence,config%3==2?nullptr:&new_dtl,.3,{},{}};
        aioi::SearchOptions options;options.max_evaluations=cap;options.max_rounds=3;options.optimize_branches=config%2;
        options.root_search=config%4<2?"fixed":"all";options.topology_moves=config%4==3?"spr":"nni";options.spr_radius=2;
        options.candidate_refinements=2;options.stream_nni=false;
        const auto x=aioi::search_joint(g,a,options);options.stream_nni=true;const auto y=aioi::search_joint(g,b,options);
        identical(x.tree,y.tree);expect(x.trace==y.trace,"NNI stream changed trace");
        expect(x.score.objective==y.score.objective&&x.score.sequence==y.score.sequence&&x.score.reconciliation==y.score.reconciliation,"NNI stream changed score");
        expect(x.evaluations==y.evaluations&&x.accepted_moves==y.accepted_moves&&x.branch_updates==y.branch_updates&&x.rounds==y.rounds&&x.budget_exhausted==y.budget_exhausted&&x.stop_reason==y.stop_reason&&x.rescue_candidates==y.rescue_candidates&&x.root_moves==y.root_moves&&x.spr_moves==y.spr_moves&&x.root_candidates==y.root_candidates&&x.topology_candidates==y.topology_candidates&&x.root_eta_evaluations==y.root_eta_evaluations,"NNI stream changed search accounting");
    }
    std::cout<<"Recipient/NNI checks="<<checks<<"; ordered streams, dedup, bounded prefix, dense root replay and rate isolation verified\n";
}catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
