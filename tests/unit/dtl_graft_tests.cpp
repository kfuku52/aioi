#include "aioi/detail/cpu_budget.hpp"
#include "aioi/detail/dtl_graft.hpp"
#include "aioi/detail/spr_equivalence.hpp"
#include "aioi/likelihood.hpp"
#include "aioi/search.hpp"
#include "aioi/timing.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <iostream>
#include <limits>
#include <numeric>
#include <span>
#include <stdexcept>

namespace aioi::detail {
std::optional<double> x1_rejoin_shift(double,std::span<const double>,std::span<const double>,
                                      double,std::span<const double>,std::span<const double>,bool);
}

namespace {
void check_score(const std::optional<aioi::ReconciliationScore>& fast,
                 const aioi::ReconciliationScore& reference) {
    auto close = [](double a, double b) { return a == b || std::abs(a - b) < 1e-9; };
    if (!fast || !close(fast->log_likelihood, reference.log_likelihood) ||
        !close(fast->log_unconditional, reference.log_unconditional) ||
        !close(fast->log_ascertainment_correction, reference.log_ascertainment_correction)) {
        throw std::runtime_error("Graft score differs from full reconciliation");
    }
}

std::size_t check_neighborhood(const aioi::Tree& genes, const aioi::UndatedDtl& model,
                               const aioi::UndatedDtl& reference, std::size_t radius,double eta=0) {
    auto scorer = aioi::detail::DtlGraftLikelihood::make(model, genes, 8, radius, aioi::detail::DtlGraftLikelihood::default_workspace_bytes,eta);
    if (!scorer)
        throw std::runtime_error("Expected a compact graft workspace");
    if(eta>0 && !radius && model.extinction().size()>aioi::detail::DtlGraftLikelihood::dense_max_states) {
        const auto [scores,asc]=scorer->nni_scores();
        if(scores.size()!=genes.nodes.size()) throw std::runtime_error("Missing positive NNI scores");
        aioi::NniCandidates nni(genes);
        while(nni.next()) {
            const auto m=nni.move();
            const auto total=scores[m.child][m.which];
            check_score(aioi::ReconciliationScore{total-asc,asc,total,0},reference.evaluate(nni.view().tree(),eta));
        }
    }
    // Two lanes exercise refill within a local window on small trees.
    std::unique_ptr<aioi::detail::DtlGraftLikelihood> pair;
    if(eta>0 && radius==4) {
        pair=aioi::detail::DtlGraftLikelihood::make(model,genes,2,radius,
            aioi::detail::DtlGraftLikelihood::default_workspace_bytes,eta);
        if(!pair) throw std::runtime_error("Missing local two-lane scorer");
    }
    aioi::SprCandidates proposals(genes, radius);
    std::vector<std::pair<aioi::SprMove, aioi::ReconciliationScore>> replay;
    std::size_t checked = 0;
    while (proposals.next()) {
        const auto move = proposals.move();
        const auto full = reference.evaluate(proposals.tree(), eta);
        check_score(scorer->score(move.pruned, move.target, 100000), full);
        if(pair) check_score(pair->score(move.pruned,move.target,100000),full);
        if (checked++ % 7 == 0)
            replay.emplace_back(move, full);
    }
    // Shortlist replays can seek across cut batches. A last comparison can
    // have only enough budget for one cut even when eight workers were requested.
    for (auto it = replay.rbegin(); it != replay.rend(); ++it) {
        check_score(scorer->score(it->first.pruned, it->first.target, 1), it->second);
    }
    return checked + replay.size();
}

void check_local_windows(const aioi::Tree& genes, const aioi::UndatedDtl& model) {
    using Graft = aioi::detail::DtlGraftLikelihood;
    constexpr double eta = .35;
    constexpr auto bytes = Graft::default_workspace_bytes;
    auto batch = Graft::make(model,genes,8,4,bytes,eta);
    auto single = Graft::make(model,genes,1,4,bytes,eta);
    if (!batch || !single || !batch->nni_scores().values.empty() || Graft::make(model,genes,8,2,bytes,eta))
        throw std::runtime_error("Incorrect local X1 admission");

    // A full window holds 64 cuts. Check every target against a single
    // cut at a time, including the short final window and internal targets.
    aioi::SprCandidates cursor(genes,4);
    std::vector<std::pair<aioi::SprMove,aioi::ReconciliationScore>> replay;
    std::size_t cuts=0, placements=0;
    auto previous=genes.root;
    while (cursor.next()) {
        const auto move=cursor.move();
        if (move.pruned!=previous) {
            previous=move.pruned;
            ++cuts;
        }
        const auto fast=batch->score(move.pruned,move.target,100000);
        const auto one=single->score(move.pruned,move.target,1);
        if (!fast || !one || !std::isfinite(fast->log_likelihood) ||
            fast->log_unconditional!=one->log_unconditional || fast->log_likelihood!=one->log_likelihood ||
            fast->log_ascertainment_correction!=one->log_ascertainment_correction)
            throw std::runtime_error("Local X1 score changed across windows");
        if (placements++%277==0) {
            aioi::InsideCacheBudget uncached({0,0});
            const auto full=model.evaluate(cursor.tree(),eta);
            check_score(fast,full);
            replay.emplace_back(move,full);
        }
    }
    if (cuts<=128 || replay.size()<10) throw std::runtime_error("Missing local X1 windows");

    // Expire during a refill, after the cut count has been charged. No
    // target in the unfinished window should be published on retry.
    const auto [first,expected]=replay.front();
    {
        aioi::TimingSession timing(true);
        constexpr auto index=static_cast<std::size_t>(aioi::TimingCounter::dtl_graft_cuts);
        const auto clock=[] {
            return aioi::TimingSession::current()->counters()[index] ? 2. : 0.;
        };
        aioi::detail::CpuBudget timer({},aioi::detail::process_cpu_seconds,1.,clock);
        if (batch->score(first.pruned,first.target,100000) || !timer.expired())
            throw std::runtime_error("Expired local X1 refill returned a score");
        const auto interrupted=timing.counters()[index];
        timer.finish_search();
        check_score(batch->score(first.pruned,first.target,1),expected);
        if (timing.counters()[index]!=interrupted+1)
            throw std::runtime_error("Retry used a partially published X1 window");
    }
    // Seek backwards with both single-cut and uneven multi-lane budgets.
    constexpr std::array<std::size_t,4> budgets{1,92,460,100000};
    for (auto it=replay.rbegin();it!=replay.rend();++it) {
        const auto move=it->first;
        check_score(batch->score(move.pruned,move.target,budgets[placements++%budgets.size()]),it->second);
    }
}

void check_rejoin_enclosure() {
    using aioi::detail::x1_rejoin_shift;
    using Row=std::array<double,4>;
    const Row a{1.,.5,.25,0.},b{.25,1.,0.,.5};
    constexpr double s=-2.,t=s+8.e-11;
    auto p=a,g=b;
    p[1]*=1.+5.e-13;
    for(bool enabled:{false,true})
        if(x1_rejoin_shift(s,p,a,s+9.e-12,g,b,enabled)!=s)
            throw std::runtime_error("Strict X1 rejoin lost its original shift");

    // A single component can move more than the radius when the
    // midpoint still covers the entire interval, even at equal scales.
    p[1]=a[1]*(1.+1.5e-10);
    const auto one=x1_rejoin_shift(s,p,a,s,g,b,true);
    if(!one || std::abs(*one-(s+.5*std::log(p[1]/a[1])))>1.e-15 || x1_rejoin_shift(s,p,a,s,g,b,false))
        throw std::runtime_error("Incorrect X1 component interval");

    // The lowest ratio comes from p and the highest from g. Neither
    // row's own midpoint encloses both rows within the displacement limit.
    p[1]=a[1]*(1.-6.e-11);
    g[3]=b[3]*(1.+4.e-11);
    const auto mid=x1_rejoin_shift(s,p,a,t,g,b,true);
    const auto lo=s+std::log(p[1]/a[1]),hi=t+std::log(g[3]/b[3]);
    if(x1_rejoin_shift(s,p,a,t,g,b,false) || !mid || std::abs(*mid-std::midpoint(lo,hi))>1.e-15 ||
       x1_rejoin_shift(t,g,b,s,p,a,true)!=mid)
        throw std::runtime_error("Missing common X1 log midpoint");
    // Test the two extreme projections and mixtures of parent and
    // grandparent terms, including a target dominated by one bypass.
    for(double w:{0.,1.e-12,.25,.75,1.}) {
        const double full=std::log(w*std::exp(s)*p[1]+(1.-w)*std::exp(t)*g[3]);
        const double reused=*mid+std::log(w*a[1]+(1.-w)*b[3]);
        if(!(std::abs(full-reused)<1.e-10)) throw std::runtime_error("Unenclosed X1 projection");
    }
    // Individually small discrepancies can still span too wide a joint
    // interval. A very large scale also consumes the rounding allowance.
    g[3]=b[3]*(1.+8.e-11);
    if(x1_rejoin_shift(s,p,a,t,g,b,true) || x1_rejoin_shift(s,a,a,s+3.e-10,b,b,true) ||
       x1_rejoin_shift(0.,a,a,2.e-10,b,b,true) || x1_rejoin_shift(s,p,a,t,Row{},Row{},true) ||
       x1_rejoin_shift(1.e6,p,a,1.e6,b,b,true))
        throw std::runtime_error("Wide or poorly resolved X1 rejoin");
    const auto inf=std::numeric_limits<double>::infinity();
    if(x1_rejoin_shift(inf,a,a,t,b,b,true) || x1_rejoin_shift(s,a,a,inf,b,b,true))
        throw std::runtime_error("Nonfinite X1 shift admitted");
    for(double bad:{0.,-1.,inf,std::numeric_limits<double>::quiet_NaN(),std::numeric_limits<double>::denorm_min()}) {
        auto invalid=b;
        invalid[3]=bad;
        if(x1_rejoin_shift(s,p,a,t,invalid,b,true) || x1_rejoin_shift(t,b,invalid,s,p,a,true) ||
           (bad!=0. && x1_rejoin_shift(s,p,a,t,invalid,invalid,true)))
            throw std::runtime_error("Invalid X1 support or component admitted");
    }
}

void check_rejoins(const aioi::Tree& species,const aioi::QualityResult& quality,const aioi::Tree& genes) {
    using Graft=aioi::detail::DtlGraftLikelihood;
    using Counter=aioi::TimingCounter;
    // One half follows the species tree. The other contains reversed
    // copies, including mirrors inside the cut-equivalence window.
    std::map<std::string,std::string> mapping;
    for(unsigned i=0;i<512;++i) {
        auto id=i;
        if(i>=256) {
            id=i%128<64?i%64:63-i%64;
            if(id>=8 && id<16) id=15-id;
        }
        mapping.emplace("s"+std::to_string(i),"s"+std::to_string(id));
    }
    aioi::UndatedDtl model(species,quality,mapping,{.14,.13,.16});
    const auto order=aioi::postorder(genes);
    // A leaf, two cherries with different outside contexts, a large
    // interior cut and two mirrored cuts. Replay out of postorder.
    const std::array cuts{order[0],order[257],order[2],order[254],order[511],order[511+26]};
    std::array<std::vector<aioi::SprMove>,cuts.size()> moves;
    aioi::SprCandidates cursor(genes);
    while(cursor.next_deferred()) {
        const auto move=cursor.move();
        const auto it=std::find(cuts.begin(),cuts.end(),move.pruned);
        if(it!=cuts.end()) moves[it-cuts.begin()].push_back(move);
    }
    for(const auto& group:moves) if(group.size()<750) throw std::runtime_error("Incomplete X1 cut fixture");
    const auto wide=cursor.unrestricted_size().value();
    const auto first=moves[0].front();
    const auto count=[](Counter c){return aioi::TimingSession::current()->counters()[static_cast<std::size_t>(c)];};
    for(double eta:{.02,.2,.95,1.}) {
        // Two ordinary lanes fit in 40 MiB. The three reference rows
        // per node do not. Both paths must keep the same candidate set.
        auto old=Graft::make(model,genes,2,0,40u<<20,eta);
        auto fast=Graft::make(model,genes,2,0,Graft::default_workspace_bytes,eta);
        if(!old || !fast) throw std::runtime_error("Lost an eligible factored scorer");
        aioi::TimingSession timing(true);
        if(eta==.2 && fast->nni_scores().values!=old->nni_scores().values)
            throw std::runtime_error("Changed NNI table before X1 scan");
        const auto reference=old->score(first.pruned,first.target,wide);
        if(!reference || !std::isfinite(reference->log_likelihood) || count(Counter::dtl_graft_reference_rows))
            throw std::runtime_error("X1 optional workspace exceeded its allowance");
        const auto brief=moves[2].back();
        const auto brief_score=old->score(brief.pruned,brief.target,1).value();
        check_score(fast->score(brief.pruned,brief.target,1),brief_score);
        if(count(Counter::dtl_graft_reference_rows)) throw std::runtime_error("Speculative short-scan setup");
        if(eta==.02) {
            // Stop during the reference traversal, then retry on the
            // same object. No partial cache or cut may have been published.
            static unsigned polls;
            polls=0;
            aioi::detail::CpuBudget clock(1.,[]{return ++polls>5?2.:0.;});
            if(fast->score(first.pruned,first.target,wide) || !clock.expired() ||
               count(Counter::dtl_graft_reference_rows))
                throw std::runtime_error("Interrupted X1 setup published results");
        }
        check_score(fast->score(brief.pruned,brief.target,1),brief_score);
        check_score(fast->score(first.pruned,first.target,wide),*reference);
        const auto active=eta<.95;
        if(count(Counter::dtl_graft_reference_rows)!=(active?genes.nodes.size()-1:0) ||
           (active && (!count(Counter::dtl_graft_rejoins) || !count(Counter::dtl_graft_reused_targets))))
            throw std::runtime_error("Wrong X1 rejoin dispatch");
        unsigned direct=0;
        for(std::size_t j=0;j<moves.size();++j) {
            const auto before=count(Counter::dtl_graft_reused_targets);
            // Seek backwards within each cut. A one-placement budget now
            // isolates the interior cut from the neighboring leaf lanes.
            for(auto it=moves[j].rbegin();it!=moves[j].rend();++it) {
                const auto expected=old->score(it->pruned,it->target,1);
                if(!expected || !std::isfinite(expected->log_likelihood))
                    throw std::runtime_error("Missing ordinary X1 target");
                const auto value=fast->score(it->pruned,it->target,1);
                check_score(value,*expected);
                if(j<2 && (it->target==order[511] || it->target==order[513])) {
                    auto candidate=genes;
                    aioi::apply_spr(candidate,*it);
                    check_score(value,model.evaluate(candidate,eta));
                    ++direct;
                }
            }
            if(active && j==1) {
                const auto reused=count(Counter::dtl_graft_reused_targets)-before;
                if(!reused || reused>=moves[j].size()) throw std::runtime_error("Missing mixed X1 traversal");
            }
        }
        if(direct!=4) throw std::runtime_error("Incomplete direct X1 coverage");
        check_score(fast->score(first.pruned,first.target,1),*reference);
        if(count(Counter::dtl_graft_reference_rows)!=(active?genes.nodes.size()-1:0))
            throw std::runtime_error("Repeated X1 reference setup");
    }
    for(unsigned radius:{0,4}) {
        const double eta=radius?.2:0.;
        auto scorer=Graft::make(model,genes,2,radius,Graft::default_workspace_bytes,eta);
        aioi::SprCandidates local(genes,radius);
        if(!scorer || !local.next_deferred()) throw std::runtime_error("Missing graft control");
        const auto move=local.move();
        aioi::TimingSession timing(true);
        check_score(scorer->score(move.pruned,move.target,wide),model.evaluate(local.view(),eta));
        if(count(Counter::dtl_graft_reference_rows)) throw std::runtime_error("Unexpected X1 reference setup");
    }
    // The reference pass succeeds here, but a tiny target dot makes
    // the reassociated terms unsafe. Retry the entire cut unchanged.
    {
        aioi::UndatedDtl tiny(species,quality,mapping,{.02,1.e-108,0.});
        auto old=Graft::make(tiny,genes,2,0,40u<<20,.2);
        auto fast=Graft::make(tiny,genes,2,0,Graft::default_workspace_bytes,.2);
        if(!old || !fast) throw std::runtime_error("Missing tiny-transfer scorer");
        aioi::TimingSession timing(true);
        for(auto j:{0,1}) for(auto m:moves[j]) {
            const auto a=old->score(m.pruned,m.target,wide);
            const auto b=fast->score(m.pruned,m.target,wide);
            if(!a || !b || !std::isfinite(a->log_likelihood) || a->log_likelihood!=b->log_likelihood)
                throw std::runtime_error("Tiny X1 projection changed an ordinary score");
        }
        if(!count(Counter::dtl_graft_reference_rows) || count(Counter::dtl_graft_reused_targets))
            throw std::runtime_error("Unsafe tiny X1 projection");
    }
    // Degenerate rows must not yield a speculative finite score. The
    // cursor relies on the nonfinite signal to run full reconciliation.
    for(double detection:{0.,1.e-310}) {
        auto q=quality;
        q.species["s0"].detection=detection;
        aioi::UndatedDtl sparse(species,q,mapping,{.14,.13,.16});
        auto scorer=Graft::make(sparse,genes,2,0,Graft::default_workspace_bytes,.2);
        if(!scorer) throw std::runtime_error("Missing sparse X1 workspace");
        aioi::TimingSession timing(true);
        for(auto m:{first,moves[1].back()}) {
            const auto score=scorer->score(m.pruned,m.target,wide);
            if(!score || score->log_likelihood!=-std::numeric_limits<double>::infinity() ||
               count(Counter::dtl_graft_reference_rows))
                throw std::runtime_error("Unsafe X1 target reuse");
        }
    }
}

void check_workspace_widths(const aioi::Tree& genes) {
    auto species_subtree = [](auto&& self, unsigned first, unsigned last) -> std::string {
        if (last-first == 1) return "s" + std::to_string(first);
        const auto middle = first+(last-first)/2;
        return "(" + self(self,first,middle) + "," + self(self,middle,last) + ")";
    };
    using Graft = aioi::detail::DtlGraftLikelihood;
    for (unsigned tips : {32, 33, 128, 129, 256, 257, 500, 1000}) {
        const auto species = aioi::parse_newick(species_subtree(species_subtree,0,tips)+";",true);
        aioi::QualityResult quality;
        for (const auto& label : species.leaf_labels()) quality.species[label].detection = .9;
        std::map<std::string,std::string> mapping;
        const auto leaves = genes.leaf_labels();
        for (unsigned i = 0; i < leaves.size(); ++i) {
            mapping.emplace(leaves[i],"s"+std::to_string(i*tips/leaves.size()));
        }
        aioi::UndatedDtl model(species,quality,mapping,{.1,.1,.2});
        const auto minimum = Graft::minimum_placements(model,genes.nodes.size());
        auto scorer = Graft::make(model,genes,1,4);
        if (Graft::make(model,genes,1,4,1024))
            throw std::runtime_error("Graft workspace exceeded its memory allowance");
        if (minimum != (tips == 32 ? 0 : 2048) || !scorer)
            throw std::runtime_error("Eligible graft workspace or threshold missing");
        aioi::SprCandidates proposals(genes,4);
        while (proposals.next()) {
            const auto move = proposals.move();
            check_score(scorer->score(move.pruned,move.target,1),model.evaluate(proposals.view(),0));
        }
        if (Graft::make(model,genes,4,0,1024,.25) || Graft::make(model,genes,4,4,1024,.25) ||
            (tips<=256 && Graft::make(model,genes,4,4,Graft::default_workspace_bytes,.25)))
            throw std::runtime_error("X1 graft workspace bypassed its limits");
        // Both dense and factored cut workspaces must reproduce the
        // direct tree solver, including rotations through a zero weight.
        check_neighborhood(genes,model,model,0,.25);
        if(tips>256) check_neighborhood(genes,model,model,4,.25);
        if(tips==257) {
            check_rejoins(species,quality,aioi::parse_newick(species_subtree(species_subtree,0,512)+";",false));
            check_neighborhood(genes,model,model,0,1.);
            // Repeated sister cuts, targets and new sister leaves formed
            // by suppressing a cut parent. Revisit prior blocks in reverse.
            for(const auto* label:{"b","c","d","e","f","j"}) mapping[label]=mapping.at("a");
            aioi::UndatedDtl twins(species,quality,mapping,{.14,.13,.16},"crown");
            check_neighborhood(genes,twins,twins,0,.35);
            check_neighborhood(genes,twins,twins,0,1.);
            // The same terminal row can appear at multiple depths. Its
            // parent and grandparent contributions are target-specific.
            const auto ladder=aioi::parse_newick("(a,(g,(b,(h,(c,(i,(d,(j,(e,f)))))))));",false);
            check_neighborhood(ladder,twins,twins,0,.35);
            // A cut near a tip can put the parent just beyond the
            // radius. Cover both terminal internal edges and rotations
            // across that boundary, including an almost absent direct term.
            check_neighborhood(ladder,twins,twins,4,.999999);
            check_neighborhood(ladder,twins,twins,4,.35);
            check_neighborhood(ladder,twins,twins,4,1.);
            // With complete detection and no duplication or loss, leaves
            // from one species cannot produce a finite placement.
            auto complete=quality;
            for(auto& entry:complete.species) entry.second.detection=1.;
            auto copies=mapping;
            for(auto& entry:copies) entry.second="s0";
            aioi::UndatedDtl zero(species,complete,copies,{0.,.1,0.});
            if (std::isfinite(zero.evaluate(ladder,1.).log_likelihood))
                throw std::runtime_error("Expected impossible local X1 scores");
            check_neighborhood(ladder,zero,zero,4,1.);
            // The two halves match after species mapping and child reversal.
            // The target IDs inside the residual tree must be permuted too.
            const auto mirror=aioi::parse_newick("((((a,b),(c,d)),((e,f),(g,h))),(i,j));",false);
            auto same=mapping;
            for(const auto* label:{"a","c","f","h"}) same[label]="s1";
            for(const auto* label:{"b","d","e","g"}) same[label]="s80";
            aioi::UndatedDtl repeated(species,quality,same,{.14,.13,.16},"crown");
            check_neighborhood(mirror,repeated,repeated,4,.35);
            check_neighborhood(mirror,repeated,repeated,4,1.);
            check_neighborhood(mirror,repeated,repeated,0,.35);
            check_neighborhood(mirror,repeated,repeated,0,1.);
            // For asymmetric sister subtrees the corresponding child
            // may be either a leaf or an internal edge after reversal.
            const auto asymmetric=aioi::parse_newick("(((a,(b,c)),((d,e),f)),(g,(h,(i,j))));",false);
            auto permuted=same;
            permuted["c"]=permuted["d"]="s20";
            permuted["e"]=permuted["b"]="s80";
            permuted["a"]=permuted["f"]="s1";
            aioi::UndatedDtl reversed(species,quality,permuted,{.19,.08,.21});
            check_neighborhood(asymmetric,reversed,reversed,0,.41);
            check_neighborhood(asymmetric,reversed,reversed,0,1.);
            // Exercise both sides of a parallel subtree boundary. Compare
            // every entry to one worker and sample full direct evaluations.
            std::map<std::string,std::string> direct;
            for(const auto& label:species.leaf_labels()) direct.emplace(label,label);
            aioi::UndatedDtl parallel(species,quality,direct,{.1,.1,.2});
            check_local_windows(species,parallel);
            const auto all=Graft::make(parallel,species,8,0,Graft::default_workspace_bytes,.35);
            const auto one=Graft::make(parallel,species,1,0,Graft::default_workspace_bytes,.35);
            if(!all || !one) throw std::runtime_error("Missing factored NNI workspace");
            {
                aioi::detail::CpuBudget clock({},aioi::detail::process_cpu_seconds,5.,
                    []{static double tick=0.;return ++tick;});
                if(!all->nni_scores().values.empty() || !clock.expired())
                    throw std::runtime_error("Interrupted X1 NNI table published scores");
            }
            const auto table=all->nni_scores();
            if(table.values.size()!=species.nodes.size() || table.values!=one->nni_scores().values)
                throw std::runtime_error("Parallel positive-eta NNI table mismatch");
            aioi::NniCandidates rotations(species);
            std::size_t index=0;
            while(rotations.next()) {
                if(index++%41) continue;
                const auto move=rotations.move();
                const auto v=table.values[move.child][move.which];
                check_score(aioi::ReconciliationScore{v-table.ascertainment,table.ascertainment,v,0},
                            parallel.evaluate(rotations.view().tree(),.35));
            }
            aioi::detail::CutEquivalence group;
            std::vector<aioi::NodeId> labels(mirror.nodes.size());
            const auto order=aioi::postorder(mirror);
            for(auto id:order) if(mirror.nodes[id].leaf())
                labels[id]=std::stoul(same.at(mirror.nodes[id].label).substr(1));
            group.prepare(mirror,order,labels,species.nodes.size());
            const auto& halves=mirror.nodes[mirror.nodes[mirror.root].children[0]].children;
            if(group.representative(halves[1])!=halves[0] ||
               group.target(halves[1],halves[0])!=halves[1])
                throw std::runtime_error("Missing equivalent SPR cut or mapped target");
        }
        if (tips > 256 && Graft::minimum_placements(model,1893)!=3786)
            throw std::runtime_error("Factored graft threshold did not account for gene tree size");
        if(tips==256) {
            auto complete=quality;
            for(auto& entry:complete.species) entry.second.detection=1.;
            auto clades=mapping;
            for(const auto& label:leaves) clades[label]="s0";
            for(const auto* label:{"d","e","f"}) clades[label]="s1";
            for(const auto* label:{"g","h"}) clades[label]="s2";
            for(const auto* label:{"i","j"}) clades[label]="s3";
            aioi::UndatedDtl pure(species,complete,clades,{.25,0.,0.});
            for(double eta:{0.,.2,1.}) {
                aioi::detail::LosslessSprScore quick(pure,eta);
                std::size_t possible=0,impossible=0;
                for(unsigned pass=0;pass<2;++pass) {
                    aioi::SprCandidates cursor(genes);
                    std::size_t n=0;
                    while(cursor.next_deferred()) {
                        const auto candidate=cursor.view();
                        if(pass && n++%5==0) continue;
                        const auto expected=pure.evaluate(candidate.tree(),eta);
                        check_score(quick.score(candidate),expected);
                        check_score(quick.score(candidate),expected);
                        if(std::isfinite(expected.log_likelihood)) ++possible;
                        else ++impossible;
                    }
                }
                // The ranker may skip several disjoint placements before
                // it next requests a tree for an overlapping pair.
                aioi::SprCandidates sparse(genes);
                std::size_t checked=0;
                while(sparse.next_deferred()) {
                    const auto v=sparse.view();
                    check_score(quick.score(v),pure.evaluate(v.tree(),eta));
                    ++checked;
                    if(sparse.skip_deferred(7)!=7) break;
                }
                if(checked<2) throw std::runtime_error("Missing deferred SPR score checks");
                // Reuse the scorer across cursors. Check both the incremental
                // postorder and a fresh pass after skipping rotations.
                for(unsigned step:{1u,3u}) {
                    aioi::NniCandidates rotations(genes);
                    unsigned seen=0;
                    while(rotations.next()) {
                        if(seen++%step) continue;
                        const auto view=rotations.view();
                        const auto expected=pure.evaluate(view.tree(),eta);
                        check_score(quick.score(view),expected);
                        check_score(quick.score(view),expected);
                    }
                    if(seen<=step) throw std::runtime_error("Missing lossless NNI proposals");
                }
                if(!impossible || (eta<1. && !possible))
                    throw std::runtime_error("Incomplete scalar SPR test");
            }
            // The interior support test must include histories that exist
            // only through a rotation, and survive skipped cursor revisions.
            aioi::UndatedDtl loss(species,complete,clades,{.25,0.,.01});
            aioi::UndatedDtl hidden(species,quality,clades,{.25,0.,0.});
            aioi::UndatedDtl near(species,complete,clades,{.25,1e-12,0.});
            if(!pure.supports_zero_transfer_root_workers() || !loss.supports_zero_transfer_root_workers() ||
               near.supports_zero_transfer_root_workers() || pure.supports_positive_nni_workers())
                throw std::runtime_error("Wrong zero-transfer root dispatch");
            aioi::detail::LosslessSprScore support(pure,.5);
            for(unsigned pass=0;pass<2;++pass) {
                aioi::RootCandidates roots(genes);
                unsigned n=0,kept=0,rejected=0;
                while(roots.next()) {
                    if(pass && ++n%3==0) continue;
                    const auto v=roots.view();
                    const auto possible=support.has_support(v);
                    if(!possible) throw std::runtime_error("Missing root support");
                    *possible ? ++kept : ++rejected;
                    check_score(support.score(v),pure.evaluate(v.tree(),.5));
                    for(double eta:{0.,.0001,.2,.5,.9,1.}) {
                        const auto finite=std::isfinite(pure.evaluate(v.tree(),eta).log_likelihood);
                        if((finite && !*possible) || (eta>0. && eta<1. && finite!=*possible))
                            throw std::runtime_error("Invalid lossless root exclusion");
                    }
                    for(const auto* other:{&loss,&hidden,&near})
                        if(aioi::detail::LosslessSprScore(*other,.5).has_support(v))
                            throw std::runtime_error("Unsafe root support shortcut");
                }
                if(!pass && (!kept || !rejected)) throw std::runtime_error("Root support coverage incomplete");
            }
            for(auto& entry:clades) entry.second="s0";
            aioi::UndatedDtl single(species,complete,clades,{.25,0.,0.});
            aioi::detail::LosslessSprScore always_rearrange(single,1.);
            aioi::SprCandidates all(genes);
            while(all.next_deferred()) {
                const auto expected=single.evaluate(all.view().tree(),1.);
                if(!std::isfinite(expected.log_likelihood))
                    throw std::runtime_error("Missing all-duplication likelihood");
                check_score(always_rearrange.score(all.view()),expected);
            }
            aioi::SprCandidates cursor(genes);
            if(!cursor.next() || aioi::detail::LosslessSprScore(model,.2).score(cursor.view()))
                throw std::runtime_error("Lossless scorer admitted a transferring model");
        }
        if (tips == 33) {
            aioi::UndatedDtl dl(species,quality,mapping,{.1,0,.2});
            if (Graft::minimum_placements(dl,genes.nodes.size()) || Graft::make(dl,genes,1,4))
                throw std::runtime_error("Large triangular DL workspace admitted");
        }
    }
}
}

