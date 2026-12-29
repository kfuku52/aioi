#include "aioi/search.hpp"
#include "aioi/timing.hpp"
#include "aioi/error.hpp"
#include "aioi/memory.hpp"
#include <cmath>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <tuple>

namespace {
std::size_t checks=0;
void expect(bool value,const char* message) {++checks;if(!value) throw std::runtime_error(message);}
std::string balanced(unsigned a,unsigned b) {if(b-a==1) return "g"+std::to_string(a);const auto m=(a+b)/2;return "("+balanced(a,m)+","+balanced(m,b)+")";}
std::uint64_t gap_hits(const aioi::TimingSession& timing) {
    return timing.counters()[static_cast<std::size_t>(aioi::TimingCounter::dtl_spr_gap_hits)];
}
bool same_score(const aioi::ReconciliationScore& a,const aioi::ReconciliationScore& b) {
    return a.log_likelihood==b.log_likelihood && a.log_unconditional==b.log_unconditional &&
           a.log_ascertainment_correction==b.log_ascertainment_correction;
}
void compare(const aioi::UndatedDtl& fast,const aioi::UndatedDtl& checked,const aioi::CandidateTreeView& view,double eta) {
    const auto a=fast.evaluate(view,eta),b=checked.evaluate(view.tree(),eta);
    expect(same_score(a,b),"Frontier changed exact likelihood");
}
template<class Producer> void scan(Producer& candidates,const aioi::UndatedDtl& fast,const aioi::UndatedDtl& checked,const aioi::UndatedDtl& oracle,bool spr_gap=false) {
    aioi::TimingSession timing(true);
    unsigned n=0;
    while(n<40&&candidates.next()) {
        const auto view=candidates.view();for(double eta:{0.,.3,1.,.3}) compare(fast,checked,view,eta);
        if(n%19==0) {
            const auto a=fast.evaluate(view,.3).log_likelihood,b=checked.evaluate(view.tree(),.3).log_likelihood,c=oracle.evaluate(view.tree(),.3).log_likelihood;
            expect(a==b&&(a==c||std::abs(a-c)<1e-9),"Frontier disagrees with independent dense LU replay");
        }
        // Only a lazy SPR scan can bridge this missed revision.
        if(n==7) {expect(candidates.next(),"Missing skipped candidate");bool expired=false;try {view.tree();}catch(const aioi::Error&) {expired=true;}expect(expired,"Advanced view remained valid");}
        ++n;
    }
    expect(n>10,"Insufficient streamed candidates");
    expect(gap_hits(timing)==(spr_gap?1U:0U),"Incorrect hit count for skipped, consecutive or repeated candidates");
}
void advance(aioi::SprCandidates& cursor,unsigned steps) {
    for(unsigned i=0;i<steps;++i) if(!cursor.next()) throw std::runtime_error("Missing SPR proposal");
}
auto trace(const aioi::UndatedDtl& model) {
    const auto s=model.cache_statistics();
    return std::tuple{s.topology_builds,s.topology_reuses,s.metadata_entries,s.subtree_hits,s.raw_join_hits,
                      s.joins,s.entries,s.bytes,s.clears,s.lru_evictions};
}
void check_spr_gaps(const aioi::QualityResult& quality,unsigned tips,bool single_species) {
    using namespace aioi;
    const auto species=parse_newick(balanced(0,24)+";",true),gene=parse_newick(balanced(0,tips)+";",false);
    std::map<std::string,std::string> mapping;
    for(unsigned i=0;i<tips;++i) mapping["g"+std::to_string(i)]="g"+std::to_string(single_species?0:i%24);
    for(double transfer:{0.,.01}) {
        const DtlParameters rates{.02,transfer,.3};
        UndatedDtl fast(species,quality,mapping,rates),full(species,quality,mapping,rates);
        UndatedDtl oracle(species,quality,mapping,rates,"uniform",true,false,false,
                          RecipientAggregation::positive_subtrees,ReferenceSolve::batched);
        SprCandidates cursor(gene);
        TimingSession timing(true);
        auto score=[&](unsigned steps,double eta) {
            advance(cursor,steps);
            const auto before=gap_hits(timing);
            const auto a=fast.evaluate(cursor.view(),eta),b=full.evaluate(cursor.tree(),eta);
            expect(gap_hits(timing)==before+(steps>1),"SPR gap was missed or an ordinary evaluation counted");
            expect(same_score(a,b) && a.bilinear_operations==b.bilinear_operations && trace(fast)==trace(full),
                   "SPR gap changed the ordered full-scan score or cache trace");
            if(steps>1)
                expect(fast.working_memory_bytes()>=full.working_memory_bytes()+gene.nodes.size()*sizeof(std::uint64_t),
                       "SPR gap marks omitted from working memory");
            const auto cold=fast.with_parameters(rates)->evaluate(cursor.tree(),eta);
            const auto ref=oracle.evaluate(cursor.tree(),eta);
            expect(same_score(a,cold),"SPR gap disagrees with fresh optimized reconciliation");
            expect(a.log_likelihood==ref.log_likelihood || std::abs(a.log_likelihood-ref.log_likelihood)<1e-9,
                   "SPR gap disagrees with independent dense reconciliation");
        };
        score(1,.3);
        const auto first=cursor.move();
        const auto grandparent=*gene.nodes[*gene.nodes[first.pruned].parent].parent;
        expect(first.target!=grandparent && gene.nodes[first.target].parent!=grandparent,
               "Expected six distinct original-tree SPR endpoints");
        score(2,0.);
        expect(cursor.move().pruned==first.pruned && gene.nodes[cursor.move().target].parent==grandparent,
               "Expected a shared target parent and grandparent on the same cut");
        score(0,1.);
        score(1,.3);
        score(17,.3);
        score(2*tips+7,0.);
        expect(cursor.move().pruned!=first.pruned,"Skipped views did not cross a cut");
        score(3*tips+13,.3);
        expect(timing.json().find("\"dtl_spr_gap_hits\":4")!=std::string::npos,"Missing SPR gap timing counter");
    }
}
void check_spr_lifetime(const aioi::Tree& gene,const aioi::Tree& species,const aioi::QualityResult& quality,
                        const std::map<std::string,std::string>& mapping) {
    using namespace aioi;
    const DtlParameters rates{.02,.01,.3};
    UndatedDtl fast(species,quality,mapping,rates),full(species,quality,mapping,rates);
    TimingSession timing(true);
    auto check=[&](SprCandidates& cursor,unsigned steps,bool hit) {
        advance(cursor,steps);
        const auto before=gap_hits(timing);
        compare(fast,full,cursor.view(),.3);
        expect(gap_hits(timing)==before+hit,"Wrong SPR gap eligibility after cursor or evaluator change");
    };
    auto reject=[&](const auto& input,double eta,ExitCode expected=ExitCode::input) {
        const auto before=gap_hits(timing);
        bool failed=false;
        try {fast.evaluate(input,eta);} catch(const Error& error) {failed=error.code()==expected;}
        expect(failed && gap_hits(timing)==before,"Failed evaluation published an SPR gap hit");
    };
    SprCandidates cursor(gene);
    check(cursor,1,false);
    const auto first_cut=cursor.move().pruned;
    expect(cursor.skip_deferred(23)==23,"Missing deferred proposals");
    check(cursor,0,false); // Only one new materialized revision.
    check(cursor,7,true);
    auto copy=cursor;
    check(copy,4,false);
    auto moved=std::move(copy);
    check(moved,3,true); // Moving the owning pointer preserves this producer.
    const auto expired=moved.view();
    moved=cursor;
    check(moved,12,false);
    reject(expired,.3);
    check(cursor,5,false);
    const auto old=cursor.view();
    advance(cursor,3);
    reject(old,.3);
    check(cursor,0,false);
    advance(cursor,2);
    reject(cursor.view(),1.1);
    check(cursor,0,false);
    check(cursor,2,true);

    // Even the producer's actual Tree reference is a public evaluation.
    advance(cursor,3);
    const auto before=gap_hits(timing);
    expect(same_score(fast.evaluate(cursor.tree(),.3),full.evaluate(cursor.tree(),.3)) && gap_hits(timing)==before,
           "Direct Tree evaluation used an SPR certificate");
    check(cursor,4,false);
    auto edited=cursor.tree();
    for(auto& node:edited.nodes) if(node.label=="g63") node.label="g0";
    expect(same_score(fast.evaluate(edited,.3),full.evaluate(edited,.3)) && gap_hits(timing)==before,
           "Changed public tip bypassed validation");
    check(cursor,2,false);
    auto malformed=cursor.tree();
    malformed.nodes[malformed.root].children.pop_back();
    reject(malformed,.3,ExitCode::unsupported);
    check(cursor,3,false);
    check(cursor,3,true);
    {
        MemoryPlan plan;
        plan.limit=std::numeric_limits<std::size_t>::max();
        plan.inside_cache=InsideCacheLimits{}.bytes;
        plan.inside_entries=InsideCacheLimits{}.entries;
        MemoryBudget memory(plan);
        check(cursor,3,false);
        check(cursor,3,false);
        expect(fast.working_memory_bytes()==full.working_memory_bytes(),"Memory limit retained SPR gap workspace");
    }
    check(cursor,2,false);
    check(cursor,2,true);
    // An inconsistent parent link can mark the root without marking the
    // intervening path by which the root actually reaches the edited nodes.
    auto broken=gene;
    const auto grandparent=*gene.nodes[*gene.nodes[first_cut].parent].parent;
    broken.nodes[grandparent].parent=gene.root;
    SprCandidates ambiguous(broken);
    check(ambiguous,1,false);
    check(ambiguous,2,false);
    auto ineligible=[&](const UndatedDtl& model) {
        const auto start=gap_hits(timing);
        model.evaluate(cursor.view(),.3);
        advance(cursor,5);
        const auto result=model.evaluate(cursor.view(),.3);
        expect(same_score(result,model.evaluate(cursor.tree(),.3)) && gap_hits(timing)==start,
               "Incompatible evaluator used an SPR gap");
    };
    ineligible(UndatedDtl(species,quality,mapping,rates,"uniform",true,true,false));
    ineligible(UndatedDtl(species,quality,mapping,rates,"uniform",true,false));
    ineligible(UndatedDtl(species,quality,mapping,rates,"uniform",true,true,true,RecipientAggregation::explicit_sum,
                           ReferenceSolve::scalar,OptimizedRecipients::positive_exceptions,OptimizedSolve::legacy));
}
void check_shape_reclamation(const aioi::Tree& gene,const aioi::Tree& species,const aioi::QualityResult& quality,
                             const std::map<std::string,std::string>& mapping) {
    using namespace aioi;
    // Force numeric evictions and pass the periodic weak interner collection.
    InsideCacheBudget limits({256*1024,8192});
    UndatedDtl fast(species,quality,mapping,{.02,0.,.3}),full(species,quality,mapping,{.02,0.,.3});
    SprCandidates cursor(gene);
    TimingSession timing(true);
    std::size_t previous=0;
    bool collected=false;
    constexpr unsigned samples=2048;
    for(unsigned i=0;i<samples;++i) {
        advance(cursor,i?3:1);
        const auto a=fast.evaluate(cursor.view()),b=full.evaluate(cursor.tree());
        expect(same_score(a,b) && a.bilinear_operations==b.bilinear_operations && trace(fast)==trace(full),
               "SPR shape insertion, eviction or reclamation diverged");
        const auto entries=fast.cache_statistics().metadata_entries;
        collected|=entries<previous;
        previous=entries;
    }
    expect(gap_hits(timing)==samples-1,"Missing skipped revisions during shape reclamation");
    expect(fast.cache_statistics().lru_evictions>0,"No numeric evictions during shape reclamation");
    expect(collected,"Skipped SPR trace did not reach weak shape collection");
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
        {SprCandidates candidates(gene,3);scan(candidates,fast,checked,oracle,true);}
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
        scan(stream,fast,checked,oracle,count>=16);
    }
    check_spr_gaps(quality,64,false);
    check_spr_gaps(quality,600,true);
    check_spr_lifetime(gene,species,quality,mapping);
    check_shape_reclamation(gene,species,quality,mapping);
    {
        RootCandidates original(gene);expect(original.next(),"No root for copy/move");const auto view=original.view();
        auto copy=original;expect(copy.next(),"Copy lost state");expect(&view.tree()==&original.tree(),"Copy invalidated source view");
        const auto old=copy.view();auto moved=std::move(copy);bool expired=false;try {old.tree();}catch(const Error&) {expired=true;}expect(expired,"Move retained a view into moved-from tree");
        expect(moved.view().tree().nodes.size()==gene.nodes.size(),"Moved producer lost tree");
        auto temporary=std::make_unique<RootCandidates>(gene);expect(temporary->next(),"No temporary root");const auto dead=temporary->view();temporary.reset();expired=false;try {dead.tree();}catch(const Error&) {expired=true;}expect(expired,"Destroyed producer view accepted");
    }
    std::cout<<"Candidate frontier checks="<<checks<<"; exact scores, dense replay, SPR gaps, shape reclamation, public edits, rates and cursor lifetimes verified\n";
}catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
