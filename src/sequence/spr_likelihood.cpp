#include "aioi/detail/spr_likelihood.hpp"
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/error.hpp"
#include "aioi/timing.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <numbers>

namespace aioi::detail {
namespace {
template<unsigned States> using Matrix=std::array<std::array<double,States*States>,4>;
template<unsigned States> struct Site {
    double values[4][States];
    int exponent=0;
};
template<unsigned States> struct EdgeMatrices {Matrix<States> full,half;};

template<unsigned States>
EdgeMatrices<States> edge_matrices(const Substitution& model,double length) {
    EdgeMatrices<States> out;
    for(unsigned k=0;k<4;++k) {
        const auto full=model.transition(length*model.rates[k]);
        const auto half=model.transition((length*.5)*model.rates[k]);
        for(unsigned i=0;i<States;++i) for(unsigned j=0;j<States;++j) {
            out.full[k][j*States+i]=full[i*States+j];
            out.half[k][j*States+i]=half[i*States+j];
        }
    }
    return out;
}

template<unsigned States>
Site<States> product(const Site<States>& a,const Site<States>& b) {
    Site<States> out;
    out.exponent=a.exponent+b.exponent;
    double maximum=0.;
    for(unsigned k=0;k<4;++k) for(unsigned j=0;j<States;++j) {
        out.values[k][j]=a.values[k][j]*b.values[k][j];
        maximum=std::max(maximum,out.values[k][j]);
    }
    if(maximum>0.&&maximum<1e-65) {
        int exponent=0;
        std::frexp(maximum,&exponent);
        for(auto& row:out.values) for(double& x:row) x=std::ldexp(x,-exponent);
        out.exponent+=exponent;
    }
    return out;
}

template<unsigned States>
Site<States> project(const Matrix<States>& matrix,const Site<States>& inside) {
    Site<States> out;
    out.exponent=inside.exponent;
    for(unsigned k=0;k<4;++k) {
        for(unsigned i=0;i<States;++i) out.values[k][i]=matrix[k][i]*inside.values[k][0];
        for(unsigned j=1;j<States;++j) for(unsigned i=0;i<States;++i)
            out.values[k][i]+=matrix[k][j*States+i]*inside.values[k][j];
    }
    return out;
}

template<unsigned States>
double join_log_likelihood(const Substitution& model,const Site<States>& a,const Site<States>& b,const Site<States>& c) {
    double probability=0.;
    for(unsigned k=0;k<4;++k) {
        double conditional=0.;
        for(unsigned state=0;state<States;++state)
            conditional+=model.frequencies[state]*a.values[k][state]*b.values[k][state]*c.values[k][state];
        probability+=model.weights[k]*conditional;
    }
    return std::log(probability)+std::numbers::ln2*(a.exponent+b.exponent+c.exponent);
}
}

struct SprSequenceLikelihood::Impl {
    virtual ~Impl()=default;
    virtual std::optional<double> score(NodeId cut,NodeId target)=0;
};

template<unsigned States>
struct SprSequenceLikelihood::Workspace final:Impl {
    static constexpr std::size_t block=States==4?64:16,cuts_per_batch=16;
    struct Cut {NodeId node;std::vector<double> scores;};
    const Tree& tree;
    const Patterns& patterns;
    const Substitution& model;
    const std::vector<NodeId> order;
    std::vector<std::size_t> position,taxon;
    std::vector<EdgeMatrices<States>> edge,suppressed;
    // Site blocking bounds memory independently of the alignment length.
    std::vector<Site<States>> inside,full,half,outside,changed_full,changed_half;
    std::vector<Site<States>*> toward_parent,toward_midpoint;
    std::vector<NodeId> pending;
    std::vector<Cut> cuts;

    Workspace(const Tree& t,const Patterns& p,const Substitution& s):
        tree(t),patterns(p),model(s),order(postorder(t)),position(order.size()),taxon(order.size()),
        edge(order.size()),suppressed(order.size()),inside(order.size()*block),full(inside.size()),
        half(inside.size()),outside(inside.size()),changed_full(inside.size()),changed_half(inside.size()),
        toward_parent(order.size()),toward_midpoint(order.size()) {
        if(s.states!=States||s.rates.size()!=4||s.weights.size()!=4)
            invalid("SPR midpoint scoring requires four rate categories");
        for(std::size_t i=0;i<order.size();++i) {
            const auto id=order[i];
            const auto& node=t.nodes[id];
            position[id]=i;
            if(node.leaf()) {
                const auto where=std::lower_bound(p.taxa.begin(),p.taxa.end(),node.label);
                if(where==p.taxa.end()||*where!=node.label) invalid("SPR midpoint tip missing from alignment");
                taxon[id]=static_cast<std::size_t>(where-p.taxa.begin());
            } else if(node.children.size()!=2) invalid("SPR midpoint scoring requires a binary tree");
            if(id==t.root) continue;
            const auto length=node.length.value_or(.1);
            edge[id]=edge_matrices<States>(s,length);
            const auto parent=*node.parent;
            if(parent!=t.root) suppressed[id]=edge_matrices<States>(s,length+t.nodes[parent].length.value_or(.1));
        }
    }

