#include "aioi/detail/nonreversible_roots.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <limits>

namespace aioi::detail {
namespace {
using Vector = std::array<double,4>;
using Matrix = std::array<Vector,4>;
constexpr double impossible = -std::numeric_limits<double>::infinity();
constexpr std::array circulating_amplitudes{-.4,.4,-.8,.8};

Matrix multiply(const Matrix& a,const Matrix& b) {
    Matrix product{};
    for (unsigned i=0;i<4;++i)
        for (unsigned k=0;k<4;++k)
            for (unsigned j=0;j<4;++j) product[i][j]+=a[i][k]*b[k][j];
    return product;
}

// Uniformise a general generator on a short interval, then square.
// All terms in the Poisson sum are nonnegative, including at length zero.
Matrix transition(const Matrix& q,double t) {
    Matrix identity{};
    double rate=0;
    for (unsigned i=0;i<4;++i) {
        identity[i][i]=1;
        rate=std::max(rate,-q[i][i]);
    }
    if (t==0 || rate==0) return identity;
    double mu=rate*t;
    if (!std::isfinite(mu) || mu<0) invalid("Invalid circulation branch length");
    unsigned squares=0;
    while (mu>.5) {mu*=.5;++squares;}
    Matrix step=identity, power=identity, result{};
    for (unsigned i=0;i<4;++i)
        for (unsigned j=0;j<4;++j) step[i][j]+=q[i][j]/rate;
    double weight=std::exp(-mu);
    for (unsigned n=0;n<=16;++n) {
        for (unsigned i=0;i<4;++i)
            for (unsigned j=0;j<4;++j) result[i][j]+=weight*power[i][j];
        power=multiply(power,step);
        weight*=mu/(n+1);
    }
    for (unsigned s=0;s<squares;++s) {
        result=multiply(result,result);
        for (auto& row:result) {
            const double sum=row[0]+row[1]+row[2]+row[3];
            for (auto& x:row) x/=sum;
        }
    }
    return result;
}
Vector project(const Matrix& p,const Vector& x) {
    Vector out{};
    for (unsigned i=0;i<4;++i)
        for (unsigned j=0;j<4;++j) out[i]+=p[i][j]*x[j];
    return out;
}
struct Edge {NodeId a,b;double length;Matrix full{},midpoint_joint{};};
struct Side {Vector conditional{},across{};double scale=0;};

double log_add(double a,double b) {
    if (a==impossible || b==impossible) return std::max(a,b);
    return std::max(a,b)+std::log1p(std::exp(-std::abs(a-b)));
}
}

EdgeLogLikelihoods circulation_roots(const Tree& tree,const Patterns& patterns,const Substitution& model,
                                    double verified_reversible_log_likelihood) {
    if (model.states!=4 || model.rates.size()!=1 || model.rates.front()!=1.)
        unsupported("Circulation root scoring requires constant-rate DNA");
    const auto& root=tree.nodes.at(tree.root);
    if (root.leaf()) return {{{tree.root,tree.root},verified_reversible_log_likelihood}};
    if (root.children.size()!=2) unsupported("Circulation scoring requires a fitted binary rooted tree");
    std::vector<Edge> edges;
    // side 2e refers to endpoint a; 2e+1 refers to b.
    std::vector<std::vector<std::size_t>> incident(tree.nodes.size());
    auto add=[&](NodeId a,NodeId b,double length) {
        incident[a].push_back(2*edges.size());
        incident[b].push_back(2*edges.size()+1);
        edges.push_back({a,b,length});
    };
    auto length=[&](NodeId id){return tree.nodes[id].length.value_or(.1);};
    for (NodeId id=0;id<tree.nodes.size();++id) {
        const auto p=tree.nodes[id].parent;
        if (p && *p!=tree.root) add(*p,id,length(id));
    }
    const auto a=root.children[0],b=root.children[1];
    add(a,b,length(a)+length(b));
    auto vertex=[&](std::size_t side) {return side%2 ? edges[side/2].b : edges[side/2].a;};
    std::vector<NodeId> order{a};
    std::vector<std::size_t> parent_side(tree.nodes.size(),2*edges.size());
    for (std::size_t i=0;i<order.size();++i) {
        const auto u=order[i];
        for (auto side:incident[u]) if (side!=parent_side[u]) {
            const auto v=vertex(side^1);
            parent_side[v]=side^1;
            order.push_back(v);
        }
    }
    std::vector<std::size_t> tip(tree.nodes.size(),patterns.taxa.size());
    for (const auto v:order) if (tree.nodes[v].leaf()) {
        auto it=std::lower_bound(patterns.taxa.begin(),patterns.taxa.end(),tree.nodes[v].label);
        if (it==patterns.taxa.end() || *it!=tree.nodes[v].label) invalid("Circulation tree/alignment tip mismatch");
        tip[v]=static_cast<std::size_t>(it-patterns.taxa.begin());
    }
    double flux=std::numeric_limits<double>::infinity();
    for (unsigned i=0;i<4;++i) flux=std::min(flux,model.frequencies[i]*model.q[4*i+(i+1)%4]);
    // Detailed balance makes the zero-amplitude component identical on all edges.
    std::vector<double> marginal(edges.size(),verified_reversible_log_likelihood);
    std::vector<Side> msg(2*edges.size());
    for (double amplitude:circulating_amplitudes) {
        Matrix q{};
        for (unsigned i=0;i<4;++i) {
            std::copy_n(model.q.begin()+4*i,4,q[i].begin());
            q[i][(i+1)%4]+=amplitude*flux/model.frequencies[i];
            q[i][(i+3)%4]-=amplitude*flux/model.frequencies[i];
        }
        for (auto& edge:edges) {
            const auto half=transition(q,.5*edge.length);
            edge.full=multiply(half,half);
            // Sum the midpoint ancestral state once per edge and generator.
            // Every site then uses this same joint distribution of endpoints.
            for (unsigned i=0;i<4;++i) for (unsigned j=i;j<4;++j) {
                double prob=0;
                for (unsigned k=0;k<4;++k) prob+=model.frequencies[k]*half[k][i]*half[k][j];
                edge.midpoint_joint[i][j]=edge.midpoint_joint[j][i]=prob;
            }
        }
        std::vector<double> scores(edges.size());
        for (std::size_t p=0;p<patterns.weights.size();++p) {
            auto send=[&](NodeId u,std::size_t side) {
                auto& m=msg[side];
                const auto mask=tip[u]<patterns.taxa.size() ? patterns.masks[p][tip[u]] : 15;
                m.scale=0;
                for (unsigned i=0;i<4;++i) m.conditional[i]=(mask>>i)&1;
                for (auto neighbor:incident[u]) if (neighbor!=side) {
                    const auto& other=msg[neighbor^1];
                    m.scale+=other.scale;
                    for (unsigned i=0;i<4;++i) m.conditional[i]*=other.across[i];
                }
                const auto largest=*std::max_element(m.conditional.begin(),m.conditional.end());
                if (largest>0 && largest!=1) {
                    for (auto& x:m.conditional) x/=largest;
                    m.scale+=std::log(largest);
                }
                m.across=project(edges[side/2].full,m.conditional);
            };
            for (auto it=order.rbegin();it!=order.rend()-1;++it) send(*it,parent_side[*it]);
            for (auto v:order)
                for (auto side:incident[v]) if (side!=parent_side[v]) send(v,side);
            for (std::size_t e=0;e<edges.size();++e) {
                const auto& left=msg[2*e];const auto& right=msg[2*e+1];
                const auto joint=project(edges[e].midpoint_joint,right.conditional);
                double prob=0;
                for (unsigned i=0;i<4;++i) prob+=left.conditional[i]*joint[i];
                scores[e]+=patterns.weights[p]*(std::log(prob)+left.scale+right.scale);
            }
        }
        for (std::size_t e=0;e<edges.size();++e) marginal[e]=log_add(marginal[e],scores[e]);
    }
    EdgeLogLikelihoods result;
    for (std::size_t e=0;e<edges.size();++e)
        result.emplace(std::minmax(edges[e].a,edges[e].b),marginal[e]-std::log(1+circulating_amplitudes.size()));
    return result;
}
}
