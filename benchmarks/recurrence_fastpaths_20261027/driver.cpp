// Fixed-work reconciliation/context timing; no claim of complete inference.
#include "aioi/search.hpp"
#include "aioi/timing.hpp"
#include <chrono>
#include <iomanip>
#include <iostream>
#include <stdexcept>

std::string topology(unsigned a,unsigned b,const std::string& prefix,bool comb) {
    if(b-a==1)return prefix+std::to_string(a);
    const auto m=comb?a+1:(a+b)/2;return "("+topology(a,m,prefix,comb)+","+topology(m,b,prefix,comb)+")";
}
int main(int argc,char** argv){try{
    if(argc!=13)throw std::runtime_error("species genes balanced|comb action count passes eta transfer rho inside_bytes entries timing");
    const unsigned ns=std::stoul(argv[1]),ng=std::stoul(argv[2]);const bool comb=std::string(argv[3])=="comb";
    const std::string action=argv[4];const auto count=std::stoull(argv[5]),passes=std::stoull(argv[6]);
    const double eta=std::stod(argv[7]),transfer=std::stod(argv[8]),rho=std::stod(argv[9]);
    const auto species=aioi::parse_newick(topology(0,ns,"S",comb)+";",true);
    const auto gene=aioi::parse_newick(topology(0,ng,"g",comb)+";",false);
    std::map<std::string,std::string> mapping;aioi::QualityResult quality;
    for(unsigned i=0;i<ns;++i)quality.species["S"+std::to_string(i)].detection=rho;
    for(unsigned i=0;i<ng;++i)mapping["g"+std::to_string(i)]="S"+std::to_string((i*11+3)%ns);
    aioi::InsideCacheBudget budget({std::stoull(argv[10]),std::stoull(argv[11])});
    aioi::TimingSession session(std::stoi(argv[12])!=0);aioi::TimingScope run(aioi::TimingPhase::run);
    std::vector<double> values;std::size_t working=0;aioi::ReconciliationCacheStatistics stats;
    const auto start=std::chrono::steady_clock::now();
    for(std::size_t pass=0;pass<passes;++pass){
        aioi::UndatedDtl model(species,quality,mapping,{.02,transfer,.3});
        std::vector<double> current{model.ascertainment_probability(),model.extinction_residual()};
        // Full extinction vectors are checked separately by verify.cpp; timing
        // reads bounded samples rather than adding an O(species) output copy.
        current.push_back(model.extinction().front());current.push_back(model.extinction().back());
        current.push_back(model.biological_extinction().front());current.push_back(model.biological_extinction().back());
        auto scan=[&](auto& producer){std::size_t seen=0;while(seen<count&&producer.next()){
            current.push_back(model.evaluate(producer.view(),eta).log_likelihood);++seen;}
            if(seen!=count)throw std::runtime_error("Insufficient candidates");};
        if(action=="roots"){aioi::RootInsideReuse scope(&model,gene);aioi::RootCandidates producer(gene);scan(producer);}
        else if(action=="nni"){aioi::NniCandidates producer(gene);scan(producer);}
        else if(action=="spr"){aioi::SprCandidates producer(gene,5);scan(producer);}
        else if(action=="cold"||action=="warm")for(std::size_t i=0;i<count;++i)current.push_back(model.evaluate(gene,eta).log_likelihood);
        else if(action!="context")throw std::runtime_error("Invalid action");
        if(pass&&values!=current)throw std::runtime_error("Unstable result");
        values=std::move(current);working=std::max(working,model.working_memory_bytes());stats=model.cache_statistics();
    }
    const auto seconds=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();run.finish();
    std::cout<<std::setprecision(17)<<"{\"seconds\":"<<seconds<<",\"working_bytes\":"<<working<<",\"values\":[";
    for(std::size_t i=0;i<values.size();++i){if(i)std::cout<<',';std::cout<<values[i];}
    std::cout<<"],\"cache\":{\"joins\":"<<stats.joins<<",\"subtree_hits\":"<<stats.subtree_hits<<",\"raw_hits\":"<<stats.raw_join_hits<<",\"entries\":"<<stats.entries<<",\"bytes\":"<<stats.bytes<<",\"clears\":"<<stats.clears<<",\"lru_evictions\":"<<stats.lru_evictions<<"},\"profile\":"<<session.json()<<"}\n";
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
