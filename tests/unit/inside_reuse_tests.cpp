#include "aioi/reconciliation.hpp"
#include "aioi/search.hpp"
#include "aioi/timing.hpp"
#include <cmath>
#include <iostream>
#include <random>
#include <stdexcept>

namespace {
std::size_t checks=0;
void expect(bool ok,const char* message) {++checks;if(!ok) throw std::runtime_error(message);}
aioi::QualityResult quality(const aioi::Tree& s,double rho) {aioi::QualityResult q;for(const auto& x:s.leaf_labels()) q.species[x].detection=rho;return q;}
std::string balanced(unsigned begin,unsigned end) {
    if(end-begin==1) return "g"+std::to_string(begin);
    const auto mid=(begin+end)/2;return "("+balanced(begin,mid)+","+balanced(mid,end)+")";
}
void compare(const aioi::UndatedDtl& a,const aioi::UndatedDtl& b,const aioi::Tree& t,double eta) {
    auto x=a.evaluate(t,eta),y=b.evaluate(t,eta);
    expect(x.log_unconditional==y.log_unconditional&&x.log_likelihood==y.log_likelihood&&x.log_ascertainment_correction==y.log_ascertainment_correction,"Compact inside changed exact likelihood");
    expect(x.bilinear_operations==y.bilinear_operations,"Compact inside changed numerical cache operations");
    const auto p=a.cache_statistics(),q=b.cache_statistics();
    expect(p.subtree_hits==q.subtree_hits&&p.raw_join_hits==q.raw_join_hits&&p.joins==q.joins&&p.clears==q.clears&&p.entries==q.entries&&p.bytes==q.bytes,"Compact inside changed legacy cache eviction/provenance");
    expect(p.entries<=4096&&p.bytes<=64*1024*1024,"Inside cache charge limit exceeded");
}
}
int main() {try {
    auto species=aioi::parse_newick("((A,B),(C,D));",true);
    const std::map<std::string,std::string> mapping{{"a","A"},{"b","B"},{"c","C"},{"d","D"},{"e","A"},{"f","B"},{"alias","A"}};
    const auto initial=aioi::parse_newick("(((a,b),c),(d,(e,f)));",false);
    std::mt19937 rng(2026101503);std::size_t reuses=0,builds=0,clears=0;
    for(unsigned config=0;config<4;++config) {
        const auto q=quality(species,config%2?1:.2);const std::string origin=config%2?"crown":"uniform";
        const aioi::DtlParameters rates{.1,config<2?0:.04,.3};
        aioi::UndatedDtl compact(species,q,mapping,rates,origin,true,true,true);
        aioi::UndatedDtl legacy(species,q,mapping,rates,origin,true,true,false);
        aioi::UndatedDtl dense(species,q,mapping,rates,origin,true,false);
        auto tree=initial;
        for(unsigned i=0;i<2500;++i) {
            const auto before=tree;
            const auto moves=i%3==0?aioi::root_candidates(tree):i%3==1?aioi::nni_neighbors(tree):aioi::spr_neighbors(tree,3);
            tree=moves[rng()%moves.size()];
            if(i%13==0) tree=aioi::parse_newick(aioi::canonical_newick(tree),false);
            const double eta=i%7==0?0:i%7==1?1:i%7==2?.3:double(i)/2500;
            compare(compact,legacy,tree,eta);compare(compact,legacy,before,eta);compare(compact,legacy,tree,eta);
            for(auto& n:tree.nodes) n.length=.123;
            compare(compact,legacy,tree,eta);
            if(i%101==0) {
                const auto x=compact.evaluate(tree,eta).log_likelihood,y=legacy.evaluate(tree,eta).log_likelihood,z=dense.evaluate(tree,eta).log_likelihood;
                expect(x==y&&(x==z||std::abs(x-z)<1e-9),"Inside compact differs from independent dense full recomputation");
            }
        }
        const auto s=compact.cache_statistics();reuses+=s.topology_reuses;builds+=s.topology_builds;clears+=s.clears;
        expect(s.metadata_entries<=9000,"Weak shape metadata did not release old candidates");
        expect(s.topology_reuses>0&&s.topology_builds>0&&s.clears>0,"Inside plan reuse/invalidation/eviction not exercised");
        // Label and layout changes must be checked even at the same address.
        auto alias=initial;for(auto& n:alias.nodes) if(n.label=="a") n.label="alias";
        compare(compact,legacy,initial,.3);const auto count=compact.cache_statistics().topology_reuses;
        compare(compact,legacy,alias,.3);expect(compact.cache_statistics().topology_reuses>count,"Mapped-equivalent label failed to reuse topology plan");
        for(auto& n:alias.nodes) if(n.label=="alias") n.label="d";
        compare(compact,legacy,alias,.3);compare(compact,legacy,initial,.3);
        auto cloned=compact.with_parameters({.02,.01,.3}),old=legacy.with_parameters({.02,.01,.3});
        compare(*cloned,*old,initial,.4);
    }
    // Delimiters/escaping in species labels cannot collide with structural IDs.
    const std::vector<std::string> labels{"A,B","(C)","quote\"","\\D"};std::map<std::string,std::string> escaped;
    unsigned index=0;for(auto& n:species.nodes) if(n.leaf()) {const auto old=n.label;n.label=labels[index++];for(const auto& [g,s]:mapping) if(s==old) escaped[g]=n.label;}
    aioi::UndatedDtl a(species,quality(species,.8),escaped,{.1,.04,.3});
    aioi::UndatedDtl b(species,quality(species,.8),escaped,{.1,.04,.3},"uniform",true,true,false);
    for(const auto& t:aioi::root_candidates(initial)) for(double eta:{0.,.3,1.}) compare(a,b,t,eta);
    for(unsigned species_count:{4,64}) {
        const auto s=aioi::parse_newick(balanced(0,species_count)+";",true);
        const auto t=aioi::parse_newick(balanced(0,80)+";",false);
        std::map<std::string,std::string> map;for(unsigned i=0;i<80;++i) map["g"+std::to_string(i)]="g"+std::to_string(i%species_count);
        const auto q=quality(s,.8);aioi::UndatedDtl oracle(s,q,map,{.1,.04,.3},"uniform",true,false,false);
        for(const auto limits:std::vector<aioi::InsideCacheLimits>{{0,0},{8192,3},{256*1024*1024,65536}}) {
            aioi::UndatedDtl cached(s,q,map,{.1,.04,.3}),ordinary(s,q,map,{.1,.04,.3});
            {
                aioi::InsideCacheBudget budget(limits);
                auto generation=cached.with_parameters({.1,.04,.3});
                expect(generation->cache_statistics().entries==0,"Rate generation borrowed inside values");
                aioi::SprCandidates candidates(t,3);unsigned count=0;
                while(count<4&&candidates.next()) {
                    for(double eta:{0.,.3,1.}) {
                        const auto score=cached.evaluate(candidates.tree(),eta).log_likelihood;
                        const auto fresh=oracle.evaluate(candidates.tree(),eta).log_likelihood;
                        expect(score==fresh||std::abs(score-fresh)<1e-9,"Inside budget differs from uncached dense score");
                        if(limits.bytes>64*1024*1024) {
                            aioi::InsideCacheBudget historical({});
                            expect(score==ordinary.evaluate(candidates.tree(),eta).log_likelihood,"Eta-invariant cherry reuse changed exact score");
                        }
                        const auto stats=cached.cache_statistics();
                        expect(stats.bytes<=limits.bytes&&stats.entries<=limits.entries,"Configured inside budget exceeded");
                    }
                    ++count;
                }
                const auto stats=cached.cache_statistics();
                if(limits.entries==3) expect(species_count==64?stats.lru_evictions>0:stats.clears>0,"Tight budget eviction untested");
                if(limits.bytes>64*1024*1024) {
                    expect(stats.joins<ordinary.cache_statistics().joins,"Constant cherry raw-join reuse untested");
                    aioi::JointScore baseline;std::size_t a=0,b=0;
                    const auto fast=aioi::profile_root_eta(t,cached,baseline,0,0,a,1000);
                    aioi::RootEtaProfile old;
                    {aioi::InsideCacheBudget historical({});old=aioi::profile_root_eta(t,ordinary,baseline,0,0,b,1000);}
                    expect(fast.eta==old.eta&&fast.score.objective==old.score.objective&&a==b,"Constant cherries changed eta optimization");
                    aioi::NniCandidates changed(t);expect(changed.next(),"Missing rollback candidate");
                    auto broken=changed.tree();
                    const auto visit=aioi::postorder(broken);
                    for(auto it=visit.rbegin();it!=visit.rend();++it) if(broken.nodes[*it].leaf()) {broken.nodes[*it].label="unmapped-late-tip";break;}
                    const auto before_failure=cached.cache_statistics();bool unmapped=false;
                    try {cached.evaluate(broken,.3);}catch(const std::out_of_range&) {unmapped=true;}
                    expect(unmapped,"Late unmapped input unexpectedly scored");
                    expect(cached.cache_statistics().topology_builds==before_failure.topology_builds,"Failed plan counted as built");
                    const auto recovered=cached.evaluate(t,.3).log_likelihood;
                    expect(cached.cache_statistics().topology_reuses==before_failure.topology_reuses+1,"Failed update did not preserve the old topology plan");
                    expect(std::abs(recovered-oracle.evaluate(t,.3).log_likelihood)<1e-9,"Plan rollback changed the recovered score");
                }
                const auto score=generation->evaluate(t,.3).log_likelihood;
                expect(std::abs(score-oracle.evaluate(t,.3).log_likelihood)<1e-9,"New rate generation changed budgeted score");
                expect(generation->cache_statistics().bytes<=limits.bytes,"New rate generation escaped budget");
                {aioi::InsideCacheBudget disabled({0,0});cached.evaluate(t,.3);
                 expect(cached.cache_statistics().entries==0&&cached.cache_statistics().bytes==0,"Shrinking scope retained inside values");}
                expect(aioi::InsideCacheBudget::current().bytes==limits.bytes,"Nested inside budget did not restore");
            }
            expect(aioi::InsideCacheBudget::current().bytes==64*1024*1024,"Inside budget escaped its scope");
        }
    }
    {
        auto first=std::make_unique<aioi::InsideCacheBudget>(aioi::InsideCacheLimits{1024,2});
        auto second=std::make_unique<aioi::InsideCacheBudget>(aioi::InsideCacheLimits{2048,4});first.reset();
        expect(aioi::InsideCacheBudget::current().bytes==2048,"Independent inside budget destruction corrupted scope");second.reset();
        try {aioi::InsideCacheBudget budget({0,0});throw std::runtime_error("test unwind");}catch(const std::runtime_error&) {}
        expect(aioi::InsideCacheBudget::current().bytes==64*1024*1024,"Inside budget survived exception unwinding");
    }
    std::cout<<"Inside reuse checks="<<checks<<", 10000 move/rollback sequences; topology builds="<<builds<<", reuses="<<reuses<<", clears="<<clears<<"; exact legacy arithmetic/eviction, configured capacities and independent dense replay verified\n";
}catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
