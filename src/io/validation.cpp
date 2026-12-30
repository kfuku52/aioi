#include "aioi/version.hpp"
#include "aioi/input.hpp"
#include "aioi/detail/support_memory.hpp"
#include "aioi/dated.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <cmath>
#include <iomanip>
#include <functional>
#include <iterator>
#include <locale>
#include <set>
#include <sstream>

namespace aioi {
namespace {
template<typename T> void choice(const T& value, std::initializer_list<T> allowed, const std::string& name) {
    if (std::find(allowed.begin(),allowed.end(),value) == allowed.end()) unsupported("Unknown " + name + ": " + value);
}
std::optional<std::vector<double>> metadata_ages(const Table& table, const Tree& tree, bool time) {
    const std::set<std::string> columns{"species_node_id","age","coalescent_length"};
    if (std::find(table.header.begin(),table.header.end(),"species_node_id") == table.header.end()) invalid("Metadata requires species_node_id");
    for (const auto& column : table.header) if (!columns.contains(column)) unsupported("Unsupported metadata column: " + column);
    std::map<std::string,NodeId> names;
    for (NodeId i=0;i<tree.nodes.size();++i) if (!tree.nodes[i].label.empty()) names.emplace(tree.nodes[i].label,i);
    std::map<NodeId,double> ages;
    std::set<std::string> seen;
    for (const auto& row : table.rows) {
        const auto& id = row.at("species_node_id");
        if (!names.contains(id)) invalid("Metadata node ID does not match a named species node: " + id);
        if (!seen.insert(id).second) invalid("Duplicate species metadata node: " + id);
        for (const std::string field : {"age","coalescent_length"}) {
            const auto value = row.find(field);
            if (value == row.end() || missing(value->second)) continue;
            const double number = parse_number(value->second, id + ":" + field);
            if (number < 0) invalid("Negative " + field + " for " + id);
            if (field == "age") ages.emplace(names.at(id),number);
        }
    }
    if (!time || ages.empty()) return {};
    for (NodeId i = 0; i < tree.nodes.size(); ++i) {
        if (tree.nodes[i].leaf()) {
            if (ages.contains(i) && ages.at(i) != 0) unsupported("Noncontemporaneous species tips are not supported by M0 validation");
            ages[i] = 0;
        } else if (!ages.contains(i)) invalid("Explicit age table requires every internal species node to be named and assigned an age");
    }
    for (NodeId i = 0; i < tree.nodes.size(); ++i) for (const auto child : tree.nodes[i].children)
        if (ages.at(i) < ages.at(child)) invalid("Species parent age is younger than its child");
    std::vector<double> result(tree.nodes.size());
    for(const auto& [id,age]:ages) result[id]=age;
    return result;
}
}
ValidationReport validate_inputs(const ValidationOptions& options) {
    return validate_inputs(options,false);
}
static ValidationReport validate_impl(const ValidationOptions& options, bool record_input_files,
                                      std::map<std::string,std::string>* loaded) {
    choice(options.species_units,{std::string("time"),std::string("coalescent"),std::string("topology"),std::string("substitutions")},"species units");
    choice(options.dtl_mode,{std::string("auto"),std::string("dated"),std::string("undated")},"DTL mode");
    choice(options.reconciliation,{std::string("none"),std::string("DL"),std::string("DLX"),std::string("DTL"),std::string("DTLX")},"reconciliation");
    choice(options.discordance_model,{std::string("X1")},"discordance model");
    choice(options.origin,{std::string("uniform"),std::string("crown")},"origin");
    choice(options.ascertainment,{std::string("at-least-one"),std::string("none")},"ascertainment");
    if (options.x_rate != "auto" && options.x_rate != "auto-copy") {
        if (!options.x_rate.starts_with("fixed:")) unsupported("x-rate must be auto, auto-copy or fixed:<fraction>");
        const double eta = parse_number(std::string_view(options.x_rate).substr(6),"fixed x-rate");
        if (eta < 0 || eta > 1) invalid("X1 rate must be in [0,1]");
    }
    choice(options.undated_branch_model,{std::string("constant"),std::string("scaled")},"undated branch model");
    if(options.undated_branch_model=="scaled"&&(options.species_units!="substitutions"||options.dtl_mode=="dated")) invalid("Scaled undated branches require --species-units substitutions and undated mode");
    if(!(options.dated_max_step>0&&options.dated_max_step<=.1&&std::isfinite(options.dated_max_step))) invalid("dated-max-step must be in (0,0.1] normalized time units");
    ValidationReport result;
    auto read=[&](const std::filesystem::path& path,const std::string& role) {
        if(loaded) return std::move(loaded->at(role));
        auto text=read_text(path,role,record_input_files?&result.input_files:nullptr);
        if(const auto* budget=MemoryBudget::current();budget && record_input_files)
            budget->admit_support(detail::support_baseline(*budget),detail::support_add(
                detail::support_mul(24,text.size()),detail::input_structure(role,text)));
        return text;
    };
    result.undated_branch_model=options.undated_branch_model;result.dated_max_step=options.dated_max_step;
    result.species_units = options.species_units;
    result.reconciliation = options.reconciliation;
    result.species_tree = parse_newick(read(options.species_tree,"species_tree"),true);
    result.gene_tree = parse_newick(read(options.gene_tree,"gene_tree"),false);
    result.alignment = parse_fasta(read(options.alignment,"alignment"),options.datatype);
    const auto model = options.model.empty() ? (result.alignment.datatype == Datatype::dna ? "GTR+G4" : result.alignment.datatype == Datatype::aa ? "LG+G4" : "GY94+F3X4+G4") : options.model;
    result.model = parse_model(model,result.alignment.datatype);
    result.mapping = parse_mapping(read(options.mapping,"mapping"));
    std::vector<std::string> alignment_ids, mapping_ids;
    for (const auto& [id,masks] : result.alignment.masks) { (void)masks; alignment_ids.push_back(id); }
    for (const auto& [id,species] : result.mapping) { (void)species; mapping_ids.push_back(id); }
    if (alignment_ids != result.gene_tree.leaf_labels() || alignment_ids != mapping_ids) invalid("Gene tree, FASTA and mapping ID sets must match exactly");
    const auto species = result.species_tree.leaf_labels();
    std::map<std::string,std::size_t> observed;
    for (const auto& [id,sp] : result.mapping) {
        (void)id;
        if (!std::binary_search(species.begin(),species.end(),sp)) invalid("Mapped species is absent from species tree: " + sp);
        ++observed[sp];
    }
    std::optional<Table> quality;
    if (options.species_quality) quality = parse_tsv(read(*options.species_quality,"species_quality"));
    result.quality = validate_quality(quality,species,observed,options.default_detection,options.fragmented_weight);
    result.warnings = result.quality.warnings;
    result.dtl_mode = options.dtl_mode == "auto" ? (options.species_units == "time" ? "dated" : "undated") : options.dtl_mode;
    if (result.dtl_mode == "dated" && options.species_units != "time") invalid("Dated DTL requires --species-units time; numeric lengths alone do not declare time");
    if (options.species_metadata) {
        const auto ages = metadata_ages(parse_tsv(read(*options.species_metadata,"species_metadata")),result.species_tree,options.species_units == "time");
        if (ages) { result.time=TimeMetadata{};result.time->ages=*ages;result.time->source="explicit-node-ages";result.crown_height = (*ages)[result.species_tree.root]; result.warnings.push_back("Species times use the explicit node-age table; Newick branch lengths do not override it"); }
        else if (options.species_units != "time") result.warnings.push_back("Species metadata is validated but does not define time in the declared units");
    }
    if (options.species_units == "time" && !result.crown_height) {
        result.crown_height = validate_ultrametric(result.species_tree);
        result.time=TimeMetadata{};auto& times=*result.time;
        times.source="ultrametric-time-branches";times.ages.resize(result.species_tree.nodes.size());
        // The validator accepts only roundoff-level path disagreement. Use the
        // deterministic maximum descendant height; never fit/ultrametricize.
        std::function<double(NodeId)> age=[&](NodeId id) {double x=0;for(auto c:result.species_tree.nodes[id].children) x=std::max(x,age(c)+*result.species_tree.nodes[c].length);return times.ages[id]=x;};
        age(result.species_tree.root);
    }
    if (options.species_units != "time") {
        bool lengths = false;
        for (const auto& node : result.species_tree.nodes) if (node.length) lengths = true;
        if (lengths&&options.undated_branch_model=="constant") result.warnings.push_back("unused_species_branch_lengths: species lengths are not calendar time and do not enter the common-eta X1 kernel");
    }
    if (options.stem_length && (!std::isfinite(*options.stem_length) || *options.stem_length < 0)) invalid("Stem length must be finite and nonnegative");
    if (result.dtl_mode == "dated") {
        result.stem_length = options.stem_length ? options.stem_length : result.species_tree.nodes[result.species_tree.root].length;
        if (!result.stem_length) {
            result.stem_length = *result.crown_height;
            result.warnings.push_back("Root stem defaults to crown height; this is a computational assumption, not an estimated age");
        }
        if (*result.crown_height == 0 && *result.stem_length <= 0) invalid("Zero-height dated tree requires a positive explicit root stem");
    if(result.time) {
            auto& times=*result.time;times.stem=*result.stem_length;times.unit_label=options.time_unit;
            times.scale=*result.crown_height>0?*result.crown_height:times.stem;
            times.epochs=times.ages;times.epochs.push_back(*result.crown_height+times.stem);
            if(!std::isfinite(times.epochs.back())) invalid("Species crown plus stem overflows finite time");
            std::sort(times.epochs.begin(),times.epochs.end());times.epochs.erase(std::unique(times.epochs.begin(),times.epochs.end()),times.epochs.end());
        }
    } else if (options.stem_length) unsupported("stem-length is defined only for dated DTL");
    if(result.undated_branch_model=="scaled") {substitution_branch_weights(result.species_tree);result.warnings.push_back("Experimental scaled undated propensities use normalized species substitution lengths; these are not dates or calibrated event rates");}
    result.warnings.push_back("M0 validates input and model syntax only; likelihood, reconciliation and inference are not implemented");
    return result;
}
ValidationReport validate_inputs(const ValidationOptions& options,bool record_input_files) {
    return validate_impl(options,record_input_files,nullptr);
}
ValidationReport detail::validate_loaded_inputs(const ValidationOptions& options,std::map<std::string,std::string> texts) {
    return validate_impl(options,false,&texts);
}
std::string time_metadata_json(const TimeMetadata& t,const Tree& tree) {
    if(const auto* budget=MemoryBudget::current()) {
        using detail::support_add;
        using detail::support_mul;
        // One clade member and one doubly escaped name per ancestor.
        // Walk before allocating the clades or either output stream.
        auto bytes=support_mul(4096,tree.nodes.size());
        auto charge=[&](auto&& self,NodeId id,std::size_t depth)->void {
            const auto& node=tree.nodes[id];
            bytes=support_add(bytes,support_mul(64,node.label.size()));
            if(node.leaf()) {
                std::size_t encoded=5; // escaped quotes and separator
                for(char c:node.label)
                    encoded=support_add(encoded,static_cast<unsigned char>(c)<32?7:(c=='"' || c=='\\')?4:1);
                // Vector elements, stream growth, returned string and
                // embedding in the enclosing analysis or validation record.
                const auto per_copy=support_add(2*sizeof(NodeId),support_mul(8,encoded));
                bytes=support_add(bytes,support_mul(depth,per_copy));
            }
            for(auto child:node.children) self(self,child,support_add(depth,1));
        };
        charge(charge,tree.root,1);
        budget->admit_support(detail::support_baseline(*budget),bytes);
    }
    std::vector<std::vector<NodeId>> clades(tree.nodes.size());
    std::vector<std::string> escaped(tree.nodes.size());
    const auto by_label=[&](NodeId left,NodeId right) {return tree.nodes[left].label<tree.nodes[right].label;};
    auto collect=[&](auto&& self,NodeId id)->void {
        const auto& node=tree.nodes[id];
        auto& clade=clades[id];
        if(node.leaf()) {
            clade.push_back(id);
            escaped[id]=json_string(json_string(node.label));
            return;
        }
        std::size_t count=0;
        for(auto child:node.children) {self(self,child);count+=clades[child].size();}
        clade.reserve(count);
        if(node.children.size()==2) {
            const auto& left=clades[node.children[0]];
            const auto& right=clades[node.children[1]];
            std::merge(left.begin(),left.end(),right.begin(),right.end(),std::back_inserter(clade),by_label);
        } else {
            for(auto child:node.children) clade.insert(clade.end(),clades[child].begin(),clades[child].end());
            std::sort(clade.begin(),clade.end(),by_label);
        }
    };
    collect(collect,tree.root);
    std::ostringstream out;
    out.imbue(std::locale::classic());
    out<<std::setprecision(17)<<"{\"source\":"<<json_string(t.source)<<",\"unit_label\":"<<json_string(t.unit_label)<<",\"original_units_per_internal_unit\":"<<t.scale<<",\"stem_original\":"<<t.stem<<",\"stem_internal\":"<<t.stem/t.scale<<",\"node_ages\":[";
    for(NodeId i=0;i<t.ages.size();++i) {
        if(i) out<<',';
        out<<"{\"node_index\":"<<i<<",\"branch_id\":\"species:[";
        for(std::size_t j=0;j<clades[i].size();++j) {
            if(j) out<<',';
            const auto& label=escaped[clades[i][j]];
            // The quoted branch ID contains a JSON list. Omit the outer
            // quotes from each already escaped list element.
            out.write(label.data()+1,static_cast<std::streamsize>(label.size()-2));
        }
        out<<"]\",\"input_label\":"<<json_string(tree.nodes[i].label)<<",\"age_original\":"<<t.ages[i]<<",\"age_internal\":"<<t.ages[i]/t.scale<<'}';
    }
    out<<"],\"epochs_original\":[";for(std::size_t i=0;i<t.epochs.size();++i) {if(i) out<<",";out<<t.epochs[i];}return std::move(out).str()+"]}";
}
std::string validation_json(const ValidationReport& report) {
    std::ostringstream out;
    out.imbue(std::locale::classic());
    out << std::setprecision(17);
    out << "{\n  \"software_name\": \"aioi\",\n  \"software_version\": " << json_string(software_version) << ",\n  \"schema_version\": \"0.1.0\",\n  \"model_id\": " << json_string("validation:" + report.model.text + ":" + report.reconciliation + ":" + report.dtl_mode);
    out << ",\n  \"report_kind\": \"validation\",\n  \"status\": \"valid\",\n  \"validation_scope\": \"input_and_model_syntax\",\n  \"analysis_supported\": false,\n";
    out << "  \"datatype\": " << json_string(datatype_name(report.alignment.datatype)) << ",\n  \"model\": " << json_string(report.model.text);
    out << ",\n  \"resolved_frequency_mode\": " << json_string(report.model.frequencies) << ",\n  \"species_count\": " << report.species_tree.leaf_labels().size();
    out << ",\n  \"sequence_count\": " << report.alignment.masks.size() << ",\n  \"alignment_columns\": " << report.alignment.columns << ",\n  \"sites\": " << report.alignment.sites;
    out << ",\n  \"gene_tree_rooting\": " << json_string(report.gene_tree.unrooted ? "unrooted" : "rooted");
    out << ",\n  \"species_units\": " << json_string(report.species_units) << ",\n  \"dtl_mode\": " << json_string(report.dtl_mode);
    if (report.crown_height) out << ",\n  \"crown_height\": " << *report.crown_height;
    if(report.time) out << ",\n  \"time_metadata\": " << time_metadata_json(*report.time,report.species_tree);
    if (report.stem_length) out << ",\n  \"stem_length\": " << *report.stem_length;
    out << ",\n  \"observation_mode\": " << json_string(report.quality.observation_mode) << ",\n  \"species_quality\": [";
    bool first = true;
    for (const auto& [species,q] : report.quality.species) {
        if (!first) out << ',';
        first = false;
        out << "\n    {\"species\": " << json_string(species) << ", \"detection_prob\": " << q.detection << ", \"selected_from\": " << json_string(q.selected_from) << ", \"source\": " << json_string(q.source) << ", \"supplied\": {";
        bool first_field = true;
        for (const auto& [name,value] : q.supplied) {
            if (!first_field) out << ',';
            first_field = false;
            out << json_string(name) << ':' << json_string(value);
        }
        out << "}}";
    }
    out << "\n  ],\n  \"warnings\": [";
    for (std::size_t i=0;i<report.warnings.size();++i) { if (i) out << ','; out << "\n    " << json_string(report.warnings[i]); }
    out << "\n  ]\n}\n";
    return out.str();
}
}
