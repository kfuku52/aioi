// Independent native research executable; not part of the installed aioi CLI.
#include "aioi/research/msc.hpp"
#include "aioi/error.hpp"
#include "aioi/likelihood.hpp"
#include <bit>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <functional>
#include <iomanip>
#include <iostream>
#include <limits>
#include <map>
#include <set>
#include <sstream>

namespace aioi::research {
namespace {
using State=std::uint32_t;
using Mass=std::map<State,long double>;
struct Distribution {Mass mass;double log_scale=0;};
struct Merge {State children,parent;};
std::vector<State> successors(State state,const std::vector<Merge>& merges) {
    std::vector<State> result;
    for(const auto& m:merges) if((state&m.children)==m.children) result.push_back((state^m.children)|m.parent);
    return result;
}
long double hazard(State state) {const auto k=std::popcount(state);return static_cast<long double>(k*(k-1))/2;}
void normalize(Distribution& d) {
    long double sum=0;for(const auto& [state,p]:d.mass) {(void)state;sum+=p;}
    if(!(sum>0)||!std::isfinite(sum)) throw std::runtime_error("MSC probability normalization failed");
    d.log_scale+=static_cast<double>(std::log(sum));for(auto& [state,p]:d.mass) {(void)state;p/=sum;}
}
void propagate(Distribution& d,double time,const std::vector<Merge>& merges,MscTopologyScore& score) {
    long double lambda=0;for(const auto& [state,p]:d.mass) {(void)p;lambda=std::max(lambda,hazard(state));}
    if(lambda==0||time==0) return;
    const auto chunks=static_cast<unsigned>(std::ceil(static_cast<double>(lambda)*time/8));
    const long double mean=lambda*time/chunks;
    for(unsigned chunk=0;chunk<chunks;++chunk) {
        Mass v=d.mass,accumulated;
        long double weight=std::exp(-mean);
        for(const auto& [state,p]:v) accumulated[state]+=weight*p;
        bool converged=false;
        for(unsigned term=1;term<=128;++term) {
            Mass next;
            for(const auto& [state,p]:v) {
                const auto stay=1-hazard(state)/lambda;
                if(stay>0) next[state]+=stay*p;
                for(auto child:successors(state,merges)) next[child]+=p/lambda;
                // Disallowed coalescent pairs are killed, not redistributed.
            }
            v=std::move(next);weight*=mean/term;
            for(const auto& [state,p]:v) accumulated[state]+=weight*p;
            score.maximum_states=std::max(score.maximum_states,accumulated.size());
            ++score.uniformization_steps;
            // A relative tail bound remains valid even if compatible mass is tiny.
            long double mass=0,live=0;for(const auto& [state,p]:accumulated) {(void)state;mass+=p;}
            for(const auto& [state,p]:v) {(void)state;live+=p;}
            const auto ratio=mean/(term+1);
            const auto tail=ratio<1?weight*ratio/(1-ratio):1;
            if(term>mean&&tail*live<=1e-15L*mass) {converged=true;break;}
        }
        if(!converged) throw std::runtime_error("MSC uniformization did not converge");
        d.mass=std::move(accumulated);normalize(d);
    }
}
}
MscTopologyScore msc_topology_probability(const Tree& s,const Tree& g,
        const std::map<std::string,std::string>& mapping) {
    const auto species=s.leaf_labels(),genes=g.leaf_labels();
    if(species.size()<2||species.size()>8) unsupported("experimental MSC supports 2..8 species");
    if(genes.size()!=species.size()||mapping.size()!=genes.size()) unsupported("experimental MSC requires one sample per species");
    for(const auto& tree:{std::cref(s),std::cref(g)}) for(const auto& node:tree.get().nodes)
        if(!node.leaf()&&node.children.size()!=2) invalid("experimental MSC requires rooted binary trees");
    if(g.unrooted) invalid("MSC gene-tree probability requires an explicit root");
    validate_ultrametric(s);
    std::map<std::string,State> tips;std::vector<Merge> merges;std::set<std::string> seen;
    for(std::size_t i=0;i<g.nodes.size();++i) {
        const auto& node=g.nodes[i];
        if(node.leaf()) {
            const auto it=mapping.find(node.label);if(it==mapping.end()) invalid("missing MSC gene mapping");
            if(!seen.insert(it->second).second) unsupported("experimental MSC does not model paralogs or multiple samples");
            tips[it->second]=State{1}<<i;
        } else merges.push_back({(State{1}<<node.children[0])|(State{1}<<node.children[1]),State{1}<<i});
    }
    if(seen!=std::set<std::string>(species.begin(),species.end())) invalid("MSC mapping differs from species tips");
    for(std::size_t i=0;i<s.nodes.size();++i) if(i!=s.root) {
        const auto length=s.nodes[i].length;
        if(!length||!std::isfinite(*length)||*length<0||*length>100) unsupported("experimental MSC requires explicit branches in [0,100] coalescent units");
    }
    MscTopologyScore score;std::vector<Distribution> d(s.nodes.size());
    for(auto i:postorder(s)) {
        const auto& node=s.nodes[i];
        if(node.leaf()) d[i].mass[tips.at(node.label)]=1;
        else {
            const auto a=node.children[0],b=node.children[1];
            d[i].log_scale=d[a].log_scale+d[b].log_scale;
            for(const auto& [sa,pa]:d[a].mass) for(const auto& [sb,pb]:d[b].mass) {
                if(sa&sb) throw std::runtime_error("overlapping MSC lineage states");
                d[i].mass[sa|sb]+=pa*pb;
            }
        }
        score.maximum_states=std::max(score.maximum_states,d[i].mass.size());
        if(i!=s.root) propagate(d[i],*node.length,merges,score);
    }
    std::map<State,long double> cache;
    std::function<long double(State)> root_probability=[&](State state) -> long double {
        if(state==(State{1}<<g.root)) return 1;
        if(auto it=cache.find(state);it!=cache.end()) return it->second;
        const auto total=hazard(state);if(total==0) return 0;
        long double p=0;for(auto next:successors(state,merges)) p+=root_probability(next)/total;
        cache[state]=p;return p;
    };
    long double probability=0;for(const auto& [state,p]:d[s.root].mass) probability+=p*root_probability(state);
    if(!(probability>0)) throw std::runtime_error("MSC topology has zero computed probability");
    score.log_probability=d[s.root].log_scale+static_cast<double>(std::log(probability));return score;
}
}

