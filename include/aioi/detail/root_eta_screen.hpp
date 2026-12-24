#pragma once

#include "aioi/detail/cpu_budget.hpp"
#include "aioi/search.hpp"
#include "aioi/timing.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <future>
#include <limits>
#include <optional>
#include <span>
#include <utility>
#include <vector>

namespace aioi::detail {

// A screen is published only after every required column has succeeded.
// Only the distinct scalar starts survive into the ordered Brent profiles.
struct RootEtaScreen {
    using Seeds=std::vector<std::pair<double,std::vector<double>>>;
    using Mask=std::span<const unsigned char>;
    using Samples=std::optional<std::vector<double>>;
    std::vector<unsigned char> omitted;
    Seeds seeds;
    bool shared_refinement=false;

    static constexpr std::size_t large_knot_count=32;
    static auto large_grid() {
        std::array<double,large_knot_count> grid;
        for(std::size_t i=0;i<grid.size();++i)
            grid[i]=std::clamp(.5-.5*std::cos(static_cast<double>(i)*std::acos(-1.)/(grid.size()-1)),1e-5,1.-1e-5);
        return grid;
    }

    static Samples sample(const UndatedDtl& backend,const RootCandidates& roots,double eta,Mask mask,
                          unsigned workers=1) {
        if(eta==0. && mask.empty()) return backend.search_root_likelihoods(roots,1);
        return backend.positive_root_likelihoods(roots,eta,workers,nullptr,mask);
    }

private:
    struct Column {
        double eta;
        std::vector<unsigned char> mask;
        Samples scores;
        std::size_t selected=0;
        unsigned workers=1;
        explicit Column(double value) : eta(value) {}
        bool requested(std::size_t r) const {return mask.empty() || mask[r];}
    };

    template<std::size_t Width,class Sample>
    static bool gather(std::span<Column> table,std::span<const std::size_t> columns,
            std::size_t count,std::optional<double> deadline,Sample& sample_column) {
        const auto sample=[&](std::size_t lane,std::size_t k) -> Samples {
            const auto remaining=deadline?std::optional(*deadline-monotonic_seconds()):std::nullopt;
            if(remaining && *remaining<=0.) return {};
            CpuBudget timer(std::nullopt,process_cpu_seconds,remaining);
            const auto& column=table[k];
            auto scores=sample_column(lane,column.eta,Mask(column.mask),column.workers);
            // The directional call joins its helpers before reporting an
            // unavailable workspace or launch. Retry the whole column once.
            if(column.workers>1 && (!scores || scores->size()!=count) && !CpuBudget::expired())
                return sample_column(lane,column.eta,Mask(column.mask),1u);
            return scores;
        };
        for(std::size_t first=0;first<columns.size();first+=Width) {
            const auto n=std::min(Width,columns.size()-first);
            // The futures join on unwind, including launch and get failures,
            // before any borrowed mask, lane or closure can be destroyed.
            std::array<std::future<Samples>,Width> pending;
            for(std::size_t lane=1;lane<n;++lane)
                pending[lane]=std::async(std::launch::async,sample,lane,columns[first+lane]);
            table[columns[first]].scores=sample(0,columns[first]);
            for(std::size_t lane=1;lane<n;++lane)
                table[columns[first+lane]].scores=pending[lane].get();
            bool complete=true;
            for(std::size_t i=first;i<first+n;++i) {
                const auto& column=table[columns[i]];
                if(!column.scores || column.scores->size()!=count) {complete=false;continue;}
                timing_count(TimingCounter::root_eta_bound_scores,column.mask.empty()?count:column.selected);
            }
            if(!complete) return false;
        }
        return true;
    }

public:
    template<std::size_t N,class Sample>
    static std::optional<RootEtaScreen> compute(const SearchModel& model,const JointScore& feasible,
            std::size_t count,long double degree,const std::array<double,N>& knots,Sample&& sample_column) {
        return compute(model,feasible,count,degree,knots,0,
            [&](std::size_t lane,double eta,Mask mask,unsigned) {return sample_column(lane,eta,mask);});
    }

