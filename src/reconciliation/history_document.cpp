#include "event_counts.hpp"
#include "aioi/version.hpp"
#include "aioi/history.hpp"
#include "aioi/reconciliation.hpp"
#include "aioi/error.hpp"
#include "aioi/json.hpp"
#include <algorithm>
#include <cmath>
#include <string_view>
namespace aioi {
namespace {
std::string number(double x) {
    if (!std::isfinite(x)) throw Error(ExitCode::numerical,"Nonfinite document number");
    return Json(x).dump();
}
std::string tree(const Tree& t,const std::vector<std::string>& ids,const std::string& name,const std::string& unit){auto order=detail::derivation_postorder(t);std::sort(order.begin(),order.end(),[&](auto a,auto b){return ids[a]<ids[b];});std::string out="{\"id\":"+json_string(name)+",\"root\":"+json_string(ids[t.root])+",\"branch_length_unit\":"+json_string(unit)+",\"nodes\":[";for(auto id:order){if(out.back()!= '[')out+=",";out+="{\"id\":"+json_string(ids[id])+",\"label\":"+json_string(t.nodes[id].label)+",\"branch_length\":"+(t.nodes[id].length?number(*t.nodes[id].length):"null")+",\"children\":[";auto c=t.nodes[id].children;std::sort(c.begin(),c.end(),[&](auto a,auto b){return ids[a]<ids[b];});for(auto child:c){if(out.back()!='[')out+=",";out+=json_string(ids[child]);}out+="]}";}return out+"]}";}

// Match actual descendant sets across namespaces. Number G leaves in DFS
// order. A clade of H is a clade of G exactly when its span is contiguous
// and that interval occurs in G. This also checks cross-tree ID collisions.
std::vector<NodeId> clade_matches(const Tree& g,const Tree& h) {
    using Span=std::pair<std::size_t,std::size_t>;
    std::map<std::string_view,std::size_t> rank;
    std::map<Span,NodeId> clades;
    std::vector<NodeId> result(h.nodes.size(),absent_node);
    for(const auto* tree:{&g,&h}) {
        std::vector<Span> spans(tree->nodes.size());
        std::vector<std::size_t> counts(tree->nodes.size());
        for(auto id:detail::derivation_postorder(*tree)) {
            const auto& node=tree->nodes[id];
            auto& [lo,hi]=spans[id];
            if(node.leaf()) {
                if(tree==&g) rank.emplace(node.label,rank.size());
                if(!rank.contains(node.label)) invalid("Unknown H leaf");
                lo=hi=rank.at(node.label);
                counts[id]=1;
            } else {
                auto a=node.children[0],b=node.children[1];
                lo=std::min(spans[a].first,spans[b].first);
                hi=std::max(spans[a].second,spans[b].second);
                counts[id]=counts[a]+counts[b];
            }
            if(tree==&g) clades.emplace(spans[id],id);
            else if(hi-lo+1==counts[id]) {
                if(auto it=clades.find(spans[id]);it!=clades.end()) result[id]=it->second;
            }
        }
    }
    return result;
}

void branch_rows(std::string& out,const Tree& s,const Tree& g,const History& r,
                 const std::vector<std::string>& si,const std::vector<std::string>& hi,
                 const std::vector<std::string>& gi) {
    const auto& h=r.latent_tree;
    const auto match=clade_matches(g,h);
    std::vector<std::string> blocks(hi.size()),unmatched(gi.size());
    for(std::size_t i=0;i<r.blocks.size();++i) {
        const auto& b=r.blocks[i];
        if(match[b.source]!=b.target || match[b.consumed]!=absent_node)
            invalid("Inconsistent X1 branch correspondence");
        const auto id="X1:"+std::to_string(i);
        blocks[b.source]=blocks[b.consumed]=unmatched[b.target_consumed]=id;
    }
    std::vector<bool> covered(gi.size());
    for(NodeId a=0;a<hi.size();++a) {
        if(match[a]==absent_node) {
            if(blocks[a].empty()) invalid("Unexplained H branch");
        } else {
            if(hi[a].substr(2)!=gi[match[a]].substr(2) || !unmatched[match[a]].empty())
                invalid("Clade identity disagrees with X1 or stable IDs");
            covered[match[a]]=true;
        }
    }
    out+=R"(,"annotations":{"branch_correspondence":{"version":1,"history":"representative","support":"not_evaluated","rows":[)";
    auto location=[](const Tree& tree,NodeId id)->Json {
        if(id==absent_node) return {};
        return std::string(id==tree.root?"root":"edge");
    };
    auto ref=[](const auto& ids,NodeId id)->Json {
        if(id==absent_node) return {};
        if(id>=ids.size()) invalid("Unknown branch correspondence node");
        return ids[id];
    };
    auto parent=[&](const Tree& tree,const auto& ids,NodeId id)->Json {
        if(id==absent_node) return {};
        return ref(ids,tree.nodes[id].parent.value_or(absent_node));
    };
    auto row=[&](NodeId a,NodeId b,NodeId u,const std::string& block,const std::string& id,
                 const std::string& type,const HistoryEvent* e) {
        const bool t=e && (e->kind==HistoryKind::transfer || e->kind==HistoryKind::hidden_transfer);
        const unsigned recipient=e && e->kind==HistoryKind::hidden_transfer?0:1;
        const auto empty=e?e->marginalized:absent_node;
        const auto relation=a==absent_node?"G_only_X1":b==absent_node?"H_only_X1":"exact_descendants";
        Json item=Json::Object{
            {"relation",std::string(relation)},{"x1_block",block.empty()?Json():Json(block)},
            {"H",ref(hi,a)},{"H_position",location(h,a)},{"H_parent",parent(h,hi,a)},
            {"G",ref(gi,b)},{"G_position",location(g,b)},{"G_parent",parent(g,gi,b)},
            {"S",ref(si,u)},{"S_position",location(s,u)},{"S_parent",parent(s,si,u)},
            {"event_id",id.empty()?Json():Json(id)},{"event_type",type.empty()?Json():Json(type)},
            {"donor_S",t?ref(si,u):Json()},{"recipient_S",t?ref(si,e->states[recipient]):Json()},
            {"donor_H",t && recipient==1?ref(hi,e->genes[0]):Json()},
            {"recipient_H",t?ref(hi,e->genes[recipient]):Json()},
            {"empty_S",ref(si,empty)},{"empty_observation_is_loss",false},{"conditional_probability",nullptr}};
        if(out.back()!='[') out+=',';
        out+=item.dump();
        if(out.size()>detail::history_json_limit)
            throw Error(ExitCode::resource,"Branch table exceeds history document ceiling");
    };
    row(h.root,match[h.root],r.origin,blocks[h.root],"origin","origin",nullptr);
    for(std::size_t i=0;i<r.events.size();++i) {
        const auto& e=r.events[i];
        auto type=e.kind==HistoryKind::leaf?"leaf":e.kind==HistoryKind::duplication?"duplication":
            e.kind==HistoryKind::transfer?"T2":e.kind==HistoryKind::hidden_transfer?"T1":
            e.kind==HistoryKind::speciation?"speciation":"speciation_one_observed";
        row(e.gene,match[e.gene],e.species,blocks[e.gene],"event:"+std::to_string(i),type,&e);
    }
    for(NodeId b=0;b<gi.size();++b) if(!covered[b]) {
        if(unmatched[b].empty()) invalid("Unexplained G branch");
        row(absent_node,b,absent_node,unmatched[b],"","",nullptr);
    }
    out+="]}}";
}
}
std::string history_document_json(const Tree& s,const Tree& g,const History& r,DtlParameters p,const std::string& origin,bool cond,double eta,const std::string& model){
 std::string detection="{",mapping="{";for(auto [name,value]:r.detection){if(detection.size()>1)detection+=",";detection+=json_string(name)+":"+number(value);}detection+="}";for(auto [name,value]:r.mapping){if(mapping.size()>1)mapping+=",";mapping+=json_string(name)+":"+json_string(value);}mapping+="}";
 auto si=detail::derivation_node_ids(s,"S"),hi=detail::derivation_node_ids(r.latent_tree,"H"),gi=detail::derivation_node_ids(g,"G");
 auto known=[](NodeId id,std::size_t size){if(id>=size)invalid("Unknown node in history document");};known(r.origin,si.size());
 for(const auto& e:r.events) {
    known(e.gene,hi.size());
    known(e.species,si.size());
    unsigned arity=0;
    switch(e.kind) {
    case HistoryKind::leaf: break;
    case HistoryKind::hidden_transfer: case HistoryKind::hidden_speciation: arity=1; break;
    case HistoryKind::duplication: case HistoryKind::speciation: case HistoryKind::transfer: arity=2; break;
    default: invalid("Unknown history event kind");
    }
    if(arity==1) {
        known(e.marginalized,si.size());
        if(e.kind==HistoryKind::hidden_transfer && e.marginalized!=e.species)
            invalid("Incorrect hidden transfer boundary");
        if(e.kind==HistoryKind::hidden_speciation) {
            const auto& children=s.nodes[e.species].children;
            if(children.size()!=2 || !((children[0]==e.marginalized && children[1]==e.states[0]) ||
                                      (children[1]==e.marginalized && children[0]==e.states[0])))
                invalid("Incorrect hidden speciation boundary");
        }
    } else if(e.marginalized!=absent_node) invalid("Unexpected marginalized branch");
    for(unsigned i=0;i<2;++i) {
        if(i<arity) {
            known(e.genes[i],hi.size());
            known(e.states[i],si.size());
        } else if(e.genes[i]!=absent_node || e.states[i]!=absent_node)
            invalid("Unexpected history child reference");
    }
 }
 for(const auto& b:r.blocks){known(b.source,hi.size());known(b.consumed,hi.size());known(b.target,gi.size());known(b.target_consumed,gi.size());for(auto node:b.boundary)known(node,gi.size());if(b.resolution!=1&&b.resolution!=2)invalid("Unknown X1 resolution in document");}

 detail::EventCounts counts;
 for(const auto& event:r.events) counts.add(event.kind);
 std::map<std::string_view,NodeId> boundaries_by_clade;
 if(!r.blocks.empty()) for(NodeId h=0;h<hi.size();++h)
     boundaries_by_clade.emplace(std::string_view(hi[h]).substr(2),h);
 std::vector<detail::XScope> scopes;
 for(const auto& block:r.blocks) {
  scopes.push_back(detail::x_scope(g,r.mapping,block));
  counts.add(scopes.back());
 }
 std::string out="{\"schema_version\":\"0.1.0\",\"kind\":\"reconciliation_document\",\"title\":"+json_string("aioi "+model+" representative derivation")+",\"provenance\":{\"software\":\"aioi\",\"software_version\":" + json_string(software_version) + ",\"format\":\"native_fixed_state\",\"side_histories\":\"integrated_in_E\"},\"trees\":["+tree(s,si,"S","unspecified")+","+tree(r.latent_tree,hi,"H","unspecified")+","+tree(g,gi,"G","substitutions_per_site")+"],\"reconciliations\":[{\"id\":\"H_to_S\",\"lower_tree\":\"H\",\"upper_tree\":\"S\",\"history_kind\":\"representative\",\"selection\":{\"method\":\"viterbi_derivation\",\"measurement\":\"partially_marginalized_ordered_derivation_v1\",\"tie_rule\":\"strict_double_then_stable_clade_event_order_v1\",\"is_full_R_MAP\":false,\"is_marginal_H_MAP\":false},\"model\":{\"id\":"+json_string("undated_"+model)+",\"conditions\":{\"duplication\":"+number(p.duplication)+",\"transfer\":"+number(p.transfer)+",\"loss\":"+number(p.loss)+",\"origin\":"+json_string(origin)+",\"ascertainment\":"+json_string(cond?"at-least-one":"none")+",\"eta\":"+number(eta)+",\"time\":\"undated\",\"detection\":"+detection+",\"mapping\":"+mapping+"}},\"summary\":{\"representative_counts\":"+counts.report().dump()+",\"log_weight\":"+number(r.log_weight)+",\"log_unconditional\":"+number(r.log_unconditional)+",\"log_ascertainment_correction\":"+number(r.log_correction)+",\"hidden_contraction_bound\":"+number(r.hidden_bound)+",\"cells\":"+std::to_string(r.cells)+"},\"events\":[{\"id\":\"origin\",\"type\":\"origin\",\"lower_node\":"+json_string(hi[r.latent_tree.root])+",\"upper_node\":"+json_string(si[r.origin])+",\"support\":null,\"time\":null}";
 auto check_size=[&] {
  if(out.size()>detail::history_json_limit)
      throw Error(ExitCode::resource,"History document exceeds 384 MiB ceiling");
 };
 for(std::size_t i=0;i<r.events.size();++i){
  check_size();
  const auto& e=r.events[i];bool hidden=e.kind==HistoryKind::hidden_transfer||e.kind==HistoryKind::hidden_speciation;bool transfer=e.kind==HistoryKind::transfer||e.kind==HistoryKind::hidden_transfer;auto kind=transfer?"transfer":e.kind==HistoryKind::leaf?"leaf":e.kind==HistoryKind::duplication?"duplication":"speciation";
  out+=",{\"id\":"+json_string("event:"+std::to_string(i))+",\"type\":"+json_string(kind)+",\"lower_node\":"+json_string(hi[e.gene])+",\"upper_node\":"+json_string(si[e.species])+",\"support\":null,\"time\":null";
  if(transfer)out+=",\"donor_node\":"+json_string(si[e.species])+",\"recipient_node\":"+json_string(si[e.states[hidden?0:1]])+",\"recipient_lower_node\":"+json_string(hi[e.genes[hidden?0:1]]);
  out+=",\"annotations\":{\"observed_arity\":"+std::to_string(e.kind==HistoryKind::leaf?0:hidden?1:2)+",\"ordered_gene_children\":[";for(unsigned j=0;j<(e.kind==HistoryKind::leaf?0:hidden?1:2);++j){if(j)out+=",";out+=json_string(hi[e.genes[j]]);}out+="],\"ordered_species_children\":[";for(unsigned j=0;j<(e.kind==HistoryKind::leaf?0:hidden?1:2);++j){if(j)out+=",";out+=json_string(si[e.states[j]]);}out+="],\"marginalized_species\":"+(hidden?json_string(si[e.marginalized]):"null")+",\"empty_observation_is_loss\":false}}";
 }
 out+="]}],\"transformations\":[{\"id\":\"H_to_G\",\"source_tree\":\"H\",\"target_tree\":\"G\",\"model_id\":"+json_string(reconciliation_has_x1(model)?"X1":"identity")+",\"blocks\":[";
 for(std::size_t i=0;i<r.blocks.size();++i) {
  check_size();
  const auto& b=r.blocks[i];
  if(i) out+=",";
  const std::array<NodeId,3> boundaries{b.boundary[b.resolution-1],b.boundary[2],b.boundary[2-b.resolution]};
  out+="{\"id\":"+json_string("X1:"+std::to_string(i))+
       ",\"source_nodes\":["+json_string(hi[b.source])+","+json_string(hi[b.consumed])+
       "],\"target_nodes\":["+json_string(gi[b.target])+","+json_string(gi[b.target_consumed])+
       "],\"resolution\":1,\"annotations\":{\"x1_scope\":"+json_string(detail::x_scope_names[static_cast<unsigned>(scopes[i])])+
       "},\"boundaries\":[";
  for(auto id:boundaries) {
   if(out.back()!='[') out+=",";
   const auto h=boundaries_by_clade.find(std::string_view(gi[id]).substr(2));
   if(h==boundaries_by_clade.end()) throw Error(ExitCode::numerical,"Missing X1 document boundary");
   out+="{\"source_node\":"+json_string(hi[h->second])+",\"target_node\":"+json_string(gi[id])+"}";
  }
  out+="]}";
 }
 out+="]}]";
 branch_rows(out,s,g,r,si,hi,gi);
 out+="}";
 check_size();
 return out;
}
}
