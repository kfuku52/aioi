#include "aioi/detail/tree_transfer_solve.hpp"
#include "aioi/detail/dense_lu.hpp"
#include "aioi/error.hpp"
#include "aioi/input.hpp"
#include "../reference/legacy_tree_transfer_solve.hpp"
#include <algorithm>
#include <bit>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <limits>
#include <random>
#include <stdexcept>

namespace {
std::size_t checks=0,restored=0;
void expect(bool ok,const char* text) {++checks;if(!ok) throw std::runtime_error(text);}
bool exact(const std::vector<double>& a,const std::vector<double>& b) {
    if(a.size()!=b.size()) return false;
    for(std::size_t i=0;i<a.size();++i) if(std::bit_cast<std::uint64_t>(a[i])!=std::bit_cast<std::uint64_t>(b[i])) return false;
    return true;
}
std::string tree(unsigned a,unsigned b,bool ladder) {if(b-a==1) return "s"+std::to_string(a);const auto m=ladder?b-1:(a+b)/2;return "("+tree(a,m,ladder)+","+tree(m,b,ladder)+")";}
}
int main() {try {
    std::mt19937_64 rng(2026101607);std::uniform_real_distribution<double> uniform(0,1);
    for(unsigned leaves:{1U,2U,4U,8U,32U,64U,128U,1000U}) for(bool ladder:{false,true}) {
        if(ladder&&leaves>128) continue;
        const auto species=aioi::parse_newick(tree(0,leaves,ladder)+";",true);const auto n=species.nodes.size();
        std::vector<double> a(n),l(n),r(n),c(n);
        for(std::size_t i=0;i<n;++i) {a[i]=1+uniform(rng);c[i]=.1*uniform(rng)/static_cast<double>(n);if(!species.nodes[i].leaf()) {l[i]=.1*uniform(rng);r[i]=.1*uniform(rng);}}
        aioi::detail::TreeTransferSolve model(species,a,l,r,c);
        aioi::detail::LegacyTreeTransferSolve legacy(species,a,l,r,c);
        for(unsigned rep=0;rep<40;++rep) {
            std::vector<double> source(n);
            for(auto& value:source) value=rep==0?0:rep==1?-0.:rep==2?1:(uniform(rng)-.5)*(rep%3==0?1e-200:rep%3==1?1e100:1);
            const auto original=source,expected=legacy.solve(source,1e-12),checked=model.solve(source,1e-12);
            expect(exact(source,original),"Const solver modified RHS");expect(exact(checked,expected),"Const solver changed archived result bits");
            model.solve_inplace(source,1e-12);expect(exact(source,expected),"Inplace solver changed archived result bits");
            auto retry=original;bool old_failed=false,new_failed=false;
            try {legacy.solve(original,1e-30);}catch(const aioi::Error&) {old_failed=true;}
            try {model.solve_inplace(retry,1e-30);}catch(const aioi::Error&) {new_failed=true;expect(exact(retry,original),"Residual failure did not restore original RHS bits");++restored;}
            expect(old_failed==new_failed,"Residual acceptance criterion changed");
            expect(exact(model.solve(original,1e-12),expected),"Retry reused stale elimination/RHS scratch");
        }
        for(auto bad:std::vector<double>{std::numeric_limits<double>::infinity(),std::numeric_limits<double>::quiet_NaN()}) {
            std::vector<double> source(n,1);source[n/2]=bad;const auto original=source;bool caught=false;
            try {model.solve_inplace(source);}catch(const aioi::Error&) {caught=true;}
            expect(caught&&exact(source,original),"Nonfinite failure changed original RHS");
        }
        std::vector<double> source(n,1);const auto original=source;bool caught=false;
        try {model.solve_inplace(source,0);}catch(const aioi::Error&) {caught=true;}
        expect(caught&&exact(source,original),"Invalid tolerance changed RHS");
        expect(model.working_memory_bytes()==legacy.working_memory_bytes(),"Workspace added retained bytes");
    }
    expect(restored>100,"Insufficient genuine residual failures for restoration test");
    std::cout<<"Tree workspace checks="<<checks<<"; restored residual failures="<<restored<<"; archived bits and post-failure retries exact\n";
}catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 1;}}
