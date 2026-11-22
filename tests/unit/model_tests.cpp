#include "aioi/likelihood.hpp"
#include "aioi/reconciliation.hpp"
#include "aioi/error.hpp"
#include "aioi/search.hpp"
#include "aioi/sha256.hpp"
#include "aioi/parameters.hpp"
#include "aioi/optimize.hpp"
#include "aioi/timing.hpp"
#include <algorithm>
#include <cmath>
#include <iostream>
#include <locale>
#include <map>
#include <memory>
#include <numeric>
#include <random>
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
void codon_search_workspace_tests() {
    // Globally distinct sites can still share the same partial on the a,b cherry.
    aioi::Alignment alignment;
    alignment.datatype=aioi::Datatype::codon;
    alignment.sites=83;alignment.columns=3*alignment.sites;
    for(std::size_t site=0;site<alignment.sites;++site) {
        alignment.masks["a"].push_back(site%7==0?3:1);
        alignment.masks["b"].push_back(site%5==0?15:2);
        alignment.masks["c"].push_back(std::uint64_t{1}<<(site%61));
        alignment.masks["d"].push_back(std::uint64_t{1}<<(site/61));
    }
    auto tree=aioi::parse_newick("((a:0.13,b:0.27):0.19,(c:0.31,d:0.12):0.22);",false);
    const auto model=aioi::parse_model("GY94+F3X4+R4+I",alignment.datatype);
    aioi::SubstitutionParameters parameters;
    auto substitution=aioi::make_substitution(model,alignment.datatype,parameters);
    aioi::SequenceLikelihood cached(alignment,substitution),full(alignment,substitution,false);
    expect(cached.pattern_count()>=64,"Codon test exercises subtree pattern reuse");
    const auto edge=tree.nodes[tree.root].children.front();
    for(unsigned round=0;round<5;++round) {
        for(auto id:aioi::postorder(tree)) if(id!=tree.root)
            tree.nodes[id].length=.01*static_cast<double>(round*tree.nodes.size()+id+1);
        if(round==3) {
            parameters.omega=.4;parameters.invariant_fraction=.25;
            substitution=aioi::make_substitution(model,alignment.datatype,parameters);
            cached.set_substitution(substitution);full.set_substitution(substitution);
        }
        close(cached.evaluate(tree),full.evaluate(tree),1e-10,"Codon transition reuse with changing lengths and Q");
        auto profile=cached.edge_likelihood(tree,edge);
        auto trial=tree;trial.nodes[edge].length=.2;
        close(profile.evaluate(.2),full.evaluate(trial),1e-9,"Codon edge profile with one-hot and ambiguous tips");
    }
}
void sequence_tests() {
    const auto a=aioi::parse_fasta(">a\nACGTNRACGTAC\n>b\nACGTR?ACGTTC\n>c\nTCGTN-ACGTGC\n>d\nTCGTNYACGTGC\n","dna");
    const auto tree=aioi::parse_newick("((a:0.13,b:0.27):0.19,(c:0.31,d:0.12):0.22);",false);
    const auto patterns=aioi::compress_patterns(a);expect(patterns.masks.size()<a.sites,"Pattern compression");
    for(const std::string model:{"JC","HKY","GTR","JC+G4","HKY+G4+I","GTR+G8"}) {
        aioi::SubstitutionParameters params;params.frequencies={.17,.21,.33,.29};params.exchangeabilities={1,3,2,.7,4,1.2};params.gamma_shape=.7;
        const auto s=aioi::make_substitution(aioi::parse_model(model,aioi::Datatype::dna),aioi::Datatype::dna,params);double mean=0;
        for(std::size_t i=0;i<4;++i) {
            mean-=s.frequencies[i]*s.q[i*4+i];double row=0,stationary=0;
            for(std::size_t j=0;j<4;++j) {row+=s.q[i*4+j];stationary+=s.frequencies[j]*s.q[j*4+i];close(s.frequencies[i]*s.q[i*4+j],s.frequencies[j]*s.q[j*4+i],1e-14,"Detailed balance");}
            close(row,0,1e-14,"Q row sum");close(stationary,0,1e-14,"Stationarity");
        }
        close(mean,1,1e-14,"Unit mean Q");double rate_mean=0,weight_sum=0;
        for(std::size_t i=0;i<s.rates.size();++i) {rate_mean+=s.rates[i]*s.weights[i];weight_sum+=s.weights[i];}
        close(rate_mean,1,1e-12,"ASRV overall mean");close(weight_sum,1,1e-14,"ASRV weights");
        for(double time:{0.,.001,.5,10.}) {const auto p=s.transition(time);for(std::size_t i=0;i<4;++i) {double row=0;for(std::size_t j=0;j<4;++j) {expect(p[i*4+j]>=0,"P nonnegative");row+=p[i*4+j];if(time==0) close(p[i*4+j],i==j?1:0,0,"P(0)");}close(row,1,1e-12,"Stochastic transition");}}
        // Uniformization independently checks the symmetric eigensystem.
        double lambda=0;for(std::size_t i=0;i<4;++i) lambda=std::max(lambda,-s.q[i*4+i]);
        std::vector<double> power(16,0),sum(16,0),r=s.q;for(double& x:r) x/=lambda;
        for(std::size_t i=0;i<4;++i) {power[i*4+i]=1;r[i*4+i]+=1;}
        double coefficient=std::exp(-lambda*.5);
        for(unsigned k=0;k<100;++k) {for(std::size_t i=0;i<16;++i) sum[i]+=coefficient*power[i];std::vector<double> next(16,0);for(std::size_t i=0;i<4;++i) for(std::size_t j=0;j<4;++j) for(std::size_t l=0;l<4;++l) next[i*4+j]+=power[i*4+l]*r[l*4+j];power=next;coefficient*=lambda*.5/(k+1);}
        const auto actual=s.transition(.5);for(std::size_t i=0;i<16;++i) close(actual[i],sum[i],1e-12,"Independent matrix exponential");
        aioi::SequenceLikelihood backend(a,s);const double expected=aioi::reference_sequence_log_likelihood(tree,patterns,s);
        close(backend.evaluate(tree),expected,1e-8,"CPU BEAGLE vs scaled pruning");close(backend.evaluate(tree),expected,1e-8,"Repeated scalers reset");
        for(auto id:aioi::postorder(tree)) if(id!=tree.root) {
            const auto edge=backend.edge_likelihood(tree,id);
            auto legacy_edge=edge;legacy_edge.mixture_centers.clear();legacy_edge.category_scales.clear();
            for(double length:{0.,1e-12,.01,.5,10.}) {auto t=tree;t.nodes[id].length=length;close(edge.evaluate(length),backend.evaluate(t),1e-8,"Single-edge spectral likelihood vs full BEAGLE");close(edge.evaluate(length),legacy_edge.evaluate(length),1e-10,"Cached ASRV mixture vs full log-sum-exp");}
            for(double length:{.01,.5,1.}) {
                const double step=1e-5;const auto derivatives=edge.derivatives(length);
                close(derivatives[0],edge.evaluate(length),1e-8,"Derivative evaluation matches actual likelihood");
                close(derivatives[1],(edge.evaluate(length+step)-edge.evaluate(length-step))/(2*step),1e-3,"Analytic edge gradient vs central differences");
                close(derivatives[2],(edge.evaluate(length+step)-2*edge.evaluate(length)+edge.evaluate(length-step))/(step*step),1e-2,"Analytic edge Hessian vs central differences");
            }
        }
    }
    aioi::SubstitutionParameters wide_rates;
    wide_rates.free_rate_rates={1e-308,1.1};
    wide_rates.free_rate_weights={.1,1.};
    const auto free_rate=aioi::make_substitution(aioi::parse_model("JC+R2",aioi::Datatype::dna),
                                                 aioi::Datatype::dna,wide_rates);
    auto long_tree=tree;
    const auto long_edge=tree.nodes[tree.root].children.front();
    aioi::SequenceLikelihood free_backend(a,free_rate);
    const auto profile=free_backend.edge_likelihood(tree,long_edge);
    long_tree.nodes[long_edge].length=1.4e308;
    const auto long_score=free_backend.evaluate(long_tree);
    close(profile.evaluate(1.4e308),long_score,1e-10,"FreeRate edge avoids intermediate overflow");
    close(profile.derivatives(1.4e308)[0],long_score,1e-10,"FreeRate derivative score avoids intermediate overflow");

    const auto jc=aioi::make_substitution(aioi::parse_model("JC+G4",aioi::Datatype::dna),aioi::Datatype::dna);
    const double decay=std::exp(-4*.3/3);const auto p=jc.transition(.3);close(p[0],.25+.75*decay,1e-14,"JC diagonal");close(p[1],.25-.25*decay,1e-14,"JC off diagonal");
    double previous=0;for(unsigned i=1;i<=4;++i) {const double x=i==4?0:-std::log(1-i/4.0);const double cdf=i==4?1:1-(x+1)*std::exp(-x);close(jc.rates[i-1],4*(cdf-previous),1e-12,"Gamma bin conditional mean");previous=cdf;}
    const auto rerooted=aioi::parse_newick("(a:0.05,(b:0.27,(c:0.31,d:0.12):0.41):0.08);",false);
    aioi::SequenceLikelihood backend(a,jc);close(backend.evaluate(tree),backend.evaluate(rerooted),1e-8,"Reversible reroot invariance");
    for(double shape:{.01,.05,100.}) {
        aioi::SubstitutionParameters parameters;parameters.gamma_shape=shape;
        const auto s=aioi::make_substitution(aioi::parse_model("JC+G16",aioi::Datatype::dna),aioi::Datatype::dna,parameters);
        double mean=0;for(std::size_t i=0;i<s.rates.size();++i) {expect(s.rates[i]>0,"Extreme gamma rates positive");if(i) expect(s.rates[i]>=s.rates[i-1],"Gamma rates ordered");mean+=s.rates[i]*s.weights[i];}close(mean,1,1e-12,"Extreme gamma mean");
    }
    for(double time:{1e3,1e16}) {const auto p_large=jc.transition(time);for(double probability:p_large) close(probability,.25,1e-12,"Long-branch stationary limit");}

    const auto gtr=aioi::parse_model("GTR",aioi::Datatype::dna);
    aioi::SubstitutionParameters ordinary;
    ordinary.frequencies={.125,.125,.25,.5};
    ordinary.exchangeabilities={1.,2.,3.,4.,5.,6.};
    const auto expected=aioi::make_substitution(gtr,aioi::Datatype::dna,ordinary);
    auto tiny=ordinary;
    for(auto& rate:tiny.exchangeabilities) rate*=std::numeric_limits<double>::denorm_min();
    const auto rescaled=aioi::make_substitution(gtr,aioi::Datatype::dna,tiny);
    expect(rescaled.q==expected.q,"GTR common subnormal scale preserves Q");
    expect(rescaled.transition(.3)==expected.transition(.3),"GTR common subnormal scale preserves transition");
    ordinary.frequencies={1e-11,.2,.3,.50000000008};
    ordinary.exchangeabilities.assign(6,1.);
    const auto ordinary_scale=aioi::make_substitution(gtr,aioi::Datatype::dna,ordinary);
    ordinary.exchangeabilities.assign(6,std::ldexp(1.,1023));
    const auto large_scale=aioi::make_substitution(gtr,aioi::Datatype::dna,ordinary);
    expect(large_scale.q==ordinary_scale.q,"GTR common power-of-two high scale preserves Q");
    ordinary.exchangeabilities.assign(6,std::numeric_limits<double>::max());
    const auto max_scale=aioi::make_substitution(gtr,aioi::Datatype::dna,ordinary);
    const auto ordinary_transition=ordinary_scale.transition(.3),max_transition=max_scale.transition(.3);
    for(std::size_t i=0;i<max_transition.size();++i)
        close(max_transition[i],ordinary_transition[i],1e-14,"GTR largest common scale preserves transition");
}
void dtl_tests() {
    const auto one=aioi::parse_newick("S;",true);std::map<std::string,std::string> mapping;for(char c='a';c<='f';++c) mapping[std::string(1,c)]="S";
    aioi::UndatedDtl birth(one,quality(one),mapping,{.2,0,0},"crown",false);const double pd=.2/1.2,ps=1/1.2;
    for(unsigned n=1;n<=6;++n) {double mass=0;for(const auto& h:trees((1U<<n)-1)) mass+=std::exp(birth.evaluate(aioi::parse_newick(h->key+";",false)).log_likelihood);const double catalan=std::tgamma(2*n-1.0)/(std::tgamma(n+1.0)*std::tgamma(n));close(mass,catalan*std::pow(pd,n-1)*std::pow(ps,n),1e-13,"Pure-birth labelled mass");}
    bool rejected=false;try {aioi::UndatedDtl invalid(one,quality(one),mapping,{2,0,0});} catch(const aioi::Error& e) {rejected=e.code()==aioi::ExitCode::input;}expect(rejected,"Reject supercritical process");
    for(double detection:{.2,.6,1.}) {
        aioi::UndatedDtl sampled(one,quality(one,detection),mapping,{.2,0,.15},"uniform",true);const double e=sampled.extinction()[0],d=.2/1.35,t=1/1.35;
        close(e,.15/1.35+d*e*e+t*(1-detection),1e-13,"Extinction fixed point");const double denominator=1-2*d*e;double mass=0;
        for(unsigned n=1;n<=100;++n) {const double lc=std::lgamma(2*n-1.0)-std::lgamma(n+1.0)-std::lgamma(n);mass+=std::exp(lc+(n-1)*std::log(d)+n*std::log(t*detection)-(2*n-1)*std::log(denominator));}
        expect(4*d*t*detection/(denominator*denominator)<.8,"Geometric tail bound < 0.8^100/(1-0.8)");close(mass,1-e,1e-12,"All nonempty copy counts mass");close(mass/sampled.ascertainment_probability(),1,1e-12,"Ascertainment normalization");expect(sampled.biological_extinction()[0]<=e+1e-14,"Biological extinction <= empty observation");const double biological=sampled.biological_extinction()[0];close(sampled.extinction_residual(),std::max(std::abs(e-(.15/(1+.2+.15)+.2/(1+.2+.15)*e*e+1/(1+.2+.15)*(1-detection))),std::abs(biological-(.15/(1+.2+.15)+.2/(1+.2+.15)*biological*biological))),3e-16,"Diagnostic is the actual returned fixed-point residual");
    }
    const auto s=aioi::parse_newick("((A,B),C);",true);mapping={{"a","A"},{"b","B"},{"c","C"},{"d","A"},{"e","B"},{"f","C"}};
    aioi::UndatedDtl deterministic(s,quality(s),mapping,{0,0,0},"crown",false);
    close(deterministic.evaluate(aioi::parse_newick("((a,b),c);",false)).log_likelihood,0,0,"Zero-DTL concordant");expect(!std::isfinite(deterministic.evaluate(aioi::parse_newick("((a,c),b);",false)).log_likelihood),"Zero-DTL impossible discordance");close(deterministic.evaluate(aioi::parse_newick("((a,c),b);",false),.3).log_likelihood,std::log(.15),1e-14,"X1 discordance");close(deterministic.evaluate(aioi::parse_newick("((a,b),c);",false),.3).log_likelihood,std::log(.7),1e-14,"X1 unchanged");
    auto q=quality(s,.72);q.species["B"].detection=.85;q.species["C"].detection=.6;aioi::UndatedDtl dtl(s,q,mapping,{.08,.04,.15},"uniform",true);
    aioi::UndatedDtl batched(s,q,mapping,{.08,.04,.15},"uniform",true,false,false,aioi::RecipientAggregation::positive_subtrees,aioi::ReferenceSolve::batched);
    for(unsigned n=1;n<=6;++n) {
        const auto shapes=trees((1U<<n)-1);std::map<std::string,double> raw;for(const auto& h:shapes) raw[h->key]=std::exp(dtl.evaluate(aioi::parse_newick(h->key+";",false),0).log_unconditional);
        for(double eta:{0.,.13,.7,1.}) {
            std::map<std::string,double> expected;
            for(const auto& h:shapes) {double normalization=0;for(const auto& [key,entry]:channel(h,eta)) {normalization+=entry.second;expected[key]+=raw[h->key]*entry.second;}close(normalization,1,1e-12,"Forward X1 normalization");}
            for(const auto& g:shapes) {const auto score=dtl.evaluate(aioi::parse_newick(g->key+";",false),eta);close(score.log_unconditional,std::log(expected[g->key]),1e-9,"DTLX inverse inside vs all latent trees");const auto batch=batched.evaluate(aioi::parse_newick(g->key+";",false),eta);close(batch.log_unconditional,std::log(expected[g->key]),1e-9,"Batched independent DTLX vs all latent trees");expect(batch.bilinear_operations<=9*(n-1),"Batched raw B operation bound");expect(score.bilinear_operations<=9*(n-1),"X1 B operation bound");}
        }
    }
    auto low=q;for(auto& [label,item]:low.species) {(void)label;item.detection*=.5;}aioi::UndatedDtl lower(s,low,mapping,{.08,.04,.15});for(std::size_t i=0;i<s.nodes.size();++i) expect(lower.extinction()[i]>=dtl.extinction()[i],"Detection monotonicity");
}
}
void search_tests() {
    expect(aioi::sha256("")=="e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855","SHA256 empty");
    expect(aioi::sha256("abc")=="ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad","SHA256 abc");
    expect(aioi::sha256("abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq")=="248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1","SHA256 multiblock");
    struct GroupedDigits : std::numpunct<char> {
        char do_thousands_sep() const override {return ':';}
        std::string do_grouping() const override {return "\3";}
    };
    struct RestoreLocale {
        std::locale previous;
        ~RestoreLocale() {std::locale::global(previous);}
    };
    {
        const RestoreLocale locale{std::locale::global(std::locale(std::locale::classic(),new GroupedDigits))};
        expect(aioi::sha256("abc")=="ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad","SHA256 ignores digit grouping");
    }
    const auto a=aioi::parse_fasta(">a\nAAAAAAAAAACCCCCCCCCC\n>b\nAAAAAAAAAACCCCCCCCCT\n>c\nTTTTTTTTTTGGGGGGGGGG\n>d\nTTTTTTTTTTGGGGGGGGGA\n","dna");
    const auto model=aioi::make_substitution(aioi::parse_model("JC",aioi::Datatype::dna),aioi::Datatype::dna);aioi::SequenceLikelihood sequence(a,model);
    const auto initial=aioi::parse_newick("((a:0.1,c:0.1):0.1,(b:0.1,d:0.1):0.1);",false);
    const auto before=aioi::canonical_newick(initial);const auto neighbors=aioi::nni_neighbors(initial);
    expect(!neighbors.empty(),"Nontrivial NNI neighborhood");
    for(const auto& candidate:neighbors) {
        expect(candidate.leaf_labels()==initial.leaf_labels(),"NNI keeps gene labels");
        expect(aioi::postorder(candidate).size()==initial.nodes.size(),"NNI keeps node count and connectivity");
        for(auto id:aioi::postorder(candidate)) for(auto c:candidate.nodes[id].children) expect(candidate.nodes[c].parent==id,"NNI parent child consistency");
        close(sequence.evaluate(candidate),aioi::reference_sequence_log_likelihood(candidate,aioi::compress_patterns(a),model),1e-8,"NNI candidate independent full score");
    }
    expect(aioi::canonical_newick(initial)==before,"Candidate generation preserves starting tree");
    const auto roots=aioi::root_candidates(initial);expect(roots.size()==5,"All unrooted edge root positions");
    for(const auto& rooted:roots) {
        expect(rooted.leaf_labels()==initial.leaf_labels(),"Rooting keeps labels");
        expect(aioi::postorder(rooted).size()==initial.nodes.size(),"Rooting keeps connected node count");
        close(sequence.evaluate(rooted),sequence.evaluate(initial),1e-8,"Every root preserves reversible sequence likelihood");
        for(auto id:aioi::postorder(rooted)) for(auto c:rooted.nodes[id].children) expect(rooted.nodes[c].parent==id,"Root parent consistency");
    }
    const auto unrooted=aioi::parse_newick("(a:0.1,c:0.1,(b:0.1,d:0.1):0.2);",false);
    expect(unrooted.unrooted,"Unrooted input detected");
    for(const auto& rooted:aioi::root_candidates(unrooted)) close(sequence.evaluate(rooted),sequence.evaluate(initial),1e-8,"Unrooted-to-rooted preserves edge lengths");
    const auto spr=aioi::spr_neighbors(initial);expect(spr.size()>neighbors.size(),"SPR expands the NNI neighborhood");
    for(const auto& candidate:spr) {
        expect(candidate.leaf_labels()==initial.leaf_labels(),"SPR keeps labels");
        expect(aioi::postorder(candidate).size()==initial.nodes.size(),"SPR keeps node count and connectivity");
        for(auto id:aioi::postorder(candidate)) for(auto c:candidate.nodes[id].children) expect(candidate.nodes[c].parent==id,"SPR parent consistency");
        close(sequence.evaluate(candidate),aioi::reference_sequence_log_likelihood(candidate,aioi::compress_patterns(a),model),1e-8,"SPR independent full score");
    }
    expect(aioi::spr_neighbors(initial,1).size()<=spr.size(),"SPR radius restricts actual candidates");
    const auto pair=aioi::parse_fasta(">a\nAAAAAAAAAAAAAAAAAAAA\n>b\nAAAACAAAAAAAAACAAAAA\n","dna");
    aioi::SequenceLikelihood pair_sequence(pair,model);
    const auto pair_tree=aioi::parse_newick("(a:0.1,b:0.1);",false);
    const auto pair_result=aioi::search_nni(pair_tree,pair_sequence,nullptr,0,{10000,20,true});
    const double analytic=-.75*std::log(1-4*(2.0/20)/3);
    const auto& pc=pair_result.tree.nodes[pair_result.tree.root].children;
    close(*pair_result.tree.nodes[pc[0]].length+*pair_result.tree.nodes[pc[1]].length,analytic,1e-5,"Continuous branches vs analytic two-tip JC maximum");
    const auto analytic_tree=aioi::parse_newick("(a:"+std::to_string(analytic/2)+",b:"+std::to_string(analytic/2)+");",false);
    close(pair_result.score.sequence,pair_sequence.evaluate(analytic_tree),2e-8,"Continuous JC optimum within objective tolerance");
    const auto st=aioi::parse_newick("((A,B),C);",true);
    aioi::UndatedDtl root_dtl(st,quality(st),{{"a","A"},{"b","B"},{"c","C"}},{.01,0,.02});
    for(std::size_t budget=1;budget<=120;++budget) {
        aioi::SearchOptions options;options.max_evaluations=budget;options.max_rounds=100;options.root_search="all";options.topology_moves="spr";
        const auto partial=aioi::search_nni(initial,sequence,nullptr,0,options);
        expect(partial.evaluations<=budget,"Every budget respected during continuous refinement");
        close(partial.score.objective,sequence.evaluate(partial.tree),1e-8,"Budget retains the actual returned tree's score");
        expect(partial.score.objective>=sequence.evaluate(initial)-1e-8,"Partial continuous optimization never regresses");
    }
    const auto six=aioi::parse_newick("(((a:0.1,b:0.2):0.1,c:0.3):0.2,(d:0.1,(e:0.2,f:0.1):0.1):0.2);",false);
    const auto six_text=aioi::canonical_newick(six);
    const auto six_neighbors=aioi::spr_neighbors(six);
    expect(six_neighbors.size()>20,"Nontrivial six-tip distant SPR candidates");
    for(const auto& candidate:six_neighbors) {
        expect(aioi::postorder(candidate).size()==six.nodes.size(),"Distant SPR connectivity");
        expect(candidate.leaf_labels()==six.leaf_labels(),"Distant SPR labels");
        for(auto id:aioi::postorder(candidate)) {
            expect(candidate.nodes[id].children.size()==0||candidate.nodes[id].children.size()==2,"Distant SPR binary nodes");
            for(auto c:candidate.nodes[id].children) expect(candidate.nodes[c].parent==id,"Distant SPR parents");
        }
    }
    expect(aioi::canonical_newick(six)==six_text,"Distant SPR preserves the source tree");
    const auto root_alignment=aioi::parse_fasta(">a\nACGT\n>b\nACGT\n>c\nACGT\n","dna");
    aioi::SequenceLikelihood root_sequence(root_alignment,model);
    const auto wrong=aioi::parse_newick("((a:0.1,c:0.1):0.1,b:0.1);",false);
    aioi::SearchOptions ro;ro.optimize_branches=false;ro.root_search="all";
    const auto root_result=aioi::search_nni(wrong,root_sequence,&root_dtl,0,ro);
    expect(root_result.root_moves>0,"Joint root search improves reconciliation");
    expect(aioi::canonical_newick(root_result.tree,false)==aioi::canonical_newick(aioi::parse_newick("((a,b),c);",false),false),"Root search recovers species-concordant root");

    const auto initial_score=sequence.evaluate(initial);const auto searched=aioi::search_nni(initial,sequence,nullptr,0,{1000,20,false});
    expect(!searched.budget_exhausted&&searched.accepted_moves>0,"NNI finds improvement and reaches local stopping rule");
    expect(searched.score.objective>initial_score,"Accepted joint score increases");
    for(const auto& candidate:aioi::nni_neighbors(searched.tree)) expect(sequence.evaluate(candidate)<=searched.score.objective+1e-8,"Completed neighborhood has no improving candidate");
    const auto limited=aioi::search_nni(initial,sequence,nullptr,0,{2,20,false});
    expect(limited.budget_exhausted&&limited.evaluations==2,"Budget exhaustion classified");
    expect(limited.score.objective>=initial_score,"Budget retains best evaluated score");
    const auto optimized=aioi::search_nni(initial,sequence,nullptr,0,{1000,20,true});
    expect(optimized.score.objective>=initial_score&&optimized.branch_updates>0,"Branch sweeps improve all-site score");
    close(optimized.score.objective,sequence.evaluate(optimized.tree),1e-8,"Returned best tree and score agree");
}
void sister_gtr_start_tests() {
    const auto tree=aioi::parse_newick("(a:0.05,b:0.05);",false);
    for(const auto& name:{"signal","misleading","ambiguous","protein"}) {
        const std::string scenario=name;
        const bool protein=scenario=="protein";
        std::string a(16,'A'),b(16,'G');
        if(scenario=="misleading") {
            for(unsigned i=0;i<256;++i) { a+="ACGT"[i%4]; b+='?'; }
        } else if(scenario=="ambiguous") {
            b.assign(16,'R');
        } else if(protein) {
            a.assign(16,'W');b.assign(16,'Y');
        }
        aioi::ValidationReport report;
        report.reconciliation="none";
        report.alignment=aioi::parse_fasta(">a\n"+a+"\n>b\n"+b+"\n",protein?"aa":"dna");
        report.model=aioi::parse_model(protein?"LG+R4":"GTR+R4",report.alignment.datatype);
        report.species_tree=aioi::parse_newick("S;",true);
        report.quality=quality(report.species_tree);
        aioi::SubstitutionParameters parameters;
        aioi::DtlParameters dtl_parameters;
        std::unique_ptr<aioi::ReconciliationBackend> no_dtl;
        aioi::SequenceLikelihood scorer(report.alignment,aioi::make_substitution(report.model,report.alignment.datatype,parameters));
        aioi::SearchModel model{scorer,nullptr,0,{}};
        aioi::ParameterEstimator fit(report,{{"a","S"},{"b","S"}},"uniform",true,false,parameters,dtl_parameters,no_dtl,model);
        auto score=aioi::score_tree(tree,scorer,nullptr,0);
        const auto initial=score;const auto incumbent=parameters;
        std::size_t used=1;
        if(!protein) {
            expect(!fit.screen_gtr_start(tree,score,used,1),"GTR proposal ignored exhausted evaluation cap");
            expect(used==1 && initial.objective==score.objective,"Unaffordable GTR proposal changed incumbent");
        }
        expect(fit.screen_gtr_start(tree,score,used,2),"GTR proposal did not finish within one trial");
        const bool tried=scenario=="signal" || scenario=="misleading";
        expect(used==(tried?2u:1u),"Wrong number of charged GTR evaluations");
        if(scenario=="signal") {
            expect(score.objective>initial.objective && parameters.exchangeabilities.back()==1.,"Favorable GTR proposal was lost");
        } else {
            expect(score.objective==initial.objective && parameters.frequencies==incumbent.frequencies &&
                   parameters.exchangeabilities==incumbent.exchangeabilities,"Skipped or rejected GTR proposal changed incumbent");
        }
        const auto installed=aioi::make_substitution(report.model,report.alignment.datatype,parameters);
        const auto independent=aioi::reference_sequence_log_likelihood(tree,aioi::compress_patterns(report.alignment),installed);
        close(score.sequence,independent,1e-8,"Screened GTR state failed independent pruning");
        close(scorer.evaluate(tree),independent,1e-8,"GTR proposal left the active scorer at a different state");
    }
}
void parameter_tests() {
    const auto parabola=aioi::maximize_bounded(0,10,8,-std::pow(8-2.31,2),[](double x,double& f) {f=-std::pow(x-2.31,2);return true;});
    close(parabola.x,2.31,1e-5,"Brent analytic interior maximum");
    const auto boundary=aioi::maximize_bounded(0,1,.3,.3,[](double x,double& f) {f=x;return true;});
    close(boundary.x,1,0,"Exact endpoint maximum");
    const auto correlated=aioi::maximize_simplex({.1,.1},-std::pow(.1+.1-1.2,2)-.01*std::pow(.1-.1-.3,2),0,2,[](const auto& x,double& f) {f=-std::pow(x[0]+x[1]-1.2,2)-.01*std::pow(x[0]-x[1]-.3,2);return true;});
    close(correlated.x[0],.75,3e-4,"Simplex correlated quadratic maximum x");close(correlated.x[1],.45,3e-4,"Simplex correlated quadratic maximum y");
    unsigned calls=0;const auto partial=aioi::maximize_bounded(0,10,5,-25,[&](double x,double& f) {if(calls++==3) return false;f=-x*x;return true;});
    expect(!partial.complete&&partial.value>=-25,"Interrupted scalar fit preserves best");
    aioi::ValidationReport r;r.species_tree=aioi::parse_newick("S;",true);r.quality=quality(r.species_tree);
    r.model=aioi::parse_model("JC",aioi::Datatype::dna);r.alignment=aioi::parse_fasta(">a\nACGT\n>b\nACGT\n>c\nACGT\n","dna");r.reconciliation="DL";
    auto tree=aioi::parse_newick("((a:0.1,b:0.1):0.1,c:0.1);",false);
    std::map<std::string,std::string> mapping{{"a","S"},{"b","S"},{"c","S"}};
    aioi::SubstitutionParameters sp;aioi::DtlParameters p{.01,0,.05};
    aioi::SequenceLikelihood seq(r.alignment,aioi::make_substitution(r.model,aioi::Datatype::dna,sp));
    std::unique_ptr<aioi::ReconciliationBackend> d=std::make_unique<aioi::UndatedDtl>(r.species_tree,r.quality,mapping,p,"crown",true);
    aioi::SearchModel model{seq,d.get(),0,{}};auto score=aioi::score_tree(tree,seq,d.get(),0);const double initial=score.objective;
    aioi::ParameterEstimator fit(r,mapping,"crown",true,false,sp,p,d,model);std::size_t n=1;
    expect(fit.fit(tree,score,n,10000),"DTL ML fit completes");expect(score.objective>initial,"DTL ML improves actual likelihood");
    aioi::UndatedDtl analytic(r.species_tree,r.quality,mapping,{2.0/3,0,0},"crown",true);
    // For a single species, conditioning on a nonempty tree gives a binary
    // branching law. Its n=3 maximum has effective pd=(n-1)/(2n-1)=2/5.
    close(score.reconciliation,analytic.evaluate(tree).log_likelihood,2e-5,"DTL ML vs analytic conditioned three-copy maximum");
    close(score.objective,aioi::score_tree(tree,seq,d.get(),model.eta).objective,1e-9,"Parameter fit returns matching model and score");
    expect(p.transfer==0&&d->finite_process_bound()<1,"DL zero axis and finite domain retained");
    auto r1=r;r1.reconciliation="none";r1.model=aioi::parse_model("HKY",aioi::Datatype::dna);r1.alignment=aioi::parse_fasta(">a\nAAAAAAAACCCCGGGGGGTT\n","dna");
    const auto leaf=aioi::parse_newick("a;",false);aioi::SubstitutionParameters q;
    aioi::SequenceLikelihood s1(r1.alignment,aioi::make_substitution(r1.model,aioi::Datatype::dna,q));std::unique_ptr<aioi::ReconciliationBackend> no_dtl;
    aioi::SearchModel m1{s1,nullptr,0,{}};auto sc=aioi::score_tree(leaf,s1,nullptr,0);aioi::ParameterEstimator f1(r1,{{"a","S"}},"crown",true,false,q,p,no_dtl,m1);n=1;
    for(unsigned pass=0;pass<8;++pass) expect(f1.fit(leaf,sc,n,10000),"Frequency ML completes");
    for(unsigned i=0;i<4;++i) close(q.frequencies[i],std::vector<double>{.4,.2,.3,.1}[i],2e-4,"Frequency ML vs multinomial analytic maximum");
    close(sc.sequence,aioi::reference_sequence_log_likelihood(leaf,aioi::compress_patterns(r1.alignment),aioi::make_substitution(r1.model,aioi::Datatype::dna,q)),1e-8,"Estimated Q independent pruning");
    auto rg=r;rg.reconciliation="none";rg.model=aioi::parse_model("GTR+G4+I",aioi::Datatype::dna);
    aioi::SubstitutionParameters gp;aioi::SequenceLikelihood gs(rg.alignment,aioi::make_substitution(rg.model,aioi::Datatype::dna,gp));
    aioi::SearchModel gm{gs,nullptr,0,{}};auto gc=aioi::score_tree(tree,gs,nullptr,0);const double g_before=gc.sequence;n=1;
    aioi::ParameterEstimator gf(rg,mapping,"uniform",true,false,gp,p,no_dtl,gm);expect(gf.fit(tree,gc,n,10000),"Joint DNA/Gamma/I parameter fit completes");
    expect(gc.sequence>=g_before-1e-8&&gp.exchangeabilities.back()==1,"DNA ML improves and keeps identifiable GTR anchor");
    close(gc.sequence,aioi::reference_sequence_log_likelihood(tree,aioi::compress_patterns(rg.alignment),aioi::make_substitution(rg.model,aioi::Datatype::dna,gp)),1e-8,"Estimated DNA/Gamma/I independent pruning");
    for(std::size_t cap=1;cap<=80;++cap) {
        aioi::SubstitutionParameters x;auto p0=p;std::unique_ptr<aioi::ReconciliationBackend> none;
        aioi::SequenceLikelihood qseq(rg.alignment,aioi::make_substitution(rg.model,aioi::Datatype::dna,x));
        aioi::SearchModel qmodel{qseq,nullptr,0,{}};auto qscore=aioi::score_tree(tree,qseq,nullptr,0);const auto before=qscore.objective;std::size_t used=1;
        aioi::ParameterEstimator fit(rg,mapping,"uniform",true,false,x,p0,none,qmodel);fit.fit_sequence(tree,qscore,used,cap);
        expect(used<=cap&&qscore.objective>=before-1e-8,"Coupled DNA budget preserves monotone incumbent");
        close(qscore.sequence,aioi::reference_sequence_log_likelihood(tree,aioi::compress_patterns(rg.alignment),aioi::make_substitution(rg.model,aioi::Datatype::dna,x)),1e-8,"Interrupted BFGS restores actual Q/Gamma/I");
    }
    // Alternating models and arbitrary tree moves checks transition invalidation.
    const auto h=aioi::parse_model("HKY+G4+I",aioi::Datatype::dna);q.kappa=7;q.gamma_shape=.6;q.invariant_fraction=.2;
    aioi::SequenceLikelihood cache(r.alignment,aioi::make_substitution(h,aioi::Datatype::dna,q));
    for(unsigned i=0;i<12;++i) {q.kappa=i%2?3:7;q.gamma_shape=i%3?.6:1.3;const auto sub=aioi::make_substitution(h,aioi::Datatype::dna,q);cache.set_substitution(sub);auto t=aioi::root_candidates(tree)[i%3];t.nodes[0].length=.01*(i+1);close(cache.evaluate(t),aioi::reference_sequence_log_likelihood(t,aioi::compress_patterns(r.alignment),sub),1e-8,"Transition cache invalidation across Q/rates/root/length changes");}
    // Every truncation must leave an independently re-evaluable incumbent.
    for(std::size_t cap=1;cap<=80;++cap) {
        aioi::SubstitutionParameters x;auto p0=aioi::DtlParameters{.1,0,.2};std::unique_ptr<aioi::ReconciliationBackend> d0=std::make_unique<aioi::UndatedDtl>(r.species_tree,r.quality,mapping,p0);
        aioi::SearchModel m0{seq,d0.get(),0,{}};auto c0=aioi::score_tree(tree,seq,d0.get(),0);const double before=c0.objective;std::size_t used=1;
        aioi::ParameterEstimator f0(r,mapping,"uniform",true,false,x,p0,d0,m0);f0.fit(tree,c0,used,cap);
        expect(used<=cap&&c0.objective>=before-1e-8,"Parameter budget and monotone incumbent");close(c0.objective,aioi::score_tree(tree,seq,d0.get(),m0.eta).objective,1e-8,"Interrupted parameter model restoration");
    }
    // Interrupt coupled T/eta fitting at different trials, including exact eta=0.
    auto rx=r;rx.reconciliation="DTLX";rx.species_tree=aioi::parse_newick("((A,B),C);",true);rx.quality=quality(rx.species_tree);
    const std::map<std::string,std::string> mx{{"a","A"},{"b","B"},{"c","C"}};
    auto tx=aioi::parse_newick("((a:0.1,c:0.1):0.1,b:0.1);",false);
    for(std::size_t cap:{1,2,5,20,80,250,800,4000}) {
        aioi::SubstitutionParameters x;auto px=aioi::DtlParameters{.1,.1,.2};
        std::unique_ptr<aioi::ReconciliationBackend> dx=std::make_unique<aioi::UndatedDtl>(rx.species_tree,rx.quality,mx,px);
        aioi::SearchModel mod{seq,dx.get(),0,{}};auto scx=aioi::score_tree(tx,seq,dx.get(),0);const double before=scx.objective;std::size_t used=1;
        aioi::ParameterEstimator fx(rx,mx,"uniform",true,true,x,px,dx,mod);fx.fit(tx,scx,used,cap);
        expect(used<=cap&&scx.objective>=before-1e-8,"Coupled T eta budget retains boundary incumbent");
        aioi::UndatedDtl full(rx.species_tree,rx.quality,mx,px,"uniform",true,false);
        close(scx.objective,aioi::score_tree(tx,seq,&full,mod.eta).objective,1e-8,"Interrupted coupled fit dense final likelihood");
        expect(mod.eta>=0&&mod.eta<=1,"Coupled eta bounds");
        if(cap==4000) {expect(mod.eta>0,"Discordant triplet can escape eta zero");const auto diag=fx.diagnostics(tx);expect(diag.find("DTL_backend_reuses")!=std::string::npos,"Eta backend reuse recorded");}
    }
    // Regression: root A has K=eta(1-eta)^2/2; root B has K=eta^2/4.
    // A root-only move at eta=1/3 loses, but root B with eta=1 gains log(27/8).
    const auto sx=aioi::parse_newick("(((((A,B),C),D),E),F);",true);
    const std::map<std::string,std::string> mapping6{{"g001","A"},{"g002","B"},{"g003","C"},{"g004","D"},{"g000","E"},{"g005","F"}};
    aioi::UndatedDtl d6(sx,quality(sx),mapping6,{0,0,.1},"uniform",true,false);
    const auto a6=aioi::parse_newick("((((g001,g002),(g003,g004)),g000),g005);",false);
    const auto b6=aioi::parse_newick("((((g001,g002),(g003,g004)),g005),g000);",false);
    aioi::JointScore baseline;baseline.reconciliation=d6.evaluate(a6,1./3).log_likelihood;baseline.objective=baseline.reconciliation;
    expect(d6.evaluate(b6,1./3).log_likelihood<baseline.reconciliation,"Fixed-eta root scan has a real barrier");
    std::size_t consumed=0;const auto profile=aioi::profile_root_eta(b6,d6,baseline,1./3,0,consumed,100);
    expect(profile.complete&&profile.eta==1,"Joint root/eta profile tests the exact endpoint");
    close(profile.score.objective-baseline.objective,std::log(27./8),1e-9,"Root/eta barrier gain matches exact channel");
    consumed=0;const auto regularized=aioi::profile_root_eta(b6,d6,baseline,1./3,4,consumed,100);
    close(regularized.eta,.5,3e-5,"Explicit eta penalty has the analytic interior optimum");
    consumed=0;const double precision=16,center=.25;
    const auto ridge=aioi::profile_root_eta(b6,d6,baseline,1./3,0,consumed,100,precision,center,.9);
    close(ridge.eta,(center+std::sqrt(center*center+4/precision))/2,3e-5,"MSC eta quadratic penalty has analytic optimum on exact X1 kernel");
    for(std::size_t cap:{1,2,4,8,16,30}) {
        consumed=0;const auto partial=aioi::profile_root_eta(b6,d6,baseline,1./3,4,consumed,cap);
        expect(consumed<=cap&&consumed==partial.evaluations,"Root/eta trials share the strict cap");
        close(partial.score.objective,d6.evaluate(b6,partial.eta).log_likelihood-4*partial.eta,1e-9,"Interrupted root profile retains matching eta and true score");
        consumed=0;const auto hinted=aioi::profile_root_eta(b6,d6,baseline,1./3,0,consumed,cap,precision,center,.9);
        expect(consumed<=cap,"Guided root profile shares cap");
        close(hinted.score.objective,d6.evaluate(b6,hinted.eta).log_likelihood-precision*std::pow(hinted.eta-center,2),1e-9,"Interrupted guided profile keeps matching quadratic score");
    }
    // Penalized coupled parameter fits must restore the same criterion at every
    // budget interruption, rather than comparing ML trials to penalized states.
    for(std::size_t cap:{1,5,50,500,3000}) {
        aioi::SubstitutionParameters sp;auto p=aioi::DtlParameters{.1,.1,.2};std::unique_ptr<aioi::ReconciliationBackend> d=std::make_unique<aioi::UndatedDtl>(rx.species_tree,rx.quality,mx,p);
        aioi::SearchModel model{seq,d.get(),.2,{}};model.eta_penalty=4;
        model.eta_precision=precision;model.eta_center=center;model.eta_hint=.9;
        auto score=aioi::score_tree(tx,seq,d.get(),.2,4,precision,center);std::size_t used=1;const double before=score.objective;
        aioi::ParameterEstimator fit(rx,mx,"uniform",true,true,sp,p,d,model);fit.fit(tx,score,used,cap);
        expect(used<=cap&&score.objective>=before-1e-8,"Penalized fit preserves budget and criterion incumbent");
        close(score.objective,aioi::score_tree(tx,seq,d.get(),model.eta,4,precision,center).objective,1e-8,"Interrupted penalized fit state is independently replayable");
    }
    // An identical eta/rate starting state is not an additional proposal.
    std::array<std::size_t,2> counts{};std::array<double,2> objectives{},etas{};
    for(unsigned scenario=0;scenario<2;++scenario) {
      for(unsigned hinted=0;hinted<2;++hinted) {
        aioi::SubstitutionParameters sp;auto p=scenario?aioi::DtlParameters{.01,.01,.1}:aioi::DtlParameters{.1,.1,.2};std::unique_ptr<aioi::ReconciliationBackend> d=std::make_unique<aioi::UndatedDtl>(rx.species_tree,rx.quality,mx,p);
        const double initial_eta=scenario?.25:.2; aioi::SearchModel model{seq,d.get(),initial_eta,{}};if(hinted) model.eta_hint=.2;
        auto score=aioi::score_tree(tx,seq,d.get(),initial_eta);counts[hinted]=1;
        aioi::ParameterEstimator fit(rx,mx,"uniform",true,true,sp,p,d,model);fit.fit(tx,score,counts[hinted],10000);objectives[hinted]=score.objective;etas[hinted]=model.eta;
      }
      expect(counts[0]==counts[1],"Duplicate eta hint must spend no additional evaluations");
      close(objectives[0],objectives[1],1e-12,"Duplicate eta hint preserves optimizer score");close(etas[0],etas[1],1e-12,"Duplicate eta hint preserves optimizer eta");
    }

}

