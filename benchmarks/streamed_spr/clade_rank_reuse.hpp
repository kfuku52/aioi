#pragma once

#include "aioi/detail/clade_rec_bound.hpp"
#include <memory>

namespace aioi::detail {

// One pair of scans of the round's const Tree. Only the owner thread
// queries this store. Every pass still builds and admits its own bound.
class CladeRankReuse {
    struct Record {
        double upper;
        std::uint32_t end;
        std::uint16_t cut,root;
    };
    static constexpr std::size_t block=8192,limit=512;
    std::vector<std::unique_ptr<Record[]>> blocks_;
    std::vector<std::uint32_t> index_;
    CladeRecBound::Generation generation_;
    const Tree* source_=nullptr;
    const CladeRecBound* active_=nullptr;
    std::size_t total_=0,prefix_=0,first_=0,base_=0,width_=0,cursor_=0;
    double eta_=0;
    bool replay_=false,full_=false;

    static bool equal(double a,double b) {
        return std::isfinite(a) && std::bit_cast<std::uint64_t>(a)==std::bit_cast<std::uint64_t>(b);
    }
    Record& at(std::size_t i) {return blocks_[i/block][i%block];}
    void save(std::size_t end,NodeId cut,NodeId root,double upper) {
        if(full_ || stats.records==block*limit || !std::isfinite(upper)) return;
        if(stats.records%block==0) {
            try {blocks_.push_back(std::make_unique_for_overwrite<Record[]>(block));}
            catch(const std::bad_alloc&) {full_=true;return;}
            stats.bytes+=block*sizeof(Record);
        }
        at(stats.records++)={upper,static_cast<std::uint32_t>(end),
                             static_cast<std::uint16_t>(cut),static_cast<std::uint16_t>(root)};
    }

public:
    struct Stats {
        bool same=false;
        std::size_t records=0,bytes=0,hits=0,broad_hits=0,child_hits=0;
    } stats;

    void clear() noexcept {*this=CladeRankReuse{};}

    void begin(const CladeRecBound& bound,double eta,std::size_t total,std::size_t prefix,bool replay) {
        if(!replay) clear();
        active_=nullptr;
        const auto& gen=bound.generation();
        if(!gen.context || eta!=0. || total>UINT32_MAX || bound.source().nodes.size()>UINT16_MAX ||
           std::fegetround()!=FE_TONEAREST) return;
        if(!replay) {
            source_=&bound.source();
            generation_=gen;
            eta_=eta;
            prefix_=prefix;
            total_=total;
        } else {
            if(replay_ || source_!=&bound.source() || total_!=total || prefix_!=prefix) return;
            replay_=true;
            base_=first_;
            const auto a=generation_.rates,b=gen.rates;
            stats.same=generation_.context==gen.context && equal(eta_,eta) &&
                equal(a.duplication,b.duplication) && equal(a.transfer,b.transfer) && equal(a.loss,b.loss);
            if(!stats.same) {blocks_.clear();return;}
        }
        active_=&bound;
    }

    // Full panels are consecutive and equally sized after seeding. The
    // traversal can change below a parent when ranks move. Index by the
    // stem's position, independent of the order of the recursive visits.
    CladeRankReuse* panel(std::size_t ordinal,std::size_t count) {
        if(!active_ || !count || count>320'000 || ordinal>total_ || count>total_-ordinal) return nullptr;
        if(!replay_ && !width_) {first_=base_=ordinal;width_=count;}
        if(count!=width_ || ordinal!=base_) {active_=nullptr;return nullptr;}
        base_+=count;
        if(replay_) {
            if(cursor_==stats.records) return nullptr;
            try {index_.assign(count,0);}
            catch(const std::bad_alloc&) {active_=nullptr;return nullptr;}
            while(cursor_<stats.records && at(cursor_).end<=base_) {
                const auto end=at(cursor_).end;
                if(end>ordinal) index_[end-ordinal-1]=static_cast<std::uint32_t>(cursor_+1);
                ++cursor_;
            }
        }
        return this;
    }

    // The hierarchy has checked the entire eligible postorder interval.
    // On this immutable source the stem determines every target in it.
    double upper(CladeRecBound& bound,NodeId cut,NodeId root,std::size_t end,bool broad,bool child) {
        if(active_!=&bound || !end || end>width_ || std::fegetround()!=FE_TONEAREST)
            return bound.upper(cut,root);
        const auto stop=base_-width_+end;
        if(replay_) {
            if(const auto slot=index_[end-1]) {
                const auto& row=at(slot-1);
                if(row.end==stop && row.cut==cut && row.root==root) {
                    ++stats.hits;
                    stats.broad_hits+=broad;
                    stats.child_hits+=child;
                    return row.upper;
                }
            }
            return bound.upper(cut,root);
        }
        const auto upper=bound.upper(cut,root);
        save(stop,cut,root,upper);
        return upper;
    }
};
} // namespace aioi::detail
