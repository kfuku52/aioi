#include "aioi/reconciliation.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <cmath>
#include <iostream>
#include <iomanip>
#include <functional>
#include <stdexcept>
#include <set>

namespace {
std::size_t checks=0,cases=0,enumerated=0;double max_replay=0,max_oracle=0;
void expect(bool value,const std::string& message) {++checks;if(!value) throw std::runtime_error(message);}
void close(double a,double b,double tol,const std::string& message) {
    expect(std::isfinite(a)&&std::isfinite(b)&&std::abs(a-b)<=tol*std::max(1.0,std::abs(a)),message);
}
aioi::QualityResult quality(const aioi::Tree& species,double rho) {
    aioi::QualityResult q;for(const auto& label:species.leaf_labels()) {auto& item=q.species[label];item.detection=rho;item.source="unit";}return q;
}
std::map<unsigned,std::vector<std::string>> tree_cache;
std::vector<std::string> trees(unsigned bits) {
    if(tree_cache.contains(bits)) return tree_cache.at(bits);
    std::vector<std::string> result;
    if((bits&(bits-1))==0) {unsigned i=0;while((1U<<i)!=bits) ++i;result.push_back("g"+std::to_string(i));}
    else {
        const auto first=bits&(~bits+1);
        for(unsigned left=(bits-1)&bits;left;left=(left-1)&bits) {
            const auto right=bits^left;if(!right||!(left&first)) continue;
            for(const auto& a:trees(left)) for(const auto& b:trees(right)) result.push_back("("+a+","+b+")");
        }
    }
    return tree_cache[bits]=result;
}
// Enumerate complete finite, cycle-free DL derivations with ordered sources.
// Extinction has a fresh analytic solution; no max cache or emitted event list
// is read. Contracting duplication self cycles cannot improve a representative.
struct Oracle {
    const aioi::Tree &s,&g;const std::map<std::string,std::string>& mapping;
    long double ps,pd,pl;std::vector<long double> e,rho;
    std::vector<std::map<std::string,unsigned>> counts;
    Oracle(const aioi::Tree& species,const aioi::Tree& gene,const std::map<std::string,std::string>& m,aioi::DtlParameters p,double r):s(species),g(gene),mapping(m),ps(1/(1+static_cast<long double>(p.duplication)+p.loss)),pd(p.duplication*ps),pl(p.loss*ps),e(s.nodes.size()),rho(s.nodes.size()),counts(g.nodes.size()) {
        std::function<void(aioi::NodeId)> extinction=[&](auto id) {
            const auto& n=s.nodes[id];long double x;
            if(n.leaf()) {rho[id]=r;x=1-r;}else {for(auto c:n.children) extinction(c);x=e[n.children[0]]*e[n.children[1]];}
            const auto c=pl+ps*x;e[id]=2*c/(1+std::sqrt(1-4*pd*c));
        };extinction(s.root);
        std::function<void(aioi::NodeId)> copies=[&](auto id) {
            const auto& n=g.nodes[id];if(n.leaf()) counts[id][mapping.at(n.label)]=1;
            else for(auto c:n.children) {copies(c);for(const auto& [name,k]:counts[c]) counts[id][name]+=k;}
        };copies(g.root);
    }
    std::vector<long double> histories(aioi::NodeId id,aioi::NodeId state) const {
        const auto& gn=g.nodes[id];const auto& sn=s.nodes[state];std::vector<long double> out;
        auto products=[&](aioi::NodeId a,aioi::NodeId b,aioi::NodeId x,aioi::NodeId y,long double factor) {
            const auto u=histories(a,x),v=histories(b,y);
            for(auto left:u) for(auto right:v) out.push_back(factor*left*right);
        };
        if(gn.leaf()) {if(sn.leaf()&&sn.label==mapping.at(gn.label)&&rho[state]>0) out.push_back(ps*rho[state]);}
        else {
            const auto a=gn.children[0],b=gn.children[1];long double label=1;
            for(const auto& [name,k]:counts[a]) {
                const auto found=counts[b].find(name);if(found==counts[b].end()) continue;
                const auto j=found->second;for(unsigned t=1;t<=std::min(k,j);++t) label*=static_cast<long double>(t)/(k+j-t+1);
            }
            if(pd>0) {products(a,b,state,state,pd*label);products(b,a,state,state,pd*label);}
            if(!sn.leaf()) {products(a,b,sn.children[0],sn.children[1],ps*label);products(b,a,sn.children[0],sn.children[1],ps*label);}
        }
        if(!sn.leaf()) for(unsigned side=0;side<2;++side) {
            const auto factor=ps*e[sn.children[1-side]];if(factor==0) continue;
            for(auto value:histories(id,sn.children[side])) out.push_back(factor*value);
        }
        return out;
    }
    double maximum(const std::string& origin,bool condition) const {
        long double best=0,z=0;
        for(aioi::NodeId state=0;state<s.nodes.size();++state) {
            const long double q=origin=="uniform"?1/static_cast<long double>(s.nodes.size()):state==s.root?1:0;
            z+=q*(1-e[state]);if(!q) continue;
            const auto all=histories(g.root,state);enumerated+=all.size();
            for(auto value:all) best=std::max(best,q*value);
        }
        return static_cast<double>(std::log(best)-(condition?std::log(z):0));
    }
};
template<class F> void fails(F operation,aioi::ExitCode code,const std::string& message) {
    try {operation();expect(false,message);}catch(const aioi::Error& error) {expect(error.code()==code,message);}
}
std::string balanced(unsigned begin,unsigned end) {
    if(end-begin==1) return "g"+std::to_string(begin);
    const auto mid=(begin+end)/2;return "("+balanced(begin,mid)+","+balanced(mid,end)+")";
}
}
int main() try {
    for(const std::string text:{"A;","(A,B);","((A,B),C);"}) {
        const auto s=aioi::parse_newick(text,true);const auto labels=s.leaf_labels();
        for(const auto p:{aioi::DtlParameters{.05,0,.2},aioi::DtlParameters{.3,0,.5},aioi::DtlParameters{.9,0,.05}})
        for(double rho:{.15,.8,1.0}) for(const std::string origin:{"uniform","crown"}) for(bool condition:{false,true}) {
            const auto q=quality(s,rho);std::map<std::string,std::string> mapping;
            for(unsigned i=0;i<5;++i) mapping["g"+std::to_string(i)]=labels[i%labels.size()];
            aioi::UndatedDtl model(s,q,mapping,p,origin,condition);
            for(unsigned n=1;n<=5;++n) for(const auto& topology:trees((1U<<n)-1)) {
                const auto g=aioi::parse_newick(topology+";",false);const auto before=model.evaluate(g);
                const auto cache=model.cache_statistics();const auto solves=model.linear_solver_statistics();
                const auto r=model.traceback_dl(g);const auto unchanged=model.cache_statistics();const auto solves2=model.linear_solver_statistics();
                expect(cache.joins==unchanged.joins&&cache.entries==unchanged.entries&&solves.triangular==solves2.triangular,"Traceback must not mutate summed caches/solvers");
                const auto after=model.evaluate(g);
                expect(before.log_likelihood==after.log_likelihood&&before.log_unconditional==after.log_unconditional&&before.log_ascertainment_correction==after.log_ascertainment_correction,"Summed DL score is bit-identical before/after traceback");
                const auto replay=aioi::replay_dl_derivation(s,q,mapping,p,origin,condition,g,r);
                max_replay=std::max(max_replay,std::abs(r.log_weight-replay.log_weight));
                close(r.log_weight,replay.log_weight,1e-10,"Independent analytic event replay");
                expect(r.log_weight<=before.log_likelihood+1e-10&&r.hidden_contraction_bound<1,"Representative/summed bound and cycle certificate");
                if(n<=4) {Oracle oracle(s,g,mapping,p,rho);const auto best=oracle.maximum(origin,condition);max_oracle=std::max(max_oracle,std::abs(best-r.log_weight));close(r.log_weight,best,1e-10,"All finite derivations independently enumerated");}
                auto poisoned=r;poisoned.log_weight=123;poisoned.log_unconditional=999;
                expect(aioi::replay_dl_derivation(s,q,mapping,p,origin,condition,g,poisoned).log_weight==replay.log_weight,"Replay must ignore stored scores");
                ++cases;
            }
        }
    }
    const auto s=aioi::parse_newick("(A,B);",true),g=aioi::parse_newick("(g0:0.3,g1:0.4);",false);const auto q=quality(s,.7);
    const std::map<std::string,std::string> mapping{{"g0","A"},{"g1","A"}};const aioi::DtlParameters p{.2,0,.1};
    aioi::UndatedDtl model(s,q,mapping,p,"crown");const auto r=model.traceback_dl(g);
    auto bad=r;bad.events.pop_back();fails([&]{aioi::replay_dl_derivation(s,q,mapping,p,"crown",true,g,bad);},aioi::ExitCode::numerical,"Reject incomplete event graph");
    bad=r;bad.latent_tree.nodes[0].length=.5;fails([&]{aioi::replay_dl_derivation(s,q,mapping,p,"crown",true,g,bad);},aioi::ExitCode::numerical,"Reject substitution lengths on H");
    bad=r;bad.events.front().marginalized_species=aioi::absent_node;
    if(r.events.front().kind==aioi::DlEventKind::hidden_speciation) fails([&]{aioi::replay_dl_derivation(s,q,mapping,p,"crown",true,g,bad);},aioi::ExitCode::numerical,"Reject missing empty-side identity");
    bad=r;bad.events.back().species=s.root;fails([&]{aioi::replay_dl_derivation(s,q,mapping,p,"crown",true,g,bad);},aioi::ExitCode::numerical,"Reject invalid leaf placement");
    fails([&]{model.traceback_dl(g,1);},aioi::ExitCode::resource,"Cell ceiling is explicit");
    aioi::UndatedDtl transfer(s,q,mapping,{.1,.1,.1});fails([&]{transfer.traceback_dl(g);},aioi::ExitCode::unsupported,"DTL is unsupported, no DL fallback");
    fails([&]{aioi::UndatedDtl critical(s,q,mapping,{1,0,0});},aioi::ExitCode::input,"Critical cycle is rejected");
    const auto s2=aioi::parse_newick("(B,A);",true),g2=aioi::parse_newick("(g1:0.4,g0:0.3);",false);
    aioi::UndatedDtl reordered(s2,quality(s2,.7),mapping,p,"crown");
    expect(aioi::dl_derivation_json(r,s)==aioi::dl_derivation_json(reordered.traceback_dl(g2),s2),"Tie/IDs are invariant to child ordering and input indices");
    const auto single=aioi::parse_newick("g0;",false);
    const std::map<std::string,std::string> one_map{{"g0","A"}};
    aioi::UndatedDtl counter(s,quality(s,.001),one_map,{.9,0,.1},"uniform",false);
    const auto inside=counter.leaf("g0");const auto maximum=counter.traceback_dl(single);
    expect(s.nodes[maximum.origin].label=="A"&&inside.values[s.root]>inside.values[maximum.origin],"Maximum derivation does not select highest summed inside/origin");
    aioi::UndatedDtl zero_dup(s,quality(s,1),{{"g0","A"},{"g1","B"}},{0,0,0},"crown");
    const auto zg=aioi::parse_newick("(g0,g1);",false);
    const auto zr=zero_dup.traceback_dl(zg);
    expect(zr.events.size()==3&&zr.events[0].kind==aioi::DlEventKind::speciation,"Zero D/L complete boundary has only real speciation and leaves");
    aioi::UndatedDtl zero_detection(s,quality(s,0),one_map,{.1,0,.2},"uniform",false);
    fails([&]{zero_detection.traceback_dl(single);},aioi::ExitCode::numerical,"Zero detection cannot invent a positive history");
    const auto one=aioi::parse_newick("A;",true),big=aioi::parse_newick(balanced(0,1000)+";",false);
    std::map<std::string,std::string> copies;for(unsigned i=0;i<1000;++i) copies["g"+std::to_string(i)]="A";
    const auto oq=quality(one,.8);aioi::UndatedDtl log_model(one,oq,copies,p);
    const auto large=log_model.traceback_dl(big);
    const auto replay=aioi::replay_dl_derivation(one,oq,copies,p,"uniform",true,big,large);
    expect(std::isfinite(large.log_weight)&&std::exp(large.log_weight)==0,"Log-space traceback handles probability underflow");
    close(large.log_weight,replay.log_weight,1e-10,"1000-copy log-space independent replay");
    std::cout<<std::setprecision(17)<<"{\"status\":\"passed\",\"cases\":"<<cases<<",\"checks\":"<<checks<<",\"enumerated_cycle_free_histories\":"<<enumerated<<",\"max_absolute_replay_difference\":"<<max_replay<<",\"max_absolute_oracle_difference\":"<<max_oracle<<",\"long_double_mantissa_bits\":"<<std::numeric_limits<long double>::digits<<",\"underflow_copy_count\":1000}\n";return 0;
} catch(const std::exception& e) {std::cerr<<e.what()<<"\n";return 1;}
