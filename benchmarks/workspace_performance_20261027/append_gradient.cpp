// The analytic callback observes an empty output vector on every invocation.
#include "aioi/optimize.hpp"
#include <bit>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <stdexcept>

namespace aioi_p09_baseline {
aioi::VectorMaximum maximize_quasi_newton(std::vector<double>,double,const std::vector<double>&,const std::vector<double>&,
    const std::function<bool(const std::vector<double>&,double&)>&,std::size_t,
    const std::function<bool(const std::vector<double>&,double&,std::vector<double>&)>&);
}
using Point=std::vector<double>;
using Evaluate=std::function<bool(const Point&,double&)>;
using Gradient=std::function<bool(const Point&,double&,Point&)>;
using Optimizer=aioi::VectorMaximum(*)(Point,double,const Point&,const Point&,const Evaluate&,std::size_t,const Gradient&);
std::vector<std::uint64_t> run(Optimizer optimizer,std::size_t n,std::size_t budget,std::size_t iterations) {
    std::vector<std::uint64_t> trace;std::size_t calls=0;Point x(n,.7),low(n,-1),high(n,1);
    auto fold_point=[&](const Point& p){trace.push_back(p.size());for(double z:p)trace.push_back(std::bit_cast<std::uint64_t>(z));};
    auto objective=[](const Point& p){double f=0;for(std::size_t i=0;i<p.size();++i) {const double d=p[i]-.1*double(i%3);f-=(1+double(i))*d*d;}return f;};
    Evaluate evaluate=[&](const Point& p,double& f){trace.push_back(1);fold_point(p);if(calls++>=budget)return false;f=objective(p);trace.push_back(std::bit_cast<std::uint64_t>(f));return true;};
    Gradient gradient=[&](const Point& p,double& f,Point& g){trace.push_back(2);trace.push_back(g.size());fold_point(p);if(!g.empty())throw std::runtime_error("analytic output vector was not empty");if(calls++>=budget)return false;f=objective(p);for(std::size_t i=0;i<p.size();++i)g.push_back(-2*(1+double(i))*(p[i]-.1*double(i%3)));fold_point(g);return true;};
    const auto out=optimizer(x,objective(x),low,high,evaluate,iterations,gradient);trace.push_back(3);fold_point(out.x);trace.push_back(std::bit_cast<std::uint64_t>(out.value));trace.push_back(out.complete);trace.push_back(calls);return trace;
}
int main(){try{std::size_t cases=0;for(std::size_t n:{0,1,2,4,12})for(std::size_t budget:{0,1,2,4,9,40,10000})for(std::size_t iterations:{0,1,60}){if(run(aioi_p09_baseline::maximize_quasi_newton,n,budget,iterations)!=run(aioi::maximize_quasi_newton,n,budget,iterations))throw std::runtime_error("append callback exact trace mismatch");++cases;}std::cout<<"{\"status\":\"pass\",\"append_gradient_exact_cases\":"<<cases<<"}\n";}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