#ifndef AIOI_MSC_REFERENCE_NO_MAIN
int main(int argc,char** argv) {try {
    if(argc!=6||std::string(argv[1])!="probabilities"||std::string(argv[5])!="coalescent") return 3;
    const auto s=aioi::parse_newick(aioi::read_text(argv[2]),true);
    const auto m=aioi::parse_mapping(aioi::read_text(argv[3]));
    std::ifstream input(argv[4]);if(!input) throw std::runtime_error("missing MSC candidate TSV");
    std::cout<<std::setprecision(17);std::string line;
    while(std::getline(input,line)) {
        const auto tab=line.find('\t');if(tab==std::string::npos) throw std::runtime_error("MSC TSV requires id and rooted gene tree");
        const auto tree=aioi::parse_newick(line.substr(tab+1),false);
        const auto score=aioi::research::msc_topology_probability(s,tree,m);
        std::cout<<"{\"id\":"<<aioi::json_string(line.substr(0,tab))<<",\"model\":\"experimental_single_copy_MSC_topology\",\"species_units\":\"coalescent\",\"log_probability\":"<<score.log_probability
                 <<",\"maximum_states\":"<<score.maximum_states<<",\"uniformization_steps\":"<<score.uniformization_steps<<"}\n";
    }return 0;
} catch(const aioi::Error& e) {std::cerr<<e.what()<<'\n';return static_cast<int>(e.code());}
  catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;} }
#endif
