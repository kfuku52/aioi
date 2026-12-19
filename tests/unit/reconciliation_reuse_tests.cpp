#include "aioi/reconciliation.hpp"
#include "aioi/search.hpp"
#include "aioi/timing.hpp"
#include <cmath>
#include <iostream>
#include <random>
#include <span>
#include <stdexcept>

namespace {
void expect(bool pass,const char* message) {if(!pass) throw std::runtime_error(message);}
void close(double a,double b) {expect(a==b||(std::isfinite(a)&&std::isfinite(b)&&std::abs(a-b)<1e-9),"Reused reconciliation differs from independent dense rebuild");}
aioi::QualityResult quality(const aioi::Tree& s,double rho) {
    aioi::QualityResult q;for(const auto& label:s.leaf_labels()) q.species[label].detection=rho;return q;
}
std::string balanced(std::span<const std::string> labels) {
    if(labels.size()==1) return labels.front();
    const auto split=labels.size()/2;
    return "("+balanced(labels.first(split))+","+balanced(labels.subspan(split))+")";
}
void check_lossless_spr_screen() {
    std::vector<std::string> species,genes;
    std::map<std::string,std::string> mapping;
    for(unsigned i=0;i<256;++i) species.push_back("s"+std::to_string(i));
    for(unsigned i=0;i<4096;++i) {
        genes.push_back("g"+std::to_string(i));
        mapping.emplace(genes.back(),species[i/16]);
    }
    const auto s=aioi::parse_newick(balanced(species)+";",true);
    const auto g=aioi::parse_newick(balanced(genes)+";",false);
    const auto observations=quality(s,1.);
    const aioi::DtlParameters rates{.2,0.,0.};
    aioi::UndatedDtl screened(s,observations,mapping,rates,"crown");
    aioi::UndatedDtl ordinary(s,observations,mapping,rates,"crown");
    aioi::TimingSession timing(true);
    std::size_t impossible=0,feasible=0;
    for(auto radius:{std::size_t{0},std::size_t{4}}) {
        aioi::SprCandidates candidates(g,radius);
        for(unsigned i=0;i<64 && candidates.next();++i) {
            if(i%11==5) continue; // Resume after a gap in the producer revision.
            const auto view=candidates.view();
            const auto fast=screened.evaluate(view,0.);
            const auto full=ordinary.evaluate(view.tree(),0.);
            expect(fast.log_likelihood==full.log_likelihood && fast.log_unconditional==full.log_unconditional &&
                   fast.log_ascertainment_correction==full.log_ascertainment_correction,
                   "The zero-loss SPR screen changed a candidate likelihood");
            if(std::isfinite(full.log_likelihood)) ++feasible;
            else ++impossible;
        }
    }
    const auto checks=static_cast<std::size_t>(aioi::TimingCounter::dtl_lossless_spr_checks);
    const auto zeros=static_cast<std::size_t>(aioi::TimingCounter::dtl_lossless_spr_zero);
    expect(impossible && feasible && timing.counters()[checks]==impossible+feasible && timing.counters()[zeros]==impossible,
           "The zero-loss SPR fixture did not exercise both outcomes");

    aioi::SprCandidates candidates(g,0);
    expect(candidates.next(),"Missing SPR control placement");
    const auto view=candidates.view();
    for(double eta:{.2,1.,0.,.2}) {
        const auto fast=screened.evaluate(view,eta);
        const auto full=ordinary.evaluate(view.tree(),eta);
        expect(fast.log_likelihood==full.log_likelihood,"Stale zero-loss support after eta changed");
    }
    const auto checked=timing.counters()[checks];
    screened.with_parameters({.2,0.,.005})->evaluate(view,.2);
    screened.with_parameters({.2,1.e-8,0.})->evaluate(view,.2);
    aioi::UndatedDtl(s,quality(s,.999),mapping,rates,"crown").evaluate(view,.2);
    expect(timing.counters()[checks]==checked,"Only exact zero rates and complete detection allow screening");
    for(double eta:{.2,1.}) {
        const auto initial=timing.counters()[zeros];
        std::size_t valid=0,invalid=0,rescued=0;
        for(auto radius:{std::size_t{0},std::size_t{4}}) {
            aioi::SprCandidates moves(g,radius);
            for(unsigned i=0;i<96 && moves.next();++i) {
                if(i%11==5) continue;
                const auto move=moves.view();
                const auto fast=screened.evaluate(move,eta);
                const auto full=ordinary.evaluate(move.tree(),eta);
                expect(fast.log_likelihood==full.log_likelihood && fast.log_unconditional==full.log_unconditional,
                       "The X1 support test changed a candidate");
                if(std::isfinite(full.log_likelihood)) {
                    ++valid;
                    if(!std::isfinite(ordinary.evaluate(move.tree(),0.).log_likelihood)) ++rescued;
                }
                else ++invalid;
            }
        }
        expect(invalid && timing.counters()[zeros]==initial+invalid,
               "The X1 support test missed an impossible placement");
        if(eta<1.) expect(valid && rescued,"Missing an X1 placement rescued by a rotation");
        else expect(valid==0,"A forced rotation should break this balanced species split");
    }

    // At eta=1 every non-cherry must rotate. Within one species those
    // rotations still have positive duplication probability.
    for(auto& [gene,sp]:mapping) sp=species.front();
    aioi::UndatedDtl only_dup(s,observations,mapping,rates);
    aioi::UndatedDtl reference(s,observations,mapping,rates);
    aioi::SprCandidates copies(g,0);
    for(unsigned i=0;i<8 && copies.next();++i) {
        const auto move=copies.view();
        const auto fast=only_dup.evaluate(move,1.);
        const auto full=reference.evaluate(move.tree(),1.);
        expect(std::isfinite(full.log_likelihood) && fast.log_likelihood==full.log_likelihood,
               "A possible forced rotation was screened out");
    }
}
void check_medium_copy_counts() {
    std::vector<std::string> species,genes;
    std::map<std::string,std::string> mapping;
    for(unsigned i=0;i<32;++i) species.push_back("s"+std::to_string(i));
    for(unsigned i=0;i<65;++i) {
        genes.push_back("g"+std::to_string(i));
        mapping.emplace(genes.back(),species[i%20]);
    }
    const auto s=aioi::parse_newick(balanced(species)+";",true);
    const auto g=aioi::parse_newick(balanced(genes)+";",false);
    const aioi::DtlParameters rates{.1,.04,.2};
    const auto detection=quality(s,.7);
    aioi::UndatedDtl cached(s,detection,mapping,rates);
    aioi::UndatedDtl independent(s,detection,mapping,rates,"uniform",true,false,false);
    const auto tip=cached.leaf(genes.front());
    expect(tip.counts.size()==species.size()&&tip.counts==independent.leaf(genes.front()).counts,
           "Public leaf copy counts must retain the dense species layout");
    const auto roots=aioi::root_candidates(g);
    const auto score_roots=[&](aioi::InsideCacheLimits limits) {
        const auto backend=cached.with_parameters(rates);
        const aioi::InsideCacheBudget budget(limits);
        aioi::TimingSession timing(true);
        std::vector<double> scores;
        for(double eta:{0.,.2,1.,.2}) {
            aioi::RootInsideReuse reuse(backend.get(),g);
            for(const auto i:{std::size_t{0},roots.size()/2,roots.size()-1}) {
                const auto& root=roots[i];
                scores.push_back(backend->evaluate(root,eta).log_likelihood);
                close(scores.back(),independent.evaluate(root,eta).log_likelihood);
            }
            scores.push_back(backend->evaluate(g,eta).log_likelihood);
            close(scores.back(),independent.evaluate(g,eta).log_likelihood);
        }
        return std::pair{std::move(scores),timing.counters()[static_cast<std::size_t>(aioi::TimingCounter::dtl_recipient_calls)]};
    };
    const auto unrestricted=score_roots({});
    const auto limited=score_roots({2*1024*1024,4096});
    expect(unrestricted.first==limited.first,"Paired recipient cache changed a likelihood");
    expect(unrestricted.second<limited.second,"Paired recipient cache did not reuse any recipient scores");
}
}
int main() {try {
    const auto s=aioi::parse_newick("((A,B),(C,D));",true);
    const std::map<std::string,std::string> mapping{{"a","A"},{"b","B"},{"c","C"},{"d","D"},{"e","A"},{"f","B"}};
    auto tree=aioi::parse_newick("(((a,b),c),(d,(e,f)));",false);
    std::mt19937 rng(2026101307);std::size_t hits=0,clears=0;
    for(const auto& origin:{"uniform","crown"}) for(double rho:{.01,.7,1.}) {
        auto parent=std::make_unique<aioi::UndatedDtl>(s,quality(s,rho),mapping,aioi::DtlParameters{.1,.04,.2},origin,true);
        auto reused=parent->with_parameters({.02,0,.3});parent.reset(); // Context outlives the creating backend.
        for(unsigned generation=0;generation<9;++generation) {
            const aioi::DtlParameters p{.02+.01*generation,generation%3?.04:0,.3};
            reused=reused->with_parameters(p);
            aioi::UndatedDtl rebuilt(s,quality(s,rho),mapping,p,origin,true,false);
            close(reused->ascertainment_probability(),rebuilt.ascertainment_probability());
            for(unsigned i=0;i<240;++i) {
                const auto before=tree;const auto candidates=i%3?aioi::nni_neighbors(tree):aioi::root_candidates(tree);tree=candidates[rng()%candidates.size()];
                if(i%11==0) tree=aioi::parse_newick(aioi::canonical_newick(tree),false);
                const double eta=i%5==0?0:i%5==1?1:static_cast<double>(i)/240;
                close(reused->evaluate(tree,eta).log_likelihood,rebuilt.evaluate(tree,eta).log_likelihood);
                close(reused->evaluate(before,eta).log_likelihood,rebuilt.evaluate(before,eta).log_likelihood);
                for(auto& node:tree.nodes) node.length=.123; // Lengths do not enter DTLX.
                close(reused->evaluate(tree,eta).log_likelihood,rebuilt.evaluate(tree,eta).log_likelihood);
                const auto stats=reused->cache_statistics();expect(stats.entries<=4096&&stats.bytes<=64*1024*1024,"Reconciliation cache bound exceeded");
            }
            const auto stats=reused->cache_statistics();hits+=stats.raw_join_hits;clears+=stats.clears;
        }
    }
    expect(hits>0,"Raw virtual joins were never reused");expect(clears>0,"Cache eviction was not exercised");
    check_medium_copy_counts();
    check_lossless_spr_screen();
    const auto single=aioi::parse_newick("A;",true);
    for(double detection:{1.0,std::nextafter(1.0,0.0),.8}) {
        const aioi::DtlParameters no_events{0,0,0};
        aioi::UndatedDtl model(single,quality(single,detection),{{"a","A"}},no_events,"crown",false);
        expect(model.extinction().at(0)==1-detection,"Observed extinction must include every missed tip");
        expect(model.biological_extinction().at(0)==0,"Biological extinction must exclude missed tips");
    }
    aioi::UndatedDtl cached_factorial(single,quality(single,.7),{{"a","A"}},{.2,0,.3},"crown",false);
    aioi::UndatedDtl full_factorial(single,quality(single,.7),{{"a","A"}},{.2,0,.3},"crown",false,false);
    auto u=cached_factorial.leaf("a"),w=full_factorial.leaf("a");
    for(unsigned copies=2;copies<=20;++copies) {
        u=cached_factorial.join(u,cached_factorial.leaf("a"));w=full_factorial.join(w,full_factorial.leaf("a"));
        close(cached_factorial.log_probability(u),full_factorial.log_probability(w));
    }
    // Independent configurations must not share numeric leaf/F/raw states.
    aioi::UndatedDtl first(s,quality(s,1),mapping,{.1,.1,.2});auto other=first.with_parameters({.2,.1,.3});
    aioi::UndatedDtl different(s,quality(s,.2),{{"a","D"},{"b","B"},{"c","A"},{"d","C"},{"e","A"},{"f","B"}},{.2,.1,.3},"crown",false);
    aioi::UndatedDtl dense(s,quality(s,.2),{{"a","D"},{"b","B"},{"c","A"},{"d","C"},{"e","A"},{"f","B"}},{.2,.1,.3},"crown",false,false);
    close(different.evaluate(tree,.4).log_likelihood,dense.evaluate(tree,.4).log_likelihood);
    expect(std::abs(other->evaluate(tree,.4).log_likelihood-different.evaluate(tree,.4).log_likelihood)>1e-3,"Configuration separation fixture is uninformative");
    {
        auto labels=mapping;const std::string alias(1024,'x');labels.emplace(alias,"A");labels.emplace("a_other","C");
        const auto frozen=labels;
        auto cached=std::make_unique<aioi::UndatedDtl>(s,quality(s,.7),labels,aioi::DtlParameters{.1,.04,.2});
        aioi::UndatedDtl oracle(s,quality(s,.7),frozen,{.1,.04,.2},"uniform",true,false,false);
        labels.clear(); // No borrowed key may refer to the caller's map.
        auto g=aioi::parse_newick("((a,b),(c,d));",false);
        close(cached->evaluate(g,.3).log_likelihood,oracle.evaluate(g,.3).log_likelihood);
        const auto initial=cached->cache_statistics();
        for(auto& node:g.nodes) if(node.label=="a") node.label=alias;
        close(cached->evaluate(g,.3).log_likelihood,oracle.evaluate(g,.3).log_likelihood);
        const auto renamed=cached->cache_statistics();
        expect(renamed.topology_builds==initial.topology_builds&&renamed.topology_reuses==initial.topology_reuses+1,"Same-species alias changed plan identity");
        for(auto& node:g.nodes) if(node.label==alias) node.label="a_other";
        close(cached->evaluate(g,.3).log_likelihood,oracle.evaluate(g,.3).log_likelihood);
        expect(cached->cache_statistics().topology_builds==renamed.topology_builds+1,"Mapped tip edit reused stale plan");
        auto generation=cached->with_parameters({.1,.04,.2});cached.reset();
        close(generation->evaluate(g,.3).log_likelihood,oracle.evaluate(g,.3).log_likelihood);
        for(auto& node:g.nodes) if(node.label=="a_other") node.label="a";
        close(generation->evaluate(g,.3).log_likelihood,oracle.evaluate(g,.3).log_likelihood);
    }
    std::cout<<"Reconciliation reuse checked across rates, eta, roots, topology, rollback, copies, detection, origin, parent destruction and eviction; raw hits="<<hits<<", clears="<<clears<<"\n";
}catch(const std::exception& error) {std::cerr<<error.what()<<"\n";return 1;}}
