// Same frozen workload linked against archived/new native cores. The baseline
// uses checked Tree evaluation; the new engine consumes producer-certified views.
#include "aioi/search.hpp"
#include "aioi/timing.hpp"
#include <chrono>
#include <filesystem>
#include <iostream>
#include <iomanip>
#include <sys/resource.h>

int main(int argc,char** argv) {try {
    if(argc!=9) throw std::runtime_error("directory roots|nni|spr count repeats eta|profile root_mib inside_mib timing0|1");
    const std::filesystem::path directory=argv[1];const std::string kind=argv[2],mode=argv[5];
    const auto count=std::stoull(argv[3]),repeats=std::stoull(argv[4]),root_mib=std::stoull(argv[6]),inside_mib=std::stoull(argv[7]);
    if(!count||!repeats||repeats>10||root_mib>16384||inside_mib>16384||(kind!="roots"&&kind!="nni"&&kind!="spr")) throw std::runtime_error("Invalid workload");
    const double eta=mode=="profile"?0:std::stod(mode);
    aioi::ValidationOptions input;input.species_tree=directory/"species.nwk";input.gene_tree=directory/"gene.nwk";input.alignment=directory/"alignment.fasta";input.mapping=directory/"mapping.tsv";input.species_quality=directory/"quality.tsv";input.model="JC";input.datatype="dna";
    const auto data=aioi::validate_inputs(input);const auto mapping=aioi::parse_mapping(aioi::read_text(input.mapping));
    aioi::TimingSession timing(std::stoi(argv[8])!=0);aioi::TimingScope run(aioi::TimingPhase::run);
    std::vector<double> samples,scores;std::vector<std::size_t> evaluations;std::size_t working=0,released=0; aioi::ReconciliationCacheStatistics statistics;
    for(std::size_t rep=0;rep<=repeats;++rep) {
        const auto started=std::chrono::steady_clock::now();
        aioi::InsideCacheBudget inside({inside_mib*1024*1024,inside_mib*64});
        aioi::UndatedDtl model(data.species_tree,data.quality,mapping,{.02,.01,.3});
        aioi::RootCacheBudget root(&model,{root_mib*1024*1024,root_mib*64});
        std::vector<double> values;std::vector<std::size_t> counts;
        auto scan=[&](auto& producer) {
            std::size_t n=0;
            while(n<count&&producer.next()) {
                double value=0;std::size_t used=0;
#ifdef AIOI_CANDIDATE_VIEWS
                const auto view=producer.view();
                if(mode=="profile") {aioi::JointScore baseline;auto fit=aioi::profile_root_eta(view,model,baseline,eta,0,used,1000);if(!fit.complete) throw std::runtime_error("Incomplete root eta profile");value=fit.score.objective;values.push_back(fit.eta);}
                else {value=model.evaluate(view,eta).log_likelihood;used=1;}
#else
                if(mode=="profile") {aioi::JointScore baseline;auto fit=aioi::profile_root_eta(producer.tree(),model,baseline,eta,0,used,1000);if(!fit.complete) throw std::runtime_error("Incomplete root eta profile");value=fit.score.objective;values.push_back(fit.eta);}
                else {value=model.evaluate(producer.tree(),eta).log_likelihood;used=1;}
#endif
                values.push_back(value);counts.push_back(used);++n;
            }
            if(n!=count) throw std::runtime_error("Insufficient candidates");
        };
        if(kind=="roots") {aioi::RootInsideReuse scope(&model,data.gene_tree);aioi::RootCandidates producer(data.gene_tree);scan(producer);working=std::max(working,model.working_memory_bytes());}
        else if(kind=="nni") {aioi::NniCandidates producer(data.gene_tree);scan(producer);}
        else {aioi::SprCandidates producer(data.gene_tree,5);scan(producer);}
        working=std::max(working,model.working_memory_bytes());released=model.working_memory_bytes();statistics=model.cache_statistics();
        const double seconds=std::chrono::duration<double>(std::chrono::steady_clock::now()-started).count();
        if(rep) {if(scores!=values||evaluations!=counts) throw std::runtime_error("Unstable scientific output");samples.push_back(seconds);}else {scores=values;evaluations=counts;}
    }
    run.finish();rusage resource{};getrusage(RUSAGE_SELF,&resource);
    std::cout<<std::setprecision(17)<<"{\"kind\":\"fixed_candidate_dp_not_full_ML\",\"workload\":"<<aioi::json_string(kind)<<",\"eta\":"<<aioi::json_string(mode)<<",\"count\":"<<count<<",\"warmups\":1,\"repeats\":"<<repeats<<",\"root_cache_mib\":"<<root_mib<<",\"inside_cache_mib\":"<<inside_mib<<",\"peak_rss_bytes\":"<<resource.ru_maxrss<<",\"peak_working_bytes\":"<<working<<",\"released_working_bytes\":"<<released<<",\"numeric_cache\":{\"joins\":"<<statistics.joins<<",\"subtree_hits\":"<<statistics.subtree_hits<<",\"raw_hits\":"<<statistics.raw_join_hits<<",\"clears\":"<<statistics.clears<<",\"entries\":"<<statistics.entries<<",\"bytes\":"<<statistics.bytes<<",\"directional_hits\":"<<statistics.directional_hits<<",\"directional_stores\":"<<statistics.directional_stores<<",\"directional_evictions\":"<<statistics.directional_evictions<<",\"topology_builds\":"<<statistics.topology_builds<<",\"topology_reuses\":"<<statistics.topology_reuses<<"},\"scores\":[";
    for(std::size_t i=0;i<scores.size();++i) {if(i) std::cout<<',';std::cout<<scores[i];}std::cout<<"],\"evaluations\":[";
    for(std::size_t i=0;i<evaluations.size();++i) {if(i) std::cout<<',';std::cout<<evaluations[i];}std::cout<<"],\"samples_seconds\":[";
    for(std::size_t i=0;i<samples.size();++i) {if(i) std::cout<<',';std::cout<<samples[i];}std::cout<<"],\"profile\":"<<timing.json()<<"}\n";
}catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
