#include "aioi/detail/x1_hierarchy.hpp"
#include "aioi/likelihood.hpp"
#include "aioi/error.hpp"
#include "aioi/optimize.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <limits>
#include <map>
#include <random>
#include <vector>

namespace aioi::detail {
namespace {
constexpr double neg=-std::numeric_limits<double>::infinity();
constexpr std::size_t none=std::numeric_limits<std::size_t>::max();
double plus(double a,double b) {
    if(a<b) std::swap(a,b);
    return b==neg ? a : a+std::log1p(std::exp(b-a));
}

// A directed subtree is shared by all rootings using that direction.
// Two child indices define its observed split, independent of the latent
// resolution. Roots represent disjoint outcomes, one per undirected edge.
struct Part {
    std::size_t a=none,b=none,n=1;
    const std::string *label=nullptr,*species=nullptr;
    bool leaf() const {return a==none;}
};
using Mapping=std::map<std::string,std::string>;
struct Layout {
    std::vector<Part> parts;
    std::vector<std::size_t> roots;
    std::size_t join(std::size_t a,std::size_t b) {
        const auto& l=parts[a];
        const auto& r=parts[b];
        const bool single=l.species && r.species && *l.species==*r.species;
        parts.push_back({a,b,l.n+r.n,nullptr,single?l.species:nullptr});
        return parts.size()-1;
    }
    explicit Layout(const Tree& tree,const Mapping* mapping=nullptr) {
        const auto order=postorder(tree);
        std::vector<std::size_t> up(tree.nodes.size()),down(up.size());
        for(auto i:order) {
            const auto& v=tree.nodes[i];
            if(v.leaf()) {
                up[i]=parts.size();
                parts.push_back({none,none,1,&v.label,mapping?&mapping->at(v.label):nullptr});
            } else {
                if(v.children.size()!=2) unsupported("X1 profile requires a binary tree");
                up[i]=join(up[v.children[0]],up[v.children[1]]);
            }
        }
        roots.push_back(up[tree.root]);
        for(auto it=order.rbegin();it!=order.rend();++it) {
            const auto i=*it;
            if(i==tree.root || tree.nodes[i].leaf()) continue;
            const auto p=tree.nodes[i].parent.value();
            const auto& c=tree.nodes[p].children;
            const auto other=p==tree.root ? up[c[c[0]==i?1:0]] : down[i];
            const auto& child=tree.nodes[i].children;
            for(unsigned j=0;j<2;++j) {
                down[child[j]]=join(other,up[child[1-j]]);
                roots.push_back(join(up[child[j]],down[child[j]]));
            }
        }
    }
    std::size_t size() const {return parts[roots.front()].n;}

