#pragma once

#include "aioi/likelihood.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <array>
#include <cfenv>
#include <cmath>
#include <cstdint>
#include <exception>
#include <limits>
#include <map>
#include <numbers>
#include <set>
#include <thread>

// Fixed-source experiment. See docs/validation/clade_seq-20261223.md for
// the orientation, mixture, rounding and underflow arguments.
namespace aioi::detail {
class CladeSeqBound {
    using Byte = std::uint8_t;
    static constexpr double inf = std::numeric_limits<double>::infinity();
    static constexpr double eps = std::numeric_limits<double>::epsilon();
    static constexpr double rho = 1.e-26;
    struct Gap { Byte state, amount; };
    struct Interval { std::size_t first, last; };
    const Tree& tree;
    const Patterns& patterns;
    const Substitution& model;
    std::vector<Interval> span;
    std::vector<NodeId> order;
    // Store a whole-clade envelope for small intervals, a stem row for
    // larger ones. A query covers the requested interval exactly once.
    bool aggregate(NodeId v) const { return span[v].last-span[v].first<15; }
    std::vector<double> ceiling;
    std::vector<Gap> gaps;
    std::vector<Byte> miss,zero;
    std::vector<double> saving;
    std::size_t sites = 0;
    double guard = 0.;

    static bool supported_fp() {
#if defined(__FAST_MATH__) || (defined(__FINITE_MATH_ONLY__) && __FINITE_MATH_ONLY__)
        return false;
#else
        volatile double tiny=std::numeric_limits<double>::min();
        return std::numeric_limits<double>::is_iec559 && std::fegetround()==FE_TONEAREST && tiny*.5>0.;
#endif
    }
    static double level(unsigned i) {
        return 1.-(256-i)*(256-i)/65536.;
    }
    // More resolution near one, where a small loss of mass matters most.
    static Byte encode(double x) {
        if(!(x>0.) || x>1.) return 0;
        auto i = std::min(255u,static_cast<unsigned>(256.*(1.-std::sqrt(1.-x))));
        if(level(i)>x) --i;
        return static_cast<Byte>(i);
    }
    bool contains(NodeId v,NodeId x) const {
        return span[v].first<=span[x].last && span[x].last<=span[v].last;
    }
    bool valid_cut(NodeId u) const {
        return u<span.size() && u!=tree.root && tree.nodes[u].parent!=tree.root;
    }
    bool valid_group(NodeId u,NodeId v) const {
        if(!valid_cut(u) || v>=span.size() || v==tree.root || contains(v,u) || contains(u,v))
            return false;
        if(!zero.empty() && tree.nodes[u].length==0. && zero[v]) return false;
        const auto p=*tree.nodes[u].parent;
        const auto& c=tree.nodes[p].children;
        const auto sibling=c[c[0]==u];
        // In particular, v's parent and its incoming edge must be unchanged.
        return v!=sibling && tree.nodes[v].parent!=sibling &&
               tree.nodes[v].parent!=tree.nodes[p].parent;
    }