int main() try {
    check_rejoin_enclosure();
    const auto species = aioi::parse_newick("((A,B),(C,(D,E)));", true);
    const auto genes = aioi::parse_newick("((((a,b),c),(d,(e,f))),((g,h),(i,j)));", false);
    check_workspace_widths(genes);
    const std::map<std::string, std::string> mapping{{"a", "A"}, {"b", "B"}, {"c", "C"}, {"d", "C"},
                                                     {"e", "D"}, {"f", "E"}, {"g", "B"}, {"h", "D"},
                                                     {"i", "E"}, {"j", "B"}};
    aioi::QualityResult quality;
    double rho = .2;
    for (const auto& label : species.leaf_labels()) {
        quality.species[label].detection = rho;
        rho += .14;
    }
    const std::array<aioi::DtlParameters, 3> rate_sets{{{.08, .12, .15}, {.01, 0, .1}, {.03, 1e-7, .55}}};
    std::size_t checked = 0;
    for (const auto rates : rate_sets) {
        for (const std::string origin : {"crown", "uniform"}) {
            for (bool condition : {false, true}) {
                aioi::UndatedDtl model(species, quality, mapping, rates, origin, condition);
                aioi::UndatedDtl reference(species, quality, mapping, rates, origin, condition, false, false);
                for (std::size_t radius : {0, 2, 4}) {
                    checked += check_neighborhood(genes, model, reference, radius);
                    if (!radius) for(double eta:{.01,.2,.5,.99,1.})
                        checked+=check_neighborhood(genes,model,reference,radius,eta);
                }
            }
        }
    }
    if (checked < 4000)
        throw std::runtime_error("Too few graft comparisons");
    std::cout << checked << " rooted likelihood comparisons\n";
    return 0;
} catch (const std::exception& error) {
    std::cerr << error.what() << '\n';
    return 1;
}
