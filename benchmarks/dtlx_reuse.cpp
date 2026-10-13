// Fixed-work CPU benchmark, not an inference accuracy experiment. Compile the
// same file against the archived core without AIOI_REUSE_CONTEXT for comparison.
#include "aioi/reconciliation.hpp"
#include "aioi/search.hpp"
#include <chrono>
#include <iomanip>
#include <iostream>
#include <sys/resource.h>

namespace {
std::string balanced(const std::vector<std::string>& leaves,std::size_t a,std::size_t b) {
    if(b-a==1) return leaves[a];const auto m=(a+b)/2;return "("+balanced(leaves,a,m)+","+balanced(leaves,m,b)+")";
}
}
int main() {try {
    std::cout<<std::setprecision(17)<<"{\"kind\":\"fixed_work_reconciliation_only_not_inference\",\"threads\":1,\"cases\":[";bool comma=false;
    for(const auto [ns,ng]:{std::pair{8u,16u},std::pair{32u,32u},std::pair{50u,100u},std::pair{128u,128u}}) {
        std::vector<std::string> species,genes;std::map<std::string,std::string> mapping;aioi::QualityResult quality;
        for(unsigned i=0;i<ns;++i) {species.push_back("S"+std::to_string(i));quality.species[species.back()].detection=.7+.03*(i%8);}
        for(unsigned i=0;i<ng;++i) {genes.push_back("g"+std::to_string(i));mapping[genes.back()]=species[(i*7)%ns];}
        const auto s=aioi::parse_newick(balanced(species,0,ns)+";",true);auto g=aioi::parse_newick(balanced(genes,0,ng)+";",false);
        const auto roots=aioi::root_candidates(g);double sink=0;std::vector<double> seconds;std::size_t joins=0;
        for(unsigned repeat=0;repeat<6;++repeat) {
            const auto begin=std::chrono::steady_clock::now();
            auto dtl=std::make_unique<aioi::UndatedDtl>(s,quality,mapping,aioi::DtlParameters{.08,.04,.15});
            for(unsigned rate=0;rate<4;++rate) {
                const aioi::DtlParameters p{.08+.002*rate,rate%3?.04:0,.15+.003*rate};
#ifdef AIOI_REUSE_CONTEXT
                dtl=dtl->with_parameters(p);
#else
                dtl=std::make_unique<aioi::UndatedDtl>(s,quality,mapping,p);
#endif
                // Repeat with another eta and revisit earlier roots, exercising
                // F, raw-B and leaf reuse without repeated full-tree hit timing.
                for(double eta:{0.,.3,.6,.3}) for(unsigned r=0;r<8;++r) {
                    const auto result=dtl->evaluate(roots[(r*17)%roots.size()],eta);sink+=result.log_likelihood;if(repeat) joins+=result.bilinear_operations;
                }
            }
            const auto elapsed=std::chrono::duration<double>(std::chrono::steady_clock::now()-begin).count();if(repeat) seconds.push_back(elapsed);
        }
        if(comma) std::cout<<",";comma=true;std::cout<<"{\"species\":"<<ns<<",\"genes\":"<<ng<<",\"work_evaluations_per_repeat\":128,\"samples_seconds\":[";
        for(std::size_t i=0;i<seconds.size();++i) {if(i) std::cout<<",";std::cout<<seconds[i];}
        std::cout<<"],\"bilinear_operations_five_repeats\":"<<joins<<",\"checksum_six_repeats\":"<<sink<<"}";
    }
    rusage usage{};getrusage(RUSAGE_SELF,&usage);std::cout<<"],\"peak_rss_bytes\":"<<usage.ru_maxrss
#ifndef __APPLE__
        *1024ULL
#endif
        <<"}\n";
}catch(const std::exception& error) {std::cerr<<error.what()<<"\n";return 1;}}
