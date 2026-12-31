#include "aioi/search.hpp"
#include "aioi/timing.hpp"
#include "aioi/error.hpp"
#include "aioi/detail/free_rate_line.hpp"
#include "../../src/search/spr_boundary.hpp"
#include <iostream>
#include <limits>
#include <random>
#include <stdexcept>

namespace {
std::size_t checks=0;
void expect(bool ok,const char* text) {++checks;if(!ok) throw std::runtime_error(text);}
void identical(const aioi::Tree& a,const aioi::Tree& b) {
    expect(a.root==b.root&&a.unrooted==b.unrooted&&a.nodes.size()==b.nodes.size(),"SPR tree layout differs");
    for(std::size_t i=0;i<a.nodes.size();++i) {
        const auto& x=a.nodes[i];const auto& y=b.nodes[i];
        expect(x.parent==y.parent&&x.children==y.children&&x.label==y.label&&x.length==y.length,"SPR ordered node or branch arithmetic differs");
    }
}
void stream(const aioi::Tree& tree,std::size_t radius) {
    const auto old=aioi::spr_neighbors(tree,radius);aioi::SprCandidates candidates(tree,radius);std::size_t count=0;
    const auto scan_size=candidates.prune_scan_size();std::size_t completed=0;
    while(candidates.next()) {
        const auto next=candidates.completed_prune_entries();
        expect(next>=completed&&next<scan_size,"SPR cut progress outside traversal bounds");completed=next;
        expect(count<old.size(),"Extra streamed SPR candidate");identical(candidates.tree(),old[count++]);
        auto rebuilt=tree;aioi::apply_spr(rebuilt,candidates.move());identical(rebuilt,candidates.tree());
    }
    expect(count==old.size()&&!candidates.next(),"Missing SPR candidate or restarted exhausted stream");
    expect(candidates.completed_prune_entries()==scan_size,"Exhausted SPR scan did not complete its cut traversal");
    aioi::SprCandidates deferred(tree,radius,0);
    count=0;
    std::optional<aioi::CandidateTreeView> previous;
    auto expired=[&] {
        if(!previous) return;
        try { (void) previous->tree(); }
        catch(const aioi::Error& error) {expect(error.code()==aioi::ExitCode::input,"Expired SPR view wrong error");return;}
        expect(false,"Stale deferred SPR view still usable");
    };
    while(deferred.next_deferred()) {
        expired();
        expect(count<old.size(),"Extra deferred candidate");
        if(count%11==1) {
            auto copy=deferred;
            identical(copy.tree(),old[count]);
            expect(copy.has_remaining(1)==(count+1<old.size()),"Deferred lookahead failed");
            if(copy.next()) identical(copy.view().tree(),old.at(count+1));
        }
        if(count%5==0) {
            auto current=deferred.view();
            identical(current.tree(),old[count]);expired();previous=current;
        }
        if(count%7==0) identical(deferred.tree(),old[count]);
        ++count;
    }
    expired();
    expect(count==old.size()&&!deferred.next_deferred(),"Deferred SPR stream length changed");
    auto source=tree;aioi::SprCandidates owned(source,radius);source=aioi::parse_newick("single;",false);count=0;
    while(owned.next()) identical(owned.tree(),old[count++]);
}
std::string balanced(unsigned a,unsigned b) {
    if(b-a==1) return "g"+std::to_string(a);const auto mid=(a+b)/2;
    return "("+balanced(a,mid)+","+balanced(mid,b)+")";
}
void bulk_cursors() {
    const auto tree=aioi::parse_newick("("+balanced(0,17)+","+balanced(17,33)+");",false);
    using Set=std::array<aioi::NodeId,3>;
    std::vector<Set> tags(tree.nodes.size());
    for(std::size_t i=0;i<tags.size();++i) tags[i]={i,i%11+80,i%7+100};
    for(bool filtered:{false,true}) for(bool collect:{false,true}) {
        aioi::SprCandidates reference(tree),fast(tree,0,0);
        std::size_t advances=0,skips=0;
        std::vector<aioi::SprMove> endpoints{{tree.root,tree.root}};
        std::optional<aioi::CandidateTreeView> prior;
        for(std::size_t step=0;;++step) {
            const auto limit=step%4==0?0:step%3==0?1024:13;
            const auto before=endpoints.size();
            const auto support=filtered?std::span<const Set>{tags}:std::span<const Set>{};
            const auto n=collect?fast.append_deferred(limit,support,endpoints):fast.skip_deferred(limit,support);
            expect(endpoints.size()==before+(collect?n:0) && endpoints[0].pruned==tree.root &&
                   endpoints[0].target==tree.root,"SPR endpoints overwrote a prefix");
            expect(n<=static_cast<unsigned>(limit),"SPR cursor exceeded skip allowance");
            for(std::size_t j=0;j<n;++j) {
                expect(reference.next(),"Skipped past end of SPR stream");
                const auto m=reference.move();
                if(collect) expect(m.pruned==endpoints[before+j].pruned && m.target==endpoints[before+j].target,
                                   "Bulk SPR endpoints changed order");
                if(filtered) for(auto x:tags[m.pruned]) for(auto y:tags[m.target])
                    expect(x!=y,"Jumped over a compatible SPR pair");
            }
            if(n) {
                if(prior) {
                    bool expired=false;
                    try {(void)prior->tree();} catch(const aioi::Error& e) {expired=e.code()==aioi::ExitCode::input;}
                    expect(expired,"Bulk skip left a borrowed tree active");
                }
                const auto a=reference.move(),b=fast.move();
                expect(a.pruned==b.pruned && a.target==b.target,"Bulk SPR cursor order changed");
                if(step%5==0) identical(reference.tree(),fast.tree());
                skips+=n;
            }
            const bool available=reference.next();
            expect(fast.next_deferred()==available,"SPR cursor ended at a different position");
            if(!available) break;
            prior=fast.view();
            identical(reference.tree(),prior->tree());
            ++advances;
        }
        expect(skips>0 && advances+skips==reference.unrestricted_size(),"Incorrect number of SPR placements");
    }
    aioi::SprCandidates bounded(tree,4);
    expect(!bounded.skip_deferred(999) && bounded.next(),"Bounded SPR cursor skipped a placement");
}
void mixed_binary_runs() {
    std::string comb="g0";
    for(unsigned i=1;i<71;++i) comb="("+comb+",g"+std::to_string(i)+")";
    const auto tree=aioi::parse_newick("("+balanced(71,136)+","+comb+");",false);
    aioi::SprCandidates reference(tree),fast(tree,0,0);
    const auto total=reference.unrestricted_size().value();
    std::vector<aioi::SprMove> endpoints;
    std::size_t seen=0;
    for(std::size_t i=0;seen<total;++i) {
        const bool collect=i%3!=1;
        const auto limit=i%4==0?1u:i%4==1?257u:i%4==2?1024u:2u;
        const auto first=endpoints.size();
        const auto n=collect?fast.append_deferred(limit,{},endpoints):fast.skip_deferred(limit);
        expect(n==std::min<std::size_t>(total-seen,limit),"Short unfiltered binary run");
        for(std::size_t j=0;j<n;++j) {
            expect(reference.next_deferred(),"Binary run overran reference");
            if(collect) {
                const auto a=reference.move(),b=endpoints.at(first+j);
                expect(a.pruned==b.pruned && a.target==b.target,"Binary run reordered an endpoint");
            }
        }
        seen+=n;
        const auto a=reference.move(),b=fast.move();
        expect(a.pruned==b.pruned && a.target==b.target,"Binary run lost its final move");
        if(i%11==0) identical(reference.tree(),fast.tree());
        if(i==2) {
            auto copy=fast;
            expect(copy.skip_deferred(std::numeric_limits<std::size_t>::max())==total-seen &&
                   !copy.next_deferred(),"Maximum allowance wrapped a binary run");
        }
    }
    expect(!fast.next_deferred() && !reference.next_deferred(),"Binary run left a trailing move");
}
void fixed_nni_contenders() {
    // Many local improvements compete with a stronger exchange.
    // Compare selection and accounting with a direct score for every move.
    constexpr unsigned tips=4096;
    auto tree=aioi::parse_newick(balanced(0,tips)+";",false);
    std::string fasta;
    for(auto& node:tree.nodes) if(node.parent) node.length=.1;
    for(unsigned i=0;i<tips;++i) {
        fasta+=">g"+std::to_string(i)+"\n";
        for(unsigned j=0;j<4;++j)
            fasta+=i%4==0 && j<1+(i/4)%4?'C':'A';
        fasta+='\n';
    }
    const auto data=aioi::parse_fasta(fasta,"dna");
    const auto model=aioi::parse_model("GTR+R4",aioi::Datatype::dna);
    const auto sub=aioi::make_substitution(model,aioi::Datatype::dna);
    aioi::SequenceLikelihood direct(data,sub),cached(data,sub);
    aioi::NniCandidates cursor(tree);
    auto expected=tree;
    const auto initial=direct.evaluate(tree);
    double best=initial;
    std::size_t count=0,losers=0;
    while(cursor.next()) {
        ++count;
        const auto score=direct.evaluate(cursor.view());
        if(score>initial+1.e-8 && score<best-1.e-5) ++losers;
        if(score>best+1.e-8) {best=score;expected=cursor.tree();}
    }
    expect(losers>0,"Expected improving NNI moves below an earlier winner");
    aioi::SearchModel fixed{cached,nullptr,0,{},{}};
    aioi::SearchOptions options;
    options.optimize_branches=false;
    options.max_rounds=1;
    options.max_evaluations=count+1;
    const auto result=aioi::search_joint(tree,fixed,options);
    expect(result.topology_candidates==count && result.evaluations==count+1,"Changed fixed NNI budget");
    expect(result.accepted_moves==1 && result.score.sequence==best,"Changed fixed NNI winner");
    identical(expected,result.tree);
}
void medium_nni_shortlist(unsigned tips) {
    // Repeated patterns and short branches put many similar NNI and SPR
    // scores in the same shortlist. Compare with a serial ordinary scan.
    auto tree=aioi::parse_newick(balanced(0,tips)+";",false);
    for(auto& node:tree.nodes) if(node.parent) node.length=.01;
    std::string fasta;
    for(unsigned i=0;i<tips;++i) {
        fasta+=">g"+std::to_string(i)+"\n";
        for(unsigned j=0;j<8;++j)
            fasta+="ACGT"[((i>>((j+2)%6))+(i%4==j%3))%4];
        fasta+='\n';
    }
    const auto data=aioi::parse_fasta(fasta,"dna");
    const auto model=aioi::parse_model("GTR+R4",aioi::Datatype::dna);
    const auto sub=aioi::make_substitution(model,aioi::Datatype::dna);
    auto run=[&](unsigned workers) {
        aioi::SequenceLikelihood seq(data,sub);
        aioi::SearchModel search{seq,nullptr,0,{},{}};
        // Keep the same GTR+R4 parameters throughout the test.
        search.fit_sequence_parameters=[](const auto&,auto&,auto&,auto) {return true;};
        aioi::SearchOptions options;
        options.max_rounds=1;
        options.max_evaluations=1'000'000;
        options.topology_moves="spr";
        options.spr_radius=4;
        options.spr_adaptive_fitting=true;
        options.nni_batching=false;
        options.spr_scoring_workers=workers;
        options.branch_iterations=4;
        aioi::TimingSession timing(true);
        auto result=aioi::search_joint(tree,search,options);
        const auto phase=static_cast<std::size_t>(aioi::TimingPhase::nni_sequence_scoring);
        expect((timing.phases()[phase].calls>0)==(workers>1 && tips>=250),"Unexpected medium NNI path");
        expect(!result.budget_exhausted || result.stop_reason=="max-rounds","Incomplete medium SPR pass");
        return result;
    };
    const auto serial=run(1),batched=run(4);
    expect(serial.score.sequence==batched.score.sequence && serial.evaluations==batched.evaluations &&
           serial.topology_candidates==batched.topology_candidates,"Medium NNI result changed");
    identical(serial.tree,batched.tree);
}
void x1_screen_admission() {
    using aioi::detail::large_spr_r4;
    const auto gtr=aioi::parse_model("GTR+R4",aioi::Datatype::dna);
    const auto hky=aioi::parse_model("HKY+R4",aioi::Datatype::dna);
    const auto dna=aioi::make_substitution(gtr,aioi::Datatype::dna);
    expect(large_spr_r4(dna,&gtr,true) && !large_spr_r4(dna,&gtr,false) &&
           !large_spr_r4(dna,nullptr,true) && !large_spr_r4(dna,&hky,true),
           "Ambiguous or unsupported four-state X1 screen");
    const auto lg=aioi::parse_model("LG+R4",aioi::Datatype::aa);
    const auto invariant=aioi::parse_model("LG+R3+I",aioi::Datatype::aa);
    const auto protein=aioi::make_substitution(lg,aioi::Datatype::aa);
    const auto mixed=aioi::make_substitution(invariant,aioi::Datatype::aa);
    for(bool profile:{false,true})
        expect(large_spr_r4(protein,&lg,profile) && large_spr_r4(protein,nullptr,profile) &&
               !large_spr_r4(mixed,&invariant,profile) && !large_spr_r4(mixed,nullptr,profile),
               "X1 screen confused LG+R4 with LG+R3+I");
    // Use a factored species solver without building a large gene panel.
    const auto species=aioi::parse_newick(balanced(0,257)+";",true);
    aioi::QualityResult quality;
    for(const auto& label:species.leaf_labels()) quality.species[label].detection=.9;
    const std::map<std::string,std::string> mapping{{"a","g0"},{"b","g1"}};
    const aioi::UndatedDtl dtl(species,quality,mapping,{.14,.008,.023});
    aioi::SearchOptions options;
    options.spr_scoring_workers=8;
    using aioi::detail::can_screen_x1;
    const auto share=[&](const aioi::Model& spec,std::size_t tips,bool replay=false) {
        return aioi::detail::can_share_profiled_nni(dtl,options,spec,tips,-50.,replay);
    };
    expect(!share(gtr,8192),"Profiled NNI table outside all-root search");
    options.root_search="all";
    expect(share(gtr,8192) && share(lg,10'000) && !share(gtr,8191) &&
           !share(lg,10'001) && !share(gtr,8192,true),
           "Profiled NNI table crossed a size or replay boundary");
    expect(!share(invariant,10'000),
           "Invariant category counted as a fourth free rate");
    expect(can_screen_x1(dtl,options,-50.,false),"Missing X1 screen");
    expect(!can_screen_x1(dtl,options,-50.,true) &&
           !can_screen_x1(dtl,options,-std::numeric_limits<double>::infinity(),false),
           "X1 screen admitted replay or a missing incumbent");
    for(auto rates:{aioi::DtlParameters{.14,0.,.023},aioi::DtlParameters{.14,.008,0.}})
        expect(!can_screen_x1(*dtl.with_parameters(rates),options,-50.,false),
               "X1 screen requires transfer and biological loss");
    options.spr_scoring_workers=16;
    expect(!share(lg,8192),"Profiled NNI admitted extra workers");
    expect(!can_screen_x1(dtl,options,-50.,false),"Wide X1 screen");
    options.spr_scoring_workers=8;
    --options.root_cache.entries;
    expect(!share(gtr,8192),"Profiled NNI bypassed root cache limits");
    expect(!can_screen_x1(dtl,options,-50.,false),"X1 screen bypassed cache limits");
}
void profiled_zero_scan() {
    using namespace aioi;
    constexpr unsigned tips=8192;
    const auto species=parse_newick(balanced(0,256)+";",true);
    auto genes=parse_newick(balanced(0,tips)+";",false);
    for(auto& n:genes.nodes) if(n.parent) n.length=.075;
    QualityResult quality;
    for(const auto& label:species.leaf_labels()) quality.species[label].detection=1.;
    std::map<std::string,std::string> mapping;
    Alignment data;
    data.sites=data.columns=2;
    for(unsigned i=0;i<tips;++i) {
        const auto label="g"+std::to_string(i);
        const auto s=i?i/32:97; // One misplaced copy in the first cut.
        mapping.emplace(label,"g"+std::to_string(s));
        data.masks[label]={1u<<(s%4),1u<<((s/4)%4)};
    }
    const auto spec=parse_model("GTR+R4",data.datatype);
    SubstitutionParameters params;
    const detail::FreeRateLine line{spec,params};
    const auto nni=NniCandidates(genes).size().value();
    const auto roots=RootCandidates(genes).size().value();
    // The last 576 DNA placements cannot refill the DTL stream.
    constexpr std::size_t count=1'000'000;
    const auto run=[&](bool allow) {
        SequenceLikelihood seq(data,make_substitution(spec,data.datatype,params),true,true,0,nullptr,8);
        UndatedDtl dtl(species,quality,mapping,{.14,.008,.023});
        SearchModel model{seq,&dtl,0.,{},{}};
        model.profile_root_eta=true;
        model.free_rate_line=&line;
        model.eta_precision=3.;
        model.eta_center=.25;
        // As in the first ML round, defer fitting until after this scan.
        model.fit_parameters=[](const auto&,auto&,auto&,auto)->bool {throw std::logic_error("Unexpected refit");};
        SearchOptions options;
        options.optimize_branches=false;
        options.topology_moves="spr";
        options.root_search="all";
        options.spr_scoring_workers=8;
        options.max_rounds=1;
        options.max_evaluations=1+roots+nni+count;
        if(!allow) --options.root_cache.entries; // Keep the same DTL and sequence workers.
        TimingSession timing(true);
        const auto result=search_joint(genes,model,options);
        const auto dropped=timing.counters()[static_cast<std::size_t>(TimingCounter::spr_dominated_bounds)];
        expect(result.budget_exhausted && result.stop_reason=="max-evaluations" &&
               result.evaluations==options.max_evaluations && result.root_candidates==roots &&
               result.topology_candidates==nni+count+1 && !result.completed_neighborhoods &&
               model.eta==0. && result.score.parameter_prior==-.1875,"Profiled SPR accounting changed");
        expect((dropped!=0)==allow && dropped<=count-576,"Wrong profiled zero screening dispatch");
        return result;
    };
    const auto reference=run(false),screened=run(true);
    expect(reference.trace==screened.trace && reference.spr_moves==1 && screened.spr_moves==1 &&
           reference.score.sequence==screened.score.sequence &&
           reference.score.reconciliation==screened.score.reconciliation &&
           reference.score.ascertainment_correction==screened.score.ascertainment_correction &&
           reference.score.objective==screened.score.objective,"Profiled SPR changed the winner");
    identical(reference.tree,screened.tree);
}
void sparse_lossless_scan() {
    // The first 128 species have one copy each. The other 128 have 31
    // copies each, so most placements of the early cuts are impossible.
    const auto species=aioi::parse_newick(balanced(0,256)+";",true);
    auto genes=aioi::parse_newick("("+balanced(0,128)+","+balanced(128,4096)+");",false);
    for(auto& n:genes.nodes) if(n.parent) n.length=.1;
    aioi::QualityResult quality;
    for(const auto& label:species.leaf_labels()) quality.species[label].detection=1.;
    std::map<std::string,std::string> mapping;
    std::string fasta;
    for(unsigned i=0;i<4096;++i) {
        const auto label="g"+std::to_string(i);
        mapping.emplace(label,"g"+std::to_string(i<128?i:128+(i-128)/31));
        fasta+=">"+label+"\n"+"ACGT"[(i/32)%4]+"A\n";
    }
    const auto alignment=aioi::parse_fasta(fasta,"dna");
    const auto model=aioi::parse_model("GTR+R4",aioi::Datatype::dna);
    const auto run=[&](unsigned workers,bool branches,double eta) {
        aioi::SequenceLikelihood seq(alignment,aioi::make_substitution(model,aioi::Datatype::dna));
        aioi::UndatedDtl dtl(species,quality,mapping,{.2,0.,0.},"crown");
        aioi::SearchModel fixed{seq,&dtl,eta,{},{}};
        aioi::SearchOptions options;
        options.optimize_branches=branches;
        if(branches) options.branch_iterations=1;
        options.topology_moves="spr";
        options.spr_scoring_workers=workers;
        options.max_evaluations=branches?220000:18432;
        options.max_rounds=1;
        aioi::TimingSession timer(true);
        auto result=aioi::search_joint(genes,fixed,options);
        const auto skipped=timer.counters()[static_cast<std::size_t>(aioi::TimingCounter::spr_zero_skipped_sequence)];
        expect(workers==1?skipped==0:skipped>10000,"Sparse SPR path was not exercised");
        return result;
    };
    // A fixed substitution model can also be used with a branch fit.
    // Both scans must stop at the same position in an incomplete cut.
    for(bool branches:{false,true}) for(double eta:{0.,.1}) {
        const auto ordinary=run(1,branches,eta),sparse=run(8,branches,eta);
        expect(ordinary.evaluations==(branches?220000u:18432u) && sparse.evaluations==ordinary.evaluations &&
               sparse.topology_candidates==ordinary.topology_candidates && sparse.stop_reason==ordinary.stop_reason,
               "Sparse SPR changed a partially evaluated cut");
        expect(ordinary.score.sequence==sparse.score.sequence && ordinary.score.reconciliation==sparse.score.reconciliation,
               "Sparse SPR changed the endpoint");
        if(branches) expect(sparse.branch_updates && sparse.branch_updates==ordinary.branch_updates,
                            "Sparse SPR changed fixed-model branch fitting");
        identical(ordinary.tree,sparse.tree);
    }
}
}
int main() {try {
    bulk_cursors();
    mixed_binary_runs();
    fixed_nni_contenders();
    for(unsigned tips:{249u,250u,400u}) medium_nni_shortlist(tips);
    x1_screen_admission();
    profiled_zero_scan();
    sparse_lossless_scan();
    std::mt19937 random(2026122202);auto tree=aioi::parse_newick("(((a,b),c),(d,(e,f)));",false);
    for(unsigned iteration=0;iteration<300;++iteration) {
        for(std::size_t radius:{0U,1U,2U,5U}) stream(tree,radius);
        const auto moves=iteration%2?aioi::root_candidates(tree):aioi::nni_neighbors(tree);tree=moves[random()%moves.size()];
        for(std::size_t id=0;id<tree.nodes.size();++id) if((id+iteration)%3==0) tree.nodes[id].length.reset();else tree.nodes[id].length=double(id+iteration)/79;
        if(iteration%17==0) tree=aioi::parse_newick(aioi::canonical_newick(tree),false);
    }
    for(const auto& text:{"a;","(a,b);","((a,b),c);","[&U]((a,b),(c,d),e);"}) stream(aioi::parse_newick(text,false),0);
    auto duplicate=aioi::parse_newick("(((a,b),c),(d,(e,f)));",false);for(auto& node:duplicate.nodes) if(node.leaf()) node.label="same";stream(duplicate,0);
    {
        aioi::TimingSession timer(true);aioi::SprCandidates candidates(aioi::parse_newick(balanced(0,1000)+";",false),5);
        expect(candidates.next(),"Missing 1000-tip SPR prefix");
        expect(timer.counters()[static_cast<std::size_t>(aioi::TimingCounter::spr_candidates)]==1,"Generated unvisited SPR candidates");
    }
    const auto species=aioi::parse_newick("((A,B),(C,D));",true),gene=aioi::parse_newick("((a,c),(b,d));",false);
    {
        auto zero=gene;
        for(auto& node:zero.nodes) node.length=0;
        const auto conserved=aioi::parse_fasta(">a\nA\n>b\nA\n>c\nA\n>d\nA\n","dna");
        aioi::SequenceLikelihood sequence(conserved,aioi::make_substitution(aioi::parse_model("JC",aioi::Datatype::dna),aioi::Datatype::dna));
        aioi::SearchModel fixed{sequence,nullptr,0,{},{}};
        aioi::SearchOptions options;
        options.optimize_branches=false;options.topology_moves="spr";options.root_search="fixed";
        const auto moves=aioi::nni_neighbors(zero).size()+aioi::spr_neighbors(zero).size();
        options.max_evaluations=moves+1;
        const auto r=aioi::search_joint(zero,fixed,options);
        expect(r.stop_reason=="no-improving-tested-move"&&r.evaluations==moves+1&&r.completed_neighborhoods==1,
               "A fully scored fixed neighborhood should finish without a repeated scan");
        identical(r.tree,zero);
        // A conserved alignment at the branch-length boundary forces a
        // flat parameter update. The test environment enables compact
        // ranking here, including ties and individually refined proposals.
        auto refit=[&](bool streamed,std::size_t cap,std::size_t& at_fit) {
            aioi::SequenceLikelihood likelihood(conserved,aioi::make_substitution(
                aioi::parse_model("JC",aioi::Datatype::dna),aioi::Datatype::dna));
            aioi::SearchModel model{likelihood,nullptr,0,{},{}};
            model.fit_parameters=[&](const auto&,auto&,std::size_t& used,std::size_t) {
                at_fit=used;
                return true;
            };
            auto config=options;
            config.optimize_branches=true;
            config.max_rounds=1;
            config.max_evaluations=cap;
            config.stream_spr=streamed;
            config.candidate_refinements=2;
            return aioi::search_joint(zero,model,config);
        };
        std::size_t fitted_at=0;
        const auto complete=refit(false,50000,fitted_at);
        expect(fitted_at>moves && !complete.budget_exhausted &&
               complete.evaluations>=fitted_at+moves,"Missing complete plateau rescore");
        // Include every interruption during the intervening branch
        // update and the NNI prefix and SPR replay on this small tree.
        std::vector<std::size_t> limits{complete.evaluations+1};
        for(std::size_t offset=1;offset<=3*moves;++offset) limits.push_back(fitted_at+offset);
        for(auto cap:limits) {
            std::size_t at_a=0,at_b=0;
            const auto a=refit(false,cap,at_a),b=refit(true,cap,at_b);
            identical(a.tree,b.tree);
            expect(at_a==fitted_at && at_a==at_b && a.evaluations==b.evaluations &&
                   a.topology_candidates==moves && a.topology_candidates==b.topology_candidates &&
                   a.stop_reason==b.stop_reason && a.trace==b.trace && a.score.objective==b.score.objective &&
                   a.accepted_moves==b.accepted_moves && a.branch_updates==b.branch_updates,
                   "Compact plateau replay changed scoring, ordering or accounting");
        }
    }
    const auto alignment=aioi::parse_fasta(">a\nACGTNRACGTAC\n>b\nACGTR?ACGTTC\n>c\nTCGTN-ACGTGC\n>d\nTCGTNYACGTGC\n","dna");
    aioi::QualityResult quality;for(const auto& label:species.leaf_labels()) quality.species[label].detection=.8;
    const std::map<std::string,std::string> mapping{{"a","A"},{"b","B"},{"c","C"},{"d","D"}};
    for(unsigned config=0;config<4;++config) for(std::size_t cap:{9U,80U,800U,4000U}) {
        const auto substitution=aioi::make_substitution(aioi::parse_model(config%2?"GTR+G4":"JC",aioi::Datatype::dna),aioi::Datatype::dna);
        aioi::SequenceLikelihood old_sequence(alignment,substitution),new_sequence(alignment,substitution);
        aioi::UndatedDtl old_dtl(species,quality,mapping,{.02,.01,.3}),new_dtl(species,quality,mapping,{.02,.01,.3});
        aioi::SearchModel a{old_sequence,&old_dtl,.3,{},{}},b{new_sequence,&new_dtl,.3,{},{}};
        aioi::SearchOptions options;options.max_evaluations=cap;options.max_rounds=3;options.topology_moves="spr";options.spr_radius=2;
        options.optimize_branches=config%2;options.root_search=config<2?"fixed":"all";options.stream_nni=options.stream_spr=false;
        const auto old=aioi::search_joint(gene,a,options);options.stream_nni=options.stream_spr=true;
        const auto fresh=aioi::search_joint(gene,b,options);identical(old.tree,fresh.tree);
        expect(old.trace==fresh.trace&&old.score.objective==fresh.score.objective,"Streamed SPR changed scientific result");
        expect(old.evaluations==fresh.evaluations&&old.accepted_moves==fresh.accepted_moves&&old.spr_moves==fresh.spr_moves&&old.root_candidates==fresh.root_candidates&&old.topology_candidates==fresh.topology_candidates&&old.branch_updates==fresh.branch_updates&&old.stop_reason==fresh.stop_reason,"Streamed SPR changed search/evaluation accounting");
    }
    std::cout<<"SPR stream checks="<<checks<<"; legacy layouts/order/dedup/lengths and search states verified\n";
}catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 1;}}
