#include "aioi/memory.hpp"
#include "aioi/reconciliation.hpp"
#include <iostream>
#include <limits>
#include <stdexcept>
void require(bool ok) {if(!ok)throw std::runtime_error("Adaptive budget invariant failed");}
int main() {try {
    constexpr std::size_t MiB=1024*1024;
    std::size_t checks=0;
    for(auto limit:{std::size_t{2048}*MiB,std::size_t{65536}*MiB,std::numeric_limits<std::size_t>::max()}) {
        aioi::MemoryRequest r;r.limit=limit;r.sequences=64;r.patterns=256;r.states=20;r.categories=5;r.species_nodes=127;
        r.infer=r.optimize_branches=r.root_diagnostics=true;
        r.root_ceiling=5*MiB;r.inside_ceiling=3*MiB;
        auto p=aioi::plan_memory(r);require(!p.adaptive_allowed);++checks;
        {
            aioi::MemoryBudget budget(p);budget.enter_root_scan();budget.leave_root_scan(1000,0);
            require(budget.plan().root_cache==p.root_cache&&budget.plan().inside_cache==p.inside_cache);++checks;
        }
        r.root_ceiling=512*MiB;r.inside_ceiling=256*MiB;r.adaptive_allowed=true;
        p=aioi::plan_memory(r);
        {
            aioi::MemoryBudget budget(p);aioi::InsideCacheBudget scope({p.inside_cache,p.inside_entries});
            budget.enter_root_scan();budget.enter_root_scan();budget.leave_root_scan(1000,0);
            require(!budget.plan().adaptive_reclaimed);++checks;
            budget.leave_root_scan(1000,0);
            require(budget.plan().adaptive_reclaimed&&budget.plan().root_cache==0);++checks;
            require(budget.plan().inside_cache==p.inside_cache+p.root_cache/2);++checks;
            require(2*budget.plan().inside_cache<=p.root_cache+2*p.inside_cache&&budget.plan().planned_peak<=limit);++checks;
            const auto limits=aioi::InsideCacheBudget::current();require(limits.bytes==budget.plan().inside_cache);++checks;
            {aioi::InsideCacheBudget manual({1024,2});const auto small=aioi::InsideCacheBudget::current();require(small.bytes==1024&&small.entries==2);++checks;}
            budget.enter_root_scan();budget.leave_root_scan(1000,0);require(budget.plan().inside_cache==p.inside_cache+p.root_cache/2);++checks;
        }
        {
            aioi::MemoryBudget budget(p);budget.enter_root_scan();budget.leave_root_scan(1000,500);
            require(!budget.plan().adaptive_reclaimed&&budget.plan().root_cache==p.root_cache);++checks;
        }
    }
    require(aioi::MemoryBudget::current()==nullptr);
    std::cout<<"{\"checks\":"<<checks+1<<",\"passed\":true}\n";
}catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 1;}}
