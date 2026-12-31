#include "aioi/reconciliation.hpp"
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/detail/free_rate_line.hpp"
#include "aioi/detail/root_eta_screen.hpp"
#include "aioi/detail/root_eta_plan.hpp"
#include "aioi/detail/transfer_handoff.hpp"
#include "aioi/error.hpp"
#include "aioi/memory.hpp"
#include <atomic>
#include <utility>
#include "aioi/search.hpp"
#include "aioi/timing.hpp"
#include <cmath>
#include <functional>
#include <iostream>
#include <thread>
#include <random>
#include <stdexcept>
#include <system_error>

namespace {
std::size_t checks=0;
void expect(bool ok,const char* message) {++checks;if(!ok) throw std::runtime_error(message);}
aioi::QualityResult quality(const aioi::Tree& s,double rho) {aioi::QualityResult q;for(const auto& x:s.leaf_labels()) q.species[x].detection=rho;return q;}
std::string balanced(unsigned begin,unsigned end) {
    if(end-begin==1) return "g"+std::to_string(begin);
    const auto mid=(begin+end)/2;return "("+balanced(begin,mid)+","+balanced(mid,end)+")";
}
void compare(const aioi::UndatedDtl& a,const aioi::UndatedDtl& b,const aioi::Tree& t,double eta) {
    auto x=a.evaluate(t,eta),y=b.evaluate(t,eta);
    expect(x.log_unconditional==y.log_unconditional&&x.log_likelihood==y.log_likelihood&&x.log_ascertainment_correction==y.log_ascertainment_correction,"Compact inside changed exact likelihood");
    const auto p=a.cache_statistics();
    expect(p.entries<=p.effective_entry_limit && p.bytes<=64*1024*1024,"Inside cache charge limit exceeded");
}
double advance_clock() {static double seconds=0;return seconds++;}
void check_search_root_table() {
    const auto species=aioi::parse_newick(balanced(0,256)+";",true);
    const auto gene=aioi::parse_newick(balanced(0,320)+";",false);
    std::map<std::string,std::string> mapping;
    for(unsigned i=0;i<320;++i) mapping["g"+std::to_string(i)]="g"+std::to_string(i%256);
    aioi::UndatedDtl backend(species,quality(species,.9),mapping,{.4,.001,.2});
    aioi::RootCandidates roots(gene);
    {
        aioi::detail::CpuBudget budget({},advance_clock,.5,advance_clock);
        expect(!backend.search_root_likelihoods(roots),"Interrupted root scan returned incomplete scores");
    }
    const auto table=backend.search_root_likelihoods(roots);
    expect(table && table->size()==637,"Search root table has the wrong number of scores");
    {
        aioi::RootInsideReuse reuse(&backend,gene);
        std::size_t index=0;
        while(roots.next()) {
            const auto score=backend.evaluate(roots.view()).log_likelihood;
            expect(table->at(index++)==score,"Search root table changed a score or the candidate order");
        }
        expect(index==table->size(),"Search root table did not cover the traversal");
    }

    {
        auto worker=backend.positive_nni_worker();
        aioi::NniCandidates changes(gene);
        const auto empty_bytes=worker->working_memory_bytes();
        double last=0.;
        for(double eta:{.35,.35,.35,1.,.35}) {
            expect(changes.next(),"Missing candidate root fixture");
            aioi::RootCandidates changed(changes.tree());
            const auto fresh=backend.search_positive_root_likelihoods(changed,eta,1);
            const auto hits=worker->cache_statistics().subtree_hits;
            const auto reused=worker->candidate_root_likelihoods(changed,eta,1);
            expect(fresh && reused && *fresh==*reused,
                   "A changed topology or eta reused an incompatible directional row");
            expect(worker->working_memory_bytes()>empty_bytes+256*511*sizeof(double),
                   "Candidate cache was omitted from working memory");
            if(eta==last) expect(worker->cache_statistics().subtree_hits>hits,
                                 "No clades were shared across neighboring NNI placements");
            last=eta;
            const auto previous=worker->cache_statistics().subtree_hits;
            expect(worker->candidate_root_likelihoods(changed,eta,1)==fresh &&
                   worker->cache_statistics().subtree_hits>previous,
                   "Repeated candidate table failed to reuse matching clades");
        }
        aioi::RootCandidates changed(gene);
        aioi::detail::CpuBudget budget({},advance_clock,.5,advance_clock);
        expect(!worker->candidate_root_likelihoods(changed,.35,1),
               "Interrupted candidate scan returned a partial table");
    }
    for(double eta:{.2,1.}) {
        aioi::RootCandidates positive_roots(gene);
        unsigned workers_used=1;
        const auto positive=backend.search_positive_root_likelihoods(positive_roots,eta,1,&workers_used);
        expect(positive && positive->size()==table->size() && workers_used==1,
               "Positive-eta directional table is incomplete");
        aioi::RootInsideReuse positive_reuse(&backend,gene,eta);
        std::size_t index=0;
        while(positive_roots.next()) {
            const auto score=backend.evaluate(positive_roots.view(),eta).log_likelihood;
            expect(positive->at(index++)==score,"Positive-eta directional release changed an ordered score");
        }
        expect(index==positive->size(),"Positive-eta table did not cover the traversal");
    }
    {
        aioi::RootCandidates positive_roots(gene);
        aioi::detail::CpuBudget budget({},advance_clock,.5,advance_clock);
        expect(!backend.search_positive_root_likelihoods(positive_roots,.2,1),
               "Interrupted positive-eta root scan returned incomplete scores");
    }
}
using EtaScreen=aioi::detail::RootEtaScreen;
void check_batched_search_root_table() {
    constexpr unsigned tips=4097;
    const auto species=aioi::parse_newick(balanced(0,256)+";",true);
    const auto gene=aioi::parse_newick(balanced(0,tips)+";",false);
    std::map<std::string,std::string> mapping;
    for(unsigned i=0;i<tips;++i) mapping["g"+std::to_string(i)]="g"+std::to_string(i%256);
    aioi::UndatedDtl backend(species,quality(species,.9),mapping,{.4,.001,.2});
    const aioi::RootCandidates roots(gene);
    const auto serial=backend.search_root_likelihoods(roots,1);
    expect(serial && serial->size()==2*tips-3,"Serial root table is incomplete");
    const auto parallel=backend.search_root_likelihoods(roots,4);
    expect(parallel==serial,"Batched search root table changed scores or their order");

    // Share only exact ordered clades across a fixed-rate shortlist.
    auto worker=backend.positive_nni_worker();
    unsigned width=1;
    expect(!worker->refinement_root_likelihoods(roots,4),"Small team entered refinement batching");
    auto zero=backend.with_parameters({.4,0.,.2});
    expect(!zero->refinement_root_likelihoods(roots,8),"Zero transfer entered projection reuse");
    {
        aioi::detail::CpuBudget cpu(100.);
        expect(!worker->refinement_root_likelihoods(roots,8),"CPU limit admitted refinement helpers");
    }
    const auto empty=worker->working_memory_bytes();
    expect(worker->refinement_root_likelihoods(roots,8,&width)==serial && width==8,
           "Projected refinement changed the ordered table or missed eight lanes");
    expect(worker->working_memory_bytes()>empty+256*511*2*sizeof(double),
           "Missing projection and observation storage");
    aioi::NniCandidates changes(gene);
    expect(changes.next(),"Missing changed refinement tree");
    const aioi::RootCandidates changed(changes.tree());
    const auto fresh=backend.search_root_likelihoods(changed,1);
    const auto hits=worker->cache_statistics().subtree_hits;
    {
        aioi::TimingSession profile(true);
        expect(fresh && worker->refinement_root_likelihoods(changed,8)==fresh,
               "Changed candidate reused an incompatible projection");
        const auto calls=profile.counters()[static_cast<std::size_t>(aioi::TimingCounter::dtl_recipient_calls)];
        expect(worker->cache_statistics().subtree_hits>hits && calls<3*(tips-2),
               "Refinement failed to reuse directional projections");
    }
    {
        aioi::detail::CpuBudget deadline({},advance_clock,2.5,advance_clock);
        expect(!worker->refinement_root_likelihoods(roots,8),"Interrupted refinement returned a partial table");
    }
    expect(worker->refinement_root_likelihoods(roots,8)==serial,
           "Interrupted refinement contaminated the next table");

    // At the real directional size floor, require actual join helpers.
    std::vector<unsigned char> mask(serial->size());
    for(std::size_t i=0;i<mask.size();i+=7) mask[i]=1;
    const auto full=backend.search_positive_root_likelihoods(roots,.35,1);
    {
        // A CPU ceiling retains the original uncached directional path.
        aioi::detail::CpuBudget cpu(1000.);
        const auto reference=backend.search_positive_root_likelihoods(roots,.35,1);
        expect(full && full==reference,"Ordered direction reuse changed a score");
    }
    aioi::TimingSession timing(true);
    const auto sparse=EtaScreen::sample(backend,roots,.35,mask,4);
    expect(full && sparse && sparse->size()==mask.size() && full->size()==mask.size() &&
           timing.json().find("\"threads\":4,")!=std::string::npos,"Masked joins missed four-way dispatch");
    for(std::size_t i=0;i<mask.size();++i)
        expect(mask[i]?sparse->at(i)==full->at(i):std::isnan(sparse->at(i)),"Parallel masked score changed");
    aioi::MemoryPlan plan;
    plan.planned_peak=plan.limit=std::numeric_limits<std::size_t>::max();
    aioi::MemoryBudget budget(plan);
    expect(!EtaScreen::sample(backend,roots,.35,mask,4),"Active memory plan admitted helpers");
    expect(!worker->refinement_root_likelihoods(roots,8),"Active memory plan admitted refinement helpers");
}

void check_eta_waves(const aioi::SearchModel& model) {
    const auto grid=EtaScreen::large_grid();
    // Each row is close to the cutoff only at the two ends of one
    // coarse interval. For three columns the mask sizes are 1, 1, 2.
    const auto run=[&](std::size_t lanes,std::vector<unsigned> widths,unsigned failures=0) {
        const auto n=widths.size();
        const auto caller=std::this_thread::get_id();
        std::array<std::vector<unsigned>,8> calls;
        const auto sample=[&](std::size_t lane,double eta,EtaScreen::Mask mask,unsigned width)
                -> EtaScreen::Samples {
            std::vector<double> scores(n+1,-50.);
            for(std::size_t r=0;r<scores.size();++r) {
                const auto left=4*std::min(r,n-1);
                if(eta==grid[left] || eta==grid[left+4]) scores[r]=-1.002;
            }
            if(mask.empty()) {
                if(width!=1) throw std::runtime_error("Shared a start or coarse knot");
            } else {
                if(lane>=n || eta!=grid[4*lane+2] || !mask[lane] ||
                   (lane==0)!=(std::this_thread::get_id()==caller))
                    throw std::runtime_error("Refinement order or caller changed");
                auto& attempts=calls.at(lane);
                attempts.push_back(width);
                if(lane==1 && attempts.size()<=failures) return {};
            }
            return scores;
        };
        auto screen=EtaScreen::compute(model,{},n+1,1,grid,lanes,sample);
        expect(bool(screen)==(failures<2),"Published incomplete wave or lost serial retry");
        const bool shared=std::ranges::any_of(widths,[](auto width){return width>1;});
        if(screen) expect(screen->shared_refinement==shared &&
            screen->omitted==std::vector<unsigned char>(n+1,1),"Changed sparse decisions");
        for(std::size_t i=0;i<n;++i) {
            std::vector<unsigned> attempts{widths[i]};
            if(i==1 && failures) attempts.push_back(1);
            expect(calls[i]==attempts,"Changed worker allocation, tie order or retry count");
        }
    };
    run(8,{4});
    run(8,{4,4});
    run(8,{2,2,4});
    run(8,{2,2,2,2});
    run(8,{2,2,1,1,2});
    run(8,{1,1,1,1,1,1,2});
    run(7,{1,1,1});
    run(8,{2,2,4},1);
    run(8,{2,2,4},2);
    {
        aioi::detail::CpuBudget cpu(1000.);
        run(8,{1,1,1});
    }
    {
        aioi::detail::CpuBudget wall({},aioi::detail::process_cpu_seconds,1000.);
        run(8,{2,2,4});
        run(8,{4,4},1);
    }
    {
        aioi::detail::CpuBudget wall({},aioi::detail::process_cpu_seconds,899.);
        run(8,{1,1,1});
    }
}

void check_eta_refinements(aioi::SearchModel model) {
    constexpr std::size_t count=67;
    model.eta=.2;
    model.eta_penalty=3.;
    model.eta_precision=4.;
    model.eta_center=.3;
    aioi::JointScore base;
    base.sequence=-1.e7;
    const auto likelihood=[](std::size_t r,double eta) {return -50000.-r-(100.+r)*eta;};
    const auto objective=[&](double eta,double score) {
        return base.sequence+score+aioi::eta_regularization(eta,model.eta_penalty,model.eta_precision,model.eta_center);
    };
    EtaScreen screen;
    for(double eta:{.2,0.,.5,1.}) {
        auto& scores=screen.seeds.emplace_back(eta,std::vector<double>(count)).second;
        for(std::size_t r=0;r<count;++r) scores[r]=likelihood(r,eta);
    }
    screen.first_knot={EtaScreen::large_grid().front(),std::vector<double>(count)};
    for(std::size_t r=0;r<count;++r) screen.first_knot.second[r]=likelihood(r,screen.first_knot.first);
    const auto starts=screen.seeds;
    std::vector<std::size_t> survivors;
    std::atomic<unsigned> calls=0,workers=0;
    const auto caller=std::this_thread::get_id();
    const auto sample=[&](std::size_t lane,double eta,EtaScreen::Mask mask,unsigned width)->EtaScreen::Samples {
        ++calls;workers+=width;
        if(lane>=8 || !width || width>4 || (eta>.0002 && width!=1) ||
           (lane==0)!=(std::this_thread::get_id()==caller) || mask.size()!=count)
            throw std::runtime_error("Unexpected Brent sampling team");
        std::vector<double> values(count,std::numeric_limits<double>::quiet_NaN());
        for(std::size_t r=0;r<count;++r) {
            if(mask[r]!=!screen.omitted[r]) throw std::runtime_error("Incorrect survivor mask");
            if(mask[r]) values[r]=likelihood(r,eta);
        }
        return values;
    };
    for(std::size_t n:{8,9,11,23,32,33}) {
        screen.omitted.assign(count,1);
        survivors.clear();
        for(std::size_t i=0;i<n;++i) {
            survivors.push_back(2*i+1);
            screen.omitted[survivors.back()]=0;
        }
        calls=0;workers=0;
        const auto rows=screen.sample_brent(model,base,survivors,8,sample);
        if(n==8 || n==33) {
            expect(!calls && rows.empty(),"Unprofitable survivor count sampled extra columns");
            continue;
        }
        expect(calls==11 && workers==16 && rows.size()==n && screen.seeds==starts,
               "Changed start charge or shared work");
        for(std::size_t i=0;i<n;++i) {
            const auto r=survivors[i];
            const auto& row=rows[i];
            std::size_t k=0;
            const auto best=objective(0.,likelihood(r,0.));
            const auto fit=aioi::maximize_bounded(0.,1.,0.,best,[&](double x,double& value) {
                value=objective(x,likelihood(r,x));
                if(x>0. && x<1.) {
                    expect(row.trials.at(k++).first==x && row.lookup(r,x)==likelihood(r,x) &&
                           !row.lookup(r+1,x) && !row.lookup(r,std::nextafter(x,1.)),
                           "Brent trial order, root or exact eta key changed");
                }
                return true;
            },2e-5,24);
            expect(fit.complete && fit.x==0 && fit.value==best && fit.trials==13 && k==row.trials.size(),
                   "Unexpected boundary optimum or trial count");
        }
    }
    survivors.resize(11);
    for(std::size_t r=22;r<count;++r) screen.omitted[r]=1;
    const auto skipped=[&](std::size_t lanes=8) {
        calls=0;
        expect(screen.sample_brent(model,base,survivors,lanes,sample).empty() && !calls,"Ineligible prefetch");
    };
    skipped(7);
    {aioi::detail::CpuBudget cpu(60.);skipped();}
    {aioi::detail::CpuBudget wall({},aioi::detail::process_cpu_seconds,899.);skipped();}
    {aioi::MemoryPlan plan;plan.limit=plan.planned_peak=std::numeric_limits<std::size_t>::max();
     aioi::MemoryBudget memory(plan);skipped();}
    base.sequence=-1.e12;skipped();base.sequence=-1.e7;
    model.eta_precision=1000.;skipped();model.eta_precision=4.;
    screen.first_knot.second[1]=likelihood(1,0.)+.1;
    skipped();screen.first_knot.second[1]=likelihood(1,screen.first_knot.first);
    screen.seeds.front().second[1]=std::numeric_limits<double>::quiet_NaN();
    skipped();screen.seeds=starts;
    const auto reject=[&](const std::function<void(EtaScreen::Samples&)>& corrupt,unsigned attempts=11) {
        const auto fail=[&](std::size_t lane,double eta,EtaScreen::Mask mask,unsigned width) {
            auto scores=sample(lane,eta,mask,width);
            if(lane==1 && eta<.001) corrupt(scores);
            return scores;
        };
        calls=0;
        expect(screen.sample_brent(model,base,survivors,8,fail).empty() && calls==attempts && screen.seeds==starts,
               "Bad second wave published partial rows or damaged starts");
    };
    reject([](auto& scores) {scores.reset();},12); // Includes one serial retry.
    reject([](auto& scores) {scores->pop_back();},12);
    reject([](auto&) {throw std::bad_alloc();});
    reject([](auto&) {throw std::system_error(std::make_error_code(std::errc::resource_unavailable_try_again));});
    reject([](auto&) {throw aioi::Error(aioi::ExitCode::numerical,"Failed optional column");});
    reject([](auto& scores) {(*scores)[1]=std::numeric_limits<double>::quiet_NaN();});
    reject([&](auto& scores) {(*scores)[1]=likelihood(1,0.);});        // Near tie with prior.
    reject([&](auto& scores) {(*scores)[1]=likelihood(1,0.)-.003;});  // Steep curvature.
    reject([](auto& scores) {(*scores)[1]-=1.;});                     // Nonmonotone.
    {
        std::atomic<int> stop=0;
        aioi::detail::CpuBudget budget({});
        budget.watch(&stop);
        calls=0;
        const auto interrupt=[&](std::size_t lane,double eta,EtaScreen::Mask mask,unsigned width) {
            if(lane==0) stop=1;
            return sample(lane,eta,mask,width);
        };
        expect(screen.sample_brent(model,base,survivors,8,interrupt).empty() && calls==8 &&
               aioi::detail::CpuBudget::expired(),"Interrupted first wave launched more work");
    }
    const auto retry=screen.sample_brent(model,base,survivors,8,sample);
    expect(retry.size()==11,"Failed wave poisoned retry");
    // A hint equal to a golden request is both a charged start and a
    // charged Brent trial, but its likelihood has already been sampled.
    const auto hint=retry.front().trials.front().first;
    model.eta_hint=hint;
    auto& column=screen.seeds.emplace_back(hint,std::vector<double>(count)).second;
    for(std::size_t r=0;r<count;++r) column[r]=likelihood(r,hint);
    calls=0;
    const auto overlap=screen.sample_brent(model,base,survivors,8,sample);
    expect(calls==10 && overlap.size()==retry.size() && overlap.front().trials==retry.front().trials &&
           screen.seeds.size()==5,"Repeated a hint column or changed Brent order");
}

// Independent fixed-32 decision for a nonnegative linear penalty. Use the
// previous prefix cutoff and maximize every adjacent secant, including both
// exterior intervals, regardless of the adaptive sampling order.
std::vector<unsigned char> fixed_grid(const std::map<double,std::vector<double>>& table,
        const std::array<double,32>& grid,const std::array<double,5>& starts,
        long double lower,double penalty) {
    constexpr long double degree=36; // 68 tips, 32 cherries
    const auto logit=[](long double x){return std::log(x/(1-x));};
    std::vector<unsigned char> skipped;
    for(std::size_t r=0;r<table.at(0.).size();++r) {
        const auto score=[&](double eta) -> long double {return table.at(eta)[r];};
        const long double first=grid.front(),last=grid.back();
        auto upper=std::max(score(grid.front())-degree*std::log1p(-first),
                            score(grid.back())-degree*std::log(last)-penalty*last);
        for(std::size_t i=1;i<grid.size();++i) {
            const long double x=grid[i-1],y=grid[i];
            const auto a=score(grid[i-1]),b=score(grid[i]);
            const auto slope=(b-a+degree*std::log((1-x)/(1-y)))/(logit(y)-logit(x));
            const auto t=std::clamp(slope/degree,x,y);
            const auto peak=a+slope*(logit(t)-logit(x))+degree*std::log((1-t)/(1-x));
            upper=std::max(upper,std::max({a,b,peak})-penalty*x);
        }
        skipped.push_back(upper+1<lower);
        for(double eta:starts) lower=std::max(lower,score(eta)-penalty*eta);
    }
    return skipped;
}

void check_adaptive_eta_screen() {
    const auto species=aioi::parse_newick(balanced(0,256)+";",true);
    const auto gene=aioi::parse_newick(balanced(0,68)+";",false);
    std::map<std::string,std::string> mapping;
    aioi::Alignment alignment;
    alignment.sites=alignment.columns=12;
    for(unsigned i=0;i<68;++i) {
        const auto label="g"+std::to_string(i);
        const auto j=i%8==1?i+1:i%8==2?i-1:i;
        mapping[label]="g"+std::to_string(j*256/68);
        for(unsigned k=0;k<12;++k) alignment.masks[label].push_back(1U<<((i+k+i/(k+1))%4));
    }
    const auto dt=aioi::Datatype::dna;
    aioi::SequenceLikelihood sequence(alignment,aioi::make_substitution(aioi::parse_model("JC",dt),dt));
    aioi::UndatedDtl backend(species,quality(species,1.),mapping,{.1,.1,.2});
    aioi::SearchModel model{sequence,&backend,.35,{},{}};
    check_eta_waves(model);
    check_eta_refinements(model);
    const aioi::RootCandidates roots(gene);
    constexpr std::size_t count=133;
    const auto grid=EtaScreen::large_grid();
    const std::array starts{.35,0.,.2,.5,1.};
    std::map<double,std::vector<double>> table;
    const auto full=[&](double eta) {
        auto scores=eta==0. ? backend.search_root_likelihoods(roots)
                            : backend.search_positive_root_likelihoods(roots,eta,1);
        expect(scores && scores->size()==count,"Missing fixed eta column");
        table.emplace(eta,std::move(*scores));
    };
    for(double eta:grid) full(eta);
    for(double eta:starts) full(eta);
    const auto check_column=[&](const aioi::UndatedDtl& worker,double eta,EtaScreen::Mask mask,unsigned width=1) {
        auto scores=EtaScreen::sample(worker,roots,eta,mask,width);
        if(!scores || scores->size()!=count) throw std::runtime_error("Missing adaptive column");
        const auto& reference=std::as_const(table).at(eta);
        for(std::size_t r=0;r<count;++r) {
            if((mask.empty() || mask[r]) ? (*scores)[r]!=reference[r] : !std::isnan((*scores)[r]))
                throw std::runtime_error("Masked directional score or unrequested cell changed");
        }
        return scores;
    };
    std::vector<unsigned char> mask(count);
    expect(!EtaScreen::sample(backend,roots,.2,mask),"Empty selection accepted");
    mask.back()=1;
    check_column(backend,grid[1],mask);
    for(std::size_t i=0;i<count;i+=7) mask[i]=1;
    check_column(backend,grid[30],mask);
    for(auto& bit:mask) bit=!bit;
    check_column(backend,.5,mask);
    expect(!EtaScreen::sample(backend,roots,0.,mask),"Selected eta-zero table accepted");
    const auto zero=backend.with_parameters({.1,0.,.2});
    expect(!EtaScreen::sample(*zero,roots,.2,mask),"Selected zero-transfer table accepted");
    const auto negative_zero=backend.with_parameters({.1,-0.,.2});
    expect(!EtaScreen::sample(*negative_zero,roots,.2,mask,4) &&
           !EtaScreen::sample(backend,roots,-0.,mask,4),"Signed zero admitted to masked joins");
    mask.back()=2;
    expect(!EtaScreen::sample(backend,roots,.2,mask),"Nonbinary selection accepted");
    mask.pop_back();
    expect(!EtaScreen::sample(backend,roots,.2,mask),"Short selection accepted");

    std::array<std::unique_ptr<aioi::UndatedDtl>,8> workers;
    for(auto& worker:workers) worker=backend.positive_nni_worker();
    const auto sample=[&](std::size_t lane,double eta,EtaScreen::Mask selected,unsigned width) {
        return check_column(*workers.at(lane),eta,selected,width);
    };
    // The two perturbations straddle the first edge's finest-grid cutoff.
    for(double penalty:{0.,1.19588988,1.19589008}) {
        model.eta_penalty=penalty;
        aioi::JointScore base;
        base.reconciliation=backend.evaluate(gene,model.eta).log_likelihood;
        base.parameter_prior=-penalty*model.eta;
        base.update_objective();
        const auto fixed=fixed_grid(table,grid,starts,static_cast<long double>(base.reconciliation)+base.parameter_prior,penalty);
        aioi::TimingSession timing(true);
        const auto screen=EtaScreen::compute(model,base,count,36,grid,workers.size(),sample);
        expect(screen && screen->omitted==fixed && screen->seeds.size()==starts.size(),
               "Adaptive decisions or starts differ from fixed grid");
        for(std::size_t i=0;i<starts.size();++i)
            expect(screen->seeds[i].first==starts[i] && screen->seeds[i].second==table.at(starts[i]),
                   "Changed Brent start order or score");
        if(penalty) {
            expect(fixed.front()==(penalty>1.19588998),"Cutoff did not change the first decision");
            continue;
        }
        const auto physical=timing.counters()[static_cast<std::size_t>(aioi::TimingCounter::root_eta_bound_scores)];
        expect(screen->shared_refinement && physical==14*count+8+4 && std::ranges::count(fixed,1)==128,
               "Expected nine coarse knots, five starts and two sparse refinements");
        aioi::RootCandidates cursor(gene);
        auto incumbent=base.objective;
        std::size_t r=0,trials=0;
        while(cursor.next()) {
            const auto fit=aioi::profile_root_eta(cursor.view(),backend,base,model.eta,0.,trials,64*count);
            expect(fit.complete && (!fixed.at(r) || fit.score.objective+1<incumbent),
                   "A skipped root was competitive under ordinary Brent profiling");
            if(fit.score.objective>incumbent+1e-8) incumbent=fit.score.objective;
            ++r;
        }
        expect(r==count && incumbent>base.objective,"Incomplete or uncompetitive scalar fixture");

        // Compare every interior sample, including ones that cannot win.
        // The prior changes the optimum, not the fixed-rate likelihoods.
        auto boundary=model;
        boundary.eta_penalty=1500.;
        auto subset=*screen;
        subset.omitted.assign(count,1);
        std::array<std::size_t,11> selected{};
        for(std::size_t j=0;j<selected.size();++j) {
            selected[j]=j*(count-1)/(selected.size()-1);
            subset.omitted[selected[j]]=0;
        }
        const auto rows=subset.sample_brent(boundary,base,selected,workers.size(),
            [&](std::size_t lane,double x,EtaScreen::Mask mask,unsigned width) {
                return EtaScreen::sample(*workers.at(lane),roots,x,mask,width);
            });
        expect(rows.size()==selected.size(),"Missing native Brent samples");
        aioi::RootCandidates other(gene);
        std::size_t next=0,used=0;
        for(const auto& row:rows) {
            while(next<=row.root) {expect(other.next(),"Missing selected edge");++next;}
            const auto fit=aioi::profile_root_eta(other.view(),backend,base,model.eta,
                boundary.eta_penalty,used,64*selected.size());
            expect(fit.complete && fit.eta==0. && fit.evaluations==starts.size()+2+row.trials.size(),
                   "Native boundary profile diverged");
            for(auto [x,value]:row.trials)
                expect(std::abs(backend.evaluate(other.view(),x).log_likelihood-value)<1e-9,
                       "Shared likelihood differs from scalar trial");
        }
        expect(used==selected.size()*(starts.size()+13),"Changed aggregate scalar trial count");
    }

    // A constant log likelihood with degree bound one clears every finest
    // secant but no two-step secant. Force all 32 columns, including 28..31.
    model.eta_penalty=0.;
    model.eta_hint=.2;
    std::array<std::atomic<unsigned>,32> visits{};
    const auto constant=[&](std::size_t,double eta,EtaScreen::Mask) -> EtaScreen::Samples {
        const auto it=std::ranges::find(grid,eta);
        if(it!=grid.end()) ++visits[static_cast<std::size_t>(it-grid.begin())];
        return std::vector<double>{-1.002};
    };
    const auto dense=EtaScreen::compute(model,{},1,1,grid,constant);
    expect(dense && dense->omitted[0] && dense->seeds.size()==5 &&
           std::ranges::all_of(visits,[](const auto& n){return n==1;}),"Degenerate grid missed or repeated a knot");
    const auto interrupted=[&](std::size_t lane,double eta,EtaScreen::Mask selected) {
        return eta==grid[29]?EtaScreen::Samples{}:constant(lane,eta,selected);
    };
    expect(!EtaScreen::compute(model,{},1,1,grid,interrupted),"Published a partial refinement");
    for(auto failing_lane:{0u,2u}) {
        std::atomic<unsigned> finished=0;
        const auto fail=[&](std::size_t lane,double eta,EtaScreen::Mask selected) {
            if(lane==failing_lane) throw std::bad_alloc();
            auto column=constant(lane,eta,selected);
            ++finished;
            return column;
        };
        try {
            (void)EtaScreen::compute(model,{},1,1,grid,fail);
            expect(false,"Lost column failure");
        } catch(const std::bad_alloc&) {
            expect(finished==7,"A sampling lane outlived a failed wave");
        }
    }
    for(double bad:{.2,grid[29],grid[30]}) {
        const auto nonfinite=[&](std::size_t lane,double eta,EtaScreen::Mask selected) {
            auto column=constant(lane,eta,selected);
            if(eta==bad) column->front()=std::numeric_limits<double>::quiet_NaN();
            return column;
        };
        const auto kept=EtaScreen::compute(model,{},1,1,grid,nonfinite);
        expect(kept && !kept->omitted[0],"Nonfinite sample certified an omission");
    }
}

void check_parallel_root_profiles(unsigned species_tips=32,unsigned tips=253) {
    const auto species=aioi::parse_newick(balanced(0,species_tips)+";",true);
    const auto gene=aioi::parse_newick(balanced(0,tips)+";",false);
    aioi::Alignment alignment;
    alignment.datatype=aioi::Datatype::dna;
    alignment.columns=alignment.sites=12;
    std::map<std::string,std::string> mapping;
    for(unsigned i=0;i<tips;++i) {
        const auto label="g"+std::to_string(i);
        mapping[label]="g"+std::to_string(i%species_tips);
        auto& masks=alignment.masks[label];
        for(unsigned site=0;site<alignment.sites;++site)
            masks.push_back(1U<<((i+site+i/(site+1))%4));
    }
    const auto substitution=aioi::make_substitution(aioi::parse_model("GTR+R4",alignment.datatype),alignment.datatype);
    auto run=[&](unsigned workers,std::size_t cap,aioi::DtlParameters rates={.4,.05,.2}) {
        aioi::SequenceLikelihood sequence(alignment,substitution);
        aioi::UndatedDtl backend(species,quality(species,.9),mapping,rates);
        aioi::SearchModel model{sequence,&backend,.13,{},{}};
        model.profile_root_eta=true;
        aioi::SearchOptions options;
        options.root_search="all";
        options.optimize_branches=false;
        options.spr_scoring_workers=std::max(1u,workers);
        options.max_rounds=1;
        options.max_evaluations=cap;
        options.parallel_root_profiles=workers>1;
        auto result=aioi::search_joint(gene,model,options);
        return std::pair{std::move(result),model.eta};
    };
    if(species_tips<32) {
        constexpr std::size_t cap=421;
        auto compare_workers=[&](aioi::DtlParameters rates,unsigned expected) {
            const auto [serial,serial_eta]=run(1,cap,rates);
            const auto [parallel,parallel_eta]=run(8,cap,rates);
            expect(parallel.root_eta_workers_used==expected &&
                   parallel.evaluations==cap && parallel.root_candidates==serial.root_candidates,
                   "Small species-tree root profiles selected an unexpected worker count");
            expect(parallel.trace==serial.trace && parallel.score.objective==serial.score.objective &&
                   parallel.score.reconciliation==serial.score.reconciliation && parallel_eta==serial_eta &&
                   aioi::canonical_newick(parallel.tree,true)==aioi::canonical_newick(serial.tree,true),
                   "Small species-tree root profiles changed the ordered result");
        };
        compare_workers({.4,0.,.2},1);
        compare_workers({.4,.05,.2},4);
        // With high duplication and loss, the contraction guard disables screening.
        compare_workers({19.4,.55,20.},tips>=258 ? 8 : 4);
    }
    // Exercise both the short initial allowance and the reuse of ready slots
    // across batches before an incomplete root is handled by the serial path.
    // The smaller fixture completes all 251 roots before 5,200 trials.
    for(const std::size_t cap:{181,421,tips<200 ? 2600 : 5200}) {
        const auto [serial,serial_eta]=run(1,cap);
        for(const auto workers:{4u,16u,64u}) {
            if(species_tips<32 && workers>4) break;
            const auto [parallel,parallel_eta]=run(workers,cap);
            expect(parallel.root_eta_workers_used==workers && parallel.root_eta_evaluations==cap-1 &&
                   parallel.root_candidates>(cap==181?4:cap==421?12:128) && parallel.stop_reason=="max-evaluations",
                   "The ordered root-profile batches and serial tail were not both exercised");
            expect(parallel.trace==serial.trace && parallel.score.objective==serial.score.objective &&
                   parallel.score.reconciliation==serial.score.reconciliation && parallel_eta==serial_eta &&
                   parallel.root_candidates==serial.root_candidates && parallel.evaluations==serial.evaluations &&
                   aioi::canonical_newick(parallel.tree,true)==aioi::canonical_newick(serial.tree,true),
                   "Parallel root profiles changed the score, selected root, or charged evaluation order");
        }
    }

    constexpr std::size_t full_cap=24000;
    const auto [serial,serial_eta]=run(1,full_cap);
    aioi::TimingSession timing(true);
    const auto [screened,screened_eta]=run(4,full_cap);
    const auto roots=2*tips-3;
    const auto bound_scores=timing.counters()[static_cast<std::size_t>(aioi::TimingCounter::root_eta_bound_scores)];
    expect(serial.root_candidates==roots && screened.root_candidates==roots,
           "Large allowance did not complete all ordered root candidates");
    expect(bound_scores==9*roots && screened.root_eta_evaluations>=bound_scores && screened.evaluations<=full_cap,
           "Root envelope sampling exceeded the allowance or was left uncharged");
    expect(screened.score.objective==serial.score.objective && screened_eta==serial_eta &&
           aioi::canonical_newick(screened.tree,true)==aioi::canonical_newick(serial.tree,true),
           "Root envelope changed the selected fitted tree");
}

void check_large_root_profiles() {
    using namespace aioi;
    // Eight repeated blocks, with four copies per observed species. The
    // scalar worker scan keeps 29 edges and takes 13 Brent trials on each.
    constexpr unsigned tips=8192,roots=2*tips-3,kept=29;
    const auto species=parse_newick(balanced(0,257)+";",true);
    const auto gene=parse_newick(balanced(0,tips)+";",false);
    std::map<std::string,std::string> mapping;
    Alignment data;
    data.datatype=Datatype::dna;
    data.columns=data.sites=4;
    for(unsigned i=0;i<tips;++i) {
        const auto label="g"+std::to_string(i);
        mapping[label]="g"+std::to_string((i%1024)/4);
        for(unsigned j=0;j<4;++j) data.masks[label].push_back(1U<<((i+j+i/(j+1))%4));
    }
    const auto spec=parse_model("GTR+R4",data.datatype);
    SubstitutionParameters params;
    const detail::FreeRateLine line{spec,params};
    SequenceLikelihood sequence(data,make_substitution(spec,data.datatype));
    UndatedDtl backend(species,quality(species,1.),mapping,{.1,.05,.2});
    SearchModel model{sequence,&backend,0.,{},{}};
    model.eta_penalty=1500.;
    model.profile_root_eta=true;
    model.free_rate_line=&line;
    SearchOptions options;
    options.root_search="all";
    options.optimize_branches=false;
    options.spr_scoring_workers=8;
    options.parallel_root_profiles=true;
    options.max_evaluations=1+64*roots;
    options.max_rounds=1;

    // End the fixture at the next neighborhood, after consuming every root.
    TimingSession timing(true);
    detail::CpuBudget budget({},detail::process_cpu_seconds,2000.,[] {
        const auto* t=TimingSession::current();
        return t && t->phases()[static_cast<std::size_t>(TimingPhase::nni_generation)].calls?2000.:0.;
    });
    const auto result=search_joint(gene,model,options);
    expect(result.stop_reason=="max-wall-seconds" && result.root_candidates==roots &&
           result.root_eta_evaluations==roots*(32+4)+kept*13 && result.evaluations==1+result.root_eta_evaluations &&
           result.root_eta_workers_used==8 && model.eta==0. && result.score.objective==result.starting_objective &&
           !result.root_moves,"Shared Brent profiles changed charges, root selection or exit");
    expect(timing.phases()[static_cast<std::size_t>(TimingPhase::root_eta_profile)].calls==kept &&
           timing.phases()[static_cast<std::size_t>(TimingPhase::reconciliation_evaluate)].calls==1,
           "Expected only the initial scalar evaluation and all ordered survivor profiles");
}

void check_small_profile_evictions() {
    using namespace aioi;
    const auto species=parse_newick(balanced(0,24)+";",true);
    const auto gene=parse_newick(balanced(0,72)+";",false);
    const auto q=quality(species,.9);
    std::map<std::string,std::string> mapping;
    for(unsigned i=0;i<72;++i)
        mapping["g"+std::to_string(i)]="g"+std::to_string((5*i+i/24)%24);
    const UndatedDtl model(species,q,mapping,{.1,.1,.2});
    expect(!model.with_parameters({.1,0.,.2})->root_profile_worker(),"Unexpected small DL worker");
    for(auto rates:{DtlParameters{.1,.1,.2},DtlParameters{.24,.04,.3}}) {
        auto ordinary=model.with_parameters(rates);
        auto worker=ordinary->root_profile_worker();
        expect(worker && !worker->cache_statistics().entries,"Expected a fresh root profile worker");
        // The legacy traversal with both caches disabled recomputes every join.
        const UndatedDtl cold(species,q,mapping,rates,"uniform",true,true,false);
        for(auto limits:{InsideCacheLimits{},InsideCacheLimits{32768,64},InsideCacheLimits{}}) {
            InsideCacheBudget budget(limits);
            RootCandidates roots(gene);
            RootInsideReuse a(ordinary.get(),gene,0.,RootInsideReuse::EtaProfile::active_incumbent);
            RootInsideReuse b(worker.get(),gene,0.,RootInsideReuse::EtaProfile::active_incumbent);
            const auto before=worker->cache_statistics();
            for(unsigned edge=0;edge<16;++edge) {
                expect(roots.next(),"Missing profile root");
                // New eta values turn over the raw LRU while repeated trials hit live clades.
                for(double eta:{.2,1.,0.,.35+.01*edge,.73-.01*edge}) {
                    const auto fit=worker->evaluate(roots.view(),eta);
                    const auto ref=ordinary->evaluate(roots.view(),eta);
                    const auto x=worker->cache_statistics(),y=ordinary->cache_statistics();
                    expect(fit.log_likelihood==ref.log_likelihood && fit.bilinear_operations==ref.bilinear_operations &&
                           x.raw_join_hits==y.raw_join_hits && x.subtree_hits==y.subtree_hits &&
                           x.directional_hits==y.directional_hits && x.lru_evictions==y.lru_evictions &&
                           x.bytes==y.bytes && x.entries==y.entries && x.bytes<=limits.bytes &&
                           x.entries<=x.effective_entry_limit && x.effective_entry_limit<=limits.entries,
                           "Profile worker changed cache admission, work or score");
                    InsideCacheBudget disabled({0,0});
                    const auto full=cold.evaluate(roots.tree(),eta);
                    expect(std::isfinite(fit.log_likelihood) && fit.log_likelihood==full.log_likelihood &&
                           fit.log_unconditional==full.log_unconditional &&
                           fit.log_ascertainment_correction==full.log_ascertainment_correction,
                           "Evicted profile row differs from cold recomputation");
                }
            }
            const auto after=worker->cache_statistics();
            expect(after.lru_evictions>before.lru_evictions+limits.entries &&
                   after.raw_join_hits>before.raw_join_hits,"Profile failed to turn over the raw cache");
        }
    }
}

void check_verified_rates() {
    using namespace aioi;
    const auto species=parse_newick(balanced(0,257)+";",true);
    const auto tree=parse_newick(balanced(0,4096)+";",false);
    std::map<std::string,std::string> mapping;
    Alignment alignment;
    alignment.datatype=Datatype::dna;
    alignment.sites=alignment.columns=1;
    for(unsigned i=0;i<4096;++i) {
        const auto name="g"+std::to_string(i);
        mapping[name]="g"+std::to_string((i*37)%256);
        alignment.masks[name]={1};
    }
    const auto detection=quality(species,.93);
    const DtlParameters start{.13,.003,.21};
    const UndatedDtl base(species,detection,mapping,start,"crown");
    {
        unsigned workers=1;
        detail::TransferHandoff::RateTrials plan(tree,base,8,workers);
        // Revisit a point after changing each parameter. Even a leaf bank
        // or a constant join carried across generations breaks this test.
        for(const auto p:{start,DtlParameters{.15,.003,.21},DtlParameters{.15,.005,.21},
                           DtlParameters{.15,.005,.11},start}) {
            const double eta=p.loss==.11?.025:.2;
            const auto got=plan.score(p,eta);
            const UndatedDtl fresh(species,detection,mapping,p,"crown",true,false,false,
                                     RecipientAggregation::positive_subtrees,ReferenceSolve::batched);
            const auto ref=fresh.evaluate(tree,eta);
            expect(got && workers==8 && std::isfinite(ref.log_likelihood) &&
                   std::abs(got->log_unconditional-ref.log_unconditional)<1e-8 &&
                   got->log_ascertainment_correction==ref.log_ascertainment_correction &&
                   std::abs(got->log_likelihood-ref.log_likelihood)<1e-8 &&
                   got->bilinear_operations<ref.bilinear_operations,"Stale or unshared rate graph");
        }
        expect(base.cache_statistics().entries==0,"A cold rate graph polluted the scalar cache");
        InsideCacheBudget limited({262144,8});
        expect(!detail::TransferHandoff::RateTrials(tree,base,8,workers).enabled(),
               "Rate graph ignored the inside cache limit");
    }

    SequenceLikelihood sequence(alignment,make_substitution(parse_model("JC",Datatype::dna),Datatype::dna));
    static std::size_t charged,stop;
    static double elapsed;
    const auto run=[&](std::optional<double> wall,std::size_t cap,unsigned workers,
                       std::size_t interrupt=100,double jump=100.) {
        DtlParameters rates=start;
        std::unique_ptr<ReconciliationBackend> owner=base.with_parameters(start);
        const auto* original=owner.get();
        SearchModel model{sequence,original,.2,{}};
        model.eta_penalty=.3;
        model.eta_precision=2.;
        model.eta_center=.12;
        const auto initial=score_tree(tree,sequence,original,model.eta,.3,2.,.12);
        auto score=initial;
        charged=7;
        stop=interrupt;
        elapsed=jump;
        detail::CpuBudget clock({},detail::process_cpu_seconds,wall,[] {return charged>=stop?elapsed:0.;});
        const auto fit=detail::refine_handoff_rates(tree,score,model,rates,owner,charged,7+cap,workers);
        expect(charged==7+fit.trials+fit.checks && charged<=7+cap &&
               model.reconciliation==owner.get() && initial.sequence==score.sequence,
               "Refinement lost charges, sequence or backend ownership");
        if(fit.accepted) {
            const UndatedDtl fresh(species,detection,mapping,rates,"crown",true,true,false);
            const auto check=score_tree(tree,sequence,&fresh,model.eta,.3,2.,.12);
            expect(fit.checks==1 && score.objective>initial.objective+1e-8 &&
                   std::abs(check.objective-score.objective)<1e-8 &&
                   check.parameter_prior==score.parameter_prior,"Unchecked refinement accepted");
        } else {
            expect(owner.get()==original && rates.duplication==start.duplication &&
                   rates.transfer==start.transfer && rates.loss==start.loss &&
                   model.eta==.2 && score.objective==initial.objective,
                   "Unverified trial replaced the handoff incumbent");
        }
        return fit;
    };
    expect(!run({},19,8).trials && !run(29.,19,8).trials && !run(90.,19,4).trials &&
           !run(90.,1,8).trials,"Refinement bypassed admission or reserved check");
    const auto cut=run(90.,19,8,9);
    expect(cut.trials==2 && !cut.checks && cut.stop=="max-wall-seconds","Late deadline poll");
    const auto reserve=run(90.,19,8,9,20.);
    expect(reserve.trials==2 && !reserve.checks && reserve.stop=="main-reserve","Lost main reserve");
    const auto capped=run(90.,3,8);
    expect(capped.trials==2 && capped.accepted && capped.stop=="trial-limit","Lost reserved verification");
    const auto fit=run(90.,19,8);
    expect(fit.trials>=12 && fit.trials<=18 && fit.accepted && fit.workers==8 &&
           fit.stop=="sweep-complete","Rate sweep did not produce a verified gain");
}

void check_transfer_handoff() {
    using namespace aioi;
    const auto species=parse_newick(balanced(0,257)+";",true);
    const auto gene=parse_newick(balanced(0,4096)+";",false);
    std::map<std::string,std::string> mapping;
    for(unsigned i=0;i<4096;++i) {
        // Reverse every second 16-tip copy. A scalar deep F hit still
        // leaves physical grandchildren for the next parent's rotations.
        const auto j=(i/32)*16+((i&16)?15-i%16:i%16);
        mapping["g"+std::to_string(i)]="g"+std::to_string((j*37+j/71)%257);
    }
    const DtlParameters rates{.13,.003,.21};
    const UndatedDtl base(species,quality(species,.93),mapping,rates,"crown");
    auto ordinary=base.with_parameters(rates),fast=base.with_parameters(rates);
    unsigned used=1;
    detail::TransferHandoff handoff(gene,*fast,8,used);
    for(double eta:{0.,.2,.5,1.,0.,1.,.003,.12,.88,.2}) {
        const auto expected=ordinary->evaluate(gene,eta);
        const auto got=handoff.score(eta);
        const auto a=ordinary->cache_statistics(),b=fast->cache_statistics();
        expect(std::isfinite(expected.log_likelihood) && got.log_unconditional==expected.log_unconditional &&
               got.log_ascertainment_correction==expected.log_ascertainment_correction &&
               got.log_likelihood==expected.log_likelihood,"Positive-transfer handoff changed a trial");
        expect(a.bytes==b.bytes && a.entries==b.entries && a.lru_evictions==b.lru_evictions &&
               a.subtree_hits==b.subtree_hits,"Handoff changed scalar cache provenance");
    }
    expect(used==8 && fast->cache_statistics().joins<ordinary->cache_statistics().joins,
           "Positive-transfer handoff did not share ordered work");

    JointScore score;
    score.sequence=-4800000.;
    score.log_mad_root_weight=-.123;
    score.reconciliation=base.evaluate(gene).log_likelihood;
    score.update_objective();
    const auto compare_fit=[&](std::size_t cap,unsigned width,unsigned expected_workers) {
        auto a=base.with_parameters(rates),b=base.with_parameters(rates);
        std::size_t m=3,n=3;
        unsigned workers=1;
        const auto ref=profile_root_eta(gene,*a,score,0.,.41,m,cap,3.5,.37,.13);
        const auto fit=detail::profile_handoff_eta(gene,*b,score,.41,n,cap,3.5,.37,.13,width,workers);
        expect(m==n && n<=cap && fit.evaluations==n-3 && fit.complete==ref.complete &&
               fit.complete==(cap==99) && fit.eta==ref.eta && fit.score.objective==ref.score.objective &&
               fit.score.reconciliation==ref.score.reconciliation &&
               fit.score.parameter_prior==ref.score.parameter_prior &&
               fit.score.log_mad_root_weight==score.log_mad_root_weight && workers==expected_workers,
               "Handoff changed prior, MAD, dispatch, budget or Brent optimum");
    };
    compare_fit(99,8,8);
    compare_fit(5,8,8);
    compare_fit(5,4,1);
    {
        auto zero=base.with_parameters({.13,0.,.21});
        unsigned workers=1;
        detail::TransferHandoff plan(gene,*zero,8,workers);
        plan.score(0.);
        plan.score(.2);
        expect(workers==1,"Transfer plan entered the triangular solver");
    }
    {
        auto other=base.with_parameters(rates);
        RootCacheBudget limited(other.get(),{262144,8});
        unsigned workers=1;
        detail::TransferHandoff plan(gene,*other,8,workers);
        plan.score(0.);
        plan.score(.2);
        expect(workers==1,"Handoff ignored scoped root cache limits");
    }
    {
        InsideCacheBudget limited({262144,8});
        compare_fit(5,8,1);
    }
    {
        detail::CpuBudget cpu(1000.);
        compare_fit(5,8,1);
    }
    {
        MemoryPlan plan;
        plan.planned_peak=plan.limit=std::numeric_limits<std::size_t>::max();
        MemoryBudget memory(plan);
        compare_fit(5,8,1);
    }
    {
        detail::CpuBudget deadline({},advance_clock,2.5,advance_clock);
        std::size_t n=0;
        unsigned workers=1;
        const auto fit=detail::profile_handoff_eta(gene,base,score,0.,n,99,0.,0.,{},8,workers);
        expect(!fit.complete && n==2 && fit.evaluations==2 && workers==8 && detail::CpuBudget::expired(),
               "Handoff ran past the first expired trial poll");
    }
}

void check_triangular_root_profile() {
    using namespace aioi;
    using Plan=detail::RootEtaPlan;
    constexpr unsigned tips=8192;
    const auto species=parse_newick(balanced(0,256)+";",true);
    const auto gene=parse_newick(balanced(0,tips)+";",false);
    std::map<std::string,std::string> mapping;
    for(unsigned i=0;i<tips;++i)
        mapping["g"+std::to_string(i)]="g"+std::to_string(i/32);
    const UndatedDtl backend(species,quality(species,.89),mapping,{.17,-0.,.23});
    const auto worker=backend.positive_nni_worker();
    RootCandidates roots(gene);
    expect(roots.next(),"Missing triangular profile root");
    expect(!Plan::make(*worker,roots),"Plan escaped the active root scan");
    RootInsideReuse reuse(worker.get(),gene,0.,RootInsideReuse::EtaProfile::active_incumbent);
    RootInsideReuse reference(&backend,gene,0.,RootInsideReuse::EtaProfile::active_incumbent);
    {
        InsideCacheBudget limit({1024,2});
        expect(!Plan::make(*worker,roots),"Plan ignored inside limits");
    }
    {
        RootCacheBudget limit(worker.get(),{1024,2});
        expect(!Plan::make(*worker,roots),"Plan ignored root limits");
    }
    {
        detail::CpuBudget cpu(1000.);
        expect(!Plan::make(*worker,roots),"Plan ignored CPU limit");
    }
    {
        MemoryPlan plan;
        plan.planned_peak=plan.limit=std::numeric_limits<std::size_t>::max();
        MemoryBudget budget(plan);
        expect(!Plan::make(*worker,roots),"Plan ignored memory controls");
    }
    for(auto rates:{DtlParameters{.1,0.,0.},DtlParameters{.1,1e-8,.2}}) {
        auto other=backend.with_parameters(rates);
        RootInsideReuse scan(other.get(),gene,0.,RootInsideReuse::EtaProfile::active_incumbent);
        expect(!Plan::make(*other,roots),"Plan crossed a rate boundary");
    }
    for(unsigned i=0;i<3;++i) {
        if(i) for(unsigned j=0;j<8;++j) expect(roots.next(),"Missing strided root");
        auto plan=Plan::make(*worker,roots);
        expect(bool(plan),"Eligible triangular root did not build a plan");
        for(double eta:{i==0?0.:.35,.2,.5,1.,.3819660112501051,0.,1.,.71,.2}) {
            const auto got=plan->score(eta);
            const auto expected=backend.evaluate(roots.view(),eta);
            expect(std::isfinite(got.log_likelihood) &&
                   got.log_unconditional==expected.log_unconditional &&
                   got.log_ascertainment_correction==expected.log_ascertainment_correction &&
                   got.log_likelihood==expected.log_likelihood,"Triangular root trial changed");
        }
        expect(plan->score(1.).bilinear_operations==0 && plan->score(0.).bilinear_operations==0,
               "Repeated endpoints recomputed raw joins");
    }
    auto stale=Plan::make(*worker,roots);
    expect(stale && roots.next(),"Missing root for invalidation test");
    bool expired=false;
    try {(void)stale->score(.2);}
    catch(const Error& error) {expired=error.code()==ExitCode::input;}
    expect(expired,"Plan reused an expired root view");
    // Distant reversed copies can outlive a bounded scalar cache. Use
    // the original scorer if the turnover checks cannot certify reuse.
    std::swap(mapping["g0"],mapping["g4096"]);
    const UndatedDtl rare(species,quality(species,.9),mapping,{.1,0.,.2});
    RootInsideReuse scan(&rare,gene,0.,RootInsideReuse::EtaProfile::active_incumbent);
    expect(!Plan::make(rare,roots),"Folded an ambiguous repeated clade");

    // Widely separated copies of the same mapped clade. Positive F
    // rows fit, but the zero endpoint can evict the first orientation.
    // A narrower set of distinct clades cannot certify FIFO turnover.
    const auto layers=parse_newick(balanced(0,10000)+";",false);
    for(unsigned boundary:{1000U,2200U}) {
        for(unsigned i=0;i<10000;++i) {
            const auto j=i>=6500 && i<6504 ? 8003-i : i;
            const auto mapped=j<boundary ? (j%2 ? j%256 : j/128%256) : j/10%128;
            mapping["g"+std::to_string(i)]="g"+std::to_string(mapped);
        }
        const UndatedDtl repeated(species,quality(species,.93),mapping,{.1,0.,.2});
        auto lane=repeated.positive_nni_worker();
        RootInsideReuse lane_scan(lane.get(),layers,0.,RootInsideReuse::EtaProfile::active_incumbent);
        RootInsideReuse scalar(&repeated,layers,0.,RootInsideReuse::EtaProfile::active_incumbent);
        RootCandidates copies(layers);
        for(unsigned edge=0;edge<3;++edge) {
            for(unsigned j=0;j<(edge?8U:1U);++j) expect(copies.next(),"Missing repeated root");
            auto replay=Plan::make(*lane,copies);
            if(boundary==1000) {
                expect(!replay,"Accepted a direction schedule without certified turnover");
                break;
            }
            expect(bool(replay),"Distant copies lost their ordered profile");
            for(double eta:{.35,0.,.2,.5,1.,.43,0.,1.,.3819660112501051,.15,.21}) {
                const auto got=replay->score(eta);
                const auto expected=repeated.evaluate(copies.view(),eta);
                expect(std::isfinite(got.log_likelihood) &&
                       got.log_unconditional==expected.log_unconditional &&
                       got.log_ascertainment_correction==expected.log_ascertainment_correction &&
                       got.log_likelihood==expected.log_likelihood,"Distant mapped copy changed a trial");
            }
        }
    }

    // This column exceeds the positive LRU. The reversed pair is
    // separated by half a tree, inside the positive reuse interval
    // but beyond the much smaller zero endpoint cache.
    const auto mosaic=parse_newick(balanced(0,12288)+";",false);
    for(unsigned i=0;i<4096;++i) {
        const auto map=[&](unsigned j,unsigned s) {
            mapping["g"+std::to_string(3*i+j)]="g"+std::to_string(s);
        };
        map(0,i%256);
        map(1,i/128);
        map(2,128+i%128);
    }
    mapping["g6504"]="g121";
    mapping["g6505"]="g248";
    mapping["g6506"]="g0";
    const UndatedDtl mixed(species,quality(species,.96),mapping,{.1,0.,.2});
    RootCandidates cursor(mosaic);
    RootInsideReuse mixed_scan(&mixed,mosaic,0.,RootInsideReuse::EtaProfile::active_incumbent);
    expect(cursor.next(),"Missing mosaic root");
    auto plan=Plan::make(mixed,cursor);
    expect(bool(plan),"Local repeated pair disabled the entire column");
    for(double eta:{.35,0.,.5,1.,.45}) {
        const auto got=plan->score(eta);
        const auto expected=mixed.evaluate(cursor.view(),eta);
        expect(std::isfinite(got.log_likelihood) && got.log_likelihood==expected.log_likelihood,
               "Mosaic root changed after a repeated pair");
    }
}

void check_zero_transfer_ancestor_join() {
    constexpr unsigned tips=4096,species_tips=256;
    const auto species=aioi::parse_newick(balanced(0,species_tips)+";",true);
    const auto gene=aioi::parse_newick(balanced(0,tips)+";",false);
    std::map<std::string,std::string> mapping;
    for(unsigned i=0;i<tips;++i)
        mapping["g"+std::to_string(i)]="g"+std::to_string(i/(tips/species_tips));
    const auto q=quality(species,.9);
    const aioi::DtlParameters rates{.4,0.,.2};
    const aioi::UndatedDtl compact(species,q,mapping,rates,"uniform",true,true,true);
    const aioi::UndatedDtl ordinary(species,q,mapping,rates,"uniform",true,true,false);
    expect(std::isfinite(compact.evaluate(gene).log_likelihood),"Compatible tree lost likelihood");
    compare(compact,ordinary,gene,0.);
    compare(compact,ordinary,gene,.02);
    const aioi::InsideCacheLimits defaults;
    const auto enlarged = compact.cache_statistics();
    expect(enlarged.effective_entry_limit > defaults.entries &&
           enlarged.entries <= enlarged.effective_entry_limit && enlarged.bytes <= defaults.bytes,
           "Large compact X1 cache exceeded its bounds");
    {
        const aioi::InsideCacheBudget tiny({8192, 8});
        compare(compact,ordinary,gene,.02);
        const auto limited = compact.cache_statistics();
        expect(limited.effective_entry_limit == 8 && limited.entries <= 8 && limited.bytes <= 8192,
               "Large compact X1 cache ignored a smaller cache budget");
    }
    aioi::SprCandidates moves(gene,4);
    for(unsigned i=0;i<16;++i) {
        expect(moves.next(),"SPR stream ended before the ancestor join checks");
        const auto expected=ordinary.evaluate(moves.tree()).log_likelihood;
        expect(compact.evaluate(moves.view()).log_likelihood==expected,"Ancestor join changed an SPR score");
        if(i<2) compare(compact,ordinary,moves.tree(),i==0?.02:1.);
    }

    // A smaller entry allowance keeps the original admission policy on
    // the same dense equations. Include consecutive edited views.
    const aioi::DtlParameters transfer_rates{.4,.001,.2};
    const aioi::UndatedDtl deep(species,q,mapping,transfer_rates);
    const aioi::UndatedDtl all_rows(species,q,mapping,transfer_rates);
    aioi::SprCandidates dense_moves(gene,4);
    for (unsigned i=0;i<3;++i) {
        expect(dense_moves.next(),"SPR stream ended before dense X1 cache checks");
        const auto score = deep.evaluate(dense_moves.view(),.02);
        const aioi::InsideCacheBudget limit({defaults.bytes,defaults.entries-1});
        const auto expected = all_rows.evaluate(dense_moves.view(),.02);
        expect(score.log_unconditional == expected.log_unconditional &&
               score.log_likelihood == expected.log_likelihood,
               "Dense X1 cache admission changed a consecutive SPR score");
    }
    expect(deep.cache_statistics().raw_join_hits == 0 &&
           deep.cache_statistics().bytes <= defaults.bytes,
           "Dense X1 admission retained transient joins or exceeded its byte limit");

    // A family confined to a proper species subtree has multiple eligible
    // origins. Changing the family size also changes the cache representation.
    for(unsigned i=0;i<tips;++i)
        mapping["g"+std::to_string(i)]="g"+std::to_string(i/(tips/128));
    const aioi::UndatedDtl path(species,q,mapping,rates,"uniform",true,true,true);
    const aioi::UndatedDtl dense(species,q,mapping,rates,"uniform",true,true,false);
    const auto small=aioi::parse_newick(balanced(0,64)+";",false);
    for(const auto* tree:{&gene,&small,&gene}) {
        compare(path,dense,*tree,0.);
        compare(path,dense,*tree,.02);
    }
}
}
int main() {try {
    check_adaptive_eta_screen();
    check_search_root_table();
    check_batched_search_root_table();
    check_parallel_root_profiles();
    check_parallel_root_profiles(32,127);
    check_parallel_root_profiles(32,247);
    check_parallel_root_profiles(24);
    check_parallel_root_profiles(24,258);
    check_large_root_profiles();
    check_small_profile_evictions();
    check_transfer_handoff();
    check_verified_rates();
    check_triangular_root_profile();
    check_zero_transfer_ancestor_join();
    auto species=aioi::parse_newick("((A,B),(C,D));",true);
    const std::map<std::string,std::string> mapping{{"a","A"},{"b","B"},{"c","C"},{"d","D"},{"e","A"},{"f","B"},{"alias","A"}};
    const auto initial=aioi::parse_newick("(((a,b),c),(d,(e,f)));",false);
    std::mt19937 rng(2026101503);std::size_t reuses=0,builds=0,clears=0;
    for(unsigned config=0;config<4;++config) {
        const auto q=quality(species,config%2?1:.2);const std::string origin=config%2?"crown":"uniform";
        const aioi::DtlParameters rates{.1,config<2?0:.04,.3};
        aioi::UndatedDtl compact(species,q,mapping,rates,origin,true,true,true);
        aioi::UndatedDtl legacy(species,q,mapping,rates,origin,true,true,false);
        aioi::UndatedDtl dense(species,q,mapping,rates,origin,true,false);
        auto tree=initial;
        for(unsigned i=0;i<2500;++i) {
            const auto before=tree;
            const auto moves=i%3==0?aioi::root_candidates(tree):i%3==1?aioi::nni_neighbors(tree):aioi::spr_neighbors(tree,3);
            tree=moves[rng()%moves.size()];
            if(i%13==0) tree=aioi::parse_newick(aioi::canonical_newick(tree),false);
            const double eta=i%7==0?0:i%7==1?1:i%7==2?.3:double(i)/2500;
            compare(compact,legacy,tree,eta);compare(compact,legacy,before,eta);compare(compact,legacy,tree,eta);
            for(auto& n:tree.nodes) n.length=.123;
            compare(compact,legacy,tree,eta);
            if(i%101==0) {
                const auto x=compact.evaluate(tree,eta).log_likelihood,y=legacy.evaluate(tree,eta).log_likelihood,z=dense.evaluate(tree,eta).log_likelihood;
                expect(x==y&&(x==z||std::abs(x-z)<1e-9),"Inside compact differs from independent dense full recomputation");
            }
        }
        const auto s=compact.cache_statistics();reuses+=s.topology_reuses;builds+=s.topology_builds;clears+=s.clears;
        expect(s.metadata_entries<=9000,"Weak shape metadata did not release old candidates");
        expect(s.topology_reuses>0&&s.topology_builds>0&&s.clears>0,"Inside plan reuse/invalidation/eviction not exercised");
        // Label and layout changes must be checked even at the same address.
        auto alias=initial;for(auto& n:alias.nodes) if(n.label=="a") n.label="alias";
        compare(compact,legacy,initial,.3);const auto count=compact.cache_statistics().topology_reuses;
        compare(compact,legacy,alias,.3);expect(compact.cache_statistics().topology_reuses>count,"Mapped-equivalent label failed to reuse topology plan");
        for(auto& n:alias.nodes) if(n.label=="alias") n.label="d";
        compare(compact,legacy,alias,.3);compare(compact,legacy,initial,.3);
        auto cloned=compact.with_parameters({.02,.01,.3}),old=legacy.with_parameters({.02,.01,.3});
        compare(*cloned,*old,initial,.4);
    }
    // Delimiters/escaping in species labels cannot collide with structural IDs.
    const std::vector<std::string> labels{"A,B","(C)","quote\"","\\D"};std::map<std::string,std::string> escaped;
    unsigned index=0;for(auto& n:species.nodes) if(n.leaf()) {const auto old=n.label;n.label=labels[index++];for(const auto& [g,s]:mapping) if(s==old) escaped[g]=n.label;}
    aioi::UndatedDtl a(species,quality(species,.8),escaped,{.1,.04,.3});
    aioi::UndatedDtl b(species,quality(species,.8),escaped,{.1,.04,.3},"uniform",true,true,false);
    for(const auto& t:aioi::root_candidates(initial)) for(double eta:{0.,.3,1.}) compare(a,b,t,eta);
    for(unsigned species_count:{4,24,64}) {
        const auto s=aioi::parse_newick(balanced(0,species_count)+";",true);
        const auto t=aioi::parse_newick(balanced(0,80)+";",false);
        std::map<std::string,std::string> map;for(unsigned i=0;i<80;++i) map["g"+std::to_string(i)]="g"+std::to_string(i%species_count);
        const auto q=quality(s,.8);aioi::UndatedDtl oracle(s,q,map,{.1,.04,.3},"uniform",true,false,false);
        // Auto RAM planning can expand only the entry ceiling, while keeping
        // the byte ceiling below its historical default. Exercise that path
        // at the entry boundary and under a small byte budget as well.
        for(const auto limits:std::vector<aioi::InsideCacheLimits>{{0,0},{8192,3},{8*1024*1024,16384},{64*1024*1024,4097},{256*1024*1024,65536}}) {
            const bool expanded=limits.bytes>64*1024*1024||limits.entries>4096;
            aioi::UndatedDtl cached(s,q,map,{.1,.04,.3}),ordinary(s,q,map,{.1,.04,.3});
            {
                aioi::InsideCacheBudget budget(limits);
                auto generation=cached.with_parameters({.1,.04,.3});
                expect(generation->cache_statistics().entries==0,"Rate generation borrowed inside values");
                aioi::SprCandidates candidates(t,3);unsigned count=0;
                while(count<4&&candidates.next()) {
                    for(double eta:{0.,.3,1.}) {
                        const auto score=cached.evaluate(candidates.tree(),eta).log_likelihood;
                        const auto fresh=oracle.evaluate(candidates.tree(),eta).log_likelihood;
                        expect(score==fresh||std::abs(score-fresh)<1e-9,"Inside budget differs from uncached dense score");
                        if(expanded) {
                            aioi::InsideCacheBudget historical({});
                            expect(score==ordinary.evaluate(candidates.tree(),eta).log_likelihood,"Expanded inside budget changed exact score");
                        }
                        const auto stats=cached.cache_statistics();
                        expect(stats.bytes<=limits.bytes&&stats.entries<=limits.entries,"Configured inside budget exceeded");
                    }
                    ++count;
                }
                const auto stats=cached.cache_statistics();
                if(limits.entries==3) expect(species_count>=16?stats.lru_evictions>0:stats.clears>0,"Tight budget eviction untested");
                if(limits.bytes>64*1024*1024)
                    expect(stats.joins<ordinary.cache_statistics().joins,"Constant cherry raw-join reuse untested");
                if(expanded) {
                    aioi::JointScore baseline;std::size_t a=0,b=0;
                    const auto fast=aioi::profile_root_eta(t,cached,baseline,0,0,a,1000);
                    aioi::RootEtaProfile old;
                    {aioi::InsideCacheBudget historical({});old=aioi::profile_root_eta(t,ordinary,baseline,0,0,b,1000);}
                    expect(fast.eta==old.eta&&fast.score.objective==old.score.objective&&a==b,"Expanded inside budget changed eta optimization");
                    aioi::NniCandidates changed(t);expect(changed.next(),"Missing rollback candidate");
                    auto broken=changed.tree();
                    const auto visit=aioi::postorder(broken);
                    for(auto it=visit.rbegin();it!=visit.rend();++it) if(broken.nodes[*it].leaf()) {broken.nodes[*it].label="unmapped-late-tip";break;}
                    bool unmapped=false;
                    try {cached.evaluate(broken,.3);}catch(const std::out_of_range&) {unmapped=true;}
                    expect(unmapped,"Late unmapped input unexpectedly scored");
                    const auto recovered=cached.evaluate(t,.3).log_likelihood;
                    expect(std::abs(recovered-oracle.evaluate(t,.3).log_likelihood)<1e-9,"Plan rollback changed the recovered score");
                }
                const auto score=generation->evaluate(t,.3).log_likelihood;
                expect(std::abs(score-oracle.evaluate(t,.3).log_likelihood)<1e-9,"New rate generation changed budgeted score");
                expect(generation->cache_statistics().bytes<=limits.bytes,"New rate generation escaped budget");
                {aioi::InsideCacheBudget disabled({0,0});cached.evaluate(t,.3);
                 expect(cached.cache_statistics().entries==0&&cached.cache_statistics().bytes==0,"Shrinking scope retained inside values");}
                expect(aioi::InsideCacheBudget::current().bytes==limits.bytes,"Nested inside budget did not restore");
            }
            expect(aioi::InsideCacheBudget::current().bytes==64*1024*1024,"Inside budget escaped its scope");
        }
    }
    {
        try {aioi::InsideCacheBudget budget({0,0});throw std::runtime_error("test unwind");}catch(const std::runtime_error&) {}
        expect(aioi::InsideCacheBudget::current().bytes==64*1024*1024,"Inside budget survived exception unwinding");
    }
    std::cout<<"Inside reuse checks="<<checks<<", 10000 move/rollback sequences; topology builds="<<builds<<", reuses="<<reuses<<", clears="<<clears<<"; exact likelihoods, configured capacities and independent dense replay verified\n";
}catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