    template<std::size_t N,class Sample>
    static std::optional<RootEtaScreen> compute(const SearchModel& model,const JointScore& feasible,
            std::size_t count,long double degree,const std::array<double,N>& knots,
            std::size_t lanes,Sample&& sample_column) {
        static_assert(N>=2);
        constexpr bool large=N==large_knot_count;
        constexpr std::size_t stride=large?4:1;
        constexpr std::size_t width=large?8:4;
        constexpr long double margin=1;
        const auto prior=[&](double eta) {
            return eta_regularization(eta,model.eta_penalty,model.eta_precision,model.eta_center);
        };
        const auto prior_upper=[&](double left,double right) -> long double {
            const auto a=prior(left),b=prior(right);
            if(!std::isfinite(a) || !std::isfinite(b)) return std::numeric_limits<long double>::infinity();
            auto upper=std::max(a,b);
            if(model.eta_precision>0) {
                const auto peak=model.eta_center-model.eta_penalty/(2*model.eta_precision);
                if(!std::isfinite(peak)) return std::numeric_limits<long double>::infinity();
                const auto value=prior(std::clamp(peak,left,right));
                if(!std::isfinite(value)) return std::numeric_limits<long double>::infinity();
                upper=std::max(upper,value);
            }
            return upper;
        };
        const auto logit=[](long double eta){return std::log(eta)-std::log1p(-eta);};
        std::array<long double,N> logits,tails;
        for(std::size_t i=0;i<N;++i) {
            logits[i]=logit(knots[i]);
            tails[i]=degree*std::log1p(-static_cast<long double>(knots[i]));
        }
        auto lower=static_cast<long double>(feasible.reconciliation)+feasible.parameter_prior;
        if(!std::isfinite(lower)) return std::nullopt;

        std::vector<Column> table;
        table.reserve(N+6);
        for(double eta:knots) table.emplace_back(eta);
        if constexpr(large) {
            // Deduplicate starts only among themselves, preserving trial order.
            for(double seed:{model.eta,0.,.2,.5,1.,model.eta_hint.value_or(0.)})
                if(std::ranges::find(table.begin()+N,table.end(),seed,&Column::eta)==table.end())
                    table.emplace_back(seed);
        }
        const auto wall=CpuBudget::wall_remaining();
        const auto deadline=wall?std::optional(monotonic_seconds()+*wall):std::nullopt;
        std::vector<std::size_t> columns;
        struct Interval {std::size_t left,right;};
        std::vector<Interval> active;
        for(std::size_t i=0;i<N-1;i+=stride) {
            columns.push_back(i);
            active.push_back({i,std::min(i+stride,N-1)});
        }
        for(std::size_t i=N-1;i<table.size();++i) columns.push_back(i);
        if(!gather<width>(table,columns,count,deadline,sample_column)) return std::nullopt;

        RootEtaScreen result;
        auto& omitted=result.omitted;
        omitted.assign(count,1);
        std::vector<long double> cutoff(count);
        const auto left_prior=prior_upper(0.,knots.front()),right_prior=prior_upper(knots.back(),1.);
        const auto right_factor=degree*std::log(static_cast<long double>(knots.back()));
        for(std::size_t r=0;r<count;++r) {
            // Only earlier roots' guaranteed starts can strengthen this cutoff.
            cutoff[r]=lower;
            for(std::size_t i=N;i<table.size();++i) {
                const auto value=static_cast<long double>((*table[i].scores)[r])+prior(table[i].eta);
                if(std::isfinite(value)) lower=std::max(lower,value);
                else omitted[r]=0;
            }
            // Largest exterior factor ratios for a nonnegative history sum.
            const auto left=(*table[0].scores)[r]-tails.front()+left_prior;
            const auto right=(*table[N-1].scores)[r]-right_factor+right_prior;
            if(!std::isfinite(left) || !std::isfinite(right) ||
               !(std::max(left,right)+margin<cutoff[r])) omitted[r]=0;
        }

        // Degree elevation makes log L - degree*log(1-eta) convex in
        // logit(eta). A passing secant covers every finer secant below it.
        // Bisect only unresolved spans. Widths 4 and 3 both reach adjacent
        // knots in at most two splits, with a unique midpoint per split.
        while(!active.empty()) {
            for(auto [i,j]:active) {
                const auto pa=prior(knots[i]),pb=prior(knots[j]);
                const auto largest_prior=prior_upper(knots[i],knots[j]);
                const auto span=logits[j]-logits[i];
                for(std::size_t r=0;r<count;++r) {
                    if(!omitted[r] || !table[i].requested(r) || !table[j].requested(r)) continue;
                    const long double a=(*table[i].scores)[r],b=(*table[j].scores)[r];
                    // An actual endpoint inside the margin also fails on the
                    // finest grid, even with the prior evaluated just there.
                    if(!std::isfinite(a+pa) || !std::isfinite(b+pb) || !std::isfinite(largest_prior) ||
                       !(std::max(a+pa,b+pb)+margin<cutoff[r])) {
                        omitted[r]=0;
                        continue;
                    }
                    const auto lifted=a-tails[i];
                    const auto slope=(b-tails[j]-lifted)/span;
                    if(!std::isfinite(slope)) {omitted[r]=0;continue;}
                    const auto peak=std::clamp(slope/degree,static_cast<long double>(knots[i]),
                                                           static_cast<long double>(knots[j]));
                    const auto upper=lifted+slope*(logit(peak)-logits[i])+degree*std::log1p(-peak);
                    const auto bound=std::max({a,b,upper})+largest_prior;
                    if(!std::isfinite(upper) || !std::isfinite(bound)) omitted[r]=0;
                    else if(!(bound+margin<cutoff[r])) {
                        if(j==i+1) {omitted[r]=0;continue;}
                        auto& mask=table[(i+j)/2].mask;
                        if(mask.empty()) mask.resize(count);
                        mask[r]=1;
                    }
                }
            }
            columns.clear();
            std::vector<Interval> next;
            for(auto [i,j]:active) {
                if(j==i+1) continue;
                const auto mid=(i+j)/2;
                auto& mask=table[mid].mask;
                if(mask.empty()) continue;
                // A later interval may have forced a full profile already.
                for(std::size_t r=0;r<count;++r) mask[r]&=omitted[r];
                table[mid].selected=static_cast<std::size_t>(std::ranges::count(mask,1));
                if(!table[mid].selected) continue;
                columns.push_back(mid);
                next.push_back({i,mid});
                next.push_back({mid,j});
            }
            // A masked pass still needs at least one direction per edge.
            // Allow for the additional directions and X1 terms at selected
            // edges. Split the heaviest remaining load, in column order on
            // ties. Each caller counts as one of its (at most four) lanes.
            const auto n=columns.size();
            if(large && lanes==8 && n && n<lanes && !CpuBudget::cpu_limited() &&
               (!deadline || *deadline-monotonic_seconds()>=900.)) {
                result.shared_refinement=true;
                for(auto used=n;used<lanes;++used) {
                    Column* best=nullptr;
                    for(auto index:columns) {
                        auto& column=table[index];
                        if(column.workers==4) continue;
                        if(!best || (count+5*column.selected)*best->workers >
                                    (count+5*best->selected)*column.workers) best=&column;
                    }
                    if(!best) break;
                    ++best->workers;
                }
            }
            if(!gather<width>(table,columns,count,deadline,sample_column)) return std::nullopt;
            active=std::move(next);
        }
        for(std::size_t i=N;i<table.size();++i)
            result.seeds.emplace_back(table[i].eta,std::move(*table[i].scores));
        return result;
    }
};

}
