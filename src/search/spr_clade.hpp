#pragma once

#include "aioi/detail/clade_rec_bound.hpp"
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/detail/empirical_aa.hpp"
#include "aioi/detail/spr_likelihood.hpp"
#include "aioi/search.hpp"

namespace aioi::detail {

// Frozen at panel entry. Each full heap's weakest score can only rise.
struct SprClade {
    double incumbent,prior;
    std::optional<std::array<double,3>> ranks{}; // joint, sequence, reconciliation

    // Additional restrictions after admission to the unrestricted R4 boundary
    // scorer. High rates require the actual scoring workspace. Callers
    // without it (including standalone hierarchy) keep the old domain.
    static bool supported(const Tree& tree,const Substitution& model,std::size_t remaining,
                          SprSequenceLikelihood* batch=nullptr) {
        if(remaining<150'000 || tree.nodes.size()<2*8192-1 || tree.unrooted ||
           (model.states!=4 && (model.states!=20 ||
            !std::ranges::equal(model.empirical_exchangeabilities,lg_exchangeabilities))) ||
           !model.free_rate || model.rates.size()!=4 || model.weights.size()!=4 ||
           std::fegetround()!=FE_TONEAREST) return false;
        // The bound's roundoff allowance assumes gradual underflow.
        volatile double tiny=std::numeric_limits<double>::denorm_min();
        if(!(tiny+tiny>tiny)) return false;
        const auto probability=[](double p){return p>=1.e-5 && p<=1.;};
        if(!std::ranges::all_of(model.weights,probability) ||
           !std::ranges::all_of(model.frequencies,probability) ||
           !std::ranges::all_of(model.rates,[](double r){return r>=1.e-4 && std::isfinite(r);}) ||
           !std::ranges::all_of(model.q,[](double q){return std::abs(q)>=1.e-8 && std::abs(q)<=100.;}))
            return false;
        const auto [slowest,fastest]=std::ranges::minmax(model.rates);
        const bool high=fastest>100.;
        if(high && (!batch || model.states!=4 || tree.nodes.size()>2*10'000-1)) return false;
        for(NodeId id=0;id<tree.nodes.size();++id) {
            const auto& node=tree.nodes[id];
            if(!node.parent) continue;
            const double length=node.length.value_or(.1);
            if(length==0.) {
                if(high) return false;
                // Only isolated identities below the root. A zero chain or
                // two zero sisters can constrain several observations.
                const auto& parent=tree.nodes[*node.parent];
                if(!parent.parent || parent.length==0.) return false;
                for(auto child:parent.children)
                    if(child!=id && tree.nodes[child].length==0.) return false;
                continue;
            }
            if(!(length<=10. && .5*length*slowest>=1.e-10)) return false;
        }
        return !high || batch->enable_high_rate_guard(tree,model);
    }

    // Protect every edge incident to either endpoint. In particular this
    // covers the cut stem, both edges fused by suppression and the target
    // before bisection. All screened moves leave every identity intact.
    static std::vector<unsigned char> protected_edges(const Tree& tree) {
        std::vector<unsigned char> mask;
        for(NodeId id=0;id<tree.nodes.size();++id) {
            const auto& node=tree.nodes[id];
            if(!node.parent || node.length!=0.) continue;
            if(mask.empty()) mask.resize(tree.nodes.size());
            for(auto end:{id,*node.parent}) {
                mask[end]=1;
                for(auto child:tree.nodes[end].children) mask[child]=1;
            }
        }
        return mask;
    }

    // An open floor requests the ordinary score. In addition to the padding,
    // check the rounded comparisons in the order used by update_objective().
    double floor(double upper) const {
        constexpr double band=1.e-6,margin=1.e-5;
        if(!std::isfinite(incumbent) || !std::isfinite(prior) || !std::isfinite(upper)) return -INFINITY;
        double joint=incumbent;
        if(ranks) {
            for(double x:*ranks) if(!std::isfinite(x)) return -INFINITY;
            if(!(upper<(*ranks)[2]-band)) return -INFINITY;
            joint=std::min(joint,(*ranks)[0]);
        }
        const double residual=joint-prior-upper;
        if(!std::isfinite(residual)) return -INFINITY;
        const double threshold=(ranks?std::min((*ranks)[1],residual):residual)-margin;
        const double ceiling=threshold+upper+prior;
        if(!std::isfinite(ceiling) || !(ceiling<joint-band) ||
           (ranks && !(threshold<(*ranks)[1]-band))) return -INFINITY;
        return threshold;
    }

    // Walk backwards over complete source postorder intervals. A missing
    // edge or changed cut can still leave smaller subclades (including tips).
    bool floors(CladeRecBound& bound,std::span<const SprMove> moves,std::vector<double>& out,
                std::span<const unsigned char> mask={},bool lg_stems=false) const {
        out.assign(moves.size(),-INFINITY);
        for(std::size_t end=moves.size();end;) {
            if(CpuBudget::expired()) return false;
            const auto [cut,v]=moves[end-1];
            const auto group=bound.subtree(v);
            const auto n=group.size();
            // A missing or oversized clade can still have a legal stem.
            // Certify only that placement, never any of its descendants.
            const auto stem=[&] {
                if(lg_stems && (mask.empty() || (!mask[cut] && !mask[v])))
                    out[end-1]=floor(bound.stem_upper(cut,v));
                --end;
            };
            if(!n || n>64 || n>end) {stem();continue;}
            const auto begin=end-n;
            bool complete=true;
            for(std::size_t i=0;i<n;++i) {
                const auto m=moves[begin+i];
                if(m.pruned!=cut || m.target!=group[i] || !bound.eligible(cut,m.target) ||
                   (!mask.empty() && (mask[cut] || mask[m.target]))) {
                    complete=false;
                    break;
                }
            }
            if(!complete) {stem();continue;}
            // Absolute conditioned R, already including the copy correction.
            std::fill_n(out.data()+begin,n,floor(bound.upper(cut,v)));
            end=begin;
        }
        return true;
    }

    // Exploration counts the NNI prefix. Stored branch fits are indexed
    // within SPR and must be evaluated in place, even inside a dropped run.
    static void protect(std::span<double> out,std::size_t ordinal,std::size_t prefix,
                        std::span<const std::size_t> exploratory,auto fitted,auto last) {
        const auto start=prefix+ordinal;
        for(auto id:exploratory)
            if(id>=start && id-start<out.size()) out[id-start]=-INFINITY;
        for(;fitted!=last && fitted->first-ordinal<out.size();++fitted)
            out[fitted->first-ordinal]=-INFINITY;
    }

    // With no destination this advances the canonical cursor and charges
    // generation. Only the private lookahead collects source intervals.
    static std::size_t advance(SprCandidates&,const CladeRecBound&,std::size_t,
                               std::vector<SprIntervals::Range>* =nullptr);

    bool intervals(SprCandidates& ahead,CladeRecBound& bound,NodeId root,std::size_t limit,
                   SprIntervals& out,std::vector<std::size_t> required) const {
        out={};
        std::vector<SprIntervals::Range> runs;
        if(advance(ahead,bound,limit,&runs)!=limit) return false;
        std::ranges::sort(required);
        const auto order=bound.subtree(root);
        for(auto run:runs) {
            auto end=run.last;
            const auto start=out.runs.size();
            auto emit=[&](std::size_t first,std::size_t last,double f) {
                out.runs.push_back({run.cut,first,last,run.offset+first-run.first,f});
            };
            // A complete eligible subtree cannot contain a cut ancestor,
            // its sibling or an adjacent NNI edge. No endpoint walk needed.
            std::size_t queries=0,gained=0;
            auto visit=[&](auto&& self,std::size_t last,unsigned depth)->void {
                const auto v=order[last-1];
                const auto n=bound.subtree(v).size(),first=last-n;
                const auto upper=bound.upper(run.cut,v);
                const auto f=floor(upper);
                if(depth) {
                    ++queries;
                    if(std::isfinite(f)) gained+=n;
                }
                if(ranks && !std::isfinite(f) && std::isfinite(upper) && n>=7 &&
                   depth<4 && (queries<16 || gained>=2*queries)) {
                    const auto mid=last-1-bound.subtree(order[last-2]).size();
                    emit(last-1,last,f);
                    self(self,last-1,depth+1);
                    self(self,mid,depth+1);
                } else emit(first,last,f);
            };
            while(end>run.first) {
                if(CpuBudget::expired()) return false;
                const auto v=order[end-1];
                const auto n=bound.subtree(v).size();
                const auto offset=run.offset+end-run.first;
                const auto it=std::lower_bound(required.begin(),required.end(),offset);
                if(n>1023 || n>end-run.first || !bound.eligible(run.cut,v) ||
                   (it!=required.begin() && it[-1]>=offset-n)) {
                    emit(end-1,end,-INFINITY);
                    --end;
                } else if(n>64 && ranks) {
                    // Try a broad ceiling once. When sequence is binding,
                    // no tighter reconciliation bound can raise this floor.
                    const auto u=bound.upper(run.cut,v);
                    const auto f=floor(u);
                    if(std::isfinite(f) && std::min(incumbent,(*ranks)[0])-prior-u>=(*ranks)[1]) {
                        emit(end-n,end,f);
                        end-=n;
                    } else {
                        const auto first=end-n;
                        emit(end-1,end,f);
                        --end;
                        while(end>first) {
                            if(CpuBudget::expired()) return false;
                            const auto m=bound.subtree(order[end-1]).size();
                            if(m>64) {emit(end-1,end,f);--end;}
                            else {visit(visit,end,0);end-=m;}
                        }
                    }
                } else {
                    visit(visit,end,0);
                    end-=n;
                }
            }
            std::reverse(out.runs.begin()+static_cast<std::ptrdiff_t>(start),out.runs.end());
        }
        out.size=limit;
        return true;
    }

    // Speculation must not charge proposals. Only the canonical cursor counts.
    static bool append(SprCandidates& ahead,std::vector<SprMove>& panel,std::size_t limit) {
        panel.reserve(limit);
        while(panel.size()<limit) {
            if(CpuBudget::expired()) return false;
            const auto n=std::min<std::size_t>(1024,limit-panel.size());
            if(ahead.take_deferred(n,{},&panel,false)!=n)
                throw Error(ExitCode::numerical,"Incomplete clade SPR panel");
        }
        return true;
    }
};
} // namespace aioi::detail
