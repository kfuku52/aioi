// Scalar/batched tree solve audit and identical-count timing.
#include "aioi/detail/tree_transfer_solve.hpp"
#include "aioi/error.hpp"
#include <bit>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <limits>
#include <random>
#include <stdexcept>

std::string topology(unsigned a,unsigned b,bool comb){if(b-a==1)return "S"+std::to_string(a);const auto m=comb?a+1:(a+b)/2;return "("+topology(a,m,comb)+","+topology(m,b,comb)+")";}
std::vector<std::vector<double>> solve(aioi::detail::TreeTransferSolve& solver,const std::vector<std::vector<double>>& sources,double tol){
#ifdef AIOI_BATCH_SOLVER
    auto out=sources;
    try{solver.solve_many_inplace(out,tol);}catch(const aioi::Error&){
        bool restored=out.size()==sources.size();
        for(std::size_t k=0;k<out.size()&&restored;++k){restored=out[k].size()==sources[k].size();
            for(std::size_t i=0;i<out[k].size()&&restored;++i)restored=std::bit_cast<std::uint64_t>(out[k][i])==std::bit_cast<std::uint64_t>(sources[k][i]);}
        if(!restored)throw std::runtime_error("Owned batch failed to restore original RHS bits");throw;
    }
    return out;
#else
    std::vector<std::vector<double>> out;out.reserve(sources.size());for(const auto& b:sources)out.push_back(solver.solve(b,tol));return out;
#endif
}
int main(int argc,char** argv){try{
    if(argc==2&&std::string(argv[1])=="verify"){
        std::mt19937_64 rng(2026102709);std::size_t records=0,accepted=0,rejected=0;
        for(unsigned ns:{1U,2U,4U,32U,50U,128U,1000U})for(bool comb:{false,true}){
            if(comb&&ns>128)continue;const auto t=aioi::parse_newick(topology(0,ns,comb)+";",true);const auto n=t.nodes.size();
            for(double coupling:{.0001,.02,.2,.9,.999,.9999999}){
                if(coupling>.8&&ns!=2)continue;
                std::vector<double> a(n,1.3),l(n,0),r(n,0),c(n,coupling/n);
                for(std::size_t i=0;i<n;++i)if(!t.nodes[i].leaf())l[i]=r[i]=.05;
                if(coupling>.8){a.assign(n,1.1);for(std::size_t i=0;i<n;++i)c[i]=t.nodes[i].leaf()?coupling*1.1:0;}
                aioi::detail::TreeTransferSolve solver(t,a,l,r,c);
                for(unsigned width:{1U,4U,8U})for(unsigned kind=0;kind<7;++kind){
                    std::vector<std::vector<double>> rhs(width,std::vector<double>(n));
                    for(auto& b:rhs)for(auto& x:b)x=kind==0?0:kind==1?1:kind==2?std::ldexp(static_cast<double>(static_cast<int>(rng()%99)-49),-900):kind==3?std::ldexp(static_cast<double>(static_cast<int>(rng()%99)-49),800):static_cast<double>(static_cast<int>(rng()%99)-49)/51;
                    if(kind>=5)rhs.back().back()=kind==5?std::numeric_limits<double>::infinity():std::numeric_limits<double>::quiet_NaN();
                    for(double tol:{1e-10,1e-12,1e-16,1e-30}){try{
                        const auto out=solve(solver,rhs,tol);std::cout<<"ok ";++accepted;
                        for(const auto& b:out)for(double x:b){std::cout<<std::bit_cast<std::uint64_t>(x)<<' ';++records;}
                    }catch(const aioi::Error& e){std::cout<<"rejected "<<static_cast<int>(e.code())<<' ';++rejected;}}
                }
            }
        }
        std::cout<<"\nrecords="<<records<<" accepted="<<accepted<<" rejected="<<rejected<<'\n';return 0;
    }
    if(argc!=5)throw std::runtime_error("species width batches balanced|comb, or verify");
    const unsigned ns=std::stoul(argv[1]),width=std::stoul(argv[2]),batches=std::stoul(argv[3]);
    if(!width||width>8)throw std::runtime_error("Invalid width");
    const auto t=aioi::parse_newick(topology(0,ns,std::string(argv[4])=="comb")+";",true);const auto n=t.nodes.size();
    std::vector<double> a(n,1.3),l(n,0),r(n,0),c(n,.02/n);for(std::size_t i=0;i<n;++i)if(!t.nodes[i].leaf())l[i]=r[i]=.05;
    aioi::detail::TreeTransferSolve solver(t,a,l,r,c);
    std::vector<std::vector<double>> rhs(width,std::vector<double>(n));for(unsigned k=0;k<width;++k)for(std::size_t i=0;i<n;++i)rhs[k][i]=.1+static_cast<double>((i*7+k*11)%97)/101;
    auto warm=solve(solver,rhs,1e-12);double sum=0;
    const auto started=std::chrono::steady_clock::now();for(unsigned rep=0;rep<batches;++rep){const auto x=solve(solver,rhs,1e-12);sum+=x.back().back();}
    const auto seconds=std::chrono::duration<double>(std::chrono::steady_clock::now()-started).count();
    std::cout<<std::setprecision(17)<<"{\"seconds\":"<<seconds<<",\"checksum\":"<<sum<<",\"solves\":"<<width*batches<<",\"working_bytes\":"<<solver.working_memory_bytes()<<"}\n";
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
