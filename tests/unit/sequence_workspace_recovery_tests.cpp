#include "aioi/likelihood.hpp"
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/error.hpp"
#include "aioi/memory.hpp"
#include "aioi/parameters.hpp"
#include "aioi/timing.hpp"
#include <atomic>
#include <cmath>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <new>
#include <stdexcept>
#include <string>
#include <tuple>
#if defined(__APPLE__) && defined(__aarch64__)
#include <mach-o/dyld.h>
#include <mach-o/getsect.h>
#endif

namespace {
std::atomic<long> fail_after{-1};
std::atomic<std::size_t> fail_size{0};
std::atomic<std::size_t> count_size{0}, allocations{0}, refuse_match{0};
}
void* operator new(std::size_t n) {
    if(n && n==count_size.load() && ++allocations==refuse_match.load()) throw std::bad_alloc();
    if(n && n==fail_size.load()) {fail_size=0;throw std::bad_alloc();}
    if(fail_after.load()>=0&&fail_after.fetch_sub(1)==0) {fail_after=-1;throw std::bad_alloc();}
    if(auto* p=std::malloc(n?n:1)) return p;
    throw std::bad_alloc();
}
void* operator new[](std::size_t n) {return ::operator new(n);}
void operator delete(void* p) noexcept {std::free(p);}
void operator delete[](void* p) noexcept {std::free(p);}
void operator delete(void* p,std::size_t) noexcept {std::free(p);}
void operator delete[](void* p,std::size_t) noexcept {std::free(p);}

