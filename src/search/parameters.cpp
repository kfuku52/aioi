#include "aioi/detail/cpu_budget.hpp"
#include "aioi/detail/free_rate_line.hpp"
#include "aioi/parameters.hpp"
#include "aioi/detail/verification_workers.hpp"
#include "aioi/memory.hpp"
#include "aioi/dated.hpp"
#include "aioi/progress.hpp"
#include "aioi/timing.hpp"
#include "aioi/optimize.hpp"
#include "aioi/error.hpp"
#include <atomic>
#include <cstdlib>
#include <string_view>
#if defined(__linux__)
#include <sched.h>
#endif
#include <cerrno>
#include <cfenv>
#include <typeinfo>
#include <exception>
#include <thread>
#include <algorithm>
#include <bit>
#include <cmath>
#include <list>
#include <map>
#include <iomanip>
#include <limits>
#include <numeric>
#include <sstream>
#include <span>

namespace aioi {
namespace {
constexpr double free_rate_weight_log_bound=16;
constexpr double free_rate_ratio_bound=10000;
constexpr double negative_infinity=-std::numeric_limits<double>::infinity();
#if defined(__linux__)
class CompactFitAffinity {
public:
    explicit CompactFitAffinity(bool enabled) {
        if(!enabled || sched_getaffinity(0,sizeof(original_),&original_)!=0 ||
           CPU_COUNT(&original_)<=8) return;
        cpu_set_t selected;
        CPU_ZERO(&selected);
        for(int cpu=0;cpu<CPU_SETSIZE && CPU_COUNT(&selected)<8;++cpu)
            if(CPU_ISSET(cpu,&original_)) CPU_SET(cpu,&selected);
        changed_=sched_setaffinity(0,sizeof(selected),&selected)==0;
    }
    ~CompactFitAffinity() {
        if(changed_) sched_setaffinity(0,sizeof(original_),&original_);
    }
private:
    cpu_set_t original_;
    bool changed_=false;
};
#endif

// For a short reversible path, unordered substitutions are proportional to
// pi[i]*pi[j]*R[i,j]. Every disjoint sister pair contributes at most once per site.
bool estimate_sister_gtr(const Tree& tree,const Alignment& alignment,SubstitutionParameters& candidate) {
    std::array<double,4> bases{.5,.5,.5,.5};
    std::array<std::array<double,4>,4> differences{};
    std::size_t substitutions=0;
    for(const auto& parent:tree.nodes) {
        if(parent.children.size()!=2) continue;
        const auto& left=tree.nodes[parent.children[0]];
        const auto& right=tree.nodes[parent.children[1]];
        if(!left.leaf() || !right.leaf()) continue;
        const auto& a=alignment.masks.at(left.label);
        const auto& b=alignment.masks.at(right.label);
        for(std::size_t site=0;site<a.size();++site) {
            if(site%8192==0 && detail::CpuBudget::expired()) return false;
            if(!std::has_single_bit(a[site]) || !std::has_single_bit(b[site])) continue;
            const auto i=static_cast<std::size_t>(std::countr_zero(a[site]));
            const auto k=static_cast<std::size_t>(std::countr_zero(b[site]));
            ++bases[i];++bases[k];
            if(i!=k) {
                ++differences[std::min(i,k)][std::max(i,k)];
                ++substitutions;
            }
        }
    }
    if(substitutions<6) return false;
    const double total=std::accumulate(bases.begin(),bases.end(),0.);
    for(std::size_t i=0;i<4;++i) candidate.frequencies[i]=bases[i]/total;
    for(std::size_t i=0;i<3;++i)
        if(std::abs(std::log(bases[i]/bases[3]))>11.5) return false;
    const auto& pi=candidate.frequencies;
    const double anchor=(differences[2][3]+1)/(pi[2]*pi[3]);
    std::size_t index=0;
    for(std::size_t i=0;i<4;++i) for(std::size_t k=i+1;k<4;++k)
        candidate.exchangeabilities[index++]=std::clamp((differences[i][k]+1)/(pi[i]*pi[k]*anchor),.01,100.);
    candidate.exchangeabilities.back()=1;
    return true;
}
double& rate(DtlParameters& p,unsigned i) {return i==0?p.duplication:i==1?p.transfer:p.loss;}

std::optional<std::size_t> scale_lengths(Tree& trial,long double factor) {
    std::size_t changes=0;
    for(auto& node:trial.nodes) if(node.parent) {
        if(!node.length) return {};
        const double length=static_cast<double>(*node.length*factor);
        if(!(length>=0 && length<=10) || (length==0 && *node.length>0)) return {};
        if(length!=*node.length) ++changes;
        node.length=length;
    }
    return changes;
}

bool valid_plateau_ratios(const SubstitutionParameters& p) {
    const auto& r=p.free_rate_rates;
    const auto& w=p.free_rate_weights;
    if(r.size()!=4 || w.size()!=4 || r.back()!=1 || w.back()!=1) return false;
    for(unsigned i=0;i<4;++i)
        if(!(r[i]>1e-12 && r[i]<=free_rate_ratio_bound && w[i]>0 &&
             std::abs(std::log(w[i]))<=free_rate_weight_log_bound)) return false;
    return true;
}

long double raw_mean(const SubstitutionParameters& p) {
    const auto& w=p.free_rate_weights;
    return std::inner_product(w.begin(),w.end(),p.free_rate_rates.begin(),0.L)/
           std::accumulate(w.begin(),w.end(),0.L);
}

// Project the last normalized weight displacement onto w_i (r_i / mean - 1)
// in optimizer slot order. The unit anchor need not be the fastest class.
std::optional<std::array<double,4>> weight_projection(const SubstitutionParameters& previous,
        const SubstitutionParameters& current,double gain,std::size_t sites) {
    if(!valid_plateau_ratios(previous) || !valid_plateau_ratios(current)) return {};
    const auto& r=current.free_rate_rates;
    const auto& old=previous.free_rate_rates;
    const auto order=[](double a,double b) {return (a>b*(1+1e-12))-(b>a*(1+1e-12));};
    for(unsigned i=0;i<4;++i) for(unsigned j=0;j<i;++j)
        if(order(r[i],r[j])*order(old[i],old[j])!=1) return {};
    const auto& w=current.free_rate_weights;
    const auto& prior=previous.free_rate_weights;
    const double sum=std::accumulate(w.begin(),w.end(),0.);
    const double total=std::accumulate(prior.begin(),prior.end(),0.);
    const double mean=static_cast<double>(raw_mean(current));
    std::array<double,4> x;
    double variance=0,shift=0,largest=0;
    for(unsigned i=0;i<4;++i) {
        x[i]=r[i]/mean-1;
        variance+=w[i]/sum*x[i]*x[i];
        shift+=(w[i]/sum-prior[i]/total)*x[i];
        largest=std::max(largest,std::abs(x[i]));
    }
    if(!(variance>1e-10 && std::abs(shift)>1e-12)) return {};
    // Complete-data curvature sizes the proposal only. Bound the number of
    // fitted steps and each relative weight change before reanchoring.
    const double steps=std::clamp(.8*gain*variance/(static_cast<double>(sites)*shift*shift),1.,256.);
    const double tilt=std::clamp(steps*shift/variance,-.125/largest,.125/largest);
    for(double& value:x) value*=tilt;
    return x;
}
}
detail::FreeRateLine::Step detail::FreeRateLine::try_step(SequenceLikelihood& sequence,SearchResult& result,
        SubstitutionParameters&& proposal,Tree&& trial,std::size_t changes,
        const Evaluate& evaluate,const Accepted& accepted) const {
    const auto install=[&](const SubstitutionParameters& p) {
        sequence.set_substitution(make_substitution(model,model.base=="GTR"?Datatype::dna:Datatype::aa,p));
    };
    install(proposal);
    JointScore score;
    bool complete;
    try {
        complete=evaluate(trial,score);
    } catch(...) {
        install(parameters);
        throw;
    }
    if(!complete || !std::isfinite(score.objective) || !(score.objective>result.score.objective+1e-8)) {
        install(parameters);
        return complete?Step::rejected:Step::interrupted;
    }
    parameters=std::move(proposal);
    result.tree=std::move(trial);
    result.score=score;
    result.branch_updates+=changes;
    accepted();
    return Step::accepted;
}

bool detail::FreeRateLine::split(SequenceLikelihood& sequence,SearchResult& result,
        const Evaluate& evaluate,const Accepted& accepted) const {
    restart->just_reanchored=false;
    if(restart->attempted || model.asrv!="free-rate" || model.categories!=4 || model.invariant ||
       (model.base!="GTR" && model.base!="LG") || !std::isfinite(result.score.objective)) return true;
    // The estimator's unit anchor need not be fastest. Use the same sorted,
    // normalized categories as the likelihood for both the gate and the split.
    const auto current=make_substitution(model,model.base=="GTR"?Datatype::dna:Datatype::aa,parameters);
    if(current.rates.front()<=0 || current.rates[2]==current.rates[3] ||
       current.weights[3]>=.05 || current.weights[3]*current.rates[3]<=.20) return true;
    restart->attempted=true;
    auto proposal=parameters;
    const auto factor=split_free_rate(result.tree,sequence.compressed_patterns(),current,proposal);
    if(CpuBudget::expired()) {
        result.budget_exhausted=true;
        result.stop_reason=CpuBudget::stop_reason();
        return false;
    }
    if(!factor || !(*factor>0 && std::isfinite(*factor))) return true;
    for(double r:proposal.free_rate_rates) if(!(r>0 && r<=free_rate_ratio_bound)) return true;
    for(double w:proposal.free_rate_weights) if(!(std::abs(std::log(w))<=free_rate_weight_log_bound)) return true;
    auto trial=result.tree;
    const auto changes=scale_lengths(trial,*factor);
    if(!changes) return true;
    const auto step=try_step(sequence,result,std::move(proposal),std::move(trial),*changes,evaluate,accepted);
    restart->evaluated=step!=Step::interrupted;
    restart->just_reanchored=restart->accepted=step==Step::accepted;
    return restart->evaluated;
}

// Explore a shorter fast-class distance and smaller weight together. Before
// reanchoring, each slower raw rate stays fixed. Scaling every edge by
// new_mean / old_mean thus preserves its product with every slower rate.
bool detail::FreeRateLine::scale(SequenceLikelihood& sequence,SearchResult& result,
        const Evaluate& evaluate,const Accepted& accepted) const {
    if(restart) return split(sequence,result,evaluate,accepted);
    const auto& rates=parameters.free_rate_rates;
    const auto& weights=parameters.free_rate_weights;
    const auto fast=static_cast<std::size_t>(std::max_element(rates.begin(),rates.end())-rates.begin());
    double second=0,largest_weight=0;
    for(std::size_t i=0;i<rates.size();++i) if(i!=fast) {
        second=std::max(second,rates[i]);
        largest_weight=std::max(largest_weight,weights[i]);
    }
    if(second==0 || second==rates[fast]) return true;
    // Midpoint in reciprocal rate. If the fast class is the anchor, its
    // smallest feasible weight is set by the largest other log ratio.
    const double target_rate=2*second/(1+second/rates[fast]);
    const double lower_weight=fast+1==rates.size()?largest_weight/std::exp(free_rate_weight_log_bound)
                                                   :std::exp(-free_rate_weight_log_bound);
    if(lower_weight>=weights[fast]) return true;
    // Leave room in log weight space for subsequent fits.
    const double target_weight=std::sqrt(lower_weight*weights[fast]);
    const auto old_mean=raw_mean(parameters);
    for(double step:{1.,.5,.25,.125,.0625}) {
        auto proposal=parameters;
        auto& r=proposal.free_rate_rates;
        auto& w=proposal.free_rate_weights;
        r[fast]=std::lerp(rates[fast],target_rate,step);
        w[fast]=std::lerp(weights[fast],target_weight,step);
        const auto factor=raw_mean(proposal)/old_mean;
        for(double& x:r) x/=r.back();
        for(double& x:w) x/=w.back();
        if(!(factor>0 && factor<=1) ||
           std::any_of(r.begin(),r.end(),[](double x){return !(x>=0 && x<=free_rate_ratio_bound);}) ||
           std::any_of(w.begin(),w.end(),[](double x){return !(std::abs(std::log(x))<=free_rate_weight_log_bound);}))
            continue;
        auto trial=result.tree;
        const auto changes=scale_lengths(trial,factor);
        if(!changes) return true;
        const auto outcome=try_step(sequence,result,std::move(proposal),std::move(trial),*changes,evaluate,accepted);
        if(outcome!=Step::rejected) return outcome==Step::accepted;
    }
    return true;
}

bool detail::FreeRateLine::project(SequenceLikelihood& sequence,const Substitution& live,SearchResult& result,
        const Tree& previous_tree,const SubstitutionParameters& previous,double sequence_gain,
        std::size_t limit,const std::function<void(const char*)>& trace) const {
    if(!restart || !restart->accepted || restart->just_reanchored || !restart->plateau_data ||
       model.base!="LG" || model.asrv!="free-rate" || model.categories!=4 || model.invariant ||
       std::fegetround()!=FE_TONEAREST) return true;
    ++restart->pairs;
    const auto& data=*restart->plateau_data;
    const auto& tree=result.tree;
    const auto& baseline=result.score;
    if(data.datatype!=Datatype::aa || data.masks.empty() || !data.sites ||
       !(sequence_gain>0 && std::isfinite(sequence_gain)) || result.evaluations>=limit ||
       limit-result.evaluations<2 || !std::isfinite(baseline.objective) || !std::isfinite(baseline.sequence) ||
       !std::isfinite(baseline.ascertainment_correction) || baseline.log_mad_root_weight!=0 ||
       tree.unrooted || previous_tree.unrooted || tree.root!=previous_tree.root ||
       tree.nodes.size()!=previous_tree.nodes.size()) return true;
    for(std::size_t i=0;i<tree.nodes.size();++i) {
        const auto& a=previous_tree.nodes[i];
        const auto& b=tree.nodes[i];
        if(a.parent!=b.parent || a.children!=b.children || a.label!=b.label) return true;
        if(b.parent && !(a.length && b.length && *a.length>=0 && *a.length<=10 &&
                          *b.length>=0 && *b.length<=10)) return true;
    }
    const auto direction=weight_projection(previous,parameters,sequence_gain,data.sites);
    if(!direction) return true;
    const auto current=make_substitution(model,Datatype::aa,parameters);
    if(!live.free_rate || live.rates!=current.rates || live.weights!=current.weights ||
       live.frequencies!=current.frequencies || live.q!=current.q) return true;

    ProgressPhase phase("r4_plateau");
    auto expired=[&] {
        if(!CpuBudget::expired()) return false;
        result.budget_exhausted=true;
        result.stop_reason=CpuBudget::stop_reason();
        trace("r4-plateau-timeout");
        return true;
    };
    std::optional<SequenceLikelihood> fresh;
    auto score=[&](const Tree& t) {
        // Topology, root, D/T/L and eta are fixed. Constant undated DTLX
        // including ascertainment and the eta prior are independent of b.
        auto s=baseline;
        s.sequence=fresh->evaluate(t);
        s.update_objective();
        ++result.evaluations;
        ++restart->checks;
        progress_poll();
        return s;
    };
    double threshold=baseline.objective;
    for(double fraction:{1.,.25}) {
        if(result.evaluations>=limit) break;
        if(expired()) return false;
        auto proposal=parameters;
        auto& weights=proposal.free_rate_weights;
        for(unsigned i=0;i<4;++i) weights[i]*=1+fraction*(*direction)[i];
        const double anchor=weights.back();
        for(double& w:weights) w/=anchor;
        if(!valid_plateau_ratios(proposal)) continue;
        // With fixed raw rates, compensating for the new mean preserves
        // every class distance. Score the actual rounded tree and model.
        auto trial=tree;
        const auto changes=scale_lengths(trial,raw_mean(proposal)/raw_mean(parameters));
        if(!changes || !*changes) continue;
        auto basis=make_substitution(model,Datatype::aa,proposal);
        if(!fresh) {
            // Bound partials as in final verification. Leave the incumbent
            // kernel and all its caches alone until a full comparison wins.
            const auto sites=(512u<<20)/data.masks.size()/current.states/4/sizeof(double);
            const auto block=std::bit_floor(std::max<std::size_t>(1,sites));
            fresh.emplace(data,current,false,false,block);
            if(expired()) return false;
            const auto check=score(tree);
            if(expired()) return false;
            if(!(std::abs(check.sequence-baseline.sequence)<=1e-7 &&
                 std::abs(check.objective-baseline.objective)<=1e-7)) {
                trace("r4-plateau-unverified");
                return true;
            }
            threshold=std::max(threshold,check.objective);
            trace("r4-plateau-base");
        }
        fresh->set_substitution(basis);
        if(expired()) return false;
        const auto candidate=score(trial);
        if(expired()) return false;
        if(std::isfinite(candidate.objective) && candidate.objective>threshold+1e-8) {
            sequence.set_substitution(std::move(basis));
            parameters=std::move(proposal);
            result.tree=std::move(trial);
            result.branch_updates+=*changes;
            ++restart->jumps;
            restart->gain+=candidate.objective-baseline.objective;
            result.score=candidate;
            trace("r4-plateau-accept");
            return true;
        }
        trace("r4-plateau-reject");
    }
    return true;
}

bool detail::FreeRateLine::extend(SequenceLikelihood& sequence,SearchResult& result,
        const SubstitutionParameters& previous,std::span<const double> previous_lengths,
        const Evaluate& evaluate,const Accepted& accepted) const {
    // The pre-split coordinates no longer describe the same classes.
    if(restart && restart->just_reanchored) return true;
    const bool dna=model.base=="GTR";
    // Extrapolate from the same two fits for every trial. The last accepted
    // point is the comparison threshold, never the origin of a new ray.
    const auto anchor=parameters;
    const auto baseline=result.tree;
    for(double extra:{.5,1.,3.,7.,15.,31.,63.,127.}) {
        auto proposal=anchor;
        const auto along=[&](double x,double y){return x+extra*(x-y);};
        for(std::size_t i=0;i+1<proposal.free_rate_rates.size();++i) {
            auto& rate=proposal.free_rate_rates[i];
            auto& weight=proposal.free_rate_weights[i];
            rate=std::clamp(along(rate,previous.free_rate_rates[i]),0.,free_rate_ratio_bound);
            weight=std::exp(std::clamp(along(std::log(weight),std::log(previous.free_rate_weights[i])),
                                       -free_rate_weight_log_bound,free_rate_weight_log_bound));
        }
        if(dna) {
            double sum=1.;
            for(unsigned i=0;i<3;++i) {
                const double x=std::log(anchor.frequencies[i]/anchor.frequencies[3]);
                const double y=std::log(previous.frequencies[i]/previous.frequencies[3]);
                proposal.frequencies[i]=std::exp(std::clamp(along(x,y),-11.5,11.5));
                sum+=proposal.frequencies[i];
            }
            proposal.frequencies[3]=1.;
            for(double& value:proposal.frequencies) value/=sum;
            for(unsigned i=0;i<5;++i) {
                auto& value=proposal.exchangeabilities[i];
                const double x=along(std::log(value),std::log(previous.exchangeabilities[i]));
                value=std::clamp(std::exp(std::clamp(x,std::log(1e-4),std::log(1e4))),1e-4,1e4);
            }
        }
        auto trial=baseline;
        std::size_t changes=0;
        for(std::size_t i=0;i<trial.nodes.size();++i) {
            auto& node=trial.nodes[i];
            if(!node.parent || !node.length) continue;
            node.length=std::clamp(along(*node.length,previous_lengths[i]),0.,10.);
            if(node.length!=result.tree.nodes[i].length) ++changes;
        }
        const auto outcome=try_step(sequence,result,std::move(proposal),std::move(trial),changes,evaluate,accepted);
        if(outcome!=Step::accepted) return outcome==Step::rejected;
    }
    return true;
}

ParameterEstimator::BackendOwner& ParameterEstimator::BackendOwner::operator=(std::unique_ptr<ReconciliationBackend> value) {
    if(generic_) *generic_=std::move(value);
    else {
        auto* typed=dynamic_cast<UndatedDtl*>(value.get());
        if(value&&!typed) unsupported("Concrete undated ownership cannot receive another backend type");
        value.release();undated_->reset(typed);
    }
    return *this;
}
ParameterEstimator::ParameterEstimator(const ValidationReport& r,std::map<std::string,std::string> m,
    std::string origin,bool ascertainment,bool estimate_eta,SubstitutionParameters& s,
    DtlParameters& p,std::unique_ptr<ReconciliationBackend>& d,SearchModel& model,bool reuse,bool analytic):
    ParameterEstimator(r,std::move(m),std::move(origin),ascertainment,estimate_eta,s,p,BackendOwner(d),model,reuse,analytic) {}
ParameterEstimator::ParameterEstimator(const ValidationReport& r,std::map<std::string,std::string> m,
    std::string origin,bool ascertainment,bool estimate_eta,SubstitutionParameters& s,
    DtlParameters& p,std::unique_ptr<UndatedDtl>& d,SearchModel& model,bool reuse,bool analytic):
    ParameterEstimator(r,std::move(m),std::move(origin),ascertainment,estimate_eta,s,p,BackendOwner(d),model,reuse,analytic) {}
ParameterEstimator::ParameterEstimator(const ValidationReport& r,std::map<std::string,std::string> m,
    std::string origin,bool ascertainment,bool estimate_eta,SubstitutionParameters& s,
    DtlParameters& p,BackendOwner d,SearchModel& model,bool reuse_rate_trials,bool analytic_rates):
    report_(r),mapping_(std::move(m)),origin_(std::move(origin)),ascertainment_(ascertainment),
    estimate_eta_(estimate_eta),substitution_(s),rates_(p),dtl_(d),model_(model),reuse_rate_trials_(reuse_rate_trials),analytic_rates_(analytic_rates) {
    if(analytic_rates_&&(report_.dtl_mode=="dated"||report_.undated_branch_model=="scaled")) unsupported("Analytic rate optimization currently supports constant undated reconciliation only");
    detail::prepare_ml_start(r,s,dtl_?&p:nullptr);
}

void detail::prepare_ml_start(const ValidationReport& r,SubstitutionParameters& s,const DtlParameters* p) {
    const double rate_upper=r.dtl_mode=="dated"?100/r.time->scale:20;
    if(p) for(double x:{p->duplication,p->transfer,p->loss}) if(x>rate_upper) invalid("ML starting rates exceed recorded bounds");
    if(s.kappa<.01||s.kappa>100||(r.alignment.datatype==Datatype::codon && (s.omega<.001 || s.omega>100))||s.invariant_fraction>.99) invalid("ML starting substitution parameters exceed recorded optimization bounds");
    if(r.alignment.datatype==Datatype::dna&&r.model.base!="JC") for(unsigned i=0;i<3;++i) if(std::abs(std::log(s.frequencies[i]/s.frequencies[3]))>11.5) invalid("ML starting frequency logratios must be within [-11.5,11.5]");
    if(r.model.asrv=="free-rate") {
        initialize_free_rate(r.model,s);
        const auto anchor=std::max_element(s.free_rate_rates.begin(),s.free_rate_rates.end());
        const auto index=static_cast<std::size_t>(anchor-s.free_rate_rates.begin());
        // Keep the same category identities across optimizer reconstruction.
        // Only an incoming vector without a usable anchor needs reordering.
        if(s.free_rate_rates.back()==0) {
            std::swap(s.free_rate_rates[index],s.free_rate_rates.back());
            std::swap(s.free_rate_weights[index],s.free_rate_weights.back());
        }
        const double rate_anchor=s.free_rate_rates.back(),weight_anchor=s.free_rate_weights.back();
        for(std::size_t i=0;i<s.free_rate_rates.size();++i) {
            const double rate_ratio=s.free_rate_rates[i]/rate_anchor;
            const double weight_log_ratio=std::log(s.free_rate_weights[i])-std::log(weight_anchor);
            if(!(rate_ratio>=0&&rate_ratio<=free_rate_ratio_bound*(1+1e-12))||
               !(std::abs(weight_log_ratio)<=free_rate_weight_log_bound+1e-12))
                invalid("FreeRate ML start exceeds the relative rate or weight bounds");
        }
        for(double& value:s.free_rate_rates) value/=rate_anchor;
        for(double& value:s.free_rate_weights) value/=weight_anchor;
    }
    if(r.model.base=="GTR") {
        const double anchor=s.exchangeabilities.back();for(double& x:s.exchangeabilities) x/=anchor;
        for(double x:s.exchangeabilities) if(x<1e-4||x>1e4) invalid("ML relative exchangeabilities must be within [0.0001,10000]");
    }
}
std::unique_ptr<ReconciliationBackend> ParameterEstimator::make_dtl(DtlParameters p) const {
    if(dtl_) return dtl_->clone_parameters(p);
    return make_reconciliation(report_,mapping_,p,origin_,ascertainment_);
}
bool ParameterEstimator::fit(const Tree& tree,JointScore& score,std::size_t& evaluations,std::size_t budget) {
    return fit_impl(tree,score,evaluations,budget,false);
}
bool ParameterEstimator::screen_undated_dtl(const Tree& tree,JointScore& score,std::size_t& evaluations,std::size_t budget) {
    return fit_impl(tree,score,evaluations,budget,true);
}
bool ParameterEstimator::fit_reconciliation(const Tree& tree,JointScore& score,std::size_t& evaluations,std::size_t budget) {
    return fit_impl(tree,score,evaluations,budget,false,true);
}
bool ParameterEstimator::fit_impl(const Tree& tree,JointScore& score,std::size_t& evaluations,std::size_t budget,
                                  bool screen_only,bool rates_only) {
    const double rate_scale=report_.dtl_mode=="dated"?report_.time->scale:1;
    const double rate_upper=report_.dtl_mode=="dated"?100:20;
    auto consume=[&]() {if(evaluations>=budget || detail::CpuBudget::expired()) return false;++evaluations;++trials_;progress_poll();return true;};
    // Every parameter trial uses the actual likelihood; infeasible processes are
    // rejected. Numerical failures propagate, rather than becoming dummy scores.
    if(dtl_) {
        TimingScope timing(TimingPhase::dtl_parameter_fit);
        DtlParameters global=rates_;double global_eta=model_.eta;auto global_score=score;
        auto same=[](const DtlParameters& a,const DtlParameters& b) {return a.duplication==b.duplication&&a.transfer==b.transfer&&a.loss==b.loss;};
        // Extinction, hidden propagation and ascertainment do not depend on eta.
        // Keep one backend for consecutive eta trials; its subtree keys include eta.
        DtlParameters cached_rates=rates_;std::unique_ptr<ReconciliationBackend> cached;
        using RateKey=std::array<std::uint64_t,3>;using ScoreKey=std::array<std::uint64_t,4>;
        auto key=[](const DtlParameters& p) {return RateKey{std::bit_cast<std::uint64_t>(p.duplication),std::bit_cast<std::uint64_t>(p.transfer),std::bit_cast<std::uint64_t>(p.loss)};};
        // Numeric backends live only in this fit. Scalar DTL scores may survive
        // branch/Q updates, which do not enter DTL, for the exact same ordered
        // mapped topology. No symmetric reordering or rounded rate/eta keys.
        struct Backend {RateKey key;std::unique_ptr<ReconciliationBackend> value;};
        std::list<Backend> backends;
        if(reuse_rate_trials_) {
            std::string shape;
            auto visit=[&](auto&& self,NodeId id)->void {
                const auto& node=tree.nodes[id];
                if(node.leaf()) shape+=json_string(mapping_.at(node.label));
                else {shape+='(';for(std::size_t i=0;i<node.children.size();++i) {if(i) shape+=',';self(self,node.children[i]);}shape+=')';}
            };
            visit(visit,tree.root);
            if(shape!=rate_topology_) {rate_memo_.clear();rate_topology_=std::move(shape);}
        }
        auto& memo=rate_memo_;
        constexpr std::size_t cache_bytes=4*1024*1024,cache_entries=4,memo_entries=512;
        auto trim=[&]() {
            std::size_t bytes=0;for(const auto& b:backends) bytes+=b.value->working_memory_bytes()+sizeof(Backend)+64;
            while(!backends.empty()&&(bytes>cache_bytes||backends.size()>=cache_entries)) {
                bytes-=backends.back().value->working_memory_bytes()+sizeof(Backend)+64;backends.pop_back();
                ++rate_evictions_;timing_count(TimingCounter::dtl_rate_cache_evictions);
            }
            rate_peak_bytes_=std::max(rate_peak_bytes_,bytes);
        };
        auto evaluate=[&](DtlParameters p,double eta,JointScore& out,std::array<double,4>* gradient=nullptr) {
            if(!consume()) return false;
            out=score;
            const auto rk=key(p);const ScoreKey sk{rk[0],rk[1],rk[2],std::bit_cast<std::uint64_t>(eta)};
            RateMemo value{};bool found=false;
            // The incumbent backend may carry F entries from intervening root/
            // topology scans. Keep its original evaluation path (and floating
            // operand provenance); memoize only cold non-incumbent rate trials.
            const bool memoize=reuse_rate_trials_&&!same(p,rates_);
            if(memoize&&!gradient) {
                const auto hit=memo.find(sk);
                if(hit!=memo.end()) {value=hit->second;found=true;++rate_score_hits_;timing_count(TimingCounter::dtl_rate_score_hits);}
            }
            try {
                if(!found) {
                    const ReconciliationBackend* backend=nullptr;
                    if(same(p,rates_)) {backend=dtl_.get();++backend_reuses_;}
                    else if(!reuse_rate_trials_) {
                        if(cached&&same(p,cached_rates)) {backend=cached.get();++backend_reuses_;}
                        else {cached=make_dtl(p);cached_rates=p;backend=cached.get();++backend_builds_;}
                    } else {
                        if(cached&&same(p,cached_rates)) {++backend_reuses_;}
                        else {
                            auto hit=std::find_if(backends.begin(),backends.end(),[&](const auto& b) {return b.key==rk;});
                            std::unique_ptr<ReconciliationBackend> selected;
                            if(hit!=backends.end()) {selected=std::move(hit->value);backends.erase(hit);++backend_reuses_;++rate_backend_hits_;timing_count(TimingCounter::dtl_rate_backend_hits);}
                            // The active trial slot is the original one-backend
                            // baseline cache, including large models. Only the
                            // additional retired models have the4MiB/3slot cap.
                            if(cached) backends.push_front({key(cached_rates),std::move(cached)});
                            trim();
                            if(selected) cached=std::move(selected);
                            else {cached=make_dtl(p);++backend_builds_;}
                            cached_rates=p;
                        }
                        backend=cached.get();
                    }
                    if(gradient) {const auto g=backend->evaluate_gradient(tree,eta,estimate_eta_);*gradient=g.gradient;++gradient_trials_;value={g.score.log_likelihood,g.score.log_ascertainment_correction,false};}
                    else {
                        // Split cold, positive-transfer trials only. The
                        // incumbent and analytic gradients keep their caches.
                        const bool trial=memoize && p.transfer>0 && tree.nodes.size()>=8191 &&
                            !tree.unrooted && eta>=0 && eta<=1 &&
                            model_.sequence.fit_worker_limit()>=8 && !MemoryBudget::current() &&
                            report_.reconciliation=="DTLX" && report_.dtl_mode=="undated" &&
                            report_.undated_branch_model=="constant" && std::fegetround()==FE_TONEAREST;
                        const auto* u=trial?dynamic_cast<const UndatedDtl*>(backend):nullptr;
                        const auto r=[&] {
                            if(u && u->supports_positive_nni_workers()) {
                                try {
                                    return u->parallel_rate_score(tree,eta,8);
                                } catch(const std::bad_alloc&) {
                                    // The trial owns its temporary rows and all
                                    // workers have joined. Keep the serial path
                                    // available when the team cannot be started.
                                } catch(const std::system_error& error) {
                                    if(error.code()!=std::errc::resource_unavailable_try_again &&
                                       error.code()!=std::errc::not_enough_memory) throw;
                                }
                            }
                            return backend->evaluate(tree,eta);
                        }();
                        value={r.log_likelihood,r.log_ascertainment_correction,false};
                    }
                }
                if(value.infeasible) {++infeasible_;out.reconciliation=negative_infinity;out.objective=negative_infinity;}
                else {
                    out.reconciliation=value.likelihood;out.ascertainment_correction=value.correction;out.parameter_prior=eta_regularization(eta,model_.eta_penalty,model_.eta_precision,model_.eta_center);out.update_objective();
                    if(out.objective>global_score.objective+1e-8) {global=p;global_eta=eta;global_score=out;++updates_;}
                }
            } catch(const Error& e) {
                if(e.code()!=ExitCode::input) throw;
                ++infeasible_;out.reconciliation=negative_infinity;out.objective=negative_infinity;value={0,0,true};
                if(gradient) gradient->fill(std::numeric_limits<double>::quiet_NaN());
            }
            if(reuse_rate_trials_) {
                if(memoize&&!found) {if(memo.size()>=memo_entries) memo.clear();memo.emplace(sk,value);}
                trim(); // Includes cache growth and a lazily allocated LU.
            }
            return true;
        };
        bool complete=true;std::vector<DtlParameters> starts{rates_};
        if(first_) {starts.push_back({.01,reconciliation_has_transfer(report_.reconciliation)?.01:0,.1});starts.push_back({.3,reconciliation_has_transfer(report_.reconciliation)?.1:0,1});}
        if(first_&&report_.dtl_mode=="dated") for(std::size_t j=1;j<starts.size();++j) {starts[j].duplication/=report_.time->scale;starts[j].transfer/=report_.time->scale;starts[j].loss/=report_.time->scale;}
        std::vector<double> eta_starts{model_.eta,.2,.5};
        if(first_&&estimate_eta_&&model_.eta_hint) {
            bool duplicate=false;
            for(std::size_t i=0;i<starts.size();++i) if(same(starts[i],rates_)&&eta_starts[i]==*model_.eta_hint) duplicate=true;
            if(!duplicate) {starts.push_back(rates_);eta_starts.push_back(*model_.eta_hint);}
        }
        if(screen_only) {
            // Positive starts keep D, T and L possible during the following topology search.
            // The native feasibility check and exact conditional score decide which to retain.
            starts={{.25,.05,.1},{.4,.001,.2},{.025,.025,.1}};
        }
        for(std::size_t start_index=0;start_index<starts.size();++start_index) {
            auto p=starts[start_index];
            double eta=estimate_eta_&&first_&&!screen_only?eta_starts[start_index]:model_.eta;JointScore local=score;
            if(!evaluate(p,eta,local)) {complete=false;break;}
            if(screen_only) continue;
            if(start_index==3) ++eta_hint_starts_;
            std::vector<unsigned> dimensions{0,2};if(reconciliation_has_transfer(report_.reconciliation)) dimensions.insert(dimensions.begin()+1,1);
            std::vector<double> simplex_start;for(auto axis:dimensions) simplex_start.push_back(std::log1p(rate(p,axis)*rate_scale));
            const double eta_scale=std::log1p(rate_upper);
            if(estimate_eta_) simplex_start.push_back(eta*eta_scale);
            JointScore simplex_score=local;
            auto objective=[&](const auto& x,double& f) {
                auto q=p;for(std::size_t i=0;i<dimensions.size();++i) rate(q,dimensions[i])=std::expm1(x[i])/rate_scale;JointScore s;
                if(!evaluate(q,estimate_eta_?x.back()/eta_scale:eta,s)) return false;f=s.objective;if(f>simplex_score.objective) simplex_score=s;return true;
            };
            auto gradient=[&](const auto& x,double& f,std::vector<double>& g) {
                auto q=p;for(std::size_t i=0;i<dimensions.size();++i) rate(q,dimensions[i])=std::expm1(x[i])/rate_scale;JointScore s;std::array<double,4> raw{};
                const double trial_eta=estimate_eta_?x.back()/eta_scale:eta;
                if(!evaluate(q,trial_eta,s,&raw)) return false;f=s.objective;if(f>simplex_score.objective) simplex_score=s;
                g.clear();for(auto axis:dimensions) g.push_back(raw[axis]*(1+rate(q,axis)));
                if(estimate_eta_) g.push_back((raw[3]-model_.eta_penalty-2*model_.eta_precision*(trial_eta-model_.eta_center))/eta_scale);
                return true;
            };
            const auto simplex=analytic_rates_?maximize_quasi_newton(simplex_start,local.objective,
                std::vector<double>(simplex_start.size(),0),std::vector<double>(simplex_start.size(),std::log1p(rate_upper)),objective,60,gradient)
                :maximize_simplex(simplex_start,local.objective,0,std::log1p(rate_upper),objective);
            for(std::size_t i=0;i<dimensions.size();++i) rate(p,dimensions[i])=std::expm1(simplex.x[i])/rate_scale;
            if(estimate_eta_) eta=simplex.x.back()/eta_scale;local=simplex_score;
            if(!simplex.complete) {complete=false;break;}
            for(unsigned pass=0;pass<5;++pass) {
                const double before=local.objective;
                for(unsigned axis=0;axis<3;++axis) {
                    if(axis==1&&!reconciliation_has_transfer(report_.reconciliation)) continue;
                    JointScore selected=local;
                    auto trial=[&](double x,double& f) {auto q=p;rate(q,axis)=std::expm1(x)/rate_scale;JointScore s;if(!evaluate(q,eta,s)) return false;f=s.objective;if(f>selected.objective) selected=s;return true;};
                    const auto best=maximize_bounded(0,std::log1p(rate_upper),std::log1p(rate(p,axis)*rate_scale),local.objective,trial,2e-5,40);
                    rate(p,axis)=std::expm1(best.x)/rate_scale;local=selected;
                    if(!best.complete) {complete=false;break;}
                }
                if(!complete) break;
                if(estimate_eta_) {
                    JointScore selected=local;
                    auto trial=[&](double x,double& f) {JointScore s;if(!evaluate(p,x,s)) return false;f=s.objective;if(f>selected.objective) selected=s;return true;};
                    // Coupled simplex starts handle T/eta ridges. Brent also
                    // tests the exact zero and one boundaries on every pass.
                    const auto best=maximize_bounded(0,1,eta,local.objective,trial,2e-5,40);
                    eta=best.x;local=selected;if(!best.complete) complete=false;
                }
                if(!complete||!(local.objective>before+1e-5)) break;
            }
            if(!complete) break;
        }
        if(!same(global,rates_)) {
            const auto selected=std::find_if(backends.begin(),backends.end(),[&](const auto& b) {return b.key==key(global);});
            if(reuse_rate_trials_&&selected!=backends.end()) dtl_=std::move(selected->value);
            else if(cached&&same(global,cached_rates)) dtl_=std::move(cached);
            else {backends.clear();cached.reset();dtl_=make_dtl(global);++backend_builds_;}
        }
        rates_=global;model_.eta=global_eta;score=global_score;model_.reconciliation=dtl_.get();
        if(!complete) return false;
        // This estimator travels with the retained snapshot when an
        // alternate start is accepted or rolled back.
        if(estimate_eta_ && !screen_only) eta_fitted_=true;
    }
    if(screen_only) return true;
    if(rates_only) {first_=false;return true;}
    const bool complete=fit_sequence(tree,score,evaluations,budget);first_=false;return complete;
}
bool ParameterEstimator::screen_model_start(const Tree& tree,JointScore& best,std::size_t& evaluations,
                                            std::size_t budget,StartScreen& screen) {
    TimingScope timing(TimingPhase::sequence_parameter_fit);
    // The imported state has already been scored on this tree. Reconciliation
    // and every branch are shared, so only the sequence likelihood changes.
    const auto imported=substitution_;
    SubstitutionParameters ordinary;
    const auto& model=report_.model;
    initialize_free_rate(model,ordinary);
    if(model.asrv=="free-rate") {
        const double anchor=ordinary.free_rate_rates.back();
        for(double& r:ordinary.free_rate_rates) r/=anchor;
        for(double& w:ordinary.free_rate_weights) w=1.;
    }
    screen.external=best.sequence;
    auto install=[&](const SubstitutionParameters& p) {
        model_.sequence.set_substitution(make_substitution(model,report_.alignment.datatype,p));
    };
    auto trial=[&](SubstitutionParameters candidate,bool external) {
        if(evaluations>=budget || detail::CpuBudget::expired()) return false;
        ++evaluations;++trials_;++screen.trials;progress_poll();
        install(candidate);
        const double value=model_.sequence.evaluate(tree);
        auto& peak=external?screen.external:screen.ordinary;
        if(!peak || value>*peak) peak=value;
        if(value>best.sequence) {
            best.sequence=value;
            best.update_objective();
            substitution_=std::move(candidate);
            screen.used_external=external;
            ++updates_;
        }
        return true;
    };
    auto compare=[&]() {
        if(!trial(ordinary,false)) return false;
        // Compare two nearby spreads per start, preserving weight/rate
        // identities and the optimizer's final unit-rate anchor.
        for(double power:{.75,1.25}) for(bool external:{true,false}) {
            auto candidate=external?imported:ordinary;
            if(model.asrv=="gamma")
                candidate.gamma_shape=std::clamp(candidate.gamma_shape/(power*power),.01,100.);
            else for(double& r:candidate.free_rate_rates) r=std::pow(r,power);
            if(!trial(std::move(candidate),external)) return false;
        }
        return true;
    };
    screen.complete=compare();
    install(substitution_);
    return screen.complete;
}

bool ParameterEstimator::screen_gtr_start(const Tree& tree,JointScore& best,std::size_t& evaluations,std::size_t budget) {
    if(report_.alignment.datatype!=Datatype::dna || report_.model.base!="GTR") return true;
    if(evaluations>=budget || detail::CpuBudget::expired()) return false;
    TimingScope timing(TimingPhase::sequence_parameter_fit);
    auto candidate=substitution_;
    if(!estimate_sister_gtr(tree,report_.alignment,candidate)) return !detail::CpuBudget::expired();
    if(detail::CpuBudget::expired()) return false;
    if(candidate.exchangeabilities==substitution_.exchangeabilities && candidate.frequencies==substitution_.frequencies) return true;
    ++evaluations;++trials_;progress_poll();
    auto install=[&](const SubstitutionParameters& parameters) {
        model_.sequence.set_substitution(make_substitution(report_.model,report_.alignment.datatype,parameters));
    };
    install(candidate);
    auto trial=best;
    trial.sequence=model_.sequence.evaluate(tree);
    trial.update_objective();
    if(trial.objective>best.objective) {
        best=trial;
        substitution_=std::move(candidate);
        ++updates_;
    } else install(substitution_);
    return true;
}
bool ParameterEstimator::fit_sequence(const Tree& tree,JointScore& score,std::size_t& evaluations,std::size_t budget) {
    return fit_sequence(tree,score,evaluations,budget,false);
}
bool ParameterEstimator::fit_sequence(const Tree& tree,JointScore& score,std::size_t& evaluations,std::size_t budget,bool initial_r4_fit) {
    return fit_sequence(tree,score,evaluations,budget,initial_r4_fit,initial_r4_fit);
}
bool ParameterEstimator::fit_sequence(const Tree& tree,JointScore& score,std::size_t& evaluations,std::size_t budget,
                                      bool initial_r4_fit,bool screen_r4_starts) {
    TimingScope timing(TimingPhase::sequence_parameter_fit);
#if defined(__linux__)
    CompactFitAffinity affinity(initial_r4_fit && std::getenv("AIOI_FIT_COMPACT"));
#endif
    SequenceLikelihood::FixedModelFit fixed(model_.sequence, tree, report_.model, !detail::CpuBudget::cpu_limited(), initial_r4_fit);
    auto consume=[&]() {if(evaluations>=budget || detail::CpuBudget::expired()) return false;++evaluations;++trials_;progress_poll();return true;};
    // Sequence likelihood is independent of reconciliation parameters. Updating
    // Q/ASRV invalidates every transition matrix before the next pruning pass.
    // Retain every strictly better evaluated state. Convergence and update-count
    // tolerances must not discard the best sampled parameter state.
    struct Coordinate {std::string name;double low,high;std::function<double(const SubstitutionParameters&)> get;std::function<void(SubstitutionParameters&,double)> set;};
    std::vector<Coordinate> axes;
    if(report_.alignment.datatype==Datatype::dna&&report_.model.base!="JC") for(unsigned i=0;i<3;++i) axes.push_back({"frequency_logratio",-11.5,11.5,
        [i](const auto& p) {return std::log(p.frequencies[i]/p.frequencies[3]);},
        [i](auto& p,double x) {p.frequencies[i]=std::exp(x)*p.frequencies[3];double sum=0;for(double f:p.frequencies) sum+=f;for(double& f:p.frequencies) f/=sum;}});
    // exp(log(upper)) can round above upper. Keep internally generated states
    // inside the same strict bounds checked when an estimator is reconstructed.
    if(report_.alignment.datatype==Datatype::codon) axes.push_back({"omega",std::log(.001),std::log(100.),[](const auto& p){return std::log(p.omega);},[](auto& p,double x){p.omega=std::clamp(std::exp(x),.001,100.);}});
    if(report_.model.base=="HKY" || report_.alignment.datatype==Datatype::codon) axes.push_back({"kappa",std::log(.01),std::log(100),[](const auto& p) {return std::log(p.kappa);},[](auto& p,double x) {p.kappa=std::clamp(std::exp(x),.01,100.);}});
    if(report_.model.base=="GTR") for(unsigned i=0;i<5;++i) axes.push_back({"exchangeability",std::log(1e-4),std::log(1e4),[i](const auto& p) {return std::log(p.exchangeabilities[i]);},[i](auto& p,double x) {p.exchangeabilities[i]=std::clamp(std::exp(x),1e-4,1e4);}});
    if(report_.model.asrv=="gamma") axes.push_back({"gamma_shape",std::log(.01),std::log(100),[](const auto& p) {return std::log(p.gamma_shape);},[](auto& p,double x) {p.gamma_shape=std::clamp(std::exp(x),.01,100.);}});
    if(report_.model.asrv=="free-rate") {
        for(std::size_t i=0;i+1<substitution_.free_rate_rates.size();++i) {
            axes.push_back({"free_rate_log1p_ratio",0,std::log1p(free_rate_ratio_bound),
                [i](const auto& p) {return std::log1p(p.free_rate_rates[i]);},
                [i](auto& p,double x) {p.free_rate_rates[i]=std::clamp(std::expm1(x),0.,free_rate_ratio_bound);}});
            axes.push_back({"free_rate_weight_logratio",-free_rate_weight_log_bound,free_rate_weight_log_bound,
                [i](const auto& p) {return std::log(p.free_rate_weights[i]);},
                [i](auto& p,double x) {p.free_rate_weights[i]=std::exp(x);}});
        }
    }
    if(report_.model.invariant) axes.push_back({"invariant_fraction",0,.99,[](const auto& p) {return p.invariant_fraction;},[](auto& p,double x) {p.invariant_fraction=x;}});
    // Codon composition and generator family are fixed for this entire fit.
    // Only kappa and omega can change its eigensystem. Start with no key, so
    // even a fit on a reconstructed estimator first installs its own model.
    std::optional<std::pair<double,double>> installed_codon;
    auto install=[&](const SubstitutionParameters& p) {
        TimingScope timing(TimingPhase::fit_install);
        const auto key=std::pair{p.kappa,p.omega};
        if(installed_codon && *installed_codon==key) {
            model_.sequence.update_site_categories(report_.model,p);
        } else if(report_.alignment.datatype==Datatype::codon) {
            model_.sequence.set_substitution(make_substitution(report_.model,report_.alignment.datatype,p));
            installed_codon=key;
        } else {
            fixed.install(make_substitution(report_.model,report_.alignment.datatype,p));
        }
    };
    if(screen_r4_starts) {
        // The ordinary start spans widely separated rates. Test two narrower
        // spreads on the same branch lengths before taking finite differences.
        auto candidate=substitution_;
        candidate.free_rate_weights.assign(4,1.);
        for(double step:{.05,.005}) {
            if(!consume()) {install(substitution_);return false;}
            const double anchor=1+3*step;
            candidate.free_rate_rates={(1-3*step)/anchor,(1-step)/anchor,(1+step)/anchor,1.};
            install(candidate);
            auto trial=score;
            trial.sequence=fixed.evaluate();
            trial.update_objective();
            if(trial.objective>score.objective) {
                score=trial;
                substitution_=candidate;
                ++updates_;
            }
        }
        install(substitution_);
    }
    if(axes.size()>1) {
        const auto original=substitution_;auto best_parameters=original;auto best_score=score;
        std::vector<double> x,low,high;for(const auto& axis:axes) {x.push_back(axis.get(original));low.push_back(axis.low);high.push_back(axis.high);}
        auto parameters_at=[&](const auto& values) {
            auto candidate=original;
            for(std::size_t i=0;i<axes.size();++i) axes[i].set(candidate,values[i]);
            return candidate;
        };
        auto accept=[&](const SubstitutionParameters& candidate,double sequence) {
            auto tested=score;
            tested.sequence=sequence;
            tested.update_objective();
            if(tested.objective>best_score.objective) {
                best_parameters=candidate;
                best_score=tested;
            }
            return tested.objective;
        };
        auto trial=[&](const auto& values,double& f) {
            if(!consume()) return false;
            const auto candidate=parameters_at(values);
            install(candidate);
            f=accept(candidate,fixed.evaluate());
            return true;
        };
        DifferenceBatch differences;
        const auto* batch_setting=std::getenv("AIOI_FIT_TRIALS");
        const bool explicit_batch=screen_r4_starts && batch_setting;
        const unsigned requested=explicit_batch ? (std::string_view(batch_setting)=="4" ? 4u : 2u)
                                                : fixed.default_trial_width(screen_r4_starts);
        // An imported initial fit can skip screening while retaining initial GTR scaling.
        const bool warm_pair=!requested && !batch_setting && !initial_r4_fit && !screen_r4_starts &&
            evaluations<budget && budget-evaluations>=2 && report_.reconciliation=="DTLX" &&
            fixed.can_pair_warm_trials();
        if((requested || warm_pair) && !MemoryBudget::current() && !detail::CpuBudget::cpu_limited()) {
            differences=[&,requested,warm_pair](const auto& points,std::size_t first) {
                std::vector<double> scores;
                if(detail::CpuBudget::expired() || budget-evaluations<2) return scores;
                const auto width=fixed.trial_width(requested,warm_pair);
                const auto count=2*(std::min({width,points.size()-first,budget-evaluations})/2);
                if(count==0) return scores;
                std::vector<SubstitutionParameters> candidates;
                std::vector<Substitution> models;
                candidates.reserve(count);
                models.reserve(count);
                for(std::size_t i=0;i<count;++i) {
                    candidates.push_back(parameters_at(points[first+i]));
                    models.push_back(make_substitution(report_.model,report_.alignment.datatype,candidates.back()));
                }
                scores.resize(count);
                if(!fixed.evaluate_trials(models,scores)) return std::vector<double>{};
                for(std::size_t i=0;i<count;++i) {
                    if(!consume()) { scores.resize(i-i%2); break; }
                    scores[i]=accept(candidates[i],scores[i]);
                    if(i%2 && !(std::isfinite(scores[i-1]) && std::isfinite(scores[i]))) {
                        scores.resize(i+1);
                        break;
                    }
                }
                return scores;
            };
        }
        const auto best=maximize_quasi_newton(x,score.objective,low,high,trial,60,{},differences);
        if(best_score.objective>score.objective+1e-8) ++updates_;
        substitution_=best_parameters;score=best_score;install(substitution_);
        if(!best.complete) return false;
    }
    // Compare scalar GTR trials with an incumbent scored under the
    // same per-node normalization. Charge this evaluation to the fit.
    const bool refine_weights=fixed.begin_scalar_refinement();
    if(refine_weights) {
        if(!consume()) return false;
        score.sequence=fixed.evaluate();
        score.update_objective();
    }
    TimingScope scalar_timing(TimingPhase::fit_scalar);
    for(unsigned pass=0;pass<1;++pass) {
        const double before=score.objective;
        for(const auto& axis:axes) {
            const auto original=substitution_;auto best_parameters=original;auto best_score=score;
            auto trial=[&](double x,double& f) {
                if(!consume()) return false;
                auto candidate=original;axis.set(candidate,x);install(candidate);
                auto s=score;s.sequence=fixed.evaluate();s.update_objective();f=s.objective;
                if(f>best_score.objective) {best_parameters=candidate;best_score=s;}return true;
            };
            const auto best=maximize_bounded(axis.low,axis.high,axis.get(original),score.objective,trial,2e-5,40);
            if(best_score.objective>score.objective+1e-8) ++updates_;
            substitution_=best_parameters;score=best_score;install(substitution_);
            if(!best.complete) return false;
        }
        if(!(score.objective>before+1e-5)) break;
    }
    if(refine_weights) {
        // All four rates share a normalization factor. Coordinate steps
        // can stall even when a joint change of the weights improves it.
        const auto original=substitution_;
        auto best_parameters=original;
        auto best_score=score;
        std::vector<double> x,low,high;
        for(std::size_t i=0;i+1<original.free_rate_weights.size();++i) {
            x.push_back(std::log(original.free_rate_weights[i]));
            low.push_back(-free_rate_weight_log_bound);
            high.push_back(free_rate_weight_log_bound);
        }
        auto trial=[&](const auto& values,double& f) {
            if(!consume()) return false;
            auto candidate=original;
            for(std::size_t i=0;i<values.size();++i) candidate.free_rate_weights[i]=std::exp(values[i]);
            install(candidate);
            auto tested=score;
            tested.sequence=fixed.evaluate();
            tested.update_objective();
            f=tested.objective;
            if(f>best_score.objective) {best_parameters=candidate;best_score=tested;}
            return true;
        };
        const auto best=maximize_quasi_newton(x,score.objective,low,high,trial,16);
        if(best_score.objective>score.objective+1e-8) ++updates_;
        substitution_=best_parameters;score=best_score;install(substitution_);
        if(!best.complete) return false;
    }
    return true;
}
std::string ParameterEstimator::diagnostics(const Tree& tree) { return diagnostics(tree,1); }
std::string ParameterEstimator::diagnostics(const Tree& tree,unsigned requested_workers) {
    return diagnostics_impl(tree,requested_workers,false);
}
std::string detail::cli_parameter_diagnostics(ParameterEstimator& estimator,const Tree& tree,unsigned workers,unsigned* workers_used) {
    return estimator.diagnostics_impl(tree,workers,true,workers_used);
}
std::string ParameterEstimator::diagnostics_impl(const Tree& tree,unsigned requested_workers,bool split_cli_eta,unsigned* workers_used) {
    if(!requested_workers) invalid("A positive diagnostic worker count is required");
    const auto workers=detail::postsearch_diagnostic_workers(requested_workers,
        MemoryBudget::current()!=nullptr,report_.dtl_mode=="undated" && report_.undated_branch_model=="constant",
        report_.reconciliation,model_.eta,report_.alignment.masks.size(),report_.species_tree.nodes.size());
    if(workers_used) *workers_used=workers;
    const double rate_upper=report_.dtl_mode=="dated"?100/report_.time->scale:20;
    TimingScope timing(TimingPhase::parameter_diagnostics);
    std::ostringstream out;out<<std::setprecision(17);
    out<<"{\"optimizer\":\"coupled_rates_eta_simplex_brent_and_projected_DNA_BFGS\",\"global_optimum_certified\":false,\"prior\":{\"kind\":"<<json_string(model_.eta_hint?"explicit_linear_plus_empirical_quadratic_eta_penalty":"explicit_linear_eta_penalty")<<",\"lambda\":"<<model_.eta_penalty<<",\"normalization_constant_included\":false},\"eta_hint_starts\":"<<eta_hint_starts_<<",\"eta_precision\":"<<model_.eta_precision<<",\"eta_center\":"<<model_.eta_center<<",\"trials\":"<<trials_<<",\"DTL_backend_builds\":"<<backend_builds_<<",\"DTL_backend_reuses\":"<<backend_reuses_<<",\"DTL_rate_score_reuses\":"<<rate_score_hits_<<",\"DTL_rate_backend_hits\":"<<rate_backend_hits_<<",\"DTL_rate_cache_evictions\":"<<rate_evictions_<<",\"DTL_rate_cache_peak_accounted_bytes\":"<<rate_peak_bytes_<<",\"DTL_rate_cache_entry_limit\":4,\"DTL_rate_retired_entry_limit\":3,\"DTL_rate_active_backend_excluded_from_byte_cap\":true,\"DTL_rate_cache_accounting_limit_bytes\":4194304,\"DTL_rate_score_entry_limit\":512,\"improving_trials\":"<<updates_<<",\"infeasible_trials\":"<<infeasible_<<",\"bounds\":{"<<json_string(report_.dtl_mode=="dated"?"rates_per_internal_time":"undated_propensities")<<":[0,"<<(report_.dtl_mode=="dated"?100:20)<<"],\"eta\":[0,1],\"frequency_logratios_to_T\":[-11.5,11.5],\"relative_GTR_exchangeabilities\":[0.0001,10000],\"GTR_GT_anchor\":1,\"kappa\":[0.01,100],"<<(report_.alignment.datatype==Datatype::codon?"\"omega\":[0.001,100],":"")<<"\"gamma_shape\":[0.01,100],\"invariant_fraction\":[0,0.99]},\"conditional_slices\":[";
    const double boundary_scale=report_.dtl_mode=="dated"?report_.time->scale:1;
    auto points_for=[&](unsigned axis,double estimate) {
        std::vector<double> points=axis==3?std::vector<double>{0,.05,.2,.5,1,estimate}:std::vector<double>{0,.01,.1,1,5,20,estimate};
        if(axis!=3&&report_.dtl_mode=="dated") {points={0,.01/report_.time->scale,.1/report_.time->scale,1/report_.time->scale,5/report_.time->scale,100/report_.time->scale,estimate};}
        std::sort(points.begin(),points.end());points.erase(std::unique(points.begin(),points.end()),points.end());return points;
    };
    struct DiagnosticPoint {
        unsigned axis;
        double value;
        DtlParameters candidate;
        double score=std::numeric_limits<double>::quiet_NaN();
        std::exception_ptr error{};
    };
    std::vector<DiagnosticPoint> changed_points;
    std::array<DiagnosticPoint,8> fitted_points{};
    std::unique_ptr<ReconciliationBackend> eta_clone;
    if(split_cli_eta && workers==4 && estimate_eta_ && report_.reconciliation=="DTLX" &&
       report_.alignment.masks.size()==10'000 && report_.species_tree.nodes.size()==1999 &&
       report_.model.asrv=="free-rate" && report_.model.categories==4 && !report_.model.invariant &&
       (report_.model.base=="GTR" || report_.model.base=="LG") &&
       dtl_ && typeid(*dtl_.get())==typeid(UndatedDtl) && std::fegetround()==FE_TONEAREST) {
        // The optional private lane must not perturb the main thread when it
        // is constructed, including on resource refusal before any scoring.
        std::fenv_t environment{};
        if(std::fegetenv(&environment)==0) {
            const int saved_errno=errno;
            try {
                eta_clone=make_dtl(rates_);
            } catch(...) {
                // Only the speculative clone failed; use the ordinary schedule.
            }
            std::fesetenv(&environment);
            errno=saved_errno;
        }
    }
    const bool split_zero_eta=eta_clone && model_.eta==0;
    std::vector<DiagnosticPoint> eta_points;
    if(eta_clone && model_.eta>0)
        for(double eta:points_for(3,model_.eta)) eta_points.push_back({3,eta,rates_});
    if(workers>1 && dtl_) {
        for(unsigned axis=0;axis<3;++axis) {
            if(axis==1 && !reconciliation_has_transfer(report_.reconciliation)) continue;
            auto base=rates_;const double est=rate(base,axis);
            for(double x:points_for(axis,est)) {
                if(x==est) continue;
                auto candidate=base;rate(candidate,axis)=x;
                changed_points.push_back({axis,x,candidate});
            }
        }
        std::atomic<std::size_t> next=0;
#if defined(__linux__) && defined(__aarch64__) && defined(__GNUC__) && !defined(__clang__) && \
    __GNUC__==13 && defined(NDEBUG) && defined(__OPTIMIZE__) && !defined(__FAST_MATH__)
        const bool parallel_transfer=split_cli_eta && requested_workers>=8 && workers==4 &&
            report_.reconciliation=="DTLX" && rates_.transfer==0 && model_.eta>0 &&
            report_.alignment.masks.size()==10'000 && report_.species_tree.nodes.size()==1999 &&
            report_.model.asrv=="free-rate" && report_.model.categories==4 && !report_.model.invariant &&
            (report_.model.base=="GTR" || report_.model.base=="LG") && std::fegetround()==FE_TONEAREST;
        std::atomic<unsigned> active_transfer=0,peak_transfer=0;
#endif
        auto score_changed=[&] {
            for(;;) {
                const auto i=next.fetch_add(1,std::memory_order_relaxed);
                if(i>=changed_points.size()) break;
                auto& test=changed_points[i];
                try {
                    const auto generation=make_dtl(test.candidate);
#if defined(__linux__) && defined(__aarch64__) && defined(__GNUC__) && !defined(__clang__) && \
    __GNUC__==13 && defined(NDEBUG) && defined(__OPTIMIZE__) && !defined(__FAST_MATH__)
                    if(parallel_transfer && test.axis==1 && test.candidate.transfer>0) {
                        if(const auto* undated=dynamic_cast<const UndatedDtl*>(generation.get())) {
                            const auto count=active_transfer.fetch_add(1,std::memory_order_relaxed)+1;
                            struct ReturnSlot {
                                std::atomic<unsigned>& used;
                                ~ReturnSlot() {used.fetch_sub(1,std::memory_order_relaxed);}
                            } slot{active_transfer};
                            try {
                                test.score=undated->parallel_rate_score(tree,model_.eta,2).log_likelihood;
                                auto peak=peak_transfer.load(std::memory_order_relaxed);
                                while(peak<count && !peak_transfer.compare_exchange_weak(peak,count,std::memory_order_relaxed)) {}
                                continue;
                            } catch(const std::bad_alloc&) {
                                // The optional schedule owns its rows. Retry with
                                // the ordinary scorer after the workers have joined.
                            } catch(const std::system_error& error) {
                                if(error.code()!=std::errc::resource_unavailable_try_again &&
                                   error.code()!=std::errc::not_enough_memory) throw;
                            }
                        }
                    }
#endif
                    test.score=generation->evaluate(tree,model_.eta).log_likelihood;
                } catch(const Error& e) {
                    if(e.code()!=ExitCode::input) test.error=std::current_exception();
                } catch(...) { test.error=std::current_exception(); }
            }
        };
        const auto inside=InsideCacheBudget::current();
        auto* session=TimingSession::current();
        std::vector<TimingSession::WorkerMetrics> metrics(workers-1);
        std::vector<std::jthread> pool;
        const auto spawn=[&](unsigned index,auto score) {
            pool.emplace_back([&,index,score] {
                InsideCacheBudget inside_budget(inside);
                TimingSession worker(session!=nullptr);
                score();
                if(session) metrics[index]=worker.worker_metrics();
            });
        };
        const auto score_fitted=[&](const ReconciliationBackend& generation,std::span<DiagnosticPoint> points) {
            for(auto& point:points) {
                try {
                    point.score=generation.evaluate(tree,point.value).log_likelihood;
                } catch(const Error& error) {
                    if(error.code()!=ExitCode::input) point.error=std::current_exception();
                } catch(...) { point.error=std::current_exception(); }
                if(point.error) return false;
            }
            return true;
        };
        if(split_zero_eta) {
            constexpr std::array<double,8> eta_values{0,0,0,0,.05,.2,.5,1};
            for(std::size_t i=0;i<fitted_points.size();++i) fitted_points[i].value=eta_values[i];
            const std::span points(fitted_points);
            spawn(0,score_changed);
            spawn(1,score_changed);
            spawn(2,[&,points]{score_fitted(*eta_clone,points.subspan(4,2));});
            if(score_fitted(*dtl_.get(),points.first(4))) score_fitted(*dtl_.get(),points.last(2));
            pool.clear();
            eta_clone.reset();
        } else if(!eta_points.empty()) {
            // The positive-eta slice has its own backend and can run while
            // the remaining lanes construct and score changed-rate backends.
            for(unsigned w=1;w+1<workers;++w) spawn(w-1,score_changed);
            spawn(workers-2,[&]{score_fitted(*eta_clone,eta_points);});
            score_changed();
            pool.clear();
            eta_clone.reset();
        } else {
            for(unsigned w=1;w<workers;++w) spawn(w-1,score_changed);
            score_changed();
            pool.clear();
        }
        if(session) for(const auto& metric:metrics) session->merge_worker(metric,workers);
#if defined(__linux__) && defined(__aarch64__) && defined(__GNUC__) && !defined(__clang__) && \
    __GNUC__==13 && defined(NDEBUG) && defined(__OPTIMIZE__) && !defined(__FAST_MATH__)
        if(workers_used) *workers_used=workers+peak_transfer.load(std::memory_order_relaxed);
#endif
    }
    std::size_t next_changed=0,next_fitted=0;
    bool comma=false;
    if(dtl_) for(unsigned axis=0;axis<4;++axis) {
        if((axis==1&&!reconciliation_has_transfer(report_.reconciliation))||(axis==3&&!estimate_eta_)) continue;
        if(comma) out<<",";comma=true;
        const char* name=axis==0?"duplication":axis==1?"transfer":axis==2?"loss":"eta";
        auto p=rates_;const double estimate=axis==3?model_.eta:rate(p,axis),upper=axis==3?1:rate_upper;
        out<<"{\"parameter\":"<<json_string(name)<<",\"estimate\":"<<estimate<<",\"at_lower_bound\":"<<(estimate*(axis==3?1:boundary_scale)<=1e-5?"true":"false")<<",\"at_upper_bound\":"<<((upper-estimate)*(axis==3?1:boundary_scale)<=1e-3?"true":"false")<<",\"points\":[";
        const auto points=points_for(axis,estimate);bool pc=false;
        for(double x:points) {
            if(pc) out<<",";pc=true;auto candidate=rates_;double eta=model_.eta;if(axis==3) eta=x;else rate(candidate,axis)=x;
            out<<"{\"value\":"<<x<<",\"log_reconciliation\":";
            ++profiles_;
            if(workers>1 && axis<3 && x!=estimate) {
                const auto& point=changed_points.at(next_changed++);
                if(point.axis!=axis || point.value!=x) throw std::logic_error("Diagnostic point ordering changed");
                if(point.error) std::rethrow_exception(point.error);
                if(std::isfinite(point.score)) out<<point.score;else out<<"null";
                out<<"}";continue;
            }
            if(split_zero_eta || (axis==3 && !eta_points.empty())) {
                const auto& point=split_zero_eta ? fitted_points.at(next_fitted++) : eta_points.at(next_fitted++);
                if(point.error) std::rethrow_exception(point.error);
                if(axis==3 && point.value!=x) throw std::logic_error("Fitted diagnostic point ordering changed");
                if(std::isfinite(point.score)) out<<point.score;else out<<"null";
                out<<"}";
                continue;
            }
            try {std::unique_ptr<ReconciliationBackend> changed;const ReconciliationBackend* backend=dtl_.get();if(candidate.duplication!=rates_.duplication||candidate.transfer!=rates_.transfer||candidate.loss!=rates_.loss) {changed=make_dtl(candidate);backend=changed.get();}const double ll=backend->evaluate(tree,eta).log_likelihood;if(std::isfinite(ll)) out<<ll;else out<<"null";}catch(const Error& e) {if(e.code()!=ExitCode::input) throw;out<<"null";}out<<"}";
        }
        out<<"]}";
    }
    out<<"],\"DNA_boundary_axes\":[";bool bc=false;
    auto boundary=[&](const std::string& name,double x,double low,double high) {if(x>low+1e-3*(high-low)&&x<high-1e-3*(high-low)) return;if(bc) out<<",";bc=true;out<<json_string(name);};
    if(report_.alignment.datatype==Datatype::dna&&report_.model.base!="JC") for(unsigned i=0;i<3;++i) boundary("frequency_logratio_"+std::to_string(i),std::log(substitution_.frequencies[i]/substitution_.frequencies[3]),-11.5,11.5);
    if(report_.alignment.datatype==Datatype::codon) boundary("omega",std::log(substitution_.omega),std::log(.001),std::log(100.));
    if(report_.model.base=="HKY" || report_.alignment.datatype==Datatype::codon) boundary("kappa",std::log(substitution_.kappa),std::log(.01),std::log(100));
    if(report_.model.base=="GTR") for(unsigned i=0;i<5;++i) boundary("exchangeability_"+std::to_string(i),std::log(substitution_.exchangeabilities[i]),std::log(1e-4),std::log(1e4));
    if(report_.model.asrv=="gamma") boundary("gamma_shape",std::log(substitution_.gamma_shape),std::log(.01),std::log(100));
    if(report_.model.invariant) boundary("invariant_fraction",substitution_.invariant_fraction,0,.99);
    out<<"],\"diagnostic_evaluations\":"<<profiles_<<",\"slice_kind\":\"other_parameters_and_tree_fixed_not_profile_likelihood_or_confidence_intervals\",\"analytic_rate_optimizer\":"<<(analytic_rates_?"true":"false")<<",\"analytic_gradient_trials\":"<<gradient_trials_;
    if(report_.model.asrv=="free-rate") {
        const auto& rates=substitution_.free_rate_rates;
        const auto& weights=substitution_.free_rate_weights;
        const double fastest=*std::max_element(rates.begin(),rates.end());
        const double total_weight=std::accumulate(weights.begin(),weights.end(),0.);
        auto sorted=rates;
        std::sort(sorted.begin(),sorted.end());
        const bool near_zero=sorted.front()<=1e-6*fastest;
        const bool tied=std::adjacent_find(sorted.begin(),sorted.end(),[&](double a,double b){
            return b-a<=1e-6*fastest;
        })!=sorted.end();
        out<<",\"free_rate\":{\"relative_rate_upper\":"<<free_rate_ratio_bound
           <<",\"weight_log_ratio_bound\":"<<free_rate_weight_log_bound
           <<",\"min_variable_weight\":"<<*std::min_element(weights.begin(),weights.end())/total_weight
           <<",\"near_zero_rate\":"<<(near_zero?"true":"false")
           <<",\"near_tied_rates\":"<<(tied?"true":"false")
           <<",\"zero_rate_overlaps_invariant_component\":"<<(report_.model.invariant&&near_zero?"true":"false")
           <<",\"boundary_axes\":[";
        bool separator=false;
        auto mark=[&](const std::string& axis) {
            if(separator) out<<",";
            out<<json_string(axis);
            separator=true;
        };
        for(std::size_t i=0;i+1<rates.size();++i) {
            if(rates[i]<=1e-6||rates[i]>=free_rate_ratio_bound*(1-1e-6)) mark("rate_"+std::to_string(i));
            if(std::abs(std::log(weights[i]))>=free_rate_weight_log_bound-1e-6) mark("weight_"+std::to_string(i));
        }
        out<<"]}";
    }
    out<<"}";
    auto result=out.str();
    if(analytic_rates_) {
        const std::string legacy="coupled_rates_eta_simplex_brent_and_projected_DNA_BFGS";
        result.replace(result.find(legacy),legacy.size(),"coupled_rates_eta_analytic_BFGS_brent_and_projected_DNA_BFGS");
    }
    if(report_.alignment.datatype==Datatype::aa) {
        const std::string legacy="projected_DNA_BFGS";
        if(const auto pos=result.find(legacy);pos!=std::string::npos) result.replace(pos,legacy.size(),"projected_AA_ASRV_BFGS_fixed_empirical_Q");
    }
    return result;
}
}
