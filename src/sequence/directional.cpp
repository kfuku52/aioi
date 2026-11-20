#include "aioi/detail/directional.hpp"
#include "aioi/detail/nq_pfam.hpp"
#include "aioi/optimize.hpp"
#include "aioi/search.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <limits>
#include <numeric>

namespace aioi::detail {
namespace {
template<size_t N> using Row=std::array<double,N>;
template<size_t N> using Matrix=std::array<Row<N>,N>;

template<size_t N> struct Generator {Matrix<N> q{};Row<N> pi{};};
template<size_t N> Generator<N> normalize(Matrix<N> q) {
    Matrix<N> system{};Row<N> rhs{};
    for(size_t i=0;i<N;++i) {
        q[i][i]=0;q[i][i]=-std::accumulate(q[i].begin(),q[i].end(),0.);
        for(size_t j=0;j<N-1;++j) system[j][i]=q[i][j];
        system[N-1][i]=1;
    }
    rhs.back()=1;
    for(size_t k=0;k<N;++k) {
        size_t pivot=k;
        for(size_t i=k+1;i<N;++i) if(std::abs(system[i][k])>std::abs(system[pivot][k])) pivot=i;
        if(system[pivot][k]==0) throw Error(ExitCode::numerical,"Singular stationary equations");
        std::swap(system[k],system[pivot]);std::swap(rhs[k],rhs[pivot]);
        for(size_t i=k+1;i<N;++i) {
            const double r=system[i][k]/system[k][k];
            for(size_t j=k+1;j<N;++j) system[i][j]-=r*system[k][j];
            rhs[i]-=r*rhs[k];
        }
    }
    for(size_t i=N;i-->0;) {
        for(size_t j=i+1;j<N;++j) rhs[i]-=system[i][j]*rhs[j];
        rhs[i]/=system[i][i];
        if(!(rhs[i]>0)) throw Error(ExitCode::numerical,"Invalid stationary frequency");
    }
    double mean=0;for(size_t i=0;i<N;++i) mean-=rhs[i]*q[i][i];
    for(auto& row:q) for(double& x:row) x/=mean;
    return {q,rhs};
}
Generator<4> unrest_generator(const std::vector<double>& log_rates) {
    Matrix<4> q{};size_t k=0;
    for(size_t i=0;i<4;++i) for(size_t j=0;j<4;++j) if(i!=j) {
        q[i][j]=k==11?1.:std::exp(log_rates[k]);++k;
    }
    return normalize(q);
}
template<size_t N> Matrix<N> multiply(const Matrix<N>& a,const Matrix<N>& b) {
    Matrix<N> c{};
    for(size_t i=0;i<N;++i) for(size_t k=0;k<N;++k)
        for(size_t j=0;j<N;++j) c[i][j]+=a[i][k]*b[k][j];
    return c;
}
// Uniformization on a small interval, then repeated squaring. Stochastic
// matrices keep the series nonnegative, including on very short edges.
template<size_t N> Matrix<N> transition(const Matrix<N>& q,double length) {
    double lambda=0;for(size_t i=0;i<N;++i) lambda=std::max(lambda,-q[i][i]);
    double x=lambda*length;
    if(!std::isfinite(x)) throw Error(ExitCode::numerical,"Nonfinite directional branch distance");
    int squares=0;while(x>.5) {x*=.5;++squares;}
    Matrix<N> jump{},power{},out{};
    double w=std::exp(-x);
    for(size_t i=0;i<N;++i) {
        for(size_t j=0;j<N;++j) jump[i][j]=q[i][j]/lambda;
        jump[i][i]+=1;power[i][i]=1;out[i][i]=w;
    }
    for(unsigned k=1;k<=18 && x>0;++k) {
        power=multiply(power,jump);w*=x/k;
        for(size_t i=0;i<N;++i) for(size_t j=0;j<N;++j) out[i][j]+=w*power[i][j];
        if(w<1e-18 && k>=N-1) break;
    }
    for(int k=0;k<squares;++k) {
        out=multiply(out,out);
        for(auto& row:out) {
            double sum=std::accumulate(row.begin(),row.end(),0.);
            for(double& v:row) v/=sum;
        }
    }
    return out;
}

template<size_t N> struct NodePatterns {
    std::array<NodeId,2> children{};
    bool tip=false;
    size_t length=0;
    std::vector<std::pair<size_t,size_t>> children_patterns;
    std::vector<Row<N>> inside,message,adjoint;
    std::vector<int> shifts;
    std::vector<double> factors;
};

// Each distinct pair of descendant observations needs one pruning calculation.
// Reverse differentiation sums the adjoints of repeated subtree patterns.
template<size_t N> class RootPruning {
public:
    RootPruning(const Tree& tree,const Patterns& p):order(postorder(tree)),nodes(tree.nodes.size()),root(tree.root) {
        std::vector<std::vector<size_t>> index(nodes.size());
        for(auto id:order) {
            auto& node=nodes[id];const auto& t=tree.nodes[id];
            if(id!=root) {
                const double length=t.length.value_or(.1);
                auto it=std::find(lengths.begin(),lengths.end(),length);
                node.length=static_cast<size_t>(it-lengths.begin());
                if(it==lengths.end()) lengths.push_back(length);
            }
            node.tip=t.leaf();
            std::map<uint64_t,size_t> masks;
            std::map<std::pair<size_t,size_t>,size_t> pairs;
            size_t taxon=0;
            if(node.tip) taxon=std::find(p.taxa.begin(),p.taxa.end(),t.label)-p.taxa.begin();
            else {
                if(t.children.size()!=2) invalid("Directional likelihood requires a binary tree");
                node.children={t.children[0],t.children[1]};
            }
            for(size_t site=0;site<p.masks.size();++site) {
                size_t idx;
                if(node.tip) {
                    auto mask=p.masks[site].at(taxon);auto [it,inserted]=masks.emplace(mask,masks.size());
                    idx=it->second;
                    if(inserted) {
                        Row<N> values{};for(size_t j=0;j<N;++j) values[j]=(mask>>j)&1;
                        node.inside.push_back(values);
                    }
                } else {
                    auto pair=std::pair{index[node.children[0]][site],index[node.children[1]][site]};
                    auto [it,inserted]=pairs.emplace(pair,pairs.size());idx=it->second;
                    if(inserted) node.children_patterns.push_back(pair);
                }
                index[id].push_back(idx);
            }
            if(!node.tip) node.inside.resize(pairs.size());
            if(id!=root) node.message.resize(node.inside.size());
            node.shifts.resize(node.inside.size());
            node.adjoint.resize(node.inside.size());node.factors.resize(node.inside.size(),1);
        }
        weights.resize(nodes[root].inside.size());
        for(size_t s=0;s<p.weights.size();++s) weights[index[root][s]]+=p.weights[s];
    }
    struct Transitions {Row<N> pi;std::vector<Matrix<N>> edges;};
    Transitions transitions(const Generator<N>& model) const {
        Transitions result{model.pi,{}};
        result.edges.reserve(lengths.size());
        for(double t:lengths) result.edges.push_back(transition(model.q,t));
        return result;
    }
    double evaluate(const Transitions& model) {
        for(auto id:order) {
            auto& node=nodes[id];
            if(!node.tip) {
                auto& a=nodes[node.children[0]];auto& b=nodes[node.children[1]];
                for(size_t k=0;k<node.inside.size();++k) {
                    auto [i,j]=node.children_patterns[k];
                    auto& row=node.inside[k];
                    for(size_t h=0;h<N;++h) row[h]=a.message[i][h]*b.message[j][h];
                    double maximum=*std::max_element(row.begin(),row.end());
                    int shift=0;
                    node.factors[k]=1;
                    if(maximum>0 && maximum<1e-100) {
                        std::frexp(maximum,&shift);
                        // Finite even for a subnormal maximum.
                        shift=std::max(shift,-900);
                        node.factors[k]=std::ldexp(1.,-shift);
                        for(auto& v:row) v=std::ldexp(v,-shift);
                    }
                    node.shifts[k]=a.shifts[i]+b.shifts[j]+shift;
                }
            }
            if(id!=root) {
                const auto& matrix=model.edges[node.length];
                for(size_t k=0;k<node.inside.size();++k)
                    for(size_t i=0;i<N;++i) node.message[k][i]=std::inner_product(
                        matrix[i].begin(),matrix[i].end(),node.inside[k].begin(),0.);
            }
        }
        auto& top=nodes[root];double ll=0;
        for(size_t k=0;k<weights.size();++k) {
            double prob=std::inner_product(model.pi.begin(),model.pi.end(),top.inside[k].begin(),0.);
            if(!(prob>0)) return -std::numeric_limits<double>::infinity();
            ll+=weights[k]*(std::log(prob)+top.shifts[k]*std::log(2.));
        }
        return ll;
    }
    // The forward partials belong to the last evaluate() on this rooted tree.
    void differentiate(const Transitions& model,Transitions& sensitivity) {
        for(auto& node:nodes) std::fill(node.adjoint.begin(),node.adjoint.end(),Row<N>{});
        sensitivity.pi={};sensitivity.edges.assign(lengths.size(),{});
        auto& top=nodes[root];
        for(size_t k=0;k<weights.size();++k) {
            const double prob=std::inner_product(model.pi.begin(),model.pi.end(),top.inside[k].begin(),0.);
            for(size_t h=0;h<N;++h) {
                sensitivity.pi[h]+=weights[k]*top.inside[k][h]/prob;
                top.adjoint[k][h]=weights[k]*model.pi[h]/prob;
            }
        }
        for(auto it=order.rbegin();it!=order.rend();++it) {
            auto id=*it;auto& node=nodes[id];
            // Incoming adjoint is for the message to the parent. First pull it
            // through the edge transition, then through the child product.
            if(id!=root) for(size_t k=0;k<node.inside.size();++k) {
                Row<N> down{};
                for(size_t i=0;i<N;++i) for(size_t j=0;j<N;++j) {
                    sensitivity.edges[node.length][i][j]+=node.adjoint[k][i]*node.inside[k][j];
                    down[j]+=node.adjoint[k][i]*model.edges[node.length][i][j];
                }
                node.adjoint[k]=down;
            }
            if(node.tip) continue;
            auto& a=nodes[node.children[0]];auto& b=nodes[node.children[1]];
            for(size_t k=0;k<node.inside.size();++k) {
                auto [i,j]=node.children_patterns[k];
                for(size_t h=0;h<N;++h) {
                    double w=node.adjoint[k][h]*node.factors[k];
                    a.adjoint[i][h]+=w*b.message[j][h];b.adjoint[j][h]+=w*a.message[i][h];
                }
            }
        }
    }
    const std::vector<double>& distances() const {return lengths;}
private:
    std::vector<NodeId> order;std::vector<NodePatterns<N>> nodes;
    NodeId root;
    std::vector<double> lengths,weights;
};
}
namespace {
// Adjoint of the matrix exponential. Scaling both the matrix and its direction
// makes the off-diagonal block of the block-exponential a small Taylor series.
Matrix<4> pullback(const Matrix<4>& q,double length,const Matrix<4>& sensitivity) {
    double norm=0;
    for(size_t i=0;i<4;++i) norm=std::max(norm,-2*q[i][i]);
    double t=length;size_t squares=0;
    while(norm*t>.5) {t*=.5;++squares;}
    Matrix<4> a{},e{},p{},dp{},sum{},ds{};
    for(size_t i=0;i<4;++i) {
        p[i][i]=sum[i][i]=1;
        for(size_t j=0;j<4;++j) {a[i][j]=q[j][i]*t;e[i][j]=sensitivity[i][j]*t;}
    }
    for(size_t k=1;k<=15;++k) {
        auto da=multiply(dp,a),de=multiply(p,e);p=multiply(p,a);
        for(size_t i=0;i<4;++i) for(size_t j=0;j<4;++j) {
            dp[i][j]=(da[i][j]+de[i][j])/k;ds[i][j]+=dp[i][j];
            p[i][j]/=k;sum[i][j]+=p[i][j];
        }
    }
    for(size_t k=0;k<squares;++k) {
        auto left=multiply(sum,ds),right=multiply(ds,sum);
        for(size_t i=0;i<4;++i) for(size_t j=0;j<4;++j) ds[i][j]=left[i][j]+right[i][j];
        sum=multiply(sum,sum);
    }
    return ds;
}
double profile(RootPruning<4>& pruning,DirectionalFit& fit) {
    std::vector<double> start(11),lower(11,-9.21),upper(11,9.21);
    std::vector<double> last_rates;
    Generator<4> generator;
    RootPruning<4>::Transitions transitions, sensitivity;
    double last_ll=0;
    auto value=[&](const auto& x,double& ll) {
        if(x!=last_rates) {
            generator=unrest_generator(x);
            transitions=pruning.transitions(generator);
            last_ll=pruning.evaluate(transitions);
            last_rates=x;
            ++fit.evaluations;
        }
        ll=last_ll;
        return true;
    };
    std::vector<double> last_gradient_rates,last_gradient;
    double last_gradient_ll=0;
    auto gradient=[&](const auto& x,double& ll,std::vector<double>& grad) {
        if(x==last_gradient_rates) {
            ll=last_gradient_ll;
            grad=last_gradient;
            return true;
        }
        value(x,ll);
        if(!std::isfinite(ll)) return false;
        pruning.differentiate(transitions,sensitivity);
        Matrix<4> dq{};
        for(size_t k=0;k<sensitivity.edges.size();++k) {
            auto edge=pullback(generator.q,pruning.distances()[k],sensitivity.edges[k]);
            for(size_t i=0;i<4;++i) for(size_t j=0;j<4;++j) dq[i][j]+=edge[i][j];
        }
        // Only the four-state stationary solve and scale depend on these
        // perturbations. No tree traversal or exponential is differenced.
        grad.assign(11,0);auto z=x;
        for(size_t k=0;k<11;++k) {
            constexpr double h=1e-5;
            z[k]=x[k]+h;auto plus=unrest_generator(z);
            z[k]=x[k]-h;auto minus=unrest_generator(z);z[k]=x[k];
            for(size_t i=0;i<4;++i) {
                grad[k]+=sensitivity.pi[i]*(plus.pi[i]-minus.pi[i])/(2*h);
                for(size_t j=0;j<4;++j) grad[k]+=dq[i][j]*(plus.q[i][j]-minus.q[i][j])/(2*h);
            }
        }
        last_gradient_rates=x;
        last_gradient_ll=ll;
        last_gradient=grad;
        return true;
    };
    double initial;value(start,initial);
    if(!std::isfinite(initial)) return initial;
    auto best=maximize_quasi_newton(start,initial,lower,upper,value,80,gradient);
    double ll;std::vector<double> grad;
    if(!gradient(best.x,ll,grad)) throw Error(ExitCode::numerical,"UNREST fitted likelihood is not finite");
    for(size_t i=0;i<11;++i) {
        fit.relative_rates.push_back(std::exp(best.x[i]));
        if((best.x[i]<=lower[i] && grad[i]<0) || (best.x[i]>=upper[i] && grad[i]>0)) continue;
        fit.projected_gradient=std::max(fit.projected_gradient,std::abs(grad[i]));
    }
    fit.relative_rates.push_back(1);
    return ll;
}
}
EdgeLogLikelihoods directional_roots(const Tree& tree,const Patterns& patterns,bool unrest,DirectionalFits& fits) {
    EdgeLogLikelihoods out;RootCandidates candidates(tree);
    std::map<double,Matrix<20>> protein_transitions;
    while(candidates.next()) {
        const auto& t=candidates.tree();const auto& ends=t.nodes[t.root].children;
        std::pair<NodeId,NodeId> key{t.root,t.root};
        if(!ends.empty()) key=std::minmax(ends[0],ends[1]);
        if(unrest) {
            RootPruning<4> pruning(t,patterns);
            out[key]=profile(pruning,fits[key]);
        } else {
            static const auto model=[] {
                Matrix<20> q{};
                for(size_t i=0;i<20;++i) std::copy_n(nq_pfam.data()+i*20,20,q[i].begin());
                return normalize(q);
            }();
            RootPruning<20> pruning(t,patterns);
            RootPruning<20>::Transitions transitions{model.pi,{}};
            for(double t:pruning.distances()) {
                auto [it,inserted]=protein_transitions.try_emplace(t);
                if(inserted) it->second=transition(model.q,t);
                transitions.edges.push_back(it->second);
            }
            out[key]=pruning.evaluate(transitions);
        }
    }
    return out;
}
}
