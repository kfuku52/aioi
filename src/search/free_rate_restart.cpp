#include "aioi/detail/free_rate_line.hpp"
#include "aioi/detail/cpu_budget.hpp"
#include <algorithm>
#include <array>
#include <cmath>

namespace aioi::detail {
namespace {
struct Bin {
    double proxy;
    std::size_t count;
};

// Each pattern needs just one unordered Fitch traversal. Full masks (including
// gaps) are neutral in an intersection. Partial ambiguities remain state sets.
std::vector<Bin> fitch_bins(const Tree& tree,const Patterns& patterns,std::size_t states) {
    const auto tips=patterns.taxa.size(),rows=patterns.weights.size();
    // Bound both the scratch vectors and the scan (at most 1 GiB of masks).
    // A very long repeated alignment costs only its unique columns.
    if(tree.unrooted || tips<2 || tree.nodes.size()>(1u<<20) ||
       rows<2 || rows>(1u<<20) || rows>(1u<<27)/tips || CpuBudget::expired()) return {};
    struct Merge {NodeId parent,left,right;};
    std::vector<Merge> merges;
    std::vector<NodeId> leaves(tips);
    for(auto id:postorder(tree)) {
        const auto& node=tree.nodes[id];
        if(node.leaf()) {
            const auto it=std::lower_bound(patterns.taxa.begin(),patterns.taxa.end(),node.label);
            if(it==patterns.taxa.end() || *it!=node.label) return {};
            leaves[static_cast<std::size_t>(it-patterns.taxa.begin())]=id;
        } else if(node.children.size()==2) {
            merges.push_back({id,node.children[0],node.children[1]});
        } else return {};
    }
    const auto unknown=(std::uint64_t{1}<<states)-1;
    std::vector<std::uint64_t> masks(tree.nodes.size());
    std::vector<Bin> bins;
    bins.reserve(rows);
    for(std::size_t i=0;i<rows;++i) {
        if(CpuBudget::expired()) return {};
        const auto& column=patterns.masks[i];
        std::size_t known=0,changes=0;
        for(std::size_t t=0;t<tips;++t) {
            masks[leaves[t]]=column[t];
            known+=column[t]!=unknown;
        }
        if(!known) continue; // No proxy. The full score still includes this column.
        for(auto [parent,left,right]:merges) {
            const auto a=masks[left],b=masks[right];
            masks[parent]=(a&b)?(a&b):(a|b);
            changes+=(a&b)==0;
        }
        bins.push_back({(static_cast<double>(changes)+.5)*static_cast<double>(tips)/static_cast<double>(known),
                        static_cast<std::size_t>(patterns.weights[i])});
    }
    if(CpuBudget::expired()) return {};
    std::sort(bins.begin(),bins.end(),[](Bin a,Bin b){return a.proxy<b.proxy;});
    std::size_t used=0;
    for(auto bin:bins) {
        if(used && bins[used-1].proxy==bin.proxy) bins[used-1].count+=bin.count;
        else bins[used++]=bin;
    }
    bins.resize(used);
    return bins;
}

// Quantile cuts may fall inside a tied bin. Move to a nearby distinct value
// only within both the global and local windows. Ratios order log gaps exactly.
std::size_t boundary(const std::vector<Bin>& bins,std::size_t target,std::size_t radius) {
    std::size_t position=0,cut=target;
    double largest=1;
    for(std::size_t i=1;i<bins.size();++i) {
        position+=bins[i-1].count;
        if(position>target+radius) break;
        if(position+radius<target) continue;
        const double gap=bins[i].proxy/bins[i-1].proxy;
        if(gap>largest) {largest=gap;cut=position;}
    }
    return cut;
}
}

std::optional<double> split_free_rate(const Tree& tree,const Patterns& patterns,
                                      const Substitution& current,SubstitutionParameters& proposal) {
    if(!current.free_rate || current.rates.size()!=4 || current.weights.size()!=4 ||
       (current.states!=4 && current.states!=20)) return {};
    const auto bins=fitch_bins(tree,patterns,current.states);
    if(bins.size()<2 || CpuBudget::expired()) return {};
    std::size_t n=0;
    for(auto b:bins) n+=b.count;
    const auto& w=current.weights;
    const double scale=static_cast<double>(n)/(w[0]+w[1]+w[2]);
    std::array<std::size_t,4> cuts{0,0,0,n};
    double cumulative=0;
    for(std::size_t i=0;i<2;++i) {
        cumulative+=w[i];
        const auto target=static_cast<std::size_t>(std::round(cumulative*scale));
        const auto radius=static_cast<std::size_t>(std::min(.03*static_cast<double>(n),
                                                           .2*scale*std::min(w[i],w[i+1])));
        cuts[i+1]=boundary(bins,target,radius);
    }

    using Category=std::pair<double,std::size_t>;
    std::array<Category,4> classes;
    Category lower;
    std::size_t split=0;
    double best=0;
    for(std::size_t i=0;i<3;++i) {
        const auto lo=cuts[i],hi=cuts[i+1];
        if(lo>=hi) return {};
        const auto count=hi-lo;
        const double rate=current.rates[i];
        classes[i]={rate,count};
        const auto minimum=std::max<std::size_t>(8,(count+49)/50);
        if(count<2*minimum) continue;
        // Clip multiplicities at both prior boundaries without expanding sites.
        auto visit=[&](auto add) {
            std::size_t start=0;
            for(auto [value,size]:bins) {
                const auto end=start+size;
                if(end>lo) add(value,std::min(end,hi)-std::max(start,lo));
                if(end>=hi) break;
                start=end;
            }
        };
        double total=0,left=0;
        visit([&](double x,std::size_t k){total+=x*static_cast<double>(k);});
        const double mean=total/static_cast<double>(count);
        std::size_t a=0;
        visit([&](double x,std::size_t k) {
            left+=x*static_cast<double>(k);
            a+=k;
            const auto b=count-a;
            if(a<minimum || b<minimum) return;
            const double low=left/static_cast<double>(a)/mean;
            const double high=(total-left)/static_cast<double>(b)/mean;
            // Half the reduction in within-class Poisson deviance.
            const double gain=left*std::log(low)+(total-left)*std::log(high);
            if(gain>best) {
                best=gain;
                split=i;
                lower={rate*low,a};
                classes[3]={rate*high,b};
            }
        });
    }
    if(!(best>0)) return {};
    classes[split]=lower;
    std::sort(classes.begin(),classes.end());
    double sum=0;
    for(auto [rate,count]:classes) sum+=rate*static_cast<double>(count);
    // make_substitution normalizes these ratios to unit mean. Compensate
    // every edge by the raw mean so unsplit class distances stay unchanged.
    proposal.free_rate_rates.resize(4);
    proposal.free_rate_weights.resize(4);
    for(std::size_t i=0;i<4;++i) {
        proposal.free_rate_rates[i]=classes[i].first/classes.back().first;
        proposal.free_rate_weights[i]=static_cast<double>(classes[i].second)/static_cast<double>(classes.back().second);
    }
    return sum/static_cast<double>(n);
}
}