    template<unsigned S> struct Builder {
        CladeSeqBound& bound;
        const Tree& tree = bound.tree;
        const Substitution& model = bound.model;
        using Vector = std::array<double,S>;
        using Matrix = std::array<Vector,S>;
        using Kernel = std::array<Matrix,4>;
        struct Edge { Kernel full,half; };
        struct Row {
            // u includes a small positive admixture on every projection.
            // x counts the outermost admixtures seen from this row.
            std::array<Vector,4> u,x;
            int exponent;
        };
        explicit Builder(CladeSeqBound& owner):bound(owner) {}
        std::vector<NodeId>& order=bound.order;
        std::vector<std::size_t> taxon,edge;
        std::vector<Edge> bank;
        double matrix_pad=0.;
        struct Unsafe {};
        static void require(bool ok) { if(!ok) throw Unsafe{}; }
        double length(NodeId v) const { return tree.nodes[v].length.value_or(.1); }

        Kernel kernel(double d) const {
            Kernel a;
            for(unsigned k=0;k<4;++k) {
                const double t=d*model.rates[k];
                require(std::isfinite(t) && (d==0. || model.rates[k]==0. || t>=1.e-15));
                const auto m=model.transition(t);
                for(unsigned i=0;i<S;++i) {
                    double sum=0.;
                    for(unsigned j=0;j<S;++j) {
                        const double z=m[i*S+j];
                        require(std::isfinite(z) && (z>=1.e-24 || (t==0. && i!=j && z==0.)));
                        sum+=a[k][i][j]=z;
                    }
                    require(std::abs(sum-1.)<1.e-6);
                }
            }
            return a;
        }
        // Check the actual stored entries, including both orientations of
        // the fused edge. A structural zero only bounds another exact zero.
        static void compare(double a,double b,double& factor) {
            if(b==0.) require(a==0.);
            else factor=std::max(factor,a/b);
        }
        static void compose(const Kernel& a,const Kernel& b,const Kernel& direct,
                            bool split,double& factor) {
            for(unsigned k=0;k<4;++k) for(unsigned i=0;i<S;++i) {
                Vector row{};
                for(unsigned r=0;r<S;++r)
                    for(unsigned j=0;j<S;++j) row[j]+=a[k][i][r]*b[k][r][j];
                for(unsigned j=0;j<S;++j) {
                    const double d=direct[k][i][j];
                    compare(split?row[j]:d,split?d:row[j],factor);
                }
            }
        }
        // Only two zero edges can merge pinned components. Check source
        // feasibility and flag such joins if the zero tips can disagree.
        void check_zero() {
            std::vector<NodeId> component(order.size(),tree.root),tips;
            for(auto it=order.rbegin();it!=order.rend();++it) {
                const auto v=*it;
                if(v==tree.root) continue;
                component[v]=length(v)>0. ? v : component[*tree.nodes[v].parent];
                if(length(v)==0. && tree.nodes[v].leaf()) tips.push_back(v);
            }
            if(tips.size()<2) return;
            std::vector<std::uint64_t> allowed(order.size());
            bool conflict=false;
            for(const auto& pattern:bound.patterns.masks) {
                auto common=(1ull<<S)-1;
                for(auto v:tips) allowed[component[v]]=common;
                for(auto v:tips) {
                    common&=pattern[taxon[v]];
                    allowed[component[v]]&=pattern[taxon[v]];
                    require(allowed[component[v]]!=0);
                }
                conflict|=common==0;
            }
            if(conflict) {
                bound.zero.resize(order.size());
                for(auto v:order) {
                    bound.zero[v]=length(v)==0.;
                    for(auto c:tree.nodes[v].children) bound.zero[v]|=bound.zero[c];
                }
            }
        }

        void prepare() {
            const auto n=tree.nodes.size();
            order=postorder(tree);
            require(!tree.unrooted && order.size()==n && order.back()==tree.root);
            taxon.resize(n);
            edge.resize(n);
            bound.span.resize(n);
            std::vector<bool> seen(bound.patterns.taxa.size());
            std::map<double,std::size_t> lengths;
            const auto& pi=model.frequencies;
            double reversal=1.,split=1.,fuse=1.;
            for(std::size_t i=0;i<n;++i) {
                const auto v=order[i];
                const auto& node=tree.nodes[v];
                auto& interval=bound.span[v];
                interval={i,i};
                if(node.leaf()) {
                    const auto& names=bound.patterns.taxa;
                    const auto it=std::lower_bound(names.begin(),names.end(),node.label);
                    require(it!=names.end() && *it==node.label);
                    taxon[v]=static_cast<std::size_t>(it-names.begin());
                    require(!seen[taxon[v]]);
                    seen[taxon[v]]=true;
                } else {
                    require(node.children.size()==2);
                    for(auto c:node.children) require(tree.nodes[c].parent==v);
                    interval.first=bound.span[node.children[0]].first;
                }
                if(v==tree.root) continue;
                const double d=length(v);
                require(d>=0. && std::isfinite(d));
                edge[v]=lengths.emplace(d,lengths.size()).first->second;
            }
            require(std::ranges::all_of(seen,[](bool a){return a;}));
            check_zero();
            bank.resize(lengths.size());
            for(auto [d,id]:lengths) {
                auto& a=bank[id];
                a={kernel(d),kernel(d*.5)};
                for(const auto* table:{&a.full,&a.half}) for(const auto& m:*table)
                    for(unsigned i=0;i<S;++i) for(unsigned j=0;j<S;++j)
                        compare(pi[i]*m[i][j],pi[j]*m[j][i],reversal);
                compose(a.half,a.half,a.full,true,split);
            }
            std::set<std::pair<std::size_t,std::size_t>> pairs;
            std::vector<unsigned> depth(n);
            unsigned height=0;
            for(auto it=order.rbegin();it!=order.rend();++it) {
                const auto v=*it;
                if(v==tree.root) continue;
                const auto p=*tree.nodes[v].parent;
                height=std::max(height,depth[v]=depth[p]+1);
                if(p==tree.root || !pairs.insert(std::minmax(edge[v],edge[p])).second) continue;
                const auto fused=kernel(length(v)+length(p));
                compose(bank[edge[v]].full,bank[edge[p]].full,fused,false,fuse);
                compose(bank[edge[p]].full,bank[edge[v]].full,fused,false,fuse);
            }
            const double pad=128.*S*eps;
            matrix_pad=(2.*height+1.)*(std::log(reversal)+pad)+std::log(split)+std::log(fuse)+2.*pad;
            require(matrix_pad>=0. && matrix_pad<.01);
        }

        // Normalize products exactly by a shared binary power.
        static void normalize(Row& a) {
            double peak=0.;
            for(const auto& r:a.u) for(double x:r) peak=std::max(peak,x);
            require(peak>=1.e-100 && peak<16.);
            int e;
            std::frexp(peak,&e);
            const double factor=std::ldexp(1.,-e);
            a.exponent+=e;
            for(unsigned k=0;k<4;++k) for(unsigned j=0;j<S;++j) {
                a.u[k][j]*=factor;
                a.x[k][j]*=factor;
            }
        }
        static Row product(const Row& a,const Row& b) {
            Row r;
            r.exponent=a.exponent+b.exponent;
            for(unsigned k=0;k<4;++k) for(unsigned j=0;j<S;++j) {
                r.u[k][j]=a.u[k][j]*b.u[k][j];
                r.x[k][j]=a.x[k][j]*b.u[k][j]+a.u[k][j]*b.x[k][j];
            }
            normalize(r);
            return r;
        }
        Row inside(NodeId v,std::size_t site,const std::vector<Row>& full) const {
            const auto& c=tree.nodes[v].children;
            if(!c.empty()) return product(full[c[0]],full[c[1]]);
            auto mask=bound.patterns.masks[site][taxon[v]];
            require(mask && mask<(1ull<<S));
            Row r{};
            for(unsigned k=0;k<4;++k) for(unsigned j=0;j<S;++j)
                r.u[k][j]=static_cast<double>((mask>>j)&1);
            return r;
        }
        Row project(NodeId v,const Row& a) const {
            const auto& kernel=bank[edge[v]].full;
            double mean=0.;
            for(unsigned k=0;k<4;++k) for(unsigned j=0;j<S;++j)
                mean+=model.weights[k]*model.frequencies[j]*a.u[k][j];
            Row r;
            r.exponent=a.exponent;
            for(unsigned k=0;k<4;++k) for(unsigned i=0;i<S;++i) {
                double u=rho*mean,x=u;
                for(unsigned j=0;j<S;++j) {
                    u+=kernel[k][i][j]*a.u[k][j];
                    x+=kernel[k][i][j]*a.x[k][j];
                }
                r.u[k][i]=u;
                r.x[k][i]=x;
            }
            return r;
        }

        // Bound one midpoint state at a time given any grandparent
        // state. Upper messages in the numerator, lower unmixed messages
        // in the denominator. Unknown outside data can only mix the rows.
        void envelope(NodeId v,unsigned k,const Row& a,const std::vector<Row>& full,
                      const std::vector<Byte>& local,Byte* output) const {
            const auto p=*tree.nodes[v].parent;
            const auto& children=tree.nodes[p].children;
            const auto& side=full[children[children[0]==v]];
            const auto& top=full[p];
            const auto& h=bank[edge[v]].half[k];
            const auto& m=bank[edge[p]].full[k];
            const double scale=std::ldexp(1.,a.exponent+side.exponent-top.exponent);
            Vector worst{};
            for(unsigned i=0;i<S;++i) {
                const double u=top.u[k][i],x=top.x[k][i];
                const double low=u-x-bound.guard*(u+x);
                if(!(low>1.e-100)) { std::fill_n(output,S,Byte{}); return; }
                Vector row{};
                for(unsigned b=0;b<S;++b) {
                    const double w=m[i][b]*side.u[k][b];
                    for(unsigned s=0;s<S;++s) row[s]+=w*h[b][s];
                }
                const double inverse=scale/low;
                for(unsigned s=0;s<S;++s) worst[s]=std::max(worst[s],row[s]*inverse);
            }
            const auto& c=tree.nodes[v].children;
            for(unsigned s=0;s<S;++s) {
                double half=0.;
                for(unsigned b=0;b<S;++b) half+=h[s][b]*a.u[k][b];
                auto code=encode(1.-worst[s]*half-bound.guard);
                if(!c.empty() && bound.aggregate(v))
                    code=std::min({code,local[c[0]*S+s],local[c[1]*S+s]});
                output[s]=code;
            }
        }

        // Root the residual tree at the old parent. Keep its two edges
        // here. The matrix comparison covers the production fused edge.
        double cut_site(const Row& above,const Row& side,const Row& stem,unsigned focus,
                        Gap& gap) const {
            double total=0.,extra=0.,best=0.,loss=0.;
            unsigned state=0;
            for(unsigned k=0;k<4;++k) {
                double mass=0.,marked=0.,peak=0.,second=0.;
                for(unsigned j=0;j<S;++j) {
                    const double pi=model.frequencies[j];
                    mass+=pi*above.u[k][j]*side.u[k][j];
                    marked+=pi*(above.x[k][j]*side.u[k][j]+above.u[k][j]*side.x[k][j]);
                    const double value=stem.u[k][j];
                    if(value>peak) {
                        second=peak;
                        peak=value;
                        if(k==focus) state=j;
                    } else second=std::max(second,value);
                }
                mass*=model.weights[k];
                total+=mass*peak;
                extra+=model.weights[k]*marked;
                best=std::max(best,peak);
                if(k==focus) loss=mass*(peak-second);
            }
            // Give every path with an admixture the global stem maximum.
            // This double counts some mass but needs no tiny subtraction.
            total+=extra*best;
            require(total>1.e-150 && total<1.e8);
            gap={static_cast<Byte>(state),encode(loss/total-bound.guard)};
            const double scale=std::numbers::ln2*(above.exponent+side.exponent+stem.exponent);
            return std::log(total)+scale;
        }

        void run(std::size_t first,std::size_t last,std::vector<double>& sum) const {
            require(supported_fp());
            const auto n=order.size();
            std::vector<Row> full(n),outside(n);
            std::vector<Byte> local(n*S);
            for(auto& row:outside[tree.root].u) row.fill(1.);
            for(auto site=first;site<last;++site) {
                for(auto v:order) if(v!=tree.root)
                    full[v]=project(v,inside(v,site,full));
                const auto root=inside(tree.root,site,full);
                double largest=0.;
                unsigned focus=0;
                for(unsigned k=0;k<4;++k) {
                    double weight=0.;
                    for(unsigned j=0;j<S;++j) weight+=model.frequencies[j]*root.u[k][j];
                    weight*=model.weights[k];
                    if(weight>largest) {largest=weight;focus=k;}
                }
                // One downward pass supplies all cut contexts on the source.
                for(auto it=order.rbegin();it!=order.rend();++it) {
                    const auto p=*it;
                    const auto& c=tree.nodes[p].children;
                    if(c.empty()) continue;
                    for(unsigned i=0;i<2;++i) {
                        const auto u=c[i];
                        const auto& side=full[c[1-i]];
                        if(p!=tree.root) {
                            auto& gap=bound.gaps[u*bound.sites+site];
                            const double logp=cut_site(outside[p],side,full[u],focus,gap);
                            const double pad=matrix_pad+bound.guard+
                                64.*eps*(static_cast<double>(bound.sites)+8.)*(std::abs(logp)+4.);
                            sum[u]+=bound.patterns.weights[site]*(logp+pad);
                        }
                        if(!tree.nodes[u].leaf())
                            outside[u]=project(u,product(outside[p],side));
                    }
                }
                for(auto v:order) if(v!=tree.root && tree.nodes[v].parent!=tree.root) {
                    auto* row=local.data()+v*S;
                    envelope(v,focus,inside(v,site,full),full,local,row);
                    std::copy_n(row,S,bound.miss.data()+(v*bound.sites+site)*S);
                }
            }
        }

        bool build(unsigned workers) {
            const auto n=tree.nodes.size();
            try { prepare(); }
            catch(const Unsafe&) { return false; }
            catch(const Error& e) {
                if(e.code()==ExitCode::numerical || e.code()==ExitCode::input) return false;
                throw;
            }
            const auto count=std::min<std::size_t>({std::max(1u,workers),8,bound.sites});
            std::vector<std::vector<double>> sums(count,std::vector<double>(n));
            std::vector<std::exception_ptr> errors(count);
            const auto task=[&](std::size_t i) {
                try {run(bound.sites*i/count,bound.sites*(i+1)/count,sums[i]);}
                catch(...) { errors[i]=std::current_exception(); }
            };
            {
                std::vector<std::jthread> pool;
                for(std::size_t i=1;i<count;++i) pool.emplace_back(task,i);
                task(0);
            }
            for(auto error:errors) if(error) {
                try {std::rethrow_exception(error);} catch(const Unsafe&) {return false;}
            }
            bound.ceiling.assign(n,0.);
            for(const auto& sum:sums)
                for(auto v:order) bound.ceiling[v]+=sum[v];
            return true;
        }
    };

public:
    // Immutable after construction. The caller owns the fixed source data.
    CladeSeqBound(const Tree& gene,const Patterns& p,const Substitution& s,unsigned workers)
        : tree(gene),patterns(p),model(s),sites(p.masks.size()) {
        const auto n=gene.nodes.size(),states=s.states;
        if(!supported_fp() || n<5 || n>32767 || gene.root>=n || sites==0 ||
           (states!=4 && states!=20) || !s.free_rate || s.rates.size()!=4 ||
           s.weights.size()!=4 || s.frequencies.size()!=states || s.q.size()!=states*states ||
           s.eigenvectors.size()!=states*states || s.eigenvalues.size()!=states ||
           p.weights.size()!=sites || !std::is_sorted(p.taxa.begin(),p.taxa.end()) ||
           sites>(768ull<<20)/n/(states+sizeof(Gap))) return;
        const auto normalized=[](const auto& row) {
            double sum=0.;
            for(double x:row) sum+=x;
            return std::abs(sum-1.)<1.e-6;
        };
        if(!normalized(s.frequencies) || !normalized(s.weights) ||
           *std::max_element(s.rates.begin(),s.rates.end())<=0.) return;
        for(unsigned k=0;k<4;++k) {
            if(!(s.rates[k]>=0. && std::isfinite(s.rates[k]) && s.weights[k]>0. && s.weights[k]<=1.)) return;
            for(double pi:s.frequencies)
                if(!(pi>0. && pi<=1. && pi*s.weights[k]>=1.e-5)) return;
        }
        for(std::size_t i=0;i<sites;++i)
            if(p.masks[i].size()!=p.taxa.size() || !(p.weights[i]>=1.e-12 && p.weights[i]<=1.e9)) return;
        guard=128.*static_cast<double>((states+8)*(n+1))*eps;
        miss.resize(n*sites*states);
        gaps.resize(n*sites);
        if(!(states==4 ? Builder<4>{*this}.build(workers) : Builder<20>{*this}.build(workers)))
            return;
        saving.resize(256*256);
        for(unsigned i=0;i<256;++i) for(unsigned j=0;j<256;++j)
            saving[256*i+j]=std::max(0.,-std::log1p(-level(i)*level(j))-64.*eps);
    }

    double cut_upper(NodeId cut) const {
        if(ceiling.empty() || !supported_fp() || !valid_cut(cut)) return inf;
        return std::isfinite(ceiling[cut]) ? ceiling[cut] : inf;
    }

    double upper(NodeId cut,NodeId v) const {
        const double base=cut_upper(cut);
        if(!std::isfinite(base) || !valid_group(cut,v)) return inf;
        const auto* gap=gaps.data()+cut*sites;
        double loss=inf;
        for(auto end=span[v].last+1;end>span[v].first;) {
            const auto id=order[--end];
            const auto* mass=miss.data()+id*sites*model.states;
            double sum=0.;
            for(std::size_t i=0;i<sites;++i,mass+=model.states) {
                sum+=patterns.weights[i]*saving[256u*gap[i].amount+mass[gap[i].state]];
                if(sum>=loss) break;
            }
            loss=std::min(loss,sum);
            if(aggregate(id)) end=span[id].first;
        }
        const double result=base-loss*(1.-8.*eps*static_cast<double>(sites+1));
        return std::isfinite(result) ? result : inf;
    }
};
}
