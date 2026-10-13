// Independent audit of the original extra-test stress distribution. Compile
// this identical file against both frozen cores; do not alter the production
// solver tolerances to accommodate an artificial inside vector.
#include "aioi/reconciliation.hpp"
#include <bit>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <random>
std::string balanced(unsigned a,unsigned b) {
    if(b-a==1) return "S"+std::to_string(a);
    return "("+balanced(a,(a+b)/2)+","+balanced((a+b)/2,b)+")";
}
int main() {try {
    std::mt19937 rng(2026101401);std::uint64_t hash=1469598103934665603ULL;
    double inside_difference=0,scale_difference=0;std::size_t joins=0;
    auto digest=[&](double x) {hash^=std::bit_cast<std::uint64_t>(x);hash*=1099511628211ULL;};
    for(unsigned ns:{16u,32u,64u}) {
        const auto s=aioi::parse_newick(balanced(0,ns)+";",true);aioi::QualityResult q;std::map<std::string,std::string> mapping;
        for(unsigned i=0;i<ns;++i) {const auto label="S"+std::to_string(i);q.species[label].detection=.6+.04*(i%8);mapping["g"+std::to_string(i)]=label;}
        aioi::UndatedDtl fast(s,q,mapping,{.02,.01,.3});
        for(const auto p:{aioi::DtlParameters{.02,.01,.3},aioi::DtlParameters{.02,0,.3},aioi::DtlParameters{.2,.1,.3}}) {
            auto dtl=fast.with_parameters(p);aioi::UndatedDtl dense(s,q,mapping,p,"uniform",true,false);
            for(unsigned trial=0;trial<32;++trial) {
                auto u=dtl->leaf("g"+std::to_string(rng()%ns)),v=dtl->leaf("g"+std::to_string(rng()%ns));
                for(std::size_t i=0;i<s.nodes.size();++i) {
                    u.values[i]=trial%4==0?0:trial%4==1?(i==trial?1:1e-120):std::ldexp(1.,-static_cast<int>(rng()%300));
                    v.values[i]=trial%4==0?0:trial%4==2?(i==trial?1:1e-120):std::ldexp(1.,-static_cast<int>(rng()%300));
                }
                u.log_scale=-23;v.log_scale=-17;
                const auto a=dtl->join(u,v),b=dense.join(u,v);++joins;digest(a.log_scale);
                for(std::size_t i=0;i<a.values.size();++i) {digest(a.values[i]);inside_difference=std::max(inside_difference,std::abs(a.values[i]-b.values[i]));}
                if(a.log_scale!=b.log_scale) scale_difference=std::max(scale_difference,std::abs(a.log_scale-b.log_scale));
                dtl->leaf("g0");fast.join(v,u);dtl->join(v,u);
                const auto again=dtl->join(u,v);if(a.values!=again.values||a.log_scale!=again.log_scale) return 1;
            }
        }
    }
    std::cout<<std::setprecision(17)<<"{\"joins\":"<<joins<<",\"fast_inside_bit_checksum\":"<<hash<<",\"maximum_fast_dense_inside_difference\":"<<inside_difference<<",\"maximum_fast_dense_log_scale_difference\":"<<scale_difference<<"}\n";
}catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
