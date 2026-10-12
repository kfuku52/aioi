// Development-only deterministic workload and CPU microbenchmark; this is not
// a DTL generative simulator or an accuracy/recovery experiment.
#include "aioi/search.hpp"
#include "aioi/sha256.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <chrono>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <random>
#include <sstream>
#include <sys/resource.h>
namespace {
using Clock=std::chrono::steady_clock;
std::string balanced(const std::vector<std::string>& tips,std::size_t begin,std::size_t end) {
    if(end-begin==1) return tips[begin];const auto middle=(begin+end)/2;
    return "("+balanced(tips,begin,middle)+","+balanced(tips,middle,end)+"):0.08";
}
void write(const std::filesystem::path& path,const std::string& text) {
    if(std::filesystem::exists(path)) aioi::invalid("Benchmark output exists: "+path.string());
    std::ofstream out(path,std::ios::binary);out<<text;out.close();if(!out) throw std::runtime_error("Benchmark write failed");
}
double uniform(std::mt19937_64& rng) {return static_cast<double>(rng()>>11)*0x1.0p-53;}
std::string stats(std::vector<double> values) {
    std::sort(values.begin(),values.end());std::ostringstream out;out<<std::setprecision(17);
    out<<"{\"unit\":\"seconds\",\"samples\":[";
    for(std::size_t i=0;i<values.size();++i) {if(i) out<<",";out<<values[i];}
    out<<"],\"median\":"<<values[values.size()/2]<<",\"minimum\":"<<values.front()<<",\"maximum\":"<<values.back()<<"}";return out.str();
}
template<class Function> std::string measure(Function function) {
    for(unsigned i=0;i<3;++i) function();std::vector<double> samples;
    for(unsigned i=0;i<11;++i) {const auto start=Clock::now();for(unsigned batch=0;batch<5;++batch) function();samples.push_back(std::chrono::duration<double>(Clock::now()-start).count()/5);}
    return stats(samples);
}
int benchmark(const std::filesystem::path& directory) {
    std::filesystem::create_directories(directory);std::mt19937_64 rng(20261011);
    std::vector<std::string> species,genes;std::map<std::string,std::string> mapping;
    std::string mapping_text="gene\tspecies\n",quality_text="species\tsource\tdetection_prob\n";
    for(unsigned i=0;i<50;++i) {
        const auto label="s"+std::to_string(i);species.push_back(label);genes.push_back("("+label+"a:0.04,"+label+"b:0.04):0.08");
        for(const std::string suffix:{"a","b"}) {mapping[label+suffix]=label;mapping_text+=label+suffix+"\t"+label+"\n";}
        std::ostringstream rho;rho<<std::setprecision(17)<<.65+.03*(i%11);quality_text+=label+"\tother\t"+rho.str()+"\n";
    }
    const std::string species_text=balanced(species,0,species.size())+";\n";
    const auto s=aioi::parse_newick(species_text,true);const auto planted=aioi::parse_newick(balanced(genes,0,genes.size())+";",false);
    auto initial=planted;
    for(unsigned move=0;move<8;++move) {const auto neighbors=aioi::nni_neighbors(initial);initial=neighbors[static_cast<std::size_t>(rng()%neighbors.size())];}
    const auto substitution=aioi::make_substitution(aioi::parse_model("JC+G4",aioi::Datatype::dna),aioi::Datatype::dna);
    std::map<std::string,std::string> sequences;
    const auto order=aioi::postorder(planted);auto preorder=order;std::reverse(preorder.begin(),preorder.end());
    for(unsigned pattern=0;pattern<200;++pattern) {
        const auto category=static_cast<std::size_t>(rng()%4);std::vector<unsigned> state(planted.nodes.size());state[planted.root]=static_cast<unsigned>(rng()%4);
        for(auto id:preorder) {
            if(id!=planted.root) {const auto p=substitution.transition(planted.nodes[id].length.value_or(.1)*substitution.rates[category]);const double draw=uniform(rng);double cumulative=0;state[id]=3;for(unsigned target=0;target<4;++target) {cumulative+=p[state[*planted.nodes[id].parent]*4+target];if(draw<cumulative) {state[id]=target;break;}}}
            if(planted.nodes[id].leaf()) sequences[planted.nodes[id].label]+=std::string(5,"ACGT"[state[id]]);
        }
    }
    std::string fasta;for(const auto& [label,sequence]:sequences) fasta+=">"+label+"\n"+sequence+"\n";
    write(directory/"species.nwk",species_text);write(directory/"initial_gene.nwk",aioi::canonical_newick(initial)+"\n");write(directory/"planted_gene.nwk",aioi::canonical_newick(planted)+"\n");write(directory/"alignment.fasta",fasta);write(directory/"mapping.tsv",mapping_text);write(directory/"quality.tsv",quality_text);write(directory/"dtl.json","{\"duplication\":0.08,\"transfer\":0.04,\"loss\":0.15}\n");
    const auto a=aioi::parse_fasta(fasta,"dna");std::map<std::string,std::size_t> observed;for(const auto& [gene,label]:mapping) {(void)gene;++observed[label];}
    const auto quality=aioi::validate_quality(aioi::parse_tsv(quality_text),s.leaf_labels(),observed);
    const auto start=Clock::now();aioi::SequenceLikelihood likelihood(a,substitution);const double sequence_setup=std::chrono::duration<double>(Clock::now()-start).count();
    const auto dtl_start=Clock::now();aioi::UndatedDtl dtl(s,quality,mapping,{.08,.04,.15});const double dtl_setup=std::chrono::duration<double>(Clock::now()-dtl_start).count();
    const double expected=aioi::reference_sequence_log_likelihood(initial,aioi::compress_patterns(a),substitution),actual=likelihood.evaluate(initial);
    if(std::abs(expected-actual)>1e-7) throw std::runtime_error("50/100 independent sequence score mismatch");
    double sink=0;
    const auto sequence_time=measure([&]() {sink+=likelihood.evaluate(initial);});
    const auto dtl_time=measure([&]() {sink+=dtl.evaluate(initial,0).log_likelihood;});
    const auto dtlx_time=measure([&]() {sink+=dtl.evaluate(initial,.1).log_likelihood;});
    const auto joint_time=measure([&]() {sink+=aioi::score_tree(initial,likelihood,&dtl,.1).objective;});
    if(!std::isfinite(sink)) throw std::runtime_error("Nonfinite benchmark sink");
    struct rusage usage{};getrusage(RUSAGE_SELF,&usage);const auto rss=static_cast<unsigned long long>(usage.ru_maxrss)
#ifndef __APPLE__
        *1024ULL
#endif
        ;
    const auto reconciliation=dtl.evaluate(initial,.1);std::ostringstream report;report<<std::setprecision(17);
    report<<"{\"schema_version\":\"0.1.0\",\"software_version\":\"0.1.0-dev\",\"software_name\":\"aioi\",\"model_id\":\"benchmark:JC+G4:undated_DTLX_X1\",\"status\":\"measured\",\"workload_kind\":\"synthetic_cpu_workload_not_DTL_simulation\",\"seed\":20261011,\"species\":50,\"sequences\":100,\"sites\":1000,\"unique_patterns\":"<<likelihood.pattern_count()<<",\"datatype\":\"dna\",\"threads\":1,\"backend\":"<<aioi::json_string(likelihood.backend())<<",\"cache\":\"off_full_recompute\",\"parameters\":{\"d\":0.08,\"t\":0.04,\"l\":0.15,\"eta\":0.1,\"gamma_shape\":1},\"setup_seconds\":{\"sequence\":"<<sequence_setup<<",\"dtl\":"<<dtl_setup<<"},\"timings\":{\"sequence_only\":"<<sequence_time<<",\"undated_DTL_only\":"<<dtl_time<<",\"undated_DTLX_only\":"<<dtlx_time<<",\"joint_DTLX\":"<<joint_time<<"},\"peak_rss_bytes_process\":"<<rss<<",\"validation\":{\"sequence_native_reference_log_difference\":"<<std::abs(expected-actual)<<",\"log_sequence\":"<<actual<<",\"log_reconciliation\":"<<reconciliation.log_likelihood<<",\"x1_bilinear_operations\":"<<reconciliation.bilinear_operations<<",\"extinction_residual\":"<<dtl.extinction_residual()<<"},\"input_sha256\":{";
    bool first=true;for(const auto& name:{"species.nwk","initial_gene.nwk","planted_gene.nwk","alignment.fasta","mapping.tsv","quality.tsv","dtl.json"}) {if(!first) report<<",";first=false;report<<aioi::json_string(name)<<":"<<aioi::json_string(aioi::sha256(aioi::read_text(directory/name)));}
    report<<"},\"limitations\":[\"Single host, DNA and 50/100 scale only.\",\"Each sample averages five full evaluations; 3 warmups and 11 samples, setup excluded.\",\"Whole-process peak RSS includes reference pruning and all benchmark phases; it is not phase-specific.\",\"No GeneRax speed comparison, dated/AA/codon or production-scale claim.\",\"Fixed observed copies and assigned rho are a computational workload, not samples from the DTL observation process.\"]}\n";
    write(directory/"microbenchmark.json",report.str());std::cout<<report.str();return 0;
}
}
int main(int argc,char** argv) {try {if(argc!=2) throw std::runtime_error("Usage: aioi_benchmark OUTPUT_DIRECTORY");return benchmark(argv[1]);}catch(const std::exception& error) {std::cerr<<error.what()<<"\n";return 1;}}