    void prepare_inside(std::size_t begin,std::size_t width) {
        for(auto id:order) {
            const auto& node=tree.nodes[id];
            for(std::size_t i=0;i<width;++i) {
                auto& row=inside[id*block+i];
                if(node.leaf()) {
                    const auto mask=patterns.masks[begin+i][taxon[id]];
                    for(auto& category:row.values) for(unsigned state=0;state<States;++state)
                        category[state]=static_cast<double>((mask>>state)&1U);
                    row.exponent=0;
                } else row=product(full[node.children[0]*block+i],full[node.children[1]*block+i]);
                if(id!=tree.root) {
                    full[id*block+i]=project(edge[id].full,row);
                    half[id*block+i]=project(edge[id].half,row);
                }
            }
        }
        for(std::size_t i=0;i<width;++i) {
            auto& root=outside[tree.root*block+i];
            for(auto& category:root.values) std::fill_n(category,States,1.);
            root.exponent=0;
        }
    }

    bool place(Cut& cut,std::size_t begin,std::size_t width) {
        const auto u=cut.node,p=*tree.nodes[u].parent,g=*tree.nodes[p].parent;
        const auto& children=tree.nodes[p].children;
        const auto sibling=children[children[0]==u?1:0];
        auto remaining_children=[&](NodeId id) {
            const auto& c=tree.nodes[id].children;
            return std::array<NodeId,2>{c[0]==p?sibling:c[0],c[1]==p?sibling:c[1]};
        };
        // Suppress the cut parent. Only the surviving sibling edge and the
        // path from its new parent to the root have different inside messages.
        for(auto id:order) {
            toward_parent[id]=full.data()+id*block;
            toward_midpoint[id]=half.data()+id*block;
        }
        toward_parent[sibling]=changed_full.data()+sibling*block;
        toward_midpoint[sibling]=changed_half.data()+sibling*block;
        for(std::size_t i=0;i<width;++i) {
            const auto& row=inside[sibling*block+i];
            toward_parent[sibling][i]=project(suppressed[sibling].full,row);
            toward_midpoint[sibling][i]=project(suppressed[sibling].half,row);
        }
        for(auto id=g;id!=tree.root;id=*tree.nodes[id].parent) {
            const auto c=remaining_children(id);
            toward_parent[id]=changed_full.data()+id*block;
            toward_midpoint[id]=changed_half.data()+id*block;
            for(std::size_t i=0;i<width;++i) {
                const auto row=product(toward_parent[c[0]][i],toward_parent[c[1]][i]);
                toward_parent[id][i]=project(edge[id].full,row);
                toward_midpoint[id][i]=project(edge[id].half,row);
            }
        }
        // By reversibility the tree can be scored at the graft midpoint.
        // A downward pass supplies the opposite side of every target edge.
        pending.clear();pending.push_back(tree.root);
        while(!pending.empty()) {
            if(CpuBudget::expired()) return false;
            const auto parent=pending.back();pending.pop_back();
            const auto c=remaining_children(parent);
            for(unsigned side=0;side<2;++side) {
                const auto w=c[side];
                const bool internal=!tree.nodes[w].leaf();
                if(internal) pending.push_back(w);
                const auto& matrix=w==sibling?suppressed[w]:edge[w];
                double sum=0.;
                for(std::size_t i=0;i<width;++i) {
                    const auto other=product(outside[parent*block+i],toward_parent[c[1-side]][i]);
                    if(internal) outside[w*block+i]=project(matrix.full,other);
                    const auto opposite=project(matrix.half,other);
                    sum+=patterns.weights[begin+i]*join_log_likelihood(model,toward_midpoint[w][i],opposite,full[u*block+i]);
                }
                cut.scores[w]+=sum;
            }
        }
        return true;
    }

    bool fill(NodeId first) {
        TimingScope timing(TimingPhase::spr_midpoint_scoring);
        cuts.clear();
        for(auto i=position[first];i<order.size()&&cuts.size()<cuts_per_batch;++i) {
            const auto id=order[i];
            if(id!=tree.root&&tree.nodes[id].parent!=tree.root)
                cuts.push_back({id,std::vector<double>(order.size())});
        }
        for(std::size_t begin=0;begin<patterns.masks.size();begin+=block) {
            if(CpuBudget::expired()) return false;
            const auto width=std::min(block,patterns.masks.size()-begin);
            prepare_inside(begin,width);
            for(auto& cut:cuts) if(!place(cut,begin,width)) return false;
        }
        return true;
    }
    std::optional<double> score(NodeId cut,NodeId target) override {
        auto where=std::find_if(cuts.begin(),cuts.end(),[cut](const auto& c){return c.node==cut;});
        if(where==cuts.end()) {
            if(!fill(cut)) {cuts.clear();return std::nullopt;}
            where=cuts.begin();
        }
        return where->scores[target];
    }
};

SprSequenceLikelihood::SprSequenceLikelihood(const Tree& t,const Patterns& p,const Substitution& s) {
    if(s.states==4) impl_=std::make_unique<Workspace<4>>(t,p,s);
    else if(s.states==20) impl_=std::make_unique<Workspace<20>>(t,p,s);
    else invalid("SPR midpoint scoring requires DNA or protein states");
}
SprSequenceLikelihood::~SprSequenceLikelihood()=default;
std::optional<double> SprSequenceLikelihood::score(NodeId cut,NodeId target) {return impl_->score(cut,target);}
}
