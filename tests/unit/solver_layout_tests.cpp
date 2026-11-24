#include "aioi/reconciliation.hpp"
#include "aioi/timing.hpp"
#include <cmath>
#include <iostream>
#include <random>
#include <stdexcept>

namespace {
std::size_t checks=0;
void expect(bool pass,const char* message) {++checks;if(!pass) throw std::runtime_error(message);}
std::string balanced(unsigned begin,unsigned end) {
    if(end-begin==1) return "S"+std::to_string(begin);
    const auto mid=(begin+end)/2;return "("+balanced(begin,mid)+","+balanced(mid,end)+")";
}
void close(const aioi::Inside& a,const aioi::Inside& b) {
    expect(a.counts==b.counts,"Counts changed");
    expect(a.log_scale==b.log_scale||std::abs(a.log_scale-b.log_scale)<2e-9,"Scaled log probability differs from dense oracle");
    for(std::size_t i=0;i<a.values.size();++i) {
        if(std::abs(a.values[i]-b.values[i])>=2e-10) std::cerr<<"inside index="<<i<<" fast="<<a.values[i]<<" dense="<<b.values[i]<<" difference="<<a.values[i]-b.values[i]<<'\n';
        expect(std::abs(a.values[i]-b.values[i])<2e-10,"Inside differs from dense oracle");
    }
}
}
int main() {try {
    aioi::TimingSession session(true);aioi::TimingScope scope(aioi::TimingPhase::run);
    std::mt19937 rng(2026101401);
    for(unsigned ns:{16u,32u,64u}) {
        auto s=aioi::parse_newick(balanced(0,ns)+";",true);aioi::QualityResult quality;
        std::map<std::string,std::string> mapping;
        for(unsigned i=0;i<ns;++i) {mapping["g"+std::to_string(i)]="S"+std::to_string(i);quality.species["S"+std::to_string(i)].detection=.6+.04*(i%8);}
        // Exercise the iterative fallback as well as the default structured solver.
        const auto solve=ns==16?aioi::OptimizedSolve::legacy:aioi::OptimizedSolve::tree_elimination;
        aioi::UndatedDtl fast(s,quality,mapping,{.02,.01,.3},"uniform",true,true,true,
            aioi::RecipientAggregation::explicit_sum,aioi::ReferenceSolve::scalar,
            aioi::OptimizedRecipients::positive_exceptions,solve);
        for(const auto p:{aioi::DtlParameters{.02,.01,.3},aioi::DtlParameters{.02,0,.3},aioi::DtlParameters{.2,.1,.3}}) {
            auto reused=fast.with_parameters(p);aioi::UndatedDtl dense(s,quality,mapping,p,"uniform",true,false);
            for(unsigned trial=0;trial<32;++trial) {
                auto u=reused->leaf("g"+std::to_string(rng()%ns));auto v=reused->leaf("g"+std::to_string(rng()%ns));
                for(std::size_t i=0;i<s.nodes.size();++i) {
                    u.values[i]=trial%4==0?0:trial%4==1?(i==trial?1:1e-120):std::ldexp(1.,-static_cast<int>(rng()%30));
                    v.values[i]=trial%4==0?0:trial%4==2?(i==trial?1:1e-120):std::ldexp(1.,-static_cast<int>(rng()%30));
                }
                u.log_scale=-23;v.log_scale=-17;
                const auto first=reused->join(u,v);close(first,dense.join(u,v));
                // Scratch is overwritten after unrelated solves, zero inputs,
                // another rate backend, and caller-owned retained results.
                reused->leaf("g0");fast.join(v,u);reused->join(v,u);
                const auto repeated=reused->join(u,v);
                expect(first.values==repeated.values&&first.log_scale==repeated.log_scale,"Scratch leaked across calls or generations");
            }
        }
    }
    scope.finish();const auto& c=session.counters();const auto& p=session.phases();
    expect(c[static_cast<std::size_t>(aioi::TimingCounter::dtl_iterative_iterations)]>0,"Iteration counter missing");
    expect(c[static_cast<std::size_t>(aioi::TimingCounter::dtl_recipient_explicit_rows)]>0,"Cancellation fallback not exercised");
    expect(c[static_cast<std::size_t>(aioi::TimingCounter::dtl_recipient_explicit_terms)]>=c[static_cast<std::size_t>(aioi::TimingCounter::dtl_recipient_explicit_rows)],"Explicit recipient accounting inconsistent");
    const auto paired=c[static_cast<std::size_t>(aioi::TimingCounter::dtl_recipient_paired_calls)];
    expect(paired>0,"Paired aggregation counter missing");
    expect(c[static_cast<std::size_t>(aioi::TimingCounter::dtl_recipient_calls)]==p[static_cast<std::size_t>(aioi::TimingPhase::dtl_recipient_aggregation)].calls+paired,"Logical aggregation count differs from scalar/paired kernel scopes");
    std::uint64_t sum=0;for(const auto& metric:p) sum+=metric.exclusive_ns;
    expect(sum==p[static_cast<std::size_t>(aioi::TimingPhase::run)].inclusive_ns,"Fine solver timings fail exclusive partition");
    std::cout<<checks<<" solver layout checks: dense oracle, zeros, highly uneven mass, retained results, interleaved calls/rates, instrumentation\n";
}catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
