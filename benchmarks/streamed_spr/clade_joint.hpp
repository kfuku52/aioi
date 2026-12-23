#pragma once

// Fixed-source, inherited-branch SPR window. All ordinals are in the original
// unrestricted stream. A new window starts with empty ranks, even after a seek.
#include "aioi/detail/candidate_selection.hpp"
#include "aioi/search.hpp"
#include "aioi/sha256.hpp"
#include <array>
#include <bit>
#include <cstdint>
#include <stdexcept>

namespace joint_probe {
using namespace aioi;
using std::size_t;
inline constexpr size_t warmup=4096, panel_limit=160000, clade_limit=64;
inline constexpr double near_band=1.e-6, margin=1.e-5, improvement=1.e-8;
inline constexpr std::array<size_t,3> limits{8,4,4};

inline void check(bool ok,const char* why) {
    if(!ok) throw std::runtime_error(why);
}
inline bool same(SprMove a,SprMove b) {
    return a.pruned==b.pruned && a.target==b.target;
}
inline bool same(double a,double b) {
    return std::bit_cast<std::uint64_t>(a)==std::bit_cast<std::uint64_t>(b);
}
inline bool explore(size_t i,size_t total) {
    return i==0 || i==total/4 || i==total/2 || i==3*total/4;
}

struct Group {
    size_t first,end;
    NodeId cut,root;
};

// An eligible full interval is unchanged by suppressing the old parent.
// Scan backwards so a broken or oversized interval can still yield children.
class Partition {
    const Tree& tree;
    std::vector<NodeId> order;
    std::vector<size_t> rank,begin;
    bool eligible(NodeId u,NodeId v) const {
        const auto& nodes=tree.nodes;
        if(u==tree.root || v==tree.root || nodes[u].parent==tree.root) return false;
        const auto p=*nodes[u].parent;
        const auto& c=nodes[p].children;
        const auto sibling=c[c.front()==u];
        return (rank[u]<begin[v] || rank[v]<begin[u]) && v!=sibling &&
            nodes[v].parent!=sibling && nodes[v].parent!=nodes[p].parent;
    }
public:
    explicit Partition(const Tree& t):tree(t),order(postorder(t)),rank(order.size()),begin(order.size()) {
        for(size_t i=0;i<order.size();++i) {
            const auto v=order[i];
            rank[v]=i;
            const auto& node=tree.nodes[v];
            begin[v]=node.leaf()?i:begin[node.children.front()];
        }
    }
    std::vector<Group> groups(std::span<const SprMove> moves) const {
        std::vector<Group> out;
        for(size_t end=moves.size();end;) {
            const auto [u,v]=moves[end-1];
            const size_t n=rank[v]+1-begin[v];
            if(n>=3 && n<=clade_limit && n<=end && eligible(u,v) &&
               same(moves[end-n],{u,order[begin[v]]})) {
                for(size_t i=0;i<n;++i)
                    check(same(moves[end-n+i],{u,order[begin[v]+i]}),"broken clade interval");
                out.push_back({end-n,end,u,v});
                end-=n;
            } else --end;
        }
        std::reverse(out.begin(),out.end());
        return out;
    }
};

// The joint threshold already includes the original incumbent. An open
// threshold disables both kinds of exclusion, even for a very poor score.
struct Cutoffs {
    double joint=-INFINITY,seq=-INFINITY,rec=-INFINITY;
    bool ready() const {
        return std::isfinite(joint) && std::isfinite(seq) && std::isfinite(rec);
    }
    bool loses_rec(double r) const {
        return ready() && std::isfinite(r) && r<rec-near_band;
    }
    bool loses(double r,double s) const {
        return loses_rec(r) && std::isfinite(s) && s<seq-margin &&
            std::isfinite(r+s) && r+s<joint-margin;
    }
    double floor(double r,bool required) const {
        if(required || !loses_rec(r) || !std::isfinite(joint-r)) return -INFINITY;
        return std::min(seq,joint-r)-margin;
    }
};

enum Flag : unsigned { exploration=1, rechecked=2, near=4, improving=8, new_best=16, rank_check=32 };
struct Entry {
    size_t ordinal;
    SprMove move;
    JointScore score;
    unsigned flags=0;
};

// A bounded, endian-independent transcript. Each chunk includes the preceding
// SHA-256 hex digest. Include both midpoint values and ordered rechecks.
class Digest {
    std::string bytes;
public:
    void word(std::uint64_t v) {
        for(unsigned i=0;i<8;++i) bytes.push_back(static_cast<char>((v>>(8*i))&255));
        if(bytes.size()==65536) bytes=sha256(bytes);
    }
    void number(double x) {word(std::bit_cast<std::uint64_t>(x));}
    void add(const Entry& e) {
        word(e.ordinal);word(e.move.pruned);word(e.move.target);word(e.flags);
        number(e.score.sequence);number(e.score.reconciliation);
        number(e.score.ascertainment_correction);number(e.score.objective);
    }
    std::string finish() const {return sha256(bytes);}
};

using Heaps=std::array<std::vector<Entry>,3>;
inline void insert(Heaps& heaps,const Entry& e) {
    for(unsigned k=0;k<3;++k)
        detail::keep_candidate_score_prefix(heaps[k],e,k,limits[k]);
}

struct Ranking {
    Heaps heaps;
    std::vector<Entry> exploratory,small_retained;
    std::optional<Entry> winner;
    Digest trace;
    double incumbent,best;
    size_t rechecks=0,close=0,improvements=0,changes=0,rank_checks=0;
    bool small;
    Ranking(const JointScore& initial,bool recheck_small):
        incumbent(initial.objective),best(incumbent),small(recheck_small) {
        trace.add({0,{},initial});
    }
    Cutoffs snapshot() const {
        for(unsigned k=0;k<3;++k)
            if(heaps[k].size()!=limits[k]) return {};
        return {std::min(incumbent,heaps[0].front().score.objective),
                heaps[1].front().score.sequence,heaps[2].front().score.reconciliation};
    }
    void add(Entry& e,double raw_seq,double raw_rec) {
        if(e.score.objective>incumbent+improvement) {
            ++improvements;
            e.flags|=improving;
        }
        if(e.score.objective>best+improvement) {
            best=e.score.objective;
            ++changes;
            e.flags|=new_best;
        }
        if(e.flags&rechecked) ++rechecks;
        // The before/after tests agree. A new entrant always meets the
        // resulting threshold, and a nonentrant leaves it unchanged.
        for(unsigned k=0;k<3;++k) {
            if(detail::near_candidate_prefix(heaps[k],e.score,k,limits[k],near_band)) {
                e.flags|=near;
                ++close;
                break;
            }
        }
        insert(heaps,e);
        if(e.flags&new_best) winner=e;
        if(e.flags&exploration) exploratory.push_back(e);
        if(small && (e.flags&(near|exploration))) small_retained.push_back(e);
        if(e.flags) {
            trace.add(e);trace.number(raw_seq);trace.number(raw_rec);
        }
    }
    // Materialize the production criterion order and the de-duplicated
    // refinement list. Stable ties ultimately use the original ordinal.
    std::vector<Entry> finish(Digest& ranking) {
        std::vector<Entry> list;
        const auto keep=[&](const Entry& e) {
            if(std::ranges::none_of(list,[&](const auto& old){return old.ordinal==e.ordinal;}))
                list.push_back(e);
        };
        for(unsigned k=0;k<3;++k) {
            auto& heap=heaps[k];
            std::sort(heap.begin(),heap.end(),[k](const Entry& a,const Entry& b) {
                return detail::candidate_score_precedes(a.score,a.ordinal,b.score,b.ordinal,k);
            });
            ranking.word(k);ranking.word(heap.size());
            for(const auto& e:heap) {ranking.add(e);keep(e);}
        }
        ranking.word(exploratory.size());
        for(const auto& e:exploratory) {ranking.add(e);keep(e);}
        ranking.word(list.size());
        for(const auto& e:list) ranking.add(e);
        return list;
    }
};
}
