#include "aioi/timing.hpp"
#include "aioi/reconciliation.hpp"
#include <cmath>
#include <iostream>
#include <stdexcept>

namespace {
void expect(bool value,const char* message) {if(!value) throw std::runtime_error(message);}
void partition(const aioi::TimingSession& session) {
    std::uint64_t sum=0;for(const auto& m:session.phases()) {expect(m.exclusive_ns<=m.inclusive_ns,"Exclusive time exceeds inclusive time");sum+=m.exclusive_ns;}
    expect(sum==session.phases()[static_cast<std::size_t>(aioi::TimingPhase::run)].inclusive_ns,"Exclusive times do not partition run time");
}
}
int main() {try {
    using namespace aioi;
    {TimingSession off(false);{TimingScope run(TimingPhase::run);timing_count(TimingCounter::dtl_joins,7);}
        for(const auto& m:off.phases()) expect(m.calls==0&&m.inclusive_ns==0,"Disabled timer recorded work");
        for(auto c:off.counters()) expect(c==0,"Disabled counter recorded work");}
    {TimingSession session(true);TimingScope run(TimingPhase::run);
        {TimingScope parent(TimingPhase::search);{TimingScope child(TimingPhase::edge_prepare);timing_count(TimingCounter::edge_path_hops,4);}}
        try {TimingScope error(TimingPhase::dtl_certificate);throw std::runtime_error("deliberate unwind");}catch(const std::runtime_error&) {}
        timing_max(TimingCounter::dtl_max_iterations,12);timing_max(TimingCounter::dtl_max_iterations,2);
        bool refused=false;try {session.json();}catch(const std::logic_error&) {refused=true;}
        expect(refused,"Serialization accepted an open scope");run.finish();run.finish();partition(session);
        expect(session.phases()[static_cast<std::size_t>(TimingPhase::dtl_certificate)].unwound_calls==1,"Failed scope was lost");
        expect(session.counters()[static_cast<std::size_t>(TimingCounter::dtl_max_iterations)]==12,"Maximum was summed");
        expect(session.counters()[static_cast<std::size_t>(TimingCounter::edge_path_hops)]==4,"Counter mismatch");
        expect(!session.json().empty(),"Empty timing JSON");}
    const auto s=parse_newick("((A,B),(C,D));",true),g=parse_newick("((a,c),(b,d));",false);
    const std::map<std::string,std::string> mapping{{"a","A"},{"b","B"},{"c","C"},{"d","D"}};
    QualityResult q;for(const auto& label:s.leaf_labels()) q.species[label].detection=.8;
    std::array<double,3> expected{};for(unsigned i=0;i<3;++i) {UndatedDtl dtl(s,q,mapping,{.04+.01*i,i==1?0:.02,.3});expected[i]=dtl.evaluate(g,.3).log_likelihood;}
    {TimingSession session(true);TimingScope run(TimingPhase::run);std::uint64_t joins=0,hits=0,solves=0;
        auto dtl=std::make_unique<UndatedDtl>(s,q,mapping,DtlParameters{.04,.02,.3});
        for(unsigned i=0;i<3;++i) {
            if(i) dtl=dtl->with_parameters({.04+.01*i,i==1?0:.02,.3});
            expect(dtl->evaluate(g,.3).log_likelihood==expected[i],"Timing changed likelihood");
            expect(dtl->evaluate(g,.3).log_likelihood==expected[i],"Repeated evaluation changed likelihood");
            const auto c=dtl->cache_statistics();const auto l=dtl->linear_solver_statistics();joins+=c.joins;hits+=c.subtree_hits;solves+=l.iterative+l.dense+l.triangular;
        }
        dtl.reset();run.finish();partition(session);const auto& c=session.counters();
        expect(c[static_cast<std::size_t>(TimingCounter::dtl_backends_completed)]==3,"All-generation backend count mismatch");
        expect(c[static_cast<std::size_t>(TimingCounter::dtl_joins)]==joins,"Destroyed generation joins were lost");
        expect(c[static_cast<std::size_t>(TimingCounter::dtl_subtree_hits)]==hits,"Destroyed generation hits were lost");
        expect(c[static_cast<std::size_t>(TimingCounter::dtl_iterative_solves)]+c[static_cast<std::size_t>(TimingCounter::dtl_dense_solves)]+c[static_cast<std::size_t>(TimingCounter::dtl_triangular_solves)]==solves,"Destroyed generation solves were lost");
    }
    std::cout<<"Disabled instrumentation, nested exclusive partition, unwind, all-generation counts and unchanged likelihood verified\n";
}catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 1;}}
