#include "aioi/search.hpp"
#include "aioi/timing.hpp"
#include "aioi/error.hpp"
#include <cmath>
#include <iostream>
#include <stdexcept>

namespace {
std::size_t checks=0;
void expect(bool value,const char* message) {++checks;if(!value) throw std::runtime_error(message);}
std::string balanced(unsigned a,unsigned b) {if(b-a==1) return "g"+std::to_string(a);const auto m=(a+b)/2;return "("+balanced(a,m)+","+balanced(m,b)+")";}
void compare(const aioi::UndatedDtl& fast,const aioi::UndatedDtl& checked,const aioi::CandidateTreeView& view,double eta) {
    const auto a=fast.evaluate(view,eta),b=checked.evaluate(view.tree(),eta);
    expect(a.log_likelihood==b.log_likelihood&&a.log_unconditional==b.log_unconditional&&a.log_ascertainment_correction==b.log_ascertainment_correction,"Frontier changed exact likelihood");
}
template<class Producer> void scan(Producer& candidates,const aioi::UndatedDtl& fast,const aioi::UndatedDtl& checked,const aioi::UndatedDtl& oracle) {
    unsigned n=0;
    while(n<40&&candidates.next()) {
        const auto view=candidates.view();for(double eta:{0.,.3,1.,.3}) compare(fast,checked,view,eta);
        if(n%19==0) {
            const auto a=fast.evaluate(view,.3).log_likelihood,b=checked.evaluate(view.tree(),.3).log_likelihood,c=oracle.evaluate(view.tree(),.3).log_likelihood;
            expect(a==b&&(a==c||std::abs(a-c)<1e-9),"Frontier disagrees with independent dense LU replay");
        }
        // A missed producer revision must take the fully checked path.
        if(n==7) {expect(candidates.next(),"Missing skipped candidate");bool expired=false;try {view.tree();}catch(const aioi::Error&) {expired=true;}expect(expired,"Advanced view remained valid");}
        ++n;
    }
    expect(n>10,"Insufficient streamed candidates");
}
}
int main() {try {
    using namespace aioi;
    const auto species=parse_newick(balanced(0,32)+";",true),gene=parse_newick(balanced(0,64)+";",false);
    std::map<std::string,std::string> mapping;QualityResult quality;
    for(unsigned i=0;i<64;++i) mapping["g"+std::to_string(i)]="g"+std::to_string(i%32);
    for(const auto& label:species.leaf_labels()) quality.species[label].detection=.8;
    for(const auto limits:std::vector<InsideCacheLimits>{{0,0},{8192,3},{64*1024*1024,4096},{8*1024*1024,16384},{256*1024*1024,16384}}) {
        InsideCacheBudget budget(limits);
        UndatedDtl fast(species,quality,mapping,{.02,.01,.3}),checked(species,quality,mapping,{.02,.01,.3}),oracle(species,quality,mapping,{.02,.01,.3},"uniform",true,false,false,RecipientAggregation::positive_subtrees,ReferenceSolve::batched);
        {NniCandidates candidates(gene);scan(candidates,fast,checked,oracle);}
        {SprCandidates candidates(gene,3);scan(candidates,fast,checked,oracle);}
        {RootCacheBudget a(&fast,{2*1024*1024,128}),b(&checked,{2*1024*1024,128});RootInsideReuse x(&fast,gene),y(&checked,gene);RootCandidates candidates(gene);scan(candidates,fast,checked,oracle);}
        {const auto unrooted=parse_newick("[&U](g0,g1,"+balanced(2,64)+");",false);RootCandidates candidates(unrooted);scan(candidates,fast,checked,oracle);}
        // Public Tree access is always checked, even after a trusted view.
        RootCandidates roots(gene);expect(roots.next(),"Missing root");compare(fast,checked,roots.view(),.3);
        auto edited=roots.tree();for(auto& node:edited.nodes) if(node.label=="g0") node.label="g1";
        expect(fast.evaluate(edited,.3).log_likelihood==checked.evaluate(edited,.3).log_likelihood,"Mutable public tip edit was missed");
        compare(fast,checked,roots.view(),.3);
        auto invalid=edited;for(auto& node:invalid.nodes) if(node.label=="g63") node.label="not-in-mapping";
        bool a=false,b=false;try {fast.evaluate(invalid,.3);}catch(const std::exception&) {a=true;}try {checked.evaluate(invalid,.3);}catch(const std::exception&) {b=true;}
        expect(a&&b,"Invalid late tip accepted");compare(fast,checked,roots.view(),.3);
        auto generation=fast.with_parameters({.03,0,.2}),other=checked.with_parameters({.03,0,.2});compare(*generation,*other,roots.view(),.3);
    }
    // At the medium-species boundary, exercise the dependency frontier with
    // a full cold cache, subsequent SPR views, a skipped revision and X1.
    for(unsigned count:{15U,16U,24U}) {
        const auto smaller=parse_newick(balanced(0,count)+";",true);
        auto map=mapping;
        for(unsigned i=0;i<64;++i) map["g"+std::to_string(i)]="g"+std::to_string(i%count);
        UndatedDtl fast(smaller,quality,map,{.02,.01,.3}),checked(smaller,quality,map,{.02,.01,.3});
        UndatedDtl oracle(smaller,quality,map,{.02,.01,.3},"uniform",true,false);
        SprCandidates stream(gene,3);
        scan(stream,fast,checked,oracle);
    }
    {
        RootCandidates original(gene);expect(original.next(),"No root for copy/move");const auto view=original.view();
        auto copy=original;expect(copy.next(),"Copy lost state");expect(&view.tree()==&original.tree(),"Copy invalidated source view");
        const auto old=copy.view();auto moved=std::move(copy);bool expired=false;try {old.tree();}catch(const Error&) {expired=true;}expect(expired,"Move retained a view into moved-from tree");
        expect(moved.view().tree().nodes.size()==gene.nodes.size(),"Moved producer lost tree");
        auto temporary=std::make_unique<RootCandidates>(gene);expect(temporary->next(),"No temporary root");const auto dead=temporary->view();temporary.reset();expired=false;try {dead.tree();}catch(const Error&) {expired=true;}expect(expired,"Destroyed producer view accepted");
    }
    std::cout<<"Candidate frontier checks="<<checks<<"; exact scores, independent dense replay, skipped/repeated views, invalid public edits, rates, copy/move/lifetime verified\n";
}catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
