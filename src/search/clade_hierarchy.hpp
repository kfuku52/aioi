#pragma once

#include "aioi/detail/clade_rec_bound.hpp"
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/search.hpp"

namespace aioi::detail {

struct CladeHierarchy {
    std::size_t probes=0, opened=0, stopped=0, broad=0, capped=0;

    // The caller owns admission, the frozen SprClade snapshot, protection
    // and canonical readout. The observer is only for the standalone audit.
    template<class Screen, class Observe>
    bool floors(const Screen& screen, CladeRecBound& bound, std::span<const SprMove> moves,
                std::vector<double>& out, Observe observe, bool fixed=false) {
        out.assign(moves.size(),-INFINITY);
        std::optional<NodeId> active;
        std::size_t queries=0, gained=0;
        std::size_t next_outer=moves.size();
        const bool adaptive=screen.ranks && !fixed;
        for(std::size_t end=moves.size();end;) {
            if(CpuBudget::expired()) return false;
            const auto [cut,v]=moves[end-1];
            const auto group=bound.subtree(v);
            const auto n=group.size();
            const auto limit=adaptive && end<=next_outer ? 255u : 64u;
            if(!n || n>limit || n>end) {--end;continue;}
            const auto begin=end-n;
            bool complete=true;
            for(std::size_t i=0;i<n;++i) {
                const auto m=moves[begin+i];
                if(m.pruned!=cut || m.target!=group[i] || !bound.eligible(cut,m.target)) {
                    complete=false;
                    break;
                }
            }
            if(!complete) {--end;continue;}
            if(active!=cut) {
                active=cut;
                queries=gained=0;
            }
            // Try one disjoint larger interval per region. If S binds,
            // no child can raise the floor. Otherwise keep this floor and
            // revisit the interior at the ordinary 64-edge granularity.
            if(n>64) {
                ++broad;
                const auto upper=bound.upper(cut,v);
                const auto floor=screen.floor(upper);
                observe(begin,end,upper);
                const auto& ranks=*screen.ranks;
                std::fill_n(out.data()+begin,n,floor);
                if(std::isfinite(floor) && std::min(screen.incumbent,ranks[0])-screen.prior-upper>=ranks[1]) {
                    capped+=n;
                    end=begin;
                } else {
                    --end;
                    next_outer=begin;
                }
                continue;
            }
            // Only descend into an open ranked interval. Every child is
            // already validated by the complete parent. Its own stem is
            // included, but the parent's stem never inherits a child bound.
            const auto visit=[&](auto&& self, std::size_t first, std::size_t last,
                                 unsigned depth)->bool {
                if(depth) {
                    // Charge each extra ascent against the number of
                    // positions it made filterable on this cut.
                    if(queries>=16 && gained<2*queries) {++stopped;return true;}
                    if(CpuBudget::expired()) return false;
                    ++queries;
                    ++probes;
                }
                const auto upper=bound.upper(cut,moves[last-1].target);
                const auto floor=screen.floor(upper);
                observe(first,last,upper);
                if(std::isfinite(floor)) {
                    // A finite larger interval may already cover this one.
                    for(auto i=first;i<last;++i) out[i]=std::max(out[i],floor);
                    if(depth) {
                        gained+=last-first;
                        opened+=last-first;
                    }
                } else if(adaptive && std::isfinite(upper) && depth<4 && last-first>=7) {
                    // Binary postorder is [left][right][stem].
                    const auto mid=last-1-bound.subtree(moves[last-2].target).size();
                    return self(self,first,mid,depth+1) && self(self,mid,last-1,depth+1);
                }
                return true;
            };
            if(!visit(visit,begin,end,0)) return false;
            end=begin;
        }
        return true;
    }

    bool floors(const auto& screen, CladeRecBound& bound, std::span<const SprMove> moves,
                std::vector<double>& out) {
        return floors(screen,bound,moves,out,[](auto...){});
    }
};

} // namespace aioi::detail
