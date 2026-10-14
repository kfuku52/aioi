// Fixed-work history/replay and summed-reference timing. Never a complete
// inference-convergence benchmark; link this same source against both cores.
#include "aioi/history.hpp"
#include "aioi/reconciliation.hpp"
#include "aioi/sha256.hpp"
#include <chrono>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <sys/resource.h>

namespace {
std::string tree(const std::vector<std::string>& leaves,std::size_t a,std::size_t b,bool ladder) {
    if(b-a==1)return leaves[a];
    const auto m=ladder?b-1:(a+b)/2;
    return "("+tree(leaves,a,m,ladder)+","+tree(leaves,m,b,ladder)+")";
}
double elapsed(std::chrono::steady_clock::time_point start) {
    return std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
}
void samples(const std::vector<double>& values) {
    std::cout<<'[';for(std::size_t i=0;i<values.size();++i){if(i)std::cout<<',';std::cout<<values[i];}std::cout<<']';
}
}
int main(int argc,char** argv)try {
    if(argc!=7)throw std::runtime_error("history|summed species genes balanced|ladder DL|DTL|DTLX repeats");
    const std::string mode=argv[1],shape=argv[4],model=argv[5];
    const auto ns=std::stoul(argv[2]),ng=std::stoul(argv[3]),repeats=std::stoul(argv[6]);
    if(ns<2||ng<ns||ns>128||ng>256||repeats<1||repeats>20||
       (mode!="history"&&mode!="summed")||(shape!="balanced"&&shape!="ladder")||
       (model!="DL"&&model!="DTL"&&model!="DTLX"))throw std::runtime_error("Invalid fixed-work benchmark case");
    std::vector<std::string> species,genes;std::map<std::string,std::string> mapping;aioi::QualityResult quality;
    for(std::size_t i=0;i<ns;++i){species.push_back("S"+std::to_string(i));quality.species[species.back()].detection=.7+.03*static_cast<double>(i%8);}
    for(std::size_t i=0;i<ng;++i){genes.push_back("g"+std::to_string(i));mapping[genes.back()]=species[(i*7)%ns];}
    const auto s=aioi::parse_newick(tree(species,0,ns,shape=="ladder")+";",true);
    const auto g=aioi::parse_newick(tree(genes,0,ng,shape=="ladder")+";",false);
    const aioi::DtlParameters rates{.08,model=="DL"?0:.04,.15};const double eta=model=="DTLX"?.3:0;
    std::vector<double> primary,secondary,total;double score=0,replayed=0;std::string digest;
    for(std::size_t repeat=0;repeat<=repeats;++repeat){
        const auto begin=std::chrono::steady_clock::now();double first=0,second=0;
        if(mode=="history"){
            const auto history=aioi::traceback_history(s,quality,mapping,rates,"uniform",true,g,eta);
            first=elapsed(begin);const auto replay_begin=std::chrono::steady_clock::now();
            const auto replay=aioi::replay_history(s,quality,mapping,rates,"uniform",true,g,eta,history);
            second=elapsed(replay_begin);score=history.log_weight;replayed=replay.log_weight;
            const auto current=aioi::sha256(aioi::history_document_json(s,g,history,rates,"uniform",true,eta,model));
            if(!digest.empty()&&digest!=current)throw std::runtime_error("History output changed between repeats");digest=current;
            if(std::abs(score-replayed)>1e-8)throw std::runtime_error("History/replay discrepancy");
        }else{
            aioi::UndatedDtl dtl(s,quality,mapping,rates,"uniform",true,false,false,aioi::RecipientAggregation::positive_subtrees,aioi::ReferenceSolve::batched);
            first=elapsed(begin);const auto scoring_begin=std::chrono::steady_clock::now();
            const auto result=dtl.evaluate(g,eta);second=elapsed(scoring_begin);score=result.log_likelihood;replayed=score;
        }
        if(repeat){primary.push_back(first);secondary.push_back(second);total.push_back(first+second);}
    }
    rusage usage{};getrusage(RUSAGE_SELF,&usage);
    std::cout<<std::setprecision(17)<<"{\"mode\":\""<<mode<<"\",\"species\":"<<ns<<",\"genes\":"<<ng<<",\"shape\":\""<<shape<<"\",\"model\":\""<<model<<"\",\"warmups\":1,\"samples_seconds\":";
    samples(total);std::cout<<",\"primary_seconds\":";samples(primary);std::cout<<",\"secondary_seconds\":";samples(secondary);
    std::cout<<",\"score\":"<<score<<",\"replayed\":"<<replayed<<",\"document_sha256\":\""<<digest<<"\",\"peak_rss_bytes\":"<<usage.ru_maxrss
#ifndef __APPLE__
    *1024ULL
#endif
    <<"}\n";
}catch(const std::exception& error){std::cerr<<error.what()<<'\n';return 1;}
