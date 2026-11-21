// Fixed directional generators, with the site rate shared by every branch
// at that site and the circulation component shared by the entire family.
#include "aioi/detail/directional.hpp"
#include "aioi/detail/codon.hpp"
#include "directional_matrix.hpp"
#include "midpoint_traversal.hpp"
#include <bit>
#include <limits>

namespace aioi::detail {
namespace {
using namespace directional;
using Quartet=std::array<size_t,4>;
constexpr double absent=-std::numeric_limits<double>::infinity();
double log_sum(double a,double b) {
    if(a==absent || b==absent) return std::max(a,b);
    return std::max(a,b)+std::log1p(std::exp(-std::abs(a-b)));
}

template<size_t N> Row<N> project(const Matrix<N>& transposed,const Row<N>& x) {
    Row<N> y{};
    for(size_t j=0;j<N;++j)
        for(size_t i=0;i<N;++i) y[i]+=transposed[j][i]*x[j];
    return y;
}

// The same directed subtree observation needs just one conditional vector.
struct PatternSide {
    size_t side;
    std::array<size_t,2> incoming{};
    std::vector<size_t> index;
    std::vector<uint64_t> masks;
    std::vector<std::pair<size_t,size_t>> pairs;
};
struct PatternLayout {
    MidpointTraversal tree;
    std::vector<PatternSide> sides;
    std::vector<size_t> order;
    explicit PatternLayout(const Tree& t,const Patterns& p):tree(t,p),sides(2*tree.edges.size()) {
        for(const auto& tip:tree.tips) {
            auto& side=sides[tip.side];
            side.side=tip.side;
            order.push_back(tip.side);
            std::map<uint64_t,size_t> seen;
            for(const auto& site:p.masks) {
                const auto mask=site[tip.column];
                const auto [it,inserted]=seen.emplace(mask,seen.size());
                if(inserted) side.masks.push_back(mask);
                side.index.push_back(it->second);
            }
        }
        for(const auto& step:tree.internal) {
            if(step.incoming.size()!=2) unsupported("Directional root scoring requires a binary tree");
            auto& side=sides[step.side];
            side.side=step.side;
            order.push_back(step.side);
            std::copy_n(step.incoming.begin(),2,side.incoming.begin());
            const auto& left=sides[side.incoming[0]].index;
            const auto& right=sides[side.incoming[1]].index;
            std::map<std::pair<size_t,size_t>,size_t> seen;
            for(size_t i=0;i<p.weights.size();++i) {
                const auto pair=std::pair{left[i],right[i]};
                const auto [it,inserted]=seen.emplace(pair,seen.size());
                if(inserted) side.pairs.push_back(pair);
                side.index.push_back(it->second);
            }
        }
    }
};
template<size_t N> struct Partial {
    Row<N> halfway,across;
    int shift=0;
};
template<size_t N>
std::vector<double> score_generator(const Generator<N>& model,const Substitution& sub,
                                    const PatternLayout& layout,const Patterns& patterns) {
    const size_t edges=layout.tree.edges.size(),sites=patterns.weights.size();
    std::vector<double> mixture(edges*sites,absent);
    std::vector<std::vector<Partial<N>>> partials(2*edges);
    for(const auto& s:layout.sides) partials[s.side].resize(s.masks.size()+s.pairs.size());
    SharedTransitionSeries<N> transitions(model.q);
    for(size_t c=0;c<sub.rates.size();++c) {
        if(sub.weights[c]==0) continue;
        const double log_weight=std::log(sub.weights[c]);
        if(sub.rates[c]==0) {
            for(size_t k=0;k<sites;++k) {
                uint64_t common=(uint64_t{1}<<N)-1;
                for(auto mask:patterns.masks[k]) common&=mask;
                double prob=0;
                while(common) {prob+=model.pi[static_cast<size_t>(std::countr_zero(common))];common&=common-1;}
                if(prob>0) for(size_t e=0;e<edges;++e)
                    mixture[e*sites+k]=log_sum(mixture[e*sites+k],log_weight+std::log(prob));
            }
            continue;
        }
        // Store a single half-edge matrix per distinct length for this rate.
        std::map<double,Matrix<N>> cache;
        std::vector<const Matrix<N>*> half;
        for(const auto& edge:layout.tree.edges) {
            const auto [it,inserted]=cache.try_emplace(edge.length);
            if(inserted) {
                const auto matrix=transitions.at((edge.length*.5)*sub.rates[c]);
                for(size_t i=0;i<N;++i) for(size_t j=0;j<N;++j) it->second[j][i]=matrix[i][j];
            }
            half.push_back(&it->second);
        }
        for(size_t id:layout.order) {
            const auto& side=layout.sides[id];
            const auto& matrix=*half[id/2];
            auto& out=partials[id];
            for(size_t k=0;k<out.size();++k) {
                auto& result=out[k];
                if(!side.masks.empty()) {
                    Row<N> y{};
                    auto mask=side.masks[k];
                    while(mask) {
                        const auto& col=matrix[static_cast<size_t>(std::countr_zero(mask))];
                        for(size_t h=0;h<N;++h) y[h]+=col[h];
                        mask&=mask-1;
                    }
                    result.halfway=y;
                } else {
                    const auto [a,b]=side.pairs[k];
                    const auto& left=partials[side.incoming[0]][a];
                    const auto& right=partials[side.incoming[1]][b];
                    Row<N> conditional{};
                    for(size_t j=0;j<N;++j) conditional[j]=left.across[j]*right.across[j];
                    result.shift=left.shift+right.shift;
                    const double maximum=*std::max_element(conditional.begin(),conditional.end());
                    if(maximum>0 && maximum<1e-100) {
                        int shift;
                        std::frexp(maximum,&shift);
                        for(double& x:conditional) x=std::ldexp(x,-shift);
                        result.shift+=shift;
                    }
                    result.halfway=project(matrix,conditional);
                }
                result.across=project(matrix,result.halfway);
            }
        }
        for(size_t e=0;e<edges;++e) {
            const auto& a=layout.sides[2*e];const auto& b=layout.sides[2*e+1];
            for(size_t k=0;k<sites;++k) {
                const auto& left=partials[a.side][a.index[k]];
                const auto& right=partials[b.side][b.index[k]];
                double prob=0;
                for(size_t h=0;h<N;++h) prob+=model.pi[h]*left.halfway[h]*right.halfway[h];
                if(prob>0) {
                    const double ll=std::log(prob)+(left.shift+right.shift)*std::log(2.);
                    mixture[e*sites+k]=log_sum(mixture[e*sites+k],log_weight+ll);
                }
            }
        }
    }
    std::vector<double> scores(edges);
    for(size_t e=0;e<edges;++e) for(size_t k=0;k<sites;++k) scores[e]+=patterns.weights[k]*mixture[e*sites+k];
    return scores;
}

template<size_t N>
std::vector<double> cycle_scores(const Substitution& base,const PatternLayout& layout,const Patterns& p,
                                 const std::vector<std::vector<Quartet>>& cycles,double reversible) {
    Generator<N> model;
    std::copy_n(base.frequencies.begin(),N,model.pi.begin());
    std::vector<double> sums(layout.tree.edges.size(),absent);
    for(const auto& boxes:cycles) {
        for(auto& sum:sums) sum=log_sum(sum,reversible); // zero amplitude
        for(double amplitude:{-.4,.4,-.8,.8}) {
            for(size_t i=0;i<N;++i) std::copy_n(base.q.data()+N*i,N,model.q[i].begin());
            for(const auto& box:boxes) {
                double flux=std::numeric_limits<double>::infinity();
                for(size_t k=0;k<4;++k) {
                    const auto i=box[k],j=box[(k+1)%4];
                    flux=std::min(flux,model.pi[i]*base.q[i*N+j]);
                }
                for(size_t k=0;k<4;++k) {
                    const auto i=box[k],j=box[(k+1)%4];
                    model.q[i][j]+=amplitude*flux/model.pi[i];
                    model.q[j][i]-=amplitude*flux/model.pi[j];
                }
            }
            const auto scores=score_generator(model,base,layout,p);
            for(size_t e=0;e<sums.size();++e) sums[e]=log_sum(sums[e],scores[e]);
        }
    }
    for(auto& sum:sums) sum-=std::log(5.*static_cast<double>(cycles.size()));
    return sums;
}
}

EdgeLogLikelihoods mixture_roots(const Tree& tree,const Patterns& p,const Substitution& base,
                                 double reversible,unsigned cycles) {
    if(tree.nodes[tree.root].leaf()) {
        double ll=reversible;
        if(base.states==20) {
            ll=0;
            for(size_t k=0;k<p.weights.size();++k) {
                auto mask=p.masks[k][0];double prob=0;
                while(mask) {prob+=directional::nq_generator().pi[static_cast<size_t>(std::countr_zero(mask))];mask&=mask-1;}
                ll+=p.weights[k]*std::log(prob);
            }
        }
        return {{{tree.root,tree.root},ll}};
    }
    const PatternLayout layout(tree,p);
    std::vector<double> scores;
    if(base.states==4) {
        std::vector<std::vector<Quartet>> orders{{{0,1,2,3}},{{0,1,3,2}},{{0,2,1,3}}};
        if(cycles!=1 && cycles!=3) invalid("DNA root scoring needs one or three cycles");
        orders.resize(cycles);
        scores=cycle_scores<4>(base,layout,p,orders,reversible);
    } else if(base.states==20) {
        scores=score_generator(directional::nq_generator(),base,layout,p);
    } else if(base.states==61) {
        scores=cycle_scores<61>(base,layout,p,{fourfold_codon_boxes()},reversible);
    } else unsupported("Directional rate mixtures require DNA, amino acids or sense codons");
    EdgeLogLikelihoods result;
    for(size_t e=0;e<scores.size();++e) {
        const auto& edge=layout.tree.edges[e];
        result.emplace(std::minmax(edge.a,edge.b),scores[e]);
    }
    return result;
}
}
