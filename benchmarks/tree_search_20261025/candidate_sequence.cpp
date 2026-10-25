// Development-only fixed-work candidate scans. Compile against either revision.
#include "aioi/search.hpp"
#include "aioi/timing.hpp"
#include <bit>
#include <chrono>
#include <cstdint>
#include <iostream>
#include <iomanip>

namespace {
std::string balanced(unsigned first,unsigned last) {
    if(last-first==1) return "g"+std::to_string(first)+":0.1";
    const auto mid=(first+last)/2;
    return "("+balanced(first,mid)+","+balanced(mid,last)+"):0.1";
}
template<class Producer>
void scan(Producer& producer,aioi::SequenceLikelihood& sequence,std::size_t limit,std::uint64_t& hash,std::size_t& count) {
    std::size_t visited=0;
    while(visited<limit&&producer.next()) {
#if AIOI_BENCH_VIEW
        const double score=sequence.evaluate(producer.view());
#else
        const double score=sequence.evaluate(producer.tree());
#endif
        hash=(hash^std::bit_cast<std::uint64_t>(score))*1099511628211ULL;++count;++visited;
    }
}
}
int main(int argc,char** argv) {try {
    if(argc!=7) return 2;
    const unsigned tips=static_cast<unsigned>(std::stoul(argv[1])),sites=static_cast<unsigned>(std::stoul(argv[2])),passes=static_cast<unsigned>(std::stoul(argv[3]));
    const auto limit=std::stoull(argv[4]);const std::string kind=argv[5],model=argv[6];
    const bool aa=model[0]=='L';const auto datatype=aa?aioi::Datatype::aa:aioi::Datatype::dna;
    // A one-site sequence must have an observed state, not an all-missing tip.
    const std::string alphabet=aa?"ARNDCQEGHILKMFPSTWYVX?-":sites==1?"ACGT":"ACGTRYSWKMBDHVN?-";
    auto tree=aioi::parse_newick(balanced(0,tips)+";",false);std::string fasta;
    for(unsigned tip=0;tip<tips;++tip) {
        fasta+=">g"+std::to_string(tip)+"\n";
        for(unsigned site=0;site<sites;++site) fasta+=alphabet[(site*7+tip*(site%5+1))%alphabet.size()];
        fasta+='\n';
    }
    aioi::SequenceLikelihood sequence(aioi::parse_fasta(fasta,aa?"aa":"dna"),aioi::make_substitution(aioi::parse_model(model,datatype),datatype),true,kind!="search");
    std::uint64_t hash=1469598103934665603ULL;std::size_t count=0;
    std::string search_state="null";
    aioi::TimingSession timing(true);const auto start=std::chrono::steady_clock::now();
    for(unsigned pass=0;pass<passes;++pass) {
        if(kind=="nni") {aioi::NniCandidates candidates(tree);scan(candidates,sequence,limit,hash,count);}
        else if(kind=="spr") {aioi::SprCandidates candidates(tree,5);scan(candidates,sequence,limit,hash,count);}
        else if(kind=="root") {aioi::RootCandidates candidates(tree);scan(candidates,sequence,limit,hash,count);}
        else if(kind=="search") {
            aioi::SearchOptions options;options.max_evaluations=limit;options.max_rounds=5;
            options.optimize_branches=false;options.topology_moves="spr";options.spr_radius=5;
            const auto result=aioi::search_nni(tree,sequence,nullptr,0,options);count+=result.evaluations;
            hash=(hash^std::bit_cast<std::uint64_t>(result.score.objective))*1099511628211ULL;
            for(unsigned char c:aioi::canonical_newick(result.tree)) hash=(hash^c)*1099511628211ULL;
            search_state="{\"budget_exhausted\":"+std::string(result.budget_exhausted?"true":"false")+
                ",\"stop_reason\":"+aioi::json_string(result.stop_reason)+",\"rounds\":"+std::to_string(result.rounds)+
                ",\"accepted_moves\":"+std::to_string(result.accepted_moves)+"}";
        }
        else return 2;
    }
    std::cout<<std::setprecision(17)<<"{\"candidates\":"<<count<<",\"checksum\":\""<<hash<<"\",\"search_state\":"<<search_state<<",\"scan_seconds\":"
        <<std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()<<",\"timing\":"<<timing.json()<<"}\n";
}catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 1;}}
