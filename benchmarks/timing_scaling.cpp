// Deterministic, development-only fixed-work scaling. This measures operations,
// not recovery accuracy or complete large-tree inference. No runtime Python.
#include "aioi/likelihood.hpp"
#include "aioi/reconciliation.hpp"
#include "aioi/timing.hpp"
#include "aioi/parameters.hpp"
#include <algorithm>
#include <bit>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <random>
#include <sstream>
#include <sys/resource.h>

namespace {
aioi::Tree make_tree(const std::vector<std::string>& leaves,bool ladder) {
    // Construct native trees directly: a deep ladder can exceed the CLI's
    // current input nesting limit. Exported CLI cases still expose that limit.
    aioi::Tree tree;tree.nodes.reserve(2*leaves.size()-1);
    auto build=[&](auto&& self,std::size_t a,std::size_t b)->aioi::NodeId {
        const auto id=tree.nodes.size();tree.nodes.emplace_back();
        if(b-a==1) tree.nodes[id].label=leaves[a];
        else {const auto m=ladder?b-1:(a+b)/2;const auto left=self(self,a,m),right=self(self,m,b);tree.nodes[id].children={left,right};tree.nodes[left].parent=id;tree.nodes[right].parent=id;}
        return id;
    };
    tree.root=build(build,0,leaves.size());return tree;
}
struct Data {
    aioi::Tree species,gene;std::map<std::string,std::string> mapping;
    aioi::QualityResult quality;aioi::Alignment alignment;aioi::Substitution substitution;
};
Data generate(std::size_t ns,std::size_t ng,std::size_t sites,bool ladder,const std::string& model,std::uint64_t seed) {
    Data d;std::vector<std::string> species,genes;
    for(std::size_t i=0;i<ns;++i) {species.push_back("S"+std::to_string(i));d.quality.species[species.back()].detection=.75+.03*static_cast<double>(i%8);}
    for(std::size_t i=0;i<ng;++i) {genes.push_back("g"+std::to_string(i));d.mapping[genes.back()]=species[i%ns];}
    d.species=make_tree(species,ladder);d.gene=make_tree(genes,ladder);
    for(auto id:aioi::postorder(d.gene)) if(id!=d.gene.root) d.gene.nodes[id].length=.05;
    d.substitution=aioi::make_substitution(aioi::parse_model(model,aioi::Datatype::dna),aioi::Datatype::dna);
    d.alignment.columns=d.alignment.sites=sites;
    for(const auto& label:genes) d.alignment.masks[label].resize(sites);
    std::mt19937_64 rng(seed);const auto& sub=d.substitution;
    std::discrete_distribution<unsigned> category(sub.weights.begin(),sub.weights.end()),root(sub.frequencies.begin(),sub.frequencies.end());
    auto order=aioi::postorder(d.gene);std::reverse(order.begin(),order.end());
    std::vector<std::vector<double>> transitions;for(double rate:sub.rates) transitions.push_back(sub.transition(.05*rate));
    std::vector<unsigned> states(d.gene.nodes.size());
    for(std::size_t site=0;site<sites;++site) {
        const auto cat=category(rng);states[d.gene.root]=root(rng);
        for(auto id:order) {
            const auto& node=d.gene.nodes[id];
            if(id!=d.gene.root) {const auto offset=states[*node.parent]*4;std::discrete_distribution<unsigned> next(transitions[cat].begin()+offset,transitions[cat].begin()+offset+4);states[id]=next(rng);}
            if(node.leaf()) d.alignment.masks[node.label][site]=std::uint64_t{1}<<states[id];
        }
    }
    return d;
}
void export_data(const Data& d,const std::filesystem::path& folder) {
    if(std::filesystem::exists(folder)) throw std::runtime_error("Preserve existing generated data directory");
    std::filesystem::create_directories(folder);
    std::ofstream(folder/"species.nwk")<<aioi::canonical_newick(d.species,false)<<"\n";
    std::ofstream(folder/"gene.nwk")<<aioi::canonical_newick(d.gene)<<"\n";
    std::ofstream mapping(folder/"mapping.tsv");mapping<<"gene\tspecies\n";for(const auto& [g,s]:d.mapping) mapping<<g<<'\t'<<s<<'\n';
    std::ofstream quality(folder/"quality.tsv");quality<<"species\tdetection_prob\n";for(const auto& [s,q]:d.quality.species) quality<<s<<'\t'<<q.detection<<'\n';
    std::ofstream fasta(folder/"alignment.fasta");for(const auto& [g,masks]:d.alignment.masks) {fasta<<'>'<<g<<'\n';for(auto m:masks) fasta<<"ACGT"[static_cast<unsigned>(std::countr_zero(m))];fasta<<'\n';}
}
}
int main(int argc,char** argv) {try {
    if(argc!=10&&argc!=11) throw std::runtime_error("mode species genes sites balanced|ladder JC|GTR+G4 repeats on|off seed [generate_directory]");
    const std::string mode=argv[1],tree_shape=argv[5],model=argv[6],enabled=argv[8];
    auto integer=[](const char* value) {const double n=aioi::parse_number(value,"benchmark integer");if(n<1||n>4294967295.||std::floor(n)!=n) throw std::runtime_error("Invalid benchmark integer");return static_cast<std::size_t>(n);};
    const auto ns=integer(argv[2]),ng=integer(argv[3]),sites=integer(argv[4]),repeats=integer(argv[7]),seed=integer(argv[9]);
    if(ns<2||ng<ns||ng>10000||sites>10000||repeats>100||(tree_shape!="balanced"&&tree_shape!="ladder")||(enabled!="on"&&enabled!="off")||(model!="JC"&&model!="GTR+G4")) throw std::runtime_error("Unsupported benchmark design");
    const auto data=generate(ns,ng,sites,tree_shape=="ladder",model,seed);
    if(mode=="generate") {if(argc!=11) throw std::runtime_error("generate requires new directory");export_data(data,argv[10]);std::cout<<"{\"generated\":true}\n";return 0;}
    if(mode!="branches"&&mode!="coordinate"&&mode!="rates"&&mode!="rate-fit"&&mode!="root-profile"&&mode!="evaluate") throw std::runtime_error("Unknown fixed-work mode");
    aioi::TimingSession session(enabled=="on");aioi::TimingScope run(aioi::TimingPhase::run);
    std::vector<double> samples;double checksum=0,max_edge_error=0;std::size_t patterns=0,fit_total_evaluations=0,root_total_evaluations=0;std::string fit_diagnostics="null",root_states="null";
    // Repeat0 is an explicit warmup; timings/counters include every repetition.
    for(std::size_t repeat=0;repeat<=repeats;++repeat) {
        const auto begun=std::chrono::steady_clock::now();
        if(mode=="branches"||mode=="coordinate") {
            auto tree=data.gene;
            aioi::SequenceLikelihood sequence(data.alignment,data.substitution);patterns=sequence.pattern_count();auto ll=sequence.evaluate(tree);
            for(auto id:aioi::postorder(tree)) if(id!=tree.root) {
                auto edge=sequence.edge_likelihood(tree,id);const auto d=edge.derivatives(.05);
                max_edge_error=std::max(max_edge_error,std::abs(d[0]-ll));
                checksum+=d[0]+d[1]+d[2]+edge.evaluate(.12);
                // A sequential accepted-coordinate workload, as opposed to
                // preparing every edge on a single unchanged tree. Same
                // analytic trials and whole-tree verification in both engines.
                if(mode=="coordinate") {tree.nodes[id].length=.051;ll=sequence.evaluate(tree);checksum+=ll;}
            }
            if(max_edge_error>1e-7) throw std::runtime_error("Fixed-edge derivatives fail whole-tree likelihood check");
        }else if(mode=="root-profile") {
            aioi::SequenceLikelihood sequence(data.alignment,data.substitution);
            std::unique_ptr<aioi::ReconciliationBackend> dtl=std::make_unique<aioi::UndatedDtl>(data.species,data.quality,data.mapping,aioi::DtlParameters{.02,.01,.3});
            const auto baseline=aioi::score_tree(data.gene,sequence,dtl.get(),.3);++root_total_evaluations;
            const auto roots=aioi::root_candidates(data.gene);const auto count=std::min<std::size_t>(roots.size(),ng<=32?8:4);
            std::ostringstream states;states<<std::setprecision(17)<<'[';
            for(std::size_t i=0;i<count;++i) {
                const auto index=count==1?0:i*(roots.size()-1)/(count-1);std::size_t used=0;
                const auto profile=aioi::profile_root_eta(roots[index],*dtl,baseline,.3,0,used,ng<=128?32:8);
                root_total_evaluations+=used;checksum+=profile.score.objective+profile.eta;
                if(i) states<<',';
                states<<"{\"root_index\":"<<index<<",\"eta\":"<<profile.eta<<",\"objective\":"<<profile.score.objective<<",\"evaluations\":"<<used<<",\"complete\":"<<(profile.complete?"true":"false")<<'}';
            }
            states<<']';root_states=states.str();
        }else if(mode=="rate-fit") {
            aioi::ValidationReport report;report.species_tree=data.species;report.alignment=data.alignment;report.quality=data.quality;
            report.model=aioi::parse_model(model,aioi::Datatype::dna);report.reconciliation="DTLX";
            aioi::SubstitutionParameters sp;aioi::DtlParameters p{.02,.01,.3};
            aioi::SequenceLikelihood sequence(data.alignment,data.substitution);
            std::unique_ptr<aioi::ReconciliationBackend> dtl=std::make_unique<aioi::UndatedDtl>(data.species,data.quality,data.mapping,p);
            aioi::SearchModel search{sequence,dtl.get(),.3,{}};auto score=aioi::score_tree(data.gene,sequence,dtl.get(),search.eta);
            aioi::ParameterEstimator fit(report,data.mapping,"uniform",true,true,sp,p,dtl,search);
            std::size_t evaluations=1;fit.fit(data.gene,score,evaluations,ng<=32?1000:200);fit_total_evaluations+=evaluations;
            checksum+=score.objective+search.eta+p.duplication+p.transfer+p.loss;
            // Diagnostics also build actual perturbed rate backends and are
            // included in this fixed-work sample, just as in CLI outputs.
            fit_diagnostics=fit.diagnostics(data.gene);
        }else {
            std::unique_ptr<aioi::ReconciliationBackend> dtl=std::make_unique<aioi::UndatedDtl>(data.species,data.quality,data.mapping,aioi::DtlParameters{.02,.01,.3});
            if(mode=="rates") for(unsigned generation=0;generation<3;++generation) {
                dtl=dtl->clone_parameters({.02+.002*generation,.01+.001*generation,.3+.003*generation});
                checksum+=dtl->evaluate(data.gene,.3).log_likelihood;
            }else for(double eta:{0.,.3,1.,.3}) checksum+=dtl->evaluate(data.gene,eta).log_likelihood;
        }
        const auto seconds=std::chrono::duration<double>(std::chrono::steady_clock::now()-begun).count();
        if(repeat) samples.push_back(seconds);
    }
    run.finish();rusage usage{};getrusage(RUSAGE_SELF,&usage);
    if(!std::isfinite(checksum)) throw std::runtime_error("Nonfinite workload checksum");
    std::cout<<std::setprecision(17)<<"{\"kind\":\"fixed_work_scaling_not_complete_inference\",\"mode\":"<<aioi::json_string(mode)<<",\"species\":"<<ns<<",\"genes\":"<<ng<<",\"sites\":"<<sites<<",\"shape\":"<<aioi::json_string(tree_shape)<<",\"model\":"<<aioi::json_string(model)<<",\"seed\":"<<seed<<",\"patterns\":"<<patterns<<",\"warmups\":1,\"measured_repeats\":"<<repeats<<",\"profile_includes_warmup\":true,\"samples_seconds\":[";
    for(std::size_t i=0;i<samples.size();++i) {if(i) std::cout<<',';std::cout<<samples[i];}
    std::cout<<"],\"checksum\":"<<checksum<<",\"max_edge_log_error\":"<<max_edge_error<<",\"fit_total_evaluations\":"<<fit_total_evaluations<<",\"root_total_evaluations\":"<<root_total_evaluations<<",\"root_profile_states\":"<<root_states<<",\"fit_diagnostics\":"<<fit_diagnostics<<",\"peak_rss_bytes\":"<<usage.ru_maxrss
#ifndef __APPLE__
        *1024ULL
#endif
        <<",\"profile\":"<<session.json()<<"}\n";
    return 0;
}catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 1;}}
