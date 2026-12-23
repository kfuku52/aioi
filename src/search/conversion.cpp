#include "aioi/detail/conversion_search.hpp"
#include "aioi/detail/conversion.hpp"
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/detail/spr_likelihood.hpp"
#include "aioi/error.hpp"
#include "aioi/optimize.hpp"
#include "aioi/version.hpp"
#include "aioi/progress.hpp"
#include <algorithm>
#include <cmath>
#include <future>
#include <type_traits>
#include <variant>

namespace aioi::detail {
namespace {
// Recurrent MAP endpoints are complete descendant sets on the current tree.
// Mark the incoming internal edge and the edge above the attachment. For
// tips only the latter can be the centre of an NNI.
std::vector<bool> endpoint_edges(const Tree& t,const Json& hits) {
    std::map<std::string,NodeId> tips;
    std::vector<std::size_t> size(t.nodes.size());
    std::vector<bool> edges(t.nodes.size());
    for(const auto i:postorder(t)) {
        const auto& n=t.nodes[i];
        if(n.leaf()) {tips.emplace(n.label,i);size[i]=1;}
        else for(auto c:n.children) size[i]+=size[c];
    }
    for(const auto& hit:hits.array()) for(const auto key:{"donor","recipient"}) {
        const auto& group=hit.at(key).array();
        auto i=tips.at(group.front().string());
        while(size[i]<group.size()) i=*t.nodes[i].parent;
        if(size[i]!=group.size()) throw Error(ExitCode::numerical,"Invalid conversion endpoint");
        if(!t.nodes[i].leaf() && i!=t.root) edges[i]=true;
        if(i!=t.root && *t.nodes[i].parent!=t.root) edges[*t.nodes[i].parent]=true;
    }
    return edges;
}
bool near_endpoint(const Tree&,NniMove m,const std::vector<bool>& edges) {
    return edges[m.child];
}
// SPR visits one representative of each adjacent regraft. Identify its
// central NNI edge in the original tree, retaining the cursor's lengths.
bool near_endpoint(const Tree& t,SprMove m,const std::vector<bool>& edges) {
    const auto p=*t.nodes[m.pruned].parent,g=*t.nodes[p].parent;
    const auto& c=t.nodes[p].children;
    const auto sibling=c[c[0]==m.pruned?1:0];
    const auto target_parent=*t.nodes[m.target].parent;
    if(m.target==g || target_parent==g) return edges[p];
    return target_parent==sibling && edges[sibling];
}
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
        return ratio(recurrent_conversion_profile(tree,species,alignment,model,mapping,s.sequence,length,distance,ancestry));
    double terminal=0,ancestral=0;
    if(mode=="both" || mode=="terminal")
        terminal=verify ? ratio(conversion_profile(tree,alignment,model,mapping,s.sequence,
            s.reconciliation,length,distance)) :
            terminal_log_ratio(tree,alignment,model,mapping,s.sequence,length,distance);
    if(mode=="both" || mode=="ancestral")
        ancestral=ratio(ancestral_conversion_profile(tree,species,alignment,model,mapping,
            s.sequence,length,distance,ancestry));
    const auto delta=mix(0.,mode=="both" ? mix(terminal,ancestral) : terminal+ancestral);
    if(!std::isfinite(delta)) throw Error(ExitCode::numerical,"Nonfinite conversion mixture");
    return delta;
}

Json ConversionSearch::run(SearchResult& out,Tree tree,SearchModel& search,const SearchOptions& options) const {
    ProgressStage stage("conversion_search");
    ProgressSearch progress(out,"joint_tree_ml");
    struct Proposal {
        std::variant<NniMove,SprMove> move;
        JointScore score;
        double masked;
        std::size_t ordinal;
        void apply(Tree& t) const {
            if(auto* m=std::get_if<NniMove>(&move)) apply_nni(t,*m);
            else apply_spr(t,std::get<SprMove>(move));
        }
    };
    const bool spr=options.topology_moves=="spr";
    const std::string action=spr ? "conversion-spr" : "conversion-nni";
    std::size_t branch_trials=0,guide_trials=0,guide_extra=0,guide_moves=0;
    std::size_t local_trials=0,local_extra=0,local_moves=0;
    std::size_t rate_trials=0,rate_sweeps=0,rate_rollbacks=0;
    bool need_rates=true;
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
    auto trace=[&](std::string event) {
        out.trace.push_back(Json(Json::Object{{"schema_version",std::string("0.1.0")},
            {"software_version",std::string(software_version)},{"model_id",action},
            {"action",event},{"evaluation",double(out.evaluations)},{"objective",out.score.objective},
            {"selection_objective",out.score.objective+delta}}).dump());
    };
    trace("conversion-start");
    while(out.rounds<options.max_rounds) {
        ++out.rounds;
        progress_round_start();
        ProgressPhase scan(spr ? "conversion_spr_scan" : "conversion_nni_scan");
        std::optional<Alignment> masked;
        std::optional<SequenceLikelihood> guide;
        std::vector<bool> edges;
        if(use_guide || local_nni) {
            if(stop()) break;
            ++out.evaluations;
            const auto profile=recurrent_conversion_profile(out.tree,species,alignment,model,mapping,
                out.score.sequence,length,distance,ancestry);
            if(local_nni && profile.contains("map_tracts"))
                edges=endpoint_edges(out.tree,profile.at("map_tracts"));
            if(use_guide && profile.contains("map_tracts") && !profile.at("map_tracts").array().empty()) {
                masked=alignment;
                for(const auto& hit:profile.at("map_tracts").array()) {
                    const auto start=std::size_t(hit.at("start").number())-1;
                    const auto end=std::size_t(hit.at("end").number());
                    for(const auto& tip:hit.at("recipient").array()) {
                        auto& v=masked->masks.at(tip.string());
                        std::fill(v.data()+start,v.data()+end,15);
                    }
                }
                guide.emplace(*masked,model);
            }
        }
        // Bound storage even for unrestricted SPR. Preserve traversal
        // order on ties in each independent ranking.
        std::vector<Proposal> proposals,guided,local;
        const auto keep=[&](auto& top,const Proposal& p,auto score) {
            const auto limit=options.candidate_refinements;
            if(top.size()==limit && score(p)<=score(top.back())) return;
            const auto it=std::upper_bound(top.begin(),top.end(),p,
                [&](const Proposal& a,const Proposal& b) {return score(a)>score(b);});
            top.insert(it,p);
            if(top.size()>limit) top.pop_back();
        };
        std::optional<std::vector<std::array<double,2>>> scores;
        std::optional<ProgressWork> work;
        const auto scan_candidates=[&](auto& cursor) {
            while(cursor.next()) {
                if(stop()) break;
                ++out.evaluations;
                ++out.topology_candidates;
                JointScore s;
                const auto move=cursor.move();
                if constexpr(std::is_same_v<decltype(cursor.move()),NniMove>) {
                    s.sequence=scores ? (*scores)[move.child][move.which] : search.sequence.evaluate(cursor.view());
                } else s.sequence=search.sequence.evaluate(cursor.view());
                const auto rec=search.reconciliation->evaluate(cursor.view(),search.eta);
                s.reconciliation=rec.log_likelihood;
                s.ascertainment_correction=rec.log_ascertainment_correction;
                s.update_objective();
                if(work) work->advance_candidate(s);
                if(s.objective==-std::numeric_limits<double>::infinity()) continue;
                if(!std::isfinite(s.objective)) throw Error(ExitCode::numerical,"Invalid conversion proposal");
                double rank=s.objective;
                if(guide) {
                    if(stop()) break;
                    ++out.evaluations;
                    ++guide_trials;
                    rank=guide->evaluate(cursor.view())+s.reconciliation;
                    if(!std::isfinite(rank)) throw Error(ExitCode::numerical,"Invalid masked proposal");
                }
                const Proposal p{move,s,rank,out.topology_candidates};
                if(!edges.empty() && near_endpoint(out.tree,move,edges)) local.push_back(p);
                keep(proposals,p,[](const Proposal& x){return x.score.objective;});
                if(guide) keep(guided,p,[](const Proposal& x){return x.masked;});
            }
        };
        if(spr) {
            SprCandidates cursor(out.tree,options.spr_radius);
            if(ProgressWork::enabled()) work.emplace("candidate",cursor.unrestricted_size());
            scan_candidates(cursor);
        } else {
            NniCandidates cursor(out.tree);
            const auto count=cursor.size();
            if(ProgressWork::enabled()) work.emplace("candidate",count);
            if(model.rates.size()==4 && count && *count<=options.max_evaluations-out.evaluations &&
               alignment.masks.size()>=64 && alignment.masks.size()<=10000 && !CpuBudget::expired()) {
                const auto width=std::clamp(options.spr_scoring_workers,1u,8u);
                scores=nni_sequence_likelihoods(out.tree,search.sequence.compressed_patterns(),model,width);
                workers=std::max(workers,std::min(width,unsigned(search.sequence.pattern_count())));
                if(!scores && !CpuBudget::expired())
                    throw Error(ExitCode::numerical,"Incomplete NNI sequence scan");
            }
            scan_candidates(cursor);
        }
        if(out.budget_exhausted) break;
        work.reset();
        ++out.completed_neighborhoods;
        // A masked proposal never evicts an ordinary one. Only unmasked
        // marginal scores can decide which move to accept.
        const auto k=proposals.size();
        for(const auto& p:guided) {
            if(std::none_of(proposals.begin(),proposals.end(),[&](const auto& q){return p.ordinal==q.ordinal;})) {
                proposals.push_back(p);
                ++guide_extra;
            }
        }
        const auto before_local=proposals.size();
        if(!local.empty()) {
            std::set<std::size_t> seen;
            for(const auto& q:proposals) seen.insert(q.ordinal);
            local_trials+=local.size();
            for(const auto& p:local) if(seen.insert(p.ordinal).second) {
                proposals.push_back(p);
                ++local_extra;
            }
        }
        ProgressPhase rescoring("conversion_tract_rescore");
        if(ProgressWork::enabled()) work.emplace("candidate",proposals.size());
        if(scores) for(auto& proposal:proposals) {
            if(CpuBudget::expired()) break;
            auto candidate=out.tree;
            proposal.apply(candidate);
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
                proposals[j].apply(candidate);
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
        const bool moved=winner!=proposals.size();
        if(moved) {
            proposals[winner].apply(out.tree);
            out.score=proposals[winner].score;
            delta=change;
            ++out.accepted_moves;
            if(spr) ++out.spr_moves;
            if(winner>=before_local) ++local_moves;
            else if(winner>=k) ++guide_moves;
            trace(action);
            progress_mark(action);
        }
        // Fit the selected topology, including an initial tree that failed
        // to move. Only the sequence and C terms depend on these lengths.
        const auto before=out.score.objective+delta;
        if(options.optimize_branches) {
            ProgressPhase fit("conversion_branch_fit");
            // Discard the plan before any rate refit or topology change.
            std::function<double(double)> recurrent;
            for(auto id:postorder(out.tree)) {
                if(id==out.tree.root) continue;
                auto& edge=out.tree.nodes[id].length;
                const double old=edge.value();
                const double initial_value=out.score.objective+delta;
                double best_value=initial_value,correction=delta;
                JointScore best_score=out.score;
                const auto trial=[&](double t,double& value) {
                    if(stop()) return false;
                    ++out.evaluations;
                    ++branch_trials;
                    edge=t;
                    auto candidate=out.score;
                    candidate.sequence=search.sequence.evaluate(out.tree);
                    candidate.update_objective();
                    value=candidate.objective;
                    if(value==-std::numeric_limits<double>::infinity()) return true;
                    if(!std::isfinite(value)) throw Error(ExitCode::numerical,"Invalid branch trial");
                    if(mode=="recurrent" && !recurrent)
                        recurrent=recurrent_branch_scorer(out.tree,species,alignment,model,mapping,length,distance,ancestry);
                    const auto d=recurrent ? recurrent(candidate.sequence) : mixture(out.tree,candidate,false);
                    value+=d;
                    if(value>best_value) {best_score=candidate;best_value=value;correction=d;}
                    return true;
                };
                auto optimum=maximize_bounded(0.,std::min(10.,4*old+.1),old,initial_value,trial,1e-6,options.branch_iterations);
                edge=old;
                if(!optimum.complete) break;
                if(best_value>initial_value+1e-8) {
                    edge=optimum.x;
                    out.score=best_score;
                    delta=correction;
                    ++out.branch_updates;
                }
            }
            if(out.score.objective+delta>before) trace("conversion-branches");
        }
        if(out.budget_exhausted) break;
        // With fixed opportunities, the conversion ratio does not depend
        // on D/T/L or eta. A new traceback can change opportunities, so
        // a rate proposal in expanded mode needs a full mixture recheck.
        if(search.fit_parameters && (moved || need_rates)) {
            if(stop()) break;
            ProgressPhase fit("conversion_rate_fit");
            const auto start=out.evaluations;
            const auto old=out.score;
            const auto prev=old.objective+delta;
            const auto eta=search.eta;
            const auto rates=ancestry ? ancestry->rates : DtlParameters{};
            ++rate_sweeps;
            bool complete=search.fit_parameters(out.tree,out.score,out.evaluations,options.max_evaluations);
            if(ancestry && out.score.objective!=old.objective) {
                bool accept=false;
                if(stop()) complete=false;
                else {
                    ++out.evaluations;
                    const auto candidate=mixture(out.tree,out.score,false);
                    if(out.score.objective+candidate>prev+1e-8) {delta=candidate;accept=true;}
                }
                if(!accept) {
                    restore_rates(rates,eta);
                    out.score=old;
                    ++rate_rollbacks;
                }
            }
            rate_trials+=out.evaluations-start;
            if(out.score.objective+delta+1e-8<prev)
                throw Error(ExitCode::numerical,"Conversion rate step decreased likelihood");
            if(out.score.objective+delta>prev) trace("conversion-rates");
            need_rates=out.score.objective+delta>prev+1e-5;
            if(!complete) {
                if(!stop()) throw Error(ExitCode::numerical,"Interrupted rate fit without budget stop");
                break;
            }
        }
        ++out.completed_rounds;
        if(!moved && out.score.objective+delta<=before+1e-5) {
            out.stop_reason="no-improving-"+action;
            break;
        }
    }
    if(out.stop_reason.empty()) {out.stop_reason="max-rounds";out.budget_exhausted=true;}
    trace("conversion-stop");
    return Json::Object{{"status",std::string("ok")},{"mode",mode},{"mean_length",length},{"distance",distance},
        {"initial_joint",initial},{"selection_joint",out.score.objective+delta},{"log_mixture_ratio",delta},
        {"branch_trials",double(branch_trials)},{"guide_trials",double(guide_trials)},
        {"ancestry",std::string(ancestry?"expanded":"lca")},{"rate_rollbacks",double(rate_rollbacks)},
        {"rate_trials",double(rate_trials)},{"rate_sweeps",double(rate_sweeps)},
        {"local_nni_trials",double(local_trials)},{"local_nni_extra",double(local_extra)},
        {"local_nni_moves",double(local_moves)},
        {"guide_extra",double(guide_extra)},{"guide_moves",double(guide_moves)},
        {"rescored_neighbors",double(rescored)},{"workers",double(workers)}};
}
} // namespace aioi::detail
