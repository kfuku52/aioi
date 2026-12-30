#include "support_source.hpp"
#include "analysis_settings.hpp"
#include "aioi/detail/x1_hierarchy.hpp"
#include "aioi/detail/support_memory.hpp"

namespace aioi::detail {
namespace fs=std::filesystem;
namespace {
constexpr std::size_t MiB=1024*1024;

void verify_prior(const Json& data,const SupportSource& saved,std::size_t represented) {
    const auto prior=parse_x1_prior(data,represented);
    if(saved.interrupted()) return;
    const auto& result=saved.record.at("x1_posterior");
    if(result.at("status").string()=="infeasible") return;
    const auto& rows=result.at("components").array();
    if(result.at("status").string()!="ok" || result.at("affects_primary_fit").boolean() ||
       result.at("background").string()!=data.at("background").string() || prior.size()!=rows.size())
        invalid("Saved X prior disagrees with posterior");
    for(std::size_t i=0;i<prior.size();++i) {
        const auto& c=prior[i];
        const auto& row=rows[i];
        if(row.at("weight").number()!=c.weight || row.at("within").number()!=c.within ||
           row.at("mixed").number()!=c.mixed || row.at("slope").number()!=c.slope ||
           row.contains("beta")!=c.beta.has_value() || (c.beta && row.at("beta").number()!=*c.beta))
            invalid("Saved X component disagrees with original prior");
    }
    const auto& sample=result.at("sample");
    const auto draws=saved.settings.x_draws.value_or(256);
    if(sample.null()!=(draws==0) || (draws && (sample.at("draws").number()!=double(draws) ||
       sample.at("seed").number()!=saved.settings.loss_support_seed)))
        invalid("Inconsistent saved X posterior sampling");
}

}

ValidationReport original_data(const SupportSource& saved,AnalysisOptions& source,
                               std::vector<fs::path>& paths,std::optional<DtlParameters>& start) {
    const auto& run=saved.record;
    const auto& inputs=run.at("inputs");
    auto& input=source.input;
    InputFiles files;
    std::map<std::string,std::string> texts;
    // Paths saved at input time are absolute, even if the original CLI
    // arguments were relative. Never resolve the latter against a new cwd.
    auto bind=[&](const std::string& role,fs::path& path) {
        fs::path recorded=inputs.at(role).at("path").string();
        if(path.empty() || !recorded.is_absolute() || recorded.native().find('\0')!=std::string::npos ||
           (path.is_absolute() && path!=recorded) || (!path.is_absolute() && !recorded.native().ends_with("/"+path.string())))
            invalid("Saved input path disagrees with arguments: "+role);
        if(inputs.at(role).object().size()!=2) invalid("Invalid saved input role: "+role);
        if(!fs::is_regular_file(recorded)) invalid("Original input unavailable: "+role);
        paths.push_back(recorded);
        path=recorded;
        texts.emplace(role,read_text(path,role,&files));
        if(inputs.at(role).at("sha256").string()!=files.at(role).sha256)
            invalid("Original input hash mismatch: "+role);
    };
    bind("species_tree",input.species_tree);
    bind("gene_tree",input.gene_tree);
    bind("alignment",input.alignment);
    bind("mapping",input.mapping);
    if(input.species_quality) bind("species_quality",*input.species_quality);
    else if(!inputs.at("species_quality").null()) invalid("Unexpected species quality input");
    if(input.species_metadata) bind("species_metadata",*input.species_metadata);
    if(source.dtl_parameters) bind("dtl_parameters",*source.dtl_parameters);
    if(source.initial_model_file) bind("initial_model",*source.initial_model_file);
    if(source.x_posterior) bind("x_prior",*source.x_posterior);
    if(inputs.object().size()!=files.size()+(!input.species_quality?1:0))
        invalid("Unexpected saved input inventory");
    if(const auto* budget=MemoryBudget::current()) {
        std::size_t bytes=0;
        for(const auto& [role,text]:texts) {
            bytes=support_add(bytes,support_mul(24,files.at(role).decoded_bytes));
            bytes=support_add(bytes,input_structure(role,text));
        }
        budget->admit_support(budget->plan().resident,bytes);
    }
    auto document=[](const std::string& data,const std::string& role) {
        if(data.size()>32*MiB) throw Error(ExitCode::resource,"Original file exceeds JSON size limit: "+role);
        if(const auto* budget=MemoryBudget::current())
            budget->admit_support(support_baseline(*budget),json_expansion(data));
        return parse_json(data);
    };
    if(source.dtl_parameters) {
        const auto rates=document(texts.at("dtl_parameters"),"dtl_parameters");
        if(rates.object().size()!=3) invalid("Unexpected rates file");
        start=DtlParameters{rates.at("duplication").number(),rates.at("transfer").number(),rates.at("loss").number()};
        if(source.parameter_mode=="fixed")
            for(const auto* key:{"duplication","transfer","loss"})
                if(run.at("model").at("dtl_parameters").at(key).number()!=rates.at(key).number())
                    invalid("Fixed rates disagree with saved fit");
    } else if(source.parameter_mode=="fixed") invalid("Missing original fixed rates");
    if(source.initial_model_file) {
        if(source.initial_model) invalid("Multiple initial models");
        auto& line=texts.at("initial_model");
        if(line.ends_with('\n')) {
            line.pop_back();
            if(line.ends_with('\r')) line.pop_back();
        }
        source.initial_model=std::move(line);
    }
    auto prior=texts.extract("x_prior");
    auto report=validate_loaded_inputs(input,std::move(texts));
    const bool infer=source.arguments[1]=="infer";
    const auto represented=prepare_x_options(source,report);
    search_limits(source,infer,report.mapping.size());
    check_event_options(source,report,infer);
    configure_conversion(source,report,infer);
    configure_search(source,report,infer);
    check_diagnostics(source,report,infer);
    const auto mode=model_start(source,report);
    if(run.contains("initial_model")!=source.initial_model.has_value()) invalid("Inconsistent initial model");
    if(source.initial_model) {
        const auto& initial=run.at("initial_model");
        if(initial.at("source").string()!=(source.initial_model_file?"file":"inline") ||
           initial.at("mode").string()!=mode || initial.at("text").string()!=*source.initial_model ||
           initial.contains("screen")!=(mode=="screen") ||
           initial.at("frequency_source").string()!=(report.model.base=="LG"?"LG":"alignment_unambiguous"))
            invalid("Saved initial model differs from original");
        if(report.model.base=="GTR") {
            auto check=[&](const std::string& key,const std::vector<double>& values) {
                const auto& saved_values=initial.at(key).array();
                if(saved_values.size()!=values.size()) invalid("Invalid model start dimensions");
                for(std::size_t i=0;i<values.size();++i)
                    if(values[i]!=saved_values[i].number()) invalid("Changed initial substitution parameters");
            };
            check("frequencies",source.substitution.frequencies);
            check("exchangeabilities",source.substitution.exchangeabilities);
        }
    }
    const auto& diagnostic=run.at("x1_diagnostics");
    if(diagnostic.at("requested_rate").string()!=saved.settings.input.x_rate ||
       diagnostic.at("represented_species").number()!=double(represented) ||
       diagnostic.at("species_triplet_possible").boolean()!=(represented>=3))
        invalid("Saved X1 controls or species counts disagree with inputs");
    if(run.contains("x1_posterior")!=(source.x_posterior.has_value() && !saved.interrupted()))
        invalid("Inconsistent saved X posterior configuration");
    if(source.x_posterior) verify_prior(document(prior.mapped(),"x_prior"),saved,represented);
    report.input_files=std::move(files);
    return report;
}
}
