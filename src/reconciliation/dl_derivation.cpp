#include "aioi/version.hpp"
#include "aioi/derivation.hpp"
#include "aioi/error.hpp"
#include "aioi/input.hpp"
#include "aioi/sha256.hpp"
#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iterator>
#include <new>
#include <set>
#include <sstream>

namespace aioi {
namespace detail {
std::vector<NodeId> derivation_postorder(const Tree& tree) {
    if(tree.unrooted) unsupported("DL derivation requires a rooted tree");
    if(tree.nodes.empty()||tree.root>=tree.nodes.size()||tree.nodes[tree.root].parent) invalid("Invalid derivation tree root");
    std::vector<unsigned char> state(tree.nodes.size(),0);
    std::vector<std::pair<NodeId,bool>> pending{{tree.root,false}};
    std::vector<NodeId> result;std::set<std::string> labels;
    while(!pending.empty()) {
        const auto [id,done]=pending.back();pending.pop_back();
        if(id>=tree.nodes.size()) invalid("Unknown derivation tree child");
        if(done) {state[id]=2;result.push_back(id);continue;}
        if(state[id]) invalid("Cycle or repeated child in derivation tree");
        state[id]=1;const auto& node=tree.nodes[id];
        if(node.leaf()) {
            if(node.label.empty()||!labels.insert(node.label).second) invalid("Derivation leaf labels must be unique and nonempty");
        } else if(node.children.size()!=2) unsupported("DL derivation requires binary trees");
        pending.emplace_back(id,true);
        for(auto child:node.children) {
            if(child>=tree.nodes.size()||tree.nodes[child].parent!=id) invalid("Inconsistent derivation tree parent");
            pending.emplace_back(child,false);
        }
    }
    if(result.size()!=tree.nodes.size()) invalid("Disconnected derivation tree");
    return result;
}
std::vector<std::string> derivation_node_ids(const Tree& tree,const std::string& space) {
    std::vector<std::vector<std::string_view>> leaves(tree.nodes.size());
    std::vector<std::string> ids(tree.nodes.size());
    // Each ID stays in its original slot until all collision checks finish.
    std::set<std::string_view> signatures;
    for(auto id:derivation_postorder(tree)) {
        const auto& node=tree.nodes[id];
        auto& labels=leaves[id];
        if(node.leaf()) labels.push_back(node.label);
        else {
            // Validated binary children are already sorted. Moving out the
            // lists also releases them after their only parent consumes them.
            auto left=std::move(leaves[node.children[0]]);
            auto right=std::move(leaves[node.children[1]]);
            labels.reserve(left.size()+right.size());
            std::merge(left.begin(),left.end(),right.begin(),right.end(),std::back_inserter(labels));
        }
        std::string key="[";
        for(std::size_t j=0;j<labels.size();++j) {if(j) key+=",";key+=json_string(labels[j]);}key+="]";
        ids[id]=space+":"+sha256(key);
        if(!signatures.insert(ids[id]).second) throw Error(ExitCode::numerical,"Clade ID collision or duplicate clade");
    }
    return ids;
}
namespace {
double log_positive(double value) {return value>0?std::log(value):-std::numeric_limits<double>::infinity();}
using Counts=std::map<std::string,unsigned>;
struct Cell {
    double weight=-std::numeric_limits<double>::infinity();
    DlEventKind kind=DlEventKind::leaf;
    NodeId next=absent_node;
    bool swap=false;
};
}
DlDerivation traceback_dl(const Tree& species,const std::map<std::string,std::string>& mapping,
                         const Tree& observed,const DlWeights& w,std::size_t max_cells) try {
    const auto n=species.nodes.size();
    if(!n||observed.nodes.size()>max_cells/n) throw Error(ExitCode::resource,"DL traceback exceeds configured cell ceiling");
    const auto so=derivation_postorder(species),go=derivation_postorder(observed);
    if(!(w.mean_bound<1-1e-12)) throw Error(ExitCode::numerical,"DL traceback lacks subcriticality certificate");
    double bound=0;
    for(auto s:so) {
        double ah=2*w.pd[s]*w.extinction[s]*w.certificate[s];
        const auto& c=species.nodes[s].children;
        if(!c.empty()) ah+=w.ps[s]*(w.extinction[c[1]]*w.certificate[c[0]]+w.extinction[c[0]]*w.certificate[c[1]]);
        if(!(w.certificate[s]>0&&std::isfinite(w.certificate[s]))) throw Error(ExitCode::numerical,"Invalid DL hidden certificate");
        bound=std::max(bound,ah/w.certificate[s]);
        if(!(w.pd[s]*w.extinction[s]<1)) throw Error(ExitCode::numerical,"Noncontracting DL duplication cycle");
    }
    if(!(bound<1-1e-12)) throw Error(ExitCode::numerical,"DL hidden paths are not certified contracting");
    const auto sid=derivation_node_ids(species,"S"),gid=derivation_node_ids(observed,"H");
    auto ordered=[](const Tree& t,const std::vector<std::string>& ids,NodeId id) {
        std::array<NodeId,2> c{t.nodes[id].children[0],t.nodes[id].children[1]};
        if(ids[c[1]]<ids[c[0]]) std::swap(c[0],c[1]);return c;
    };
    std::vector<Counts> counts(observed.nodes.size());
    std::vector<Cell> cells(observed.nodes.size()*n);
    auto at=[&](NodeId g,NodeId s)->Cell& {return cells[g*n+s];};
    for(auto g:go) {
        const auto& node=observed.nodes[g];double label=0;
        std::array<NodeId,2> gc{absent_node,absent_node};
        if(node.leaf()) {
            const auto found=mapping.find(node.label);
            if(found==mapping.end()) invalid("Missing gene mapping in DL traceback");
            counts[g][found->second]=1;
        } else {
            gc=ordered(observed,gid,g);counts[g]=counts[gc[0]];
            for(const auto& [name,count]:counts[gc[1]]) counts[g][name]+=count;
            for(const auto& [name,total]:counts[g]) {
                const auto a=counts[gc[0]].contains(name)?counts[gc[0]].at(name):0;
                const auto b=counts[gc[1]].contains(name)?counts[gc[1]].at(name):0;
                if(a&&b) label+=std::lgamma(a+1.0)+std::lgamma(b+1.0)-std::lgamma(total+1.0);
            }
        }
        for(auto s:so) {
            auto& best=at(g,s);
            auto take=[&](double value,DlEventKind kind,bool swap=false,NodeId next=absent_node) {
                if(value>best.weight) best={value,kind,next,swap};
            };
            if(node.leaf()) {
                if(species.nodes[s].leaf()&&species.nodes[s].label==mapping.at(node.label))
                    take(log_positive(w.ps[s])+log_positive(w.detection[s]),DlEventKind::leaf);
            } else {
                // Two ordered duplication assignments are alternatives, never 2*pD.
                for(bool flip:{false,true}) {
                    const auto a=gc[flip?1:0],b=gc[flip?0:1];
                    take(log_positive(w.pd[s])+label+at(a,s).weight+at(b,s).weight,DlEventKind::duplication,flip);
                }
                if(!species.nodes[s].leaf()) {
                    const auto sc=ordered(species,sid,s);
                    for(bool flip:{false,true}) {
                        const auto a=gc[flip?1:0],b=gc[flip?0:1];
                        take(log_positive(w.ps[s])+label+at(a,sc[0]).weight+at(b,sc[1]).weight,DlEventKind::speciation,flip);
                    }
                }
            }
            if(!species.nodes[s].leaf()) {
                const auto sc=ordered(species,sid,s);
                for(unsigned slot=0;slot<2;++slot)
                    take(log_positive(w.ps[s])+log_positive(w.extinction[sc[1-slot]])+at(g,sc[slot]).weight,DlEventKind::hidden_speciation,false,sc[slot]);
            }
        }
    }
    DlDerivation result;result.latent_tree=observed;result.cells=cells.size();result.hidden_contraction_bound=bound;
    for(NodeId g=0;g<observed.nodes.size();++g) {
        result.latent_tree.nodes[g].length.reset();
        if(!observed.nodes[g].leaf()) {const auto c=ordered(observed,gid,g);result.latent_tree.nodes[g].children={c[0],c[1]};result.latent_tree.nodes[g].label.clear();}
    }
    auto origins=so;std::sort(origins.begin(),origins.end(),[&](auto a,auto b){return sid[a]<sid[b];});
    result.log_unconditional=-std::numeric_limits<double>::infinity();
    for(auto s:origins) {
        const auto value=log_positive(w.origin[s])+at(observed.root,s).weight;
        if(value>result.log_unconditional) {result.log_unconditional=value;result.origin=s;}
    }
    if(!std::isfinite(result.log_unconditional)) throw Error(ExitCode::numerical,"No positive DL representative derivation");
    result.log_ascertainment_correction=w.ascertainment?-std::log(w.z):0;
    result.log_weight=result.log_unconditional+result.log_ascertainment_correction;
    std::vector<std::pair<NodeId,NodeId>> pending{{observed.root,result.origin}};
    while(!pending.empty()) {
        auto [g,s]=pending.back();pending.pop_back();
        while(at(g,s).kind==DlEventKind::hidden_speciation) {
            const auto next=at(g,s).next;const auto& c=species.nodes[s].children;
            const auto empty=c[0]==next?c[1]:c[0];
            result.events.push_back({DlEventKind::hidden_speciation,g,s,{g,absent_node},{next,absent_node},empty});s=next;
        }
        const auto& cell=at(g,s);
        if(observed.nodes[g].leaf()) {result.events.push_back({DlEventKind::leaf,g,s});continue;}
        auto gc=ordered(observed,gid,g);if(cell.swap) std::swap(gc[0],gc[1]);
        const auto sc=cell.kind==DlEventKind::duplication?std::array<NodeId,2>{s,s}:ordered(species,sid,s);
        result.events.push_back({cell.kind,g,s,gc,sc});
        pending.emplace_back(gc[1],sc[1]);pending.emplace_back(gc[0],sc[0]);
    }
    return result;
} catch(const std::bad_alloc&) {throw Error(ExitCode::resource,"DL traceback allocation failed");}
}
namespace {
std::string finite_number(double value) {
    if(!std::isfinite(value)) throw Error(ExitCode::numerical,"Nonfinite DL derivation field");
    std::ostringstream out;out<<std::setprecision(17)<<value;return out.str();
}
std::string tree_json(const Tree& t,const std::vector<std::string>& ids,const std::string& space) {
    auto order=detail::derivation_postorder(t);std::sort(order.begin(),order.end(),[&](auto a,auto b){return ids[a]<ids[b];});
    std::string out="{\"id\":"+json_string(space)+",\"root\":"+json_string(ids[t.root])+",\"branch_length_unit\":\"unspecified\",\"nodes\":[";
    for(std::size_t i=0;i<order.size();++i) {
        const auto g=order[i];if(i) out+=",";
        out+="{\"id\":"+json_string(ids[g])+",\"label\":"+json_string(t.nodes[g].label)+",\"branch_length\":null,\"children\":[";
        auto c=t.nodes[g].children;std::sort(c.begin(),c.end(),[&](auto a,auto b){return ids[a]<ids[b];});
        for(std::size_t j=0;j<c.size();++j) {if(j) out+=",";out+=json_string(ids[c[j]]);}out+="]}";
    }
    return out+"]}";
}
}
std::string dl_derivation_json(const DlDerivation& r,const Tree& species) {
    const auto s=detail::derivation_node_ids(species,"S"),g=detail::derivation_node_ids(r.latent_tree,"H");
    std::string out="{\"kind\":\"dl_representative_derivation\",\"schema_version\":\"0.1.0\",\"software_version\":" + json_string(software_version) + ",\"model_id\":\"undated_DL\",\"history_kind\":\"representative\",\"selection\":{\"method\":\"viterbi_derivation\",\"measurement\":\"partially_marginalized_ordered_derivation_v1\",\"tie_rule\":\"strict_double_max_then_stable_clade_source_order_v1\",\"nonobserved_side_trees\":\"integrated_in_E\",\"is_full_R_MAP\":false,\"is_marginal_H_MAP\":false},\"origin\":"+json_string(s.at(r.origin))+",\"log_unconditional\":"+finite_number(r.log_unconditional)+",\"log_ascertainment_correction\":"+finite_number(r.log_ascertainment_correction)+",\"log_weight\":"+finite_number(r.log_weight)+",\"hidden_contraction_bound\":"+finite_number(r.hidden_contraction_bound)+",\"cells\":"+std::to_string(r.cells)+",\"trees\":["+tree_json(species,s,"S")+","+tree_json(r.latent_tree,g,"H")+"],\"events\":[";
    for(std::size_t i=0;i<r.events.size();++i) {
        const auto& e=r.events[i];if(i) out+=",";
        const std::string type=e.kind==DlEventKind::leaf?"leaf":e.kind==DlEventKind::duplication?"duplication":"speciation";
        const unsigned arity=e.kind==DlEventKind::leaf?0:e.kind==DlEventKind::hidden_speciation?1:2;
        out+="{\"id\":"+json_string("event:"+std::to_string(i))+",\"type\":"+json_string(type)+",\"lower_node\":"+json_string(g.at(e.gene))+",\"upper_node\":"+json_string(s.at(e.species))+",\"observed_arity\":"+std::to_string(arity)+",\"ordered_gene_children\":[";
        for(unsigned j=0;j<arity;++j) {if(j) out+=",";out+=json_string(g.at(e.gene_children[j]));}out+="],\"ordered_species_children\":[";
        for(unsigned j=0;j<arity;++j) {if(j) out+=",";out+=json_string(s.at(e.species_children[j]));}
        out+="],\"marginalized_species\":"+(e.marginalized_species==absent_node?"null":json_string(s.at(e.marginalized_species)))+",\"support\":null,\"time\":null}";
    }
    return out+"]}";
}
}
