#include "aioi/optimize.hpp"
#include <algorithm>
#include <cmath>
#include <iostream>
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
    std::cout<<"Optimizer workspace: append-only analytic callbacks, zero iterations, stationary state, nested fits and empty input passed\n";
}catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
