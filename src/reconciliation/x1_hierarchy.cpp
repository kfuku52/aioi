#include "aioi/detail/x1_hierarchy.hpp"
#include "aioi/likelihood.hpp"
#include "aioi/error.hpp"
#include "aioi/optimize.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <limits>
#include <map>
#include <numeric>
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
        parts.push_back({a,b,l.n+r.n,nullptr,l.species==r.species ? l.species : nullptr});
        return parts.size()-1;
    }
    explicit Layout(const Tree& tree,const Mapping* mapping=nullptr) {
        std::map<std::string,const std::string*> species;
        const auto order=postorder(tree);
        std::vector<std::size_t> up(tree.nodes.size()),down(up.size());
        for(auto i:order) {
            const auto& v=tree.nodes[i];
            if(v.leaf()) {
                const auto& name=mapping ? mapping->at(v.label) : tree.nodes[tree.root].label;
                up[i]=parts.size();
                parts.push_back({none,none,1,&v.label,species.emplace(name,&name).first->second});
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
} // namespace aioi::detail
