#pragma once

#include "spr_clade.hpp"
#include "aioi/detail/spr_likelihood.hpp"
#include <cstring>

namespace aioi::detail {

// One pair of compact scans. The const round source and the immutable
// SequenceLikelihood pattern table both outlive this object. No entries
// cross a round, a search, or a change of the source tree.
class CladeFitReuse {
    struct Record {
        double upper,ceiling;
        std::uint32_t end;
        std::uint16_t cut,root;
    };
    static constexpr std::size_t block=16384,limit=512;
    std::vector<std::unique_ptr<Record[]>> blocks_;
    std::vector<unsigned char> skip_;
    std::size_t cursor_=0,start_=0,prefix_=0,total_=0;
    bool replay_=false,full_=false;
    const Tree* source_=nullptr;
    const Patterns* patterns_=nullptr;
    CladeRecBound::Generation generation_;
    Substitution model_;
    double eta_=0;

    static bool equal(double a,double b) {
        return std::isfinite(a) && std::bit_cast<std::uint64_t>(a)==std::bit_cast<std::uint64_t>(b);
    }
    static bool equal(const Substitution& a,const Substitution& b) {
        const auto same=[](const std::vector<double>& x,const std::vector<double>& y) {
            return x.size()==y.size() && std::ranges::all_of(x,[](double v){return std::isfinite(v);}) &&
                (x.empty() || std::memcmp(x.data(),y.data(),x.size()*sizeof(double))==0);
        };
        return a.states==b.states && a.free_rate==b.free_rate &&
            same(a.q,b.q) && same(a.frequencies,b.frequencies) &&
            same(a.rates,b.rates) && same(a.weights,b.weights) &&
            same(a.eigenvalues,b.eigenvalues) && same(a.eigenvectors,b.eigenvectors) &&
            same(a.empirical_exchangeabilities,b.empirical_exchangeabilities);
    }
    Record& at(std::size_t pos) {return blocks_[pos/block][pos%block];}
    void save(std::size_t end,NodeId cut,NodeId root,double upper) {
        if(full_ || stats.records==block*limit) return;
        if(stats.records%block==0) {
            try {blocks_.push_back(std::make_unique_for_overwrite<Record[]>(block));}
            catch(const std::bad_alloc&) {full_=true;return;}
            stats.bytes+=block*sizeof(Record);
        }
        if(std::isfinite(upper)) ++stats.finite;
        at(stats.records++)={upper,INFINITY,static_cast<std::uint32_t>(end),
                             static_cast<std::uint16_t>(cut),static_cast<std::uint16_t>(root)};
    }

public:
    struct Stats {
        bool r=false,s=false;
        std::size_t records=0,bytes=0,finite=0,certified=0;
        std::size_t groups=0,rskip=0,sskip=0,protected_rows=0;
    } stats;

    void clear() noexcept {*this=CladeFitReuse{};}

    bool begin(const CladeRecBound& bound,const Patterns& patterns,const Substitution& model,
               double eta,std::size_t total,std::size_t prefix,bool replay) {
        const auto& gen=bound.generation();
        if(!replay) clear();
        if(!gen.context || eta!=0. || total>UINT32_MAX || bound.source().nodes.size()>UINT16_MAX ||
           std::fegetround()!=FE_TONEAREST) return false;
        if(!replay) {
            try {model_=model;} catch(const std::bad_alloc&) {clear();return false;}
            source_=&bound.source();
            patterns_=&patterns;
            generation_=gen; // Pin the shared immutable species, detection and mapping context.
            prefix_=prefix;
            total_=total;
            eta_=eta;
            return true;
        }
        if(replay_ || source_!=&bound.source() || total_!=total || prefix_!=prefix || !stats.records)
            return false;
        replay_=true;
        const auto a=generation_.rates,b=gen.rates;
        stats.r=generation_.context==gen.context && equal(eta_,eta) &&
            equal(a.duplication,b.duplication) && equal(a.transfer,b.transfer) && equal(a.loss,b.loss);
        stats.s=patterns_==&patterns && equal(model_,model);
        if(!stats.r && !stats.s) blocks_.clear();
        return stats.r || stats.s;
    }

