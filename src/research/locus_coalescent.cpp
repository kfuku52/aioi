#include "aioi/research/locus_coalescent.hpp"
#include "aioi/input.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <cmath>
#include <functional>
#include <numeric>
#include <set>
#include <sstream>
#include <random>

namespace aioi::research {
namespace {
struct HistoryNode {std::vector<std::size_t> children;std::size_t species=0;double time=0;bool founder=false;};
struct Copy {std::size_t species,node;};
struct History {std::vector<HistoryNode> nodes;std::vector<Copy> active;long double weight=1;std::array<unsigned,3> events{};};
struct Step {double start,end;};
std::string counts_key(const std::vector<std::string>& species,const std::map<std::string,unsigned>& counts) {
    std::string out;for(const auto& s:species) {if(!out.empty()) out+=",";out+=s+":"+std::to_string(counts.contains(s)?counts.at(s):0);}return out;
}
}
struct LocusCoalescentModel::Impl {
    Tree species;LocusModelOptions options;double height=0;
    std::vector<double> split_time;std::vector<Step> steps;std::vector<History> complete;
    std::vector<std::string> labels;std::map<std::string,double> counts;
    long double total=0,nonempty=0;
    Impl(const Tree& s,const LocusModelOptions& o):species(s),options(o) {
        if(s.nodes.empty()||s.root>=s.nodes.size()) invalid("invalid species root");
        labels=s.leaf_labels();std::sort(labels.begin(),labels.end());
        if(s.unrooted) invalid("rooted species tree required");
        if(s.nodes[s.root].length&&*s.nodes[s.root].length!=0) unsupported("crown-origin locus model does not support a root stem");
        if(labels.size()<2||labels.size()>(o.continuous_monte_carlo?8u:3u)) unsupported("unsupported species count for locus+MSC backend");
        for(const auto& n:s.nodes) if(!n.leaf()&&n.children.size()!=2) invalid("binary dated species tree required");
        height=validate_ultrametric(s);
        if(!(height>0)||height>10) unsupported("species crown height must be in (0,10]");
        if(!o.continuous_monte_carlo&&(o.steps_per_epoch<1||o.steps_per_epoch>32||o.max_events>2)) unsupported("experimental lattice supports 1..32 steps/epoch and 0..2 events");
        if(o.continuous_monte_carlo&&(o.samples<128||o.samples>200000)) unsupported("continuous history samples must be in [128,200000]");
        if(!std::isfinite(o.population_size)||o.population_size<.1||o.population_size>100) unsupported("population size must be in [0.1,100]");
        for(auto rate:{o.duplication,o.transfer,o.loss}) if(!std::isfinite(rate)||rate<0||rate>5) invalid("locus rates must be finite in [0,5]");
        if(!o.allow_transfer&&o.transfer!=0) unsupported("DL+MSC requires transfer=0");
        split_time.resize(s.nodes.size());split_time[s.root]=0;
        std::function<void(std::size_t)> visit=[&](auto i) {for(auto c:s.nodes[i].children) {
            if(!s.nodes[c].length||*s.nodes[c].length<=0) unsupported("positive species time edges required");
            split_time[c]=split_time[i]+*s.nodes[c].length;visit(c);}};visit(s.root);
        std::set<double> boundaries{0,height};for(std::size_t i=0;i<s.nodes.size();++i) if(!s.nodes[i].leaf()) boundaries.insert(split_time[i]);
        std::vector<double> times(boundaries.begin(),boundaries.end());
        for(std::size_t i=1;i<times.size();++i) for(unsigned j=0;j<o.steps_per_epoch;++j)
            steps.push_back({times[i-1]+(times[i]-times[i-1])*j/o.steps_per_epoch,times[i-1]+(times[i]-times[i-1])*(j+1)/o.steps_per_epoch});
        if(o.continuous_monte_carlo) {
            std::mt19937_64 rng(o.seed);
            for(std::size_t sample=0;sample<o.samples;++sample) simulate(times,rng);
        }else {
            History initial;initial.nodes.push_back({{},s.root,0,false});initial.active.push_back({s.root,0});enumerate(std::move(initial),0);
        }
        if(std::abs(total-1)>2e-11L) throw std::runtime_error("locus history probability not normalized");
    }
    std::size_t child(History& h,std::size_t parent,std::size_t population,bool founder) {
        auto id=h.nodes.size();h.nodes.push_back({{},population,0,founder});h.nodes[parent].children.push_back(id);return id;
    }
    void speciations(History& h,double t) {
        std::vector<Copy> next;
        for(const auto& c:h.active) {
            const auto& pop=species.nodes[c.species];
            if(!pop.leaf()&&std::abs(split_time[c.species]-t)<1e-10) {
                h.nodes[c.node].time=t;
                for(auto s:pop.children) next.push_back({s,child(h,c.node,s,false)});
            } else next.push_back(c);
        }h.active=std::move(next);
    }
    void finish(History h) {
        for(const auto& c:h.active) h.nodes[c.node].time=height;
        total+=h.weight;if(!h.active.empty()) nonempty+=h.weight;
        std::map<std::string,unsigned> observed;for(const auto& c:h.active) ++observed[species.nodes[c.species].label];
        counts[counts_key(labels,observed)]+=static_cast<double>(h.weight);
        complete.push_back(std::move(h));
        if(complete.size()>options.history_limit) throw Error(ExitCode::resource,"locus history resource limit reached; no histories dropped");
    }
    void event(History& h,std::size_t index,unsigned type,std::size_t recipient,double time) {
        ++h.events[type];const auto copy=h.active[index];h.nodes[copy.node].time=time;
        h.active.erase(h.active.begin()+static_cast<std::ptrdiff_t>(index));
        if(type!=2) {
            h.active.push_back({copy.species,child(h,copy.node,copy.species,false)});
            h.active.push_back({recipient,child(h,copy.node,recipient,true)});
        }
    }
    void simulate(const std::vector<double>& times,std::mt19937_64& rng) {
        History h;h.weight=1.L/options.samples;h.nodes.push_back({{},species.root,0,false});h.active.push_back({species.root,0});
        std::uniform_real_distribution<double> uniform(0,1);
        for(std::size_t epoch=1;epoch<times.size();++epoch) {
            double now=times[epoch-1];speciations(h,now);
            std::vector<std::size_t> populations;const auto midpoint=(now+times[epoch])/2;
            for(std::size_t i=0;i<species.nodes.size();++i) if(i!=species.root&&split_time[*species.nodes[i].parent]<=midpoint&&midpoint<split_time[i]) populations.push_back(i);
            const double transfer=options.allow_transfer&&populations.size()>1?options.transfer:0;
            const double per_copy=options.duplication+transfer+options.loss;
            while(!h.active.empty()&&per_copy>0) {
                const double wait=std::exponential_distribution<double>(h.active.size()*per_copy)(rng);
                if(now+wait>=times[epoch]) break;now+=wait;
                const auto index=std::uniform_int_distribution<std::size_t>(0,h.active.size()-1)(rng);
                const auto draw=uniform(rng)*per_copy;unsigned type=draw<options.duplication?0:draw<options.duplication+transfer?1:2;
                auto recipient=h.active[index].species;
                if(type==1) {
                    std::vector<std::size_t> others;for(auto p:populations) if(p!=recipient) others.push_back(p);
                    recipient=others[std::uniform_int_distribution<std::size_t>(0,others.size()-1)(rng)];
                }
                event(h,index,type,recipient,now);
                if(h.nodes.size()>8192||h.active.size()>1024) throw Error(ExitCode::resource,"continuous locus simulation resource limit; no sample censored");
            }
        }finish(std::move(h));
    }
    void enumerate(History h,std::size_t position) {
        if(position==steps.size()) {
            finish(std::move(h));
            return;
        }
        const auto step=steps[position];speciations(h,step.start);
        if(h.active.empty()||std::accumulate(h.events.begin(),h.events.end(),0u)>=options.max_events) {enumerate(std::move(h),position+1);return;}
        std::vector<std::size_t> populations;
        const double mid=(step.start+step.end)/2;
        for(std::size_t i=0;i<species.nodes.size();++i) if(i!=species.root&&split_time[*species.nodes[i].parent]<=mid&&mid<split_time[i]) populations.push_back(i);
        const double transfer=options.allow_transfer&&populations.size()>1?options.transfer:0;
        const double rate=options.duplication+options.loss+transfer;
        if(rate==0) {enumerate(std::move(h),position+1);return;}
        const double hazard=h.active.size()*rate;
        const long double event_mass=-std::expm1(-hazard*(step.end-step.start));
        auto none=h;none.weight*=std::exp(-hazard*(step.end-step.start));enumerate(std::move(none),position+1);
        auto branch=[&](std::size_t index,unsigned type,std::size_t recipient,double probability_rate) {
            History next=h;next.weight*=event_mass*probability_rate/hazard;
            event(next,index,type,recipient,mid);
            enumerate(std::move(next),position+1);
        };
        for(std::size_t i=0;i<h.active.size();++i) {
            if(options.duplication>0) branch(i,0,h.active[i].species,options.duplication);
            if(options.loss>0) branch(i,2,h.active[i].species,options.loss);
            if(transfer>0) for(auto recipient:populations) if(recipient!=h.active[i].species)
                branch(i,1,recipient,transfer/(populations.size()-1));
        }
    }
};
LocusCoalescentModel::LocusCoalescentModel(const Tree& s,const LocusModelOptions& o):impl_(std::make_shared<Impl>(s,o)) {}
std::size_t LocusCoalescentModel::histories() const {return impl_->complete.size();}
double LocusCoalescentModel::total_history_mass() const {return static_cast<double>(impl_->total);}
double LocusCoalescentModel::nonempty_probability() const {return static_cast<double>(impl_->nonempty);}
std::map<std::string,double> LocusCoalescentModel::copy_count_distribution() const {return impl_->counts;}
LocusModelScore LocusCoalescentModel::evaluate(const Tree& gene,const std::map<std::string,std::string>& mapping) const {
    const auto& p=*impl_;const auto genes=gene.leaf_labels();
    if(gene.unrooted) invalid("rooted gene tree required");
    for(const auto& n:gene.nodes) if(!n.leaf()&&n.children.size()!=2) invalid("binary gene tree required");
    if(genes.empty()||genes.size()>(p.options.continuous_monte_carlo?8u:4u)) unsupported("unsupported gene count for locus+MSC backend");
    if(mapping.size()!=genes.size()) invalid("gene mapping size mismatch");
    std::map<std::string,std::vector<std::string>> wanted;
    for(const auto& label:genes) {
        auto it=mapping.find(label);if(it==mapping.end()||!std::binary_search(p.labels.begin(),p.labels.end(),it->second)) invalid("invalid gene species mapping");
        wanted[it->second].push_back(label);
    }
    std::map<std::string,unsigned> wanted_counts;for(auto& [s,names]:wanted) {std::sort(names.begin(),names.end());wanted_counts[s]=static_cast<unsigned>(names.size());}
    const auto key=counts_key(p.labels,wanted_counts);
    LocusModelScore score;score.nonempty_probability=nonempty_probability();score.copy_count_probability=p.counts.contains(key)?p.counts.at(key):0;
    long double mass=0,square_sum=0;std::array<long double,3> event_mass{};
    for(const auto& h:p.complete) {
        std::map<std::string,std::vector<std::size_t>> observed;
        for(const auto& c:h.active) observed[p.species.nodes[c.species].label].push_back(c.node);
        bool matches=true;for(const auto& s:p.labels) if(observed[s].size()!=wanted[s].size()) matches=false;
        if(!matches) continue;++score.matching_histories;
        PopulationTree population;population.root=0;population.nodes.resize(h.nodes.size());
        for(std::size_t i=0;i<h.nodes.size();++i) {
            population.nodes[i].children=h.nodes[i].children;population.nodes[i].founder_at_parent=h.nodes[i].founder;
            for(auto c:h.nodes[i].children) population.nodes[c].length=(h.nodes[c].time-h.nodes[i].time)/p.options.population_size;
        }
        std::size_t assignments=0;long double probability=0;
        std::function<void(std::size_t)> assign=[&](auto index) {
            if(index==p.labels.size()) {
                if(score.label_assignments+assignments>=1000000) throw Error(ExitCode::resource,"sample-label assignment resource limit; no assignments dropped");
                auto value=coalescent_probability(population,gene);if(value.feasible) probability+=std::exp(static_cast<long double>(value.log_probability));++assignments;return;
            }
            const auto& s=p.labels[index];auto names=wanted[s];
            do {
                for(std::size_t j=0;j<names.size();++j) population.nodes[observed[s][j]].samples={names[j]};
                assign(index+1);
            }while(std::next_permutation(names.begin(),names.end()));
        };
        if(genes.size()<=2) {probability=1;assignments=1;}else assign(0);
        score.label_assignments+=assignments;
        const auto contribution=h.weight*probability/assignments;mass+=contribution;
        if(p.options.continuous_monte_carlo) {
            const auto ratio=probability/assignments;
            square_sum+=ratio*ratio;
        }
        for(unsigned i=0;i<3;++i) event_mass[i]+=contribution*h.events[i];
    }
    const auto denominator=p.options.ascertain_nonempty?p.nonempty:1;
    score.feasible=mass>0&&denominator>0;score.log_probability=score.feasible?static_cast<double>(std::log(mass/denominator)):-INFINITY;
    if(score.log_probability>1e-9) throw std::runtime_error("joint locus/coalescent probability exceeds one");
    if(mass>0) for(unsigned i=0;i<3;++i) score.conditional_event_expectations[i]=static_cast<double>(event_mass[i]/mass);
    if(p.options.continuous_monte_carlo) {
        if(!score.matching_histories||mass==0) throw Error(ExitCode::resource,"insufficient matching sampled histories; zero estimate is not asserted to be zero likelihood");
        const long double n=p.options.samples;
        // Delta-method ratio standard error for at-least-one conditioning.
        const auto mean=mass,prob=mass/denominator;
        const auto variance=square_sum/n-2*prob*mean+prob*prob*(p.options.ascertain_nonempty?denominator:1);
        score.monte_carlo_standard_error=static_cast<double>(std::sqrt(std::max(0.L,variance)/(n-1))/denominator);
    }
    return score;
}
}
