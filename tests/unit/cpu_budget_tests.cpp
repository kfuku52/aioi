#include "aioi/detail/cpu_budget.hpp"
#include "aioi/search.hpp"
#include "aioi/detail/restart.hpp"
#include <cmath>
#include <iostream>
#include <stdexcept>

namespace {
double ticks=0;
double cpu_now=0,wall_now=0;
double cpu_clock() {return cpu_now;}
double wall_clock() {return wall_now;}
double step_clock() {return ticks++;}
void require(bool condition,const char* message) {
    if(!condition) throw std::runtime_error(message);
}
}
int main() {try {
    {
        aioi::detail::PositiveRestart restart;
        require(!restart.release(100,.1,1,true),"released after one round");
        require(!restart.release(100,.1,1,true),"released after two rounds");
        require(!restart.release(100,.1,1,false),"released on a local round");
        require(!restart.release(100,1.,1,true),"material improvement must reset progress");
        require(!restart.release(100,.1,1,true),"failed to reset after material gain");
        require(!restart.release(100,.1,1,false),"two rounds since reset");
        require(!restart.release(4,.1,1,true),"threshold tie must continue");
        require(!restart.release(-1,.1,1,true),"winner must continue");
        require(restart.release(4.1,.1,1,true),"uncompetitive restart failed to stop");
        require(!restart.release(10,.1,0,true),"disabled stop gain");
    }
    using aioi::detail::CpuBudget;
    {
        CpuBudget outer(10,cpu_clock,5,wall_clock);
        cpu_now=2;wall_now=6;
        require(CpuBudget::expired()&&std::string(CpuBudget::stop_reason())=="max-wall-seconds","wall deadline did not bind");
        {
            CpuBudget inner(1,cpu_clock,50,wall_clock);
            cpu_now=4;
            require(CpuBudget::expired()&&std::string(CpuBudget::stop_reason())=="max-cpu-seconds","nested CPU deadline did not bind");
            inner.finish_search();
            require(!CpuBudget::expired(),"final verification still has a deadline");
        }
        require(CpuBudget::expired()&&std::string(CpuBudget::stop_reason())=="max-wall-seconds","outer deadline was lost");
    }

    aioi::Alignment alignment;
    alignment.sites=alignment.columns=24;
    for(unsigned i=0;i<6;++i)
        for(unsigned j=0;j<24;++j)
            alignment.masks[std::string(1,static_cast<char>('a'+i))].push_back(1ULL<<((i+j*j+i*j)%4));
    const auto tree=aioi::parse_newick("(((a:.2,c:.3):.1,b:.2):.3,((d:.2,f:.3):.1,e:.2):.1);",false);
    const auto model=aioi::make_substitution(aioi::parse_model("GTR+R4",aioi::Datatype::dna),aioi::Datatype::dna);
    for(bool branches:{false,true}) for(unsigned limit:{2,8,21,45}) {
        aioi::SequenceLikelihood sequence(alignment,model);
        aioi::SearchOptions options;options.max_rounds=100;options.max_evaluations=100000;
        options.optimize_branches=branches;options.topology_moves="spr";options.root_search="fixed";
        ticks=0;
        CpuBudget budget(limit,step_clock);
        const auto fit=aioi::search_nni(tree,sequence,nullptr,0,options);
        require(fit.evaluations>0 && fit.evaluations<options.max_evaluations,"unexpected work count");
        require(fit.budget_exhausted && fit.stop_reason=="max-cpu-seconds","deadline did not bind");
        aioi::SequenceLikelihood fresh(alignment,model,false);
        require(std::abs(fresh.evaluate(fit.tree)-fit.score.objective)<1e-7,"partial tree and score disagree");
    }
    require(!CpuBudget::expired(),"expired budget leaked out of its scope");
    return 0;
} catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
