#include "aioi/dated.hpp"
#include "aioi/error.hpp"
#include "aioi/likelihood.hpp"
#include "aioi/timing.hpp"
#include <algorithm>
#include <cmath>
#include <functional>
#include <iomanip>
#include <limits>
#include <numeric>
#include <sstream>

namespace aioi {
namespace {
constexpr double neg_inf=-std::numeric_limits<double>::infinity();
void normalize(Inside& f,std::size_t n) {
    double peak=0;
    for(std::size_t k=0;k<f.values.size();k+=2*n) for(std::size_t e=0;e<n;++e) {
        auto& x=f.values[k+e];
        if(!std::isfinite(x)||x < -1e-12) throw Error(ExitCode::numerical,"Dated inside is nonfinite or materially negative; reduce dated-max-step");
        x=std::max(0.,x);peak=std::max(peak,x);
    }
    if(peak==0||f.log_scale==neg_inf) {std::fill(f.values.begin(),f.values.end(),0);f.log_scale=neg_inf;return;}
    for(auto& x:f.values) x/=peak;
    f.log_scale+=std::log(peak);
}
Inside sum_terms(const std::vector<std::pair<double,Inside>>& terms,std::size_t n) {
    Inside f=terms.front().second;std::fill(f.values.begin(),f.values.end(),0);f.log_scale=neg_inf;
    for(const auto& [w,x]:terms) if(w>0) f.log_scale=std::max(f.log_scale,x.log_scale+std::log(w));
    if(f.log_scale!=neg_inf) for(const auto& [w,x]:terms) if(w>0&&x.log_scale!=neg_inf) {
        if(x.counts!=f.counts) throw Error(ExitCode::numerical,"X1 boundary label sets disagree");
        const double scale=std::exp(x.log_scale+std::log(w)-f.log_scale);
        for(std::size_t k=0;k<f.values.size();++k) f.values[k]+=scale*x.values[k];
    }
    normalize(f,n);return f;
}
// An independent stage vector for every RK step. No event-count truncation.
std::vector<double> rk4(const std::vector<double>& y,double h,
    const std::function<std::vector<double>(double,const std::vector<double>&)>& rhs) {
    auto k1=rhs(0,y),v=y;
    for(std::size_t i=0;i<y.size();++i) v[i]=y[i]+h*k1[i]/2;
    auto k2=rhs(.5,v);for(std::size_t i=0;i<y.size();++i) v[i]=y[i]+h*k2[i]/2;
    auto k3=rhs(.5,v);for(std::size_t i=0;i<y.size();++i) v[i]=y[i]+h*k3[i];
    auto k4=rhs(1,v);for(std::size_t i=0;i<y.size();++i) v[i]=y[i]+h*(k1[i]+2*k2[i]+2*k3[i]+k4[i])/6;
    return v;
}
}
struct DatedDtl::Impl {
    Tree species;TimeMetadata time;QualityResult quality;std::map<std::string,std::string> mapping;
    DtlParameters original,rates;std::string origin;bool condition;double max_step,z=1,log_z=0;
    std::size_t n,samples=0,crown_sample=0;std::vector<double> age,rho,e,e_ext;
    std::map<std::string,std::size_t> leaf_index;
    std::vector<NodeId> order;
    struct Epoch {double low,high,duration,h;std::size_t offset,steps;std::vector<NodeId> active;};
    std::vector<Epoch> epochs;
    Impl(const Tree& s,const TimeMetadata& tm,const QualityResult& q,const std::map<std::string,std::string>& m,
        DtlParameters p,std::string o,bool c,double step):species(s),time(tm),quality(q),mapping(m),original(p),origin(std::move(o)),condition(c),max_step(step),n(s.nodes.size()),order(postorder(s)) {
        if(origin!="uniform"&&origin!="crown") unsupported("Undefined dated origin prior");
        if(tm.ages.size()!=n||!(tm.scale>0&&std::isfinite(tm.scale))||!(step>0&&step<=.1)) invalid("Invalid validated dated time context");
        rates={p.duplication*tm.scale,p.transfer*tm.scale,p.loss*tm.scale};
        for(double x:{p.duplication,p.transfer,p.loss,rates.duplication,rates.transfer,rates.loss}) if(!(x>=0&&std::isfinite(x))) invalid("Dated rates must be finite and nonnegative in original and internal time units");
        const double hazard=rates.duplication+rates.transfer+rates.loss;
        if(!std::isfinite(hazard)) invalid("Dated total hazard overflow");
        rho.assign(n,0);age=tm.ages;for(auto& x:age) x/=tm.scale;
        for(auto id:order) {
            if(species.nodes[id].leaf()) {if(age[id]!=0) unsupported("Dated solver requires contemporaneous tips");leaf_index[species.nodes[id].label]=leaf_index.size();rho[id]=q.species.at(species.nodes[id].label).detection;}
            else if(species.nodes[id].children.size()!=2) unsupported("Dated solver requires binary species tree");
            for(auto ch:species.nodes[id].children) if(age[ch]>age[id]) invalid("Parent species age is younger than child");
        }
        const double crown=age[s.root],stem=tm.stem/tm.scale;
        const double horizon=crown+stem;
        if(!(tm.stem>=0&&std::isfinite(horizon)&&horizon>0)) invalid("Dated process requires a positive finite horizon");
        auto times=age;times.push_back(horizon);std::sort(times.begin(),times.end());times.erase(std::unique(times.begin(),times.end()),times.end());
        const double limit=std::min(step,hazard>0?.025/hazard:step);
        auto append_epoch=[&](Epoch ep) {
            const double count=std::ceil(ep.duration/limit);
            if(count>200000||samples+count+1>1000000) throw Error(ExitCode::resource,"Dated time grid exceeds one million samples; use appropriate time/rate units");
            ep.steps=static_cast<std::size_t>(count);ep.h=ep.duration/static_cast<double>(ep.steps);
            if(ep.low==crown) crown_sample=samples;
            samples+=ep.steps+1;epochs.push_back(std::move(ep));
        };
        for(std::size_t j=1;j<times.size();++j) {
            Epoch ep{times[j-1],times[j],times[j]-times[j-1],0,samples,0,{}};
            for(NodeId id=0;id<n;++id) {const double top=id==s.root?horizon:age[*s.nodes[id].parent];if(age[id]<=ep.low&&top>ep.low) ep.active.push_back(id);}
            append_epoch(std::move(ep));
        }
        if(horizon==crown) {
            // The older-side crown state is needed even if the stem is zero.
            // A positive stem may be shorter than one ulp of the crown age.
            if(stem>0) append_epoch({crown,crown,stem,0,samples,0,{s.root}});
            else {crown_sample=samples++;epochs.push_back({crown,crown,0,0,crown_sample,0,{s.root}});}
        }
        if(samples>std::numeric_limits<std::size_t>::max()/(2*n)) throw Error(ExitCode::resource,"Dated storage size overflow");
        e=extinction(false);e_ext=extinction(true);
        z=1-origin_value(e);
        if(!(z>=-1e-12&&z<=1+1e-12)) throw Error(ExitCode::numerical,"Dated ascertainment probability outside [0,1]");
        const double detection_scale=*std::max_element(rho.begin(),rho.end());
        if(rates.duplication==0&&rates.transfer==0&&
           (rates.loss>0||origin=="uniform")&&detection_scale>0&&
           detection_scale<std::numeric_limits<double>::min()) {
            const double scaled_probability=scaled_loss_only_nonempty(detection_scale);
            z=scaled_probability*detection_scale;
            log_z=std::log(scaled_probability)+std::log(detection_scale);
        } else {
            if(z<1e-6) z=rare_nonempty_origin();
            z=std::clamp(z,0.,1.);
            log_z=z>0?std::log(z):neg_inf;
        }
        if(condition&&!std::isfinite(log_z)) invalid("At-least-one ascertainment has zero probability");
    }
    double at(const std::vector<double>& f,std::size_t k,NodeId id) const {return f[2*n*k+id];}
    double interpolate(const std::vector<double>& f,const Epoch& ep,std::size_t j,NodeId id,double x) const {
        const auto k=ep.offset+j;
        if(x==0) return at(f,k,id);if(x==1) return at(f,k+1,id);
        const double x2=x*x,x3=x2*x;
        return (2*x3-3*x2+1)*at(f,k,id)+(x3-2*x2+x)*ep.h*f[2*n*k+n+id]+(-2*x3+3*x2)*at(f,k+1,id)+(x3-x2)*ep.h*f[2*n*(k+1)+n+id];
    }
    void store(std::vector<double>& out,std::size_t k,const std::vector<double>& v,const std::vector<double>& d) const {
        for(NodeId id=0;id<n;++id) {out[2*n*k+id]=v[id];out[2*n*k+n+id]=d[id];}
    }
    double scaled_loss_only_nonempty(double scale) const {
        // Follow survival within each epoch and combine descendant
        // observations at speciation on the same detection scale.
        std::vector<double> nonempty(n);
        long double sum=0,volume=0;
        for(const auto& ep:epochs) {
            for(auto id:order) if(age[id]==ep.low) {
                const auto& children=species.nodes[id].children;
                if(children.empty()) nonempty[id]=rho[id]/scale;
                else {
                    const double left=nonempty[children[0]],right=nonempty[children[1]];
                    nonempty[id]=left+(1-left*scale)*right;
                }
            }
            if(origin=="crown"&&ep.offset==crown_sample) return nonempty[species.root];
            const double exposure=ep.duration*rates.loss;
            const double survival=std::exp(-exposure);
            const long double integral=static_cast<long double>(ep.duration)*
                (exposure>0?-std::expm1(-exposure)/exposure:1.);
            for(auto id:ep.active) {
                sum+=integral*nonempty[id];
                volume+=ep.duration;
                nonempty[id]*=survival;
            }
        }
        return static_cast<double>(sum/volume);
    }
    double rare_nonempty_origin() const {
        // Integrate the complementary ODE directly when 1-E loses digits.
        // Only adjacent endpoints are needed for the Hermite origin integral.
        std::vector<double> current(n,0);
        long double sum=0,volume=0;
        for(const auto& ep:epochs) {
            for(auto id:order) if(age[id]==ep.low) {
                const auto& children=species.nodes[id].children;
                if(children.empty()) current[id]=rho[id];
                else {
                    const double left=current[children[0]],right=current[children[1]];
                    current[id]=left+(1-left)*right;
                }
            }
            if(origin=="crown"&&ep.offset==crown_sample) return current[species.root];
            if(ep.steps==0) continue;
            const double transfer=ep.active.size()>1?rates.transfer:0;
            const auto rhs=[&](double,const std::vector<double>& y) {
                std::vector<double> d(n,0);
                for(auto id:ep.active) d[id]=rates.duplication*y[id]*(1-y[id])-rates.loss*y[id];
                if(transfer==0) return d;
                const auto peak=*std::max_element(ep.active.begin(),ep.active.end(),[&](auto a,auto b) {return y[a]<y[b];});
                // Exclude the largest value explicitly so it cannot round away
                // the other recipients in its own row of the transfer kernel.
                double others=0;
                for(auto id:ep.active) if(id!=peak) others+=y[id];
                const double denom=static_cast<double>(ep.active.size()-1);
                for(auto id:ep.active) {
                    const double recipient_sum=id==peak?others:y[peak]+(others-y[id]);
                    d[id]+=transfer*(1-y[id])*(recipient_sum/denom);
                }
                return d;
            };
            volume+=static_cast<long double>(ep.duration)*ep.active.size();
            auto previous_slope=rhs(0,current);
            for(std::size_t j=0;j<ep.steps;++j) {
                auto next=rk4(current,ep.h,rhs);
                for(auto id:ep.active) {
                    if(!(next[id]>=0&&next[id]<=1)) throw Error(ExitCode::numerical,"Dated nonempty ODE left [0,1]; reduce dated-max-step");
                }
                auto slope=rhs(0,next);
                for(auto id:ep.active) sum+=ep.h*(current[id]+next[id])/2+ep.h*ep.h*(previous_slope[id]-slope[id])/12;
                current.swap(next);
                previous_slope.swap(slope);
            }
        }
        if(!(volume>0)) invalid("Uniform branch-time origin has zero volume");
        return static_cast<double>(sum/volume);
    }
    double tiny_uniform_log_origin(const std::vector<double>& f) const {
        long double sum=0,volume=0;
        int exponent=0;
        // Keep each term as a mantissa and a binary exponent until addition.
        // This also works where long double has the range of double.
        auto add=[&](double factor,int factor_exponent,double value) {
            if(value==0) return;
            int value_exponent=0;
            const double mantissa=std::frexp(value,&value_exponent);
            const int term_exponent=factor_exponent+value_exponent;
            if(sum==0) exponent=term_exponent;
            if(term_exponent>exponent) {
                sum=std::ldexp(sum,exponent-term_exponent);
                exponent=term_exponent;
            }
            sum+=std::ldexp(static_cast<long double>(factor)*mantissa,term_exponent-exponent);
        };
        for(const auto& ep:epochs) {
            if(!ep.steps) continue;
            int step_exponent=0;
            const double step=std::frexp(ep.h,&step_exponent);
            for(auto id:ep.active) {
                volume+=ep.duration;
                for(std::size_t j=0;j<ep.steps;++j) {
                    const auto k=ep.offset+j;
                    const double endpoints=at(f,k,id)+at(f,k+1,id);
                    const double slopes=f[2*n*k+n+id]-f[2*n*(k+1)+n+id];
                    if(!std::isfinite(endpoints)||!std::isfinite(slopes)) return neg_inf;
                    add(step/2,step_exponent,endpoints);
                    add(step*step/12,2*step_exponent,slopes);
                }
            }
        }
        if(!(sum>0)) return neg_inf;
        return static_cast<double>(std::log(sum)-std::log(volume)+exponent*std::log(2.L));
    }
    std::vector<double> extinction(bool biological) const {
        std::vector<double> out(2*n*samples),current(n,0);
        for(const auto& ep:epochs) {
            for(auto id:order) if(age[id]==ep.low) {
                const auto& c=species.nodes[id].children;
                current[id]=c.empty()?(biological?0:1-rho[id]):current[c[0]]*current[c[1]];
            }
            auto rhs=[&](double,const std::vector<double>& y) {
                std::vector<double> d(n,0);double total=0;for(auto id:ep.active) total+=y[id];
                const bool transfer=ep.active.size()>1;const double tau=transfer?rates.transfer:0;
                for(auto id:ep.active) {
                    const double w=transfer?(total-y[id])/static_cast<double>(ep.active.size()-1):0;
                    d[id]=rates.loss-(rates.duplication+rates.loss+tau)*y[id]+rates.duplication*y[id]*y[id]+tau*y[id]*w;
                }
                return d;
            };
            store(out,ep.offset,current,rhs(0,current));
            for(std::size_t j=0;j<ep.steps;++j) {
                current=rk4(current,ep.h,rhs);
                for(auto id:ep.active) {
                    if(!std::isfinite(current[id])||current[id]<-1e-12||current[id]>1+1e-12) throw Error(ExitCode::numerical,"Dated extinction ODE left [0,1]; reduce dated-max-step");
                    current[id]=std::clamp(current[id],0.,1.);
                }
                store(out,ep.offset+j+1,current,rhs(0,current));
            }
        }
        return out;
    }
    std::vector<double> inside(const std::string* sp,const Inside* u,const Inside* v,bool unit_detection=false) const {
        std::vector<double> out(2*n*samples),current(n,0);
        std::vector<double> ev(n),uv(n),vv(n);
        for(const auto& ep:epochs) {
            // Child endpoints are on the younger side. Postorder folds chains
            // of simultaneous binary speciations without positive-duration edges.
            for(auto id:order) if(age[id]==ep.low) {
                const auto& c=species.nodes[id].children;
                if(c.empty()) current[id]=sp&&*sp==species.nodes[id].label?(unit_detection?1:rho[id]):0;
                else {
                    current[id]=current[c[0]]*at(e,ep.offset,c[1])+at(e,ep.offset,c[0])*current[c[1]];
                    if(u) current[id]+=at(u->values,ep.offset,c[0])*at(v->values,ep.offset,c[1])+at(v->values,ep.offset,c[0])*at(u->values,ep.offset,c[1]);
                }
            }
            auto rhs=[&](std::size_t j,double x,const std::vector<double>& y) {
                std::vector<double> d(n,0);double se=0,sy=0,su=0,sv=0;
                for(auto id:ep.active) {
                    ev[id]=ep.steps?interpolate(e,ep,j,id,x):at(e,ep.offset,id);se+=ev[id];sy+=y[id];
                    if(u) {uv[id]=ep.steps?interpolate(u->values,ep,j,id,x):at(u->values,ep.offset,id);vv[id]=ep.steps?interpolate(v->values,ep,j,id,x):at(v->values,ep.offset,id);su+=uv[id];sv+=vv[id];}
                }
                const bool transfer=ep.active.size()>1;const double tau=transfer?rates.transfer:0;
                const double denom=transfer?static_cast<double>(ep.active.size()-1):1;
                for(auto id:ep.active) {
                    d[id]=-(rates.duplication+rates.loss+tau)*y[id]+2*rates.duplication*ev[id]*y[id];
                    if(transfer) d[id]+=tau*(y[id]*(se-ev[id])+ev[id]*(sy-y[id]))/denom;
                    if(u) {d[id]+=2*rates.duplication*uv[id]*vv[id];if(transfer) d[id]+=tau*(uv[id]*(sv-vv[id])+vv[id]*(su-uv[id]))/denom;}
                }
                return d;
            };
            store(out,ep.offset,current,rhs(0,0,current));
            for(std::size_t j=0;j<ep.steps;++j) {
                current=rk4(current,ep.h,[&](double x,const auto& y) {return rhs(j,x,y);});
                store(out,ep.offset+j+1,current,rhs(j,1,current));
            }
        }
        return out;
    }
    double origin_value(const std::vector<double>& f) const {
        if(origin=="crown") return at(f,crown_sample,species.root);
        long double sum=0,volume=0;
        for(const auto& ep:epochs) for(auto id:ep.active) {
            volume+=ep.duration;
            for(std::size_t j=0;j<ep.steps;++j) {
                const auto k=ep.offset+j;
                sum+=ep.h*(at(f,k,id)+at(f,k+1,id))/2+ep.h*ep.h*(f[2*n*k+n+id]-f[2*n*(k+1)+n+id])/12;
            }
        }
        if(!(volume>0)) invalid("Uniform branch-time origin has zero volume");
        return static_cast<double>(sum/volume);
    }
};
DatedDtl::DatedDtl(const Tree& s,const TimeMetadata& t,const QualityResult& q,const std::map<std::string,std::string>& m,DtlParameters p,std::string o,bool c,double step):impl_(std::make_unique<Impl>(s,t,q,m,p,std::move(o),c,step)) {}
DatedDtl::~DatedDtl()=default;
Inside DatedDtl::leaf(const std::string& gene) const {
    const auto& p=*impl_;const auto& sp=p.mapping.at(gene);
    // The leaf recurrence is linear in the observation at its tip. Keep
    // tiny detection outside the loss-only integration and in the log scale.
    Inside f;f.counts.assign(p.leaf_index.size(),0);f.counts[p.leaf_index.at(sp)]=1;
    bool unit_detection=false;
    if(p.rates.duplication==0&&p.rates.transfer==0&&p.rates.loss>0) {
        const double detection=p.quality.species.at(sp).detection;
        unit_detection=detection>0&&detection<std::numeric_limits<double>::min();
        if(unit_detection) f.log_scale=std::log(detection);
    }
    f.values=p.inside(&sp,nullptr,nullptr,unit_detection);normalize(f,p.n);return f;
}
Inside DatedDtl::join(const Inside& u,const Inside& v) const {
    const auto& p=*impl_;if(u.values.size()!=2*p.n*p.samples||v.values.size()!=u.values.size()||u.counts.size()!=p.leaf_index.size()||v.counts.size()!=u.counts.size()) invalid("Dated raw join operands have incompatible time or label context");
    Inside f;f.counts.resize(u.counts.size());f.log_scale=u.log_scale+v.log_scale;
    for(std::size_t i=0;i<f.counts.size();++i) {f.counts[i]=u.counts[i]+v.counts[i];f.log_scale+=std::lgamma(u.counts[i]+1.)+std::lgamma(v.counts[i]+1.)-std::lgamma(f.counts[i]+1.);}
    f.values=p.inside(nullptr,&u,&v);normalize(f,p.n);return f;
}
double DatedDtl::log_probability(const Inside& f) const {
    if(f.log_scale==neg_inf) return neg_inf;
    const double prob=impl_->origin_value(f.values);
    if(impl_->origin=="uniform"&&prob>=0&&prob<std::numeric_limits<double>::min())
        return impl_->tiny_uniform_log_origin(f.values)+f.log_scale;
    return prob>0?std::log(prob)+f.log_scale:neg_inf;
}
ReconciliationScore DatedDtl::evaluate(const Tree& tree,double eta) const {
    TimingScope timing(TimingPhase::reconciliation_evaluate);
    if(!(eta>=0&&eta<=1&&std::isfinite(eta))) invalid("X1 eta must be in [0,1]");
    if(tree.unrooted) unsupported("Dated reconciliation requires a rooted binary gene tree");
    ReconciliationScore score;std::vector<Inside> f(tree.nodes.size());
    auto b=[&](const Inside& u,const Inside& v) {++score.bilinear_operations;return join(u,v);};
    auto release_children=[&](NodeId parent) {
        for(auto child:tree.nodes[parent].children) f[child]=Inside{};
    };
    for(auto id:postorder(tree)) {
        const auto& node=tree.nodes[id];if(node.leaf()) {f[id]=leaf(node.label);continue;}
        if(node.children.size()!=2) unsupported("Dated DTLX requires binary gene tree");
        const auto l=node.children[0],r=node.children[1];const bool internal=!tree.nodes[l].leaf()||!tree.nodes[r].leaf();
        if(eta==0||!internal) {
            // The sole term has weight one and join already normalized it.
            f[id]=b(f[l],f[r]);
        } else {
            std::vector<std::pair<double,Inside>> terms;
            terms.emplace_back(1-eta,b(f[l],f[r]));
            for(unsigned side=0;side<2;++side) {
                const auto v=node.children[side],c=node.children[1-side];if(tree.nodes[v].leaf()) continue;
                const auto a=tree.nodes[v].children[0],d=tree.nodes[v].children[1];
                // Raw inner B is never channel transformed. Denominators describe H.
                terms.emplace_back(eta/(2*(1+static_cast<unsigned>(!tree.nodes[d].leaf()))),b(b(f[a],f[c]),f[d]));
                terms.emplace_back(eta/(2*(1+static_cast<unsigned>(!tree.nodes[a].leaf()))),b(b(f[d],f[c]),f[a]));
            }
            f[id]=sum_terms(terms,impl_->n);
        }
        // Ordinary joins consume the children. X1 also consumes the
        // grandchildren, which stay live until this ancestor is evaluated.
        if(eta==0||id==tree.root) release_children(id);
        if(eta>0) {
            release_children(l);
            release_children(r);
        }
    }
    score.log_unconditional=log_probability(f[tree.root]);score.log_ascertainment_correction=impl_->condition?-impl_->log_z:0;score.log_likelihood=score.log_unconditional+score.log_ascertainment_correction;return score;
}
std::unique_ptr<ReconciliationBackend> DatedDtl::clone_parameters(DtlParameters p) const {const auto& i=*impl_;return std::make_unique<DatedDtl>(i.species,i.time,i.quality,i.mapping,p,i.origin,i.condition,i.max_step);}
double DatedDtl::ascertainment_probability() const {return impl_->z;}
const std::vector<double>& DatedDtl::extinction() const {return impl_->e;}
const std::vector<double>& DatedDtl::biological_extinction() const {return impl_->e_ext;}
std::size_t DatedDtl::working_memory_bytes() const {return sizeof(Impl)+(impl_->e.capacity()+impl_->e_ext.capacity())*sizeof(double);}
std::vector<std::vector<NodeId>> DatedDtl::contemporaneous_branches() const {std::vector<std::vector<NodeId>> r;for(const auto& ep:impl_->epochs) if(ep.steps) r.push_back(ep.active);return r;}
std::string DatedDtl::numerical_diagnostics() const {
    const auto& p=*impl_;std::ostringstream out;out<<std::setprecision(17)<<"{\"method\":\"RK4_cubic_Hermite_branch_time_integral\",\"time_samples\":"<<p.samples<<",\"stored_species_time_states\":"<<p.n*p.samples<<",\"active_species_time_states\":";
    std::size_t active=0;for(const auto& ep:p.epochs) active+=ep.active.size()*(ep.steps+1);
    out<<active<<",\"max_step_internal\":"<<p.max_step<<",\"hazard_step_ceiling\":0.025,\"event_count_truncation\":false,\"finite_process_condition\":\"finite_horizon_finite_nonnegative_rates\",\"rates_internal\":{\"duplication\":"<<p.rates.duplication<<",\"transfer\":"<<p.rates.transfer<<",\"loss\":"<<p.rates.loss<<"},\"epochs\":[";
    for(std::size_t j=0;j<p.epochs.size();++j) {
        const auto& ep=p.epochs[j];if(j) out<<",";
        out<<"{\"low_internal\":"<<ep.low<<",\"high_internal\":"<<ep.high;
        if(ep.low==ep.high&&ep.steps) out<<",\"duration_internal\":"<<ep.duration;
        out<<",\"steps\":"<<ep.steps<<",\"branches\":[";
        for(std::size_t k=0;k<ep.active.size();++k) {if(k) out<<",";out<<ep.active[k];}
        out<<"]}";
    }
    return out.str()+"]}";
}
std::vector<double> substitution_branch_weights(const Tree& s) {
    long double sum=0;std::size_t count=0;std::vector<double> w(s.nodes.size(),1);
    for(NodeId id=0;id<s.nodes.size();++id) if(id!=s.root) {
        if(!s.nodes[id].length) invalid("Scaled undated model requires every non-root species substitution length");
        const double length=*s.nodes[id].length;
        if (!(length>=0&&std::isfinite(length))) invalid("Scaled undated model requires finite nonnegative species substitution lengths");
        sum+=length;++count;
    }
    if(count==0) return w; // Single species uses unit root exposure.
    double mean=static_cast<double>(sum/static_cast<long double>(count));
    if (!std::isnormal(mean)) {
        // A finite set of lengths can have an overflowing sum or a mean
        // rounded in the subnormal range. Compute the mean on a unit scale.
        double longest=0;
        for (NodeId id=0;id<s.nodes.size();++id)
            if (id!=s.root) longest=std::max(longest,*s.nodes[id].length);
        if (!(longest>0)) invalid("Scaled undated model requires a positive finite mean species substitution length");
        long double scaled_sum=0;
        for (NodeId id=0;id<s.nodes.size();++id)
            if (id!=s.root) scaled_sum+=*s.nodes[id].length/longest;
        const double scaled_mean=static_cast<double>(scaled_sum/static_cast<long double>(count));
        mean=longest*scaled_mean;
        if (!std::isnormal(mean)) {
            for (NodeId id=0;id<s.nodes.size();++id)
                if (id!=s.root) w[id]=(*s.nodes[id].length/longest)/scaled_mean;
            return w;
        }
    }
    for(NodeId id=0;id<s.nodes.size();++id) if(id!=s.root) w[id]=*s.nodes[id].length/mean;
    return w; // Synthetic ancestral root branch always has weight 1.
}
std::unique_ptr<ReconciliationBackend> make_reconciliation(const ValidationReport& r,const std::map<std::string,std::string>& m,DtlParameters p,const std::string& o,bool c,bool final) {
    if(r.dtl_mode=="dated") {
        if(!r.time) invalid("Missing validated species node ages");
        return std::make_unique<DatedDtl>(r.species_tree,*r.time,r.quality,m,p,o,c,final?r.dated_max_step/2:r.dated_max_step);
    }
    return std::make_unique<UndatedDtl>(r.species_tree,r.quality,m,p,o,c,!final,!final,final?RecipientAggregation::positive_subtrees:RecipientAggregation::explicit_sum,final?ReferenceSolve::batched:ReferenceSolve::scalar,OptimizedRecipients::positive_exceptions,r.undated_branch_model=="scaled"?substitution_branch_weights(r.species_tree):std::vector<double>{});
}
}
