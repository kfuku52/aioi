#include "aioi/reconciliation.hpp"
#include "aioi/search.hpp"
#include <cmath>
#include <iostream>
#include <stdexcept>

namespace {
std::size_t checks=0;
void expect(bool ok,const char* message) {++checks;if(!ok) throw std::runtime_error(message);}
std::string balanced(unsigned begin,unsigned end) {
    if(end-begin==1) return "g"+std::to_string(begin);
    const auto mid=(begin+end)/2;return "("+balanced(begin,mid)+","+balanced(mid,end)+")";
}
void compare(const aioi::UndatedDtl& reused,const aioi::UndatedDtl& baseline,const aioi::UndatedDtl& dense,const aioi::Tree& tree,double eta) {
    const auto a=reused.evaluate(tree,eta),b=baseline.evaluate(tree,eta),c=dense.evaluate(tree,eta);
    for(auto x:{b.log_likelihood,c.log_likelihood}) expect(a.log_likelihood==x||std::abs(a.log_likelihood-x)<1e-9,"Directional roots changed likelihood");
    expect(a.log_ascertainment_correction==b.log_ascertainment_correction,"Directional roots changed ascertainment");
    expect(reused.cache_statistics().directional_peak_bytes<=128*1024*1024,"Directional storage exceeded cap");
}
}
int main() {try {
    const auto species=aioi::parse_newick("(((A,B),(C,D)),((E,F),(G,H)));",true);
    const auto tree=aioi::parse_newick(balanced(0,100)+";",false);
    std::map<std::string,std::string> mapping;const auto labels=species.leaf_labels();
    for(unsigned i=0;i<100;++i) mapping["g"+std::to_string(i)]=labels[i%labels.size()];
    std::size_t hits=0;
    for(unsigned config=0;config<4;++config) {
        aioi::QualityResult quality;for(const auto& label:labels) quality.species[label].detection=config%2?.2:1;
        const aioi::DtlParameters rates{.1,config<2?0:.04,.3};const auto origin=config%2?"crown":"uniform";
        aioi::UndatedDtl reused(species,quality,mapping,rates,origin),baseline(species,quality,mapping,rates,origin),dense(species,quality,mapping,rates,origin,true,false);
        const auto before=reused.working_memory_bytes();
        {
            aioi::RootInsideReuse scope(&reused,tree);
            for(unsigned rep=0;rep<2;++rep) {
                aioi::RootCandidates roots(tree);std::size_t count=0;
                while(roots.next()) {
                    for(double eta:{0.,.3,1.,.2,.5}) compare(reused,baseline,dense,roots.tree(),eta);
                    ++count;
                }
                expect(count==197,"Root stream changed edge count");
            }
            auto changed=tree;for(auto& node:changed.nodes) node.length=.123;
            compare(reused,baseline,dense,changed,.3); // Branches do not change reconciliation.
            auto clone=reused.with_parameters({.02,.01,.3});
            expect(clone->cache_statistics().directional_stores==0,"New rate generation borrowed directions");
            auto edited=aioi::nni_neighbors(tree).front();compare(reused,baseline,dense,edited,.3);
            const auto stores=reused.cache_statistics().directional_stores;
            compare(reused,baseline,dense,tree,.3);
            expect(reused.cache_statistics().directional_stores==stores,"Topology edit did not invalidate scan");
        }
        const auto stats=reused.cache_statistics();hits+=stats.directional_hits;
        expect(stats.clears>0&&stats.directional_hits>0,"Eviction-surviving directional reuse untested");
        expect(reused.working_memory_bytes()<before+stats.bytes+stats.directional_peak_bytes,"Scan storage not released");
        // Early destruction, mapped-tip edits, and a new scan must remain safe.
        {aioi::RootInsideReuse scope(&reused,tree);aioi::RootCandidates roots(tree);expect(roots.next(),"Empty roots");compare(reused,baseline,dense,roots.tree(),.3);}
        auto tips=tree;for(auto& node:tips.nodes) if(node.label=="g0") node.label="g1";
        {aioi::RootInsideReuse scope(&reused,tree);compare(reused,baseline,dense,tips,.3);compare(reused,baseline,dense,tree,1);}
    }
    std::cout<<"Directional root checks="<<checks<<", retained hits="<<hits<<"; scalar dense replay, repeated mappings, eta boundaries, rates/topology/tips/branches and scope release verified\n";
}catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
