// Fixed positive-transfer reconciliation work, independent of eta optimization.
#include "aioi/search.hpp"
#include "aioi/timing.hpp"
#include <chrono>
#include <iomanip>
#include <iostream>
#include <stdexcept>

std::string topology(unsigned first,unsigned last,const std::string& prefix,bool comb) {
    if(last-first==1) return prefix+std::to_string(first);
    const auto mid=comb?first+1:(first+last)/2;
    return "("+topology(first,mid,prefix,comb)+","+topology(mid,last,prefix,comb)+")";
}
int main(int argc,char** argv) {try {
    if(argc!=12) throw std::runtime_error("species genes balanced|comb roots|nni|spr count passes eta transfer inside_bytes inside_entries timing");
    const unsigned ns=std::stoul(argv[1]),ng=std::stoul(argv[2]);
    const bool comb=std::string(argv[3])=="comb";
    const std::string kind=argv[4];
    const auto count=std::stoull(argv[5]),passes=std::stoull(argv[6]);
    const double eta=std::stod(argv[7]),transfer=std::stod(argv[8]);
    const auto species=aioi::parse_newick(topology(0,ns,"S",comb)+";",true);
    const auto gene=aioi::parse_newick(topology(0,ng,"g",comb)+";",false);
    std::map<std::string,std::string> mapping;aioi::QualityResult quality;
    for(unsigned i=0;i<ns;++i) quality.species["S"+std::to_string(i)].detection=.7+.03*(i%8);
    for(unsigned i=0;i<ng;++i) mapping["g"+std::to_string(i)]="S"+std::to_string((i*11+3)%ns);
    aioi::InsideCacheBudget budget({std::stoull(argv[9]),std::stoull(argv[10])});
    aioi::TimingSession session(std::stoi(argv[11])!=0);aioi::TimingScope run(aioi::TimingPhase::run);
    std::vector<double> values;std::size_t working=0;
    aioi::ReconciliationCacheStatistics stats;
    const auto started=std::chrono::steady_clock::now();
    for(std::size_t pass=0;pass<passes;++pass) {
        aioi::UndatedDtl model(species,quality,mapping,{.02,transfer,.3});
        std::vector<double> current;
        auto scan=[&](auto& producer) {
            std::size_t seen=0;
            while(seen<count&&producer.next()) {
                current.push_back(model.evaluate(producer.view(),eta).log_likelihood);++seen;
            }
            if(seen!=count) throw std::runtime_error("Insufficient candidates");
        };
        if(kind=="roots") {aioi::RootInsideReuse reuse(&model,gene);aioi::RootCandidates producer(gene);scan(producer);}
        else if(kind=="nni") {aioi::NniCandidates producer(gene);scan(producer);}
        else if(kind=="spr") {aioi::SprCandidates producer(gene,5);scan(producer);}
        else throw std::runtime_error("Unknown workload");
        if(pass&&values!=current) throw std::runtime_error("Unstable scores");
        values=std::move(current);working=std::max(working,model.working_memory_bytes());stats=model.cache_statistics();
    }
    const double seconds=std::chrono::duration<double>(std::chrono::steady_clock::now()-started).count();run.finish();
    std::cout<<std::setprecision(17)<<"{\"seconds\":"<<seconds<<",\"working_bytes\":"<<working<<",\"scores\":[";
    for(std::size_t i=0;i<values.size();++i) {if(i) std::cout<<',';std::cout<<values[i];}
    std::cout<<"],\"cache\":{\"joins\":"<<stats.joins<<",\"subtree_hits\":"<<stats.subtree_hits<<",\"raw_hits\":"<<stats.raw_join_hits<<",\"clears\":"<<stats.clears<<",\"entries\":"<<stats.entries<<",\"bytes\":"<<stats.bytes<<",\"lru_evictions\":"<<stats.lru_evictions<<"},\"profile\":"<<session.json()<<"}\n";
}catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
