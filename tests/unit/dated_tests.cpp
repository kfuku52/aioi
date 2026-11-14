#include "aioi/dated.hpp"
#include "aioi/error.hpp"
#include "aioi/likelihood.hpp"
#include "aioi/parameters.hpp"
#include <algorithm>
#include <cmath>
#include <iostream>
#include <limits>
#include <memory>
#include <numeric>
#include <stdexcept>
namespace {
std::size_t checks=0;
void expect(bool ok,const std::string& name) {++checks;if(!ok) throw std::runtime_error(name);}
void close(double a,double b,double tol,const std::string& name) {expect(std::isfinite(a)&&std::isfinite(b)&&std::abs(a-b)<=tol,name+": "+std::to_string(a)+" vs "+std::to_string(b));}
struct Shape;using Ptr=std::shared_ptr<Shape>;
struct Shape {std::string key;Ptr l,r;bool leaf() const {return !l;}};
Ptr join(Ptr a,Ptr b) {if(a->key>b->key) std::swap(a,b);return std::make_shared<Shape>(Shape{"("+a->key+","+b->key+")",a,b});}
std::map<unsigned,std::vector<Ptr>> generated;
std::vector<Ptr> trees(unsigned bits) {
    if(generated.contains(bits)) return generated.at(bits);
    std::vector<Ptr> result;
    if((bits&(bits-1))==0) {unsigned i=0;while((1U<<i)!=bits) ++i;result.push_back(std::make_shared<Shape>(Shape{std::string(1,static_cast<char>('a'+i)),{}, {}}));}
    else {const unsigned first=bits&(~bits+1);for(unsigned l=(bits-1)&bits;l;l=(l-1)&bits) {const unsigned r=bits^l;if(!r||!(l&first)) continue;for(const auto& a:trees(l)) for(const auto& b:trees(r)) result.push_back(join(a,b));}}
    generated[bits]=result;return result;
}
using Distribution=std::map<std::string,std::pair<Ptr,double>>;
Distribution channel(const Ptr& h,double eta) {
    if(h->leaf()) return {{h->key,{h,1}}};
    Distribution result;
    auto add=[&](Ptr shape,double probability) {const auto key=shape->key;auto& entry=result[key];entry.first=std::move(shape);entry.second+=probability;};
    const unsigned m=static_cast<unsigned>(!h->l->leaf())+static_cast<unsigned>(!h->r->leaf());
    for(const auto& [kl,l]:channel(h->l,eta)) for(const auto& [kr,r]:channel(h->r,eta)) {(void)kl;(void)kr;add(join(l.first,r.first),(m?1-eta:1)*l.second*r.second);}
    if(m&&eta>0) for(unsigned side=0;side<2;++side) {
        const auto v=side?h->r:h->l,c=side?h->l:h->r;if(v->leaf()) continue;
        for(const auto& [ka,a]:channel(v->l,eta)) for(const auto& [kb,b]:channel(v->r,eta)) for(const auto& [kc,z]:channel(c,eta)) {
            (void)ka;(void)kb;(void)kc;const double weight=eta/(2*m)*a.second*b.second*z.second;
            add(join(join(a.first,z.first),b.first),weight);add(join(join(b.first,z.first),a.first),weight);
        }
    }
    return result;
}
aioi::QualityResult quality(const aioi::Tree& s,double rho=1) {aioi::QualityResult q;for(const auto& label:s.leaf_labels()) q.species[label].detection=rho;return q;}

aioi::TimeMetadata times(const aioi::Tree& s,double stem=1) {
    aioi::TimeMetadata t;t.ages.resize(s.nodes.size());
    for(auto id:aioi::postorder(s)) for(auto c:s.nodes[id].children) t.ages[id]=std::max(t.ages[id],t.ages[c]+s.nodes[c].length.value_or(0));
    t.stem=stem;t.scale=t.ages[s.root]>0?t.ages[s.root]:stem;return t;
}
double integrated(const std::function<double(double)>& f,double horizon) {
    constexpr unsigned steps=20000;long double sum=f(0)+f(horizon);
    for(unsigned k=1;k<steps;++k) sum+=(k%2?4:2)*f(horizon*k/steps);
    return static_cast<double>(sum/(3*steps)); // Uniform origin average.
}
double bd_count(unsigned n,double t,double birth,double loss,double rho) {
    double a,b;
    if(birth==loss) a=b=birth*t/(1+birth*t);
    else {const double ex=std::exp(-(birth-loss)*t),den=birth-loss*ex;a=loss*(1-ex)/den;b=birth*(1-ex)/den;}
    const double den=1-b*(1-rho);
    if(n==0) return a+(1-a)*(1-b)*(1-rho)/den;
    return (1-a)*(1-b)*rho*std::pow(b*rho,n-1)/std::pow(den,n+1);
}
void analytic() {
    const auto s=aioi::parse_newick("S;",true);const auto t=times(s,1.3);std::map<std::string,std::string> m;for(char c='a';c<='f';++c) m[std::string(1,c)]="S";
    for(const auto rates:std::vector<aioi::DtlParameters>{{.6,0,0},{.7,0,.2},{.3,0,.3},{.2,0,.7}}) for(double rho:{0.,.4,1.}) {
        aioi::DatedDtl d(s,t,quality(s,rho),m,rates,"uniform",false,.004);
        const double z=1-integrated([&](double x) {return bd_count(0,x,rates.duplication,rates.loss,rho);},t.stem);
        close(d.ascertainment_probability(),z,2e-10,"Birth-death thinning empty observation integral");
        for(unsigned n=1;n<=5;++n) {
            double mass=0;for(const auto& h:trees((1U<<n)-1)) mass+=std::exp(d.evaluate(aioi::parse_newick(h->key+";",false)).log_likelihood);
            const double expected=integrated([&](double x) {return bd_count(n,x,rates.duplication,rates.loss,rho);},t.stem);
            close(mass,expected,2e-9,"All labelled trees vs analytic copy-count mass");
            if(rho==1&&rates.loss==0) close(mass,std::pow(1-std::exp(-rates.duplication*t.stem),n)/(n*rates.duplication*t.stem),2e-9,"Pure-birth analytic origin integral");
        }
        for(std::size_t k=0;k<d.extinction().size();k+=2) expect(d.biological_extinction()[k]<=d.extinction()[k]+1e-12,"Biological extinction <= empty observation");
        if(rho>0) {aioi::DatedDtl conditioned(s,t,quality(s,rho),m,rates,"uniform",true);const auto g=aioi::parse_newick("(a,b);",false);close(conditioned.evaluate(g).log_likelihood,d.evaluate(g).log_likelihood-std::log(z),1e-8,"Ascertainment uses same origin q");}
    }
    // Finite-time supercritical birth is valid; tau has no recipient on one branch.
    aioi::DatedDtl a(s,t,quality(s),m,{2,0,0},"uniform",false),b(s,t,quality(s),m,{2,5,0},"uniform",false);
    close(a.evaluate(aioi::parse_newick("(a,b);",false)).log_likelihood,b.evaluate(aioi::parse_newick("(a,b);",false)).log_likelihood,1e-8,"Zero recipients imply zero transfer hazard");
}
void rare_ascertainment() {
    const auto s=aioi::parse_newick("S;",true),g=aioi::parse_newick("a;",false);
    const auto t=times(s);
    const double minimum=std::numeric_limits<double>::denorm_min();
    const aioi::DatedDtl single(s,t,quality(s,minimum),{{"a","S"}},{0,0,0},"uniform",true);
    close(single.ascertainment_probability(),minimum,0,"Smallest positive uniform observation probability");
    close(single.evaluate(g).log_likelihood,0,2e-12,"Smallest positive detection conditions a singleton");
    const aioi::DatedDtl loss_only(s,t,quality(s,minimum),{{"a","S"}},{0,0,1},"uniform",true,.02);
    const auto lost=loss_only.evaluate(g);
    const double log_observed=std::log(minimum)+std::log(-std::expm1(-t.stem)/t.stem);
    close(lost.log_unconditional,log_observed,1e-7,"Loss-only singleton integrates subnormal detection before rescaling");
    close(lost.log_likelihood,0,1e-7,"Loss-only singleton conditions on the same observation probability");
    for(const auto origin:{"crown","uniform"}) for(const auto rho:{1e-8,1e-18,1e-200}) {
        for(const auto rates:std::vector<aioi::DtlParameters>{{0,0,0},{.7,0,.2},{.3,0,.3},{.2,0,.7}}) {
            const auto nonempty=[&](double x) {
                const auto diff=rates.duplication-rates.loss;
                if(diff==0) return rho/(1+rates.duplication*x*rho);
                return rho*std::exp(diff*x)/(1+rho*rates.duplication*std::expm1(diff*x)/diff);
            };
            const auto single=[&](double x) {
                const auto diff=rates.duplication-rates.loss;
                const auto integral=diff==0?x:std::expm1(diff*x)/diff;
                return rho*std::exp(diff*x)/std::pow(1+rho*rates.duplication*integral,2);
            };
            const bool crown=std::string_view(origin)=="crown";
            const double z=crown?rho:integrated(nonempty,t.stem);
            const double raw=crown?rho:integrated(single,t.stem);
            const aioi::DatedDtl d(s,t,quality(s,rho),{{"a","S"}},rates,origin,true);
            close(d.ascertainment_probability()/z,1,5e-8,"Rare observation normalizer against birth-death closed form");
            const auto score=d.evaluate(g);
            close(score.log_unconditional,std::log(raw),5e-8,"Rare singleton unconditional probability");
            close(score.log_likelihood,std::log(raw/z),5e-8,"Rare singleton conditioned probability");
        }
    }
    const aioi::DatedDtl empty(s,t,quality(s,0),{{"a","S"}},{.3,.2,.5},"uniform",false);
    close(empty.ascertainment_probability(),0,0,"Zero detection retains exact zero normalizer");
    bool rejected=false;
    try {const aioi::DatedDtl conditioned(s,t,quality(s,0),{{"a","S"}},{.3,.2,.5});}
    catch(const aioi::Error& error) {rejected=error.code()==aioi::ExitCode::input;}
    expect(rejected,"Conditioning on truly zero detection is rejected");
}
void dated_x_and_time() {
    const auto s=aioi::parse_newick("((A:0.5,B:0.5)AB:0.5,C:1)R;",true);const auto t=times(s,.7);
    const std::map<std::string,std::string> m{{"a","A"},{"b","B"},{"c","C"},{"d","A"},{"e","C"}};
    const auto q=quality(s,.7);aioi::DatedDtl dtl(s,t,q,m,{.3,.15,.2});
    for(unsigned n=1;n<=5;++n) {
        const auto shapes=trees((1U<<n)-1);std::map<std::string,double> raw;
        for(const auto& h:shapes) raw[h->key]=std::exp(dtl.evaluate(aioi::parse_newick(h->key+";",false)).log_unconditional);
        for(double eta:{0.,.25,.7,1.}) {
            std::map<std::string,double> expected;
            for(const auto& h:shapes) {double total=0;for(const auto& [key,entry]:channel(h,eta)) {total+=entry.second;expected[key]+=raw[h->key]*entry.second;}close(total,1,1e-12,"Forward latent-H X1 normalization");}
            for(const auto& g:shapes) {auto score=dtl.evaluate(aioi::parse_newick(g->key+";",false),eta);close(score.log_unconditional,std::log(expected[g->key]),2e-10,"Time-function inverse X1 vs all latent H");expect(score.bilinear_operations<=9*(n-1),"Raw B operation bound");}
        }
    }
    // Raw source support on disjoint branch lifetimes cannot create a direct
    // transfer, even when the supplied test functions have values off-support.
    auto u=dtl.leaf("a"),v=dtl.leaf("b");std::fill(u.values.begin(),u.values.end(),0);std::fill(v.values.begin(),v.values.end(),0);
    aioi::NodeId ab=0,aa=0,cc=0;for(aioi::NodeId id=0;id<s.nodes.size();++id) {if(s.nodes[id].label=="AB") ab=id;if(s.nodes[id].label=="A") aa=id;if(s.nodes[id].label=="C") cc=id;}
    u.log_scale=v.log_scale=0;
    for(std::size_t k=0;k<u.values.size();k+=2*s.nodes.size()) {u.values[k+ab]=1;v.values[k+aa]=1;}
    expect(!std::isfinite(dtl.log_probability(dtl.join(u,v))),"Noncontemporaneous direct transfer source is exactly zero");
    std::fill(u.values.begin(),u.values.end(),0);std::fill(v.values.begin(),v.values.end(),0);
    for(std::size_t k=0;k<u.values.size();k+=2*s.nodes.size()) {u.values[k+aa]=1;v.values[k+cc]=1;}
    expect(std::isfinite(dtl.log_probability(dtl.join(u,v))),"Contemporaneous direct transfer source has positive support");
    auto scaled=t;for(auto& x:scaled.ages) x*=17;scaled.stem*=17;scaled.scale*=17;
    aioi::DatedDtl other(s,scaled,q,m,{.3/17,.15/17,.2/17});
    const auto g=aioi::parse_newick("((a,c),(b,d));",false);
    close(other.evaluate(g,.3).log_likelihood,dtl.evaluate(g,.3).log_likelihood,2e-12,"Original time x17 and rate /17 invariance");
    aioi::DatedDtl coarse(s,t,q,m,{.3,.15,.2},"uniform",true,.04),fine(s,t,q,m,{.3,.15,.2},"uniform",true,.0025),finer(s,t,q,m,{.3,.15,.2},"uniform",true,.00125);
    const auto x=coarse.evaluate(g,.3).log_likelihood,y=fine.evaluate(g,.3).log_likelihood,z=finer.evaluate(g,.3).log_likelihood;
    expect(std::abs(y-z)<std::abs(x-z),"Grid/interpolation convergence");close(y,z,1e-8,"Strict grid limit agreement");
    for(const auto& active:dtl.contemporaneous_branches()) for(auto a:active) for(auto b:active) if(a!=b) {
        for(auto p=s.nodes[a].parent;p;p=s.nodes[*p].parent) expect(*p!=b,"No ancestor/descendant contemporaneous transfer");
        const double topa=a==s.root?t.ages[a]+t.stem:t.ages[*s.nodes[a].parent],topb=b==s.root?t.ages[b]+t.stem:t.ages[*s.nodes[b].parent];
        expect(std::max(t.ages[a],t.ages[b])<std::min(topa,topb),"Every direct recipient has positive overlapping lifetime");
    }
    const auto zero=aioi::parse_newick("((A:1,B:1):0,C:1);",true);auto tz=times(zero,0);
    aioi::DatedDtl deterministic(zero,tz,quality(zero),m,{0,0,0},"crown",false);
    close(deterministic.evaluate(aioi::parse_newick("((a,b),c);",false)).log_likelihood,0,0,"Simultaneous zero-length branching boundaries");
    expect(!std::isfinite(deterministic.evaluate(aioi::parse_newick("((a,c),b);",false)).log_likelihood),"Zero-event discordance impossible");
    close(deterministic.evaluate(aioi::parse_newick("((a,c),b);",false),.4).log_likelihood,std::log(.2),1e-12,"Zero-length boundary X1");
}
void scaled_undated() {
    const auto s=aioi::parse_newick("((A:1,B:1):1,C:1);",true);const auto q=quality(s,.7);const std::map<std::string,std::string> m{{"a","A"},{"b","B"},{"c","C"},{"d","A"}};
    const auto w=aioi::substitution_branch_weights(s);for(auto x:w) close(x,1,0,"Equal lengths recover unit exposures");
    aioi::UndatedDtl old(s,q,m,{.1,.05,.3}),weighted(s,q,m,{.1,.05,.3},"uniform",true,true,true,aioi::RecipientAggregation::explicit_sum,aioi::ReferenceSolve::scalar,aioi::OptimizedRecipients::positive_exceptions,w);
    const auto g=aioi::parse_newick("((a,c),(b,d));",false);close(old.evaluate(g,.4).log_likelihood,weighted.evaluate(g,.4).log_likelihood,0,"All w=1 returns exact existing model");
    auto other=s;for(auto& node:other.nodes) if(node.length) *node.length*=31;const auto w2=aioi::substitution_branch_weights(other);expect(w==w2,"Substitution-scale invariance");
    auto zero=s;zero.nodes[zero.nodes[zero.root].children[0]].length=0;const auto wz=aioi::substitution_branch_weights(zero);expect(std::find(wz.begin(),wz.end(),0)!=wz.end(),"Zero exposure preserved");
    for (const char* newick : {"(A:5e-324,B:0);", "(A:1.5e-323,B:0);"}) {
        const auto extreme=aioi::parse_newick(newick,true);
        expect(aioi::substitution_branch_weights(extreme)==std::vector<double>{1,2,0},
               "Subnormal substitution lengths preserve their exposure ratio");
    }
    const auto huge=aioi::parse_newick("(A:1e308,B:1e308);",true);
    expect(aioi::substitution_branch_weights(huge)==std::vector<double>{1,1,1},
           "Large equal lengths still recover unit exposures");
    for (const double bad_length : {-0.5,std::numeric_limits<double>::infinity()}) {
        auto invalid_tree=aioi::parse_newick("(A:1,B:1);",true);
        invalid_tree.nodes[1].length=bad_length;
        bool rejected=false;
        try { aioi::substitution_branch_weights(invalid_tree); }
        catch (const aioi::Error& error) { rejected=error.code()==aioi::ExitCode::input; }
        expect(rejected,"Invalid native branch lengths cannot enter scaled normalization");
    }
    auto missing=s;missing.nodes[missing.nodes[missing.root].children[0]].length.reset();bool rejected=false;try{aioi::substitution_branch_weights(missing);}catch(const aioi::Error&){rejected=true;}expect(rejected,"Missing substitution branch rejected");
}
void rounded_stem() {
    const auto s=aioi::parse_newick("(A:1,B:1);",true),g=aioi::parse_newick("(a,b);",false);
    const auto t=times(s,1e-18);
    const std::map<std::string,std::string> mapping{{"a","A"},{"b","B"}};
    for (const std::string origin : {"uniform","crown"}) {
        const aioi::DatedDtl model(s,t,quality(s),mapping,{0,0,0},origin,true);
        const double expected=origin=="crown"?0:std::log(t.stem/(2+t.stem));
        close(model.evaluate(g).log_likelihood,expected,1e-13,"Positive root stem below crown resolution");
        const auto branches=model.contemporaneous_branches();
        expect(branches.size()==2&&branches.back()==std::vector<aioi::NodeId>{s.root},
               "The short root stem has its own positive-duration epoch");
    }
    const auto tiny=times(s,std::numeric_limits<double>::denorm_min());
    const aioi::DatedDtl model(s,tiny,quality(s),mapping,{0,0,0},"uniform",true);
    const double expected=std::log(tiny.stem)-std::log(2.);
    close(model.evaluate(g).log_likelihood,expected,2e-12,"Finite log likelihood below the smallest double probability");
}
}
int main() {try {analytic();rare_ascertainment();dated_x_and_time();scaled_undated();rounded_stem();std::cout<<checks<<" dated/scaled checks passed\n";return 0;}catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 1;}}
