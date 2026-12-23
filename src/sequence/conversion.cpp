#include "aioi/detail/conversion.hpp"
#include "aioi/error.hpp"
#include "aioi/history.hpp"
#include "aioi/reconciliation.hpp"
#include <set>
#include <algorithm>
#include <array>
#include <bit>
#include <cmath>
#include <limits>
#include <numeric>
#include <span>
#include <unordered_map>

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
constexpr auto masks=[] {
    std::array<Message,16> result{};
    for(unsigned m=0;m<16;++m) for(unsigned i=0;i<4;++i)
        result[m].v[i]=double((m>>i)&1);
    return result;
}();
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

// Incomparable internal gene edges with the same internal species LCA
// form an undated ancestral opportunity. The selected endpoints are
// midpoints of the incoming gene edges, in substitution units.
struct Paths {
    const Tree& tree;
    std::vector<unsigned> depth;
    explicit Paths(const Tree& t):tree(t),depth(t.nodes.size()) {
        const auto order=postorder(tree);
        for(auto it=order.rbegin();it!=order.rend();++it)
            if(*it!=tree.root) depth[*it]=1+depth[parent(*it)];
    }
    NodeId parent(NodeId i) const {return tree.nodes[i].parent.value();}
    NodeId lca(NodeId a,NodeId b) const {
        while(depth[a]>depth[b]) a=parent(a);
        while(depth[b]>depth[a]) b=parent(b);
        while(a!=b) {a=parent(a);b=parent(b);}
        return a;
    }
};
Json descendants(const Tree& tree,NodeId root) {
    Json::Array tips;
    std::vector<NodeId> stack{root};
    while(!stack.empty()) {
        const auto& node=tree.nodes[stack.back()];
        stack.pop_back();
        if(node.leaf()) tips.emplace_back(node.label);
        else for(auto i:node.children) stack.push_back(i);
    }
    std::sort(tips.begin(),tips.end(),[](const Json& a,const Json& b){return a.string()<b.string();});
    return tips;
}
struct Ancestral {
    struct Pair {
        NodeId d,r,ancestor,species;
        std::vector<double> log_sites;
    };
    Paths gene;
    std::vector<Pair> pairs;
    std::vector<std::size_t> emission_order;
    std::vector<Matrix> half,copy;
    std::vector<Message> donor,recipient;
    std::vector<NodeId> active;
    std::size_t added=0;
    explicit Ancestral(const Tree& tree,const Tree& species,const std::map<std::string,std::string>& mapping,
                       const ConversionAncestry* ancestry)
        :gene(tree),half(tree.nodes.size()),copy(half.size()),donor(half.size()),recipient(half.size()) {
        Paths sp(species);
        std::map<std::string,NodeId> names;
        for(auto id:postorder(species)) if(species.nodes[id].leaf()) names.emplace(species.nodes[id].label,id);
        std::vector<NodeId> mapped(tree.nodes.size());
        std::map<NodeId,std::vector<NodeId>> groups;
        for(auto id:postorder(tree)) {
            const auto& node=tree.nodes[id];
            if(node.leaf()) mapped[id]=names.at(mapping.at(node.label));
            else {
                if(node.children.size()!=2) unsupported("Ancestral conversion requires binary trees");
                const auto s=sp.lca(mapped[node.children[0]],mapped[node.children[1]]);
                mapped[id]=s;
                if(id!=tree.root && !species.nodes[s].leaf()) groups[s].push_back(id);
            }
        }
        for(const auto& [s,group]:groups) for(auto d:group) {
            bool used=false;
            for(auto r:group) if(d!=r) {
                const auto a=gene.lca(d,r);
                if(a==d || a==r) continue;
                pairs.push_back({d,r,a,s,{}});
                used=true;
            }
            if(used) active.push_back(d);
        }
        if(!ancestry) return;
        const auto h=traceback_history(species,ancestry->quality,mapping,ancestry->rates,
                                      ancestry->origin,ancestry->conditioned,tree,ancestry->eta);
        // Project H edges onto G only when the descendant labels agree
        // exactly. X can remove clades. LCA alone would silently enlarge them.
        std::map<std::string,NodeId> leaves;
        std::vector<std::size_t> observed(tree.nodes.size()),latent(h.latent_tree.nodes.size());
        for(auto i:postorder(tree)) {
            const auto& n=tree.nodes[i];
            if(n.leaf()) {leaves.emplace(n.label,i);observed[i]=1;}
            else for(auto j:n.children) observed[i]+=observed[j];
        }
        std::vector<NodeId> projected(latent.size());
        for(auto i:postorder(h.latent_tree)) {
            const auto& n=h.latent_tree.nodes[i];
            if(n.leaf()) {projected[i]=leaves.at(n.label);latent[i]=1;}
            else {
                const auto a=n.children[0],b=n.children[1];
                projected[i]=gene.lca(projected[a],projected[b]);
                latent[i]=latent[a]+latent[b];
            }
        }
        // Include states on one-survivor paths, including those above
        // terminal gene edges. A shared state is an undated opportunity.
        std::map<NodeId,std::set<NodeId>> occupancy;
        for(const auto& ev:h.events) {
            const auto i=projected[ev.gene];
            if(i!=tree.root && latent[ev.gene]==observed[i] && !species.nodes[ev.species].leaf())
                occupancy[ev.species].insert(i);
        }
        // One midpoint emission per directed pair even across several
        // shared states. Keep existing LCA annotations, otherwise report
        // one deepest shared state, with postorder breaking ties.
        std::vector<NodeId> order=postorder(species);
        std::stable_sort(order.begin(),order.end(),[&](auto i,auto j){return sp.depth[i]>sp.depth[j];});
        std::set<std::pair<NodeId,NodeId>> seen;
        std::vector<bool> enabled(tree.nodes.size());
        for(const auto& p:pairs) {seen.emplace(p.d,p.r);enabled[p.d]=true;}
        for(auto s:order) {
            const auto found=occupancy.find(s);
            if(found==occupancy.end()) continue;
            for(auto d:found->second) for(auto r:found->second) if(d!=r) {
                const auto a=gene.lca(d,r);
                if(a==d || a==r || !seen.emplace(d,r).second) continue;
                pairs.push_back({d,r,a,s,{}});
                ++added;
                if(!enabled[d]) {active.push_back(d);enabled[d]=true;}
            }
        }
    }
    void prepare(const Substitution& subst,double rate,double distance) {
        // For one recipient all meeting points lie on a single path.
        // Visit deepest first so the abandoned lineage is lifted only
        // once. Keep the original pair order for reductions and MAP ties.
        if(emission_order.empty()) {
            emission_order.resize(pairs.size());
            std::iota(emission_order.begin(),emission_order.end(),std::size_t{0});
            std::sort(emission_order.begin(),emission_order.end(),[&](auto i,auto j) {
                const auto& x=pairs[i];
                const auto& y=pairs[j];
                return x.r!=y.r ? x.r<y.r : gene.depth[x.ancestor]>gene.depth[y.ancestor];
            });
        }
        for(auto id:active) {
            const auto length=gene.tree.nodes[id].length.value_or(.1)/2;
            const auto a=subst.transition(length*rate),b=subst.transition((length+distance)*rate);
            std::copy_n(a.begin(),16,half[id].begin());
            std::copy_n(b.begin(),16,copy[id].begin());
        }
    }
    void accumulate(std::size_t site,double weight,const std::vector<Message>& tips,const std::vector<Message>& up,
                    const std::vector<Message>& down,const std::vector<Matrix>& matrices) {
        const auto& nodes=gene.tree.nodes;
        for(auto id:active) {
            const auto& c=nodes[id].children;
            const auto v=c.empty() ? tips[id] : product(up[c[0]],up[c[1]]);
            donor[id]=step(v,half[id],false);
            recipient[id]=step(v,copy[id],false);
        }
        auto lift=[&](Message x,NodeId& id,NodeId stop) {
            while(gene.parent(id)!=stop) {
                const auto p=gene.parent(id);
                const auto& c=nodes[p].children;
                x=step(product(x,up[c[c[0]==id?1:0]]),matrices[p],false);
                id=p;
            }
            return x;
        };
        NodeId last=gene.tree.root,cursor=last;
        Message abandoned;
        for(auto index:emission_order) {
            auto& pair=pairs[index];
            const auto d=pair.d,r=pair.r,a=pair.ancestor;
            if(r!=last) {
                cursor=last=r;
                abandoned=Message{{1,1,1,1}};
            }
            abandoned=lift(abandoned,cursor,a);
            // Reattach the recipient below the donor midpoint. Integrate
            // the abandoned lineage out, including its old incoming edge.
            const auto joint=step(product(donor[d],recipient[r]),half[d],false);
            auto from=d;
            const auto l=lift(joint,from,a);
            const auto v=product(down[a],product(l,abandoned)).total();
            pair.log_sites[site]=logadd(pair.log_sites[site],weight+v);
        }
    }
};

