#include "aioi/search.hpp"
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/error.hpp"
#include "aioi/memory.hpp"
#include "aioi/parameters.hpp"
#include "aioi/timing.hpp"
#include <algorithm>
#include <bit>
#include <cmath>
#include <iostream>
#include <limits>
#include <random>
#include <stdexcept>
#include <tuple>
#include <utility>

namespace {
std::size_t checks=0;std::uint64_t saved_rows=0;
void expect(bool good,const char* message) {++checks;if(!good) throw std::runtime_error(message);}
bool bits(const std::vector<double>& a,const std::vector<double>& b) {
    if(a.size()!=b.size()) return false;
    for(std::size_t i=0;i<a.size();++i) if(std::bit_cast<std::uint64_t>(a[i])!=std::bit_cast<std::uint64_t>(b[i])) return false;
    return true;
}
// Frozen scalar transition expression from cbc6d42. The new implementation
// shares only identical libm exp results, without factoring any matrix sums.
std::vector<double> legacy_transition(const aioi::Substitution& s,double length) {
    std::vector<double> result(s.states*s.states,0);
    if(length==0) {for(std::size_t i=0;i<s.states;++i) result[i*s.states+i]=1;return result;}
    for(std::size_t i=0;i<s.states;++i) for(std::size_t j=0;j<s.states;++j) {
        double value=0;
        for(std::size_t k=0;k<s.states;++k) value+=s.eigenvectors[i*s.states+k]*std::exp(s.eigenvalues[k]*length)*s.eigenvectors[j*s.states+k];
        value*=std::sqrt(s.frequencies[j]/s.frequencies[i]);result[i*s.states+j]=std::max(0.,value);
    }
    return result;
}
std::string shape(unsigned a,unsigned b,bool ladder) {if(b-a==1) return "g"+std::to_string(a);const auto m=ladder?b-1:(a+b)/2;return "("+shape(a,m,ladder)+","+shape(m,b,ladder)+")";}

// A one-bit change to the LG root sum can turn the first screened trial
// from a tie into an accepted rate change when CPU contraction is off.
void check_flat_screen(bool protein) {
    auto tree=aioi::parse_newick("(g0,"+shape(1,16,false)+");",false);
    for(auto& node:tree.nodes) if(node.parent) node.length=0.;
    aioi::ValidationReport report;
    auto& data=report.alignment;
    data.datatype=protein?aioi::Datatype::aa:aioi::Datatype::dna;
    data.sites=data.columns=63+256;
    const auto observed=protein?1u<<17:1u<<3; // W or T
    const auto missing=protein?0xfffffu:15u;
    for(unsigned tip=0;tip<16;++tip) {
        auto& row=data.masks["g"+std::to_string(tip)];
        for(unsigned site=0;site<63;++site)
            row.push_back(tip && tip<=6 && (site & (1u<<(tip-1))) ? missing : observed);
        row.insert(row.end(),256,tip?missing:observed);
    }
    report.model=aioi::parse_model(protein?"LG+R4":"GTR+R4",data.datatype);
    report.reconciliation="none";
    aioi::SubstitutionParameters start;
    start.free_rate_rates=start.free_rate_weights={1.,1.,1.,1.};
    const auto model=aioi::make_substitution(report.model,data.datatype,start);
    aioi::SequenceLikelihood reference(data,model,true,false),candidate(data,model,true,true);
    expect(candidate.pattern_count()==64,"Screen regression lost its weighted pattern");
    auto run=[&](aioi::SequenceLikelihood& engine,auto& parameters,bool screen) {
        engine.set_substitution(aioi::make_substitution(report.model,data.datatype,parameters));
        aioi::SearchModel search{engine};
        aioi::DtlParameters rates;
        std::unique_ptr<aioi::ReconciliationBackend> none;
        aioi::ParameterEstimator fitter(report,{},"uniform",true,false,parameters,rates,none,search);
        auto score=aioi::score_tree(tree,engine,nullptr,0);
        std::size_t used=0;
        expect(!fitter.fit_sequence(tree,score,used,1,screen) && used==1,"Wrong single-trial budget");
        expect(bits({score.sequence},{engine.evaluate(tree)}),"Screen score disagrees with installed rates");
        return score.sequence;
    };
    constexpr double step=.05,anchor=1+3*step;
    // Repeat on the same owners after a warm trial and a nearby control.
    for(double length:{3.25e-15,3.5e-15,3.25e-15}) {
        tree.nodes[tree.nodes[tree.root].children.front()].length=length;
        for(bool screen:{true,false}) {
            auto a=start,b=start;
            const auto x=run(reference,a,screen),y=run(candidate,b,screen);
            expect(bits({x},{y}) && bits(a.free_rate_rates,b.free_rate_rates) &&
                   bits(a.free_rate_weights,b.free_rate_weights) && bits(a.frequencies,b.frequencies) &&
                   bits(a.exchangeabilities,b.exchangeabilities),"First trial changed the accepted model");
#if defined(AIOI_ORDERED_APPLE_TRANSITION) && defined(__aarch64__) && __clang_major__ == 21
            // A leaked x86 contraction flag makes both owners tie at 3.25e-15.
            // Default arm64 arithmetic accepts that trial and ties at 3.5e-15.
            if(protein && screen)
                expect(b.free_rate_rates.front()==(length==3.25e-15 ? (1-3*step)/anchor : 1.),
                       "Ordered Apple LG screen changed its first rate");
#endif
        }
    }
    if(protein) {
        // Installing the first screen again preserves cached CPU buffers.
        // LG must not borrow one for root integration in this case.
        start.free_rate_rates={(1-3*step)/anchor,(1-step)/anchor,(1+step)/anchor,1.};
        auto a=start,b=start;
        const auto expected=run(reference,a,true);
        aioi::TimingSession timing(true);
        const auto actual=run(candidate,b,true);
        expect(timing.counters()[static_cast<std::size_t>(aioi::TimingCounter::native_partials)]==0 &&
               bits({expected},{actual}) && bits(a.free_rate_rates,b.free_rate_rates) &&
               bits(a.free_rate_weights,b.free_rate_weights),"Repeated LG install overwrote cached partials");
    }
}

void check_flat_fit(bool protein, unsigned patterns, bool ladder, std::size_t budget, unsigned tips=32, unsigned workers=1) {
    auto tree=aioi::parse_newick(shape(0,tips,ladder)+";",false);
    for(auto id:aioi::postorder(tree)) if(id!=tree.root)
        tree.nodes[id].length=id%11==0?0.:id%13==0?1e-12:.03+.001*id;
    aioi::ValidationReport report;
    auto& data=report.alignment;
    data.datatype=protein?aioi::Datatype::aa:aioi::Datatype::dna;
    data.sites=data.columns=patterns+3;
    for(unsigned tip=0;tip<tips;++tip) {
        auto& row=data.masks["g"+std::to_string(tip)];
        for(unsigned site=0;site<data.sites;++site) {
            // Unique global patterns with unequal weights, but very few
            // local rows. On the ladder the first tips separate all sites.
            const auto key=site%patterns;
            const auto digit=ladder?tip%7:std::min(tip/4,7u);
            const auto states=protein?20u:4u;
            auto mask=std::uint64_t{1}<<(((key>>(2*digit))+tip)%states);
            if(tip%4==3 && tip>=8 && key%5==0) {
                const auto full=(std::uint64_t{1}<<states)-1;
                mask=key%10?(protein?(1u<<19)|1u:5u):full;
            }
            row.push_back(mask);
        }
    }
    report.model=aioi::parse_model(protein?"LG+R4":"GTR+R4",data.datatype);
    report.reconciliation="none";
    aioi::SubstitutionParameters start;
    start.frequencies={.13,.23,.27,.37};
    start.exchangeabilities={.5,1.3,2.1,.15,1.4,1.};
    start.free_rate_rates={.25,0.,.25,1.};
    start.free_rate_weights={3.,.5,2.,1.};
    const auto model=aioi::make_substitution(report.model,data.datatype,start);
    // Both owners use identical transition arithmetic. The unshared
    // owner always does full-width CPU pruning for the trial order.
    aioi::SequenceLikelihood reference(data,model,true,false),candidate(data,model,true,true);
    candidate.set_model_fit_workers(workers);
    expect(candidate.pattern_count()==patterns,"Unexpected global pattern count");
    auto run=[&](aioi::SequenceLikelihood& engine,auto& parameters,bool initial) {
        aioi::SearchModel search{engine};
        aioi::DtlParameters rates;
        std::unique_ptr<aioi::ReconciliationBackend> none;
        aioi::ParameterEstimator fitter(report,{},"uniform",true,false,parameters,rates,none,search);
        auto score=aioi::score_tree(tree,engine,nullptr,0);
        std::size_t used=7;
        aioi::TimingSession timing(true);
        const bool complete=fitter.fit_sequence(tree,score,used,7+budget,initial);
        if(patterns<64 || patterns>4096 || tips<16 || ladder || &engine==&reference)
            expect(timing.counters()[static_cast<std::size_t>(aioi::TimingCounter::native_partials)]==0,
                   "Ineligible flat fit used a projected workspace");
        expect(used<=7+budget && (complete || used==7+budget),"Wrong flat fit budget tail");
        expect(bits({score.sequence},{engine.evaluate(tree)}),"Flat fit left stale owner partials");
        return std::tuple{complete,used,score.sequence};
    };
    auto a=start,b=start;
    for(bool initial:{true,false}) {
        const auto [done,n,x]=run(reference,a,initial);
        const auto [finished,m,y]=run(candidate,b,initial);
        expect(done==finished && n==m && bits({x},{y}) && bits(a.frequencies,b.frequencies) &&
               bits(a.exchangeabilities,b.exchangeabilities) && bits(a.free_rate_rates,b.free_rate_rates) &&
               bits(a.free_rate_weights,b.free_rate_weights),"Fixed-tree trial changed the fitted state");
        if(initial) {
            // Reuse the same owners across a reordering, new lengths and a
            // warm fit with zero/duplicate rates and a different GTR matrix for DNA.
            std::swap(tree.nodes[tree.root].children[0],tree.nodes[tree.root].children[1]);
            tree.nodes[tree.nodes[tree.root].children[0]].length=.71;
            a=b=start;
            a.exchangeabilities[1]=b.exchangeabilities[1]=.86;
            const auto next=aioi::make_substitution(report.model,data.datatype,a);
            candidate.release_workspace();
            candidate.set_substitution(next);
            reference.set_substitution(next);
        }
    }
}

void check_ordered_parallel_model_trials(bool protein, unsigned tips=160) {
    auto tree=aioi::parse_newick(shape(0,tips,false)+";",false);
    aioi::Alignment data;
    data.datatype=protein?aioi::Datatype::aa:aioi::Datatype::dna;
    data.sites=data.columns=protein?(tips>=250?257:180):(tips==400?1251:900);
    std::mt19937_64 random(91);
    for(const auto& label:tree.leaf_labels()) {
        auto& row=data.masks[label];
        for(std::size_t site=0;site<data.sites;++site)
            row.push_back(std::uint64_t{1}<<(random()%(protein?20:4)));
    }
    aioi::ValidationReport report;
    report.alignment=data;
    report.model=aioi::parse_model(protein?"LG+R4":"GTR+R4",data.datatype);
    report.reconciliation="none";
    const auto starting=aioi::make_substitution(report.model,data.datatype);
    aioi::SequenceLikelihood serial(data,starting,true,true),parallel(data,starting,true,true);
    parallel.set_model_fit_workers(8);
    auto run=[&](aioi::SequenceLikelihood& sequence,aioi::SubstitutionParameters& parameters) {
        aioi::SearchModel search{sequence};
        aioi::DtlParameters rates;
        std::unique_ptr<aioi::ReconciliationBackend> no_reconciliation;
        aioi::ParameterEstimator fitter(report,{},"uniform",true,false,parameters,rates,no_reconciliation,search);
        auto score=aioi::score_tree(tree,sequence,nullptr,0);
        std::size_t evaluations=0;
        const std::size_t budget=tips==400?71:23;
        fitter.fit_sequence(tree,score,evaluations,budget);
        expect(evaluations==budget,"Model fitting must preserve the odd evaluation limit");
        return score.sequence;
    };
    aioi::SubstitutionParameters a,b;
    const auto reference=run(serial,a);
    const auto actual=run(parallel,b);
    const auto used=parallel.model_fit_workers_used();
    expect(serial.model_fit_workers_used()==1 && (used==4 || (tips==400 && used==6) || (tips>=250 && used==8)),
           "Unexpected worker count for ordered model trials");
    if(tips>=250)
        expect(bits({serial.evaluate(tree)},{parallel.evaluate(tree)}),
               "Private model trials changed the likelihood owner's partials");
    expect(reference==actual && bits(a.frequencies,b.frequencies) &&
           bits(a.exchangeabilities,b.exchangeabilities) && bits(a.free_rate_rates,b.free_rate_rates) &&
           bits(a.free_rate_weights,b.free_rate_weights),"Parallel model trials changed the serial fit");
}

void check_medium_branch_sweep(unsigned tips,aioi::Datatype datatype,bool ladder=false,unsigned sites=17,
                               bool repeated=false) {
    auto tree=aioi::parse_newick(shape(0,tips,ladder)+";",false);
    for(auto id:aioi::postorder(tree)) if(id!=tree.root) tree.nodes[id].length=.07;
    aioi::Alignment alignment;
    alignment.datatype=datatype;
    const bool dna=datatype==aioi::Datatype::dna;
    // Exercise a long dirty path with enough sites for repeated subtree
    // patterns and a mixture of ambiguous and fully resolved observations.
    alignment.sites=alignment.columns=sites;
    std::mt19937_64 random(41);
    for(const auto& label:tree.leaf_labels()) {
        auto& row=alignment.masks[label];
        for(unsigned site=0;site<alignment.sites;++site) row.push_back(std::uint64_t{1}<<(random()%(dna?4:20)));
        if(ladder) for(unsigned site=0;site<alignment.sites;site+=7) row[site]|=1;
    }
    aioi::SubstitutionParameters parameters;
    if(repeated) {
        // First eight tips distinguish global patterns. Most siblings
        // have four distinct observations (including a mixed mask).
        for(unsigned tip=8;tip<tips;++tip) {
            auto& row=alignment.masks.at("g"+std::to_string(tip));
            for(unsigned site=0;site<sites;++site) {
                row[site]=std::uint64_t{1}<<((tip+site%4)%(dna?4:20));
                if(site%4==0) row[site]|=1;
            }
        }
        parameters.free_rate_rates={0.,.5,.5,2.5};
        parameters.free_rate_weights={.125,.375,.25,.25};
    }
    const auto model=aioi::make_substitution(aioi::parse_model(dna?"GTR+R4":"LG+R4",datatype),datatype,parameters);
    aioi::SequenceLikelihood sequence(alignment,model,true,true);
    aioi::SearchModel search{sequence};
    aioi::SearchOptions options;
    options.max_evaluations=2000;
    options.max_rounds=1;
    aioi::TimingSession session(true);
    const auto partials=static_cast<std::size_t>(aioi::TimingCounter::native_partials);
    const auto result=aioi::search_joint(tree,search,options);
    expect(result.branch_updates>10,"Medium-tree fixture did not change enough branches");
    if(tips<500) {
        const auto deferred=session.counters()[partials];
        aioi::SequenceLikelihood eager(alignment,model,true,false);
        aioi::SearchModel control{eager};
        const auto baseline=aioi::search_joint(tree,control,options);
        expect(deferred>0 && deferred<session.counters()[partials]-deferred,
               "Deferred flat-scale sweep must prune fewer native rows");
        expect(result.evaluations==baseline.evaluations && result.branch_updates==baseline.branch_updates &&
               result.trace==baseline.trace && bits({result.score.sequence},{baseline.score.sequence}) &&
               aioi::canonical_newick(result.tree)==aioi::canonical_newick(baseline.tree),
               "Deferring flat-scale ancestors changed the branch sweep");
    }
    const auto patterns=aioi::compress_patterns(alignment);
    const auto full=aioi::reference_sequence_log_likelihood(result.tree,patterns,model);
    expect(std::abs(full-result.score.sequence)<1e-7,"Deferred branch rows changed the fitted likelihood");
    // A public profile following an interrupted sweep must see the latest
    // inside and outside partials, including the two sides of the root.
    for(auto edge:result.tree.nodes[result.tree.root].children) {
        const auto profile=sequence.edge_likelihood(result.tree,edge);
        auto edit=result.tree;
        edit.nodes[edge].length=.19;
        expect(std::abs(profile.evaluate(.19)-aioi::reference_sequence_log_likelihood(edit,patterns,model))<1e-7,
               "Deferred ancestors survived the end of a branch sweep");
    }
    if(tips>=32 && tips<500 && sites>=64) {
        // A public tree can reuse the old tip index for an internal node.
        // Exchange the root and the first tip without changing the tree.
        auto moved=result.tree;
        const auto root=moved.root,tip=aioi::postorder(moved).front();
        auto remap=[&](auto id){return id==root?tip:id==tip?root:id;};
        std::swap(moved.nodes[root],moved.nodes[tip]);
        moved.root=tip;
        for(auto& node:moved.nodes) {
            if(node.parent) node.parent=remap(*node.parent);
            for(auto& child:node.children) child=remap(child);
        }
        aioi::SequenceLikelihood fresh(alignment,model,true,false);
        for(const auto* current:{&std::as_const(moved),&result.tree}) {
            const auto edge=aioi::postorder(*current).front();
            const auto a=sequence.edge_likelihood(*current,edge);
            const auto b=fresh.edge_likelihood(*current,edge);
            expect(bits(a.inside,b.inside) && bits(a.outside,b.outside) &&
                   bits(a.log_scales,b.log_scales) && bits(a.coefficients,b.coefficients),
                   "A reordered tip reused a stale branch profile");
        }
    }
}
void check_parallel_branch_sweep(unsigned tips) {
    auto tree=aioi::parse_newick(shape(0,tips,false)+";",false);
    for(auto id:aioi::postorder(tree)) if(id!=tree.root) tree.nodes[id].length=.07;
    const bool medium=tips<1000;
    const bool subtree=medium && tips>=500;
#if defined(__linux__) && defined(__x86_64__) && defined(__GNUC__) && !defined(__clang__) && \
    __GNUC__==13 && AIOI_NATIVE_AVX20_ENABLED && defined(NDEBUG) && defined(__OPTIMIZE__) && !defined(__FAST_MATH__)
    constexpr bool x86_site_workers=true;
#else
    constexpr bool x86_site_workers=false;
#endif
    const auto run=[&](aioi::Datatype datatype,unsigned sites,unsigned repeats=0) {
        const bool dna=datatype==aioi::Datatype::dna;
        const bool cached_dna=subtree && dna;
        const unsigned alphabet=dna?4:20;
        aioi::Alignment alignment;
        alignment.datatype=datatype;
        alignment.sites=alignment.columns=sites+repeats;
        std::mt19937_64 random(54);
        for(const auto& label:tree.leaf_labels()) {
            auto& row=alignment.masks[label];
            const bool variable=std::stoul(label.substr(1))%64==0;
            auto previous=std::uint64_t{1};
            for(unsigned site=0;site<sites;++site) {
                if(variable || site%3==0) previous=std::uint64_t{1}<<(random()%alphabet);
                row.push_back(random()%79==0?(std::uint64_t{1}<<alphabet)-1:previous);
            }
            if(repeats) {
                row.back()=1;
                row.insert(row.end(),repeats,1);
            }
        }
        aioi::SubstitutionParameters parameters;
        parameters.free_rate_rates={0,.5,1,2.5};
        parameters.free_rate_weights={.25,.25,.25,.25};
        const auto model=aioi::make_substitution(aioi::parse_model(dna?"GTR+R4":"LG+R4",datatype),
                                                 datatype,parameters);
        aioi::SequenceLikelihood serial(alignment,model,true,true), parallel(alignment,model,true,true);
        if(subtree) {
            // Rechecks can skip many placements rejected by the batch scorer.
            // Keep both caches alive across gaps and changes in worker count.
            aioi::SprCandidates moves(tree,4);
            for(unsigned workers:{8u,4u,8u}) {
                parallel.set_model_fit_workers(workers);
                aioi::TimingSession timing(true);
                for(unsigned i=0;i<20;++i) {
                    expect(moves.next(),"Missing cached SPR candidate");
                    if(i>2 && i<16) continue;
                    const auto view=moves.view();
                    expect(bits({serial.evaluate(view)},{parallel.evaluate(view)}),
                           "Site workers changed a cached SPR likelihood");
                }
                if(x86_site_workers)
                    expect((timing.json().find("\"threads\":8,")!=std::string::npos)==(workers==8),
                           "Wrong concurrency for cached SPR checks");
            }
        }
        aioi::SearchModel serial_search{serial}, parallel_search{parallel};
        aioi::SearchOptions options;
        options.max_evaluations=2200;
        if(cached_dna) {
            // Cover a full pass over all 998 edges, including the short
            // paths near the root, before stopping in the second pass.
            options.branch_iterations=3;
            options.max_evaluations=20'000;
        }
        options.max_rounds=1;
        const auto a=aioi::search_joint(tree,serial_search,options);
        // Reuse the likelihood owner when the configured worker count shrinks
        // and grows. The extra workers must resume without replaying old jobs.
        const auto check=[&](unsigned workers) {
            parallel.set_model_fit_workers(workers);
            const auto b=aioi::search_joint(tree,parallel_search,options);
            expect(a.evaluations==b.evaluations && a.branch_updates==b.branch_updates &&
                   a.stop_reason==b.stop_reason && a.budget_exhausted==b.budget_exhausted &&
                   a.trace==b.trace && bits({a.score.sequence},{b.score.sequence}) &&
                   aioi::canonical_newick(a.tree)==aioi::canonical_newick(b.tree),
                   "Parallel branch verification changed the search path");
        };
        if(cached_dna) {
            const auto patterns=serial.pattern_count();
            expect(patterns==sites && patterns%8 && tips*patterns*alphabet>2'000'000,
                   "Missing uneven cached DNA pattern ranges");
            expect(a.branch_updates>tips && !a.topology_candidates && a.score.sequence>a.starting_objective &&
                   serial.branch_rescore_workers_used()==1,"Missing serial cached DNA branch updates");
            expect(a.starting_objective<static_cast<double>(alignment.sites)*std::log(std::numeric_limits<double>::min()),
                   "Cached DNA fixture must require scaling");
            const auto full=aioi::reference_sequence_log_likelihood(a.tree,serial.compressed_patterns(),model);
            expect(std::abs(full-a.score.sequence)<1e-7,"Cached DNA branch scales failed independent pruning");

            // The balanced 500-tip tree has at most nine ancestors per edge.
            // Count compressed patterns, even when repeated columns would
            // put the raw site count above the 10,000-update threshold.
            const bool enough_work=9*patterns>=10'000;
            const bool busy=enough_work && x86_site_workers && parallel.backend().ends_with(":CPU-4State-Double");
            const auto sweep=[&](unsigned workers,bool partitioned=false) {
                // The owner's worker count persists. A new timing session
                // detects dispatch on this sweep even after a busy one.
                aioi::TimingSession timing(true);
                check(workers);
                const auto& phases=timing.phases();
                expect(phases[static_cast<std::size_t>(aioi::TimingPhase::edge_prepare)].calls>=tree.nodes.size() &&
                       phases[static_cast<std::size_t>(aioi::TimingPhase::branch_coordinate_verify)].calls>=a.branch_updates,
                       "Incomplete cached DNA branch sweep");
                expect(timing.json().find(partitioned?"\"threads\":8,":"\"threads\":1,")!=std::string::npos,
                       "Wrong concurrency for cached DNA branch verification");
            };
            sweep(8,busy);
            expect(parallel.branch_rescore_workers_used()==(busy?8u:1u),"Wrong cached DNA branch worker count");
            sweep(4);
            sweep(1);
            if(enough_work) {
                sweep(16); // The fit code clamps this request to eight.
                {
                    aioi::detail::CpuBudget cpu(3600.);
                    sweep(8);
                }
                {
                    aioi::MemoryPlan plan;
                    plan.limit=std::numeric_limits<std::size_t>::max();
                    aioi::MemoryBudget memory(plan);
                    sweep(8);
                }
                sweep(8,busy);
                parallel.release_workspace(); // Also start without the SPR worker pool.
            }
            sweep(8,busy);
        } else if(dna) {
            check(8);
#if defined(__x86_64__) && (defined(__GNUC__) || defined(__clang__))
            expect(parallel.branch_rescore_workers_used()==(medium && !x86_site_workers?4:8),
                   "Wrong worker count for DNA branch profiles");
#endif
            check(4);
            check(8);
        } else {
            check(4);
#if defined(__x86_64__) && (defined(__GNUC__) || defined(__clang__))
            const unsigned expected=subtree?1u:(medium?4u:3u);
            expect(parallel.branch_rescore_workers_used()==expected,"Wrong worker count for protein branch profiles");
#endif
            if(medium) {
                check(8);
                if(x86_site_workers)
                    expect(parallel.branch_rescore_workers_used()==8,"Expected eight protein verification workers");
                check(4);
                check(8);
            }
        }
    };
    run(aioi::Datatype::dna,medium?1281u:513u);
    if(subtree) run(aioi::Datatype::dna,1111,2);
    run(aioi::Datatype::aa,medium?321u:193u);
}

}
int main() {try {
    for(bool protein:{false,true}) {
        check_flat_screen(protein);
        for(unsigned sites:{63,64,65,131,4096,4097}) check_flat_fit(protein,sites,false,sites>1000?5:33);
        check_flat_fit(protein,131,true,31);
        check_flat_fit(protein,65,false,4096);
    }
    check_flat_fit(true,83,false,1,15);
    check_flat_fit(true,83,false,9,16);
    // Cross the independent trial threshold with a compressible layout.
    // Cover an odd budget, an unscreened refit and a reordered root.
    check_flat_fit(false,4096,false,33,32,4);
    check_flat_fit(true,827,false,33,32,8);
    check_flat_fit(true,131,false,17,32,2);
    check_flat_fit(false,515,false,23,250,8);
    check_flat_fit(true,257,false,23,399,8);
    check_flat_fit(true,257,false,23,400,4);
    check_ordered_parallel_model_trials(false);
    check_ordered_parallel_model_trials(true);
    check_ordered_parallel_model_trials(false,253);
    check_ordered_parallel_model_trials(true,253);
    check_ordered_parallel_model_trials(false,400);
    check_ordered_parallel_model_trials(true,400);
    check_medium_branch_sweep(127,aioi::Datatype::dna);
    check_medium_branch_sweep(127,aioi::Datatype::aa);
    check_medium_branch_sweep(31,aioi::Datatype::aa,true,83);
    check_medium_branch_sweep(32,aioi::Datatype::aa,true,83);
    check_medium_branch_sweep(64,aioi::Datatype::dna,false,67);
    check_medium_branch_sweep(65,aioi::Datatype::aa,false,71);
    check_medium_branch_sweep(79,aioi::Datatype::dna,true,83);
    check_medium_branch_sweep(73,aioi::Datatype::dna,false,131,true);
    check_medium_branch_sweep(73,aioi::Datatype::aa,false,131,true);
    check_medium_branch_sweep(250,aioi::Datatype::dna);
    check_medium_branch_sweep(499,aioi::Datatype::aa);
    check_medium_branch_sweep(500,aioi::Datatype::dna);
    check_parallel_branch_sweep(401);
    check_parallel_branch_sweep(500);
    check_parallel_branch_sweep(1000);
    aioi::TimingSession session(true);aioi::TimingScope all(aioi::TimingPhase::run);
    std::mt19937_64 rng(2026101612);
    for(const auto* name:{"JC","HKY","GTR+G4+I","GTR+R4+I"}) {
        aioi::SubstitutionParameters parameters;if(std::string(name)!="JC") parameters.frequencies={.17,.23,.29,.31};
        parameters.exchangeabilities={.4,1.2,.6,1.7,.8,1};parameters.kappa=3.1;
        if(std::string(name)=="GTR+R4+I") {
            parameters.free_rate_rates={0,.5,.5,4};
            parameters.free_rate_weights={.2,.1,.3,.4};
        }
        auto sub=aioi::make_substitution(aioi::parse_model(name,aioi::Datatype::dna),aioi::Datatype::dna,parameters);
        for(double length:{0.,-0.,1e-12,.001,.05,.7,10.}) for(double rate:sub.rates) {
            const double distance=length*rate;
            if(distance==0||distance>1e-8)
                expect(bits(sub.transition(distance),legacy_transition(sub,distance)),"Ordinary transition changed scalar bits");
        }
        for(double bad:{-1.,std::numeric_limits<double>::infinity(),std::numeric_limits<double>::quiet_NaN()}) {
            bool caught=false;try {sub.transition(bad);}catch(const aioi::Error&) {caught=true;}expect(caught,"Invalid transition length accepted");
        }
        aioi::Alignment alignment;alignment.sites=alignment.columns=32;
        for(unsigned i=0;i<16;++i) {auto& row=alignment.masks["g"+std::to_string(i)];for(unsigned j=0;j<32;++j) row.push_back(std::uint64_t{1}<<(rng()%4));}
        const auto patterns=aioi::compress_patterns(alignment);
        for(bool ladder:{false,true}) for(std::size_t budget:{1U,13U,2000U}) {
            auto tree=aioi::parse_newick(shape(0,16,ladder)+";",false);
            for(auto id:aioi::postorder(tree)) if(id!=tree.root) tree.nodes[id].length=.05;
            aioi::SequenceLikelihood sequence(alignment,sub);aioi::SearchModel model{sequence};
            aioi::SearchOptions options;options.max_evaluations=budget;options.max_rounds=1;options.candidate_refinements=2;
            const auto before_checked=session.counters()[static_cast<std::size_t>(aioi::TimingCounter::sequence_checked_rows)];
            const auto before_frontier=session.counters()[static_cast<std::size_t>(aioi::TimingCounter::sequence_branch_rows)];
            const auto before_calls=session.phases()[static_cast<std::size_t>(aioi::TimingPhase::sequence_evaluate)].calls+session.phases()[static_cast<std::size_t>(aioi::TimingPhase::native_prepare)].calls;
            auto result=aioi::search_joint(tree,model,options);
            const auto checked=session.counters()[static_cast<std::size_t>(aioi::TimingCounter::sequence_checked_rows)]-before_checked;
            const auto frontier=session.counters()[static_cast<std::size_t>(aioi::TimingCounter::sequence_branch_rows)]-before_frontier;
            const auto calls=session.phases()[static_cast<std::size_t>(aioi::TimingPhase::sequence_evaluate)].calls+session.phases()[static_cast<std::size_t>(aioi::TimingPhase::native_prepare)].calls-before_calls;
            expect(std::abs(result.score.sequence-aioi::reference_sequence_log_likelihood(result.tree,patterns,sub))<1e-7,"Branch search/budget exit failed independent pruning");
            if(budget==2000) {expect(frontier>0&&checked+frontier<calls*tree.nodes.size(),"Private branch scope did not reduce preparation rows");saved_rows+=calls*tree.nodes.size()-checked-frontier;}
            // The ended private scope must never certify arbitrary public edits.
            auto& changed=result.tree;auto order=aioi::postorder(changed);const auto edge=*std::find_if(order.begin(),order.end(),[&](auto id) {return id!=changed.root;});
            changed.nodes[edge].length=.123;
            expect(std::abs(sequence.evaluate(changed)-aioi::reference_sequence_log_likelihood(changed,patterns,sub))<1e-7,"Public length update used stale branch certificate");
            const auto late_tip=*std::find_if(order.rbegin(),order.rend(),[&](auto id) {return changed.nodes[id].leaf();});
            const auto label=changed.nodes[late_tip].label;changed.nodes[late_tip].label="missing";
            aioi::EdgeLikelihood profile;bool caught=false;
            try {sequence.prepare_edge_likelihood(changed,edge,profile);}catch(const std::out_of_range&) {caught=true;}
            expect(caught,"Late invalid public tip bypassed validation");changed.nodes[late_tip].label=label;
            sequence.release_workspace();
            expect(std::abs(sequence.evaluate(changed)-aioi::reference_sequence_log_likelihood(changed,patterns,sub))<1e-7,"Released branch workspace was not recreated");
            sequence.prepare_edge_likelihood(changed,edge,profile);
            expect(std::abs(profile.evaluate(*changed.nodes[edge].length)-aioi::reference_sequence_log_likelihood(changed,patterns,sub))<1e-7,"Released native branch workspace was not recreated");
            if(std::string(name)=="GTR+R4+I") {
                const double x=.123, h=1e-4;
                const auto d=profile.derivatives(x);
                const double a=profile.evaluate(x-h), b=profile.evaluate(x+h);
                expect(std::abs(d[0]-profile.evaluate(x))<1e-8,"FreeRate profile score differs");
                expect(std::abs(d[1]-(b-a)/(2*h))<1e-3,"FreeRate branch gradient differs");
                expect(std::abs(d[2]-(a+b-2*d[0])/(h*h))<1e-2,"FreeRate branch curvature differs");
                auto without_zero_cache=profile;
                without_zero_cache.zero_rate_slots.clear();
                without_zero_cache.zero_rate_probabilities.clear();
                const auto direct=without_zero_cache.derivatives(x);
                expect(bits({d[0],d[1],d[2]}, {direct[0],direct[1],direct[2]}),
                       "Zero-rate edge cache changed derivatives");
                parameters.free_rate_weights={.4,.3,.1,.2};
                const auto updated=aioi::make_substitution(aioi::parse_model(name,aioi::Datatype::dna),aioi::Datatype::dna,parameters);
                sequence.set_substitution(updated);
                expect(std::abs(sequence.evaluate(changed)-aioi::reference_sequence_log_likelihood(changed,patterns,updated))<1e-7,
                       "FreeRate mixture update reused stale category state");
                auto changed_parameters=parameters;
                changed_parameters.frequencies={.31,.29,.23,.17};
                const auto changed_q=aioi::make_substitution(aioi::parse_model(name,aioi::Datatype::dna),aioi::Datatype::dna,changed_parameters);
                sequence.set_substitution(changed_q);
                aioi::SequenceLikelihood full(alignment,changed_q,false);
                expect(std::abs(sequence.evaluate(changed)-full.evaluate(changed))<1e-7,
                       "FreeRate transition cache reused matrices from a previous Q");
                parameters.free_rate_weights={.2,.1,.3,.4};
            }
            if(std::string(name)=="JC") {
                const auto updated=aioi::make_substitution(aioi::parse_model("HKY",aioi::Datatype::dna),aioi::Datatype::dna,parameters);
                sequence.set_substitution(updated);
                expect(std::abs(sequence.evaluate(changed)-aioi::reference_sequence_log_likelihood(changed,patterns,updated))<1e-7,"Model change reused stale branch layout");
            }
        }
    }
    const auto jc=aioi::make_substitution(aioi::parse_model("JC",aioi::Datatype::dna),aioi::Datatype::dna);
    const auto mismatch=aioi::parse_fasta(">a\nA\n>b\nC\n","dna");
    auto tiny=aioi::parse_newick("(a:0,b:0);",false);
    aioi::SequenceLikelihood sequence(mismatch,jc);
    for(const double distance:{1e-200,1e-20,1e-12,1e-8}) {
        const double probability=-std::expm1(-4*distance/3)/4;
        expect(std::abs(jc.transition(distance)[1]/probability-1)<2e-14,"JC tiny transition lost relative accuracy");
        const auto children=tiny.nodes[tiny.root].children;
        for(auto child:children) tiny.nodes[child].length=distance;
        const double exact=std::log(-std::expm1(-8*distance/3)/16);
        expect(std::abs(sequence.evaluate(tiny)-exact)<1e-11,"Tiny positive branches lost the mismatch likelihood");
        expect(std::abs(aioi::reference_sequence_log_likelihood(tiny,aioi::compress_patterns(mismatch),jc)-exact)<1e-11,
               "Independent pruning lost the tiny mismatch probability");
        const auto edge=sequence.edge_likelihood(tiny,children.front());
        expect(std::abs(edge.evaluate(distance)-exact)<1e-11,"Edge profile lost the tiny mismatch probability");
        if(distance>=1e-20) {
            const auto derivatives=edge.derivatives(distance);
            const double mismatch_probability=-std::expm1(-8*distance/3);
            const double decay=std::exp(-8*distance/3);
            const double gradient=(4./3)*decay/mismatch_probability;
            const double curvature=-(16./9)*decay/(mismatch_probability*mismatch_probability);
            expect(std::abs(derivatives[0]-exact)<1e-11,"Edge derivative disagreed at a tiny distance");
            expect(std::abs(derivatives[1]/gradient-1)<2e-13,"Tiny edge gradient lost relative accuracy");
            expect(std::abs(derivatives[2]/curvature-1)<2e-13,"Tiny edge curvature lost relative accuracy");
        }
    }
    aioi::SubstitutionParameters rare;
    rare.frequencies={.17,.23,.29,.31};
    rare.exchangeabilities={1e-250,1,.25,1,.15,.5};
    const auto gtr=aioi::make_substitution(aioi::parse_model("GTR",aioi::Datatype::dna),aioi::Datatype::dna,rare);
    constexpr double short_distance=1e-20;
    double two_step=0;
    for(std::size_t k=0;k<4;++k) two_step+=gtr.q[k]*gtr.q[k*4+1];
    const double expected=two_step*short_distance*short_distance/2;
    expect(std::abs(gtr.transition(short_distance)[1]/expected-1)<2e-13,
           "Short-time GTR transition lost the dominant two-step path");
    all.finish();std::uint64_t exclusive=0;for(const auto& p:session.phases()) exclusive+=p.exclusive_ns;
    expect(exclusive==session.phases()[static_cast<std::size_t>(aioi::TimingPhase::run)].inclusive_ns,"Branch timing exclusive partition failed");
    std::cout<<"Sequence branch checks="<<checks<<"; saved preparation rows="<<saved_rows<<"; frozen transition bits, independent pruning, budgets, public mutation/model/release and private frontier verified\n";
}catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 1;}}
