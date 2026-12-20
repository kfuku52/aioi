#include "aioi/reconciliation.hpp"
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/search.hpp"
#include "aioi/timing.hpp"
#include <cmath>
#include <iostream>
#include <random>
#include <stdexcept>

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
    check_search_root_table();
    check_batched_search_root_table();
    check_parallel_root_profiles();
    check_parallel_root_profiles(32,127);
    check_parallel_root_profiles(32,247);
    check_parallel_root_profiles(24);
    check_parallel_root_profiles(24,258);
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
