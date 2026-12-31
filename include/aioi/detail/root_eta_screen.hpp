#pragma once

#include "aioi/detail/cpu_budget.hpp"
#include "aioi/error.hpp"
#include "aioi/memory.hpp"
#include "aioi/optimize.hpp"
#include "aioi/search.hpp"
#include "aioi/timing.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <future>
#include <limits>
#include <new>
#include <optional>
#include <span>
#include <system_error>
#include <utility>
#include <vector>

namespace aioi::detail {

// A screen is published only after every required column has succeeded.
// Keep the charged starts separate from optional samples of Brent trials.
struct RootEtaScreen {
    using Seeds=std::vector<std::pair<double,std::vector<double>>>;
    using Mask=std::span<const unsigned char>;
    using Samples=std::optional<std::vector<double>>;
    std::vector<unsigned char> omitted;
    Seeds seeds;
    bool shared_refinement=false;
    Seeds::value_type first_knot;

    static constexpr std::size_t brent_steps=24;
    static constexpr double brent_tolerance=2e-5;
    struct Refinement {
        std::size_t root;
        std::vector<std::pair<double,double>> trials;
        std::optional<double> lookup(std::size_t ordinal,double eta) const {
            if(ordinal==root)
                for(auto [x,value]:trials) if(x==eta) return value;
            return {};
        }
    };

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

    // A masked pass still needs at least one direction per edge.
    // Allow for the additional directions and X1 terms at selected
    // edges. Split the heaviest remaining load, in column order on
    // ties. Each caller counts as one of its (at most four) lanes.
    static void split_lanes(std::span<Column> table,std::span<const std::size_t> columns,
                            std::size_t count,std::size_t lanes) {
        for(auto used=columns.size();used<lanes;++used) {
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

    template<std::size_t Width,class Sample>
    static bool gather(std::span<Column> table,std::span<const std::size_t> columns,
            std::size_t count,std::optional<double> deadline,Sample& sample_column,double minimum_wall=0.) {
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
            if(minimum_wall>0. && (CpuBudget::expired() ||
               CpuBudget::wall_remaining().value_or(minimum_wall)<minimum_wall))
                return false;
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
    // Only after compute has joined all lanes. Publish all rows or none so
    // a declined prediction leaves even the scalar cache visit order intact.
    template<class Sample>
    std::vector<Refinement> sample_brent(const SearchModel& model,const JointScore& base,
            std::span<const std::size_t> survivors,std::size_t lanes,Sample&& sample_column) const try {
        constexpr std::size_t width=8;
        constexpr double minimum_wall=900.;
        // Target the last few groups, but require more than one full wave.
        if(lanes!=width || survivors.size()<=width || survivors.size()>4*width ||
           CpuBudget::cpu_limited() || MemoryBudget::current() || CpuBudget::expired()) return {};
        const auto wall=CpuBudget::wall_remaining();
        if(wall && *wall<minimum_wall) return {};
        const auto deadline=wall?std::optional(monotonic_seconds()+*wall):std::nullopt;
        const auto zero=std::ranges::find(seeds,0.,&Seeds::value_type::first);
        if(zero==seeds.end() || first_knot.second.size()!=omitted.size()) return {};
        for(const auto& seed:seeds) if(seed.second.size()!=omitted.size()) return {};
        const auto objective=[&](double eta,double likelihood) {
            auto score=base;
            score.reconciliation=likelihood;
            score.parameter_prior=eta_regularization(eta,model.eta_penalty,model.eta_precision,model.eta_center);
            score.update_objective();
            return score.objective;
        };
        // Directional joins use the same recurrence, but the scalar LRU
        // can reuse a reversed mapped cherry. Protect each loss by 100
        // times the ordinary root-table recheck band and allow for rounding
        // when adding a large common sequence term.
        const double margin=std::max(1.e-4,32*std::numeric_limits<double>::epsilon()*
            std::max(std::abs(base.sequence),std::abs(base.objective)));
        std::vector<unsigned char> mask(omitted.size());
        for(auto r:survivors) {
            if(r>=mask.size() || omitted[r] || mask[r]) return {};
            mask[r]=1;
            const auto best=objective(0.,zero->second[r]);
            // The already sampled leftmost knot catches an interior mode
            // hidden between zero and the next start before any extra work.
            const auto near=objective(first_knot.first,first_knot.second[r]);
            if(!std::isfinite(best) || !std::isfinite(near) || !(best-near>margin)) return {};
            for(const auto& [eta,scores]:seeds) if(eta!=0.) {
                const auto value=objective(eta,scores[r]);
                if(!std::isfinite(value) || !(best-value>margin)) return {};
            }
        }

        // A linear descent predicts just the abscissae of golden fallback.
        // Only actual directional likelihoods enter the real optimizer.
        std::vector<Column> table;
        std::vector<std::size_t> columns;
        maximize_bounded(0.,1.,0.,0.,[&](double x,double& y) {
            y=-x;
            if(x>0. && x<1.) {
                auto& column=table.emplace_back(x);
                const auto seed=std::ranges::find(seeds,x,&Seeds::value_type::first);
                if(seed!=seeds.end()) column.scores=seed->second;
                else {
                    column.mask=mask;
                    column.selected=survivors.size();
                    columns.push_back(table.size()-1);
                }
            }
            return true;
        },brent_tolerance,brent_steps);
        if(const auto tail=columns.size()%width)
            split_lanes(table,std::span(columns).last(tail),mask.size(),width);
        if(!gather<width>(table,columns,mask.size(),deadline,sample_column,minimum_wall) || CpuBudget::expired())
            return {};

        std::vector<Refinement> rows;
        rows.reserve(survivors.size());
        for(auto r:survivors) {
            const auto best=objective(0.,zero->second[r]);
            auto& row=rows.emplace_back(Refinement{r,{}});
            row.trials.reserve(table.size());
            double previous=0.;
            for(const auto& column:table) {
                const auto value=(*column.scores)[r];
                const auto loss=best-objective(column.eta,value);
                if(!std::isfinite(loss) || loss<=margin) return {};
                // With x=0 and successive points v>2w, require 0<D(w)<D(v)<4D(w)
                // for losses D perturbed by up to margin. Brent's vertex
                // (v²D(w)-w²D(v))/(2(vD(w)-wD(v))) is then negative, undefined
                // or beyond v/2>w. It cannot displace golden fallback in (0,w).
                if(!row.trials.empty() && (row.trials.back().first<=2*column.eta ||
                   loss+margin>=previous-margin || previous+margin>=4*(loss-margin)))
                    return {};
                row.trials.emplace_back(column.eta,value);
                previous=loss;
            }
        }
        return rows;
    } catch(const std::bad_alloc&) {
        return {};
    } catch(const std::system_error&) {
        return {};
    } catch(const Error& error) {
        if(error.code()!=ExitCode::resource && error.code()!=ExitCode::numerical) throw;
        return {};
    }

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
            const auto n=columns.size();
            if(large && lanes==8 && n && n<lanes && !CpuBudget::cpu_limited() &&
               (!deadline || *deadline-monotonic_seconds()>=900.)) {
                result.shared_refinement=true;
                split_lanes(table,columns,count,lanes);
            }
            if(!gather<width>(table,columns,count,deadline,sample_column)) return std::nullopt;
            active=std::move(next);
        }
        if constexpr(large) result.first_knot={knots.front(),std::move(*table.front().scores)};
        for(std::size_t i=N;i<table.size();++i)
            result.seeds.emplace_back(table[i].eta,std::move(*table[i].scores));
        return result;
    }
};

}
