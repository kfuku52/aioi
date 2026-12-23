#include "aioi/detail/conversion.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <array>
#include <bit>
#include <cmath>
#include <limits>

namespace aioi::detail {
namespace {
constexpr double neg=-std::numeric_limits<double>::infinity();
double logadd(double x,double y) {
    if(x<y) std::swap(x,y);
    if(y==neg) return x;
    return x+std::log1p(std::exp(y-x));
}
using Bases=std::array<double,4>;
struct Message {
    Bases v{};
    double scale=0;
    void normalize() {
        const double m=*std::max_element(v.begin(),v.end());
        if(m==0) { scale=neg;return; }
        for(auto& x:v) x/=m;
        scale+=std::log(m);
    }
    double total() const {
        const auto sum=v[0]+v[1]+v[2]+v[3];
        return sum==0 ? neg : scale+std::log(sum);
    }
};
Message product(const Message& a,const Message& b) {
    Message r;
    r.scale=a.scale+b.scale;
    for(unsigned i=0;i<4;++i) r.v[i]=a.v[i]*b.v[i];
    r.normalize();
    return r;
}
using Matrix=std::array<double,16>;
Message step(const Message& a,const Matrix& t,bool down) {
    Message r;
    r.scale=a.scale;
    for(unsigned i=0;i<4;++i) for(unsigned j=0;j<4;++j)
        r.v[i]+=a.v[j]*t[down ? 4*j+i : 4*i+j];
    r.normalize();
    return r;
}
struct Tip {
    const std::string* name;
    const std::vector<std::uint64_t>* bases;
    // log P(column without this tip) - log P(column)
    std::vector<double> leave_out;
};

// One upward and one downward pass per site and rate class. Mix across
// classes before taking the conditional ratio. Even a class with zero
// full-site probability can have positive probability without a recipient.
void conditionals(const Tree& tree,const Substitution& model,std::size_t sites,
                  std::vector<Tip>& tips,double expected) {
    const auto n=tree.nodes.size();
    const auto order=postorder(tree);
    std::map<std::string,std::size_t> index;
    for(std::size_t i=0;i<tips.size();++i) index.emplace(*tips[i].name,i);
    std::vector<std::size_t> leaf(n);
    std::vector<Matrix> matrices(n);
    std::vector<Message> up(n),down(n);
    std::vector<double> full(sites,neg);
    Message prior;
    std::copy_n(model.frequencies.begin(),4,prior.v.begin());
    for(auto id:order) {
        if(tree.nodes[id].leaf()) leaf[id]=index.at(tree.nodes[id].label);
        else if(tree.nodes[id].children.size()!=2) unsupported("Conversion requires a binary tree");
    }
    for(std::size_t k=0;k<model.rates.size();++k) {
        if(model.weights[k]==0) continue;
        const double log_weight=std::log(model.weights[k]);
        for(auto id:order) if(id!=tree.root) {
            const auto t=model.transition(tree.nodes[id].length.value_or(.1)*model.rates[k]);
            std::copy_n(t.begin(),16,matrices[id].begin());
        }
        for(std::size_t s=0;s<sites;++s) {
            for(auto id:order) {
                const auto& c=tree.nodes[id].children;
                Message a;
                if(c.empty()) {
                    const auto mask=tips[leaf[id]].bases->at(s);
                    for(unsigned i=0;i<4;++i) a.v[i]=double((mask>>i)&1);
                } else a=product(up[c[0]],up[c[1]]);
                up[id]=id==tree.root ? a : step(a,matrices[id],false);
            }
            const auto root=tree.root;
            full[s]=logadd(full[s],log_weight+product(prior,up[root]).total());
            down[root]=prior;
            for(auto it=order.rbegin();it!=order.rend();++it) {
                const auto id=*it;
                const auto& c=tree.nodes[id].children;
                if(c.empty()) {
                    auto& v=tips[leaf[id]].leave_out[s];
                    v=logadd(v,log_weight+down[id].total());
                } else for(unsigned j=0;j<2;++j)
                    down[c[j]]=step(product(down[id],up[c[1-j]]),matrices[c[j]],true);
            }
        }
    }
    long double replay=0;
    for(std::size_t s=0;s<sites;++s) {
        replay+=full[s];
        for(auto& tip:tips) {
            auto& x=tip.leave_out[s];
            x-=full[s];
            if(!std::isfinite(x) || x < -1e-7)
                throw Error(ExitCode::numerical,"Invalid conversion conditional probability");
        }
    }
    if(!std::isfinite(replay) || std::abs(replay-expected)>1e-7+1e-11*std::abs(expected))
        throw Error(ExitCode::numerical,"Conversion background disagrees with the primary sequence score");
}

// Sum over every nonempty interval, with unnormalized mass q^(length-1).
// The maximum-weight interval is tracked separately for localization.
struct Intervals {
    double ending=neg,total=neg,best_ending=neg,best=neg,whole=0;
    std::size_t start=0,left=0,right=0;
    void add(std::size_t i,double ratio,double log_q) {
        whole+=ratio;
        ending=ratio+logadd(0.,log_q+ending);
        total=logadd(total,ending);
        if(log_q+best_ending>0) best_ending+=log_q+ratio;
        else { best_ending=ratio;start=i; }
        if(best_ending>best) { best=best_ending;left=start;right=i; }
    }
};
bool callable(std::uint64_t d,std::uint64_t r) {return std::has_single_bit(d) && std::has_single_bit(r);}
using Kernel=std::array<std::array<double,16>,16>;
Intervals scan(const Tip& donor,const Tip& recipient,const Kernel& kernel,double log_q) {
    Intervals result;
    const auto& a=*donor.bases;
    const auto& b=*recipient.bases;
    for(std::size_t i=0;i<a.size();++i) {
        const double gain=callable(a[i],b[i]) ? kernel[a[i]][b[i]]+recipient.leave_out[i] : 0.;
        result.add(i,gain,log_q);
    }
    return result;
}
} // namespace

Json conversion_profile(const Tree& tree,const Alignment& alignment,const Substitution& subst,
                        const std::map<std::string,std::string>& mapping,
                        double log_sequence,double log_reconciliation,double mean_length,double distance) {
    if(alignment.datatype!=Datatype::dna || subst.states!=4) unsupported("Conversion requires DNA");
    if(!(mean_length>1 && std::isfinite(mean_length) && distance>0 && std::isfinite(distance)))
        invalid("Conversion requires a mean length above one and a positive distance");
    const auto n=alignment.sites;
    std::map<std::string,std::vector<std::size_t>> groups;
    std::vector<Tip> tips;
    for(const auto& [name,bases]:alignment.masks) {
        groups[mapping.at(name)].push_back(tips.size());
        tips.push_back({&name,&bases,{}});
    }
    std::size_t pairs=0;
    for(const auto& [species,g]:groups) pairs+=g.size()*(g.size()-1);
    if(!pairs) return Json::Object{{"status",std::string("no_same_species_pair")}};
    for(auto& tip:tips) tip.leave_out.assign(n,neg);
    conditionals(tree,subst,n,tips,log_sequence);

    // A recent copy followed by a residual substitution distance independent
    // of the background site's latent rate. The mask of callable positions
    // is fixed. Uncallable positions retain the background emission.
    Kernel kernel{};
    const auto t=subst.transition(distance);
    for(unsigned i=0;i<4;++i) for(unsigned j=0;j<4;++j) {
        if(!(t[4*i+j]>0)) throw Error(ExitCode::numerical,"Degenerate conversion substitution kernel");
        kernel[1u<<i][1u<<j]=std::log(t[4*i+j]);
    }
    const double log_q=std::log1p(-1/mean_length);
    Intervals prior;
    for(std::size_t i=0;i<n;++i) prior.add(i,0.,log_q);
    double mass=neg,whole_mass=neg;
    Intervals best;
    std::size_t donor=0,recipient=0;
    for(const auto& [species,g]:groups) for(auto r:g) for(auto d:g) if(d!=r) {
        const auto intervals=scan(tips[d],tips[r],kernel,log_q);
        mass=logadd(mass,intervals.total);
        whole_mass=logadd(whole_mass,intervals.whole);
        if(intervals.total>best.total) { best=intervals;donor=d;recipient=r; }
    }
    const double ratio=mass-prior.total-std::log(double(pairs));
    const double whole=whole_mass-std::log(double(pairs));
    if(!std::isfinite(ratio) || !std::isfinite(whole)) throw Error(ExitCode::numerical,"Invalid marginalized conversion evidence");
    Json candidate;
    if(best.total-prior.total>1e-9) {
        const auto& a=tips[donor];
        const auto& b=tips[recipient];
        const auto reverse=scan(b,a,kernel,log_q);
        // A tract spanning all callable overlap has no informative flanks.
        // Expose the counts even if the likelihood ratio is large.
        std::array<std::size_t,3> overlap{},matches{};
        for(std::size_t i=0;i<n;++i) {
            const auto d=(*a.bases)[i],r=(*b.bases)[i];
            if(!callable(d,r)) continue;
            const auto part=i<best.left ? 0u : i>best.right ? 2u : 1u;
            ++overlap[part];
            matches[part]+=(d==r);
        }
        candidate=Json::Object{{"donor",*a.name},{"recipient",*b.name},{"species",mapping.at(*a.name)},
            {"start",double(best.left+1)},{"end",double(best.right+1)},
            {"callable_sites",double(overlap[1])},{"matches",double(matches[1])},
            {"left_callable_sites",double(overlap[0])},{"left_matches",double(matches[0])},
            {"right_callable_sites",double(overlap[2])},{"right_matches",double(matches[2])},
            {"log_tract_over_whole_pair",best.total-prior.total-best.whole},
            {"pair_weight",std::exp(best.total-mass)},{"reverse_pair_weight",std::exp(reverse.total-mass)},
            {"interval_weight_given_pair",std::exp(best.best-best.total)}};
    }
    return Json::Object{{"status",std::string("ok")},{"affects_primary_fit",false},
        {"model",std::string("one_terminal_copy_tract")},{"ordered_pairs",double(pairs)},
        {"mean_length",mean_length},{"distance",distance},{"log_likelihood_ratio",ratio},
        {"log_whole_over_no_c",whole},{"log_tract_over_whole",ratio-whole},
        {"log_sequence_no_c",log_sequence},{"log_sequence_one_c",log_sequence+ratio},
        {"log_joint_no_c",log_sequence+log_reconciliation},
        {"log_joint_one_c",log_sequence+log_reconciliation+ratio},{"candidate",candidate}};
}
} // namespace aioi::detail
