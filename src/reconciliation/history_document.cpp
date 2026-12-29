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
}
std::string history_document_json(const Tree& s,const Tree& g,const History& r,DtlParameters p,const std::string& origin,bool cond,double eta,const std::string& model){
 std::string detection="{",mapping="{";for(auto [name,value]:r.detection){if(detection.size()>1)detection+=",";detection+=json_string(name)+":"+number(value);}detection+="}";for(auto [name,value]:r.mapping){if(mapping.size()>1)mapping+=",";mapping+=json_string(name)+":"+json_string(value);}mapping+="}";
 auto si=detail::derivation_node_ids(s,"S"),hi=detail::derivation_node_ids(r.latent_tree,"H"),gi=detail::derivation_node_ids(g,"G");
 auto known=[](NodeId id,std::size_t size){if(id>=size)invalid("Unknown node in history document");};known(r.origin,si.size());
 for(const auto& e:r.events){known(e.gene,hi.size());known(e.species,si.size());unsigned arity=0;switch(e.kind){case HistoryKind::leaf:break;case HistoryKind::hidden_transfer:case HistoryKind::hidden_speciation:arity=1;known(e.marginalized,si.size());break;case HistoryKind::duplication:case HistoryKind::speciation:case HistoryKind::transfer:arity=2;break;default:invalid("Unknown history event kind");}for(unsigned i=0;i<arity;++i){known(e.genes[i],hi.size());known(e.states[i],si.size());}}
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
 out+="]}]}";
 check_size();
 return out;
}
}
