#include "aioi/research/locus_coalescent.hpp"
#include "aioi/input.hpp"
#include "aioi/likelihood.hpp"
#include "aioi/optimize.hpp"
#include "aioi/error.hpp"
#include "aioi/sha256.hpp"
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
using namespace aioi;
using namespace aioi::research;
namespace {
std::string quoted(const std::string& s) {std::string out="'";for(char c:s) {out+=c;if(c=='\'') out+=c;}return out+"'";}
std::vector<std::string> topologies(const std::vector<std::string>& labels) {
    if(labels.size()==1) return {quoted(labels.front())};
    std::vector<std::string> out;
    for(unsigned mask=1;mask<(1u<<labels.size())-1;++mask) if(mask&1) {
        std::vector<std::string> a,b;
        for(unsigned j=0;j<labels.size();++j) ((mask&(1u<<j))?a:b).push_back(labels[j]);
        for(const auto& x:topologies(a)) for(const auto& y:topologies(b)) out.push_back("("+x+","+y+")");
    }
    return out;
}
double fit(Tree& tree,SequenceLikelihood& sequence,std::size_t& evaluations) {
    for(auto i:postorder(tree)) if(i!=tree.root) tree.nodes[i].length=.1;
    double value=sequence.evaluate(tree);++evaluations;
    for(unsigned pass=0;pass<30;++pass) {
        double before=value;
        for(auto i:postorder(tree)) if(i!=tree.root) {
            const auto edge=sequence.edge_likelihood(tree,i);
            auto best=maximize_bounded(0,10,*tree.nodes[i].length,value,[&](double x,double& ll){ll=edge.evaluate(x);++evaluations;return true;},1e-7,40);
            if(best.value>value+1e-9) {tree.nodes[i].length=best.x;value=sequence.evaluate(tree);++evaluations;
                if(std::abs(value-best.value)>1e-7) throw std::runtime_error("locus MSC branch re-evaluation mismatch");}
        }
        if(value-before<1e-7) break;
    }return value;
}
void model_json(std::ostream& out,const LocusCoalescentModel& model,const LocusModelOptions& options,const std::string& mode) {
    out<<"{\"kind\":\"model\",\"model\":"<<json_string(mode+"_locus_founder_coalescent")
       <<",\"fixed_demography\":true,\"fixed_DTL_parameters\":true,\"gene_times_integrated_with_sequence\":false"
       <<",\"duplication\":"<<options.duplication<<",\"transfer\":"<<options.transfer<<",\"loss\":"<<options.loss<<",\"population_size\":"<<options.population_size
       <<",\"continuous_time\":"<<(options.continuous_monte_carlo?"true":"false")<<",\"model_event_limit\":"<<(options.continuous_monte_carlo?"false":"true")
       <<",\"history_backend\":"<<json_string(options.continuous_monte_carlo?"Monte_Carlo":"exact_finite_lattice")
       <<",\"Monte_Carlo_samples\":"<<(options.continuous_monte_carlo?options.samples:0)<<",\"seed\":"<<options.seed
       <<",\"steps_per_epoch\":"<<(options.continuous_monte_carlo?"null":std::to_string(options.steps_per_epoch))<<",\"max_events\":"<<(options.continuous_monte_carlo?"null":std::to_string(options.max_events))
       <<",\"locus_histories\":"<<model.histories()<<",\"history_mass\":"<<model.total_history_mass()
       <<",\"nonempty_probability\":"<<model.nonempty_probability()<<",\"ascertainment\":"<<json_string(options.ascertain_nonempty?"at-least-one":"none")<<",\"copy_count_distribution\":{";
    bool comma=false;for(const auto& [key,p]:model.copy_count_distribution()) {if(comma) out<<',';comma=true;out<<json_string(key)<<':'<<p;}out<<"}}";
}
}
int main(int argc,char** argv) {try {
    if(argc<2) return 3;const std::string command=argv[1];
    if((command!="probabilities"||argc!=13)&&(command!="infer"||argc!=14)) return 3;
    const auto species=parse_newick(read_text(argv[2]),true);const std::string mode=argv[3];
    if(mode!="DLMSC"&&mode!="DTLMSC"&&mode!="DLMSC_MC"&&mode!="DTLMSC_MC") return 3;
    LocusModelOptions options;options.allow_transfer=mode.starts_with("DTLMSC");options.continuous_monte_carlo=mode.ends_with("_MC");
    options.duplication=parse_number(argv[4],"D");options.transfer=parse_number(argv[5],"T");options.loss=parse_number(argv[6],"L");options.population_size=parse_number(argv[7],"population size");
    const auto steps=parse_number(argv[8],options.continuous_monte_carlo?"samples":"steps"),events=parse_number(argv[9],options.continuous_monte_carlo?"seed":"event cap");
    if(std::floor(steps)!=steps||std::floor(events)!=events) invalid("integer history controls required");
    if(options.continuous_monte_carlo) {
        if(steps<128||steps>200000||events<0||events>1000000000) unsupported("unsupported Monte Carlo samples/seed");
        options.samples=static_cast<std::size_t>(steps);options.seed=static_cast<std::uint64_t>(events);
    } else {
        if(steps<1||steps>32||events<0||events>2) unsupported("unsupported lattice/event cap");
        options.steps_per_epoch=static_cast<unsigned>(steps);options.max_events=static_cast<unsigned>(events);
    }
    const std::string ascertainment=argv[argc-1];if(ascertainment!="none"&&ascertainment!="at-least-one") invalid("invalid ascertainment");
    options.ascertain_nonempty=ascertainment=="at-least-one";
    const auto mapping=parse_mapping(read_text(argv[10]));LocusCoalescentModel model(species,options);
    std::cout<<std::setprecision(17);
    if(command=="probabilities") {
        model_json(std::cout,model,options,mode);std::cout<<'\n';
        std::ifstream input(argv[11]);if(!input) invalid("missing gene candidate TSV");std::string line;
        while(std::getline(input,line)) {auto tab=line.find('\t');if(tab==std::string::npos) invalid("invalid gene candidate TSV");
            auto score=model.evaluate(parse_newick(line.substr(tab+1),false),mapping);
            std::cout<<"{\"kind\":\"score\",\"id\":"<<json_string(line.substr(0,tab))<<",\"probability\":"<<(score.feasible?std::exp(score.log_probability):0)
                     <<",\"log_probability\":";
            if(score.feasible) std::cout<<score.log_probability;else std::cout<<"null";
            std::cout<<",\"unconditioned_copy_count_probability\":"<<score.copy_count_probability<<",\"matching_histories\":"<<score.matching_histories
                     <<",\"label_assignments\":"<<score.label_assignments<<",\"Monte_Carlo_standard_error\":"<<score.monte_carlo_standard_error
                     <<",\"conditional_event_expectations_D_T_L\":["<<score.conditional_event_expectations[0]<<','<<score.conditional_event_expectations[1]<<','<<score.conditional_event_expectations[2]<<"]}\n";
        }return 0;
    }
    const std::string prefix=argv[12];
    if(std::filesystem::exists(prefix+".run.json")||std::filesystem::exists(prefix+".gene_tree.nwk")) invalid("output prefix already exists");
    if(mapping.empty()||mapping.size()>4) unsupported("locus MSC inference supports 1..4 genes");
    const auto alignment=parse_fasta(read_text(argv[11]),"dna");
    if(alignment.masks.size()!=mapping.size()) invalid("alignment/mapping sizes differ");
    std::vector<std::string> labels;for(const auto& [label,s]:mapping) {(void)s;if(!alignment.masks.contains(label)) invalid("alignment/mapping labels differ");labels.push_back(label);}
    SequenceLikelihood sequence(alignment,make_substitution(parse_model("JC",Datatype::dna),Datatype::dna));
    Tree best;double best_value=-INFINITY,best_seq=0;LocusModelScore best_score;std::size_t evaluations=0,candidates=0;
    std::vector<double> trace;
    for(const auto& topology:topologies(labels)) {
        auto tree=parse_newick(topology+";",false);auto rec=model.evaluate(tree,mapping);++candidates;if(!rec.feasible) continue;
        auto ll=fit(tree,sequence,evaluations);if(ll+rec.log_probability>best_value) {best_value=ll+rec.log_probability;best_seq=ll;best_score=rec;best=std::move(tree);trace.push_back(best_value);}
    }
    if(!std::isfinite(best_value)) throw Error(ExitCode::numerical,"no feasible gene tree under stated model");
    const auto fresh=model.evaluate(best,mapping);const auto fresh_seq=sequence.evaluate(best);
    if(std::abs(fresh.log_probability-best_score.log_probability)>1e-9||std::abs(fresh_seq-best_seq)>1e-7) throw std::runtime_error("joint final verification mismatch");
    std::ofstream gene(prefix+".gene_tree.nwk"),run(prefix+".run.json");if(!gene||!run) throw Error(ExitCode::resource,"output path not writable");
    gene<<canonical_newick(best)<<'\n';run<<std::setprecision(17);
    run<<"{\"model\":"<<json_string(mode+"_locus_founder_coalescent")<<",\"substitution\":\"JC\",\"root_criterion\":\"max\",\"fixed_demography\":true,\"fixed_DTL_parameters\":true"
       <<",\"duplication\":"<<options.duplication<<",\"transfer\":"<<options.transfer<<",\"loss\":"<<options.loss<<",\"population_size\":"<<options.population_size
       <<",\"ascertainment\":"<<json_string(options.ascertain_nonempty?"at-least-one":"none")
       <<",\"species_sha256\":"<<json_string(sha256(read_text(argv[2])))<<",\"mapping_sha256\":"<<json_string(sha256(read_text(argv[10])))<<",\"alignment_sha256\":"<<json_string(sha256(read_text(argv[11])))
       <<",\"gene_times_integrated_with_sequence\":false,\"all_rooted_topologies_enumerated\":true,\"continuous_branches_globally_optimized\":false"
       <<",\"continuous_time\":"<<(options.continuous_monte_carlo?"true":"false")<<",\"model_event_limit\":"<<(options.continuous_monte_carlo?"false":"true")
       <<",\"Monte_Carlo_samples\":"<<(options.continuous_monte_carlo?options.samples:0)<<",\"seed\":"<<options.seed
       <<",\"Monte_Carlo_standard_error\":"<<best_score.monte_carlo_standard_error
       <<",\"steps_per_epoch\":"<<(options.continuous_monte_carlo?"null":std::to_string(options.steps_per_epoch))<<",\"max_events\":"<<(options.continuous_monte_carlo?"null":std::to_string(options.max_events))<<",\"locus_histories\":"<<model.histories()
       <<",\"matching_histories\":"<<best_score.matching_histories
       <<",\"unconditioned_copy_count_probability\":"<<best_score.copy_count_probability<<",\"nonempty_probability\":"<<best_score.nonempty_probability
       <<",\"conditional_event_expectations_D_T_L\":["<<best_score.conditional_event_expectations[0]<<','<<best_score.conditional_event_expectations[1]<<','<<best_score.conditional_event_expectations[2]<<']'
       <<",\"candidates\":"<<candidates<<",\"evaluations\":"<<evaluations<<",\"log_sequence\":"<<best_seq<<",\"log_reconciliation\":"<<best_score.log_probability<<",\"objective\":"<<best_value
       <<",\"trace\":[";for(std::size_t i=0;i<trace.size();++i) {if(i) run<<',';run<<trace[i];}run<<"]}\n";
    return 0;
}catch(const Error& e){std::cerr<<e.what()<<'\n';return static_cast<int>(e.code());}
catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
