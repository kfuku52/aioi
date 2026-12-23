#include "aioi/detail/conversion_search.hpp"
#include "aioi/detail/conversion.hpp"
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/detail/spr_likelihood.hpp"
#include "aioi/error.hpp"
#include "aioi/version.hpp"
#include "aioi/progress.hpp"
#include <algorithm>
#include <cmath>
#include <future>

namespace aioi::detail {
namespace {
double ratio(const Json& profile) {
    const auto& status=profile.at("status").string();
    if(status=="ok") return profile.at("log_likelihood_ratio").number();
    if(status=="no_same_species_pair" || status=="no_ancestral_pair" || status=="no_eligible_pair") return 0;
    throw Error(ExitCode::numerical,"Failed to profile a conversion candidate");
}
double mix(double a,double b) {
    return std::max(a,b)+std::log1p(std::exp(-std::abs(a-b)))-std::log(2.);
}
}
double ConversionSearch::mixture(const Tree& tree,const JointScore& s,bool verify) const {
    if(mode=="control") return 0;
    if(mode=="recurrent")
        return ratio(recurrent_conversion_profile(tree,species,alignment,model,mapping,s.sequence,length,distance));
    double terminal=0,ancestral=0;
    if(mode=="both" || mode=="terminal")
        terminal=verify ? ratio(conversion_profile(tree,alignment,model,mapping,s.sequence,
            s.reconciliation,length,distance)) :
            terminal_log_ratio(tree,alignment,model,mapping,s.sequence,length,distance);
    if(mode=="both" || mode=="ancestral")
        ancestral=ratio(ancestral_conversion_profile(tree,species,alignment,model,mapping,
            s.sequence,length,distance));
    const auto delta=mix(0.,mode=="both" ? mix(terminal,ancestral) : terminal+ancestral);
    if(!std::isfinite(delta)) throw Error(ExitCode::numerical,"Nonfinite conversion mixture");
    return delta;
}

Json ConversionSearch::run(SearchResult& out,Tree tree,SearchModel& search,const SearchOptions& options) const {
    ProgressStage stage("conversion_search");
    ProgressSearch progress(out,"joint_tree_ml");
    struct Proposal {NniMove move;JointScore score;};
    out.tree=std::move(tree);
    out.score=score_tree(out.tree,search.sequence,search.reconciliation,search.eta);
    out.evaluations=1;
    out.evaluation_allowance=options.max_evaluations;
    if(!std::isfinite(out.score.objective)) {
        out.stop_reason="infeasible-start";
        return Json::Object{{"status",std::string("infeasible")}};
    }
    double delta=mixture(out.tree,out.score,false);
    const auto initial=out.score.objective+delta;
    out.starting_objective=initial;
    std::size_t rescored=0;
    unsigned workers=1;
    auto stop=[&] {
        if(CpuBudget::expired()) out.stop_reason=CpuBudget::stop_reason();
        else if(out.evaluations>=options.max_evaluations) out.stop_reason="max-evaluations";
        else return false;
        out.budget_exhausted=true;
        return true;
    };
    auto trace=[&](std::string action) {
        out.trace.push_back(Json(Json::Object{{"schema_version",std::string("0.1.0")},
            {"software_version",std::string(software_version)},{"model_id",std::string("conversion-nni")},
            {"action",action},{"evaluation",double(out.evaluations)},{"objective",out.score.objective},
            {"selection_objective",out.score.objective+delta}}).dump());
    };
    trace("conversion-start");
    while(out.rounds<options.max_rounds) {
        ++out.rounds;
        progress_round_start();
        ProgressPhase scan("conversion_nni_scan");
        std::vector<Proposal> proposals;
        NniCandidates cursor(out.tree);
        std::optional<std::vector<std::array<double,2>>> scores;
        const auto count=cursor.size();
        std::optional<ProgressWork> work;
        if(ProgressWork::enabled()) work.emplace("candidate",count);
        if(model.rates.size()==4 && count && *count<=options.max_evaluations-out.evaluations &&
           alignment.masks.size()>=64 && alignment.masks.size()<=10000 && !CpuBudget::expired()) {
            const auto width=std::clamp(options.spr_scoring_workers,1u,8u);
            scores=nni_sequence_likelihoods(out.tree,search.sequence.compressed_patterns(),model,width);
            workers=std::max(workers,std::min(width,unsigned(search.sequence.pattern_count())));
            if(!scores && !CpuBudget::expired())
                throw Error(ExitCode::numerical,"Incomplete NNI sequence scan");
        }
        while(cursor.next()) {
            if(stop()) break;
            ++out.evaluations;
            ++out.topology_candidates;
            JointScore s;
            const auto move=cursor.move();
            s.sequence=scores ? (*scores)[move.child][move.which] : search.sequence.evaluate(cursor.view());
            auto rec=search.reconciliation->evaluate(cursor.view(),search.eta);
            s.reconciliation=rec.log_likelihood;
            s.ascertainment_correction=rec.log_ascertainment_correction;
            s.update_objective();
            if(work) work->advance_candidate(s);
            if(s.objective==-std::numeric_limits<double>::infinity()) continue;
            if(!std::isfinite(s.objective)) throw Error(ExitCode::numerical,"Invalid conversion NNI proposal");
            proposals.push_back({cursor.move(),s});
        }
        if(out.budget_exhausted) break;
        work.reset();
        ++out.completed_neighborhoods;
        std::stable_sort(proposals.begin(),proposals.end(),[](const Proposal& a,const Proposal& b) {
            return a.score.objective>b.score.objective;
        });
        proposals.resize(std::min(proposals.size(),options.candidate_refinements));
        ProgressPhase rescoring("conversion_tract_rescore");
        if(ProgressWork::enabled()) work.emplace("candidate",proposals.size());
        if(scores) for(auto& proposal:proposals) {
            if(CpuBudget::expired()) break;
            auto candidate=out.tree;
            apply_nni(candidate,proposal.move);
            const double replay=search.sequence.evaluate(candidate);
            if(!std::isfinite(replay) || std::abs(replay-proposal.score.sequence)>1e-7)
                throw Error(ExitCode::numerical,"NNI sequence replay disagrees with cached scan");
            proposal.score.sequence=replay;
            proposal.score.update_objective();
        }
        double best=out.score.objective+delta;
        std::size_t winner=proposals.size();
        double change=0;
        // Candidates own their tree copies. Consume scores in a fixed
        // order so a worker count cannot change a tie.
        const unsigned lanes=mode=="control" ? 1 : std::clamp(options.spr_scoring_workers,1u,8u);
        for(std::size_t i=0;i<proposals.size();) {
            if(stop()) break;
            const auto n=std::min<std::size_t>({lanes,proposals.size()-i,options.max_evaluations-out.evaluations});
            workers=std::max(workers,unsigned(n));
            auto evaluate=[&](std::size_t j) {
                auto candidate=out.tree;
                apply_nni(candidate,proposals[j].move);
                return mixture(candidate,proposals[j].score,false);
            };
            std::vector<std::future<double>> jobs;
            for(std::size_t j=1;j<n;++j) jobs.push_back(std::async(std::launch::async,evaluate,i+j));
            for(std::size_t j=0;j<n;++j) {
                const double v=j ? jobs[j-1].get() : evaluate(i);
                ++out.evaluations;
                ++rescored;
                if(work) work->advance();
                const auto joint=proposals[i+j].score.objective+v;
                if(joint>best+1e-8) {winner=i+j;best=joint;change=v;}
            }
            i+=n;
        }
        if(out.budget_exhausted) break;
        ++out.completed_rounds;
        if(winner==proposals.size()) {
            out.stop_reason="no-improving-conversion-nni";
            break;
        }
        apply_nni(out.tree,proposals[winner].move);
        out.score=proposals[winner].score;
        delta=change;
        ++out.accepted_moves;
        trace("conversion-nni");
        progress_mark("conversion-nni");
    }
    if(out.stop_reason.empty()) {out.stop_reason="max-rounds";out.budget_exhausted=true;}
    trace("conversion-stop");
    return Json::Object{{"status",std::string("ok")},{"mode",mode},{"mean_length",length},{"distance",distance},
        {"initial_joint",initial},{"selection_joint",out.score.objective+delta},{"log_mixture_ratio",delta},
        {"rescored_neighbors",double(rescored)},{"workers",double(workers)}};
}
} // namespace aioi::detail
