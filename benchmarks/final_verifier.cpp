// Independent final-reconciliation kernel. Both explicit and positive policies
// retain fresh E/certificates, full uncached X1 recurrence, pivoted LU/residuals.
#include "aioi/reconciliation.hpp"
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
    if(argc!=5) throw std::runtime_error("policy(explicit|positive|batch) species genes profile(0|1)");
    const std::string policy=argv[1];if(policy!="explicit"&&policy!="positive"&&policy!="batch") throw std::runtime_error("Unknown policy");
    const auto ns=static_cast<unsigned>(std::stoul(argv[2])),ng=static_cast<unsigned>(std::stoul(argv[3]));
    const auto s=aioi::parse_newick(balanced("S",0,ns)+";",true),g=aioi::parse_newick(balanced("g",0,ng)+";",false);
    aioi::QualityResult q;std::map<std::string,std::string> mapping;
    for(unsigned i=0;i<ns;++i) q.species["S"+std::to_string(i)].detection=.75+.03*(i%8);
    for(unsigned i=0;i<ng;++i) mapping["g"+std::to_string(i)]="S"+std::to_string((i*7)%ns);
    aioi::TimingSession session(std::stoi(argv[4])!=0);aioi::TimingScope run(aioi::TimingPhase::run);
    const auto start=std::chrono::steady_clock::now();aioi::TimingScope setup(aioi::TimingPhase::verification_reconciliation_setup);
    aioi::UndatedDtl dtl(s,q,mapping,{.02,.01,.3},"uniform",true,false,false,policy=="explicit"?aioi::RecipientAggregation::explicit_sum:aioi::RecipientAggregation::positive_subtrees,policy=="batch"?aioi::ReferenceSolve::batched:aioi::ReferenceSolve::scalar);
    setup.finish();const auto prepared=std::chrono::steady_clock::now();aioi::TimingScope scoring(aioi::TimingPhase::verification_scoring);
    const auto score=dtl.evaluate(g,.3);scoring.finish();const auto end=std::chrono::steady_clock::now();const auto stats=dtl.linear_solver_statistics();run.finish();
    rusage rss{};getrusage(RUSAGE_SELF,&rss);
    std::cout<<std::setprecision(17)<<"{\"kind\":\"uncached_independent_reconciliation_no_sequence_or_search\",\"policy\":\""<<policy<<"\",\"species\":"<<ns<<",\"genes\":"<<ng
        <<",\"log_likelihood\":"<<score.log_likelihood<<",\"log_unconditional\":"<<score.log_unconditional<<",\"ascertainment_correction\":"<<score.log_ascertainment_correction
        <<",\"joins\":"<<score.bilinear_operations<<",\"dense_solves\":"<<stats.dense<<",\"iterative_solves\":"<<stats.iterative
        <<",\"setup_seconds\":"<<std::chrono::duration<double>(prepared-start).count()<<",\"score_seconds\":"<<std::chrono::duration<double>(end-prepared).count()
        <<",\"working_bytes\":"<<dtl.working_memory_bytes()<<",\"peak_rss_bytes\":"<<rss.ru_maxrss
#ifndef __APPLE__
        *1024ULL
#endif
        <<",\"profile\":"<<session.json()<<"}\n";
}catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