    // Direct (a,b) or one rotation ((a,c),b). In the latter case the
    // observed split was ((a,b),c). The latent sister b sets the divisor.
    template<class F> void terms(const Part& p,double eta,F visit) const {
        if((parts[p.a].leaf() && parts[p.b].leaf()) || eta==0) {
            visit(p.a,p.b,none,1.);
            return;
        }
        if(eta<1) visit(p.a,p.b,none,1-eta);
        for(auto side:{p.a,p.b}) {
            const auto& v=parts[side];
            if(v.leaf()) continue;
            for(auto a:{v.a,v.b}) {
                const auto b=a==v.a?v.b:v.a;
                visit(a,b,side==p.a?p.b:p.a,eta/(parts[b].leaf()?2.:4.));
            }
        }
    }
};

// a_1=1, a_i/a_(i-1)=(i+beta)/i. If A has coefficients a_i,
// (1-x)(A^2)'=2A+2(beta+1)A^2 gives the positive split normalizers
// in O(n). Keep the exceptional n=2 base case separate.
struct Splits {
    std::vector<double> weight,base;
    Splits(std::size_t n,double beta):weight(n+1),base(n+1) {
        std::vector<double> a(n+1),z(n+1);
        a[1]=1;
        for(std::size_t i=2;i<=n;++i) {
            const double m=double(i);
            a[i]=a[i-1]*(m+beta)/m;
            z[i]=i==2 ? 1. : ((m+2*beta+1)*z[i-1]+2*a[i-1])/m;
            weight[i]=std::log(a[i])+std::lgamma(m+1);
            base[i]=std::log(2./z[i])-std::lgamma(m+1);
        }
    }
    double operator()(std::size_t i,std::size_t j) const {
        return weight[i]+weight[j]+base[i+j];
    }
};

double shape_score(const Layout& g,const Splits& split,double eta) {
    std::vector<double> f(g.parts.size());
    for(std::size_t i=0;i<f.size();++i) {
        const auto& p=g.parts[i];
        if(p.leaf()) continue;
        double score=neg;
        g.terms(p,eta,[&](auto a,auto b,auto c,double w) {
            auto n=g.parts[a].n;
            double x=f[a]+f[b]+std::log(w);
            if(c!=none) {
                x+=f[c]+split(n,g.parts[c].n);
                n+=g.parts[c].n;
            }
            score=plus(score,x+split(n,g.parts[b].n));
        });
        f[i]=score;
    }
    double total=neg;
    for(auto i:g.roots) total=plus(total,f[i]);
    return total;
}
} // namespace

Json x1_beta_profile(const Tree& tree) {
    const Layout g(tree);
    std::map<std::pair<double,double>,double> cache;
    auto score=[&](double beta,double eta) {
        auto [it,fresh]=cache.try_emplace({beta,eta});
        if(fresh) it->second=shape_score(g,Splits(g.size(),beta),eta);
        return it->second;
    };
    constexpr std::array betas{-1.95,-1.5,-1.,-.5,0.,1.,3.};
    constexpr std::array rates{0.,.05,.1,.2,.4,.6,.8,1.};
    double best=neg,b=0,e=0,b0=0,null=neg;
    Json::Array grid;
    for(double x:betas) for(double y:rates) {
        const double z=score(x,y);
        grid.emplace_back(Json::Object{{"beta",x},{"eta",y},{"log_probability",z}});
        if(z>best) {b=x;e=y;best=z;}
        if(y==0 && z>null) {null=z;b0=x;}
    }
    auto refine=[&](double& x,double& value,bool beta,double fixed) {
        const auto m=maximize_bounded(beta?betas.front():0.,beta?betas.back():1.,x,value,
            [&](double trial,double& v){v=beta?score(trial,fixed):score(fixed,trial);return true;},1e-6,32);
        if(m.value>value) {value=m.value;x=m.x;}
    };
    refine(b0,null,true,0);
    if(null>best) {best=null;b=b0;e=0;}
    for(unsigned i=0;i<8;++i) {
        const double old=best;
        refine(b,best,true,e);
        refine(e,best,false,b);
        if(best-old<=1e-9) break;
    }
    const auto flat_b=std::all_of(betas.begin(),betas.end(),[&](double x){return std::abs(score(x,e)-best)<1e-8;});
    const auto flat_e=std::all_of(rates.begin(),rates.end(),[&](double x){return std::abs(score(b,x)-best)<1e-8;});
    return Json::Object{{"affects_primary_fit",false},{"global_optimum_certified",false},
        {"beta",flat_b?Json():Json(b)},{"eta",flat_e?Json():Json(e)},{"log_best",best},
        {"log_no_x",null},{"gain_over_no_x",best-null},{"surface",std::move(grid)}};
}

namespace {
using Component=X1Component;

// Log odds relative to a four-copy parent. The scope and size are
// invariant under every resolution of that parent. Each component is
// drawn once for the entire family, never separately inside subclades.
double rate(const Part& part,const Component& c) {
    const auto base=part.species ? c.within : c.mixed;
    if(base==0 || base==1 || c.slope==0) return base;
    const double z=std::log(base)-std::log1p(-base)+c.slope*std::log2(double(part.n)/4);
    return z<0 ? std::exp(z)/(1+std::exp(z)) : 1/(1+std::exp(-z));
}

struct Kernel {
    const UndatedDtl* dtl;
    std::optional<Splits> split;
    Kernel(const UndatedDtl& d,const Layout& g,const Component& c):dtl(c.beta ? nullptr : &d) {
        if(c.beta) split.emplace(g.size(),*c.beta);
    }
    Inside leaf(const Part& p) const {
        return dtl ? dtl->leaf(*p.label) : Inside{{1},{1},0};
    }
    Inside join(const Inside& a,const Inside& b) const {
        if(dtl) return dtl->join(a,b);
        const auto i=a.counts.front(),j=b.counts.front();
        return Inside{{1},{i+j},a.log_scale+b.log_scale+(*split)(i,j)};
    }
    double logp(const Inside& v) const {
        return dtl ? dtl->log_probability(v) : v.log_scale;
    }
};

struct Mark {
    Inside mass;
    std::optional<Inside> count,zero;
};
Mark product(const Kernel& k,const Mark& a,const Mark& b) {
    Mark v{k.join(a.mass,b.mass),{},{}};
    if(a.count) v.count=k.join(*a.count,b.mass);
    if(b.count) {
        auto t=k.join(a.mass,*b.count);
        v.count=v.count ? x1_sum({{1,*v.count},{1,t}}) : std::move(t);
    }
    return v;
}
using Terms=std::vector<std::pair<double,Inside>>;
struct Evidence {double mass=neg,first=neg,zero=neg;};

// Count marks propagate through every raw bilinear join, including
// virtual joins. No-event mass has just one resolution per parent.
Evidence evaluate(const Layout& g,const Kernel& k,const Component& c) {
    std::vector<Mark> f(g.parts.size());
    for(std::size_t i=0;i<f.size();++i) {
        const auto& p=g.parts[i];
        auto& v=f[i];
        if(p.leaf()) {v.mass=k.leaf(p);v.zero=v.mass;continue;}
        Terms sum,counts;
        g.terms(p,rate(p,c),[&](auto a,auto b,auto d,double w) {
            auto t=d==none ? product(k,f[a],f[b]) : product(k,product(k,f[a],f[d]),f[b]);
            if(t.count) counts.emplace_back(w,std::move(*t.count));
            if(d!=none) counts.emplace_back(w,t.mass);
            else if(f[a].zero && f[b].zero) {
                v.zero=k.join(*f[a].zero,*f[b].zero);
                v.zero->log_scale+=std::log(w);
            }
            sum.emplace_back(w,std::move(t.mass));
        });
        v.mass=x1_sum(sum);
        if(!counts.empty()) v.count=x1_sum(counts);
    }
    Evidence e;
    for(auto root:g.roots) {
        const auto& v=f[root];
        e.mass=plus(e.mass,k.logp(v.mass));
        if(v.count) e.first=plus(e.first,k.logp(*v.count));
        if(v.zero) e.zero=plus(e.zero,k.logp(*v.zero));
    }
    return e;
}

// A raw join is bilinear. Restrict a child vector to disjoint state
// subsets, project the two masses at the parent state, then condition
// the other child on the sampled state. This integrates out hidden DTL
// paths without requiring the inverse of a transition matrix.
using Generator=std::mt19937_64;
using Block=std::array<std::size_t,3>;
std::size_t pick(const std::vector<double>& logp,Generator& rng) {
    const double peak=*std::max_element(logp.begin(),logp.end());
    if(!std::isfinite(peak)) throw Error(ExitCode::numerical,"Empty X posterior choice");
    double total=0;
    for(auto v:logp) total+=std::exp(v-peak);
    double u=std::generate_canonical<double,53>(rng)*total;
    std::size_t last=none;
    for(std::size_t i=0;i<logp.size();++i) if(logp[i]!=neg) {
        last=i;
        u-=std::exp(logp[i]-peak);
        if(u<=0) break;
    }
    return last;
}
double projected(const Kernel& k,const Inside& m,std::size_t state) {
    if(state==none) return k.logp(m);
    return m.values[state]>0 ? m.log_scale+std::log(m.values[state]) : neg;
}
std::pair<std::size_t,std::size_t> child_states(const Kernel& k,const Inside& a,const Inside& b,
            std::size_t parent,bool sample_a,bool sample_b,Generator& rng) {
    if(!k.dtl || (!sample_a && !sample_b)) return {none,none};
    Inside left=a;
    const auto select=[&](Inside& x,const Inside& other) {
        std::size_t lo=0,hi=x.values.size();
        while(hi-lo>1) {
            const auto mid=(lo+hi)/2;
            auto upper=x;
            std::fill(upper.values.data()+lo,upper.values.data()+mid,0.);
            std::fill(x.values.data()+mid,x.values.data()+hi,0.);
            const auto l=projected(k,k.join(x,other),parent);
            const auto h=projected(k,k.join(upper,other),parent);
            if(pick({l,h},rng)) {lo=mid;x=std::move(upper);}
            else hi=mid;
        }
        return lo;
    };
    auto i=sample_a ? select(left,b) : none;
    if(!sample_b) return {i,none};
    Inside right=b;
    return {i,select(right,left)};
}
struct Draws {
    std::map<Block,std::size_t> votes;
    std::map<std::size_t,std::size_t> histogram;
};

void draw_component(const Layout& g,const Kernel& k,const Component& component,
                    double expected,std::size_t draws,Draws& out,Generator& rng) {
    struct Option {
        Block parts;
        double weight;
        Inside value,inner;
    };
    std::vector<Inside> f(g.parts.size());
    std::vector<std::vector<Option>> options(f.size());
    for(std::size_t i=0;i<f.size();++i) {
        const auto& p=g.parts[i];
        if(p.leaf()) {f[i]=k.leaf(p);continue;}
        Terms terms;
        g.terms(p,rate(p,component),[&](auto a,auto b,auto d,double w) {
            Inside inner;
            if(d!=none) inner=k.join(f[a],f[d]);
            auto v=k.join(d==none ? f[a] : inner,f[b]);
            terms.emplace_back(w,v);
            options[i].push_back({{a,b,d},std::log(w),std::move(v),std::move(inner)});
        });
        f[i]=x1_sum(terms);
    }
    std::vector<double> roots;
    double total=neg;
    for(auto id:g.roots) {
        roots.push_back(k.logp(f[id]));
        total=plus(total,roots.back());
    }
    if(!std::isfinite(total) || std::abs(total-expected)>1e-7)
        throw Error(ExitCode::numerical,"X posterior sample evidence disagrees with marked recursion");
    std::vector<std::pair<std::size_t,std::size_t>> stack;
    std::vector<double> weights;
    for(std::size_t draw=0;draw<draws;++draw) {
        std::size_t count=0;
        stack.emplace_back(g.roots[pick(roots,rng)],none);
        while(!stack.empty()) {
            const auto [i,state]=stack.back();
            stack.pop_back();
            if(g.parts[i].n<3) continue;
            weights.clear();
            for(const auto& v:options[i]) weights.push_back(v.weight+projected(k,v.value,state));
            const auto& v=options[i][pick(weights,rng)];
            const auto [a,b,d]=v.parts;
            const auto [l,r]=child_states(k,d==none ? f[a] : v.inner,f[b],state,
                g.parts[a].n>=3 || (d!=none && g.parts[d].n>=3),g.parts[b].n>=3,rng);
            stack.emplace_back(b,r);
            if(d==none) stack.emplace_back(a,l);
            else {
                ++count;
                ++out.votes[v.parts];
                const auto [u,t]=child_states(k,f[a],f[d],l,g.parts[a].n>=3,g.parts[d].n>=3,rng);
                stack.emplace_back(a,u);
                stack.emplace_back(d,t);
            }
        }
        ++out.histogram[count];
    }
}

Json summarize(const Layout& g,const UndatedDtl& dtl,const std::vector<Component>& prior,
               const std::vector<Evidence>& e,std::size_t draws,std::uint32_t seed) {
    Generator rng(seed);
    std::vector<double> logp;
    std::vector<std::size_t> n(prior.size());
    for(std::size_t i=0;i<prior.size();++i) logp.push_back(std::log(prior[i].weight)+e[i].mass);
    for(std::size_t j=0;j<draws;++j) ++n[pick(logp,rng)];
    Draws samples;
    for(std::size_t i=0;i<n.size();++i) if(n[i]) {
        if(e[i].first==neg) samples.histogram[0]+=n[i];
        else draw_component(g,Kernel(dtl,g,prior[i]),prior[i],e[i].mass,n[i],samples,rng);
    }
    Json::Array hist,calls;
    std::size_t sum=0,lo=0,hi=0;
    for(auto [count,hits]:samples.histogram) {
        if(sum*40<draws) lo=count;
        if(sum*40<39*draws) hi=count;
        sum+=hits;
        hist.emplace_back(Json::Object{{"count",double(count)},{"draws",double(hits)}});
    }
    const auto labels=[&](std::vector<std::size_t> ids) {
        Json::Array a;
        while(!ids.empty()) {
            const auto& p=g.parts[ids.back()];
            ids.pop_back();
            if(p.leaf()) a.emplace_back(*p.label);
            else {ids.push_back(p.a);ids.push_back(p.b);}
        }
        std::sort(a.begin(),a.end(),[](const Json& x,const Json& y){return x.string()<y.string();});
        return Json(std::move(a));
    };
    for(const auto& [parts,hits]:samples.votes) if(100*hits>=35*draws) {
        const auto [a,b,c]=parts;
        calls.emplace_back(Json::Object{{"votes",double(hits)},{"support",double(hits)/double(draws)},
            {"feature",Json::Array{std::string("X"),labels({a,b,c}),labels({a,c}),labels({a,b}),labels({c})}}});
    }
    const double supported=double(calls.size());
    return Json::Object{{"draws",double(draws)},{"seed",double(seed)},{"histogram",std::move(hist)},
        {"count_interval_95",Json::Array{double(lo),double(hi)}},{"threshold",.35},
        {"supported_X",supported},{"calls",std::move(calls)}};
}
} // namespace

std::vector<X1Component> parse_x1_prior(const Json& data,std::size_t species) {
    if(data.object().size()!=2) invalid("X prior requires background and components");
    const auto& type=data.at("background").string();
    if(type!="beta" && type!="dtl") invalid("X prior background must be beta or dtl");
    const bool shape=type=="beta";
    if(shape && species!=1) unsupported("A beta X prior requires one represented species");
    std::vector<Component> prior;
    double total=0;
    for(const auto& j:data.at("components").array()) {
        if(j.object().size()!=(shape?5u:4u)) invalid("Unexpected X prior component fields");
        Component c{j.at("weight").number(),j.at("within").number(),j.at("mixed").number(),
                    j.at("slope").number(),{}};
        if(shape) {
            c.beta=j.at("beta").number();
            if(!(*c.beta>=-1.95 && *c.beta<=3)) invalid("X prior beta must be in [-1.95,3]");
        }
        if(!(c.weight>0 && c.within>=0 && c.within<=1 && c.mixed>=0 && c.mixed<=1 &&
             std::isfinite(c.slope))) invalid("Expected positive X weight, rates in [0,1] and finite slope");
        total+=c.weight;
        prior.push_back(c);
    }
    if(prior.empty() || std::abs(total-1)>1e-8) invalid("X prior weights must sum to one");
    for(auto& c:prior) c.weight/=total;
    return prior;
}

Json x1_posterior(const Tree& tree,const Mapping& mapping,const UndatedDtl& dtl,
                  const std::vector<Component>& prior,std::size_t draws,std::uint32_t seed,
                  std::optional<std::size_t> primary_representative) {
    if(prior.empty()) invalid("X posterior needs at least one component");
    const Layout g(tree,&mapping);
    std::vector<Evidence> evidence;
    Evidence mixture;
    for(const auto& c:prior) {
        const auto e=evaluate(g,Kernel(dtl,g,c),c);
        evidence.push_back(e);
        const auto w=std::log(c.weight);
        mixture.mass=plus(mixture.mass,w+e.mass);
        mixture.first=plus(mixture.first,w+e.first);
        mixture.zero=plus(mixture.zero,w+e.zero);
    }
    if(mixture.mass==neg) return Json::Object{{"status",std::string("infeasible")}};
    const bool shape=prior.front().beta.has_value();
    const auto correction=shape ? 0. : dtl.evaluate(tree,0).log_ascertainment_correction;
    Json::Array components;
    for(std::size_t i=0;i<prior.size();++i) {
        const auto& c=prior[i];
        const auto& e=evidence[i];
        const double posterior=std::exp(std::log(c.weight)+e.mass-mixture.mass);
        Json::Object row{{"weight",c.weight},{"within",c.within},{"mixed",c.mixed},{"slope",c.slope},
            {"posterior",posterior},{"log_evidence",e.mass==neg?Json():Json(e.mass+correction)}};
        if(c.beta) row["beta"]=*c.beta;
        components.emplace_back(std::move(row));
    }
    const double mean=std::exp(mixture.first-mixture.mass);
    const double any=-std::expm1(std::min(0.,mixture.zero-mixture.mass));
    if(!std::isfinite(mean) || !std::isfinite(any) || any>mean+1e-7)
        throw Error(ExitCode::numerical,"Invalid X1 count moment");
    return Json::Object{{"status",std::string("ok")},{"affects_primary_fit",false},
        {"background",std::string(shape?"beta":"dtl")},{"components",std::move(components)},
        {"roots",double(g.roots.size())},{"log_evidence",mixture.mass+correction},
        {"primary_representative_X",primary_representative?Json(double(*primary_representative)):Json()},
        {"sample",draws?summarize(g,dtl,prior,evidence,draws,seed):Json()},
        {"expected_X",mean},{"probability_any_X",any}};
}
} // namespace aioi::detail
