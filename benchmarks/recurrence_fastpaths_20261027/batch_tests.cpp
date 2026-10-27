#include "aioi/detail/tree_transfer_solve.hpp"
#include "aioi/error.hpp"
#include <bit>
#include <cmath>
#include <iostream>
#include <limits>
#include <random>
#include <stdexcept>

namespace {
std::size_t checks=0,accepted=0,rejected=0;
void expect(bool ok,const char* text){++checks;if(!ok)throw std::runtime_error(text);}
std::string topology(unsigned a,unsigned b){if(b-a==1)return "S"+std::to_string(a);const auto m=(a+b)/2;return "("+topology(a,m)+","+topology(m,b)+")";}
bool bits(const std::vector<std::vector<double>>& a,const std::vector<std::vector<double>>& b){
    if(a.size()!=b.size())return false;
    for(std::size_t k=0;k<a.size();++k){if(a[k].size()!=b[k].size())return false;
        for(std::size_t i=0;i<a[k].size();++i)if(std::bit_cast<std::uint64_t>(a[k][i])!=std::bit_cast<std::uint64_t>(b[k][i]))return false;}
    return true;
}
}
int main(){try{
    std::mt19937_64 rng(2026102709);
    for(unsigned ns:{1U,2U,4U,32U,128U,1000U}){
        const auto tree=aioi::parse_newick(topology(0,ns)+";",true);const auto n=tree.nodes.size();
        for(double coupling:{.02,.2,.9,.9999999}){
            if(coupling>.8&&ns!=2)continue;
            std::vector<double> a(n,coupling>.8?1.1:1.3),l(n,0),r(n,0),c(n,coupling/n);
            for(std::size_t i=0;i<n;++i){if(!tree.nodes[i].leaf())l[i]=r[i]=.05;if(coupling>.8)c[i]=tree.nodes[i].leaf()?coupling*1.1:0;}
            aioi::detail::TreeTransferSolve solver(tree,a,l,r,c);
            for(unsigned width:{1U,4U,8U})for(unsigned kind=0;kind<7;++kind){
                std::vector<std::vector<double>> source(width,std::vector<double>(n));
                for(auto& b:source)for(auto& x:b)x=kind==6?.3:kind==0?0:std::ldexp(static_cast<double>(static_cast<int>(rng()%99)-49)/51,kind==1?-900:kind==2?800:0);
                if(kind==4)source.back().back()=std::numeric_limits<double>::infinity();
                if(kind==5)source.back().back()=std::numeric_limits<double>::quiet_NaN();
                const auto snapshot=source;
                for(double tolerance:{1e-10,1e-12,1e-16,1e-30}){
                    std::vector<std::vector<double>> scalar,batch;bool scalar_ok=true,batch_ok=true;
                    try{for(const auto& b:source)scalar.push_back(solver.solve(b,tolerance));}catch(const aioi::Error&){scalar_ok=false;}
                    try{batch=solver.solve_many(source,tolerance);}catch(const aioi::Error&){batch_ok=false;}
                    expect(scalar_ok==batch_ok,"Batched residual acceptance differs from scalar");
                    if(scalar_ok){expect(bits(scalar,batch),"Batched returned bits differ");++accepted;}else ++rejected;
                    expect(bits(source,snapshot),"Batched failure or success mutated input RHS");
                    if(scalar_ok&&kind==3&&tolerance==1e-10) {
                        auto copied=solver;auto assigned=solver;assigned=copied;assigned=assigned;
                        expect(bits(copied.solve_many(source,tolerance),scalar),"Copied solver changed batch result");
                        expect(bits(assigned.solve_many(source,tolerance),scalar),"Assigned solver changed batch result");
                        auto moved=std::move(copied);
                        expect(bits(moved.solve_many(source,tolerance),scalar),"Moved solver changed batch result");
                    }
#if AIOI_TEST_BATCH_OWNED
                    auto owned=source;bool owned_ok=true;
                    try{solver.solve_many_inplace(owned,tolerance);}catch(const aioi::Error&){owned_ok=false;}
                    expect(owned_ok==scalar_ok,"Owned batch residual acceptance differs");
                    expect(owned_ok?bits(owned,scalar):bits(owned,snapshot),"Owned batch changed result bits or failed to restore input");
#endif
                }
            }
            expect(solver.solve_many({}).empty(),"Empty batch not empty");
            bool refused=false;try{solver.solve_many(std::vector<std::vector<double>>(9,std::vector<double>(n)));}catch(const aioi::Error&){refused=true;}
            expect(refused,"Oversized batch accepted");
            refused=false;try{solver.solve_many({std::vector<double>(n+1)});}catch(const aioi::Error&){refused=true;}
            expect(refused,"Malformed batch RHS accepted");
        }
    }
    std::cout<<"Tree batch checks="<<checks<<" accepted="<<accepted<<" rejected="<<rejected<<"; exact scalar outputs, residual acceptance, immutable input and recovery verified\n";
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
