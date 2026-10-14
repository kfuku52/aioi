// Development-only fixed-rate root likelihood scan, with identical candidates.
#include "aioi/search.hpp"
#include "aioi/timing.hpp"
#include <chrono>
#include <iomanip>
#include <iostream>
#include <sys/resource.h>
namespace {
std::string balanced(const char* prefix,unsigned a,unsigned b) {
    if(b-a==1) return std::string(prefix)+std::to_string(a);const auto m=(a+b)/2;
    return "("+balanced(prefix,a,m)+","+balanced(prefix,m,b)+")";
}
}
int main(int argc,char** argv) {try {
    if(argc!=6) throw std::runtime_error("legacy|fast species genes root_limit profile(0|1)");
    const std::string policy=argv[1];if(policy!="legacy"&&policy!="fast") throw std::runtime_error("Unknown policy");
    const auto ns=static_cast<unsigned>(std::stoul(argv[2])),ng=static_cast<unsigned>(std::stoul(argv[3])),limit=static_cast<unsigned>(std::stoul(argv[4]));
    const auto s=aioi::parse_newick(balanced("S",0,ns)+";",true),g=aioi::parse_newick(balanced("g",0,ng)+";",false);
    aioi::QualityResult q;std::map<std::string,std::string> mapping;
    for(unsigned i=0;i<ns;++i) q.species["S"+std::to_string(i)].detection=.75+.03*(i%8);
    for(unsigned i=0;i<ng;++i) mapping["g"+std::to_string(i)]="S"+std::to_string((i*7)%ns);
    aioi::TimingSession session(std::stoi(argv[5])!=0);aioi::TimingScope run(aioi::TimingPhase::run);
    const auto start=std::chrono::steady_clock::now();aioi::UndatedDtl dtl(s,q,mapping,{.02,.01,.3},"uniform",true,true,true,aioi::RecipientAggregation::explicit_sum,aioi::ReferenceSolve::scalar,policy=="legacy"?aioi::OptimizedRecipients::legacy:aioi::OptimizedRecipients::positive_exceptions);
    const auto prepared=std::chrono::steady_clock::now();double best=-std::numeric_limits<double>::infinity(),sum=0;std::size_t count=0,peak=0;
    {
        aioi::RootInsideReuse reuse(&dtl,g);aioi::RootCandidates roots(g);
        while(count<limit&&roots.next()) {const auto score=dtl.evaluate(roots.tree(),.3);sum+=score.log_likelihood;best=std::max(best,score.log_likelihood);++count;peak=std::max(peak,dtl.working_memory_bytes());}
    }
    const auto end=std::chrono::steady_clock::now();const auto stats=dtl.cache_statistics();run.finish();rusage rss{};getrusage(RUSAGE_SELF,&rss);
    std::cout<<std::setprecision(17)<<"{\"kind\":\"fixed_rate_root_likelihood_no_sequence_or_final_verification\",\"policy\":\""<<policy<<"\",\"species\":"<<ns<<",\"genes\":"<<ng
        <<",\"root_limit\":"<<limit<<",\"evaluations\":"<<count<<",\"best_log_likelihood\":"<<best<<",\"sum_log_likelihood\":"<<sum
        <<",\"joins\":"<<stats.joins<<",\"directional_hits\":"<<stats.directional_hits<<",\"directional_peak_bytes\":"<<stats.directional_peak_bytes
        <<",\"setup_seconds\":"<<std::chrono::duration<double>(prepared-start).count()<<",\"score_seconds\":"<<std::chrono::duration<double>(end-prepared).count()
        <<",\"peak_working_bytes\":"<<peak<<",\"released_working_bytes\":"<<dtl.working_memory_bytes()<<",\"peak_rss_bytes\":"<<rss.ru_maxrss
#ifndef __APPLE__
        *1024ULL
#endif
        <<",\"profile\":"<<session.json()<<"}\n";
}catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
