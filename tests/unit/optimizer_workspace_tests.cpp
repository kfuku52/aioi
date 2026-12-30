#include "aioi/optimize.hpp"
#include "../../src/search/parallel_rescue.hpp"
#include <atomic>
#include <limits>
#include <algorithm>
#include <cmath>
#include <iostream>
#include <optional>
#include <stdexcept>
#include <utility>

namespace {
using Point=std::vector<double>;
void expect(bool condition,const char* text) {if(!condition) throw std::runtime_error(text);}
double objective(const Point& x) {
    double value=0;
    for(std::size_t i=0;i<x.size();++i) {const auto difference=x[i]-.1*static_cast<double>(i);value-=static_cast<double>(i+1)*difference*difference;}
    return value;
}
struct Calls {std::size_t objective=0,gradient=0;};
aioi::VectorMaximum fit(Point initial,std::size_t iterations,Calls& calls,bool nested=false) {
    const auto initial_value=objective(initial);const Point lower(initial.size(),-1),upper(initial.size(),1);
    auto evaluate=[&](const Point& x,double& value) {++calls.objective;value=objective(x);return true;};
    auto gradient=[&](const Point& x,double& value,Point& out) {
        expect(out.empty(),"Analytic gradient output must start empty on every invocation");
        if(nested&&calls.gradient==0) {Calls inner;const auto result=fit({.8,-.6},60,inner);expect(result.value>-1e-8&&inner.gradient>1,"Nested optimizer did not converge independently");}
        ++calls.gradient;value=objective(x);
        for(std::size_t i=0;i<x.size();++i) out.push_back(-2*static_cast<double>(i+1)*(x[i]-.1*static_cast<double>(i)));
        return true;
    };
    return aioi::maximize_quasi_newton(std::move(initial),initial_value,lower,upper,evaluate,iterations,gradient);
}

void check_difference_batches() {
    const Point start{.7,-.6,.8,-.5}, lower(4,-1), upper(4,1);
    for(std::size_t budget:{1,2,3,5,9,17,1000}) {
        std::vector<Point> serial,parallel;
        const auto maximize=[&](auto& order,bool batched) {
            auto evaluate=[&](const Point& point,double& value) {
                if(order.size()==budget) return false;
                order.push_back(point);
                value=objective(point);
                return true;
            };
            aioi::DifferenceBatch differences;
            if(batched) differences=[&](const auto& stencil,std::size_t first) {
                const auto count=2*(std::min({std::size_t{4},stencil.size()-first,budget-order.size()})/2);
                std::vector<double> values(count);
                for(std::size_t i=0;i<count;++i)
                    expect(evaluate(stencil[first+i],values[i]),"Batch exceeded the evaluation budget");
                return values;
            };
            return aioi::maximize_quasi_newton(start,objective(start),lower,upper,evaluate,60,{},differences);
        };
        const auto a=maximize(serial,false);
        const auto b=maximize(parallel,true);
        expect(serial==parallel && a.x==b.x && a.value==b.value && a.complete==b.complete,
               "Batch order or optimum changed at the budget tail");
    }
}

void check_cgroup_headroom() {
    using aioi::detail::cgroup_headroom;
    using Value=std::optional<std::string_view>;
    auto nested=[](std::string_view path,bool usage)->Value {
        if(path=="/job/task") return usage?"100":"900";
        if(path=="/job") return usage?"950":"1200";
        if(path.empty()) return usage?"3000":"4000";
        throw std::runtime_error("Unexpected cgroup path");
    };
    expect(cgroup_headroom(2000,"/job/task",nested)==250 &&
           cgroup_headroom(200,"/job/task",nested)==200 &&
           cgroup_headroom(2000,"/",nested)==1000 &&
           cgroup_headroom(2000,"/../hidden",nested)==1000,
           "Workspace ignored a parent or namespace limit");
    auto check=[](Value limit,Value used) {
        return cgroup_headroom(800,"/",[&](auto,bool usage){return usage?used:limit;});
    };
    expect(check("max",{})==800 && check({},{})==800 && check("300","150")==150 &&
           !check("300","301") && !check("300","300") && !check("300",{}) &&
           !check("300","") && !check("300","30x") && !check("18446744073709551616","0"),
           "Unusable cgroup accounting admitted optional work");
}

void check_rescue_dispatch() {
    using aioi::detail::workspace_headroom;
    using aioi::detail::rescue_width;
    constexpr auto gib=1ULL<<30;
    constexpr auto plenty=128*gib;
    constexpr auto page=4096ULL;
    const auto headroom=workspace_headroom(plenty,40*gib,8*gib/page,page);
    expect(headroom==32*gib && rescue_width(8,8,10000,768,20,headroom)==2,
           "Eight-worker 10k LG+R4 rescue refused with ample memory");
    expect(rescue_width(8,8,10000,1536,4,headroom)==2,
           "Eight-worker 10k GTR+R4 rescue refused with ample memory");
    expect(!rescue_width(8,8,10000,768,20,28*gib) &&
           !rescue_width(8,8,10000,1536,4,15*gib) &&
           !rescue_width(8,8,10000,2048,20,plenty),
           "Large rescue exceeded its share of available memory");
    const auto limited=workspace_headroom(plenty,24*gib,10*gib/page,page);
    expect(limited==14*gib && !rescue_width(8,8,10000,768,20,limited) &&
           !rescue_width(8,8,10000,1536,4,limited) &&
           workspace_headroom(6*gib,40*gib,8*gib/page,page)==6*gib &&
           !workspace_headroom(plenty,8*gib,8*gib/page,page) &&
           !workspace_headroom(plenty,8*gib,std::numeric_limits<std::uint64_t>::max(),page),
           "Rescue ignored address space already mapped or physical memory pressure");
    expect(rescue_width(8,32,10000,472,20,plenty)==2 &&
           rescue_width(16,8,10000,768,4,plenty)==4 &&
           rescue_width(16,8,10000,256,20,plenty)==4 &&
           rescue_width(16,8,10000,472,20,plenty)==2 &&
           rescue_width(64,48,423,700,20,plenty)==4 &&
           rescue_width(16,3,501,300,4,plenty)==2,"Unexpected rescue team or RAM cap");
    expect(!rescue_width(7,32,500,128,4,plenty) && !rescue_width(8,1,500,128,4,plenty) &&
           !rescue_width(16,8,10000,2048,20,plenty) && !rescue_width(8,8,400,512,20,1ULL<<28) &&
           !rescue_width(8,8,400,std::numeric_limits<std::size_t>::max(),4,plenty) &&
           !rescue_width(8,8,400,512,61,plenty),"Unsafe rescue batch admitted");
}

void check_rescue_replay() {
    using namespace aioi;
    enum class Fault {none,launch,allocation,resource,retention,numerical};
    // Simulate a coordinate that reserves a verification even if the best
    // length stays unchanged. A pass consuming its entire share can be partial.
    constexpr std::array<std::size_t,9> costs{4,8,7,4,9,5,3,6,4};
    for(const auto fault:{Fault::none,Fault::launch,Fault::allocation,Fault::resource,Fault::retention,Fault::numerical})
    for(const std::size_t limit:{7,31,46,256}) {
        SearchResult result;
        result.evaluations=5;
        std::vector<std::size_t> order;
        std::atomic<unsigned> finished=0;
        unsigned started=0;
        auto launch=[&](std::size_t id,unsigned lane,std::size_t share) {
            expect(lane<4 && share>=2,"Invalid rescue worker or allowance");
            if(id==6 && fault==Fault::launch)
                throw std::system_error(std::make_error_code(std::errc::resource_unavailable_try_again));
            ++started;
            return std::async(std::launch::async,[&,id,share] {
                ++finished;
                if(id==6 && fault==Fault::allocation) throw std::bad_alloc();
                if(id==6 && fault==Fault::resource) throw Error(ExitCode::resource,"test worker");
                if(id==6 && fault==Fault::numerical) throw Error(ExitCode::numerical,"test worker");
                detail::RescueWork work;
                work.result.budget_exhausted=costs[id]>=share;
                work.result.evaluations=std::min(costs[id],share-1);
                work.result.branch_updates=id;
                work.result.score.sequence=static_cast<double>(id);
                return work;
            });
        };
        auto accept=[&](std::size_t id,const SearchResult& pass) {
            if(id==6 && fault==Fault::retention) throw std::bad_alloc();
            expect(pass.score.sequence==static_cast<double>(id),"Rescue paired the wrong result with a proposal");
            order.push_back(id);
        };
        std::size_t prefix=0;
        try {
            prefix=detail::ordered_rescue(result,limit,1,costs.size(),4,launch,accept);
            expect(fault!=Fault::numerical || limit!=256,"Numerical worker failure was hidden");
        } catch(const Error& error) {
            if(error.code()!=ExitCode::numerical || fault!=Fault::numerical) throw;
            expect(result.rescue_candidates==6 && finished==started,"Unjoined numerical failure");
            continue;
        }
        expect(finished==started && order.size()==prefix && result.rescue_candidates==prefix,
               "Unjoined rescue work or uncharged prefix");
        if(limit==256) expect(prefix==(fault==Fault::none?8u:fault==Fault::launch?4u:6u),
                              "Unexpected resume position after worker failure");
        if(limit==31) expect(prefix==1,"First truncated pass must be replayed from the original tree");
        auto serial=[&](SearchResult& r,std::vector<std::size_t>& ids) {
            for(auto i=ids.size();i<costs.size();++i) {
                ids.push_back(i);
                ++r.rescue_candidates;
                const auto used=std::min(costs[i],limit-1-r.evaluations);
                r.evaluations+=used;
                if(used<costs[i]) {r.budget_exhausted=true;break;}
                r.branch_updates+=i;
            }
        };
        serial(result,order);
        SearchResult reference;
        reference.evaluations=5;
        std::vector<std::size_t> expected;
        serial(reference,expected);
        expect(order==expected && result.evaluations==reference.evaluations &&
               result.rescue_candidates==reference.rescue_candidates && result.branch_updates==reference.branch_updates &&
               result.budget_exhausted==reference.budget_exhausted,"Rescue fallback differs from serial");
    }
}

}
int main() {try {
    Calls normal;const auto optimum=fit({.7,-.6,.8,-.5},60,normal);
    expect(optimum.complete&&optimum.value>-1e-8&&normal.gradient>1,"Append-only analytic gradient must converge over multiple iterations");
    for(std::size_t i=0;i<optimum.x.size();++i) expect(std::abs(optimum.x[i]-.1*static_cast<double>(i))<1e-4,"Analytic optimum position differs");
    Calls zero;const Point initial{.7,-.6};const auto untouched=fit(initial,0,zero);
    expect(untouched.x==initial&&untouched.value==objective(initial)&&untouched.complete&&zero.gradient==1&&zero.objective==0,"Zero iterations must retain the incumbent after the initial gradient");
    Calls stationary;const Point exact{0,.1,.2};const auto stopped=fit(exact,60,stationary);
    expect(stopped.x==exact&&stopped.value==0&&stopped.complete&&stationary.gradient==1&&stationary.objective==0,"Stationary initial state must not perform line search");
    Calls nested;const auto independent=fit({.7,-.6,.8,-.5},60,nested,true);
    expect(independent.x==optimum.x&&independent.value==optimum.value&&nested.gradient==normal.gradient&&nested.objective==normal.objective,"Nested optimization changed the outer fit");
    std::size_t calls=0;const auto empty=aioi::maximize_quasi_newton({},17,{}, {},[&](const Point&,double&){++calls;return false;});
    expect(empty.x.empty()&&empty.value==17&&empty.complete&&calls==0,"Empty optimization must not invoke callbacks");
    check_difference_batches();
    check_rescue_dispatch();
    check_cgroup_headroom();
    check_rescue_replay();
    std::cout<<"Optimizer workspace: append-only analytic callbacks, zero iterations, stationary state, nested fits and empty input passed\n";
}catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
