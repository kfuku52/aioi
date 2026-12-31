#include "aioi/parameters.hpp"
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/memory.hpp"
#include "aioi/timing.hpp"
#include "../../src/search/parallel_rescue.hpp"
#include "aioi/sha256.hpp"
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <iostream>
#include <numeric>
#include <limits>
#include <tuple>
#include <random>
#include <stdexcept>
#include <string>

namespace {
std::string subtree(unsigned first,unsigned last) {
    if(last-first==1) return "t"+std::to_string(first)+":0.17";
    const auto middle=(first+last)/2;
    return "("+subtree(first,middle)+","+subtree(middle,last)+"):0.13";
}
void add(std::string& out,const std::vector<double>& v) {
    out.append(reinterpret_cast<const char*>(v.data()),v.size()*sizeof(double));
}
void add(std::string& out,double value) {out.append(reinterpret_cast<const char*>(&value),sizeof(value));}
void near(double a,double b) {
    if(!std::isfinite(a)||!std::isfinite(b)||std::abs(a-b)>1e-7)
        throw std::runtime_error("Large shared-root likelihood differs from independent BEAGLE");
}
// The first three observations form a star with a zero edge to A and two
// positive edges to C (DNA) or R (LG). All other tips are missing at this site.
// Dropping this column isolates its probability through the public fitter.
void tiny_fixed_r4_probabilities() {
    for (const auto datatype : {aioi::Datatype::dna, aioi::Datatype::aa}) {
        const bool dna = datatype == aioi::Datatype::dna;
        auto fit = [&](const aioi::Tree& tree, bool include, std::vector<double> rates,
                       std::vector<double> weights) {
            aioi::ValidationReport report;
            report.reconciliation = "none";
            report.model = aioi::parse_model(dna ? "GTR+R4" : "LG+R4",datatype);
            auto& al = report.alignment;
            al.datatype = datatype;
            al.columns = al.sites = 64 + static_cast<unsigned>(include);
            const auto missing = (std::uint64_t{1} << (dna ? 4 : 20)) - 1;
            for (unsigned tip = 0; tip < 502; ++tip) {
                auto& row = al.masks["t" + std::to_string(tip)];
                if (include) row.push_back(tip == 0 ? 1 : tip < 3 ? 2 : missing);
                for (unsigned site = 0; site < 64; ++site)
                    row.push_back(tip >= 3 && tip < 9 && (site & (1U << (tip - 3))) ? 2 : 1);
            }
            aioi::SubstitutionParameters p;
            p.free_rate_weights = std::move(weights);
            p.free_rate_rates = std::move(rates);
            aioi::SequenceLikelihood seq(al,aioi::make_substitution(report.model,datatype,p),true,true);
            seq.enable_model_fit_pattern_classes();
            aioi::SearchModel search{seq};
            aioi::DtlParameters dtl;
            std::unique_ptr<aioi::ReconciliationBackend> recon;
            aioi::ParameterEstimator estimator(report,{},"uniform",true,false,p,dtl,recon,search);
            aioi::JointScore score;
            score.sequence = -std::numeric_limits<double>::infinity();
            score.update_objective();
            std::size_t count = 0;
            estimator.fit_sequence(tree,score,count,1);
            if (count != 1) throw std::runtime_error("Unexpected fixed-model regression evaluation count");
            return std::tuple{score.sequence,aioi::make_substitution(report.model,datatype,p),
                              seq.model_fit_pattern_classes_used()};
        };
        auto tree = [&](std::string first, std::string second) {
            return aioi::parse_newick("(((t0:0,t1:"+first+"):0,t2:"+second+"):0,"+subtree(3,502)+");",false);
        };
        const std::vector<double> equal(4,1.);
        const auto [calibration,initial,active] = fit(tree(".1",".2"),false,equal,equal);
        if (!active) continue;
        const auto tiny = tree("1e-16","5e-324");
        // Three zero-rate categories isolate the single positive category.
        // The last profile checks the full mixture at unequal positive rates.
        for (unsigned profile = 0; profile < 5; ++profile) {
            std::vector<double> rates = {0.,0.,0.,1.};
            std::vector<double> weights = {1.,1.,1.,static_cast<double>(profile+1)};
            if (profile == 4) {rates = {.13,.6,1.,2.7}; weights = {.2,.3,.15,.35};}
            const auto [with,model,on] = fit(tiny,true,rates,weights);
            const auto [without,other,enabled] = fit(tiny,false,rates,weights);
            if (!on || !enabled || model.q != other.q || model.rates != other.rates)
                throw std::runtime_error("Fixed-model controls selected different parameters");
            double moment = 0.;
            for (std::size_t i = 0; i < model.rates.size(); ++i)
                moment += model.weights[i] * model.rates[i] * model.rates[i];
            // With equal DNA exchangeabilities this is F81, Q_AC = pi_C/mu.
            // The LG Q_AR below is obtained directly from the published table,
            // normalized to unit mean rate with 70-digit decimal arithmetic.
            const auto& pi = model.frequencies;
            const double q = dna ? pi[1] / (1 - std::inner_product(pi.begin(),pi.end(),pi.begin(),0.))
                                 : 0.0237800836188452475;
            const double expected = std::log(pi[0]) + 2 * std::log(q) + std::log(1e-16)
                + std::log(std::numeric_limits<double>::denorm_min()) + std::log(moment);
            if (!std::isfinite(with) || !std::isfinite(without) || std::abs((with-without)-expected)>1e-8)
                throw std::runtime_error("Fixed-model tiny-branch mixture differs from its analytic probability");
        }
        const auto [impossible,zero_model,enabled] = fit(tree("0","0"),true,equal,equal);
        if (impossible != -std::numeric_limits<double>::infinity())
            throw std::runtime_error("A conflicting zero-length site received positive probability");
    }
}

void fixed_r4_parameter_trials() {
    constexpr unsigned tips = 1000;
    for (const auto datatype : {aioi::Datatype::dna, aioi::Datatype::aa}) {
        aioi::ValidationReport report;
        auto& alignment = report.alignment;
        alignment.datatype = datatype;
        alignment.columns = alignment.sites = 75;
        const unsigned states = datatype == aioi::Datatype::dna ? 4 : 20;
        std::mt19937 rng(44039);
        for (unsigned tip = 0; tip < tips; ++tip) {
            auto& row = alignment.masks["t" + std::to_string(tip)];
            for (unsigned site = 0; site < alignment.sites; ++site) {
                const unsigned state = tip % 8 ? (site + tip / 8) % states : rng() % states;
                auto mask = std::uint64_t{1} << state;
                if ((tip + site) % 71 == 0) mask |= std::uint64_t{1} << ((state + 1) % states);
                row.push_back(mask);
            }
        }
        report.model = aioi::parse_model(states == 4 ? "GTR+R4" : "LG+R4", datatype);
        report.reconciliation = "none";
        aioi::SubstitutionParameters parameters;
        parameters.free_rate_rates = {0, .25, .25, 1.};
        parameters.free_rate_weights = {1, 2, 3, 1};
        auto model = aioi::make_substitution(report.model, datatype, parameters);
        aioi::SequenceLikelihood sequence(alignment, model, true, true);
        if (sequence.pattern_count() < 64) throw std::runtime_error("Model fit needs at least 64 site patterns");
        aioi::SearchModel search{sequence};
        aioi::DtlParameters rates;
        std::unique_ptr<aioi::ReconciliationBackend> no_reconciliation;
        aioi::ParameterEstimator estimator(report, {}, "uniform", true, false, parameters,
                                          rates, no_reconciliation, search);
        auto tree = aioi::parse_newick(subtree(0, tips) + ";", false);
        // Revisit a sister after more than 64 distinct tips have been read.
        // The same edge profile must also agree with a full traversal when
        // the two observations are reassigned between distant cherries.
        std::vector<aioi::NodeId> cherries;
        for (auto id : aioi::postorder(tree)) {
            const auto& children = tree.nodes[id].children;
            if (children.size() == 2 && tree.nodes[children[0]].leaf() && tree.nodes[children[1]].leaf())
                cherries.push_back(id);
        }
        aioi::SequenceLikelihood independent(alignment, model, false);
        for (unsigned round = 0; round < 2; ++round) {
            if (round) std::swap(tree.nodes[tree.nodes[cherries.front()].children[0]].label,
                                 tree.nodes[tree.nodes[cherries.back()].children[1]].label);
            const double reference = independent.evaluate(tree);
            near(sequence.evaluate(tree), reference);
            for (unsigned i = 0; i < 73; ++i) {
                const auto parent = cherries.at((i % 72) * 5);
                const auto edge = tree.nodes[parent].children[round];
                const auto length = tree.nodes[edge].length;
                const auto profile = sequence.edge_likelihood(tree, edge);
                near(profile.evaluate(*length), reference);
                if (i == 72) {
                    tree.nodes[edge].length = .071;
                    near(profile.evaluate(.071), independent.evaluate(tree));
                    tree.nodes[edge].length = length;
                }
            }
        }
        for (unsigned topology = 0; topology < 2; ++topology) {
            if (topology) {
                aioi::NniCandidates candidates(tree);
                if (!candidates.next()) throw std::runtime_error("Missing test NNI");
                tree = candidates.tree();
                tree.nodes[tree.nodes[tree.root].children.front()].length = 1e-10;
            }
            auto score = aioi::score_tree(tree, sequence, nullptr, 0);
            std::size_t used = 0;
            const bool complete = estimator.fit_sequence(tree, score, used, 7, true);
            if (complete || used != 7) throw std::runtime_error("Unexpected R4 model fit work");
            aioi::SequenceLikelihood fresh(alignment, aioi::make_substitution(report.model, datatype, parameters), false);
            near(score.sequence, fresh.evaluate(tree));
            if (score.sequence != sequence.evaluate(tree))
                throw std::runtime_error("Retained R4 fit changed the native log likelihood");
        }
    }
}
// Within a single fit, sparse patterns can reach the root without
// rescaling while dense patterns require many normalizations. Check the
// mixed root reduction against a fresh, independently scaled traversal.
void mixed_gtr_fit_scales() {
    constexpr unsigned tips=128;
    const auto tree=aioi::parse_newick(subtree(0,tips)+";",false);
    aioi::ValidationReport report;
    report.reconciliation="none";
    auto& al=report.alignment;
    al.datatype=aioi::Datatype::dna;
    report.model=aioi::parse_model("GTR+R4",al.datatype);
    al.columns=al.sites=96;
    std::mt19937 gen(351);
    for(unsigned tip=0;tip<tips;++tip) {
        auto& row=al.masks["t"+std::to_string(tip)];
        for(unsigned site=0;site<al.sites;++site) {
            const unsigned observed=site%3==0?2:site%3==1?16:tips;
            row.push_back((tip+site)%tips<observed ? std::uint64_t{1}<<(gen()%4) : 15u);
        }
    }
    aioi::SubstitutionParameters p;
    p.free_rate_rates={.01,.2,1.,3.};
    p.free_rate_weights={.1,.2,.3,.4};
    aioi::SequenceLikelihood seq(al,aioi::make_substitution(report.model,al.datatype,p),true,true);
    seq.set_model_fit_workers(4);
    seq.enable_model_fit_pattern_classes();
    aioi::SearchModel search{seq};
    aioi::DtlParameters dtl;
    std::unique_ptr<aioi::ReconciliationBackend> recon;
    aioi::ParameterEstimator estimator(report,{},"uniform",true,false,p,dtl,recon,search);
    auto score=aioi::score_tree(tree,seq,nullptr,0);
    std::size_t used=0;
    if(!estimator.fit_sequence(tree,score,used,4096,true))
        throw std::runtime_error("Incomplete mixed FreeRate model fit");
    aioi::SequenceLikelihood fresh(al,aioi::make_substitution(report.model,al.datatype,p),false);
    near(score.sequence,fresh.evaluate(tree));
}
// An uneven division of four categories exercises the two-category worker.
// Zero and repeated rates, ambiguity and zero-length edges must preserve the serial fit.
void parallel_fixed_r4_trials(unsigned tips,unsigned sites,bool adaptive_classes,bool varied=false) {
    auto tree = aioi::parse_newick(subtree(0, tips) + ";", false);
    if (varied) {
        for (auto id : aioi::postorder(tree))
            if (id != tree.root) tree.nodes[id].length = .001 + .0001 * (id % 3001);
    }
    tree.nodes[tree.nodes[tree.root].children.front()].length = 0.;
    for (auto datatype : {aioi::Datatype::dna, aioi::Datatype::aa}) {
        aioi::ValidationReport report;
        report.alignment.datatype = datatype;
        report.alignment.columns = report.alignment.sites = sites;
        const unsigned states = datatype == aioi::Datatype::dna ? 4 : 20;
        report.model = aioi::parse_model(states == 4 ? "GTR+R4" : "LG+R4", datatype);
        report.reconciliation = "none";
        std::mt19937 rng(52237);
        for (unsigned tip = 0; tip < tips; ++tip) {
            auto& row = report.alignment.masks["t" + std::to_string(tip)];
            for (unsigned site = 0; site < report.alignment.sites; ++site) {
                auto mask = std::uint64_t{1} << (rng() % states);
                if ((tip + site) % 7 == 0) mask |= 1;
                if (varied && (tip + site) % 11 == 0) mask = (std::uint64_t{1} << states) - 1;
                row.push_back(mask);
            }
        }
        std::string reference;
        for (unsigned workers : {1u, 3u, 8u}) {
            aioi::SubstitutionParameters parameters;
            parameters.free_rate_rates = {0., .25, .25, 2.};
            parameters.free_rate_weights = {1., 2., 3., 1.};
            auto model = aioi::make_substitution(report.model, datatype, parameters);
            aioi::SequenceLikelihood sequence(report.alignment, model, true, true);
            sequence.set_model_fit_workers(workers);
            if(adaptive_classes) sequence.enable_model_fit_pattern_classes();
            aioi::SearchModel search{sequence};
            aioi::DtlParameters rates;
            std::unique_ptr<aioi::ReconciliationBackend> reconciliation;
            aioi::ParameterEstimator estimator(report, {}, "uniform", true, false, parameters, rates, reconciliation, search);
            auto score = aioi::score_tree(tree, sequence, nullptr, 0);
            std::size_t used = 0;
            if (estimator.fit_sequence(tree, score, used, 5, true) || used != 5)
                throw std::runtime_error("Unexpected fixed R4 parallel trial count");
            if(adaptive_classes) {
                aioi::SequenceLikelihood fresh(report.alignment,aioi::make_substitution(report.model,datatype,parameters),false);
                near(score.sequence,fresh.evaluate(tree));
                const unsigned expected = (tips >= 8192 && sites >= 128 && workers == 8)
                                              ? 8u : std::min(workers, 4u);
                if (sequence.model_fit_pattern_classes_used() && sequence.model_fit_workers_used() != expected)
                    throw std::runtime_error("Adaptive FreeRate fit did not use the requested category workers");
            }
            std::string state;
            add(state, score.sequence);
            add(state, parameters.frequencies);
            add(state, parameters.exchangeabilities);
            add(state, parameters.free_rate_rates);
            add(state, parameters.free_rate_weights);
            if (workers == 1) reference = state;
            else if (state != reference) throw std::runtime_error("Parallel fixed R4 model differs from serial fit");
        }
    }
}
void warm_r4_trials(aioi::Datatype datatype) {
    using namespace aioi;
    constexpr unsigned tips=8192;
    const bool dna=datatype==Datatype::dna;
    const unsigned sites=dna ? 1536 : 768;
    const auto tree=parse_newick(subtree(0,tips)+";",false);
    ValidationReport report;
    report.reconciliation="DTLX";
    report.dtl_mode="undated";
    report.model=parse_model(dna ? "GTR+R4" : "LG+R4",datatype);
    auto& al=report.alignment;
    al.datatype=datatype;
    al.sites=al.columns=sites;
    // Keep the real global pattern count with few distinct subtree classes.
    for(unsigned i=0;i<tips;++i) {
        auto& row=al.masks["t"+std::to_string(i)];
        row.assign(sites,1);
        if(i<11) for(unsigned j=0;j<sites;++j) row[j]=(j>>i)&1 ? 2 : 1;
    }
    SubstitutionParameters start;
    start.free_rate_rates={.1,.25,.5,1.};
    start.free_rate_weights={1.,2.,3.,1.};
    if(dna) start.frequencies={.19,.26,.24,.31};
    const auto initial=make_substitution(report.model,datatype,start);
    SequenceLikelihood seq(al,initial,true,true);
    if(seq.pattern_count()!=sites || seq.backend()!="aioi-native-double-shared")
        throw std::runtime_error("Missing native warm FreeRate fixture");
    const double incumbent=seq.evaluate(tree);
    SearchModel search{seq};
    DtlParameters rates;
    std::unique_ptr<ReconciliationBackend> backend;
    enum class Mode {warm,cutoff,imported,cpu,memory,control};
    const bool eligible=detail::warm_r4_trial_environment() && !std::getenv("AIOI_FIT_TRIALS");
    auto run=[&](unsigned workers,unsigned budget,Mode mode=Mode::warm) {
        seq.set_model_fit_workers(workers);
        seq.set_substitution(initial);
        auto p=start;
        ParameterEstimator estimator(report,{},"uniform",true,false,p,rates,backend,search);
        JointScore score;
        score.sequence=incumbent;
        score.reconciliation=-13.;
        score.update_objective();
        // A deterministic wall deadline trips between the two ordered commits.
        static std::size_t used;
        used=7;
        std::optional<detail::CpuBudget> limit;
        if(mode==Mode::cutoff)
            limit.emplace(std::nullopt,detail::process_cpu_seconds,1.,[]{return static_cast<double>(used);});
        if(mode==Mode::cpu) limit.emplace(3600.);
        std::optional<MemoryBudget> memory;
        if(mode==Mode::memory) {
            MemoryPlan plan;
            plan.limit=std::numeric_limits<std::size_t>::max();
            plan.block_patterns=sites;
            memory.emplace(plan);
        }
        TimingSession timing(true);
        const auto complete=estimator.fit_sequence(tree,score,used,7+budget,mode==Mode::imported,false);
        const auto committed=mode==Mode::cutoff ? 1u : budget;
        if(complete || used!=7+committed || !std::isfinite(score.sequence) || score.objective!=score.sequence-13.)
            throw std::runtime_error("Warm FreeRate trial accounting changed");
        const auto calls=[&](TimingPhase phase) {return timing.phases()[static_cast<std::size_t>(phase)].calls;};
        const auto pairs=calls(TimingPhase::fit_trial_dispatch);
        const auto expected=eligible && workers==8 && (mode==Mode::warm || mode==Mode::cutoff)
                              ? (mode==Mode::cutoff ? 1u : budget/2) : 0u;
        const auto physical=pairs && mode==Mode::cutoff ? 2u : committed;
        if((pairs!=expected && (pairs || detail::available_workspace_bytes()>=(1ULL<<30))) ||
           (pairs && (seq.model_fit_workers_used()!=8 || !seq.model_fit_pattern_classes_used() ||
                      calls(TimingPhase::fit_band_dispatch)!=physical)) ||
           calls(TimingPhase::sequence_evaluate)!=physical)
            throw std::runtime_error("Warm FreeRate pair dispatch or physical score count changed");
        if(workers==8 && (mode==Mode::cutoff || (mode==Mode::warm && budget==2)))
            near(seq.evaluate(tree),score.sequence);
        std::string result;
        add(result,score.sequence);
        add(result,p.frequencies);
        add(result,p.exchangeabilities);
        add(result,p.free_rate_rates);
        add(result,p.free_rate_weights);
        return result;
    };
    const auto original=run(8,0), first=run(4,1), pair=run(4,2);
    const unsigned gradient_and_step=dna ? 29 : 13;
    // On DNA, only the second lane improves the incumbent.
    if((dna && (first!=original || pair==original)) ||
       run(8,1)!=first || run(8,5,Mode::cutoff)!=first || run(8,2)!=pair ||
       run(4,5)!=run(8,5) || run(4,gradient_and_step)!=run(8,gradient_and_step) ||
       run(4,2,Mode::imported)!=run(8,2,Mode::imported) || run(8,2,Mode::cpu)!=pair)
        throw std::runtime_error("Warm FreeRate pair changed the best ordered prefix");
    if(dna && run(8,2,Mode::memory)!=pair)
        throw std::runtime_error("Memory-limited FreeRate fit changed the accepted model");
    report.reconciliation="DTL";
    run(8,2,Mode::control);
    report.reconciliation="DTLX";
    seq.enable_model_fit_pattern_classes();
    run(8,2,Mode::control);
}

void compact_gradient_trials(aioi::Datatype datatype,unsigned tips) {
    using namespace aioi;
    const auto tree=parse_newick(subtree(0,tips)+";",false);
    ValidationReport report;
    auto& data=report.alignment;
    data.datatype=datatype;
    data.columns=data.sites=501;
    const bool dna=datatype==Datatype::dna;
    report.model=parse_model(dna?"GTR+R4":"LG+R4",datatype);
    report.reconciliation="none";
    std::mt19937 rng(52237);
    for(unsigned tip=0;tip<tips;++tip) {
        auto& row=data.masks["t"+std::to_string(tip)];
        for(unsigned site=0;site<data.sites;++site)
            row.push_back(std::uint64_t{1}<<(rng()%(dna?4:20)));
        row.back()=row.front();
    }
    auto run=[&](unsigned workers) {
        SubstitutionParameters p;
        SequenceLikelihood seq(data,make_substitution(report.model,datatype,p),true,true);
        if(seq.pattern_count()!=500) throw std::runtime_error("Unexpected compact trial pattern count");
        seq.enable_model_fit_pattern_classes();
        seq.set_model_fit_workers(workers);
        SearchModel search{seq};
        DtlParameters rates;
        std::unique_ptr<ReconciliationBackend> rec;
        ParameterEstimator fit(report,{},"uniform",true,false,p,rates,rec,search);
        auto score=score_tree(tree,seq,nullptr,0);
        std::string state;
        auto check=[&](bool initial,bool limited) {
            TimingSession timing(true);
            std::size_t used=0;
            // Two screening scores (or an unbatched first pair on refit),
            // two ordered pairs and an odd scalar tail.
            if(fit.fit_sequence(tree,score,used,7,initial) || used!=7 || !std::isfinite(score.sequence))
                throw std::runtime_error("Compact trial budget stop changed");
            const bool paired=workers==8 && !limited && detail::compact_trial_environment();
            const auto calls=[&](TimingPhase phase) { return timing.phases()[static_cast<std::size_t>(phase)].calls; };
            if((paired || seq.model_fit_pattern_classes_used()) &&
               (calls(TimingPhase::fit_trial_dispatch)!=(paired?2u:0u) ||
                calls(TimingPhase::sequence_evaluate)!=7 || calls(TimingPhase::native_prepare)!=28 ||
                timing.json().find(paired?"\"threads\":8,":"\"threads\":4,")==std::string::npos ||
                seq.model_fit_workers_used()!=(paired?8u:4u)))
                throw std::runtime_error("Wrong compact gradient dispatch or worker accounting");
            add(state,score.sequence);add(state,seq.evaluate(tree));
            add(state,p.frequencies);add(state,p.exchangeabilities);
            add(state,p.free_rate_rates);add(state,p.free_rate_weights);
        };
        { const detail::CpuBudget limit(3600.); check(false,true); }
        check(true,false);
        check(false,false);
        return state;
    };
    if(run(4)!=run(8)) throw std::runtime_error("Paired compact gradients changed the four-worker fit");
}
void deep_edge_profiles() {
    constexpr unsigned tips = 1000;
    auto newick = subtree(0, 875);
    for (unsigned i = 875; i < tips; ++i)
        newick = "(" + newick + ",t" + std::to_string(i) + ":0.08):0.06";
    auto tree = aioi::parse_newick(newick + ";", false);
    aioi::Alignment alignment;
    alignment.datatype = aioi::Datatype::dna;
    alignment.columns = alignment.sites = 71;
    std::mt19937 rng(17713);
    for (unsigned i = 0; i < tips; ++i) {
        auto& row = alignment.masks["t" + std::to_string(i)];
        for (unsigned site = 0; site < alignment.sites; ++site)
            row.push_back(std::uint64_t{1} << (rng() % 4));
    }
    const auto model = aioi::make_substitution(aioi::parse_model("GTR+R4", alignment.datatype), alignment.datatype);
    aioi::SequenceLikelihood shared(alignment, model, true, true), independent(alignment, model, false);
    if (shared.pattern_count() < 64) throw std::runtime_error("Deep edge test has too few patterns");
    // Revisit the deepest tip after traversing other paths and changing their lengths.
    aioi::EdgeLikelihood held;
    double original = 0;
    for (const std::string label : {"t0", "t110", "t999", "t976", "t0"}) {
        const auto it = std::find_if(tree.nodes.begin(), tree.nodes.end(), [&](const auto& n) { return n.label == label; });
        if (it == tree.nodes.end()) throw std::runtime_error("Missing deep-tree test tip");
        const auto edge = static_cast<aioi::NodeId>(it - tree.nodes.begin());
        const auto profile = shared.edge_likelihood(tree, edge);
        if (held.coefficients.empty()) { held = profile; original = held.evaluate(.11); }
        const double length = it->length.value_or(.1) * .7;
        it->length = length;
        near(profile.evaluate(length), independent.evaluate(tree));
        near(shared.evaluate(tree), independent.evaluate(tree));
        if (held.evaluate(.11) != original) throw std::runtime_error("Previously returned edge profile changed");
    }
    aioi::SearchModel search{shared};
    aioi::SearchOptions options;
    options.max_evaluations = 100;
    const auto fitted = aioi::search_joint(tree, search, options);
    if (!fitted.budget_exhausted || fitted.branch_updates == 0)
        throw std::runtime_error("Deep branch sweep did not exercise a budgeted length update");
    near(fitted.score.sequence, independent.evaluate(fitted.tree));
}
void large_root_scale_accuracy() {
    constexpr unsigned count=4096;
    auto tree=aioi::parse_newick(subtree(0,count)+";",false);
    for(auto& node:tree.nodes) if(node.parent) node.length=.08;
    aioi::Alignment a;a.datatype=aioi::Datatype::dna;a.sites=a.columns=512;
    for(unsigned k=0;k<count;++k)
        a.masks["t"+std::to_string(k)].assign(a.sites,1u<<(k%4));
    const auto model=aioi::make_substitution(aioi::parse_model("GTR+R4",a.datatype),a.datatype);
    aioi::SequenceLikelihood fresh(a,model,false),cached(a,model,true,false);
    for(double length:{.08,.11}) {
        tree.nodes[tree.nodes[tree.root].children.front()].length=length;
        const double reference=aioi::reference_sequence_log_likelihood(tree,fresh.compressed_patterns(),model);
        for(const auto score:{fresh.evaluate(tree),cached.evaluate(tree)})
            if(!(std::abs(score-reference)<=1e-7))
                throw std::runtime_error("Large-tree BEAGLE root scales failed independent scalar verification");
    }
}
void large_free_rate_branch_profiles() {
    constexpr unsigned tips=4096;
    const auto tree=aioi::parse_newick(subtree(0,tips)+";",false);
    for(auto [alphabet,sites,low]:{std::tuple{4u,129u,0.},{4u,520u,.125},{20u,129u,0.},{20u,513u,.125}}) {
        const bool dna=alphabet==4;
        aioi::Alignment a;
        a.datatype=dna?aioi::Datatype::dna:aioi::Datatype::aa;
        a.sites=a.columns=sites;
        std::mt19937 rng(42);
        for(unsigned i=0;i<tips;++i) {
            auto& row=a.masks["t"+std::to_string(i)];
            for(unsigned j=0;j<sites;++j) {
                // Distinct site patterns with many identical local subtrees.
                const auto state=i%32==31?rng()%alphabet:(i+j%4)%alphabet;
                row.push_back((j+i)%47==0?(1u<<alphabet)-1u:1u<<state);
            }
        }
        aioi::SubstitutionParameters p;
        p.free_rate_rates={low,.5,1.,2.5-low};
        p.free_rate_weights={.25,.25,.25,.25};
        const auto model=aioi::make_substitution(aioi::parse_model(dna?"GTR+R4":"LG+R4",a.datatype),a.datatype,p);
        auto run=[&](unsigned workers) {
            aioi::SequenceLikelihood seq(a,model,true,true);
            if(dna && sites==520) aioi::detail::enable_gtr_branch_root_fold(seq);
            if(seq.pattern_count()!=sites) throw std::runtime_error("Expected distinct large-tree site patterns");
            seq.set_model_fit_workers(workers);
            aioi::SearchModel search{seq};
            aioi::SearchOptions options;
            options.max_evaluations=256;
            options.max_rounds=1;
            return aioi::search_joint(tree,search,options);
        };
        const auto serial=run(1),parallel=run(8);
        if(!serial.branch_updates || serial.branch_updates!=parallel.branch_updates ||
           serial.evaluations!=parallel.evaluations || serial.trace!=parallel.trace ||
           serial.score.sequence!=parallel.score.sequence ||
           aioi::canonical_newick(serial.tree)!=aioi::canonical_newick(parallel.tree))
            throw std::runtime_error("Eight-worker FreeRate branch profiles changed a large-tree fit");
    }
}
// Exercise a full-pattern forest with unequal subtrees, repeated classes,
// gaps and a final partial group. Reuse the same estimator for a refit.
void forest_trials(aioi::Datatype datatype) {
    constexpr unsigned tips=8192;
    const bool dna=datatype==aioi::Datatype::dna;
    // No single subtree spans 36 to 64% of tips. The odd LG width also
    // exceeds the Apple independent-gradient threshold.
    const unsigned sites=dna?521:641;
    auto tree=aioi::parse_newick("("+subtree(0,2600)+","+subtree(2600,tips)+");",false);
    for(auto id:aioi::postorder(tree))
        if(id!=tree.root) tree.nodes[id].length=id%257==0?0.:.001+.0001*(id%1307);
    aioi::ValidationReport report;
    report.alignment.datatype=datatype;
    report.alignment.columns=report.alignment.sites=sites;
    report.model=aioi::parse_model(dna?"GTR+R4":"LG+R4",report.alignment.datatype);
    report.reconciliation="none";
    std::mt19937 rng(52237);
    for(unsigned i=0;i<tips;++i) {
        auto& row=report.alignment.masks["t"+std::to_string(i)];
        for(unsigned j=0;j<sites;++j) {
            if(dna) {
                const auto state=i%17==0?rng()%4:(i+j)%4;
                row.push_back((i+j)%29==0?15u:(i+j)%31==0?5u:1u<<state);
            } else {
                const auto state=i%113==0?rng()%20:(i+j%11)%20;
                row.push_back((i+j%11)%29==0?0xfffffu:(i+j%11)%31==0?5u:1u<<state);
            }
        }
    }
    auto run=[&](unsigned workers) {
        aioi::SubstitutionParameters p;
        p.free_rate_rates={dna ? .125 : 0.,.5,.5,2.5};
        p.free_rate_weights={1.,2.,3.,1.};
        const auto model=aioi::make_substitution(report.model,report.alignment.datatype,p);
        aioi::SequenceLikelihood seq(report.alignment,model,true,true);
        if(seq.pattern_count()!=sites) throw std::runtime_error("Expected distinct FreeRate fit patterns");
        seq.enable_model_fit_pattern_classes();
        seq.set_model_fit_workers(workers);
        aioi::SearchModel search{seq};
        aioi::DtlParameters rates;
        std::unique_ptr<aioi::ReconciliationBackend> rec;
        aioi::ParameterEstimator fit(report,{},"uniform",true,false,p,rates,rec,search);
        auto score=aioi::score_tree(tree,seq,nullptr,0);
        std::string state;
        for(bool initial:{true,false}) {
            std::size_t used=0;
            if(fit.fit_sequence(tree,score,used,7,initial) || used!=7 || !std::isfinite(score.sequence))
                throw std::runtime_error("Unexpected FreeRate forest budget stop");
            if(seq.model_fit_pattern_classes_used() && seq.model_fit_workers_used()!=workers)
                throw std::runtime_error("Unexpected FreeRate forest worker count");
            add(state,score.sequence);
            add(state,p.frequencies);
            add(state,p.exchangeabilities);
            add(state,p.free_rate_rates);
            add(state,p.free_rate_weights);
        }
        // Screening can displace tied rates. Probe them directly with a
        // zero category and a short edge, without a screening pass.
        auto changed=tree;
        changed.nodes[changed.nodes[changed.root].children.front()].length=1e-11;
        p.free_rate_rates={0.,.25,.25,1.};
        seq.set_substitution(aioi::make_substitution(report.model,datatype,p));
        score.sequence=-std::numeric_limits<double>::infinity();
        score.update_objective();
        std::size_t used=0;
        if(fit.fit_sequence(changed,score,used,1) || used!=1 || !std::isfinite(score.sequence))
            throw std::runtime_error("Unexpected single-probe FreeRate stop");
        add(state,score.sequence);
        add(state,p.free_rate_rates);
        add(state,p.free_rate_weights);
        return state;
    };
    const auto serial = run(1);
    if(serial!=run(8)) throw std::runtime_error("Parallel FreeRate forest changed the fitted state");
    // Four DNA workers each traverse the whole tree without a frontier.
    // Compare both deferred and warm fits with the ordinary four-rate rows.
    if(dna && serial!=run(4)) throw std::runtime_error("Single-band GTR fit changed the fitted state");

    // Give two tied identity categories nonempty intersections at the root.
    // Include a duplicated pattern, a multi-state intersection and a late
    // conflict. The compressed row count still crosses several 128-row tiles.
    const auto high = std::uint64_t{1} << (dna ? 3 : 19);
    const auto missing = 2*high - 1;
    for (unsigned tip = 0; tip < tips; ++tip) {
        auto& row = report.alignment.masks.at("t"+std::to_string(tip));
        row.push_back(missing);
        row.push_back(tip % 3 ? high : missing);
        row.push_back(tip % 5 ? high | 1 : missing);
        row.push_back(tip + 1 == tips ? 1 : high);
        row.push_back(missing);
    }
    report.alignment.sites += 5;
    report.alignment.columns += 5;
    auto probe = [&](unsigned workers) {
        aioi::SubstitutionParameters p;
        if (dna) {
            p.frequencies = {.17, .23, .29, .31};
            p.exchangeabilities = {.7, 2.1, .4, 1.3, 3.2, 1.};
        }
        p.free_rate_rates = {0., 0., .25, 1.};
        p.free_rate_weights = {2., 3., 1., 1.};
        aioi::SequenceLikelihood seq(report.alignment, aioi::make_substitution(report.model, datatype, p), true, true);
        seq.enable_model_fit_pattern_classes();
        seq.set_model_fit_workers(workers);
        if (seq.pattern_count() != sites + 4) throw std::runtime_error("Unexpected identity probe patterns");
        aioi::SearchModel search{seq};
        aioi::DtlParameters rates;
        std::unique_ptr<aioi::ReconciliationBackend> rec;
        aioi::ParameterEstimator fit(report, {}, "uniform", true, false, p, rates, rec, search);
        std::string state;
        for (double length : {1e-11, 0x1p-900}) {
            auto trial = tree;
            trial.nodes[trial.nodes[trial.root].children.back()].length = length;
            aioi::JointScore score;
            score.sequence = -std::numeric_limits<double>::infinity();
            score.update_objective();
            std::size_t used = 0;
            if (fit.fit_sequence(trial, score, used, 1) || used != 1 || !std::isfinite(score.sequence) ||
                p.free_rate_rates[0] != 0 || p.free_rate_rates[1] != 0)
                throw std::runtime_error("Identity probe lost a category or budget stop");
            if (dna && aioi::detail::warm_r4_trial_environment() &&
                (!seq.model_fit_pattern_classes_used() || seq.model_fit_workers_used() != workers))
                throw std::runtime_error("GTR probe missed the requested class workers");
            add(state, score.sequence);
            add(state, p.free_rate_weights);
        }
        return state;
    };
    const auto ordinary = probe(1);
    if (ordinary != probe(8)) throw std::runtime_error("FreeRate identity or log fallback changed the fit");
    if (dna && ordinary != probe(4)) throw std::runtime_error("Single-band GTR identity or log fallback changed the fit");
}
void large_dna_topology_pattern_pairs() {
    constexpr unsigned tips=4096,sites=256;
    auto tree=aioi::parse_newick(subtree(0,tips)+";",false);
    for(auto& node:tree.nodes) if(node.parent) node.length=.08;
    aioi::Alignment alignment;
    alignment.datatype=aioi::Datatype::dna;
    alignment.sites=alignment.columns=sites;
    std::mt19937 rng(2052);
    for(unsigned tip=0;tip<tips;++tip) {
        auto& masks=alignment.masks["t"+std::to_string(tip)];
        masks.resize(sites);
        for(auto& mask:masks) mask=1u<<(rng()%4);
        masks[0]=1u;
    }
    const auto model=aioi::make_substitution(aioi::parse_model("GTR+R4",alignment.datatype),alignment.datatype);
    aioi::SequenceLikelihood cached(alignment,model,true,true),serial(alignment,model,true,true),full(alignment,model,false);
    if(cached.pattern_count()!=sites)
        throw std::runtime_error("Topology fixture must preserve its global patterns");
    for(const unsigned workers:{4,16}) {
        cached.set_model_fit_workers(workers);
        aioi::NniCandidates nni(tree);
        for(unsigned i=0;i<12;++i) {
            if(!nni.next()) throw std::runtime_error("Missing large-tree NNI candidate");
            const auto value=cached.evaluate(nni.view());
            if(value!=serial.evaluate(nni.view()))
                throw std::runtime_error("Parallel NNI changed the ordered sequence likelihood");
            near(value,full.evaluate(nni.tree()));
        }
#if defined(__x86_64__) && (defined(__GNUC__) || defined(__clang__))
        if(cached.branch_rescore_workers_used()!=4)
            throw std::runtime_error("Eligible large-tree NNI did not use four site bands");
#endif
    }
    aioi::SprCandidates moves(tree,4);
    for(unsigned i=0;i<12;++i) {
        if(!moves.next()) throw std::runtime_error("Missing large-tree SPR candidate");
        near(cached.evaluate(moves.view()),full.evaluate(moves.tree()));
    }
    aioi::SequenceLikelihood cpu_cached(alignment,model,true,false);
    aioi::NniCandidates nni(tree);
    for(unsigned i=0;i<9;++i) {
        if(!nni.next()) throw std::runtime_error("Missing grouped-scale NNI candidate");
        if(i==2 || i==5) continue; // Leave a gap in the cached revisions.
        if(i==4 && cpu_cached.evaluate(tree)!=full.evaluate(tree))
            throw std::runtime_error("Ordinary scoring changed grouped scales");
        const auto view=nni.view();
        const double expected=full.evaluate(view.tree());
        if(cpu_cached.evaluate(view)!=expected || (i==1 && cpu_cached.evaluate(view)!=expected))
            throw std::runtime_error("Cached groups changed the ordered BEAGLE likelihood");
    }
}
void same_rescue(const aioi::SearchResult& a,const aioi::SearchResult& b) {
    if(a.trace!=b.trace || a.score.sequence!=b.score.sequence || a.score.objective!=b.score.objective ||
       a.score.reconciliation!=b.score.reconciliation || a.score.parameter_prior!=b.score.parameter_prior ||
       a.score.ascertainment_correction!=b.score.ascertainment_correction ||
       a.evaluations!=b.evaluations || a.evaluation_allowance!=b.evaluation_allowance ||
       a.accepted_moves!=b.accepted_moves || a.branch_updates!=b.branch_updates ||
       a.rescue_candidates!=b.rescue_candidates || a.root_moves!=b.root_moves || a.spr_moves!=b.spr_moves ||
       a.root_candidates!=b.root_candidates || a.root_eta_evaluations!=b.root_eta_evaluations ||
       a.topology_candidates!=b.topology_candidates || a.completed_neighborhoods!=b.completed_neighborhoods ||
       a.rounds!=b.rounds || a.completed_rounds!=b.completed_rounds ||
       a.budget_exhausted!=b.budget_exhausted || a.stop_reason!=b.stop_reason ||
       aioi::canonical_newick(a.tree)!=aioi::canonical_newick(b.tree))
        throw std::runtime_error("Parallel rescue changed the ordered search result");
}

void ordered_branch_rescue(unsigned tips,bool dna,bool spr,unsigned threads) {
    using namespace aioi;
    auto tree=parse_newick(subtree(0,tips)+";",false);
    Alignment alignment;
    alignment.datatype=dna?Datatype::dna:Datatype::aa;
    alignment.sites=alignment.columns=8;
    std::map<std::string,std::string> mapping;
    for(unsigned i=0;i<tips;++i) {
        const auto name="t"+std::to_string(i);
        auto& row=alignment.masks[name];
        row.assign(8,1u);
        if(spr) {
            if(i<6) row[i]=2u;
            if(i<3) row[6]=2u;
        } else if(i==0) row.front()=2u;
        mapping[name]=i<tips/2?"A":"B";
    }
    const auto species=parse_newick("(A,B);",true);
    QualityResult quality;
    for(const auto& label:species.leaf_labels()) quality.species[label].detection=.9;
    const auto substitution=make_substitution(parse_model(dna?"GTR+R4":"LG+R4",alignment.datatype),alignment.datatype);
    auto run=[&](unsigned workers,std::size_t cap) {
        TimingSession timing(true);
        SequenceLikelihood seq(alignment,substitution,true,true);
        if(dna) detail::enable_gtr_branch_root_fold(seq);
        seq.set_model_fit_workers(threads);
        UndatedDtl dtl(species,quality,mapping,{.1,0.,.2});
        SearchModel model{seq,spr?&dtl:nullptr};
        model.eta=spr?0.:.25;
        model.eta_precision=.5;
        model.eta_center=.2;
        SearchOptions options;
        options.max_evaluations=cap;
        options.max_rounds=spr?8:1;
        options.automatic_round_allowance=2048*tips;
        options.topology_moves=spr?"spr":"nni";
        options.spr_radius=2;
        options.root_search=spr?"all":"adaptive";
        options.spr_scoring_workers=workers;
        options.candidate_refinements=3;
        options.branch_iterations=3;
        auto result=search_joint(tree,model,options);
        if(seq.branch_rescore_workers_used()!=1 || result.spr_scoring_workers_used>workers)
            throw std::runtime_error("Rescue exceeded the worker request or modified the owner");
        const auto scopes=timing.counters()[static_cast<std::size_t>(TimingCounter::sequence_branch_scopes)];
        if(scopes<result.rescue_candidates+options.candidate_refinements)
            throw std::runtime_error("Lost ordered rescue branch timings");
        near(seq.evaluate(result.tree),result.score.sequence);
        return result;
    };
    constexpr std::size_t ample=2000000;
    const auto serial=run(1,ample);
    const auto parallel=run(threads,ample);
    // These tiny alignments never launch scan or site helpers. Only final
    // branch rescues can contribute to this concurrency on an ordered build.
#if defined(__aarch64__) && defined(__apple_build_version__) && __clang_major__==21 && \
    defined(NDEBUG) && defined(__OPTIMIZE__) && !defined(__FAST_MATH__)
    if(!__has_feature(address_sanitizer) && detail::available_workspace_bytes()>(2ULL<<30) &&
       parallel.spr_scoring_workers_used!=threads/detail::rescue_team_size)
        throw std::runtime_error("Eligible ordered rescue was not dispatched");
#endif
    if(serial.rescue_candidates<4 || !serial.root_candidates || !serial.branch_updates ||
       serial.budget_exhausted || serial.spr_scoring_workers_used!=1 ||
       (spr && (serial.evaluation_allowance>=ample || serial.topology_candidates<=2*(tips-2))))
        throw std::runtime_error("Missing materialized rescue candidates");
    same_rescue(serial,parallel);
    if(dna && !spr) {
        const auto cap=serial.evaluations-37;
        const auto partial=run(threads,cap);
        same_rescue(run(1,cap),partial);
        if(!partial.budget_exhausted || partial.stop_reason!="max-evaluations" || partial.rescue_candidates<2)
            throw std::runtime_error("Expected a partial final rescue candidate");
        const detail::CpuBudget deadline(std::nullopt,detail::process_cpu_seconds,3600.);
        const auto disabled=run(threads,ample);
        if(disabled.spr_scoring_workers_used!=1) throw std::runtime_error("Wall-limited rescue launched workers");
        same_rescue(serial,disabled);
    }
}

}
int main() {try {
    ordered_branch_rescue(400,true,true,8);
    ordered_branch_rescue(500,false,false,16);
    ordered_branch_rescue(1000,true,false,8);
    tiny_fixed_r4_probabilities();
    mixed_gtr_fit_scales();
    large_root_scale_accuracy();
    large_dna_topology_pattern_pairs();
    large_free_rate_branch_profiles();
    forest_trials(aioi::Datatype::dna);
    forest_trials(aioi::Datatype::aa);
    warm_r4_trials(aioi::Datatype::dna);
    warm_r4_trials(aioi::Datatype::aa);
    fixed_r4_parameter_trials();
    compact_gradient_trials(aioi::Datatype::dna,400);
    compact_gradient_trials(aioi::Datatype::aa,600);
    parallel_fixed_r4_trials(8192,16,false);
    parallel_fixed_r4_trials(127,67,true);
    parallel_fixed_r4_trials(253,67,true);
    parallel_fixed_r4_trials(499,67,true);
    parallel_fixed_r4_trials(500,129,true);
    parallel_fixed_r4_trials(502,67,true);
    parallel_fixed_r4_trials(1024,67,true);
    parallel_fixed_r4_trials(4096,67,true);
    // Mix single-state and missing tips with unequal transition matrices.
    // Odd class counts exercise the last row of a paired projection.
    parallel_fixed_r4_trials(4096,71,true,true);
    // Eight workers can divide a balanced tree at a subtree boundary
    // instead of constructing two overlapping site-class layouts.
    parallel_fixed_r4_trials(8192,129,true);
    deep_edge_profiles();
    constexpr unsigned tips=1000,sites=67;
    std::mt19937 rng(2026102309);
    const std::string alphabet="ARNDCQEGHILKMFPSTWYVBZX?-";
    std::string fasta;
    for(unsigned tip=0;tip<tips;++tip) {
        fasta+=">t"+std::to_string(tip)+"\n";
        for(unsigned site=0;site<sites;++site)
            fasta+=site%17==0?'A':alphabet[rng()%alphabet.size()];
        fasta+='\n';
    }
    const auto alignment=aioi::parse_fasta(fasta,"aa");
    if(aioi::compress_patterns(alignment).masks.size()<64)
        throw std::runtime_error("Large fixture must exercise subtree pattern classes");
    const auto original=aioi::parse_newick(subtree(0,tips)+";",false);
    for(const std::string model:{"LG+G4+I","WAG+G4+I"}) {
        auto tree=original;
        aioi::SubstitutionParameters params;params.gamma_shape=.45;params.invariant_fraction=.3;
        auto make=[&](const std::string& name) {return aioi::make_substitution(aioi::parse_model(name,aioi::Datatype::aa),aioi::Datatype::aa,params);};
        auto substitution=make(model);
        aioi::SequenceLikelihood likelihood(alignment,substitution,true,true);
        if(likelihood.backend()!="aioi-native-double-shared")
            throw std::runtime_error("Large test did not activate shared native root");
        for(unsigned phase=0;phase<9;++phase) {
            if(phase==1) {params.gamma_shape=1.23;params.invariant_fraction=.75;substitution=make(model);likelihood.set_substitution(substitution);}
            if(phase==2) {auto ids=aioi::postorder(tree);tree.nodes[ids[0]].length=0;tree.nodes[ids[5]].length=.61;}
            if(phase==3) {aioi::NniCandidates moves(tree);if(!moves.next()) throw std::runtime_error("Missing NNI");tree=moves.tree();}
            if(phase==4) {
                std::vector<aioi::NodeId> ids;for(auto id:aioi::postorder(tree)) if(tree.nodes[id].leaf()) ids.push_back(id);
                std::swap(tree.nodes[ids[0]].label,tree.nodes[ids[900]].label);
            }
            if(phase==5) {
                const auto previous=tree;std::vector<aioi::NodeId> permutation(tree.nodes.size());std::iota(permutation.begin(),permutation.end(),0);std::reverse(permutation.begin(),permutation.end());tree.root=permutation[previous.root];
                for(std::size_t i=0;i<previous.nodes.size();++i) {auto node=previous.nodes[i];if(node.parent) node.parent=permutation[*node.parent];for(auto& c:node.children)c=permutation[c];tree.nodes[permutation[i]]=std::move(node);}
            }
            if(phase==6) {likelihood.release_workspace();tree=original;}
            if(phase==7) {substitution=make(model[0]=='L'?"WAG+G4+I":"LG+G4+I");likelihood.set_substitution(substitution);}
            if(phase==8) {substitution=make(model);likelihood.set_substitution(substitution);}
            aioi::SequenceLikelihood independent(alignment,substitution,false);
            const double expected=independent.evaluate(tree);
            std::string bits;const auto value=likelihood.evaluate(tree);near(value,expected);add(bits,value);
            const auto ids=aioi::postorder(tree);
            for(auto edge:{ids.front(),ids[ids.size()/2],tree.nodes[tree.root].children.front()}) {
                auto profile=likelihood.edge_likelihood(tree,edge);
                for(const auto* v:{&profile.coefficients,&profile.log_scales,&profile.inside,&profile.outside,&profile.mixture_centers,&profile.category_scales}) add(bits,*v);
                near(profile.evaluate(*tree.nodes[edge].length),expected);
                for(double length:{0.,1e-12,.17,10.}) {add(bits,profile.evaluate(length));for(auto x:profile.derivatives(length))add(bits,x);}
            }
            if(phase==2) {
                auto edge=ids[2];const auto length=tree.nodes[edge].length;
                tree.nodes[edge].length=.71;add(bits,likelihood.evaluate(tree));
                tree.nodes[edge].length=length;near(likelihood.evaluate(tree),expected);
            }
            std::cout<<model<<' '<<phase<<' '<<bits.size()<<' '<<aioi::sha256(bits)<<'\n';
        }
        // Consecutive views use the partial traversal instead of checking every
        // row. Interleave a public tree to exercise the layout check on return.
        aioi::NniCandidates moves(tree);
        aioi::SequenceLikelihood independent(alignment,substitution,false);
        for(unsigned i=0;i<3;++i) {
            if(!moves.next()) throw std::runtime_error("Missing consecutive NNI");
            const double value=likelihood.evaluate(moves.view());
            near(value,independent.evaluate(moves.tree()));
            if(i==1) near(likelihood.evaluate(tree),independent.evaluate(tree));
        }
        near(likelihood.evaluate(tree),independent.evaluate(tree));
    }
    // FreeRate changes weights as well as rates and can have two zero-rate
    // components. Check both generations through the compact native path.
    aioi::SubstitutionParameters params;
    params.free_rate_rates={0,.25,.25,4};
    params.free_rate_weights={1,2,3,4};
    const auto free=aioi::parse_model("WAG+R4+I",aioi::Datatype::aa);
    auto substitution=aioi::make_substitution(free,aioi::Datatype::aa,params);
    aioi::SequenceLikelihood native(alignment,substitution,true,true);
    if(native.backend()!="aioi-native-double-shared")
        throw std::runtime_error("FreeRate fixture requires the shared native path");
    for(unsigned generation=0;generation<2;++generation) {
        aioi::SequenceLikelihood full(alignment,substitution,false);
        const double expected=full.evaluate(original);
        near(native.evaluate(original),expected);
        const auto edge=original.nodes[original.root].children.front();
        const auto profile=native.edge_likelihood(original,edge);
        near(profile.evaluate(*original.nodes[edge].length),expected);
        // Identical Q, categories and weights, with the FreeRate fast path
        // disabled. Edge coefficients expose rounding changes that can be
        // hidden when per-site values are summed into the root score.
        auto generic_model=substitution;
        generic_model.free_rate=false;
        aioi::SequenceLikelihood generic(alignment,generic_model,true,true);
        const auto reference=generic.edge_likelihood(original,edge);
        std::string fast_bits,reference_bits;
        add(fast_bits,native.evaluate(original));add(reference_bits,generic.evaluate(original));
        add(fast_bits,profile.coefficients);add(reference_bits,reference.coefficients);
        add(fast_bits,profile.inside);add(reference_bits,reference.inside);
        if(fast_bits!=reference_bits) throw std::runtime_error("FreeRate protein pruning changed the native arithmetic");
        if(generation==0) {
            params.free_rate_weights={4,3,2,1};
            substitution=aioi::make_substitution(free,aioi::Datatype::aa,params);
            native.set_substitution(substitution);
        }
    }
    // Large DNA FreeRate reuses partials for equal ordered child patterns.
    // Mixing ambiguity, constant columns, a relabelled tree and consecutive
    // NNIs checks both equality classes and cache invalidation.
    std::string dna_fasta;
    const std::string bases="ACGTRYN?";
    for(unsigned tip=0;tip<tips;++tip) {
        dna_fasta+=">t"+std::to_string(tip)+"\n";
        for(unsigned site=0;site<sites;++site)
            dna_fasta+=site==0?'A':bases[rng()%bases.size()];
        dna_fasta+='\n';
    }
    const auto dna=aioi::parse_fasta(dna_fasta,"dna");
    const auto dna_model=aioi::make_substitution(aioi::parse_model("GTR+R4",aioi::Datatype::dna),aioi::Datatype::dna,params);
    aioi::SequenceLikelihood shared_dna(dna,dna_model,true,true),full_dna(dna,dna_model,false);
    auto dna_tree=original;
    auto order=aioi::postorder(dna_tree);
    for(unsigned phase=0;phase<2;++phase) {
        near(shared_dna.evaluate(dna_tree),full_dna.evaluate(dna_tree));
        aioi::NniCandidates candidates(dna_tree);
        for(unsigned i=0;i<3;++i) {
            if(!candidates.next()) throw std::runtime_error("Missing DNA NNI candidate");
            near(shared_dna.evaluate(candidates.view()),full_dna.evaluate(candidates.tree()));
        }
        std::swap(dna_tree.nodes[order.front()].label,dna_tree.nodes[order[1]].label);
    }
    // A compact row stores a taxon's masks across model changes. Reassign
    // labels while switching models, then restore the original association.
    auto reassigned=original;
    auto a=std::find_if(reassigned.nodes.begin(),reassigned.nodes.end(),[](const auto& n){return n.label=="t0";});
    auto b=std::find_if(reassigned.nodes.begin(),reassigned.nodes.end(),[](const auto& n){return n.label=="t777";});
    std::swap(a->label,b->label);
    const auto gamma=aioi::make_substitution(aioi::parse_model("GTR+G4",aioi::Datatype::dna),aioi::Datatype::dna);
    for(const auto& state:std::vector<aioi::Substitution>{dna_model,gamma,dna_model}) {
        shared_dna.set_substitution(state);
        const auto& current=state.free_rate?original:reassigned;
        aioi::SequenceLikelihood independent(dna,state,false);
        near(shared_dna.evaluate(current),independent.evaluate(current));
    }
    shared_dna.release_workspace();
    near(shared_dna.evaluate(original),full_dna.evaluate(original));
    // Equal-width blocks have the same taxon labels but different observations.
    aioi::SequenceLikelihood blocked(dna,dna_model,true,true,13);
    near(blocked.evaluate(original),full_dna.evaluate(original));
    near(blocked.evaluate(reassigned),full_dna.evaluate(reassigned));
} catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