namespace {
std::size_t checks=0;
void close(double a,double b) {
    ++checks;if(a==b) return;
    if(!(std::isfinite(a)&&std::isfinite(b)&&std::abs(a-b)<1e-8))
        throw std::runtime_error("Compact/mixed tip likelihood differs from independent pruning");
}
bool neon20_plugin_loaded() {
#if defined(__APPLE__) && defined(__aarch64__)
    // A universal build can load the generic CPU-Double plugin on arm64.
    // Only the SIMD plugin carries the private 20-state capability.
    for(std::uint32_t i=0;i<_dyld_image_count();++i) {
        const auto* image=reinterpret_cast<const mach_header_64*>(_dyld_get_image_header(i));
        unsigned long size=0;
        if(image && getsectiondata(image,"__TEXT","__aioi_neon20",&size)) return true;
    }
#endif
    return false;
}
bool flat_fit_recovery(bool protein,bool dna_projected=false) {
    const auto tree=aioi::parse_newick("((((a,b),(c,d)),((e,f),(g,h))),(((i,j),(k,l)),((m,n),(o,p))));",false);
    aioi::ValidationReport report;
    auto& data=report.alignment;
    data.datatype=protein?aioi::Datatype::aa:aioi::Datatype::dna;
    data.sites=data.columns=83;
    for(unsigned tip=0;tip<16;++tip) {
        auto& row=data.masks[std::string(1,static_cast<char>('a'+tip))];
        for(unsigned i=0;i<data.sites;++i) row.push_back(std::uint64_t{1}<<((i>>(2*(tip/4)))%4));
    }
    report.model=aioi::parse_model(protein?"LG+R4":"GTR+R4",data.datatype);
    report.reconciliation="none";
    const auto model=aioi::make_substitution(report.model,data.datatype);
    aioi::SequenceLikelihood engine(data,model,true,true);
    aioi::SearchModel search{engine};
    aioi::DtlParameters rates;
    std::unique_ptr<aioi::ReconciliationBackend> none;
    bool projected=false;
    std::size_t used=0;
    const auto fit=[&](std::size_t refuse=0,bool invalid=false) {
        engine.set_substitution(model);
        aioi::SubstitutionParameters parameters;
        aioi::ParameterEstimator estimator(report,{},"uniform",true,false,parameters,rates,none,search);
        auto score=aioi::score_tree(tree,engine,nullptr,0);
        auto trial=tree;
        if(invalid) trial.nodes[tree.nodes[tree.root].children.back()].length=-.2;
        used=0;
        aioi::TimingSession session(true);
        fail_size=refuse;
        if(estimator.fit_sequence(trial,score,used,9,true) || used!=9)
            throw std::runtime_error("Fixed fit changed its trial count on recovery");
        projected=session.counters()[static_cast<std::size_t>(aioi::TimingCounter::native_partials)]!=0;
        if(refuse && (fail_size!=0 || projected))
            throw std::runtime_error("Optional plan allocation did not fall back to full CPU pruning");
        if(engine.evaluate(tree)!=score.sequence) throw std::runtime_error("Stale fitted owner");
        return std::tuple{score.sequence,parameters.free_rate_rates,parameters.free_rate_weights};
    };
    const auto baseline=fit();
    const bool used_plan=projected;
    if(protein && used_plan!=(dna_projected && engine.backend().ends_with(":CPU (arm64):CPU-Double") &&
                              neon20_plugin_loaded()))
        throw std::runtime_error("LG dispatch disagrees with the loaded CPU plugin");
    if(used_plan) {
        // Refuse the scale map, then the root partials after planning.
        // The charged trial must finish via the original CPU evaluator.
        for(auto bytes:{15*data.sites*sizeof(std::uint32_t),4*model.states*data.sites*sizeof(double)})
            if(fit(bytes)!=baseline || fit()!=baseline || !projected)
                throw std::runtime_error("Plan refusal changed the fit or disabled a later retry");
    }
    {
        aioi::MemoryPlan plan;
        plan.limit=std::numeric_limits<std::size_t>::max();
        aioi::MemoryBudget memory(plan);
        if(fit()!=baseline || projected) throw std::runtime_error("Memory-limited fit changed");
    }
    {
        aioi::detail::CpuBudget cpu(3600.);
        if(fit()!=baseline || projected) throw std::runtime_error("CPU-limited fit changed");
    }
    bool rejected=false;
    try {fit(0,true);}
    catch(const aioi::Error& e) {rejected=e.code()==aioi::ExitCode::input;}
    if(!rejected || used!=1 || fit()!=baseline || projected!=used_plan)
        throw std::runtime_error("Invalid transition did not propagate or recover");
    if(protein && used_plan) {
        // A warm gradient can create replicas before the first scalar
        // trial. Their flat-scale maps must have a single owner.
        data.sites=data.columns=1621;
        for(unsigned tip=0;tip<16;++tip) {
            auto& row=data.masks[std::string(1,static_cast<char>('a'+tip))];
            row.clear();
            for(unsigned site=0;site<data.sites;++site)
                row.push_back(std::uint64_t{1}<<((site>>(4*(tip/4)))%16));
        }
        const auto refit=[&](bool reject_replica) {
            aioi::SequenceLikelihood team(data,model,true,true);
            team.set_model_fit_workers(4);
            aioi::SearchModel grouped{team};
            aioi::SubstitutionParameters parameters;
            aioi::ParameterEstimator fitter(report,{},"uniform",true,false,parameters,rates,none,grouped);
            auto score=aioi::score_tree(tree,team,nullptr,0);
            used=0;
            allocations=0;
            // Keep the owner's root row. Refuse the first replica's row.
            refuse_match=reject_replica?2:0;
            count_size=reject_replica ? 4*model.states*data.sites*sizeof(double) : 15*data.sites*sizeof(std::uint32_t);
            fitter.fit_sequence(tree,score,used,17,false);
            count_size=0;
            if(allocations!=(reject_replica?2u:1u) || used!=17 ||
               team.model_fit_workers_used()!=(reject_replica?1u:4u) || team.evaluate(tree)!=score.sequence)
                throw std::runtime_error("Flat trial replicas failed to share the scale map or recover a refused row");
            return std::tuple{score.sequence,parameters.free_rate_rates,parameters.free_rate_weights};
        };
        const auto team_result=refit(false);
        if(refit(true)!=team_result || refit(false)!=team_result)
            throw std::runtime_error("Replica allocation refusal changed the fit");
    }
    return used_plan;
}
void single_tip_checks() {
    const auto tree=aioi::parse_newick("a;",false);
    for(bool aa:{false,true}) for(bool ambiguous:{false,true}) {
        const auto datatype=aa?aioi::Datatype::aa:aioi::Datatype::dna;
        const unsigned states=aa?20U:4U;
        aioi::Alignment alignment;alignment.datatype=datatype;alignment.sites=alignment.columns=24;
        auto& row=alignment.masks["a"];
        for(unsigned site=0;site<24;++site) {
            auto mask=std::uint64_t{1}<<(site%states);
            if(ambiguous&&site%5==0) mask=(std::uint64_t{1}<<states)-1;
            else if(ambiguous&&site%7==0) mask=3;
            row.push_back(mask);
        }
        const auto substitution=aioi::make_substitution(aioi::parse_model(aa?"LG+G4+I":"GTR+G4+I",datatype),datatype);
        const auto expected=aioi::reference_sequence_log_likelihood(tree,aioi::compress_patterns(alignment),substitution);
        aioi::SequenceLikelihood likelihood(alignment,substitution);
        close(likelihood.evaluate(tree),expected);
        likelihood.release_workspace();close(likelihood.evaluate(tree),expected);
        likelihood.set_substitution(substitution);close(likelihood.evaluate(tree),expected);
    }
}
void subset_root_checks() {
    const auto full=aioi::parse_newick("(((a:0.1,b:0.2):0.3,(c:0.4,d:0.5):0.6):0.2,((e:0.2,f:0.3):0.4,(g:0.5,h:0.6):0.7):0.3);",false);
    for(bool aa:{false,true}) for(unsigned kind:{0U,1U,2U}) {
        const auto datatype=aa?aioi::Datatype::aa:aioi::Datatype::dna;
        const unsigned states=aa?20U:4U;
        aioi::Alignment alignment;alignment.datatype=datatype;alignment.sites=alignment.columns=24;
        for(unsigned tip=0;tip<8;++tip) {
            auto& row=alignment.masks[std::string(1,static_cast<char>('a'+tip))];
            for(unsigned site=0;site<24;++site) {
                auto mask=std::uint64_t{1}<<((site+tip)%states);
                if(kind==2||(kind==1&&tip%2)) {
                    if(site%5==0) mask=(std::uint64_t{1}<<states)-1;
                    else if(site%7==0) mask=3;
                }
                row.push_back(mask);
            }
        }
        const auto substitution=aioi::make_substitution(aioi::parse_model(aa?"LG+G4+I":"GTR+G4+I",datatype),datatype);
        const auto patterns=aioi::compress_patterns(alignment);
        const auto expected_full=aioi::reference_sequence_log_likelihood(full,patterns,substitution);
        aioi::SequenceLikelihood likelihood(alignment,substitution);
        close(likelihood.evaluate(full),expected_full);
        for(const std::string name:{"a","h"}) {
            const auto subset=aioi::parse_newick(name+";",false);
            const auto expected_subset=aioi::reference_sequence_log_likelihood(subset,patterns,substitution);
            close(likelihood.evaluate(subset),expected_subset);
            close(likelihood.evaluate(full),expected_full);
            auto retained=full;
            for(aioi::NodeId id=0;id<retained.nodes.size();++id)
                if(retained.nodes[id].leaf()&&retained.nodes[id].label==name) retained.root=id;
            close(likelihood.evaluate(retained),expected_subset);
            close(likelihood.evaluate(full),expected_full);
            likelihood.set_substitution(substitution);
            close(likelihood.evaluate(retained),expected_subset);
            close(likelihood.evaluate(full),expected_full);
            likelihood.release_workspace();close(likelihood.evaluate(retained),expected_subset);
            close(likelihood.evaluate(full),expected_full);
        }
    }
}
}
int main(int argc,char** argv) {try {
    const bool legacy_numerical_oom=argc==2&&std::string(argv[1])=="--legacy-numerical-errors";
    if(argc==2&&std::string(argv[1])=="--subset-root-only") {
        subset_root_checks();std::cout<<checks<<" subset/root-switch checks against independent pruning\n";return 0;
    }
    single_tip_checks();
    if(argc==2&&std::string(argv[1])=="--single-tip-only") {
        std::cout<<checks<<" singleton-root checks against independent pruning\n";
        return 0;
    }
    subset_root_checks();
    const bool dna_projected=flat_fit_recovery(false);
    flat_fit_recovery(true,dna_projected);
    std::size_t injected=0;
    const auto tree=aioi::parse_newick("((a:0.1,b:0.2):0.3,(c:0.4,d:0.5):0.6);",false);
    const auto edge=tree.nodes[tree.root].children[0];
    for(bool aa:{false,true}) for(unsigned kind:{0U,1U,2U}) {
        const auto datatype=aa?aioi::Datatype::aa:aioi::Datatype::dna;
        aioi::Alignment alignment;alignment.datatype=datatype;alignment.sites=alignment.columns=24;
        const unsigned states=aa?20U:4U;
        for(unsigned tip=0;tip<4;++tip) {
            auto& row=alignment.masks[std::string(1,static_cast<char>('a'+tip))];
            for(unsigned site=0;site<24;++site) {
                auto mask=std::uint64_t{1}<<((site+tip)%states);
                if(kind==2||(kind==1&&tip%2)) {
                    if(site%5==0) mask=(std::uint64_t{1}<<states)-1;
                    else if(site%7==0) mask|=std::uint64_t{1}<<((site+tip+1)%states);
                }
                row.push_back(mask);
            }
        }
        auto substitution=aioi::make_substitution(aioi::parse_model(aa?"LG+G4+I":"GTR+G4+I",datatype),datatype);
        const auto patterns=aioi::compress_patterns(alignment);
        const auto expected=aioi::reference_sequence_log_likelihood(tree,patterns,substitution);
        aioi::SequenceLikelihood likelihood(alignment,substitution);
        close(likelihood.evaluate(tree),expected);
        auto changed=tree;changed.nodes[edge].length=0;
        close(likelihood.evaluate(changed),aioi::reference_sequence_log_likelihood(changed,patterns,substitution));
        likelihood.set_substitution(substitution);close(likelihood.evaluate(tree),expected);
        for(long failure=0;failure<160;++failure) {
            likelihood.release_workspace();fail_after=failure;
            try {likelihood.evaluate(tree);} catch(const std::bad_alloc&) {++injected;}
            catch(const aioi::Error& error) {
                const auto expected_code=legacy_numerical_oom?aioi::ExitCode::numerical:aioi::ExitCode::resource;
                if(error.code()!=expected_code||!std::string(error.what()).ends_with(": -2")) throw;
                ++injected;
            }
            fail_after=-1;close(likelihood.evaluate(tree),expected);
            close(likelihood.edge_likelihood(tree,edge).evaluate(*tree.nodes[edge].length),expected);
        }
        alignment.masks.begin()->second[0]=0;
        aioi::SequenceLikelihood empty(alignment,substitution);
        close(empty.edge_likelihood(tree,edge).evaluate(*tree.nodes[edge].length),-std::numeric_limits<double>::infinity());
    }
    if(injected<10) throw std::runtime_error("Backend recreation faults were not covered");
    std::cout<<checks<<" compact/mixed/ambiguous checks; "<<injected<<" backend recreation faults recovered\n";
} catch(const std::exception& e) {fail_after=-1;std::cerr<<e.what()<<'\n';return 1;}}