    void panel() {
        start_=stats.records;
        skip_.clear();
    }

    bool floors(const SprClade& screen,CladeRecBound& bound,std::span<const SprMove> moves,
                std::vector<double>& out,std::span<const unsigned char> mask,std::size_t ordinal,
                std::span<const std::size_t> explore,auto fitted,auto last) {
        if(stats.s) skip_.assign(moves.size(),0);
        const auto lookup=[&](NodeId cut,NodeId root,std::size_t begin,std::size_t end) {
            const auto first=ordinal+begin,stop=ordinal+end;
            if(end-begin<3) return screen.floor(bound.upper(cut,root));
            // Traversal has checked every member against this source's
            // complete postorder interval. Its root fixes the interval size.
            const Record* hit=nullptr;
            if(replay_) {
                ++stats.groups;
                if(cursor_<stats.records) {
                    const auto& rec=at(cursor_++);
                    if(rec.end==stop && rec.cut==cut && rec.root==root) hit=&rec;
                }
            }
            if(hit) {
                const auto special=[&](std::size_t i){return i>=prefix_+first && i<prefix_+stop;};
                auto it=fitted;
                while(it!=last && it->first<first) ++it;
                if((it!=last && it->first<stop) || std::ranges::any_of(explore,special)) {
                    stats.protected_rows+=end-begin;
                    hit=nullptr;
                }
            }
            double threshold=-INFINITY;
            if(hit && stats.r && std::isfinite(hit->upper))
                threshold=screen.floor(hit->upper);
            if(std::isfinite(threshold)) ++stats.rskip;
            else {
                const double upper=bound.upper(cut,root);
                threshold=screen.floor(upper);
                if(!replay_) save(stop,cut,root,std::isfinite(threshold)?upper:INFINITY);
            }
            if(hit && stats.s && std::isfinite(threshold) && threshold>=hit->ceiling)
                std::fill_n(skip_.data()+begin,end-begin,1);
            return threshold;
        };
        return screen.floors(bound,moves,out,mask,lookup);
    }

    // A whole group dropped by the native filter proves S below the
    // common floor. Never publish that certificate for a partial group.
    void finish(const CladeRecBound& bound,std::size_t ordinal,std::span<const double> floors,
                const SprSequenceLikelihood::Filtered& values) {
        if(replay_) return;
        for(auto i=start_;i<stats.records;++i) {
            auto& rec=at(i);
            const auto end=rec.end-ordinal,n=bound.subtree(rec.root).size();
            if(!std::isfinite(rec.upper) || !n || n>end || end>values.size()) continue;
            const double threshold=floors[end-1];
            if(!std::isfinite(threshold)) continue;
            bool dropped=true;
            for(auto j=end-n;j<end;++j)
                if(values[j] || floors[j]!=threshold) {dropped=false;break;}
            if(dropped) {
                rec.ceiling=threshold;
                stats.certified+=n;
            }
        }
    }

    std::optional<SprSequenceLikelihood::Filtered> filter(SprSequenceLikelihood& batch,
            std::span<const SprMove> moves,std::span<const double> floors) {
        if(skip_.empty() || std::ranges::none_of(skip_,[](auto v){return v!=0;}))
            return batch.filter(moves,floors);
        std::vector<SprMove> pending;
        std::vector<double> thresholds;
        for(std::size_t i=0;i<moves.size();++i) {
            if(skip_[i] && std::isfinite(floors[i])) continue;
            pending.push_back(moves[i]);
            thresholds.push_back(floors[i]);
        }
        auto values=batch.filter(pending,thresholds);
        if(!values) return {};
        if(values->size()!=pending.size()) throw Error(ExitCode::numerical,"Short SPR replay readout");
        SprSequenceLikelihood::Filtered out(moves.size());
        for(std::size_t i=0,j=0;i<moves.size();++i)
            if(!skip_[i] || !std::isfinite(floors[i])) out[i]=(*values)[j++];
        stats.sskip+=moves.size()-pending.size();
        return out;
    }
};
} // namespace aioi::detail
