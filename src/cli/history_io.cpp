#include "aioi/history_io.hpp"
#include "aioi/reconciliation.hpp"
#include "aioi/search.hpp"
#include "aioi/sha256.hpp"
#include "aioi/error.hpp"
#include <chrono>
#include <algorithm>
#include <cmath>
#include <fstream>
#include <iostream>
#include <set>
#include <unistd.h>
namespace aioi {
namespace {
std::string saved_tree_newick(const Tree& tree) {
 std::string out;
 auto visit=[&](auto&& self,NodeId id)->void {
  const auto& node=tree.nodes[id];
  if(!node.leaf()) {
   out+='(';
   for(std::size_t i=0;i<node.children.size();++i) {
    if(i) out+=',';
    self(self,node.children[i]);
   }
   out+=')';
  }
  if(!node.label.empty()) {
   out+='\'';
   for(char c:node.label) {
    out+=c;
    if(c=='\'') out+='\'';
   }
   out+='\'';
  }
  if(node.length) {
   out+=':';
   out+=Json(*node.length).dump();
  }
 };
 visit(visit,tree.root);
 out+=';';
 return out;
}
}
Json fixed_history_state(const Tree& s,const Tree& g,const QualityResult& q,const std::map<std::string,std::string>& mapping,DtlParameters p,const std::string& origin,bool cond,double eta,const std::string& model,double score,const std::string& units){
 detail::derivation_postorder(s);detail::derivation_postorder(g);

 Json::Object rho,m;for(auto [name,item]:q.species)rho.emplace(name,item.detection);for(auto [name,species]:mapping)m.emplace(name,species);
 return Json(Json::Object{{"kind",std::string("fixed_reconciliation_state")},{"schema_version",std::string("0.1.0")},{"species_tree",saved_tree_newick(s)},{"gene_tree",saved_tree_newick(g)},{"mapping",m},{"detection",rho},{"duplication",p.duplication},{"transfer",p.transfer},{"loss",p.loss},{"origin",origin},{"ascertainment",cond},{"eta",eta},{"model",model},{"log_reconciliation",score},{"species_units",units}});
}
namespace {
std::filesystem::path resolved_path(const std::filesystem::path& p){return std::filesystem::weakly_canonical(p);}
void transaction(const std::map<std::filesystem::path,std::string>& outputs,bool force,const std::vector<std::filesystem::path>& inputs){
 std::vector<std::pair<std::filesystem::path,std::string>> ordered(outputs.begin(),outputs.end());
 std::stable_sort(ordered.begin(),ordered.end(),[](const auto& a,const auto& b){return a.first.string().ends_with(".completed.json")<b.first.string().ends_with(".completed.json");});
 auto preflight=[&](){std::set<std::filesystem::path> distinct;for(const auto& [path,text]:ordered){(void)text;
  if(std::any_of(inputs.begin(),inputs.end(),[&](const auto& input){return resolved_path(path)==resolved_path(input)||(std::filesystem::exists(path)&&std::filesystem::exists(input)&&std::filesystem::equivalent(path,input));})||!distinct.insert(resolved_path(path)).second)invalid("History output aliases input/another output");
  const auto status=std::filesystem::symlink_status(path);if(std::filesystem::is_symlink(status)||(std::filesystem::exists(status)&&(!force||!std::filesystem::is_regular_file(status))))invalid("History output exists or is not a regular file: "+path.string());
 }};
 preflight();
 const auto parent=outputs.begin()->first.parent_path();std::filesystem::create_directories(parent.empty()?".":parent);
 struct OutputLock {std::filesystem::path path;explicit OutputLock(std::filesystem::path p):path(std::move(p)){if(!std::filesystem::create_directory(path))throw Error(ExitCode::resource,"History output prefix is locked; inspect the existing transaction");}~OutputLock(){std::error_code error;std::filesystem::remove(path,error);}};
 auto lock_path=outputs.begin()->first;lock_path+=".writer-lock";OutputLock lock(lock_path);preflight();
 auto stage=(parent.empty()?std::filesystem::path("."):parent)/(".aioi-history-"+std::to_string(getpid())+"-"+std::to_string(std::chrono::steady_clock::now().time_since_epoch().count()));if(!std::filesystem::create_directory(stage))throw Error(ExitCode::resource,"Cannot create history staging directory");
 std::vector<std::filesystem::path> installed;try{
  std::size_t i=0;for(auto [path,content]:ordered){std::ofstream stream(stage/(std::to_string(i++)+".new"),std::ios::binary);stream<<content;stream.close();if(!stream)throw Error(ExitCode::resource,"Cannot stage history output");}
  preflight();i=0;for(auto [path,content]:ordered){(void)content;if(std::filesystem::exists(path)){std::filesystem::rename(path,stage/(std::to_string(i)+".old"));}std::filesystem::rename(stage/(std::to_string(i++)+".new"),path);installed.push_back(path);}
 }catch(...){bool rollback_failed=false;std::error_code error;for(const auto& path:installed){std::filesystem::remove(path,error);rollback_failed|=bool(error);}std::size_t i=0;for(const auto& [path,content]:ordered){(void)content;auto old=stage/(std::to_string(i++)+".old");if(std::filesystem::exists(old,error)){std::filesystem::rename(old,path,error);rollback_failed|=bool(error);}else rollback_failed|=bool(error);}if(rollback_failed)throw Error(ExitCode::resource,"History rollback incomplete; original backups retained in "+stage.string());std::filesystem::remove_all(stage);throw;}
 // The completion marker is installed. Cleanup can no longer roll back a
 // committed bundle after some old backups have already been deleted.
 std::error_code cleanup_error;std::filesystem::remove_all(stage,cleanup_error);if(cleanup_error)throw Error(ExitCode::resource,"History bundle committed; staging cleanup failed: "+stage.string());
}
Json legacy_state(const Json& run){
 const auto& inputs=run.at("inputs");
 for(const auto& [name,item]:inputs.object()) {
     (void)name;
     if(!item.null() && sha256_file(item.at("path").string())!=item.at("sha256").string())
         invalid("Saved input hash changed; cannot restore exact state");
 }
 ValidationOptions options;options.species_tree=inputs.at("species_tree").at("path").string();options.gene_tree=inputs.at("gene_tree").at("path").string();options.alignment=inputs.at("alignment").at("path").string();options.mapping=inputs.at("mapping").at("path").string();if(!inputs.at("species_quality").null())options.species_quality=inputs.at("species_quality").at("path").string();
 const auto& model=run.at("model");options.datatype=model.at("datatype").string();options.model=model.at("substitution").string();options.species_units=model.at("species_units").string();options.dtl_mode=model.at("dtl_mode").string();options.reconciliation=model.at("reconciliation").string();options.origin=model.at("origin").at("mode").string();options.ascertainment=model.at("ascertainment").string();double eta=model.at("eta").null()?0:model.at("eta").number();options.x_rate="fixed:"+Json(eta).dump();
 const auto& args=run.at("arguments").array();for(std::size_t i=0;i+1<args.size();++i){auto name=args[i].string();if(name=="--default-detection")options.default_detection=parse_number(args[i+1].string(),name);else if(name=="--fragmented-weight")options.fragmented_weight=parse_number(args[i+1].string(),name);}
 auto report=validate_inputs(options);const auto& rates=model.at("dtl_parameters");DtlParameters p{rates.at("duplication").number(),rates.at("transfer").number(),rates.at("loss").number()};auto g=parse_newick(run.at("outputs").at("gene_tree_newick").string(),false);
 return fixed_history_state(report.species_tree,g,report.quality,parse_mapping(read_text(options.mapping)),p,options.origin,options.ascertainment=="at-least-one",eta,options.reconciliation,run.at("scores").at("log_reconciliation").number(),options.species_units);
}
}
int restore_history(int argc,char** argv)try{
 std::filesystem::path run_path,prefix;bool force=false;std::set<std::string> seen;
 for(int i=2;i<argc;++i){std::string key=argv[i];if(!seen.insert(key).second)invalid("Duplicate reconcile option");if(key=="--force"){force=true;continue;}if(key!="--run"&&key!="--prefix")unsupported("Unsupported reconcile option: "+key);if(++i==argc)invalid("Missing reconcile option value");if(key=="--run")run_path=argv[i];else prefix=argv[i];}
 if(run_path.empty()||prefix.empty())invalid("reconcile requires --run and --prefix");
 std::ifstream saved(run_path,std::ios::binary);if(!saved)invalid("Cannot open saved run");std::string bytes;std::array<char,8192> chunk{};while(saved){saved.read(chunk.data(),chunk.size());bytes.append(chunk.data(),static_cast<std::size_t>(saved.gcount()));if(bytes.size()>32*1024*1024)throw Error(ExitCode::resource,"Saved run exceeds 32 MiB ceiling");}if(saved.bad())invalid("Cannot read saved run");auto run=parse_json(bytes.starts_with("\xef\xbb\xbf")?bytes.substr(3):bytes);
 if(run.at("schema_version").string()!="0.1.0"||run.at("software_name").string()!="aioi")unsupported("Unsupported saved run version/software");auto status=run.at("status").string();if(run.at("exit_code").number()!=(status=="success"?0:6))invalid("Saved run status/exit code mismatch");if((status!="success"&&status!="budget_exhausted")||!run.at("scores").at("feasible").boolean())invalid("Cannot restore a failed or infeasible run");
 auto state=run.contains("reconciliation_state")?run.at("reconciliation_state"):legacy_state(run);
 if(run.contains("reconciliation_state")&&sha256(state.dump())!=run.at("reconciliation_state_sha256").string())invalid("Saved fixed-state hash mismatch");
 const std::set<std::string> fields{"kind","schema_version","species_tree","gene_tree","mapping","detection","duplication","transfer","loss","origin","ascertainment","eta","model","log_reconciliation","species_units"};for(auto [key,value]:state.object()){(void)value;if(!fields.contains(key))invalid("Unknown fixed state field: "+key);}if(state.object().size()!=fields.size()||state.at("kind").string()!="fixed_reconciliation_state"||state.at("schema_version").string()!="0.1.0")unsupported("Unsupported fixed reconciliation state");
 auto model=state.at("model").string();if(model!="DL"&&model!="DLX"&&model!="DTL"&&model!="DTLX")unsupported("Saved state must be undated DL/DLX/DTL/DTLX");if(run.at("model").at("dtl_mode").string()!="undated")unsupported("Dated saved state reconstruction is unavailable");
 auto s=parse_newick(state.at("species_tree").string(),true),g=parse_newick(state.at("gene_tree").string(),false);QualityResult q;std::map<std::string,std::string> m;for(auto [name,value]:state.at("detection").object())q.species[name].detection=value.number();for(auto [name,value]:state.at("mapping").object())m[name]=value.string();
 DtlParameters p{state.at("duplication").number(),state.at("transfer").number(),state.at("loss").number()};double eta=state.at("eta").number();if((!reconciliation_has_transfer(model)&&p.transfer!=0)||(!reconciliation_has_x1(model)&&eta!=0))invalid("Saved model and fixed parameters disagree");auto origin=state.at("origin").string();bool cond=state.at("ascertainment").boolean();
 std::set<std::string> species_names;for(auto name:s.leaf_labels())species_names.insert(name);std::set<std::string> quality_names;for(auto [name,value]:q.species){(void)value;quality_names.insert(name);}if(species_names!=quality_names)invalid("Saved detection state does not match species leaves");
 std::set<std::string> gene_names;for(auto name:g.leaf_labels())gene_names.insert(name);std::set<std::string> mapped_names;for(auto [name,value]:m){if(!species_names.contains(value))invalid("Saved mapping references unknown species");mapped_names.insert(name);}if(gene_names!=mapped_names)invalid("Saved mapping does not match returned gene leaves");
 const auto& saved_model=run.at("model");const auto& saved_rates=saved_model.at("dtl_parameters");
 const auto units=state.at("species_units").string(),asc=saved_model.at("ascertainment").string();if((units!="topology"&&units!="coalescent"&&units!="time")||(asc!="none"&&asc!="at-least-one"))invalid("Unknown saved units/ascertainment");
 if(saved_model.at("species_units").string()!=units||run.at("scores").at("log_reconciliation").number()!=state.at("log_reconciliation").number())invalid("Saved fixed state disagrees with run units/score");
 if(saved_model.at("reconciliation").string()!=model||saved_rates.at("duplication").number()!=p.duplication||saved_rates.at("transfer").number()!=p.transfer||saved_rates.at("loss").number()!=p.loss||saved_model.at("origin").at("mode").string()!=origin||(saved_model.at("ascertainment").string()=="at-least-one")!=cond||(saved_model.at("eta").null()?0:saved_model.at("eta").number())!=eta||canonical_newick(parse_newick(run.at("outputs").at("gene_tree_newick").string(),false))!=canonical_newick(g))invalid("Saved fixed state disagrees with run model/returned tree");
 UndatedDtl native(s,q,m,p,origin,cond,false,false);auto summed=native.evaluate(g,eta);if(std::abs(summed.log_likelihood-state.at("log_reconciliation").number())>1e-8)throw Error(ExitCode::numerical,"Restored state does not reproduce saved reconciliation likelihood");auto history=traceback_history(s,q,m,p,origin,cond,g,eta);auto replay=replay_history(s,q,m,p,origin,cond,g,eta,history);double tolerance=1e-10*std::max(1.0,std::abs(history.log_weight));if(std::abs(history.log_weight-replay.log_weight)>tolerance||history.log_weight>summed.log_likelihood+tolerance)throw Error(ExitCode::numerical,"Restored history failed independent replay");
 auto doc=parse_json(history_document_json(s,g,history,p,origin,cond,eta,model));auto& trees=std::get<Json::Array>(std::get<Json::Object>(doc.value).at("trees").value);std::get<Json::Object>(trees[0].value)["branch_length_unit"]=state.at("species_units");std::get<Json::Object>(doc.value)["provenance"]=Json::Object{{"software",std::string("aioi")},{"saved_run_sha256",sha256(bytes)},{"inference_status",status},{"state_sha256",sha256(state.dump())},{"refitted",false},{"side_histories",std::string("integrated_in_E")}};
 std::string events="event_id\ttype\tlower_node\tupper_node\tdonor_node\trecipient_node\tmarginalized_species\n";for(const auto& ev:doc.at("reconciliations").array()[0].at("events").array()){events+=ev.at("id").string()+"\t"+ev.at("type").string()+"\t"+ev.at("lower_node").string()+"\t"+ev.at("upper_node").string()+"\t"+(ev.contains("donor_node")?ev.at("donor_node").string():"")+"\t"+(ev.contains("recipient_node")?ev.at("recipient_node").string():"")+"\t"+(ev.contains("annotations")&&!ev.at("annotations").at("marginalized_species").null()?ev.at("annotations").at("marginalized_species").string():"")+"\n";}
 auto record=Json(Json::Object{{"kind",std::string("reconciliation_restoration")},{"schema_version",std::string("0.1.0")},{"inference_status",status},{"history_status",std::string("available")},{"saved_run_sha256",sha256(bytes)},{"state_sha256",sha256(state.dump())},{"refitted",false},{"log_reconciliation",summed.log_likelihood},{"replayed_log_weight",replay.log_weight},{"max_absolute_replay_difference",std::abs(replay.log_weight-history.log_weight)}}).dump();
 auto base=prefix.string();std::map<std::filesystem::path,std::string> outputs{{base+".latent_tree.nwk",canonical_newick(history.latent_tree,false)+"\n"},{base+".reconciliation.json",doc.dump()+"\n"},{base+".events.tsv",events},{base+".history.json",record+"\n"}};
 Json::Object inventory;for(auto [path,content]:outputs)inventory.emplace(path.filename().string(),sha256(content));auto marker=Json(Json::Object{{"kind",std::string("reconciliation_bundle")},{"schema_version",std::string("0.1.0")},{"inference_status",status},{"history_status",std::string("available")},{"files",inventory}}).dump();outputs.emplace(base+".completed.json",marker+"\n");std::vector<std::filesystem::path> protected_inputs{run_path};for(auto [key,input]:run.at("inputs").object()){(void)key;if(!input.null())protected_inputs.emplace_back(input.at("path").string());}transaction(outputs,force,protected_inputs);std::cout<<record<<'\n';return 0;
}catch(const std::filesystem::filesystem_error& error){throw Error(ExitCode::resource,std::string("History filesystem operation failed: ")+error.what());}
}
