// Experimental single-copy MSC topology-prior search, not the installed aioi CLI.
#include "aioi/research/msc.hpp"
#include "aioi/research/coalescent.hpp"
#include "aioi/search.hpp"
#include "aioi/optimize.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <chrono>
#include <cmath>
#include <fstream>
#include <functional>
#include <filesystem>
#include <iomanip>
#include <iostream>
#include <map>
#include <numeric>
#include <set>
#include <sstream>

using namespace aioi;
namespace {
struct RootProfile {double sum=0,maximum=0;std::map<std::string,double> roots;};
struct Score {double sequence=0,reconciliation=0;double joint() const {return sequence+reconciliation;}};
class Search {
    const Tree& species_;const std::map<std::string,std::string>& mapping_;SequenceLikelihood& sequence_;
    bool marginal_,sequence_only_;std::size_t max_evaluations_;double max_seconds_;
    std::chrono::steady_clock::time_point started_=std::chrono::steady_clock::now();
    std::map<std::string,RootProfile> cache_;
    std::vector<research::PopulationTree> population_prior_;
public:
    std::size_t evaluations=0,coalescent_roots=0,cache_hits=0,rounds=0,branch_updates=0,accepted=0;
    bool stopped=false;
    std::vector<double> trace;
    Search(const Tree& s,const std::map<std::string,std::string>& m,SequenceLikelihood& seq,const std::string& criterion,
           std::size_t max_evaluations,double max_seconds):species_(s),mapping_(m),sequence_(seq),
           marginal_(true),sequence_only_(false),max_evaluations_(max_evaluations),max_seconds_(max_seconds) {
        const double mean=parse_number(criterion,"prior mean");if(mean<=0||mean>10) invalid("prior mean must be in (0,10]");
        // Fix Halton dimensions to canonical clades, independent of Newick
        // child order. Existing study inputs already use this ordering.
        std::vector<std::string> first_label(s.nodes.size());
        std::vector<NodeId> order;
        std::function<void(NodeId)> canonical_visit=[&](NodeId i) {
            if(s.nodes[i].leaf()) first_label[i]=s.nodes[i].label;
            else {
                auto children=s.nodes[i].children;
                for(auto c:children) canonical_visit(c);
                std::sort(children.begin(),children.end(),[&](auto a,auto b){return first_label[a]<first_label[b];});
                first_label[i]=first_label[children.front()];
            }
        };
        canonical_visit(s.root);
        std::function<void(NodeId)> ordered_visit=[&](NodeId i) {
            auto children=s.nodes[i].children;
            std::sort(children.begin(),children.end(),[&](auto a,auto b){return first_label[a]<first_label[b];});
            for(auto c:children) ordered_visit(c);order.push_back(i);
        };
        ordered_visit(s.root);
        const unsigned primes[]={2,3,5,7,11,13};
        for(unsigned sample=1;sample<=16;++sample) {
            auto population=research::species_populations(s,m);unsigned dimension=0;
            for(auto i:order) {
                population.nodes[i].length=0;
                if(i!=s.root&&!s.nodes[i].leaf()) {
                    unsigned index=sample;double weight=1,value=0;
                    while(index) {weight/=primes[dimension];value+=weight*(index%primes[dimension]);index/=primes[dimension];}
                    population.nodes[i].length=-mean*std::log1p(-value);++dimension;
                }
            }
            population_prior_.push_back(std::move(population));
        }
    }
    bool available() {
        if(evaluations>=max_evaluations_||elapsed()>=max_seconds_) {stopped=true;return false;}return true;
    }
    double elapsed() const {return std::chrono::duration<double>(std::chrono::steady_clock::now()-started_).count();}
    RootProfile roots(const Tree& tree,bool fresh=false) {
        const auto candidates=root_candidates(tree);std::string key;
        for(const auto& g:candidates) {const auto k=canonical_newick(g,false);if(key.empty()||k<key) key=k;}
        if(!fresh) if(auto it=cache_.find(key);it!=cache_.end()) {++cache_hits;return it->second;}
        RootProfile result;result.maximum=-INFINITY;
        for(const auto& g:candidates) {
            std::vector<double> values;double high=-INFINITY;
            for(const auto& population:population_prior_) {
                auto ll=research::coalescent_probability(population,g).log_probability;
                values.push_back(ll);high=std::max(high,ll);
            }
            double total=0;for(auto ll:values) total+=std::exp(ll-high);
            const auto p=high+std::log(total/values.size());
            result.roots[canonical_newick(g,false)]=p;result.maximum=std::max(result.maximum,p);++coalescent_roots;
        }
        double mass=0;for(const auto& [k,ll]:result.roots) {(void)k;mass+=std::exp(ll-result.maximum);}
        result.sum=result.maximum+std::log(mass);
        if(!fresh) cache_[key]=result;return result;
    }
    Score score(const Tree& tree) {
        ++evaluations;const auto ll=sequence_.evaluate(tree);
        if(sequence_only_) return {ll,0};
        const auto r=roots(tree);return {ll,marginal_?r.sum:r.maximum};
    }
    void branches(Tree& tree,Score& score,unsigned passes) {
        for(unsigned pass=0;pass<passes&&available();++pass) {
            const auto before=score.sequence;
            for(auto i:postorder(tree)) if(i!=tree.root) {
                if(!available()) break;
                const auto edge=sequence_.edge_likelihood(tree,i);
                const auto best=maximize_bounded(0,10,tree.nodes[i].length.value_or(.1),score.sequence,
                    [&](double x,double& ll) {if(!available()) return false;++evaluations;ll=edge.evaluate(x);return true;},1e-7,40);
                if(best.value>score.sequence+1e-9&&available()) {
                    tree.nodes[i].length=best.x;++evaluations;const auto ll=sequence_.evaluate(tree);++branch_updates;
                    if(std::abs(ll-best.value)>1e-7) throw std::runtime_error("MSC search branch verification failed");
                    score.sequence=ll;
                }
            }
            if(score.sequence-before<1e-7) break;
        }
    }
    std::pair<Tree,Score> run(Tree tree) {
        auto score_value=score(tree);branches(tree,score_value,12);trace.push_back(score_value.joint());
        for(rounds=0;rounds<100&&available();++rounds) {
            struct Candidate {Tree tree;Score score;};std::vector<Candidate> candidates;std::set<std::string> unique;
            for(auto& neighbor:spr_neighbors(tree,5)) {
                if(!available()) break;
                auto r=root_candidates(neighbor);
                std::string key;for(const auto& g:r) {auto k=canonical_newick(g,false);if(key.empty()||k<key) key=k;}
                if(!unique.insert(key).second) continue;
                neighbor=std::move(r.front());
                auto value=score(neighbor);candidates.push_back({std::move(neighbor),value});
            }
            std::vector<std::size_t> order(candidates.size());std::iota(order.begin(),order.end(),0);
            std::stable_sort(order.begin(),order.end(),[&](auto a,auto b) {return candidates[a].score.joint()>candidates[b].score.joint();});
            std::set<std::size_t> shortlist;for(std::size_t j=0;j<std::min<std::size_t>(8,order.size());++j) shortlist.insert(order[j]);
            std::stable_sort(order.begin(),order.end(),[&](auto a,auto b) {return candidates[a].score.sequence>candidates[b].score.sequence;});
            for(std::size_t j=0;j<std::min<std::size_t>(4,order.size());++j) shortlist.insert(order[j]);
            auto best_tree=tree;auto best_score=score_value;
            for(auto index:shortlist) {
                if(!available()) break;
                auto& c=candidates[index];branches(c.tree,c.score,6);
                if(c.score.joint()>best_score.joint()+1e-7) {best_tree=std::move(c.tree);best_score=c.score;}
            }
            if(!(best_score.joint()>score_value.joint()+1e-7)) break;
            tree=std::move(best_tree);score_value=best_score;++accepted;trace.push_back(score_value.joint());
        }
        if(rounds>=100) stopped=true;
        return {tree,score_value};
    }
};
}

