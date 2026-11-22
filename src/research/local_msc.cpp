#include "aioi/detail/cpu_budget.hpp"
#include "aioi/local_msc.hpp"
#include "aioi/error.hpp"
#include "aioi/optimize.hpp"
#include <algorithm>
#include <bit>
#include <cmath>
#include <functional>
#include <iomanip>
#include <numeric>
#include <set>
#include <sstream>

namespace aioi {
namespace {
std::string quote(const std::string& text) {
    std::string out="'";for(char c:text) {out+=c;if(c=='\'') out+=c;}return out+"'";
}
unsigned split(unsigned mask) {
    if(mask==3||mask==12) return 0;
    if(mask==5||mask==10) return 1;
    if(mask==9||mask==6) return 2;
    throw Error(ExitCode::numerical,"invalid quartet split mask");
}
double fit(Tree& tree,SequenceLikelihood& sequence,std::size_t cap,std::size_t& used,bool& limited) {
    auto evaluate=[&]() {++used;return sequence.evaluate(tree);};
    double value=evaluate();
    // Fix one root-adjacent edge at zero: five identifiable unrooted JC edges.
    const auto fixed=tree.nodes[tree.root].children[0];
    for(unsigned pass=0;pass<4;++pass) {
        const auto before=value;
        for(auto id:postorder(tree)) if(id!=tree.root&&id!=fixed) {
            if(used+1>=cap || detail::CpuBudget::expired()) {limited=true;return value;}
            const auto profile=sequence.edge_likelihood(tree,id);
            auto trial=[&](double x,double& ll) {
                if(used+1>=cap || detail::CpuBudget::expired()) {limited=true;return false;}
                ++used;ll=profile.evaluate(x);return true;
            };
            const auto best=maximize_bounded(0,10,*tree.nodes[id].length,value,trial,1e-6,12);
            if(best.value>value+1e-9) {
                tree.nodes[id].length=best.x;const auto fresh=evaluate();
                if(std::abs(fresh-best.value)>1e-7) throw Error(ExitCode::numerical,"local MSC sequence profile verification failed");
                value=fresh;
            }
            if(!best.complete) {limited=true;return value;}
        }
        if(value-before<1e-6) break;
    }
    return value;
}
}
std::array<double,3> LocalMscGuide::prior(double mean,unsigned concordant) {
    if(!std::isfinite(mean)||mean<.01||mean>10||concordant>2) invalid("local MSC prior mean must be in [0.01,10]");
    const double other=1/(3*(1+mean));std::array<double,3> out{other,other,other};out[concordant]=1-2*other;return out;
}
unsigned LocalMscGuide::quartet_split(const Tree& tree,const std::array<std::string,4>& genes) {
    std::map<std::string,unsigned> bits;for(unsigned j=0;j<4;++j) if(!bits.emplace(genes[j],1u<<j).second) invalid("quartet requires four distinct gene labels");
    std::vector<unsigned> masks(tree.nodes.size());std::optional<unsigned> result;unsigned found=0;
    for(auto i:postorder(tree)) {
        if(tree.nodes[i].leaf()) {auto it=bits.find(tree.nodes[i].label);if(it!=bits.end()) {masks[i]=it->second;found|=it->second;}}
        else {if(tree.nodes[i].children.size()!=2) invalid("local MSC requires binary trees");for(auto c:tree.nodes[i].children) masks[i]|=masks[c];}
        if(std::popcount(masks[i])==2) {auto s=split(masks[i]);if(result&&*result!=s) throw Error(ExitCode::numerical,"inconsistent induced quartet");result=s;}
    }
    if(found!=15||!result) invalid("missing quartet genes or unresolved quartet");return *result;
}
LocalMscGuide::LocalMscGuide(const Tree& species,const std::map<std::string,std::string>& mapping,
                           const Alignment& alignment,LocalMscOptions options):options_(options) {
    (void)prior(options.prior_mean,0);
    if(!options.max_windows||options.max_windows>64||!options.profile_budget) unsupported("local MSC supports 1..64 quartet windows");
    if(alignment.datatype!=Datatype::dna) unsupported("local MSC profiles support DNA JC only");
    const auto species_labels=species.leaf_labels();const std::set<std::string> valid(species_labels.begin(),species_labels.end());
    std::map<std::string,std::vector<std::string>> copies;
    for(const auto& [gene,s]:mapping) {
        if(!valid.contains(s)||!alignment.masks.contains(gene)) invalid("invalid local MSC mapping");copies[s].push_back(gene);
    }
    // Prune absent species and suppress unary nodes before defining four legs.
    // Input branch lengths are deliberately unused, including any true lengths.
    std::function<std::string(NodeId)> prune=[&](auto i) {
        const auto& n=species.nodes[i];if(n.leaf()) return copies.contains(n.label)?quote(n.label):std::string{};
        std::vector<std::string> children;for(auto c:n.children) {auto x=prune(c);if(!x.empty()) children.push_back(x);}
        if(children.empty()) return std::string{};if(children.size()==1) return children[0];
        if(children.size()!=2) invalid("local MSC species tree must be binary");return "("+children[0]+","+children[1]+")";
    };
    if(copies.size()<4) return;
    const auto s=parse_newick(prune(species.root)+";",true);
    std::vector<std::vector<NodeId>> adjacent(s.nodes.size());
    auto connect=[&](auto a,auto b) {adjacent[a].push_back(b);adjacent[b].push_back(a);};
    for(NodeId i=0;i<s.nodes.size();++i) if(i!=s.root) for(auto c:s.nodes[i].children) connect(i,c);
    connect(s.nodes[s.root].children[0],s.nodes[s.root].children[1]);
    auto representative=[&](NodeId start,NodeId previous) {
        std::string label;std::function<void(NodeId,NodeId)> visit=[&](auto i,auto p) {
            if(s.nodes[i].leaf()&&(label.empty()||s.nodes[i].label<label)) label=s.nodes[i].label;
            for(auto c:adjacent[i]) if(c!=p) visit(c,i);
        };visit(start,previous);return label;
    };
    std::vector<LocalMscWindow> possible;std::set<std::array<std::string,4>> unique;
    for(NodeId a=0;a<s.nodes.size();++a) if(adjacent[a].size()==3) for(auto b:adjacent[a]) if(a<b&&adjacent[b].size()==3) {
        std::array<std::string,4> labels;unsigned j=0;
        for(auto c:adjacent[a]) if(c!=b) labels[j++]=representative(c,a);
        for(auto c:adjacent[b]) if(c!=a) labels[j++]=representative(c,b);
        LocalMscWindow window;for(j=0;j<4;++j) window.genes[j]=copies.at(labels[j]).front();
        const std::set<std::string> first{window.genes[0],window.genes[1]};
        std::sort(window.genes.begin(),window.genes.end());if(!unique.insert(window.genes).second) continue;
        unsigned mask=0;for(j=0;j<4;++j) {window.species[j]=mapping.at(window.genes[j]);window.multicopy_species+=copies.at(window.species[j]).size()>1;if(first.contains(window.genes[j])) mask|=1u<<j;}
        window.species_split=split(mask);possible.push_back(std::move(window));
    }
    std::sort(possible.begin(),possible.end(),[](const auto& a,const auto& b){return a.genes<b.genes;});potential_windows_=possible.size();
    const auto count=std::min(options.max_windows,possible.size());
    for(std::size_t index=0;index<count&&options.evaluation_budget-evaluations_>=3;++index) {
        if(detail::CpuBudget::expired()) break;
        const auto position=count==1?possible.size()/2:index*(possible.size()-1)/(count-1);
        auto window=possible[position];window.prior=prior(options.prior_mean,window.species_split);
        Alignment local;local.datatype=Datatype::dna;local.sites=alignment.sites;local.columns=alignment.columns;
        for(const auto& gene:window.genes) local.masks[gene]=alignment.masks.at(gene);
        const unsigned pairs[3][4]={{0,1,2,3},{0,2,1,3},{0,3,1,2}};
        for(unsigned j=0;j<3;++j) {
            if(detail::CpuBudget::expired()) return; // Only complete quartets contribute to a guide.
            const auto* p=pairs[j];const auto& g=window.genes;
            auto tree=parse_newick("(("+quote(g[p[0]])+":.1,"+quote(g[p[1]])+":.1):0,("+quote(g[p[2]])+":.1,"+quote(g[p[3]])+":.1):.1);",false);
            SequenceLikelihood seq(local,make_substitution(parse_model("JC",Datatype::dna),Datatype::dna));
            const auto cap=std::min(options.profile_budget,(options.evaluation_budget-evaluations_)/(3-j));std::size_t used=0;
            window.log_sequence[j]=fit(tree,seq,cap,used,window.profile_budget_limited);evaluations_+=used;window.fitted_trees[j]=std::move(tree);
            window.log_weight[j]=window.log_sequence[j]+std::log(window.prior[j]);
        }
        const auto peak=*std::max_element(window.log_weight.begin(),window.log_weight.end());double total=0;for(auto x:window.log_weight) total+=std::exp(x-peak);
        for(auto& x:window.log_weight) x-=peak+std::log(total);windows_.push_back(std::move(window));
    }
}
double LocalMscGuide::rank(const Tree& tree) const {
    ++rank_calls_;if(windows_.empty()) unsupported("no available four-species local MSC windows");
    std::string key;for(const auto& window:windows_) key+=static_cast<char>('0'+quartet_split(tree,window.genes));
    if(auto found=cache_.find(key);found!=cache_.end()) {++cache_hits_;return found->second;}
    double value=0;for(std::size_t i=0;i<windows_.size();++i) value+=windows_[i].log_weight[static_cast<unsigned>(key[i]-'0')];
    value/=static_cast<double>(windows_.size());if(cache_.size()>=4096) cache_.clear();cache_[key]=value;return value;
}
LocalMscEtaHint LocalMscGuide::eta_hint() const {
    if(windows_.empty()) unsupported("local MSC eta guidance requires observed four-species windows");
    LocalMscEtaHint h;h.MSC_discordance=2/(3*(1+options_.prior_mean));h.slope=1-1.5*h.MSC_discordance;
    for(const auto& w:windows_) {
        const double peak=*std::max_element(w.log_sequence.begin(),w.log_sequence.end());
        std::array<double,3> q;double total=0;for(unsigned i=0;i<3;++i) {q[i]=std::exp(w.log_sequence[i]-peak);total+=q[i];}
        double entropy=0;for(auto& x:q) {x/=total;if(x>0) entropy-=x*std::log(x);}
        h.sequence_discordance+=1-q[w.species_split];h.information+=std::clamp(1-entropy/std::log(3.),0.,1.);
    }
    h.sequence_discordance/=static_cast<double>(windows_.size());h.information/=static_cast<double>(windows_.size());
    h.anchor=std::clamp((h.sequence_discordance-h.MSC_discordance)/h.slope,0.,1.);return h;
}
std::string LocalMscEtaHint::json(std::string_view mode,double strength) const {
    std::ostringstream out;out<<std::setprecision(17)<<"{\"mode\":"<<json_string(std::string(mode))
       <<",\"kind\":\"MSC_residual_single_edge_symmetric_NNI_heuristic\",\"exact_X1_projection\":false,\"is_ILS_estimate\":false,\"data_dependent\":true,\"sequence_discordance\":"<<sequence_discordance
       <<",\"MSC_prior_discordance\":"<<MSC_discordance<<",\"surrogate_slope\":"<<slope<<",\"sequence_information\":"<<information<<",\"anchor\":"<<anchor<<",\"strength\":"<<strength
       <<",\"effective_precision\":"<<(mode=="regularized"?strength*precision_factor():0)
       <<",\"formula\":\"-strength*mean_sequence_information*surrogate_slope^2*(eta-anchor)^2\",\"window_count_multiplies_precision\":false,\"is_prior_or_event_posterior\":false}";return out.str();
}
std::string LocalMscGuide::diagnostics(const Tree& tree,std::string_view mode) const {
    std::ostringstream out;out<<std::setprecision(17);
    out<<"{\"mode\":"<<json_string(std::string(mode))<<",\"kind\":\"local_MSC_prior_times_profile_sequence_guide\",\"in_objective\":false,\"is_event_posterior\":false,\"is_topology_posterior\":false,\"substitution\":\"JC\",\"input_species_lengths_used\":false,\"prior_mean\":"<<options_.prior_mean
       <<",\"prior_semantics\":\"exponential_effective_quartet_internal_coalescent_length\",\"quartets_independent\":false,\"copy_rule\":\"lexicographic_single_representative_no_orthology_assumption_verified\",\"potential_windows\":"<<potential_windows_<<",\"windows\":"<<windows_.size()<<",\"max_windows\":"<<options_.max_windows<<",\"profile_evaluations\":"<<evaluations_<<",\"profile_evaluation_budget\":"<<options_.evaluation_budget<<",\"per_topology_profile_budget\":"<<options_.profile_budget<<",\"global_branch_optimum_certified\":false,\"selection_rank_calls\":"<<rank_calls_<<",\"selection_cache_hits\":"<<cache_hits_<<",\"regions\":[";
    bool comma=false;for(const auto& w:windows_) {
        if(comma) out<<',';comma=true;out<<"{\"genes\":[";
        for(unsigned j=0;j<4;++j) {if(j) out<<',';out<<json_string(w.genes[j]);}out<<"],\"species\":[";
        for(unsigned j=0;j<4;++j) {if(j) out<<',';out<<json_string(w.species[j]);}
        const auto current=quartet_split(tree,w.genes);
        out<<"],\"species_split\":"<<w.species_split<<",\"gene_split\":"<<current<<",\"multicopy_species\":"<<w.multicopy_species<<",\"profile_budget_limited\":"<<(w.profile_budget_limited?"true":"false")<<",\"alternatives\":[";
        for(unsigned j=0;j<3;++j) {if(j) out<<',';out<<"{\"split\":"<<j<<",\"MSC_prior\":"<<w.prior[j]<<",\"log_sequence\":"<<w.log_sequence[j]<<",\"log_guide_weight\":"<<w.log_weight[j]<<",\"guide_weight\":"<<std::exp(w.log_weight[j])<<",\"profile_tree\":"<<json_string(canonical_newick(w.fitted_trees[j]))<<"}";}
        out<<"]}";
    }out<<"]}";return out.str();
}
}
