#include "aioi/search.hpp"
#include "aioi/detail/spr_likelihood.hpp"
#include "aioi/detail/zero_length_spr.hpp"
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/error.hpp"
#include "aioi/memory.hpp"
#include "aioi/timing.hpp"
#include <bit>
#include <cmath>
#include <iostream>
#include <map>
#include <random>
#include <stdexcept>
#include <string_view>

namespace {
std::size_t checks=0;
void expect(bool ok,const char* message) {++checks;if(!ok) throw std::runtime_error(message);}
void exact(double a,double b) {
    expect(std::bit_cast<std::uint64_t>(a)==std::bit_cast<std::uint64_t>(b),"Candidate sequence arithmetic differs from full traversal");
}
void close(double a,double b) {
    expect(a==b||std::abs(a-b)<1e-8,"Cached subtree scales disagree with the independent full sum");
}
std::string balanced(unsigned first,unsigned last) {
    if(last-first==1) return "g"+std::to_string(first)+":0.1";
    const auto mid=(first+last)/2;
    return "("+balanced(first,mid)+","+balanced(mid,last)+"):0.1";
}
aioi::Alignment alignment(unsigned tips,bool aa,unsigned sites=17) {
    std::string fasta;const std::string alphabet=aa?"ARNDCQEGHILKMFPSTWYVX?-":"ACGTRYSWKMBDHVN?-";
    for(unsigned tip=0;tip<tips;++tip) {
        fasta+=">g"+std::to_string(tip)+"\n";
        for(unsigned site=0;site<sites;++site) fasta+=alphabet[(site*7+tip*(site%5+1))%alphabet.size()];
        fasta+='\n';
    }
    return aioi::parse_fasta(fasta,aa?"aa":"dna");
}
void check_fixed_root_workspace() {
    const auto tree=aioi::parse_newick(balanced(0,8)+";",false);
    const auto data=alignment(8,true);
    const auto model=aioi::parse_model("LG+R4",aioi::Datatype::aa);
    const auto initial=aioi::make_substitution(model,aioi::Datatype::aa);
    aioi::SequenceLikelihood stable(data,initial,true);
    aioi::SequenceLikelihood fixed(data,initial,true,false,0,&tree);
    exact(stable.evaluate(tree),fixed.evaluate(tree));
    exact(stable.evaluate(tree),fixed.evaluate(tree));

    aioi::SubstitutionParameters parameters;
    parameters.free_rate_rates={0.,.25,.25,2.};
    parameters.free_rate_weights={.1,.3,.4,.2};
    const auto changed=aioi::make_substitution(model,aioi::Datatype::aa,parameters);
    stable.set_substitution(changed);
    fixed.set_substitution(changed);
    exact(stable.evaluate(tree),fixed.evaluate(tree));
    exact(stable.evaluate(tree),fixed.evaluate(tree));

    aioi::NniCandidates candidates(tree);
    for(unsigned i=0;i<2;++i) {
        expect(candidates.next(),"Missing fixed-root promotion candidate");
        exact(stable.evaluate(candidates.view()),fixed.evaluate(candidates.view()));
    }
    exact(stable.evaluate(tree),fixed.evaluate(tree));
}
template<class Producer>
void scan(Producer& producer,aioi::SequenceLikelihood& full,aioi::SequenceLikelihood& fresh,
          const aioi::Substitution& substitution,std::size_t limit=100000,
          void (*compare)(double,double)=exact) {
    std::size_t i=0;
    while(i<limit&&producer.next()) {
        const auto view=producer.view();const auto& tree=view.tree();
        if(i%13==3) {++i;continue;} // Leave a gap in the producer revisions.
        if(i%17==5) {full.set_substitution(substitution);fresh.set_substitution(substitution);}
        if(i%19==6) {full.release_workspace();fresh.release_workspace();}
        compare(full.evaluate(tree),fresh.evaluate(view));
        compare(full.evaluate(tree),fresh.evaluate(view)); // Same revision is safe.
        if(i%11==4) {
            auto other=tree;for(auto& node:other.nodes) if(node.parent) node.length=.23;
            compare(full.evaluate(other),fresh.evaluate(other));
            compare(full.evaluate(tree),fresh.evaluate(view));
        }
        if(i%23==7&&tree.nodes.size()>1) {
            const auto edge=tree.nodes[tree.root].children[0];
            compare(full.edge_likelihood(tree,edge).evaluate(tree.nodes[edge].length.value_or(.1)),
                  fresh.edge_likelihood(tree,edge).evaluate(tree.nodes[edge].length.value_or(.1)));
            compare(full.evaluate(tree),fresh.evaluate(view));
        }
        ++i;
    }
}
void check_sparse_projections(bool protein,bool use_outside) {
    constexpr unsigned leaves=8192;
    const auto tree=aioi::parse_newick(balanced(0,leaves)+";",false);
    const auto patterns=aioi::compress_patterns(alignment(leaves,protein,protein?5:17));
    const auto alphabet=protein?aioi::Datatype::aa:aioi::Datatype::dna;
    const auto model=aioi::parse_model(protein?"LG+R4":"GTR+R4",alphabet);
    const auto sub=aioi::make_substitution(model,alphabet);
    aioi::SprCandidates cursor(tree);
    aioi::detail::SprSequenceLikelihood batch(tree,patterns,sub,0,2);
    if(use_outside) batch.enable_sparse_outside();
    for(unsigned pass=0;pass<3;++pass) {
        std::vector<aioi::SprMove> panel;
        for(unsigned k=0;k<61000;++k) {
            expect(cursor.next(),"Missing sparse placement");
            if(k%503==0 || k%107==3) panel.push_back(cursor.move());
        }
        expect(panel.front().pruned!=panel.back().pruned,"Single-cut projection test");
        aioi::detail::SprSequenceLikelihood reference(tree,patterns,sub,0,2);
        const auto all=reference.score_selected(panel);
        const auto stored=batch.score_selected(panel);
        expect(all && stored && all->size()==panel.size() && stored->size()==panel.size(),
               "Incomplete sparse projection panel");
        for(std::size_t k=0;k<panel.size();++k) exact((*stored)[k],(*all)[k]);
    }
    // The targets near the first cuts occupy a small proper subtree.
    // Compare cached and root-based paths for cuts that change
    // parents, direct siblings and ancestors of the target.
    aioi::SprCandidates local(tree);
    std::vector<aioi::SprMove> nearby;
    auto previous=tree.root;
    unsigned visited=0,targets=0;
    while(visited<=5 && local.next_deferred()) {
        const auto m=local.move();
        if(previous!=m.pruned) {previous=m.pruned;targets=0;++visited;}
        if(++targets<=32) nearby.push_back(m);
    }
    expect(nearby.size()>128,"Incomplete sparse subtree example");
    aioi::detail::SprSequenceLikelihood direct(tree,patterns,sub,0,2);
    const auto full=direct.score_selected(nearby),cached=batch.score_selected(nearby);
    expect(full && cached && full->size()==nearby.size() && cached->size()==nearby.size(),
           "Incomplete sparse outside comparison");
    for(std::size_t i=0;i<nearby.size();++i) exact((*full)[i],(*cached)[i]);
}

void check_large_filtered_panels() {
    // Four blocks including a short final block. Check unordered
    // survivors against ordinary summation on repeated, overlapping cuts.
    constexpr unsigned leaves=8192;
    auto tree=aioi::parse_newick(balanced(0,leaves)+";",false);
    const auto data=alignment(leaves,false,53);
    const auto patterns=aioi::compress_patterns(data);
    expect(patterns.masks.size()==53,"Missing large-panel patterns");
    const auto model=aioi::parse_model("GTR+R4",aioi::Datatype::dna);
    const auto sub=aioi::make_substitution(model,aioi::Datatype::dna);
    aioi::SprCandidates cursor(tree);
    std::vector<aioi::SprMove> panel(120000);
    std::vector<double> floors(panel.size());
    aioi::detail::SprSequenceLikelihood batch(tree,patterns,sub,0,2);
    for(unsigned pass=0;pass<3;++pass) {
        for(auto& move:panel) {
            expect(cursor.next(),"Missing large SPR placement");
            move=cursor.move();
        }
        aioi::detail::SprSequenceLikelihood reference(tree,patterns,sub,0,2);
        const auto all=reference.score_selected(panel);
        expect(all && all->size()==panel.size(),"Missing large SPR panel");
        for(std::size_t i=0;i<panel.size();++i)
            floors[i]=i%13==0?-INFINITY:i%11==0?(*all)[i]:i%17==0?(*all)[i]+.1:0.;
        const auto kept=batch.filter(panel,floors);
        expect(kept && kept->size()==panel.size(),"Incomplete filtered SPR panel");
        std::size_t removed=0;
        for(std::size_t i=0;i<panel.size();++i) {
            if((*kept)[i]) exact(*(*kept)[i],(*all)[i]);
            else {
                expect((*all)[i]<floors[i],"Unsafe large SPR bound");
                ++removed;
            }
        }
        expect(removed>0,"No large SPR bound exercised");
    }
}

void check_mixed_target_bounds() {
    // The second panel reuses projections. Vary the rate mixture, edge
    // lengths and pattern weights. Leave just one real target in the
    // last 16-wide table and a partial group of 64 patterns.
    constexpr unsigned leaves=8193;
    auto tree=aioi::parse_newick(balanced(0,leaves)+";",false);
    std::mt19937_64 random(904);
    for(auto& node:tree.nodes)
        if(node.parent) node.length=.005+.002*static_cast<double>(random()%201);
    auto patterns=aioi::compress_patterns(alignment(leaves,false,71));
    for(auto& weight:patterns.weights) weight*=1.+static_cast<double>(random()%10);
    aioi::SubstitutionParameters params;
    params.frequencies={.12,.23,.29,.36};
    params.free_rate_rates={.05,.4,1.1,2.8};
    params.free_rate_weights={.1,.35,.4,.15};
    const auto sub=aioi::make_substitution(aioi::parse_model("GTR+R4",aioi::Datatype::dna),
                                            aioi::Datatype::dna,params);
    aioi::SprCandidates cursor(tree);
    std::vector<aioi::SprMove> panel(120000);
    for(auto& move:panel) {
        expect(cursor.next(),"Missing mixed-rate SPR placement");
        move=cursor.move();
    }
    aioi::detail::SprSequenceLikelihood reference(tree,patterns,sub,0,2),batch(tree,patterns,sub,0,2);
    const auto all=reference.score_selected(panel);
    expect(all && all->size()==panel.size(),"Incomplete mixed-rate reference");
    std::vector<double> floors(panel.size());
    for(unsigned pass=0;pass<2;++pass) {
        for(std::size_t i=0;i<panel.size();++i) {
            const auto offset=(i+pass)%5;
            floors[i]=offset==0?-INFINITY:offset==1?(*all)[i]:offset==2?(*all)[i]-1.e-7:
                      offset==3?(*all)[i]+.01:0.;
        }
        const auto kept=batch.filter(panel,floors);
        expect(kept && kept->size()==panel.size(),"Incomplete mixed-rate screening");
        std::size_t removed=0;
        for(std::size_t i=0;i<panel.size();++i) {
            if((*kept)[i]) exact(*(*kept)[i],(*all)[i]);
            else {
                expect((*all)[i]<floors[i],"Unsafe mixed-rate SPR bound");
                ++removed;
            }
        }
        expect(removed>0,"No mixed-rate placements removed");
    }
    // Empty the first cut and leave sparse descendants in the others.
    // Their paths must survive even when the ancestors fail the bound.
    for(std::size_t i=0;i<panel.size();++i)
        floors[i]=panel[i].pruned!=panel.front().pruned && i%521==0?-INFINITY:0.;
    const auto sparse=batch.filter(panel,floors);
    expect(sparse && sparse->size()==panel.size(),"Incomplete sparse column panel");
    std::size_t protected_count=0;
    for(std::size_t i=0;i<panel.size();++i) {
        if((*sparse)[i]) exact(*(*sparse)[i],(*all)[i]);
        else expect((*all)[i]<floors[i],"Missing protected sparse placement");
        protected_count+=floors[i]==-INFINITY;
    }
    expect(protected_count>0,"Missing sparse descendants");
}

void check_zero_length_spr(bool protein) {
    const auto type=protein?aioi::Datatype::aa:aioi::Datatype::dna;
    const auto model=aioi::parse_model(protein?"LG+R4":"GTR+R4",type);
    aioi::SubstitutionParameters params;
    params.free_rate_rates={0.,.3,1.1,3.};
    params.free_rate_weights={.1,.3,.4,.2};
    const auto sub=aioi::make_substitution(model,type,params);
    auto tree=aioi::parse_newick("((((a:0,b:0):0,c:0):0,d:0.1):0,((e:0,f:0):0,g:0):0.2);",false);
    const auto data=aioi::parse_fasta(
        protein?">a\nARE\n>b\nA-X\n>c\n?RE\n>d\nRYN\n>e\nVQE\n>f\n-XE\n>g\n?Q?\n":
                ">a\nAGC\n>b\nR-N\n>c\n?GC\n>d\nTGT\n>e\nCCT\n>f\n-NY\n>g\n?C?\n",
        protein?"aa":"dna");
    const auto patterns=aioi::compress_patterns(data);
    aioi::SequenceLikelihood scorer(data,sub,false);
    std::size_t conflicts=0,neutral=0,finite=0;
    for(unsigned trial=0;trial<4;++trial) {
        for(auto& node:tree.nodes) {
            if(node.label=="b") node.length=trial==1?1.e-8:0.;
            if(node.label=="c") {
                node.length=0.;
                if(trial==2) node.length.reset();
            }
            if(node.label=="d") node.length=trial==3?1.e-6:.1;
        }
        const double initial=scorer.evaluate(tree);
        expect(std::isfinite(initial),"Nonfinite zero-edge fixture");
        aioi::detail::ZeroLengthSpr screen(tree,patterns);
        std::vector<aioi::SprMove> panel,known;
        std::vector<double> expected;
        aioi::SprCandidates cursor(tree);
        while(cursor.next()) {
            const auto move=cursor.move();
            const auto score=scorer.evaluate(cursor.tree());
            panel.push_back(move);
            expected.push_back(score);
            if(screen.impossible(move)) {
                known.push_back(move);
                expect(score==-std::numeric_limits<double>::infinity(),"False SPR zero");
                ++conflicts;
            } else if(screen.same_component(move)) {
                known.push_back(move);
                close(initial,score);
                ++neutral;
            } else if(std::isfinite(score)) ++finite;
        }
        aioi::detail::SprSequenceLikelihood batch(tree,patterns,sub);
        for(unsigned pass=0;pass<2;++pass) {
            std::vector<double> floors(panel.size(),-INFINITY);
            if(pass) for(std::size_t i=0;i<panel.size();i+=2) floors[i]=0.;
            const auto ordinary=batch.filter(panel,floors);
            expect(ordinary && ordinary->size()==panel.size(),"Missing ordinary panel");
            const auto scores=batch.filter_zero_edges(panel,floors,screen,initial);
            expect(scores && scores->size()==panel.size(),"Missing mixed zero-edge panel");
            for(std::size_t i=0;i<panel.size();++i) {
                const auto value=(*scores)[i];
                if(screen.impossible(panel[i])) expect(value && *value==-INFINITY,"Lost SPR conflict");
                else if(screen.same_component(panel[i])) expect(value && *value==initial,"Lost inherited score");
                else {
                    // A near-zero transition can amplify rounding in the
                    // midpoint approximation. Compaction must reproduce
                    // the ordinary panel arithmetic for retained scores.
                    if(value && (*ordinary)[i]) exact(*value,*(*ordinary)[i]);
                    else expect(expected[i]<floors[i],"Wrong SPR floor after compaction");
                }
            }
        }
        const auto resolved=batch.filter_zero_edges(known,std::vector<double>(known.size()),screen,initial);
        expect(resolved && resolved->size()==known.size(),"Missing fully resolved zero-edge panel");
        for(const auto value:*resolved) expect(value && (*value==initial || *value==-INFINITY),"Missing resolved score");
    }
    expect(conflicts && neutral && finite,"Missing zero-edge SPR coverage");
}

void check_single_dna_neutral() {
    using namespace aioi;
    constexpr unsigned tips=512,sites=32;
    auto tree=parse_newick(balanced(0,tips)+";",false);
    auto data=alignment(tips,false,sites);
    const auto species=parse_newick("S;",true);
    QualityResult quality;
    quality.species["S"].detection=1.;
    std::map<std::string,std::string> mapping;
    NodeId separated=tree.root,cherry=tree.root;
    // Two copies in different cherries share a mutation. Most placements
    // are ties, but bringing these copies together improves the likelihood.
    for(auto& node:tree.nodes) if(node.parent) {
        node.length=0.;
        if(!node.leaf()) continue;
        mapping[node.label]="S";
        const auto i=std::stoul(node.label.substr(1));
        if(i==8) separated=*node.parent;
        if(i==508) cherry=*node.parent;
        auto& row=data.masks.at(node.label);
        for(unsigned j=0;j<sites;++j) row[j]=i==j+32 ? 15u : 1u<<(j%4);
        if(i==0 || i==2) {
            row[0]=2;
            node.length=.02;
        }
    }
    // Restoring a distant broken cherry can improve X1 in the protected
    // band even though all sequence factors there are unchanged.
    apply_nni(tree,{cherry,0});
    // A tiny positive edge separates the g8/g9 cherry. Count the eligible
    // radius-four moves independently, including cuts with positive stems
    // but excluding suppression, bisection or crossing of the tiny edge.
    tree.nodes[separated].length=1.e-13;
    constexpr double near_eta=7.5e-9;
    const DtlParameters rates{.2,0.,.1};
    UndatedDtl reference(species,quality,mapping,rates);
    const auto initial=reference.evaluate(tree,near_eta).log_likelihood;
    SprCandidates local(tree,4);
    std::size_t eligible=0,protected_moves=0;
    while(local.next()) {
        const auto [cut,target]=local.move();
        if(tree.nodes[cut].parent==separated || tree.nodes[target].parent==separated ||
           tree.nodes[target].length!=0.) continue;
        ++eligible;
        const auto gain=reference.evaluate(local.view(),near_eta).log_likelihood-initial;
        if(gain>5e-9) {
            expect(gain<1e-8,"Expected a near-threshold X1 gain");
            ++protected_moves;
        }
    }
    const auto sub=make_substitution(parse_model("GTR+R4",Datatype::dna),Datatype::dna);
    struct Run {
        SearchResult result;
        std::uint64_t calls,neutral,reconciliations;
    };
    auto run=[&](unsigned workers,double eta=0.,const Substitution* fitted=nullptr) {
        SequenceLikelihood seq(data,sub);
        UndatedDtl dtl(species,quality,mapping,rates);
        SearchModel model{seq,&dtl,eta,{},{}};
        model.fit_sequence_parameters=[&](const Tree& current,JointScore& score,std::size_t& used,std::size_t limit) {
            if(!fitted) return true;
            if(used>=limit) return false;
            seq.set_substitution(*fitted);
            score.sequence=seq.evaluate(current);
            score.update_objective();
            ++used;
            return true;
        };
        SearchOptions options;
        options.topology_moves="spr";
        options.spr_scoring_workers=workers;
        options.spr_adaptive_fitting=options.spr_expand_on_stall=true;
        options.nni_batching=options.spr_batching=false;
        options.max_rounds=1;
        options.max_evaluations=100'000;
        options.branch_iterations=2;
        options.candidate_refinements=2;
        TimingSession timing(true);
        auto result=search_joint(tree,model,options);
        expect(result.stop_reason=="max-rounds" && result.spr_moves && result.branch_updates &&
               result.score.objective>result.starting_objective,"Incomplete single DNA SPR search");
        close(result.score.sequence,reference_sequence_log_likelihood(result.tree,seq.compressed_patterns(),fitted?*fitted:sub));
        return Run{std::move(result),timing.phases()[static_cast<std::size_t>(TimingPhase::sequence_evaluate)].calls,
                   timing.counters()[static_cast<std::size_t>(TimingCounter::spr_neutral_sequences)],
                   timing.phases()[static_cast<std::size_t>(TimingPhase::reconciliation_evaluate)].calls};
    };
    const auto ordinary=run(7),reuse=run(8);
    const auto& a=ordinary.result;
    const auto& b=reuse.result;
    expect(!ordinary.neutral && eligible>1000 && reuse.neutral==eligible &&
           ordinary.calls==reuse.calls+reuse.neutral,
           "Single DNA SPR did not avoid ordinary rechecks");
    expect(ordinary.reconciliations==reuse.reconciliations && reuse.reconciliations>reuse.neutral &&
           a.evaluations==b.evaluations && a.topology_candidates==b.topology_candidates &&
           a.accepted_moves==b.accepted_moves && a.branch_updates==b.branch_updates,
           "Single DNA SPR changed search work or reconciliation rechecks");
    close(a.score.objective,b.score.objective);
    close(a.score.reconciliation,b.score.reconciliation);
    expect(canonical_newick(a.tree)==canonical_newick(b.tree),"Single DNA SPR fit changed");
    const auto guarded=run(8,near_eta);
    expect(protected_moves && guarded.neutral+protected_moves==eligible,
           "Single DNA SPR failed to protect near-threshold improvements");
    std::cout<<"Single DNA SPR ordinary calls "<<ordinary.calls<<" -> "<<reuse.calls
             <<", "<<reuse.neutral<<" neutral, "<<reuse.reconciliations<<" reconciliations, "
             <<b.topology_candidates<<" candidates, "<<b.evaluations<<" charged, "
             <<protected_moves<<" protected at positive eta\n";

    // Four classes can remain after a fit without retaining FreeRate.
    const auto gamma=make_substitution(parse_model("GTR+G4",Datatype::dna),Datatype::dna);
    expect(!run(8,0.,&gamma).neutral,"Reused single DNA scores after leaving FreeRate");

    // Leave just one connected zero path. Near-zero neighbors must not
    // admit this sparse tree, even though the path still allows neutral moves.
    for(auto& node:tree.nodes) if(node.parent && node.length==0.) node.length=1.e-13;
    for(auto id=separated;id!=tree.root;id=*tree.nodes[id].parent) tree.nodes[id].length=0.;
    expect(!run(8).neutral,"Sparse exact zeros admitted single DNA reuse");
}

void check_midpoint_scores(bool protein) {
    const auto type=protein?aioi::Datatype::aa:aioi::Datatype::dna;
    const auto model=aioi::parse_model(protein?"LG+R4":"GTR+R4",type);
    aioi::SubstitutionParameters params;
    params.free_rate_rates={0.,.3,1.1,3.};
    params.free_rate_weights={.1,.3,.4,.2};
    if(!protein) {params.frequencies={.1,.2,.3,.4};params.exchangeabilities={.7,2.3,1.4,.6,3.,1.};}
    const auto substitution=aioi::make_substitution(model,type,params);
    auto tree=aioi::parse_newick(balanced(0,18)+";",false);
    for(auto id:aioi::postorder(tree)) if(id!=tree.root) {
        if(id%11==0) tree.nodes[id].length.reset();
        else tree.nodes[id].length=id%9==0?0.:.01*(id+1);
    }
    const std::string alphabet=protein?"ARNDCQEGHILKMFPSTWYVX?-":"ACGTNRY?-";
    std::mt19937 rng(52);
    std::string fasta;
    for(unsigned tip=0;tip<18;++tip) {
        fasta+=">g"+std::to_string(tip)+"\n";
        for(unsigned site=0;site<95;++site)
            fasta.append(1+site%3,alphabet[rng()%alphabet.size()]);
        fasta+="\n";
    }
    const auto data=aioi::parse_fasta(fasta,protein?"aa":"dna");
    aioi::SequenceLikelihood reference(data,substitution,false);
    // Library callers can retain unused node slots after rerooting.
    for(auto& node:tree.nodes) {
        if(node.parent) ++*node.parent;
        for(auto& child:node.children) ++child;
    }
    ++tree.root;
    tree.nodes.insert(tree.nodes.begin(),aioi::Node{});
    const auto& patterns=reference.compressed_patterns();
    auto ticking=+[]() {static double time=0.;return ++time;};
    {
        aioi::detail::CpuBudget expired(.5,ticking);
        expect(!aioi::detail::nni_sequence_likelihoods(tree,patterns,substitution),"Interrupted NNI pass returned partial scores");
    }
    const auto scores=aioi::detail::nni_sequence_likelihoods(tree,patterns,substitution);
    expect(scores.has_value(),"Completed NNI pass returned no scores");
    for(const unsigned workers:{16,64}) {
        const auto wide=aioi::detail::nni_sequence_likelihoods(tree,patterns,substitution,workers);
        expect(wide==scores,"Parallel NNI changed a rounded per-candidate score");
    }
    for(aioi::NniCandidates moves(tree);moves.next();) {
        const auto move=moves.move();
        const double value=(*scores)[move.child][move.which],full=reference.evaluate(moves.tree());
        expect(value==full||std::abs(value-full)<1e-8,"NNI edge score differs from whole-tree pruning");
    }
    for(std::size_t radius:{0,2,4}) {
        aioi::detail::SprSequenceLikelihood batch(tree,patterns,substitution,radius);
        aioi::detail::SprSequenceLikelihood parallel(tree,patterns,substitution,radius,4);
        aioi::SprCandidates moves(tree,radius);
        expect(moves.next(),"Midpoint fixture has no graft");
        const auto first=moves.move();
        {
            aioi::detail::CpuBudget expired(.5,ticking);
            expect(!batch.score(first.pruned,first.target),"Interrupted midpoint batch returned a partial sum");
        }
        {
            aioi::detail::CpuBudget expires_during_placement(4.5,ticking);
            expect(!parallel.score(first.pruned,first.target),"Interrupted workers published a partial sum");
            expect(parallel.workers_used()==4,"Interruption was not exercised inside a parallel placement batch");
        }
        std::size_t tested=0;
        std::vector<aioi::SprMove> selected;
        std::vector<double> selected_scores;
        do {
            const auto move=moves.move();
            const auto remaining=tested++<50?std::size_t{1}:std::numeric_limits<std::size_t>::max();
            const auto value=batch.score(move.pruned,move.target,remaining);
            expect(value.has_value(),"Complete midpoint batch has no score");
            const auto threaded=parallel.score(move.pruned,move.target,remaining);
            expect(threaded.has_value(),"Parallel midpoint batch did not recover from cancellation");
            exact(*threaded,*value);
            if(!radius && tested%3==0) {
                selected.push_back(move);
                selected_scores.push_back(*value);
            }
            const auto full=reference.evaluate(moves.tree());
            expect(*value==full||std::abs(*value-full)<1e-8,"SPR midpoint likelihood differs from whole-tree pruning");
        } while(moves.next());
        if(!radius) {
            {
                aioi::detail::CpuBudget expired(.5,ticking);
                expect(!parallel.score_selected(selected),"Interrupted selected midpoint batch returned partial scores");
            }
            const auto actual=parallel.score_selected(selected);
            expect(actual && actual->size()==selected_scores.size(),"Selected midpoint scores are missing");
            for(std::size_t i=0;i<selected.size();++i) exact((*actual)[i],selected_scores[i]);
            for(int trial=0;trial<3;++trial) {
                auto floors=selected_scores;
                for(std::size_t i=0;i<floors.size();++i)
                    floors[i]=i%9==0?-INFINITY:trial==0?floors[i]:trial==1?0.:selected_scores.front();
                auto survivors=parallel.filter(selected,floors);
                expect(survivors && survivors->size()==selected.size(),"Missing SPR bounds");
                std::size_t skipped=0;
                for(std::size_t i=0;i<selected.size();++i) {
                    if((*survivors)[i]) exact(*(*survivors)[i],selected_scores[i]);
                    else {++skipped;expect(selected_scores[i]<floors[i],"Incorrect upper bound");}
                }
                if(trial==1) expect(skipped>0,"No placements screened");
            }
            // An impossible placement has a real -infinity score. Search
            // must distinguish this from a proven skip and recheck it.
            auto zero=tree;
            for(auto id:aioi::postorder(zero)) if(id!=zero.root) zero.nodes[id].length=0.;
            aioi::detail::SprSequenceLikelihood singular(zero,patterns,substitution,0,4);
            std::vector<double> low(selected.size(),-1.e100);
            const auto raw=singular.score_selected(selected);
            const auto guarded=singular.filter(selected,low);
            expect(raw && guarded,"Missing singular SPR scores");
            std::size_t impossible=0;
            for(std::size_t i=0;i<selected.size();++i) {
                expect((*guarded)[i].has_value(),"Nonfinite placement was silently omitted");
                if((*raw)[i]==-INFINITY) {
                    ++impossible;
                    expect(*(*guarded)[i]==-INFINITY,"Impossible placement changed");
                }
            }
            expect(impossible>0,"Singular fixture never exercised a zero site probability");
            const auto ordinary=parallel.score(first.pruned,first.target);
            const auto expected=batch.score(first.pruned,first.target);
            expect(ordinary && expected,"Ordinary midpoint scoring did not resume after a selected batch");
            exact(*ordinary,*expected);
        }
    }
}
void check_medium_workers(bool aa, std::size_t tips) {
    const auto tree=aioi::parse_newick(balanced(0,tips)+";",false);
    const auto type=aa?aioi::Datatype::aa:aioi::Datatype::dna;
    const auto model=aioi::make_substitution(aioi::parse_model(aa?"LG+R4":"GTR+R4",type),type);
    // A short final block prepares with fewer lanes. All cut workers
    // must resume for the last dispatch.
    auto data=alignment(tips,aa);
    data.sites=data.columns=aa && tips!=400?37u:133u;
    std::mt19937 rng(314);
    for(auto& [name,row]:data.masks)
        while(row.size()<data.sites) row.push_back(std::uint64_t{1}<<(rng()%(aa?20:4)));
    aioi::SequenceLikelihood reference(data,model,false);
    const auto& patterns=reference.compressed_patterns();
    expect(patterns.masks.size()==data.sites,"Medium SPR fixture lost its short last block");
    // The medium LG path also builds the residual tree after a
    // radius-four cut. Exercise both single-state and ambiguous leaves.
    for(std::size_t radius:{0,2,4}) {
        if(radius==4 && !aa) continue;
        aioi::detail::SprSequenceLikelihood serial(tree,patterns,model,radius,1);
        aioi::detail::SprSequenceLikelihood parallel(tree,patterns,model,radius,8);
        aioi::SprCandidates candidates(tree,radius);
        const bool replay=!radius;
        for(unsigned sample=0;sample<(replay?32u:24u);++sample) {
            expect(candidates.next(),"Missing medium-tree SPR placement");
            const auto move=candidates.move();
            const auto remaining=8*tree.nodes.size();
            const auto one=serial.score(move.pruned,move.target,remaining);
            // Rescoring a shortlist skips placements that already have
            // materialized trees with fitted branches or a different root.
            if(replay && sample>=24 && sample%2==0) continue;
            const auto many=parallel.score(move.pruned,move.target,remaining);
            expect(one.has_value() && many.has_value(),"Medium-tree SPR score missing");
            exact(*one,*many);
            close(*many,reference.evaluate(candidates.tree()));
        }
        const unsigned expected_workers=!radius && tips>=400 ? 8u : 4u;
        expect(parallel.workers_used()==expected_workers,"Unexpected medium-tree SPR worker limit");
    }
}

void check_medium_lg_limits() {
    const auto aa=aioi::Datatype::aa;
    const auto model=aioi::make_substitution(aioi::parse_model("LG+R4",aa),aa);
    for(unsigned tips:{399u,400u,999u,1000u}) {
        const auto tree=aioi::parse_newick(balanced(0,tips)+";",false);
        const auto patterns=aioi::compress_patterns(alignment(tips,true,131));
        aioi::detail::SprSequenceLikelihood batch(tree,patterns,model,0,8);
        expect(!batch.enable_transfer_lg_screen() &&
               batch.enable_medium_screen()==(tips>=400 && tips<1000),"Wrong medium LG interval");
    }
}

void check_medium_ranking(bool protein) {
    constexpr unsigned tips=504,sites=131;
    auto tree=aioi::parse_newick(balanced(0,tips)+";",false);
    const auto type=protein?aioi::Datatype::aa:aioi::Datatype::dna;
    auto data=alignment(tips,protein,sites);
    std::mt19937 rng(191);
    unsigned tip=0;
    for(auto id:aioi::postorder(tree)) {
        auto& node=tree.nodes[id];
        if(!node.leaf()) {
            if(tip<=8) node.length=0.;
            continue;
        }
        node.length=tip>=8 && tip%2==0 ? 0. : (tip%3==0 ? 1.e-6 : .08);
        auto& row=data.masks.at(node.label);
        for(auto& mask:row) mask=rng()%5<3 ? (protein?0xfffffu:15u) : (1u<<(rng()%(protein?20:4)));
        ++tip;
    }
    auto patterns=aioi::compress_patterns(data);
    patterns.weights[3]=7;
    const auto sub=aioi::make_substitution(aioi::parse_model(protein?"LG+R4":"GTR+R4",type),type);
    using Scorer=aioi::detail::SprSequenceLikelihood;
    Scorer reference(tree,patterns,sub,0,8),batch(tree,patterns,sub,0,8);
    {
        aioi::detail::CpuBudget cpu(3600.);
        expect(!batch.enable_medium_screen(),"CPU budget admitted medium SPR screen");
    }
    {
        aioi::MemoryPlan plan;
        plan.limit=std::numeric_limits<std::size_t>::max();
        aioi::MemoryBudget memory(plan);
        expect(!batch.enable_medium_screen(),"Memory budget admitted medium SPR screen");
    }
    expect(!batch.enable_transfer_lg_screen(),"Transfer screen intercepted a medium panel");
    expect(batch.enable_medium_screen(),"Medium SPR guard rejected safe projections");
    expect(!batch.enable_transfer_lg_screen(),"Transfer screen replaced medium guard");
    aioi::detail::ZeroLengthSpr zeros(tree,patterns);
    aioi::SprCandidates cursor(tree);
    std::vector<aioi::SprMove> moves(24577);
    std::vector<double> floors(moves.size());
    for(auto& move:moves) {
        expect(cursor.next_deferred(),"Missing guarded medium SPR move");
        move=cursor.move();
    }
    // Use the ordinary full-cut scorer, including the short last block.
    std::vector<double> all;
    for(auto m:moves) all.push_back(reference.score(m.pruned,m.target).value());
    {
        auto tick=+[] {static double now=0.;return ++now;};
        aioi::detail::CpuBudget wall({},aioi::detail::process_cpu_seconds,2.5,tick);
        expect(!batch.filter(moves,floors),"Published interrupted medium panel");
    }
    std::size_t removed=0,conflicts=0,neutral=0;
    aioi::TimingSession timing(true);
    // First resolve certified conflicts, then replay without shortcuts.
    // A neutral attachment must never inherit the sentinel score.
    for(unsigned pass=0;pass<2;++pass) {
        for(std::size_t i=0;i<moves.size();++i) {
            const auto k=(i+pass)%5;
            floors[i]=k==0?-INFINITY:k==1?all[i]:k==2?all[i]+1.e-7:0.;
        }
        const auto kept=pass ? batch.filter(moves,floors).value() :
            batch.filter_zero_edges(moves,floors,zeros,-123.).value();
        expect(kept.size()==moves.size(),"Short guarded medium panel");
        for(std::size_t i=0;i<moves.size();++i) {
            if(zeros.impossible(moves[i])) {
                expect(kept[i] && *kept[i]==-INFINITY,"Lost explicit SPR conflict");
                ++conflicts;
            }
            if(zeros.same_component(moves[i])) ++neutral;
            if(kept[i]) exact(*kept[i],all[i]);
            else {
                expect(all[i]+1.e-6<floors[i],"Removed protected medium SPR rank");
                ++removed;
            }
        }
    }
    if(protein) expect(timing.counters()[static_cast<std::size_t>(aioi::TimingCounter::spr_lg_early_targets)]>0,
                       "Missing medium LG target bounds");
    expect(removed && conflicts && neutral,"Incomplete guarded medium coverage");
    auto tiny=tree;
    tiny.nodes[tiny.nodes[tiny.root].children[0]].length=1.e-18;
    expect(!Scorer(tiny,patterns,sub,0,8).enable_medium_screen(),"Unsafe source matrix admitted");
}

// A long stem above a small variable clade. Most placements differ in
// topology, some change only the log scales and others change the root.
void check_sparse_spr_partials() {
    constexpr unsigned tips=512,sites=259;
    auto shape=balanced(0,32);
    for(unsigned i=32;i<96;++i) shape="("+shape+",g"+std::to_string(i)+":0):0";
    auto tree=aioi::parse_newick("("+shape+","+balanced(96,tips)+");",false);
    auto data=alignment(tips,false,sites);
    std::mt19937 rng(691);
    for(auto& node:tree.nodes) if(node.parent) node.length=0.;
    unsigned tip=0;
    for(auto id:aioi::postorder(tree)) {
        auto& node=tree.nodes[id];
        if(!node.leaf()) continue;
        auto& row=data.masks.at(node.label);
        for(unsigned j=0;j<sites;++j) {
            row[j]=1u<<(j%4);
            if(tip>=96 && rng()%64==0) row[j]=rng()%2 ? 15u : (5u|row[j]);
        }
        if(tip==5 || tip==17 || tip==48 || tip%17==16) {
            node.length=tip==5 ? 1.e-12 : .001;
            row[tip%sites]=1u<<((tip%sites+1)%4);
        }
        if(tip==22 || tip==23) {
            row.back()=8u;
            tree.nodes[*node.parent].length=.01;
        }
        ++tip;
    }
    const auto model=aioi::parse_model("GTR+R4",aioi::Datatype::dna);
    // Equal categories make it easy to recover identical normalized
    // partials above a changed positive edge with a different log scale.
    aioi::SubstitutionParameters equal;
    equal.free_rate_rates={1.,1.,1.,1.};
    equal.free_rate_weights={.25,.25,.25,.25};
    auto sub=aioi::make_substitution(model,aioi::Datatype::dna,equal);
    aioi::SequenceLikelihood ordinary(data,sub,true,true),cached(data,sub,true,true);
    cached.set_model_fit_workers(8);
    expect(cached.pattern_count()>=256,"Missing sparse SPR patterns");
    aioi::TimingSession timing(true);
    const auto partials=[&]{return timing.counters()[static_cast<std::size_t>(aioi::TimingCounter::sequence_partials)];};
    std::size_t saved=0,finite=0,conflicts=0,changed=0;
    double last=-INFINITY;
    for(unsigned pass=0;pass<2;++pass) {
        aioi::SprCandidates cursor(tree,pass?4:0);
        for(unsigned i=0;i<160;++i) {
            expect(cursor.next(),"Missing deep SPR candidate");
            if(i%13==5) continue;
            if(i==52) {
                aioi::SubstitutionParameters parameters;
                parameters.free_rate_rates={.2,.6,1.2,3.4};
                parameters.free_rate_weights={.1,.4,.3,.2};
                sub=aioi::make_substitution(model,aioi::Datatype::dna,parameters);
                ordinary.set_substitution(sub);
                cached.set_substitution(sub);
            }
            if(i==90) {ordinary.release_workspace();cached.release_workspace();}
            const auto initial=partials();
            const auto expected=ordinary.evaluate(cursor.tree());
            const auto start=partials();
            std::optional<aioi::detail::CpuBudget> cpu;
            std::optional<aioi::MemoryBudget> memory;
            if(i==20) cpu.emplace(3600.);
            if(i==65) {
                aioi::MemoryPlan plan;
                plan.limit=std::numeric_limits<std::size_t>::max();
                memory.emplace(plan);
            }
            const auto actual=cached.evaluate(cursor.view());
            const auto used=partials()-start;
            exact(actual,expected);
            expect(used<=start-initial,"Extra SPR pruning work");
            if(cpu || memory) expect(used==start-initial,"SPR partial reuse under a resource cap");
            saved+=start-initial-used;
            if(used<start-initial && std::isfinite(last) && std::isfinite(actual) &&
               std::abs(last-actual)>1.e-6) ++changed;
            last=actual;
            if(std::isfinite(actual)) ++finite;
            else ++conflicts;
            if(i%43==0) {
                exact(actual,cached.evaluate(cursor.view()));
                close(actual,aioi::reference_sequence_log_likelihood(cursor.tree(),cached.compressed_patterns(),sub));
            }
        }
    }
    expect(finite && conflicts,"Missing finite or conflicting SPR placements");
#if defined(__linux__) && defined(__x86_64__) && defined(__GNUC__) && !defined(__clang__) && \
    __GNUC__==13 && defined(NDEBUG) && !defined(__FAST_MATH__)
    expect(saved>0,"No SPR ancestor reuse on the ordered CPU backend");
#endif
    if(saved) expect(changed>0,"No changed SPR scale below a reused ancestor");
    std::cout<<"Sparse SPR rechecks "<<finite<<" finite, "<<conflicts<<" impossible, "<<changed<<" changed, "<<saved<<" partials reused\n";
}

void check_local_lg_reuse() {
    constexpr unsigned tips=4099,sites=19;
    auto tree=aioi::parse_newick(balanced(0,tips)+";",false);
    for(std::size_t i=0;i<tree.nodes.size();++i) {
        auto& node=tree.nodes[i];
        if(i!=tree.root) node.length=!node.leaf() && i%7==0 ? 0. : .001+.017*static_cast<double>(i%47);
    }
    std::mt19937 rng(1907);
    constexpr std::string_view alphabet="ARNDCQEGHILKMFPSTWYV-BZJX?";
    std::string fasta;
    for(unsigned i=0;i<tips;++i) {
        fasta+=">g"+std::to_string(i)+"\n";
        for(unsigned j=0;j<sites;++j) fasta+=alphabet[rng()%alphabet.size()];
        fasta+='\n';
    }
    aioi::SubstitutionParameters params;
    params.free_rate_rates={.02,.4,1.2,4.};
    params.free_rate_weights={.1,.3,.4,.2};
    const auto aa=aioi::Datatype::aa;
    const auto model=aioi::make_substitution(aioi::parse_model("LG+R4",aa),aa,params);
    aioi::SequenceLikelihood full(aioi::parse_fasta(fasta,"aa"),model,false);
    const auto& patterns=full.compressed_patterns();
    expect(patterns.weights.size()==sites,"Expected a short final block");
    // Both teams use the same site grouping. Only eight workers can
    // reuse the path. Force multiple cut batches even on a wide layout.
    aioi::detail::SprSequenceLikelihood reuse(tree,patterns,model,4,8),ordinary(tree,patterns,model,4,16);
    constexpr std::size_t remaining=46*1025;
    aioi::SprCandidates moves(tree,4);
    expect(moves.next_deferred(),"Missing local LG placement");
    const auto first=moves.move();
    auto last=first;
    {
        auto tick=+[]() {static double time=0.;return ++time;};
        aioi::detail::CpuBudget wall({},aioi::detail::process_cpu_seconds,1.5,tick);
        expect(!reuse.score(first.pruned,first.target,remaining),"Published an incomplete LG batch");
    }
    std::size_t n=0;
    do {
        const auto m=moves.move();
        last=m;
        const double expected=ordinary.score(m.pruned,m.target,remaining).value();
        // Leave gaps in the readout and roll back materialized moves between checks.
        if(n%17!=3) exact(reuse.score(m.pruned,m.target,remaining).value(),expected);
        if(n%8191==0) close(expected,full.evaluate(moves.view()));
        ++n;
    } while(moves.next_deferred());
    expect(n>remaining && reuse.workers_used()==8,"Missing later LG batches");
    // Revisit the start with a single-cut tail and a warm subtree bank.
    exact(reuse.score(first.pruned,first.target,1).value(),ordinary.score(first.pruned,first.target,1).value());
    // A CPU limit disables sharing even after a successful fill without one.
    aioi::detail::CpuBudget limited(3600.);
    exact(reuse.score(last.pruned,last.target,1).value(),ordinary.score(last.pruned,last.target,1).value());
}

void check_large_local_spr(bool protein,unsigned workers) {
    constexpr unsigned tips=4096;
    constexpr unsigned sites=37;
    const auto tree=aioi::parse_newick(balanced(0,tips)+";",false);
    const auto alphabet=protein?std::string_view{"ARNDCQEGHILKMFPSTWYVX"}:std::string_view{"ACGTN"};
    std::mt19937 rng(47);
    std::string fasta;
    for(unsigned tip=0;tip<tips;++tip) {
        fasta+=">g"+std::to_string(tip)+"\n";
        for(unsigned site=0;site<sites;++site) fasta+=alphabet[rng()%alphabet.size()];
        fasta+='\n';
    }
    aioi::SubstitutionParameters params;
    if(!protein) params.frequencies={.1,.2,.3,.4};
    params.free_rate_rates={.2,.6,1.2,3.4};
    params.free_rate_weights={.1,.4,.3,.2};
    const auto type=protein?aioi::Datatype::aa:aioi::Datatype::dna;
    const auto model=aioi::parse_model(protein?"LG+R4":"GTR+R4",type);
    const auto substitution=aioi::make_substitution(model,type,params);
    aioi::SequenceLikelihood reference(aioi::parse_fasta(fasta,protein?"aa":"dna"),substitution,false);
    const auto& patterns=reference.compressed_patterns();
    expect(patterns.weights.size()==sites,"Large-tree fixture must span multiple site blocks");
    aioi::detail::SprSequenceLikelihood batch(tree,patterns,substitution,4,workers);
    aioi::SprCandidates candidates(tree,4);
    // Include both ends of the traversal to exercise different bounded cut
    // batches, with missing projections at each end of the tree.
    std::size_t checks_before=checks;
    for(unsigned i=0;candidates.next();++i) {
        if(i>=4 && i%4096!=0) continue;
        const auto move=candidates.move();
        const auto score=batch.score(move.pruned,move.target);
        expect(score.has_value(),"Large-tree midpoint batch returned no score");
        close(*score,reference.evaluate(candidates.tree()));
    }
    expect(checks>checks_before+8,"Missing later batches in the large-tree fixture");
    expect(batch.workers_used()==workers,
           "Large-tree midpoint batch did not exercise parallel placement");
}

}
int main() {try {
    check_fixed_root_workspace();
    check_sparse_projections(false,false);
    check_sparse_projections(false,true);
    check_sparse_projections(true,true);
    check_large_filtered_panels();
    check_mixed_target_bounds();
    check_zero_length_spr(false);check_zero_length_spr(true);
    check_single_dna_neutral();
    check_midpoint_scores(false);check_midpoint_scores(true);
    check_medium_lg_limits();
    check_medium_workers(false,127);
    check_medium_workers(false,247);
    check_medium_workers(false,399);
    check_medium_workers(true,399);
    check_medium_workers(false,400);
    check_medium_workers(true,400);
    check_medium_workers(false,500);
    check_medium_workers(true,500);
    check_medium_ranking(false);
    check_medium_ranking(true);
    check_sparse_spr_partials();
    check_large_local_spr(false,8);
    check_large_local_spr(false,32);
    if(aioi::detail::SprSequenceLikelihood::supports_large_local(20)) {
        check_local_lg_reuse();
        check_large_local_spr(true,8);
        check_large_local_spr(true,16);
    }
    std::mt19937 rng(2026102501);
    for(const std::string model:{"JC","GTR+G4+I","LG+G4+I"}) {
        const bool aa=model[0]=='L';const auto type=aa?aioi::Datatype::aa:aioi::Datatype::dna;
        aioi::SubstitutionParameters parameters;parameters.gamma_shape=.4;parameters.invariant_fraction=.2;
        const auto substitution=aioi::make_substitution(aioi::parse_model(model,type),type,parameters);
        for(bool cache:{false,true}) {
            auto tree=aioi::parse_newick(balanced(0,8)+";",false);
            aioi::SequenceLikelihood full(alignment(8,aa),substitution,cache),fresh(alignment(8,aa),substitution,cache);
            for(unsigned iteration=0;iteration<40;++iteration) {
                aioi::NniCandidates nni(tree);scan(nni,full,fresh,substitution);
                aioi::SprCandidates spr(tree,iteration%2?1:5);scan(spr,full,fresh,substitution);
                aioi::RootCandidates roots(tree);scan(roots,full,fresh,substitution);
                auto neighbors=aioi::nni_neighbors(tree);tree=neighbors[rng()%neighbors.size()];
                for(auto id:aioi::postorder(tree)) if(id!=tree.root) {
                    if((id+iteration)%7==0) tree.nodes[id].length.reset();
                    else tree.nodes[id].length=double((id+iteration)%11)/37.;
                }
            }
            aioi::NniCandidates first(tree),second(tree);expect(first.next()&&second.next(),"Missing interleaved proposals");
            for(unsigned i=0;i<8;++i) {
                exact(full.evaluate(first.tree()),fresh.evaluate(first.view()));
                exact(full.evaluate(second.tree()),fresh.evaluate(second.view()));
                expect(first.next()&&second.next(),"Missing interleaved continuation");
            }
            const auto expired=first.view();expect(first.next(),"Missing expiry continuation");bool rejected=false;
            try {fresh.evaluate(expired);}catch(const aioi::Error&) {rejected=true;}
            expect(rejected,"Expired sequence candidate view accepted");
            std::optional<aioi::CandidateTreeView> orphan;
            {aioi::NniCandidates temporary(tree);expect(temporary.next(),"Missing temporary candidate");orphan=temporary.view();}
            rejected=false;try {fresh.evaluate(*orphan);}catch(const aioi::Error&) {rejected=true;}
            expect(rejected,"Destroyed producer view accepted");
        }
    }
    for(const std::string name:{"GTR+R4","LG+R4"}) {
        const bool aa=name[0]=='L';const auto type=aa?aioi::Datatype::aa:aioi::Datatype::dna;
        const auto model=aioi::parse_model(name,type);
        const auto substitution=aioi::make_substitution(model,type);
        const auto data=alignment(500,aa);
        auto tree=aioi::parse_newick(balanced(0,500)+";",false);
        aioi::SequenceLikelihood full(data,substitution,false),cached(data,substitution,true,true);
        aioi::NniCandidates nni(tree);scan(nni,full,cached,substitution,32,close);
        aioi::SprCandidates spr(tree,4);scan(spr,full,cached,substitution,32,close);
        aioi::RootCandidates roots(tree);scan(roots,full,cached,substitution,32,close);
        aioi::SubstitutionParameters parameters;
        parameters.free_rate_rates={.2,.6,1.2,3.4};parameters.free_rate_weights={.1,.4,.3,.2};
        const auto fitted=aioi::make_substitution(model,type,parameters);
        full.set_substitution(fitted);cached.set_substitution(fitted);
        close(full.evaluate(tree),cached.evaluate(tree));
        const auto edge=tree.nodes[tree.root].children.front();
        for(double length:{.21,0.,.3,.1}) {
            tree.nodes[edge].length=length;
            close(full.evaluate(tree),cached.evaluate(tree));
        }
        aioi::SearchOptions controls;controls.max_evaluations=6000;controls.max_rounds=1;
        const auto fitted_tree=aioi::search_nni(tree,cached,nullptr,0,controls);
        close(full.evaluate(fitted_tree.tree),fitted_tree.score.sequence);
    }
    // The shared native root/edge path must agree bit for bit, too.
    const auto tree=aioi::parse_newick(balanced(0,1000)+";",false);
    for(const std::string model:{"JC","GTR+G4+I","LG+G4+I"}) {
        const bool aa=model[0]=='L';const auto type=aa?aioi::Datatype::aa:aioi::Datatype::dna;
        const auto substitution=aioi::make_substitution(aioi::parse_model(model,type),type);
        aioi::SequenceLikelihood full(alignment(1000,aa),substitution,true,true),fresh(alignment(1000,aa),substitution,true,true);
        aioi::NniCandidates nni(tree);scan(nni,full,fresh,substitution,64);
        aioi::SprCandidates spr(tree,5);scan(spr,full,fresh,substitution,64);
        aioi::RootCandidates roots(tree);scan(roots,full,fresh,substitution,64);
    }
    {
        aioi::SequenceLikelihood sequence(alignment(1000,false),aioi::make_substitution(aioi::parse_model("JC",aioi::Datatype::dna),aioi::Datatype::dna),true,true);
        aioi::TimingSession timing(true);aioi::NniCandidates candidates(tree);
        for(unsigned i=0;i<64;++i) {expect(candidates.next(),"Missing measured candidate");sequence.evaluate(candidates.view());}
        const auto& counts=timing.counters();
        expect(counts[static_cast<std::size_t>(aioi::TimingCounter::sequence_checked_rows)]==tree.nodes.size(),"Consecutive candidates performed full dependency scans");
        const auto rows=counts[static_cast<std::size_t>(aioi::TimingCounter::sequence_candidate_rows)];
        expect(rows>0&&rows<64*tree.nodes.size()/10,"Candidate frontier did not reduce visited dependency rows");
        expect(counts[static_cast<std::size_t>(aioi::TimingCounter::sequence_branch_rows)]==0,"Candidate rows were mislabeled as branch rows");

        const auto nni_full_before=counts[static_cast<std::size_t>(aioi::TimingCounter::sequence_checked_rows)];
        const auto nni_candidate_before=counts[static_cast<std::size_t>(aioi::TimingCounter::sequence_candidate_rows)];
        for(unsigned skipped=0;skipped<16;++skipped) expect(candidates.next(),"Missing skipped NNI proposal");
        expect(candidates.next(),"Missing NNI proposal after skipped revisions");
        sequence.evaluate(candidates.view());
        const auto nni_rows=counts[static_cast<std::size_t>(aioi::TimingCounter::sequence_candidate_rows)]-nni_candidate_before;
        expect(counts[static_cast<std::size_t>(aioi::TimingCounter::sequence_checked_rows)]==nni_full_before,
               "Same-source NNI gap performed a full native dependency scan");
        expect(nni_rows>0&&nni_rows<tree.nodes.size(),"Same-source NNI gap did not restrict native dependency rows");

        aioi::SprCandidates spr(tree,5);
        expect(spr.next(),"Missing initial SPR proposal");
        sequence.evaluate(spr.view());
        const auto full_before=counts[static_cast<std::size_t>(aioi::TimingCounter::sequence_checked_rows)];
        const auto candidate_before=counts[static_cast<std::size_t>(aioi::TimingCounter::sequence_candidate_rows)];
        for(unsigned skipped=0;skipped<16;++skipped) expect(spr.next(),"Missing skipped SPR proposal");
        expect(spr.next(),"Missing SPR proposal after skipped revisions");
        sequence.evaluate(spr.view());
        const auto candidate_rows=counts[static_cast<std::size_t>(aioi::TimingCounter::sequence_candidate_rows)]-candidate_before;
        expect(counts[static_cast<std::size_t>(aioi::TimingCounter::sequence_checked_rows)]==full_before,
               "Same-source SPR gap performed a full dependency scan");
        expect(candidate_rows>0&&candidate_rows<tree.nodes.size(),"Same-source SPR gap did not restrict dependency rows");
    }
    std::cout<<"Candidate sequence checks="<<checks<<"; full traversal bits, model/workspace resets, skipped/interleaved/expired views verified\n";
}catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 1;}}