int main(int argc,char** argv) {try {
    if((argc!=9&&argc!=11)||std::string(argv[1])!="infer"||std::string(argv[6])!="topology-prior") return 3;
    std::size_t max_evaluations=500000;double max_seconds=55;
    if(argc==11) {
        const std::string count=argv[9],seconds=argv[10];std::size_t used=0;
        if(count.empty()||count.find_first_not_of("0123456789")!=std::string::npos) invalid("invalid MSC evaluation cap");
        max_evaluations=std::stoull(count,&used);
        if(used!=count.size()||max_evaluations==0) invalid("invalid MSC evaluation cap");
        max_seconds=std::stod(seconds,&used);
        if(used!=seconds.size()||!std::isfinite(max_seconds)||max_seconds<=0) invalid("invalid MSC time cap");
    }
    const bool sequence_only=false;
    if(std::filesystem::exists(std::string(argv[8])+".gene_tree.nwk")||std::filesystem::exists(std::string(argv[8])+".run.json"))
        invalid("MSC output already exists; choose a fresh prefix");
    const auto species=parse_newick(read_text(argv[2]),true);const auto mapping=parse_mapping(read_text(argv[3]));
    const auto alignment=parse_fasta(read_text(argv[4]),"dna");auto initial=parse_newick(read_text(argv[5]),false);
    if(initial.leaf_labels()!=species.leaf_labels()) {
        // Labels differ across gene/species tables; validate through mapping below.
        if(initial.leaf_labels().size()!=species.leaf_labels().size()) unsupported("MSC search requires one sample per species");
    }
    initial=root_candidates(initial).front();
    for(auto i:postorder(initial)) if(i!=initial.root&&!initial.nodes[i].length) initial.nodes[i].length=.1;
    if(alignment.masks.size()!=mapping.size()) invalid("MSC alignment and mapping differ");
    for(const auto& [label,masks]:alignment.masks) {(void)masks;if(!mapping.contains(label)) invalid("MSC alignment gene missing from mapping");}
    SequenceLikelihood sequence(alignment,make_substitution(parse_model("JC",Datatype::dna),Datatype::dna));
    if(species.leaf_labels().size()<2||species.leaf_labels().size()>8||mapping.size()!=species.leaf_labels().size())
        unsupported("unknown-branch MSC requires 2..8 species and one sample each");
    std::set<std::string> mapped;for(const auto& [gene,s]:mapping) {(void)gene;mapped.insert(s);}
    if(mapped.size()!=mapping.size()) unsupported("unknown-branch MSC does not model paralogs");
    Search search(species,mapping,sequence,argv[7],max_evaluations,max_seconds);auto [tree,value]=search.run(initial);
    RootProfile fresh;
    if(!sequence_only) {
        fresh=search.roots(tree,true);
        const auto rooted=root_candidates(tree);tree=*std::max_element(rooted.begin(),rooted.end(),[&](const Tree& a,const Tree& b) {return fresh.roots.at(canonical_newick(a,false))<fresh.roots.at(canonical_newick(b,false));});
    }
    const auto seq=sequence.evaluate(tree);const auto rec=fresh.sum;
    if(std::abs(seq-value.sequence)>1e-7||std::abs(rec-value.reconciliation)>1e-8) throw std::runtime_error("MSC final uncached verification failed");
    std::ofstream gene(std::string(argv[8])+".gene_tree.nwk"),run(std::string(argv[8])+".run.json");
    if(!gene||!run) throw std::runtime_error("MSC output path is not writable");
    gene<<canonical_newick(tree)<<'\n';run<<std::setprecision(17);
    run<<"{\"model\":\"experimental_MSC_unknown_branches_discrete_prior\""
       <<",\"substitution\":\"JC\",\"species_units\":\"topology\",\"known_coalescent_parameters\":false,\"root_criterion\":\"sum\",\"prior_mean\":"<<std::stod(argv[7])
       <<",\"prior_nodes\":16,\"prior_semantics\":\"equal_mass_Halton_exponential_internal_edges\",\"input_species_lengths_used\":false"
       <<",\"prior_edge_order\":\"canonical_species_postorder\""
       <<",\"root_inferred\":"<<(sequence_only?"false":"true")<<",\"max_evaluations\":"<<max_evaluations<<",\"max_seconds\":"<<max_seconds
       <<",\"gene_times_integrated_with_sequence\":false,\"DTL_implemented\":false,\"log_sequence\":"<<seq<<",\"log_reconciliation\":"<<rec<<",\"objective\":"<<seq+rec
       <<",\"evaluations\":"<<search.evaluations<<",\"coalescent_root_evaluations\":"<<search.coalescent_roots<<",\"cache_hits\":"<<search.cache_hits<<",\"branch_updates\":"<<search.branch_updates
       <<",\"accepted_moves\":"<<search.accepted<<",\"rounds\":"<<search.rounds<<",\"partial\":"<<(search.stopped?"true":"false")<<",\"elapsed_seconds\":"<<search.elapsed()<<",\"conditional_root_weights\":[";
    bool comma=false;for(const auto& [key,ll]:fresh.roots) {if(comma) run<<',';comma=true;run<<"{\"tree\":"<<json_string(key)<<",\"log_probability\":"<<ll<<",\"weight\":"<<std::exp(ll-fresh.sum)<<"}";}
    run<<"],\"trace\":[";for(std::size_t i=0;i<search.trace.size();++i) {if(i) run<<',';run<<search.trace[i];}run<<"]}\n";
    return search.stopped?6:0;
} catch(const Error& e) {std::cerr<<e.what()<<'\n';return static_cast<int>(e.code());}
  catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;} }