void likelihood_close(double a,double b,double tol,const std::string& name) {if(a==-std::numeric_limits<double>::infinity()&&a==b) expect(true,name+": matching zero probability");else close(a,b,tol,name);}
void incremental_tests() {
    const auto alignment=aioi::parse_fasta(">a\nACGTNRACGTAC\n>b\nACGTR?ACGTTC\n>c\nTCGTN-ACGTGC\n>d\nTCGTNYACGTGC\n>e\nTTGTAACCGGTT\n>f\nAGCTNNGGCCAA\n","dna");
    const auto species=aioi::parse_newick("((A,B),C);",true);
    const std::map<std::string,std::string> mapping{{"a","A"},{"b","B"},{"c","C"},{"d","A"},{"e","B"},{"f","C"}};
    auto tree=aioi::parse_newick("(((a:0.1,b:0.2):0.1,c:0.3):0.2,(d:0.1,(e:0.2,f:0.1):0.1):0.2);",false);
    const auto model=aioi::parse_model("GTR+G4+I",aioi::Datatype::dna);aioi::SubstitutionParameters params;params.gamma_shape=.4;
    auto substitution=aioi::make_substitution(model,aioi::Datatype::dna,params);
    aioi::SequenceLikelihood cached(alignment,substitution),full(alignment,substitution,false);
    std::mt19937 random(20261027);
    std::unique_ptr<aioi::ReconciliationBackend> dtl,reference;
    for(unsigned i=0;i<10000;++i) {
        if(i%100==0) {
            params.exchangeabilities={1.,2.+(i%7),.7,1.4,3.2,1};params.gamma_shape=.2+.1*(i%9);params.frequencies={.4,.1,.2,.3};
            substitution=aioi::make_substitution(model,aioi::Datatype::dna,params);cached.set_substitution(substitution);full.set_substitution(substitution);
            const aioi::DtlParameters rates{.12,i%200?0:.04,.3};
            dtl=std::make_unique<aioi::UndatedDtl>(species,quality(species,.6),mapping,rates);
            reference=std::make_unique<aioi::UndatedDtl>(species,quality(species,.6),mapping,rates,"uniform",true,false);
            likelihood_close(dtl->ascertainment_probability(),reference->ascertainment_probability(),1e-12,"Structured extinction vs dense reference");
        }
        const auto previous=tree;auto candidates=i%3?aioi::spr_neighbors(tree,3):aioi::root_candidates(tree);
        tree=candidates[random()%candidates.size()];
        if(i%11==0) tree=aioi::parse_newick(aioi::canonical_newick(tree),false);
        const auto edges=aioi::postorder(tree);auto id=edges[random()%(edges.size()-1)];tree.nodes[id].length=i%7?.03*(1+i%20):0;
        const double value=cached.evaluate(tree);likelihood_close(value,full.evaluate(tree),1e-8,"10k SPR/root/length cache vs complete BEAGLE");
        if(i%100==0) likelihood_close(value,aioi::reference_sequence_log_likelihood(tree,aioi::compress_patterns(alignment),substitution),1e-8,"Move cache independent native pruning");
        const auto profile=cached.edge_likelihood(tree,id);auto complete=full.edge_likelihood(tree,id);complete.prepare_mixture();
        expect(profile.inside==complete.inside&&profile.outside==complete.outside&&profile.log_scales==complete.log_scales&&profile.coefficients==complete.coefficients,"10k root-side messages bit-exact against original full path");
        auto trial=tree;trial.nodes[id].length=.07;
        likelihood_close(profile.evaluate(.07),full.evaluate(trial),1e-8,"Cached edge partials vs complete BEAGLE after moves");
        const double eta=(i%4)*.25;
        likelihood_close(dtl->evaluate(tree,eta).log_likelihood,reference->evaluate(tree,eta).log_likelihood,1e-9,"10k X1 cached F vs raw dense recurrence");
        likelihood_close(cached.evaluate(previous),full.evaluate(previous),1e-8,"Move rollback restores partials and scaling");
        likelihood_close(dtl->evaluate(previous,eta).log_likelihood,reference->evaluate(previous,eta).log_likelihood,1e-9,"Reconciliation rollback restores cached model score");
    }
    std::vector<std::string> clades;for(unsigned i=0;i<50;++i) clades.push_back("S"+std::to_string(i));
    while(clades.size()>1) {auto a=clades.back();clades.pop_back();auto b=clades.back();clades.pop_back();clades.insert(clades.begin(),"("+a+","+b+")");}
    const auto large_species=aioi::parse_newick(clades[0]+";",true);
    const std::map<std::string,std::string> large_mapping{{"a","S0"},{"b","S8"},{"c","S20"},{"d","S35"},{"e","S49"},{"f","S0"}};
    for(double transfer:{.001,.1,.5}) for(double detection:{.01,.6,1.}) {
        aioi::UndatedDtl fast(large_species,quality(large_species,detection),large_mapping,{.1,transfer,1},"uniform",true,true,true,aioi::RecipientAggregation::explicit_sum,aioi::ReferenceSolve::scalar,aioi::OptimizedRecipients::positive_exceptions,aioi::OptimizedSolve::legacy);
        aioi::UndatedDtl dense(large_species,quality(large_species,detection),large_mapping,{.1,transfer,1},"uniform",true,false);
        for(unsigned i=0;i<30;++i) {auto candidates=aioi::spr_neighbors(tree,3);tree=candidates[random()%candidates.size()];for(double eta:{0.,.5,1.}) likelihood_close(fast.evaluate(tree,eta).log_likelihood,dense.evaluate(tree,eta).log_likelihood,1e-9,"50-species certified Neumann solve vs pivoted dense LU");}
        expect(fast.linear_solver_statistics().iterative>0,"Large DTL comparison exercised certified iteration");
    }
    {
        aioi::UndatedDtl fast(large_species,quality(large_species,1e-6),large_mapping,{.9,.001,1},"uniform",true,true,true,aioi::RecipientAggregation::explicit_sum,aioi::ReferenceSolve::scalar,aioi::OptimizedRecipients::positive_exceptions,aioi::OptimizedSolve::legacy);
        aioi::UndatedDtl dense(large_species,quality(large_species,1e-6),large_mapping,{.9,.001,1},"uniform",true,false);
        likelihood_close(fast.evaluate(tree,.5).log_likelihood,dense.evaluate(tree,.5).log_likelihood,1e-9,"Conservative-bound dense fallback retains the same probability model");
        expect(fast.linear_solver_statistics().dense>0,"Conservative-bound test exercised dense fallback");
    }
    for(double transfer:{1e-10,.1}) {
        aioi::UndatedDtl fast(large_species,quality(large_species,.6),large_mapping,{.1,transfer,.3},"crown");
        aioi::UndatedDtl dense(large_species,quality(large_species,.6),large_mapping,{.1,transfer,.3},"crown",true,false);
        for(const auto& rooted:aioi::root_candidates(tree)) likelihood_close(fast.evaluate(rooted,.4).log_likelihood,dense.evaluate(rooted,.4).log_likelihood,1e-9,"Tiny crown-origin probabilities retain relative accuracy");
    }
    {
        aioi::SubstitutionParameters p;p.invariant_fraction=.5;
        aioi::EdgeLikelihood edge;edge.substitution=aioi::make_substitution(aioi::parse_model("JC+I",aioi::Datatype::dna),aioi::Datatype::dna,p);
        edge.pattern_weights={1};edge.log_scales={0,-1000};edge.inside.assign(8,0);edge.outside.assign(8,0);edge.coefficients.assign(8,0);
        for(unsigned cat=0;cat<2;++cat) {edge.outside[cat*4]=1;edge.inside[cat*4+1]=1;for(unsigned k=0;k<4;++k) edge.coefficients[cat*4+k]=edge.substitution.eigenvectors[k]*edge.substitution.eigenvectors[4+k];}
        edge.prepare_mixture();const double expected=-1000+std::log(.5)+std::log(.25*(1-std::exp(-8*.2/3)));
        close(edge.evaluate(.2),expected,1e-10,"ASRV underflow guard preserves finite log probability");
        close(edge.derivatives(.2)[0],expected,1e-10,"Tiny mixture derivative fallback preserves actual likelihood");
        expect(std::isnan(edge.derivatives(.2)[1]),"Extreme mixture explicitly requests derivative-free Brent fallback");
    }
    const auto optimum=aioi::maximize_quasi_newton({-.8,1.2},-100*std::pow(1.2-.64,2)-std::pow(1.8,2),std::vector<double>{-2,-2},std::vector<double>{2,2},[](const auto& x,double& f) {f=-100*std::pow(x[1]-x[0]*x[0],2)-std::pow(1-x[0],2);return true;},150);
    likelihood_close(optimum.x[0],1,2e-3,"Coupled BFGS Rosenbrock optimum x");likelihood_close(optimum.x[1],1,3e-3,"Coupled BFGS Rosenbrock optimum y");
    const auto boundary=aioi::maximize_quasi_newton({0.,0.},-5,std::vector<double>{-1,-1},std::vector<double>{1,1},[](const auto& x,double& f) {f=-std::pow(x[0]-2,2)-std::pow(x[1]+1,2);return true;});
    likelihood_close(boundary.x[0],1,1e-6,"Projected BFGS exact upper boundary");likelihood_close(boundary.x[1],-1,1e-6,"Projected BFGS exact lower boundary");
}
void outside_dependency_tests() {
    const auto a=aioi::parse_fasta(">a\nACGTNNNN\n>b\nTCGTNNNN\n>c\nGGGTRR??\n>d\nACGT--NN\n","dna");
    auto tree=aioi::parse_newick("(((a:0,b:0.2):0.1,c:0.3):0.2,d:10);",false);
    const auto spec=aioi::parse_model("GTR+G4+I",aioi::Datatype::dna);
    aioi::SubstitutionParameters p;p.gamma_shape=.15;p.invariant_fraction=.6;p.frequencies={.1,.2,.3,.4};
    auto sub=aioi::make_substitution(spec,aioi::Datatype::dna,p);
    aioi::SequenceLikelihood cached(a,sub),full(a,sub,false);
    aioi::TimingSession timing(true);
    auto messages=[&] {return timing.counters()[static_cast<std::size_t>(aioi::TimingCounter::outside_messages)];};
    aioi::EdgeLikelihood reusable;
    auto check=[&](const aioi::Tree& t,aioi::NodeId id) {
        const auto x=cached.edge_likelihood(t,id);auto y=full.edge_likelihood(t,id);y.prepare_mixture();
        cached.prepare_edge_likelihood(t,id,reusable);
        expect(reusable.inside==x.inside&&reusable.outside==x.outside&&reusable.log_scales==x.log_scales&&reusable.coefficients==x.coefficients&&reusable.mixture_centers==x.mixture_centers&&reusable.category_scales==x.category_scales,"Reused profile storage is an exact owned snapshot");
        expect(x.inside==y.inside&&x.outside==y.outside&&x.log_scales==y.log_scales&&x.coefficients==y.coefficients,"All exact dependency messages survive reassignment/rollback/Q changes");
        for(double length:{0.,1e-12,.1,10.}) likelihood_close(x.evaluate(length),y.evaluate(length),0,"Reused profile endpoints exact");
    };
    const auto edge=aioi::postorder(tree).front();check(tree,edge);const auto count=messages();
    // Neither the profiled edge length nor an ignored root length belongs to
    // its root-side dependency. A sibling's length does belong to it.
    tree.nodes[edge].length=10;tree.nodes[tree.root].length=7;check(tree,edge);
    expect(messages()==count,"Own edge/root length reuses every root-side message");
    const auto sibling=tree.nodes[*tree.nodes[edge].parent].children[1];tree.nodes[sibling].length=0;check(tree,edge);
    expect(messages()>count,"Sibling update invalidates root-side dependency");
    for(auto id:aioi::postorder(tree)) if(id!=tree.root) check(tree,id);
    const auto old=tree;
    for(const auto& t:aioi::root_candidates(tree)) for(auto id:aioi::postorder(t)) if(id!=t.root) check(t,id);
    tree=aioi::parse_newick("(b:0,a:0.3);",false);check(tree,aioi::postorder(tree).front());
    tree=aioi::parse_newick(aioi::canonical_newick(old),false);for(auto id:aioi::postorder(tree)) if(id!=tree.root) check(tree,id);
    aioi::NodeId a_id=0,b_id=0;for(auto id:aioi::postorder(tree)) {if(tree.nodes[id].label=="a") a_id=id;if(tree.nodes[id].label=="b") b_id=id;}
    std::swap(tree.nodes[a_id].label,tree.nodes[b_id].label);check(tree,a_id);
    p.frequencies={.4,.3,.2,.1};p.gamma_shape=.7;sub=aioi::make_substitution(spec,aioi::Datatype::dna,p);cached.set_substitution(sub);full.set_substitution(sub);
    for(auto id:aioi::postorder(tree)) if(id!=tree.root) check(tree,id);
    // Switching cached/full backends and category layouts cannot retain stale
    // mixtures or expose a pointer into the backend after the call returns.
    const auto edge_id=aioi::postorder(tree).front();cached.prepare_edge_likelihood(tree,edge_id,reusable);const auto saved=reusable;
    full.prepare_edge_likelihood(tree,edge_id,reusable);
    expect(reusable.mixture_centers.empty()&&reusable.category_scales.empty(),"Full-path overwrite clears prior mixture cache");
    aioi::SequenceLikelihood single_category(a,aioi::make_substitution(aioi::parse_model("JC",aioi::Datatype::dna),aioi::Datatype::dna));
    single_category.prepare_edge_likelihood(tree,edge_id,reusable);
    expect(reusable.substitution.rates.size()==1&&reusable.coefficients.size()==reusable.pattern_weights.size()*4,"Reused buffers shrink to a new category layout");
    auto trial=tree;trial.nodes[edge_id].length=.07;
    likelihood_close(saved.evaluate(.07),full.evaluate(trial),1e-8,"Saved owned profile survives backend mutation and buffer reuse");
    expect(timing.counters()[static_cast<std::size_t>(aioi::TimingCounter::outside_reused)]>0,"Root-side cache has observable reuse");
}
void sequence_release_tests() {
    const auto a=aioi::parse_fasta(">a\nACGTRN\n>b\nTCGTNN\n>c\nGGGTAA\n","dna");
    const auto tree=aioi::parse_newick("((a:0,b:0.2):0.1,c:10);",false);
    const auto spec=aioi::parse_model("GTR+G4+I",aioi::Datatype::dna);
    aioi::SubstitutionParameters p;p.frequencies={.1,.2,.3,.4};p.gamma_shape=.2;p.invariant_fraction=.4;
    const auto initial=aioi::make_substitution(spec,aioi::Datatype::dna,p);
    for(bool incremental:{false,true}) {
        aioi::SequenceLikelihood backend(a,initial,incremental);
        const double expected=backend.evaluate(tree);
        const auto count=backend.pattern_count();const auto name=backend.backend();
        const auto edge=aioi::postorder(tree).front();const auto saved=backend.edge_likelihood(tree,edge);
        backend.release_workspace();backend.release_workspace();
        expect(backend.pattern_count()==count&&backend.backend()==name,"Release preserves report metadata and is idempotent");
        auto trial=tree;trial.nodes[edge].length=.07;
        likelihood_close(saved.evaluate(.07),aioi::reference_sequence_log_likelihood(trial,aioi::compress_patterns(a),initial),1e-8,"Owned edge profile survives complete workspace release");
        // Native edge profiles may recreate first; BEAGLE is still lazy.
        const auto restored=backend.edge_likelihood(tree,edge);
        expect(saved.inside==restored.inside&&saved.outside==restored.outside&&saved.coefficients==restored.coefficients,"Released native workspace rebuilds identical owned messages");
        likelihood_close(backend.evaluate(tree),expected,0,"Released BEAGLE workspace recreates the exact likelihood");
        backend.release_workspace();p.frequencies={.4,.3,.2,.1};
        const auto updated=aioi::make_substitution(spec,aioi::Datatype::dna,p);
        backend.set_substitution(updated);
        likelihood_close(backend.evaluate(tree),aioi::reference_sequence_log_likelihood(tree,aioi::compress_patterns(a),updated),1e-8,"Model update after release cannot reuse old buffers");
        backend.release_workspace();
    }
}
void mixture_weight_tests() {
    aioi::EdgeLikelihood profile;profile.pattern_weights={1,2,3};profile.substitution.rates={0,.1,1,2};
    profile.log_scales={-0.,-1.,-1000.,-2., -INFINITY,-INFINITY,-INFINITY,-INFINITY, -1e-12,-700.,-3.,-4.};
    for(auto weights:{std::vector<double>{.2,0,.3,.5},std::vector<double>{0,.25,.25,.5},std::vector<double>{.1,.2,.3,.4}}){
        profile.substitution.weights=weights;std::vector<double> centers(3,-INFINITY),scales(12,0);
        for(std::size_t site=0;site<3;++site){
            for(std::size_t cat=0;cat<4;++cat)if(weights[cat]>0)centers[site]=std::max(centers[site],std::log(weights[cat])+profile.log_scales[site*4+cat]);
            if(std::isfinite(centers[site]))for(std::size_t cat=0;cat<4;++cat)if(weights[cat]>0)scales[site*4+cat]=std::exp(std::log(weights[cat])+profile.log_scales[site*4+cat]-centers[site]);
        }
        profile.prepare_mixture();expect(profile.mixture_centers==centers&&profile.category_scales==scales,"Cached libm category logs match original per-site formula exactly");
    }
}
int main() {try {sequence_tests();codon_search_workspace_tests();dtl_tests();search_tests();sister_gtr_start_tests();parameter_tests();incremental_tests();outside_dependency_tests();sequence_release_tests();mixture_weight_tests();std::cout<<"model checks: "<<checks<<" passed\n";}catch(const std::exception& e) {std::cerr<<e.what()<<"\n";return 1;}}
