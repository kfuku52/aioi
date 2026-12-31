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
// Exercise the native solver on a deep layout without changing the CLI's
// intentional Newick nesting limit. Construct parent/child links directly.
aioi::Tree native_ladder(unsigned leaves) {
    aioi::Tree result;result.nodes.push_back({"s0",{},{},{}});
    for(unsigned i=1;i<leaves;++i) {
        const auto child=result.nodes.size();result.nodes.push_back({"s"+std::to_string(i),{},{},{}});
        const auto parent=result.nodes.size();result.nodes.push_back({{}, {}, {result.root,child}, {}});
        result.nodes[result.root].parent=parent;result.nodes[child].parent=parent;result.root=parent;
    }
    return result;
}
aioi::Tree reversed_ids(const aioi::Tree& source) {
    auto result=source;const auto n=source.nodes.size();result.root=n-1-source.root;
    for(std::size_t i=0;i<n;++i) {
        auto node=source.nodes[i];
        if(node.parent) node.parent=n-1-*node.parent;
        for(auto& child:node.children) child=n-1-child;
        result.nodes[n-1-i]=std::move(node);
    }
    return result;
}
void check_residual_boundary(const aioi::detail::LegacyTreeTransferSolve& reference,
                             const aioi::detail::TreeTransferSolve& solver,
                             const std::vector<double>& source,const std::vector<double>& expected) {
    auto reference_accepts=[&](double tolerance) {
        try {reference.solve(source,tolerance);return true;}
        catch(const aioi::Error& error) {
            if(std::string(error.what())!="Tree-transfer linear solve residual exceeds tolerance") throw;
            return false;
        }
    };
    double fail=1e-30,pass=1e-12;
    expect(!reference_accepts(fail)&&reference_accepts(pass),"Failed to bracket the reference residual");
    while(std::nextafter(fail,pass)!=pass) {
        const double middle=fail+(pass-fail)/2;
        if(reference_accepts(middle)) pass=middle;else fail=middle;
    }
    auto result=source;
    bool rejected=false;
    try {solver.solve_inplace(result,fail);}
    catch(const aioi::Error& error) {rejected=std::string(error.what())=="Tree-transfer linear solve residual exceeds tolerance";}
    expect(rejected&&exact(result,source),"Solver accepted the last failing tolerance or changed the RHS");
    solver.solve_inplace(result,pass);
    expect(exact(result,expected),"Solver missed the first passing tolerance after rollback");
}
void check_interleaved_residuals() {
    // Both leaf/fork orientations occur. In particular the residual must
    // start from rounded leaf results after other uses of the same scratch.
    const auto species=reversed_ids(aioi::parse_newick("((A,(B,C)),((D,E),F));",true));
    const auto n=species.nodes.size();
    std::vector<double> a(n,.91),l(n,.12),r(n,.07),c(n,.003),rhs(n);
    for(std::size_t i=0;i<n;++i) rhs[i]=(i%2 ? -1. : 1.)/(i+1.);
    aioi::detail::TreeTransferSolve solver(species,a,l,r,c);
    aioi::detail::LegacyTreeTransferSolve reference(species,a,l,r,c);
    const auto expected=reference.solve(rhs,1e-12);
    for(unsigned i=0;i<2;++i) {
        const auto witness=solver.positive_witness(1e-12);
        solver.solve_transposed(witness);
        check_residual_boundary(reference,solver,rhs,expected);
        std::vector<double> zeros(n,-0.);
        const auto empty=reference.solve(zeros,1e-12);
        solver.solve_inplace(zeros,1e-12);
        expect(exact(zeros,empty),"Previous solve leaked into a zero RHS");
    }
}
}
int main() {try {
    check_interleaved_residuals();
    std::mt19937_64 rng(2026101607);std::uniform_real_distribution<double> uniform(0,1);
    for(unsigned leaves:{1U,2U,4U,8U,32U,64U,128U,1000U}) for(bool ladder:{false,true}) for(bool reverse:{false,true}) {
        const auto parsed=ladder&&leaves>128?native_ladder(leaves):aioi::parse_newick(tree(0,leaves,ladder)+";",true);
        const auto species=reverse?reversed_ids(parsed):parsed;const auto n=species.nodes.size();
        std::vector<double> a(n),l(n),r(n),c(n);
        for(std::size_t i=0;i<n;++i) {a[i]=1+uniform(rng);c[i]=.1*uniform(rng)/static_cast<double>(n);if(!species.nodes[i].leaf()) {l[i]=.1*uniform(rng);r[i]=.1*uniform(rng);}}
        aioi::detail::TreeTransferSolve model(species,a,l,r,c);
        aioi::detail::LegacyTreeTransferSolve legacy(species,a,l,r,c);
        for(unsigned rep=0;rep<40;++rep) {
            std::vector<double> source(n);
            for(auto& value:source) value=rep==0?0:rep==1?-0.:rep==2?1:(uniform(rng)-.5)*(rep%3==0?1e-200:rep%3==1?1e100:1);
            const auto original=source,expected=legacy.solve(source,1e-12),checked=model.solve(source,1e-12);
            if(leaves==1000 && rep==5) check_residual_boundary(legacy,model,original,expected);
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
        expect(model.working_memory_bytes()<legacy.working_memory_bytes(),"Compact sweeps/dead scratch reuse did not reduce retained bytes");
    }
    expect(restored>100,"Insufficient genuine residual failures for restoration test");
    std::cout<<"Tree workspace checks="<<checks<<"; restored residual failures="<<restored<<"; archived bits and post-failure retries exact\n";
}catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 1;}}
