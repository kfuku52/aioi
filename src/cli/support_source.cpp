#include "support_source.hpp"
#include "analysis_settings.hpp"
#include "aioi/detail/gzip.hpp"
#include "aioi/detail/support_memory.hpp"
#include "aioi/error.hpp"
#include "aioi/history_io.hpp"
#include "aioi/version.hpp"
#include <algorithm>
#include <charconv>
#include <cmath>
#include <set>

namespace aioi::detail {
namespace {
namespace fs=std::filesystem;

// Keep the saved-record reservations while reading all original files.
void reserve_source(std::optional<MemoryBudget>& budget,std::size_t bytes) {
    budget->admit_support(budget->plan().resident,bytes);
    auto plan=budget->plan();
    plan.resident=support_add(plan.resident,bytes);
    budget.emplace(plan);
}

std::size_t path_workspace(const Json& run) {
    // libstdc++ may allocate a component list per fs::path. Count separators
    // in decoded arguments (including output options) before CLI conversion,
    // and in the absolute paths that original_data binds independently.
    std::size_t components=0;
    auto count=[&](const std::string& text) {
        const auto separators=static_cast<std::size_t>(std::count(text.begin(),text.end(),'/'));
        components=support_add(components,support_add(1,separators));
    };
    for(const auto& arg:run.at("arguments").array()) count(arg.string());
    for(const auto& [role,input]:run.at("inputs").object())
        if(!input.null()) count(input.at("path").string());
    // JSON admission covers the spelling. Allow 128 bytes per component
    // for each of four copies (options, bound path, inventory and alias check).
    return support_mul(4*128,components);
}

Json load_run(const fs::path& path,std::string& hash,std::optional<MemoryBudget>& budget) {
    auto limit=history_json_limit;
    if(budget) limit=std::min(limit,input_byte_limit(budget->plan().limit,budget->plan().resident));
    auto text=read_bytes(path,&hash,limit," for saved run");
    if(text.starts_with("\xef\xbb\xbf")) text.erase(0,3);
    if(budget) reserve_source(budget,json_expansion(text));
    return parse_history_json(text);
}

unsigned development_patch(std::string_view version) {
    if(!version.starts_with("0.1.") || !version.ends_with("-dev") || version.size()<=8 || version[4]=='0')
        unsupported("Unsupported saved software version");
    unsigned patch=0;
    const auto end=version.data()+version.size()-4;
    const auto parsed=std::from_chars(version.data()+4,end,patch);
    if(parsed.ptr!=end || parsed.ec!=std::errc{})
        unsupported("Unsupported saved software version");
    return patch;
}

bool checksummed_source(const Json& run) {
    if(run.at("software_name").string()!="aioi" || run.at("schema_version").string()!="0.1.0")
        unsupported("Unsupported saved software or schema");
    const auto patch=development_patch(run.at("software_version").string());
    if(patch>development_patch(software_version)) unsupported("Unsupported saved software version");
    // The fit digest and bound sampling inventory were introduced together.
    return patch>=76;
}

int source_status(const Json& run,bool partial) {
    const auto& status=run.at("status").string();
    const auto code=run.at("exit_code").number();
    if(!((status=="success" && code==0) ||
         (status=="budget_exhausted" && code==6) ||
         (status=="interrupted" && (code==130 || code==143))))
        invalid("Failed run or inconsistent saved status");
    if(code!=0 && !partial) invalid("Incomplete source fit requires explicit --allow-partial");
    const auto& search=run.at("search");
    const auto& stop=search.at("stop_reason").string();
    if((code==130)!=(stop=="SIGINT") || (code==143)!=(stop=="SIGTERM"))
        invalid("Inconsistent signal status");
    const auto n=search.at("evaluations").number();
    if(run.at("output_contract").string()!="baseline-partial" || n<1 || std::floor(n)!=n ||
       search.at("stop_reason").string().empty() || search.at("final_verification_evaluations").number()!=1 ||
       !run.at("scores").at("feasible").boolean())
        invalid("Expected a verified feasible fit");
    return static_cast<int>(code);
}

// Both exits at the end of search_joint require a round without a
// discrete commit. The adaptive SPR stop can follow improving rounds.
bool stalled_round(std::string_view reason) {
    return reason=="no-improving-tested-move" || reason=="free-rate-small-continuous-gain";
}

bool search_complete(std::string_view reason) {
    return stalled_round(reason) || reason=="two-small-unrestricted-spr-rounds";
}

bool budget_stop(std::string_view reason) {
    return reason=="max-evaluations" || reason=="max-rounds" || reason=="automatic-round-allowance" ||
           reason=="max-wall-seconds" || reason=="max-cpu-seconds";
}

bool deadline(std::string_view reason) {
    return reason=="max-wall-seconds" || reason=="max-cpu-seconds";
}

double count(const Json& object,const std::string& key) {
    const auto x=object.at(key).number();
    if(x<0 || x>1e12 || std::floor(x)!=x) invalid("Invalid saved work count: "+key);
    return x;
}

// NNI preserves the multiset of internal lengths except for the tested
// edge. Every positive length costs two extra trials per topology, except
// 10, where doubling is clamped to the original value. A selected edge
// may have been halved once per sweep. Count only unavoidable trials.
double minimum_branch_trials(const Tree& tree,double sweeps) {
    double trials=0;
    auto edge=[&](double length) {
        if(length==0) return;
        for(int pass=1;pass<=sweeps;++pass)
            trials+=3*((length==10 || length==5 || (pass==2 && length==2.5))?1:2);
    };
    for(const auto& node:tree.nodes)
        if(node.parent && *node.parent!=tree.root && !node.leaf()) edge(*node.length);
    const auto& children=tree.nodes[tree.root].children;
    const auto& a=tree.nodes[children.at(0)];
    const auto& b=tree.nodes[children.at(1)];
    if(!a.leaf() && !b.leaf()) edge(*a.length+*b.length);
    return trials;
}

double terminal_work(const SupportSource& saved,const ValidationReport& data,const Tree& gene,bool eligible) {
    const auto& options=saved.settings;
    const auto& run=saved.record;
    const auto& terminal=run.at("terminal_nni");
    const auto& status=terminal.at("status").string();
    const auto& stop=run.at("search").at("stop_reason").string();
    const auto tips=double(data.mapping.size());
    const auto n=count(terminal,"evaluations"),sweeps=count(terminal,"sweeps");
    const auto neighbors=count(terminal,"neighbors"),moves=count(terminal,"moves");
    const bool applied=terminal.at("applied").boolean();
    const bool exhausted=status=="budget_exhausted";
    const bool complete=status=="complete";
    const bool enabled=options.terminal_nni!="off" && eligible;
    if(terminal.at("requested").string()!=options.terminal_nni ||
       (status=="off")!=(options.terminal_nni=="off") ||
       (status=="ineligible")!=(options.terminal_nni!="off" && !eligible))
        invalid("Saved terminal search disagrees with eligibility");
    if(enabled && status!="ordinary_budget_exhausted" && !complete && !exhausted &&
       !(status=="singleton" && tips==1))
        invalid("Unexpected terminal NNI status");
    if(enabled && !saved.interrupted()) {
        const bool ordinary_limit=saved.code==6 && stop!="terminal-nni-budget" && !(deadline(stop) && exhausted);
        if(ordinary_limit ? status!="ordinary_budget_exhausted" :
           tips==1 ? status!="singleton" : saved.code==0 ? !complete : !exhausted)
            invalid("Inconsistent terminal NNI outcome");
    }
    if((stop=="terminal-nni-budget" && !exhausted) ||
       ((complete || exhausted) && (!enabled || tips<2)) ||
       (!complete && !exhausted && (applied || n!=0)) ||
       (complete && !applied) || (!applied && (sweeps || neighbors || moves || (exhausted && n>=2*tips-2))) ||
       moves>sweeps || sweeps>2 || (sweeps==2 && moves==0))
        invalid("Inconsistent terminal NNI work");
    for(const auto* key:{"initial_best_root_joint","selection_joint","log_sequence_circulation"})
        if(terminal.at(key).null()==applied) invalid("Missing or unexpected terminal selection");
    if(stop=="terminal-nni-budget" && !applied &&
       count(run.at("search_budget"),"evaluation_ceiling")-count(run.at("search"),"evaluations")>=2*tips-1)
        invalid("Terminal scan fits within the reported remaining allowance");
    if(applied) {
        const double edges=2*tips-3;
        const double expected_neighbors=2*std::max(0.,tips-3)*sweeps;
        // A neighbor is counted once its reconciliation scan completes.
        // Only the last one can then run out of sequence evaluations.
        const double scans=(1+neighbors)*edges+(sweeps==2?edges:0);
        const double sequences=1+neighbors-double(exhausted && neighbors>0);
        const double extra=n-scans-sequences;
        const bool branches=options.search.optimize_branches;
        if((complete && ((tips>3)!=(sweeps>0) || neighbors!=expected_neighbors ||
                         (sweeps==1 && moves>0) || std::fmod(extra,3)!=0 ||
                         extra>(branches?expected_neighbors*3:0) ||
                         (branches && extra<minimum_branch_trials(gene,sweeps)))) ||
           neighbors>expected_neighbors || n<scans+sequences ||
           std::abs(terminal.at("selection_joint").number()-terminal.at("log_sequence_circulation").number()-
                    run.at("scores").at("log_reconciliation").number())>1e-7)
            invalid("Incomplete terminal NNI selection");
    } else if(std::abs(terminal.at("ordinary_objective").number()-run.at("scores").at("objective_value").number())>1e-7)
        invalid("Inconsistent ordinary objective");
    return n+double(applied);
}

// Reconcile the physical stages with the shared evaluation ledger. A
// boundary JC seed can be charged twice while physically computed once.
void verify_stage_limits(const SupportSource& saved,const AnalysisOptions& source,const ValidationReport& data,double terminal) {
    const auto& run=saved.record;
    const auto& search=run.at("search");
    const auto& stop=search.at("stop_reason").string();
    const auto& budget=run.at("search_budget");
    const auto& stages=budget.at("stages").array();
    if(stages.empty()) invalid("Missing saved search stages");
    const double total=count(search,"evaluations"),limit=count(budget,"evaluation_ceiling");
    const double guide=count(search,"local_msc_profile_evaluations_charged");
    if(guide>limit) invalid("Guide exceeds search ceiling");
    const double available=limit-guide;
    check_positive_start(source,static_cast<std::size_t>(available));
    const bool ml=source.parameter_mode=="ml";
    // Only a single stage can use the run-wide move count as its own.
    // Large FreeRate ML searches can also commit SPR probes before round 1.
    const bool probes=ml && data.model.asrv=="free-rate" && data.mapping.size()>=1000 &&
        source.search.optimize_branches && source.search.topology_moves=="spr" &&
        source.search.spr_radius==0 && !source.memory_limit;
    const bool moves_in_rounds=stages.size()==1 && !probes;
    const bool boundary=ml && !source.input.x_rate.starts_with("fixed:") && available>=200;
    const auto& initialization=run.at("dtlx_initialization");
    const bool wall=run.contains("dtlx_boundary_wall");
    const bool timed=boundary && source.root_eta_profile && source.max_wall_seconds &&
                     (source.use_default_dtlx_boundary_wall_fraction || source.dtlx_boundary_wall_fraction);
    if(wall!=timed || (source.dtlx_boundary_wall_fraction && !wall))
        invalid("Inconsistent boundary deadline");
    if(wall) {
        const auto& info=run.at("dtlx_boundary_wall");
        const auto fraction=source.dtlx_boundary_wall_fraction.value_or(.975);
        if(info.at("fraction").number()!=fraction ||
           info.at("deadline_seconds").number()!=fraction * *source.max_wall_seconds)
            invalid("Inconsistent boundary wall budget");
    }
    // Group physical work by the two starts. The optional probes are
    // local, and a cached seed need not generate a second physical stage.
    // Only a full search or restart sets the ordinary search outcome.
    double work=guide,first_seed=0,positive=0;
    std::string expected;
    bool main=false,stopped=false;
    std::set<std::string_view> local;
    for(const auto& stage:stages) {
        const auto& name=stage.at("stage").string();
        const auto& reason=stage.at("stop_reason").string();
        const auto n=count(stage,"evaluations"),cap=count(stage,"evaluation_ceiling");
        const auto rounds=count(stage,"round_ceiling"),done=count(stage,"completed_rounds");
        const auto neighborhoods=count(stage,"completed_neighborhoods");
        const auto allowance=count(stage,"last_evaluation_allowance");
        const bool first=&stage==&stages.front();
        const bool profile=name=="dtlx_handoff_eta" || name=="dtlx_handoff_rates" || name=="sequence_seed_eta_probe";
        if(stopped || n>cap || cap<1 || cap>limit || done>rounds || allowance>cap ||
           neighborhoods>rounds || neighborhoods>done+1 ||
           (!profile && (!n || !rounds || n>allowance)) ||
           (reason=="automatic-round-allowance" && (!source.automatic_evaluations || allowance>=cap)) ||
           (reason=="max-rounds" && done!=rounds))
            invalid("Invalid saved stage work: "+name);
        // A successful search returns after a completed round. A local
        // staged SPR round need not cover the unrestricted neighborhood.
        if(search_complete(reason)) {
            const bool small_spr=reason=="two-small-unrestricted-spr-rounds";
            const bool plateau=reason=="free-rate-small-continuous-gain";
            const double minimum=small_spr?2:1;
            // A batch counts as one commit. Use the aggregate only if
            // every accepted move belongs to a round of this stage.
            if(moves_in_rounds && stalled_round(reason) && count(search,"accepted_moves")>=done)
                invalid("No non-improving final round in saved search");
            if(profile || done<minimum || neighborhoods<minimum ||
               (data.mapping.size()>2 && n==1) ||
               (plateau && (!ml || data.model.asrv!="free-rate")) ||
               (small_spr && (!source.search.spr_adaptive_fitting || source.search.spr_stop_gain<=0)))
                invalid("Incomplete successful search stage: "+name);
        }
        if(deadline(reason) || reason=="interrupted") {
            if(!saved.interrupted() && (saved.code!=6 || stop!=reason || reason=="interrupted"))
                invalid("Global stop in "+name+" disagrees with overall outcome");
            stopped=true;
        } else if(reason=="dtlx-boundary-wall-fraction") {
            if(!wall || main || !run.at("dtlx_boundary_wall").at("reached").boolean())
                invalid("Unexpected local wall stop");
        } else if(!search_complete(reason) && !budget_stop(reason) &&
                  !(name=="dtlx_positive_start" && reason=="uncompetitive-positive-restart") &&
                  !(profile && (reason=="profile-complete" || reason=="profile-evaluation-limit" ||
                      (name=="dtlx_handoff_rates" && (reason=="sweep-complete" || reason=="trial-limit" ||
                       reason=="main-reserve" || reason=="workspace-unavailable" || reason=="verification-unavailable")))))
            invalid("Unknown saved stage stop");
        if(first && name!=(boundary?"dtlx_eta0_boundary":"primary_search"))
            invalid("Wrong initial search stage");
        if(name=="primary_search" || name=="dtlx_eta0_boundary" || name=="dtlx_main") {
            if(main || (!first && name!="dtlx_main") || rounds!=double(source.search.max_rounds) ||
               cap!=(first && boundary?std::floor(available*.75):limit-work))
                invalid("Inconsistent main stage");
            main=name!="dtlx_eta0_boundary";
            if(main) expected=reason;
            local.clear();
        } else if(name=="dtlx_positive_start") {
            if(!main || !boundary || positive || !search_complete(expected) || cap!=limit-work)
                invalid("Inconsistent positive restart");
            positive=n;
            if(budget_stop(reason)) expected="positive-eta-start-"+reason;
        } else if(name=="dtlx_handoff_eta" || name=="dtlx_handoff_rates") {
            if(main || !wall || !local.insert(name).second ||
               (name=="dtlx_handoff_rates" && !local.contains("dtlx_handoff_eta")))
                invalid("Unexpected boundary handoff");
        } else {
            if(!source.sequence_seed || !ml || !local.insert(name).second || (main && !search_complete(expected)))
                invalid("Invalid saved seed stage");
            if(name=="sequence_seed") {
                if(rounds!=std::min(3.,double(source.search.max_rounds)))
                    invalid("Invalid sequence seed");
                if(!main) first_seed=n;
            } else if(name=="sequence_seed_eta_probe") {
                if(main || !source.screen_sequence_seed || !local.contains("sequence_seed_probe"))
                    invalid("Unexpected eta probe");
            } else if(name=="alternate_seed" || name=="sequence_seed_probe") {
                if(!local.contains("sequence_seed") && !(main && first_seed)) invalid("Missing sequence seed");
                if(name=="alternate_seed" && main && budget_stop(reason)) expected="alternate-seed-"+reason;
            } else invalid("Unknown saved search stage: "+name);
        }
        work+=n;
    }
    const auto& diagnostic=run.at("seed_diagnostics");
    if(main && !diagnostic.null()) {
        const auto charged=count(diagnostic,"sequence_seed_evaluations");
        const auto physical=count(diagnostic,"sequence_seed_physical_evaluations");
        if(!ml || !source.sequence_seed ||
           (charged!=physical && (physical || charged!=first_seed || local.contains("sequence_seed"))))
            invalid("Inconsistent sequence seed accounting");
        work+=charged-physical;
    }
    const bool initialized=boundary && main;
    if(work+terminal!=total || initialized==initialization.null() ||
       (!initialization.null() && count(initialization,"positive_start_evaluations")!=positive))
        invalid("Saved search work disagrees with stages");
    if(saved.interrupted()) return;
    if(deadline(stop)) {
        const bool wall_stop=stop=="max-wall-seconds";
        const auto seconds=wall_stop?source.max_wall_seconds:source.max_cpu_seconds;
        if(saved.code!=6 || !seconds || run.at(wall_stop?"wall_budget":"cpu_budget").at("search_seconds").number()<*seconds)
            invalid("Saved time stop lacks its configured deadline");
    } else if(stop=="terminal-nni-budget") {
        if(saved.code!=6 || !search_complete(expected)) invalid("Invalid terminal budget stop");
    } else if(expected!=stop || (saved.code==0)!=search_complete(expected))
        invalid("Search stop disagrees with saved status or stages");
}

}

void verify_completion(const SupportSource& saved,const AnalysisOptions& source,const ValidationReport& data,const Tree& gene) {
    const auto& run=saved.record;
    const auto& search=run.at("search");
    const auto& stop=search.at("stop_reason").string();
    const auto evaluations=search.at("evaluations").number();
    const bool infer=source.arguments[1]=="infer";
    const auto work=terminal_work(saved,data,gene,terminal_enabled(source,data,infer,true));
    for(bool wall:{false,true}) {
        const auto limit=wall?source.max_wall_seconds:source.max_cpu_seconds;
        const auto* key=wall?"wall_budget":"cpu_budget";
        if(run.contains(key)!=limit.has_value() ||
           (limit && (!infer || *limit<=0 || run.at(key).at("limit_seconds").number()!=*limit)))
            invalid("Saved deadline disagrees with command");
        if(limit) {
            const auto& entry=run.at(key);
            const auto elapsed=entry.at("search_seconds").number();
            if(elapsed<0 || entry.at("overshoot_seconds").number()!=std::max(0.,elapsed-*limit))
                invalid("Inconsistent deadline accounting");
        }
    }
    const double updates=count(search,"branch_updates");
    if(count(search,"accepted_moves")>=evaluations || (source.parameter_mode=="fixed" && updates>evaluations) ||
       (!infer && count(search,"accepted_moves")) || (updates && (!infer || !source.search.optimize_branches)) ||
       search.at("seed").number()!=0 || search.at("exhaustive").boolean() ||
       search.at("topology_moves").string()!=(infer?source.search.topology_moves:"none") ||
       search.at("nni_batching_enabled").boolean()!=source.search.nni_batching ||
       search.at("nni_prefit_enabled").boolean()!=source.search.nni_prefit ||
       search.at("spr_batching_enabled").boolean()!=source.search.spr_batching ||
       search.at("spr_staging_enabled").boolean()!=(source.search.spr_staging || source.search.spr_expand_on_stall) ||
       search.at("spr_radius").number()!=double(source.search.spr_radius) ||
       search.at("candidate_refinements").number()!=double(source.search.candidate_refinements) ||
       run.at("runtime").at("threads_requested").number()!=double(source.threads) ||
       evaluations>double(source.search.max_evaluations))
        invalid("Search disagrees with recorded command or evaluation ceiling");
    if(!infer) {
        if(run.contains("search_budget") || evaluations<1 ||
           (source.parameter_mode=="fixed" && (evaluations!=1 || saved.code!=0)) ||
           (saved.code==0 ? stop!="fixed-tree-evaluation" : saved.code!=6 || stop!="max-evaluations"))
            invalid("Invalid saved evaluation outcome");
        return;
    }
    const auto& budget=run.at("search_budget");
    if(budget.at("evaluation_mode").string()!=(source.automatic_evaluations?"automatic":"fixed") ||
       budget.at("round_mode").string()!=(source.automatic_rounds?"automatic":"fixed") ||
       count(budget,"evaluation_ceiling")!=double(source.search.max_evaluations) ||
       count(budget,"round_ceiling_per_start")!=double(source.search.max_rounds) ||
       count(budget,"leaf_based_allowance")!=double(source.search.automatic_round_allowance))
        invalid("Saved search budget disagrees with arguments or work");
    verify_stage_limits(saved,source,data,work);
}

SupportSource read_source(const SupportOptions& replay,std::optional<MemoryBudget>& budget) {
    std::string run_hash;
    auto run=load_run(replay.run,run_hash,budget);
    const bool bound=checksummed_source(run);
    const auto code=source_status(run,replay.allow_partial);
    const auto& model=run.at("model");
    if(model.at("reconciliation").string()!="DTLX" || model.at("dtl_mode").string()!="undated" ||
       run.at("undated_branch_model").string()!="constant") unsupported("support requires constant undated DTLX");
    if(bound!=run.contains("support_fit_sha256") ||
       (!bound && (run.at("outputs").contains("support_sampling") || code==130 || code==143)))
        invalid("Saved fit lacks the expected version-specific evidence");
    if(!run.contains("reconciliation_state")) unsupported("Missing ordered fitted state");
    const auto& state=run.at("reconciliation_state");
    const auto& state_hash=run.at("reconciliation_state_sha256").string();
    if(sha256(state.dump())!=state_hash) invalid("Fitted state checksum mismatch");
    if(bound && fit_digest(run)!=run.at("support_fit_sha256").string())
        invalid("Saved fit checksum mismatch");
    if(budget) {
        budget->check_peak();
        const auto bytes=path_workspace(run);
        try {
            reserve_source(budget,bytes);
        } catch(const Error& error) {
            throw Error(error.code(),std::string(error.what())+" (saved path components, observed peak "+
                        std::to_string(process_peak_bytes())+" bytes)");
        }
    }
    auto source=recorded_arguments(run.at("arguments"));
    check_search_options(source,source.arguments[1]=="infer");
    if(source.memory_limit.has_value()!=run.contains("memory") ||
       (source.memory_limit && run.at("memory").at("limit_bytes").number()!=double(*source.memory_limit)))
        invalid("Inconsistent saved memory policy");
    return {std::move(run),std::move(run_hash),std::move(source),code,bound};
}
}
