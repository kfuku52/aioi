// Development-only fixed-work kernel. Also compile this exact file against the
// frozen previous core, without AIOI_SOLVER_PROFILE, for a bitwise comparison.
#include "aioi/reconciliation.hpp"
#include "aioi/search.hpp"
#ifdef AIOI_SOLVER_PROFILE
#include "aioi/timing.hpp"
#endif
#include <bit>
#include <chrono>
#include <iomanip>
#include <iostream>
#include <sys/resource.h>
namespace {
std::string balanced(const char* prefix,unsigned begin,unsigned end) {
    if(end-begin==1) return std::string(prefix)+std::to_string(begin);
    const auto mid=(begin+end)/2;return "("+balanced(prefix,begin,mid)+","+balanced(prefix,mid,end)+")";
}
}
int main(int argc,char** argv) {try {
    if(argc!=6) throw std::runtime_error("species genes repeats roots profile(0|1)");
    const auto ns=static_cast<unsigned>(std::stoul(argv[1])),ng=static_cast<unsigned>(std::stoul(argv[2]));
    const auto repeats=static_cast<unsigned>(std::stoul(argv[3])),root_limit=static_cast<unsigned>(std::stoul(argv[4]));
#ifdef AIOI_SOLVER_PROFILE
    aioi::TimingSession session(std::stoi(argv[5])!=0);aioi::TimingScope run(aioi::TimingPhase::run);
#endif
    const auto s=aioi::parse_newick(balanced("S",0,ns)+";",true),g=aioi::parse_newick(balanced("g",0,ng)+";",false);
    aioi::QualityResult q;std::map<std::string,std::string> mapping;
    for(unsigned i=0;i<ns;++i) q.species["S"+std::to_string(i)].detection=.75+.03*(i%8);
    for(unsigned i=0;i<ng;++i) mapping["g"+std::to_string(i)]="S"+std::to_string((i*7)%ns);
    auto dtl=std::make_unique<aioi::UndatedDtl>(s,q,mapping,aioi::DtlParameters{.02,.01,.3});
    std::uint64_t checksum=1469598103934665603ULL;std::size_t evaluations=0,joins=0;std::vector<double> samples;
    auto digest=[&](double value) {checksum^=std::bit_cast<std::uint64_t>(value);checksum*=1099511628211ULL;};
    for(unsigned repeat=0;repeat<=repeats;++repeat) {
        // Rebuild numeric state but share only the immutable context. First
        // repeat is a warmup; recorded loops include generation setup.
        const auto start=std::chrono::steady_clock::now();dtl=dtl->with_parameters({.02,.01,.3});
        for(double eta:{0.,.3,.6,.3}) {
            aioi::RootCandidates roots(g);unsigned count=0;
            while(count<root_limit&&roots.next()) {
                const auto score=dtl->evaluate(roots.tree(),eta);digest(score.log_unconditional);digest(score.log_ascertainment_correction);digest(score.log_likelihood);
                ++evaluations;joins+=score.bilinear_operations;++count;
            }
        }
        const auto seconds=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();if(repeat) samples.push_back(seconds);
    }
    const auto stats=dtl->linear_solver_statistics();rusage rss{};getrusage(RUSAGE_SELF,&rss);
    std::cout<<std::setprecision(17)<<"{\"species\":"<<ns<<",\"genes\":"<<ng<<",\"evaluations\":"<<evaluations<<",\"joins\":"<<joins<<",\"checksum\":"<<checksum<<",\"samples_seconds\":[";
    for(std::size_t i=0;i<samples.size();++i) {if(i) std::cout<<',';std::cout<<samples[i];}
    std::cout<<"],\"last_generation_solves\":{\"iterative\":"<<stats.iterative<<",\"dense\":"<<stats.dense<<",\"triangular\":"<<stats.triangular<<",\"max_iterations\":"<<stats.max_iterations<<"},\"working_bytes\":"<<dtl->working_memory_bytes()<<",\"peak_rss_bytes\":"<<rss.ru_maxrss
#ifndef __APPLE__
        *1024ULL
#endif
        <<",\"profile\":";
#ifdef AIOI_SOLVER_PROFILE
    run.finish();std::cout<<session.json();
#else
    std::cout<<"null";
#endif
    std::cout<<"}\n";
}catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
