// Development-only streamed root-prefix benchmark on frozen CLI inputs.
// Both engines link this same source; no eager O(G^2) vector of candidate trees.
#include "aioi/reconciliation.hpp"
#include "aioi/search.hpp"
#include "aioi/timing.hpp"
#include <chrono>
#include <filesystem>
#include <iostream>
#include <iomanip>
#include <sys/resource.h>
int main(int argc,char** argv) {try {
    if(argc!=5) throw std::runtime_error("directory root_count repeats eta0|mixed");
    const std::string mode=argv[4];if(mode!="eta0"&&mode!="mixed") throw std::runtime_error("Unknown eta schedule");
    const std::vector<double> etas=mode=="eta0"?std::vector<double>{0.}:std::vector<double>{0.,.3,.3};
    const std::filesystem::path d=argv[1];const auto count=std::stoull(argv[2]),repeats=std::stoull(argv[3]);
    if(!count||count>100000||!repeats||repeats>20) throw std::runtime_error("Invalid work bounds");
    aioi::ValidationOptions input;input.species_tree=d/"species.nwk";input.gene_tree=d/"gene.nwk";input.alignment=d/"alignment.fasta";input.mapping=d/"mapping.tsv";input.species_quality=d/"quality.tsv";input.model="JC";input.datatype="dna";
    const auto data=aioi::validate_inputs(input);const auto mapping=aioi::parse_mapping(aioi::read_text(input.mapping));
    std::vector<double> times;double checksum=0;std::size_t solved=0;
    aioi::TimingSession profile(true);aioi::TimingScope run(aioi::TimingPhase::run);
    for(std::size_t rep=0;rep<=repeats;++rep) {
        const auto started=std::chrono::steady_clock::now();
        aioi::UndatedDtl model(data.species_tree,data.quality,mapping,{.02,.01,.3});
        aioi::RootInsideReuse scope(&model,data.gene_tree);aioi::RootCandidates roots(data.gene_tree);
        std::size_t n=0;while(n<count&&roots.next()) {for(double eta:etas) {checksum+=model.evaluate(roots.tree(),eta).log_likelihood;++solved;}++n;}
        if(n!=count) throw std::runtime_error("Insufficient root candidates");
        if(rep) times.push_back(std::chrono::duration<double>(std::chrono::steady_clock::now()-started).count());
    }
    run.finish();rusage usage{};getrusage(RUSAGE_SELF,&usage);
    std::cout<<std::setprecision(17)<<"{\"eta_schedule\":"<<aioi::json_string(mode)<<",\"kind\":\"streamed_root_prefix_not_inference_convergence\",\"warmups\":1,\"repeats\":"<<repeats<<",\"root_count\":"<<count<<",\"logical_evaluations\":"<<solved<<",\"checksum\":"<<checksum<<",\"peak_rss_bytes\":"<<usage.ru_maxrss<<",\"samples_seconds\":[";
    for(std::size_t i=0;i<times.size();++i) {if(i) std::cout<<',';std::cout<<times[i];}
    std::cout<<"],\"profile\":"<<profile.json()<<"}\n";
}catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
