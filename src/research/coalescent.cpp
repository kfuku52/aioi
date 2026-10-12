#include "aioi/research/coalescent.hpp"
#include "aioi/input.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <bit>
#include <cmath>
#include <cstdint>
#include <functional>
#include <limits>
#include <set>
#include <sstream>

namespace aioi::research {
namespace {
using State=std::uint32_t;
struct Merge {State children,parent;};
template<class T> struct Distribution {std::map<T,long double> mass;double log_scale=0;};
long double hazard(unsigned k) {return k<2?0:static_cast<long double>(k)*(k-1)/2;}
template<class T> void normalize(Distribution<T>& d) {
    long double total=0;for(const auto& [k,p]:d.mass) {(void)k;total+=p;}
    if(total==0) {d.mass.clear();d.log_scale=-INFINITY;return;}
    if(!(total>0)||!std::isfinite(total)) throw std::runtime_error("invalid coalescent mass");
    d.log_scale+=static_cast<double>(std::log(total));for(auto& [k,p]:d.mass) {(void)k;p/=total;}
}
template<class T,class Count,class Next> void propagate(Distribution<T>& d,double t,Count count,Next successors) {
    if(d.mass.empty()||t==0) return;
    long double lambda=0;for(const auto& [state,p]:d.mass) {(void)p;lambda=std::max(lambda,hazard(count(state)));}
    if(lambda==0) return;
    const unsigned chunks=static_cast<unsigned>(std::ceil(static_cast<double>(lambda)*t/8));
    const long double mean=lambda*t/chunks;
    for(unsigned chunk=0;chunk<chunks;++chunk) {
        auto v=d.mass;std::map<T,long double> accumulated;
        long double weight=std::exp(-mean);
        for(const auto& [s,p]:v) accumulated[s]+=weight*p;
        bool converged=false;
        for(unsigned term=1;term<=128;++term) {
            std::map<T,long double> next;
            for(const auto& [s,p]:v) {
                const auto stay=1-hazard(count(s))/lambda;
                if(stay>0) next[s]+=stay*p;
                for(const auto& [child,rate]:successors(s)) next[child]+=p*rate/lambda;
            }
            v=std::move(next);weight*=mean/term;
            for(const auto& [s,p]:v) accumulated[s]+=weight*p;
            long double mass=0,live=0;for(const auto& [s,p]:accumulated) {(void)s;mass+=p;}
            for(const auto& [s,p]:v) {(void)s;live+=p;}
            const auto ratio=mean/(term+1);
            const auto tail=ratio<1?weight*ratio/(1-ratio):1;
            if(term>mean&&tail*live<=1e-15L*mass) {converged=true;break;}
        }
        if(!converged) throw std::runtime_error("coalescent uniformization did not converge");
        d.mass=std::move(accumulated);normalize(d);
    }
}
std::vector<std::size_t> validate(const PopulationTree& p) {
    if(p.nodes.empty()||p.root>=p.nodes.size()) invalid("invalid population root");
    std::vector<unsigned> visits(p.nodes.size());std::vector<std::size_t> order;
    std::function<void(std::size_t)> dfs=[&](auto i) {
        if(i>=p.nodes.size()||visits[i]++) invalid("population graph is not a tree");
        const auto& node=p.nodes[i];
        if(!std::isfinite(node.length)||node.length<0||node.length>100) unsupported("coalescent edge length outside [0,100]");
        if(!node.children.empty()&&!node.samples.empty()) invalid("samples must be population leaves");
        for(auto c:node.children) dfs(c);
        order.push_back(i);
    };
    dfs(p.root);
    if(order.size()!=p.nodes.size()||p.nodes[p.root].founder_at_parent) invalid("invalid population connectivity/founder root");
    return order;
}
}
CoalescentScore coalescent_probability(const PopulationTree& p,const Tree& g) {
    const auto order=validate(p);const auto genes=g.leaf_labels();
    if(genes.empty()||genes.size()>8||g.nodes.size()>31) unsupported("experimental coalescent supports 1..8 samples");
    if(g.unrooted) invalid("coalescent gene tree must be rooted");
    std::map<std::string,State> bits;std::vector<Merge> merges;
    for(std::size_t i=0;i<g.nodes.size();++i) {
        const auto& n=g.nodes[i];
        if(n.leaf()) bits[n.label]=State{1}<<i;
        else {if(n.children.size()!=2) invalid("binary gene tree required");
            merges.push_back({(State{1}<<n.children[0])|(State{1}<<n.children[1]),State{1}<<i});}
    }
    std::set<std::string> seen;bool founders=false;
    for(const auto& n:p.nodes) {founders|=n.founder_at_parent;for(const auto& name:n.samples)
        if(!bits.contains(name)||!seen.insert(name).second) invalid("population samples and gene labels differ");}
    if(seen.size()!=genes.size()) invalid("missing population samples");
    auto successors=[&](State s) {
        std::vector<std::pair<State,long double>> out;
        for(const auto& m:merges) if((s&m.children)==m.children) out.emplace_back((s^m.children)|m.parent,1);
        return out;
    };
    std::vector<Distribution<State>> d(p.nodes.size());
    std::vector<Distribution<unsigned>> counts(p.nodes.size());
    for(auto i:order) {
        const auto& n=p.nodes[i];
        if(n.children.empty()) {
            State mask=0;for(const auto& name:n.samples) mask|=bits.at(name);
            d[i].mass[mask]=1;counts[i].mass[static_cast<unsigned>(n.samples.size())]=1;
        } else {
            d[i].mass[0]=1;counts[i].mass[0]=1;
            for(auto c:n.children) {
                Distribution<State> joined;joined.log_scale=d[i].log_scale+d[c].log_scale;
                for(const auto& [a,pa]:d[i].mass) for(const auto& [b,pb]:d[c].mass) {
                    if(a&b) invalid("overlapping lineage samples");joined.mass[a|b]+=pa*pb;}
                d[i]=std::move(joined);
                if(founders) {
                    Distribution<unsigned> cc;cc.log_scale=counts[i].log_scale+counts[c].log_scale;
                    for(const auto& [a,pa]:counts[i].mass) for(const auto& [b,pb]:counts[c].mass) cc.mass[a+b]+=pa*pb;
                    counts[i]=std::move(cc);
                }
            }
        }
        if(i!=p.root) {
            propagate(d[i],n.length,[](State s){return static_cast<unsigned>(std::popcount(s));},successors);
            if(founders) propagate(counts[i],n.length,[](unsigned k){return k;},[](unsigned k) {
                std::vector<std::pair<unsigned,long double>> out;if(k>1) out.emplace_back(k-1,hazard(k));return out;});
            if(n.founder_at_parent) {
                for(auto it=d[i].mass.begin();it!=d[i].mass.end();) {if(std::popcount(it->first)>1) it=d[i].mass.erase(it);else ++it;}
                for(auto it=counts[i].mass.begin();it!=counts[i].mass.end();) {if(it->first>1) it=counts[i].mass.erase(it);else ++it;}
                normalize(d[i]);normalize(counts[i]);
            }
        }
    }
    const auto denominator=founders?counts[p.root].log_scale:0;
    if(!std::isfinite(denominator)) unsupported("zero-probability founder conditioning");
    std::map<State,long double> cache;
    std::function<long double(State)> ancestral=[&](State s)->long double {
        if(s==(State{1}<<g.root)) return 1;
        if(auto it=cache.find(s);it!=cache.end()) return it->second;
        const auto rate=hazard(static_cast<unsigned>(std::popcount(s)));if(rate==0) return 0;
        long double mass=0;for(const auto& [next,r]:successors(s)) mass+=r*ancestral(next)/rate;
        cache[s]=mass;return mass;
    };
    long double mass=0;for(const auto& [state,weight]:d[p.root].mass) mass+=weight*ancestral(state);
    const auto logp=mass>0?d[p.root].log_scale+static_cast<double>(std::log(mass))-denominator:-INFINITY;
    if(logp>1e-9) throw std::runtime_error("conditional coalescent probability exceeds one");
    return {logp,denominator,std::isfinite(logp)};
}
PopulationTree species_populations(const Tree& s,const std::map<std::string,std::string>& mapping) {
    PopulationTree p;p.root=s.root;p.nodes.resize(s.nodes.size());
    for(std::size_t i=0;i<s.nodes.size();++i) {
        p.nodes[i].children=s.nodes[i].children;p.nodes[i].length=i==s.root?0:s.nodes[i].length.value_or(0);
        if(s.nodes[i].leaf()) for(const auto& [gene,species]:mapping) if(species==s.nodes[i].label) p.nodes[i].samples.push_back(gene);
    }return p;
}
PopulationTree read_population_tsv(const std::string& text) {
    PopulationTree p;std::istringstream input(text);std::string line;std::vector<std::optional<std::size_t>> parents;
    if(!std::getline(input,line)||line!="node\tparent\tlength\tfounder\tsamples") invalid("invalid population TSV header");
    while(std::getline(input,line)) {
        std::istringstream row(line);std::vector<std::string> fields;std::string field;
        while(std::getline(row,field,'\t')) fields.push_back(field);
        if(fields.size()!=5||fields[0]!=std::to_string(p.nodes.size())) invalid("population TSV requires consecutive node ids and five columns");
        PopulationNode n;n.length=parse_number(fields[2],"coalescent length");
        if(fields[3]!="0"&&fields[3]!="1") invalid("founder must be 0 or 1");n.founder_at_parent=fields[3]=="1";
        if(fields[4]!="-") {std::istringstream names(fields[4]);while(std::getline(names,field,',')) n.samples.push_back(field);}
        parents.push_back(fields[1]=="-"?std::nullopt:std::optional<std::size_t>(std::stoull(fields[1])));p.nodes.push_back(n);
    }
    unsigned roots=0;for(std::size_t i=0;i<parents.size();++i) {if(parents[i]) {
        if(*parents[i]>=p.nodes.size()) invalid("invalid population parent");p.nodes[*parents[i]].children.push_back(i);
    }else {p.root=i;++roots;}}
    if(roots!=1) invalid("exactly one population root required");(void)validate(p);return p;
}
}
