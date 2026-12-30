#include "aioi/detail/gzip.hpp"
#include "aioi/detail/streamed_output.hpp"
#include "aioi/history_io.hpp"
#include "aioi/memory.hpp"
#include "aioi/reconciliation.hpp"
#include "aioi/search.hpp"
#include "aioi/sha256.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <cmath>
#include <iostream>
#include <set>
#include <string_view>
namespace aioi {
namespace {
constexpr std::size_t json_limit=32*1024*1024;

// A traced run contains two copies of the document. Partition oversized
// containers at complete members only. The usual parser still validates
// every key and value (UTF-8, escapes, finite numbers, duplicates, etc.).
// Bound both the bytes and the number of JSON values before materializing
// a large document, including hostile inputs made of tiny array elements.
Json history_part(std::string_view text,unsigned depth) {
    if(text.size()<=json_limit) return parse_json(std::string(text));
    constexpr auto space=" \t\r\n";
    const auto start=text.find_first_not_of(space);
    if(start==text.npos) invalid("Empty history JSON");
    text=text.substr(start,text.find_last_not_of(space)-start+1);
    if(text.size()<=json_limit) return parse_json(std::string(text));
    const bool object=text.front()=='{';
    if((!object && text.front()!='[') || text.back()!=(object?'}':']'))
        throw Error(ExitCode::resource,"Oversized history JSON token");
    text.remove_prefix(1);
    text.remove_suffix(1);
    Json::Object fields;
    Json::Array array;
    if(text.find_first_not_of(space)!=text.npos) {
        unsigned nested=0;
        bool quoted=false;
        std::size_t begin=0,colon=text.npos;
        for(std::size_t i=0;i<=text.size();++i) {
            const char c=i==text.size()?',':text[i];
            if(quoted) {
                if(c=='\\') ++i;
                else if(c=='"') quoted=false;
            } else if(depth+nested==128 && c!=']' && c!='}' && std::string_view(space).find(c)==text.npos)
                throw Error(ExitCode::resource,"JSON exceeds depth ceiling");
            else if(c=='"') quoted=true;
            else if(c=='[' || c=='{') {
                if(++nested+depth>128) throw Error(ExitCode::resource,"JSON exceeds depth ceiling");
            } else if(c==']' || c=='}') {
                if(!nested) invalid("Unexpected history JSON delimiter");
                --nested;
            } else if(!nested && c==':' && object && colon==text.npos) colon=i;
            else if(!nested && c==',') {
                if(object) {
                    if(colon==text.npos) invalid("Missing history JSON colon");
                    auto key=parse_json(std::string(text.substr(begin,colon-begin))).string();
                    auto value=history_part(text.substr(colon+1,i-colon-1),depth+1);
                    if(!fields.emplace(std::move(key),std::move(value)).second) invalid("Duplicate history JSON key");
                } else array.push_back(history_part(text.substr(begin,i-begin),depth+1));
                begin=i+1;
                colon=text.npos;
            }
        }
        if(begin!=text.size()+1) invalid("Unterminated history JSON member");
    }
    return object?Json(std::move(fields)):Json(std::move(array));
}
}

Json detail::parse_history_json(const std::string& text) {
    if(text.size()<=json_limit) return parse_json(text);
    if(text.size()>detail::history_json_limit) throw Error(ExitCode::resource,"History JSON exceeds 384 MiB ceiling");
    // A quoted Newick can contain thousands of commas per candidate root.
    if(detail::json_delimiters(text)>16000000)
        throw Error(ExitCode::resource,"History JSON exceeds value ceiling");
    return history_part(text,0);
}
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
Json legacy_state(const Json& run){
 const auto& inputs=run.at("inputs");
 ValidationOptions options;options.species_tree=inputs.at("species_tree").at("path").string();options.gene_tree=inputs.at("gene_tree").at("path").string();options.alignment=inputs.at("alignment").at("path").string();options.mapping=inputs.at("mapping").at("path").string();if(!inputs.at("species_quality").null())options.species_quality=inputs.at("species_quality").at("path").string();
 if(inputs.contains("species_metadata") && !inputs.at("species_metadata").null())
     options.species_metadata=inputs.at("species_metadata").at("path").string();
 const auto& model=run.at("model");options.datatype=model.at("datatype").string();options.model=model.at("substitution").string();options.species_units=model.at("species_units").string();options.dtl_mode=model.at("dtl_mode").string();options.reconciliation=model.at("reconciliation").string();options.origin=model.at("origin").at("mode").string();options.ascertainment=model.at("ascertainment").string();double eta=model.at("eta").null()?0:model.at("eta").number();options.x_rate="fixed:"+Json(eta).dump();
 const auto& args=run.at("arguments").array();for(std::size_t i=0;i+1<args.size();++i){auto name=args[i].string();if(name=="--default-detection")options.default_detection=parse_number(args[i+1].string(),name);else if(name=="--fragmented-weight")options.fragmented_weight=parse_number(args[i+1].string(),name);}
 const auto report=validate_inputs(options,true);
 for(const auto& [name,item] : inputs.object()) {
     if(item.null()) continue;
     const auto file=report.input_files.find(name);
     // Older records can include provenance-only inputs such as the original rates file.
     const auto digest=file!=report.input_files.end()?file->second.sha256:sha256_file(item.at("path").string());
     if(digest!=item.at("sha256").string())
         invalid("Saved input hash changed; cannot restore exact state");
 }
 const auto& rates=model.at("dtl_parameters");DtlParameters p{rates.at("duplication").number(),rates.at("transfer").number(),rates.at("loss").number()};auto g=parse_newick(run.at("outputs").at("gene_tree_newick").string(),false);
 return fixed_history_state(report.species_tree,g,report.quality,report.mapping,p,options.origin,options.ascertainment=="at-least-one",eta,options.reconciliation,run.at("scores").at("log_reconciliation").number(),options.species_units);
}
}
// Stream the already parsed document without building another serialized copy.
// Keep Json::dump's ordering, escaping and numeric representation.
void detail::write_document(std::ostream& out,const Json& value) {
    MemoryBudget::poll();
    bool first=true;
    if(const auto* object=std::get_if<Json::Object>(&value.value)) {
        out<<'{';
        for(const auto& [key,item]:*object) {
            if(!first) out<<',';
            first=false;
            out<<json_string(key)<<':';
            write_document(out,item);
        }
        out<<'}';
    } else if(const auto* array=std::get_if<Json::Array>(&value.value)) {
        out<<'[';
        for(const auto& item:*array) {
            if(!first) out<<',';
            first=false;
            write_document(out,item);
        }
        out<<']';
    } else out<<value.dump();
}
int restore_history(int argc,char** argv)try{
 std::filesystem::path run_path;
 detail::OutputPrefix prefix{};
 bool force=false;
 std::set<std::string> seen;
 for(int i=2;i<argc;++i) {
     std::string key=argv[i];
     if(!seen.insert(key).second) invalid("Duplicate reconcile option: "+key);
     if(key=="--force") {force=true;continue;}
     if(key=="--gzip") {prefix.gzip=true;continue;}
     if(key!="--run" && key!="--prefix") unsupported("Unsupported reconcile option: "+key);
     if(++i==argc || std::string_view(argv[i]).starts_with("--")) invalid("Missing value for "+key);
     if(key=="--run") run_path=argv[i];
     else prefix.base=argv[i];
 }
 if(run_path.empty() || prefix.base.empty()) invalid("reconcile requires --run and --prefix");
 const auto saved_path=std::filesystem::absolute(run_path).string();
 std::string run_hash;
 auto bytes=detail::read_bytes(run_path,&run_hash,detail::history_json_limit);
 if(bytes.starts_with("\xef\xbb\xbf")) bytes.erase(0,3);
 auto run=detail::parse_history_json(bytes);
 std::string{}.swap(bytes);
 if(run.at("schema_version").string()!="0.1.0"||run.at("software_name").string()!="aioi")unsupported("Unsupported saved run version/software");auto status=run.at("status").string();if(run.at("exit_code").number()!=(status=="success"?0:6))invalid("Saved run status/exit code mismatch");if((status!="success"&&status!="budget_exhausted")||!run.at("scores").at("feasible").boolean())invalid("Cannot restore a failed or infeasible run");
 if(run.at("model").at("dtl_mode").string()!="undated" ||
    (run.contains("undated_branch_model") && run.at("undated_branch_model").string()!="constant"))
     unsupported("History restoration requires constant undated reconciliation");
 auto state=run.contains("reconciliation_state")?run.at("reconciliation_state"):legacy_state(run);
 const auto state_hash=sha256(state.dump());
 if(run.contains("reconciliation_state")&&state_hash!=run.at("reconciliation_state_sha256").string())invalid("Saved fixed-state hash mismatch");
 const std::set<std::string> fields{"kind","schema_version","species_tree","gene_tree","mapping","detection","duplication","transfer","loss","origin","ascertainment","eta","model","log_reconciliation","species_units"};for(auto [key,value]:state.object()){(void)value;if(!fields.contains(key))invalid("Unknown fixed state field: "+key);}if(state.object().size()!=fields.size()||state.at("kind").string()!="fixed_reconciliation_state"||state.at("schema_version").string()!="0.1.0")unsupported("Unsupported fixed reconciliation state");
 auto model=state.at("model").string();if(model!="DL"&&model!="DLX"&&model!="DTL"&&model!="DTLX")unsupported("Saved state must be undated DL/DLX/DTL/DTLX");
 auto s=parse_newick(state.at("species_tree").string(),true),g=parse_newick(state.at("gene_tree").string(),false);QualityResult q;std::map<std::string,std::string> m;for(auto [name,value]:state.at("detection").object())q.species[name].detection=value.number();for(auto [name,value]:state.at("mapping").object())m[name]=value.string();
 DtlParameters p{state.at("duplication").number(),state.at("transfer").number(),state.at("loss").number()};double eta=state.at("eta").number();if((!reconciliation_has_transfer(model)&&p.transfer!=0)||(!reconciliation_has_x1(model)&&eta!=0))invalid("Saved model and fixed parameters disagree");auto origin=state.at("origin").string();bool cond=state.at("ascertainment").boolean();
 std::set<std::string> species_names;for(auto name:s.leaf_labels())species_names.insert(name);std::set<std::string> quality_names;for(auto [name,value]:q.species){(void)value;quality_names.insert(name);}if(species_names!=quality_names)invalid("Saved detection state does not match species leaves");
 std::set<std::string> gene_names;for(auto name:g.leaf_labels())gene_names.insert(name);std::set<std::string> mapped_names;for(auto [name,value]:m){if(!species_names.contains(value))invalid("Saved mapping references unknown species");mapped_names.insert(name);}if(gene_names!=mapped_names)invalid("Saved mapping does not match returned gene leaves");
 const auto& saved_model=run.at("model");const auto& saved_rates=saved_model.at("dtl_parameters");
 const auto units=state.at("species_units").string(),asc=saved_model.at("ascertainment").string();if((units!="topology"&&units!="coalescent"&&units!="time"&&units!="substitutions")||(asc!="none"&&asc!="at-least-one"))invalid("Unknown saved units/ascertainment");
 if(saved_model.at("species_units").string()!=units||run.at("scores").at("log_reconciliation").number()!=state.at("log_reconciliation").number())invalid("Saved fixed state disagrees with run units/score");
 if(saved_model.at("reconciliation").string()!=model||saved_rates.at("duplication").number()!=p.duplication||saved_rates.at("transfer").number()!=p.transfer||saved_rates.at("loss").number()!=p.loss||saved_model.at("origin").at("mode").string()!=origin||(saved_model.at("ascertainment").string()=="at-least-one")!=cond||(saved_model.at("eta").null()?0:saved_model.at("eta").number())!=eta||canonical_newick(parse_newick(run.at("outputs").at("gene_tree_newick").string(),false))!=canonical_newick(g))invalid("Saved fixed state disagrees with run model/returned tree");
 detail::checked_history_cells(s,g,eta,detail::history_cell_limit);
 // Use the same fresh batched, uncached summed verifier as infer/evaluate.
 // Release both the embedded reports and the verifier before tracing.
 auto& outputs_json=std::get<Json::Object>(std::get<Json::Object>(run.value).at("outputs").value);
 outputs_json.erase("reconciliation_document");
 outputs_json.erase("representative_reconciliation");
 const auto summed=UndatedDtl(s,q,m,p,origin,cond,false,false,
     RecipientAggregation::positive_subtrees,ReferenceSolve::batched).evaluate(g,eta);
 if(!std::isfinite(summed.log_likelihood)||std::abs(summed.log_likelihood-state.at("log_reconciliation").number())>1e-8)throw Error(ExitCode::numerical,"Restored state does not reproduce saved reconciliation likelihood");
 auto history=traceback_history(s,q,m,p,origin,cond,g,eta);
 auto replay=replay_history(s,q,m,p,origin,cond,g,eta,history);
 const double difference=std::max({std::abs(replay.log_weight-history.log_weight),
     std::abs(replay.log_unconditional-history.log_unconditional),
     std::abs(replay.log_ascertainment_correction-history.log_correction)});
 const double tolerance=1e-10*std::max(1.0,std::abs(history.log_weight));
 if(!std::isfinite(difference)||difference>tolerance||history.log_weight>summed.log_likelihood+tolerance)
     throw Error(ExitCode::numerical,"Restored history failed independent replay");
 auto doc=detail::parse_history_json(history_document_json(s,g,history,p,origin,cond,eta,model));auto& trees=std::get<Json::Array>(std::get<Json::Object>(doc.value).at("trees").value);std::get<Json::Object>(trees[0].value)["branch_length_unit"]=state.at("species_units");std::get<Json::Object>(doc.value)["provenance"]=Json::Object{{"software",std::string("aioi")},{"saved_run_path",saved_path},{"saved_run_sha256",run_hash},{"inference_status",status},{"state_sha256",state_hash},{"refitted",false},{"side_histories",std::string("integrated_in_E")}};
 auto write_events=[&](std::ostream& out) {
     out<<"event_id\ttype\tlower_node\tupper_node\tdonor_node\trecipient_node\tmarginalized_species\n";
     for(const auto& ev:doc.at("reconciliations").array()[0].at("events").array()) {
         out<<ev.at("id").string()<<'\t'<<ev.at("type").string()<<'\t'
            <<ev.at("lower_node").string()<<'\t'<<ev.at("upper_node").string()<<'\t';
         if(ev.contains("donor_node")) out<<ev.at("donor_node").string();
         out<<'\t';
         if(ev.contains("recipient_node")) out<<ev.at("recipient_node").string();
         out<<'\t';
         if(ev.contains("annotations") && !ev.at("annotations").at("marginalized_species").null())
             out<<ev.at("annotations").at("marginalized_species").string();
         out<<'\n';
     }
 };
 auto record=Json(Json::Object{{"kind",std::string("reconciliation_restoration")},{"schema_version",std::string("0.1.0")},{"inference_status",status},{"history_status",std::string("available")},{"saved_run_path",saved_path},{"saved_run_sha256",run_hash},{"state_sha256",state_hash},{"refitted",false},{"representative_counts",doc.at("reconciliations").array().front().at("summary").at("representative_counts")},{"log_reconciliation",summed.log_likelihood},{"replayed_log_weight",replay.log_weight},{"max_absolute_replay_difference",difference}}).dump();
 std::vector<std::filesystem::path> protected_inputs{run_path};
 for(const auto& [key,input]:run.at("inputs").object()) {
     if(!input.null()) protected_inputs.emplace_back(input.at("path").string());
 }
 detail::OutputHashes hashes;
 auto marker=[&](std::ostream& out) {
     out<<Json(Json::Object{{"kind",std::string("reconciliation_bundle")},{"schema_version",std::string("0.1.0")},
         {"inference_status",status},{"history_status",std::string("available")},
         {"files",Json::Object(hashes.begin(),hashes.end())}}).dump()<<'\n';
 };
 const std::vector<detail::StreamedOutputFile> files{
     {prefix.data(".events.tsv"),write_events},
     {prefix.data(".history.json"),[&](std::ostream& out){out<<record<<'\n';}},
     {prefix.data(".latent_tree.nwk"),[&](std::ostream& out){out<<canonical_newick(history.latent_tree,false)<<'\n';}},
     {prefix.data(".reconciliation.json"),[&](std::ostream& out){detail::write_document(out,doc);out<<'\n';}},
     {prefix.marker(),marker}};
 auto reserved=prefix.opposite_paths();
 reserved.emplace_back(prefix.data(".support.json"));
 detail::write_streamed_output_bundle(files,prefix.lock(),force,protected_inputs,reserved,&hashes);
 std::cout<<record<<'\n';return 0;
}catch(const std::filesystem::filesystem_error& error){throw Error(ExitCode::resource,std::string("History filesystem operation failed: ")+error.what());}
}