// Only emissions are exchangeable. Retain the original site-to-pattern
// map for the ordered tract chain, including ambiguous and missing masks.
struct Columns {
    std::vector<std::size_t> representative,pattern;
    Columns(const std::vector<Tip>& tips,std::size_t offset,std::size_t count) {
        const auto hash=[&](std::size_t site) {
            std::size_t h=0;
            for(const auto& tip:tips) h=h*31+tip.bases->at(site);
            return h;
        };
        const auto equal=[&](std::size_t a,std::size_t b) {
            for(const auto& tip:tips) if(tip.bases->at(a)!=tip.bases->at(b)) return false;
            return true;
        };
        std::unordered_map<std::size_t,std::size_t,decltype(hash),decltype(equal)> ids(0,hash,equal);
        ids.reserve(count);
        pattern.reserve(count);
        for(std::size_t i=0;i<count;++i) {
            auto [it,added]=ids.try_emplace(offset+i,representative.size());
            if(added) representative.push_back(offset+i);
            pattern.push_back(it->second);
        }
    }
};

// One upward and one downward pass per site and rate class. Mix across
// classes before taking the conditional ratio. Even a class with zero
// full-site probability can have positive probability without a recipient.
std::vector<double> conditionals(const Tree& tree,const Substitution& model,std::size_t sites,
                  std::vector<Tip>& tips,Ancestral* paths=nullptr,double distance=0,std::size_t offset=0,
                  std::span<const std::size_t> representatives={}) {
    const auto n=tree.nodes.size();
    const auto order=postorder(tree);
    std::map<std::string,std::size_t> index;
    for(std::size_t i=0;i<tips.size();++i) index.emplace(*tips[i].name,i);
    std::vector<std::size_t> leaf(n);
    std::vector<Matrix> matrices(n);
    std::vector<Message> up(n),down(n),observations(paths && paths->added ? n : 0);
    // Cache the ordinary edge step for each DNA mask within one rate.
    // A surviving tip used as a midpoint still needs its raw observation.
    std::vector<std::array<Message,16>> tip_steps(tips.size());
    std::vector<double> full(sites,neg);
    Message prior;
    std::copy_n(model.frequencies.begin(),4,prior.v.begin());
    // Outside messages are read only at recipient tips and graft LCAs.
    // Retain the paths to those nodes, including their sibling inputs.
    std::vector<bool> needed(n);
    if(paths) for(const auto& p:paths->pairs) needed[p.ancestor]=true;
    struct Edge {NodeId parent,child,sibling;};
    std::vector<Edge> outside;
    std::vector<NodeId> recipients;
    for(auto id:order) {
        const auto& c=tree.nodes[id].children;
        if(c.empty()) {
            leaf[id]=index.at(tree.nodes[id].label);
            if(!tips[leaf[id]].leave_out.empty()) {
                needed[id]=true;
                recipients.push_back(id);
            }
        } else {
            if(c.size()!=2) unsupported("Conversion requires a binary tree");
            for(unsigned j=0;j<2;++j) if(needed[c[j]]) {
                outside.push_back({id,c[j],c[1-j]});
                needed[id]=true;
            }
        }
    }
    std::reverse(outside.begin(),outside.end());
    for(std::size_t k=0;k<model.rates.size();++k) {
        if(model.weights[k]==0) continue;
        if(paths) paths->prepare(model,model.rates[k],distance);
        const double log_weight=std::log(model.weights[k]);
        for(auto id:order) if(id!=tree.root) {
            const auto t=model.transition(tree.nodes[id].length.value_or(.1)*model.rates[k]);
            std::copy_n(t.begin(),16,matrices[id].begin());
            if(tree.nodes[id].leaf())
                for(unsigned m=0;m<16;++m) tip_steps[leaf[id]][m]=step(masks[m],matrices[id],false);
        }
        for(std::size_t s=0;s<sites;++s) {
            const auto site=representatives.empty() ? s+offset : representatives[s];
            for(auto id:order) {
                const auto& c=tree.nodes[id].children;
                if(c.empty()) {
                    const auto mask=tips[leaf[id]].bases->at(site)&15;
                    if(!observations.empty()) observations[id]=masks[mask];
                    up[id]=id==tree.root ? masks[mask] : tip_steps[leaf[id]][mask];
                } else {
                    const auto a=product(up[c[0]],up[c[1]]);
                    up[id]=id==tree.root ? a : step(a,matrices[id],false);
                }
            }
            const auto root=tree.root;
            full[s]=logadd(full[s],log_weight+product(prior,up[root]).total());
            down[root]=prior;
            for(const auto& e:outside)
                down[e.child]=step(product(down[e.parent],up[e.sibling]),matrices[e.child],true);
            for(auto id:recipients) {
                auto& v=tips[leaf[id]].leave_out[s];
                v=logadd(v,log_weight+down[id].total());
            }
            if(paths) paths->accumulate(s,log_weight,observations,up,down,matrices);
        }
    }
    return full;
}
void check_background(long double replay,double expected) {
    if(!std::isfinite(replay) || std::abs(replay-expected)>1e-7+1e-11*std::abs(expected))
        throw Error(ExitCode::numerical,"Conversion background disagrees with the primary sequence score");
}
void terminal_conditionals(const Tree& tree,const Substitution& model,std::size_t sites,
                           std::vector<Tip>& tips,double expected) {
    const auto full=conditionals(tree,model,sites,tips);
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
    check_background(replay,expected);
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
    terminal_conditionals(tree,subst,n,tips,log_sequence);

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
Json ancestral_conversion_profile(const Tree& tree,const Tree& species,const Alignment& alignment,
                        const Substitution& subst,const std::map<std::string,std::string>& mapping,
                        double log_sequence,double mean_length,double distance,const ConversionAncestry* ancestry) {
    if(alignment.datatype!=Datatype::dna || subst.states!=4) unsupported("Conversion requires DNA");
    if(!(mean_length>1 && std::isfinite(mean_length) && distance>0 && std::isfinite(distance)))
        invalid("Conversion requires a mean length above one and a positive distance");
    Ancestral paths(tree,species,mapping,ancestry);
    if(paths.pairs.empty()) return Json::Object{{"status",std::string("no_ancestral_pair")}};
    std::vector<Tip> tips;
    for(const auto& [name,bases]:alignment.masks) tips.push_back({&name,&bases,{}});
    const double log_q=std::log1p(-1/mean_length);
    Intervals prior;
    std::vector<Intervals> scans(paths.pairs.size());
    // Stream columns in bounded blocks. A tract can span any block boundary.
    const std::size_t block=std::max<std::size_t>(1,(8*1024*1024)/paths.pairs.size());
    long double replay=0;
    for(std::size_t offset=0;offset<alignment.sites;offset+=block) {
        const auto n=std::min(block,alignment.sites-offset);
        for(auto& p:paths.pairs) p.log_sites.assign(n,neg);
        auto full=conditionals(tree,subst,n,tips,&paths,distance,offset);
        for(std::size_t i=0;i<n;++i) {replay+=full[i];prior.add(i+offset,0.,log_q);}
        for(std::size_t j=0;j<scans.size();++j) for(std::size_t i=0;i<n;++i)
            scans[j].add(i+offset,paths.pairs[j].log_sites[i]-full[i],log_q);
    }
    check_background(replay,log_sequence);
    double mass=neg,whole=neg;
    std::size_t winner=0;
    for(std::size_t j=0;j<scans.size();++j) {
        mass=logadd(mass,scans[j].total);
        whole=logadd(whole,scans[j].whole);
        if(scans[j].total>scans[winner].total) winner=j;
    }
    const auto norm=std::log(double(scans.size()));
    const auto& hit=scans[winner];
    if(!std::isfinite(mass) || !std::isfinite(whole))
        throw Error(ExitCode::numerical,"Invalid ancestral conversion evidence");
    Json candidate;
    if(hit.total-prior.total>1e-9) {
        const auto& pair=paths.pairs[winner];
        candidate=Json::Object{{"donor",descendants(tree,pair.d)},{"recipient",descendants(tree,pair.r)},
            {"species_clade",descendants(species,pair.species)},{"start",double(hit.left+1)},
            {"end",double(hit.right+1)},{"pair_weight",std::exp(hit.total-mass)},
            {"interval_weight_given_pair",std::exp(hit.best-hit.total)}};
    }
    return Json::Object{{"status",std::string("ok")},{"affects_primary_fit",false},
        {"ancestry",std::string(ancestry?"expanded":"lca")},{"added_pairs",double(paths.added)},
        {"model",std::string("one_ancestral_midpoint_tract")},{"ordered_pairs",double(scans.size())},
        {"mean_length",mean_length},{"distance",distance},{"log_likelihood_ratio",mass-prior.total-norm},
        {"log_whole_over_no_c",whole-norm},{"candidate",candidate}};
}
namespace {
// Forward mass and conditional first moment of the number of starts.
// Each state also retains its best single path for tract localization.
struct Mass {
    double logp=neg,mean=0;
    template<bool report>
    void add(double x,double m) {
        if(x==neg) return;
        const auto z=logadd(logp,x);
        if constexpr(report) mean+=std::exp(x-z)*(m-mean);
        logp=z;
    }
};
struct CopyState {
    Mass mass;
    double best=neg;
    std::size_t start=0;
};
struct Hit {
    double score=neg;
    std::size_t pair=0,start=0,end=0;
};
struct TractChain {
    const double stay,enter,extend,leave;
    std::vector<CopyState> active;
    std::vector<Hit> trace;
    Mass background{0,0},total;
    double best_bg=0;
    Hit best;
    TractChain(std::size_t sites,std::size_t pairs,double length,bool report)
        :stay(-std::log(2.)/double(sites)),enter(std::log(-std::expm1(stay))),
         extend(std::log1p(-1/length)),leave(-std::log(length)),active(pairs),trace(report ? sites+1 : 0) {}

    template<bool report,class Ratio>
    void advance(std::size_t site,Ratio emission) {
        Mass next_bg{background.logp+stay,background.mean},next_total;
        next_bg.add<report>(total.logp+leave,total.mean);
        Hit next_best;
        for(std::size_t i=0;i<active.size();++i) {
            auto& state=active[i];
            const auto [gain,prior]=emission(i);
            const double open=enter+prior;
            state.mass.logp+=extend;
            state.mass.add<report>(background.logp+open,background.mean+1);
            state.mass.logp+=gain;
            next_total.add<report>(state.mass.logp,state.mass.mean);
            if constexpr(report) {
                state.best+=extend;
                if(state.best<best_bg+open) {state.best=best_bg+open;state.start=site;}
                state.best+=gain;
                if(state.best>next_best.score) next_best={state.best,i,state.start,site};
            }
        }
        // Backpointers are needed only on exits. Within a tract the
        // predecessor is either its own pair or the background at start.
        if constexpr(report) {
            best_bg+=stay;
            if(best.score+leave>best_bg) {
                trace[site+1]=best;
                best_bg=best.score+leave;
            }
            best=next_best;
        }
        background=next_bg;
        total=next_total;
    }
    std::vector<Hit> path() const {
        std::vector<Hit> hits;
        auto i=trace.size()-1;
        if(best.score>best_bg) {hits.push_back(best);i=best.start;}
        while(i) {
            if(trace[i].score==neg) --i;
            else {hits.push_back(trace[i]);i=trace[i].start;}
        }
        std::reverse(hits.begin(),hits.end());
        return hits;
    }
};

// Eligibility and the site dictionary are independent of branch lengths.
// Recompute all numeric messages on each trial, including midpoint kernels.
struct Recurrent {
    Ancestral paths;
    const Tree& species;
    const Alignment& alignment;
    const Substitution& subst;
    const std::map<std::string,std::string>& mapping;
    double mean_length,distance;
    bool expanded;
    std::optional<Columns> columns;
    double operator()(double log_sequence,Json* profile=nullptr);
};

Recurrent make_recurrent(const Tree& tree,const Tree& species,const Alignment& alignment,
                         const Substitution& subst,const std::map<std::string,std::string>& mapping,
                         double mean_length,double distance,const ConversionAncestry* ancestry) {
    if(alignment.datatype!=Datatype::dna || subst.states!=4) unsupported("Conversion requires DNA");
    if(!(alignment.sites && mean_length>1 && std::isfinite(mean_length) && distance>0 && std::isfinite(distance)))
        invalid("Recurrent conversion requires sites, a mean length above one and a positive distance");
    return {Ancestral(tree,species,mapping,ancestry),species,alignment,subst,mapping,mean_length,distance,ancestry!=nullptr,{}};
}

double Recurrent::operator()(double log_sequence,Json* profile) {
    const auto& tree=paths.gene.tree;
    std::vector<Tip> tips;
    std::map<std::string,std::vector<std::size_t>> groups;
    for(const auto& [name,bases]:alignment.masks) {
        groups[mapping.at(name)].push_back(tips.size());
        tips.push_back({&name,&bases,{}});
    }
    std::vector<std::pair<std::size_t,std::size_t>> pairs;
    for(const auto& [name,g]:groups) for(auto r:g) for(auto d:g) if(d!=r) pairs.emplace_back(d,r);
    const auto nt=pairs.size(),na=paths.pairs.size();
    if(!nt && !na) {
        if(profile) *profile=Json::Object{{"status",std::string("no_eligible_pair")}};
        return 0;
    }
    // Split start mass equally across available classes, then ordered pairs.
    const auto share=nt && na ? .5 : 1.;
    const double terminal=nt ? std::log(share/double(nt)) : neg;
    const double internal=na ? std::log(share/double(na)) : neg;
    Kernel kernel{};
    if(nt) {
        const auto t=subst.transition(distance);
        for(unsigned i=0;i<4;++i) for(unsigned j=0;j<4;++j) {
            if(!(t[4*i+j]>0)) throw Error(ExitCode::numerical,"Degenerate conversion substitution kernel");
            kernel[1u<<i][1u<<j]=std::log(t[4*i+j]);
        }
    }
    TractChain chain(alignment.sites,nt+na,mean_length,profile!=nullptr);
    // Bound both the emission table and the temporary column dictionary.
    const auto block=std::clamp<std::size_t>((8*1024*1024)/(tips.size()+na),1,65536);
    long double replay=0;
    for(std::size_t offset=0;offset<alignment.sites;offset+=block) {
        const auto n=std::min(block,alignment.sites-offset);
        if(!columns || alignment.sites>block) columns.emplace(tips,offset,n);
        const auto count=columns->representative.size();
        for(const auto& [name,g]:groups) if(g.size()>1)
            for(auto r:g) tips[r].leave_out.assign(count,neg);
        for(auto& p:paths.pairs) p.log_sites.assign(count,neg);
        auto full=conditionals(tree,subst,count,tips,na ? &paths : nullptr,distance,0,columns->representative);
        for(std::size_t pos=0;pos<n;++pos) {
            const auto i=columns->pattern[pos];
            replay+=full[i];
            const auto s=pos+offset;
            const auto emission=[&](std::size_t j)->std::pair<double,double> {
                if(j>=nt) return {paths.pairs[j-nt].log_sites[i]-full[i],internal};
                const auto [d,r]=pairs[j];
                const auto a=(*tips[d].bases)[s],b=(*tips[r].bases)[s];
                return {callable(a,b) ? kernel[a][b]+tips[r].leave_out[i]-full[i] : 0.,terminal};
            };
            if(profile) chain.advance<true>(s,emission);
            else chain.advance<false>(s,emission);
        }
    }
    check_background(replay,log_sequence);
    auto z=chain.background;
    if(profile) z.add<true>(chain.total.logp,chain.total.mean);
    else z.add<false>(chain.total.logp,0);
    if(!std::isfinite(z.logp) || !std::isfinite(z.mean))
        throw Error(ExitCode::numerical,"Invalid recurrent conversion evidence");
    if(!profile) return z.logp;
    Json::Array hits;
    for(const auto& h:chain.path()) {
        Json::Object hit{{"start",double(h.start+1)},{"end",double(h.end+1)}};
        if(h.pair<nt) {
            const auto [d,r]=pairs[h.pair];
            hit["scope"]=std::string("terminal");
            hit["donor"]=Json::Array{*tips[d].name};
            hit["recipient"]=Json::Array{*tips[r].name};
            hit["species_clade"]=Json::Array{mapping.at(*tips[d].name)};
        } else {
            const auto& p=paths.pairs[h.pair-nt];
            hit["scope"]=std::string("ancestral");
            hit["donor"]=descendants(tree,p.d);
            hit["recipient"]=descendants(tree,p.r);
            hit["species_clade"]=descendants(species,p.species);
        }
        hits.emplace_back(std::move(hit));
    }
    *profile=Json::Object{{"status",std::string("ok")},{"terminal_pairs",double(nt)},{"ancestral_pairs",double(na)},
        {"ancestry",std::string(expanded?"expanded":"lca")},{"added_pairs",double(paths.added)},
        {"start_probability",std::exp(chain.enter)},{"mean_length",mean_length},{"distance",distance},
        {"probability_no_c",std::min(1.,.5*std::exp(-z.logp))},{"mean_tracts",z.mean},
        {"log_likelihood_ratio",z.logp},{"map_tracts",std::move(hits)}};
    return z.logp;
}
} // namespace

Json recurrent_conversion_profile(const Tree& tree,const Tree& species,const Alignment& alignment,
                        const Substitution& subst,const std::map<std::string,std::string>& mapping,
                        double log_sequence,double mean_length,double distance,const ConversionAncestry* ancestry) {
    auto plan=make_recurrent(tree,species,alignment,subst,mapping,mean_length,distance,ancestry);
    Json result;
    plan(log_sequence,&result);
    return result;
}
std::function<double(double)> recurrent_branch_scorer(const Tree& tree,const Tree& species,
                        const Alignment& alignment,const Substitution& subst,
                        const std::map<std::string,std::string>& mapping,
                        double mean_length,double distance,const ConversionAncestry* ancestry) {
    return make_recurrent(tree,species,alignment,subst,mapping,mean_length,distance,ancestry);
}
// Linear-domain interval sums for search. The log recurrence handles
// very strong pairs if a double-precision accumulator overflows.
// The selected tree is independently rescored by the reporting path.
double terminal_log_ratio(const Tree& tree,const Alignment& alignment,const Substitution& subst,
                          const std::map<std::string,std::string>& mapping,
                          double log_sequence,double mean_length,double distance) {
    std::map<std::string,std::vector<std::size_t>> groups;
    std::vector<Tip> tips;
    for(const auto& [name,bases]:alignment.masks) {
        groups[mapping.at(name)].push_back(tips.size());
        tips.push_back({&name,&bases,{}});
    }
    std::size_t pairs=0;
    for(const auto& [species,g]:groups) pairs+=g.size()*(g.size()-1);
    if(!pairs) return 0;
    const auto n=alignment.sites;
    for(auto& t:tips) t.leave_out.assign(n,neg);
    terminal_conditionals(tree,subst,n,tips,log_sequence);
    const double q=1-1/mean_length;
    const double log_q=std::log1p(-1/mean_length);
    const auto t=subst.transition(distance);
    Kernel log_kernel{};
    for(unsigned i=0;i<4;++i) for(unsigned j=0;j<4;++j) {
        if(!(t[4*i+j]>0)) throw Error(ExitCode::numerical,"Degenerate conversion substitution kernel");
        log_kernel[1u<<i][1u<<j]=std::log(t[4*i+j]);
    }
    Intervals prior;
    for(std::size_t i=0;i<n;++i) prior.add(i,0.,log_q);
    double mass=neg;
    std::vector<std::array<double,16>> ratio(n);
    constexpr std::size_t width=8;
    for(const auto& [species,g]:groups) if(g.size()>1) {
        // Pack donors across independent forward recurrences. Avoid a
        // vectorized reduction over sites, which would change interval order.
        using Masks=std::array<unsigned char,width>;
        const auto batches=(g.size()+width-1)/width;
        std::vector<Masks> columns(batches*n);
        for(std::size_t j=0;j<g.size();++j) {
            const auto& bases=*tips[g[j]].bases;
            for(std::size_t i=0;i<n;++i) columns[(j/width)*n+i][j%width]=static_cast<unsigned char>(bases[i]);
        }
        for(auto r:g) {
            for(std::size_t i=0;i<n;++i) {
                const auto base=(*tips[r].bases)[i];
                ratio[i].fill(1.);
                if(std::has_single_bit(base)) for(unsigned j=0;j<4;++j)
                    ratio[i][1u<<j]=std::exp(log_kernel[1u<<j][base]+tips[r].leave_out[i]);
            }
            for(std::size_t b=0;b<batches;++b) {
                std::array<double,width> ending{},total{};
                for(std::size_t i=0;i<n;++i) {
                    const auto& donor=columns[b*n+i];
                    for(std::size_t j=0;j<width;++j) {
                        ending[j]=(1+q*ending[j])*ratio[i][donor[j]];
                        total[j]+=ending[j];
                    }
                }
                for(std::size_t j=0;j<width && b*width+j<g.size();++j) {
                    const auto d=g[b*width+j];
                    if(d==r) continue;
                    const auto log_total=std::isfinite(total[j]) && total[j]>0 ? std::log(total[j]) :
                        scan(tips[d],tips[r],log_kernel,log_q).total;
                    mass=logadd(mass,log_total);
                }
            }
        }
    }
    return mass-prior.total-std::log(double(pairs));
}
} // namespace aioi::detail
