#include "aioi/detail/spr_likelihood.hpp"
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/error.hpp"
#include "aioi/timing.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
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
Matrix<States> transition_matrix(const Substitution& model,double length) {
    Matrix<States> matrix;
    for(unsigned category=0;category<4;++category) {
        const auto probabilities=model.transition(length*model.rates[category]);
        // The innermost loop in project() runs over parent states.
        for(unsigned parent=0;parent<States;++parent) for(unsigned child=0;child<States;++child)
            matrix[category][child*States+parent]=probabilities[parent*States+child];
    }
    return matrix;
}
template<unsigned States>
EdgeMatrices<States> edge_matrices(const Substitution& model,double length) {
    return {transition_matrix<States>(model,length),transition_matrix<States>(model,length*.5)};
}

std::size_t tip_index(const Patterns& patterns,const std::string& label) {
    const auto it=std::lower_bound(patterns.taxa.begin(),patterns.taxa.end(),label);
    if(it==patterns.taxa.end()||*it!=label) invalid("Tree tip missing from alignment");
    return static_cast<std::size_t>(it-patterns.taxa.begin());
}
template<unsigned States>
Site<States> tip_likelihood(std::uint64_t mask) {
    Site<States> site;
    for(auto& category:site.values) for(unsigned state=0;state<States;++state)
        category[state]=static_cast<double>((mask>>state)&1U);
    return site;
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
template<unsigned States>
std::optional<std::vector<std::array<double,2>>> nni_scores(const Tree& tree,const Patterns& patterns,const Substitution& model) {
    TimingScope timing(TimingPhase::nni_sequence_scoring);
    constexpr std::size_t block=States==4?64:16;
    const auto order=postorder(tree);
    std::vector<Matrix<States>> edge(tree.nodes.size());
    std::vector<std::size_t> taxon(tree.nodes.size());
    for(auto id:order) {
        const auto& node=tree.nodes[id];
        if(node.leaf()) taxon[id]=tip_index(patterns,node.label);
        else if(node.children.size()!=2) invalid("NNI scoring requires a binary tree");
        if(id!=tree.root) edge[id]=transition_matrix<States>(model,node.length.value_or(.1));
    }
    std::vector<std::array<double,2>> scores(tree.nodes.size());
    std::vector<Site<States>> full(tree.nodes.size()*block),outside(full.size());
    for(std::size_t i=0;i<block;++i) {
        auto& root=outside[tree.root*block+i];
        for(auto& category:root.values) std::fill_n(category,States,1.);
    }
    for(std::size_t begin=0;begin<patterns.masks.size();begin+=block) {
        const auto width=std::min(block,patterns.masks.size()-begin);
        for(auto id:order) {
            if(CpuBudget::expired()) return std::nullopt;
            if(id==tree.root) continue;
            const auto& node=tree.nodes[id];
            for(std::size_t i=0;i<width;++i) {
                Site<States> row;
                if(node.leaf()) row=tip_likelihood<States>(patterns.masks[begin+i][taxon[id]]);
                else row=product(full[node.children[0]*block+i],full[node.children[1]*block+i]);
                full[id*block+i]=project(edge[id],row);
            }
        }
        for(auto it=order.rbegin();it!=order.rend();++it) {
            if(CpuBudget::expired()) return std::nullopt;
            const auto parent=*it;
            const auto& kids=tree.nodes[parent].children;
            for(std::size_t side=0;side<kids.size();++side) {
                const auto id=kids[side],sibling=kids[1-side];
                const auto& children=tree.nodes[id].children;
                if(children.empty()) continue;
                for(std::size_t i=0;i<width;++i) {
                    const auto& up=outside[parent*block+i];
                    const auto& other=full[sibling*block+i];
                    outside[id*block+i]=project(edge[id],product(up,other));
                    for(unsigned which=0;which<2;++which) {
                        // apply_nni swaps these subtrees with their stem lengths intact.
                        const auto retained=children[1-which],exchanged=children[which];
                        const auto pair=project(edge[id],product(full[retained*block+i],other));
                        scores[id][which]+=patterns.weights[begin+i]*join_log_likelihood(
                            model,up,full[exchanged*block+i],pair);
                    }
                }
            }
        }
    }
    return scores;
}

}

std::optional<std::vector<std::array<double,2>>> nni_sequence_likelihoods(
    const Tree& tree,const Patterns& patterns,const Substitution& model) {
    if(model.rates.size()!=4||model.weights.size()!=4) invalid("NNI scoring requires four rate categories");
    if(model.states==4) return nni_scores<4>(tree,patterns,model);
    if(model.states==20) return nni_scores<20>(tree,patterns,model);
    invalid("NNI scoring requires DNA or protein states");
}

struct SprSequenceLikelihood::Impl {
    virtual ~Impl()=default;
    virtual std::optional<double> score(NodeId cut,NodeId target)=0;
};

template<unsigned States>
struct SprSequenceLikelihood::Workspace final:Impl {
    static constexpr std::size_t block=States==4?64:16,cuts_per_batch=16;
    struct Step {NodeId parent,node,other;};
    struct Cut {NodeId node,anchor;std::vector<double> scores;std::vector<Step> neighborhood;};
    const std::size_t radius;
    const Tree& tree;
    const Patterns& patterns;
    const Substitution& model;
    const std::vector<NodeId> order;
    std::vector<std::size_t> position,taxon;
    std::vector<EdgeMatrices<States>> edge,suppressed;
    // Site blocking bounds memory independently of the alignment length.
    std::vector<Site<States>> inside,full,half,outside,changed_full,changed_half,source_outside;
    std::vector<Site<States>*> toward_parent,toward_midpoint;
    std::vector<NodeId> pending;
    std::vector<Cut> cuts;

    Workspace(const Tree& t,const Patterns& p,const Substitution& s,std::size_t maximum_radius):
        radius(maximum_radius),tree(t),patterns(p),model(s),order(postorder(t)),position(t.nodes.size()),taxon(t.nodes.size()),
        edge(t.nodes.size()),suppressed(t.nodes.size()),inside(t.nodes.size()*block),full(inside.size()),
        half(inside.size()),outside(inside.size()),changed_full(inside.size()),changed_half(inside.size()),
        source_outside(radius?inside.size():0),toward_parent(t.nodes.size()),toward_midpoint(t.nodes.size()) {
        if(s.states!=States||s.rates.size()!=4||s.weights.size()!=4)
            invalid("SPR midpoint scoring requires four rate categories");
        for(std::size_t i=0;i<order.size();++i) {
            const auto id=order[i];
            const auto& node=t.nodes[id];
            position[id]=i;
            toward_parent[id]=full.data()+id*block;
            toward_midpoint[id]=half.data()+id*block;
            if(node.leaf()) taxon[id]=tip_index(p,node.label);
            else if(node.children.size()!=2) invalid("SPR midpoint scoring requires a binary tree");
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
                if(node.leaf()) row=tip_likelihood<States>(patterns.masks[begin+i][taxon[id]]);
                else row=product(full[node.children[0]*block+i],full[node.children[1]*block+i]);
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

    void prepare_original_outside(std::size_t width) {
        std::copy_n(outside.data()+tree.root*block,width,source_outside.data()+tree.root*block);
        for(auto it=order.rbegin();it!=order.rend();++it) {
            const auto parent=*it;
            const auto& c=tree.nodes[parent].children;
            for(std::size_t side=0;side<c.size();++side) {
                const auto child=c[side];
                if(tree.nodes[child].leaf()) continue;
                for(std::size_t i=0;i<width;++i)
                    source_outside[child*block+i]=project(edge[child].full,
                        product(source_outside[parent*block+i],full[c[1-side]*block+i]));
            }
        }
    }
    Cut prepare_cut(NodeId node) const {
        Cut cut{node,tree.root,std::vector<double>(tree.nodes.size()),{}};
        if(!radius) return cut;
        const auto parent=*tree.nodes[node].parent;
        const auto& kids=tree.nodes[parent].children;
        const auto sibling=kids[kids[0]==node?1:0];
        cut.anchor=*tree.nodes[parent].parent;
        for(std::size_t i=0;i<radius&&cut.anchor!=tree.root;++i)
            cut.anchor=*tree.nodes[cut.anchor].parent;
        // Mark the source distances used by the ordinary bounded SPR iterator.
        const auto no_distance=tree.nodes.size();
        std::vector<std::size_t> distance(tree.nodes.size(),no_distance);
        std::vector<NodeId> queue{parent};
        distance[parent]=0;
        for(std::size_t head=0;head<queue.size();++head) {
            const auto id=queue[head];
            if(distance[id]>=radius) continue;
            auto visit=[&](NodeId neighbor) {
                if(distance[neighbor]==no_distance) {distance[neighbor]=distance[id]+1;queue.push_back(neighbor);}
            };
            for(auto child:tree.nodes[id].children) visit(child);
            if(tree.nodes[id].parent) visit(*tree.nodes[id].parent);
        }
        queue.assign(1,cut.anchor);
        for(std::size_t head=0;head<queue.size();++head) {
            const auto id=queue[head];
            const auto& kids=tree.nodes[id].children;
            const std::array<NodeId,2> c{kids[0]==parent?sibling:kids[0],kids[1]==parent?sibling:kids[1]};
            for(std::size_t side=0;side<2;++side) if(distance[c[side]]<=radius) {
                cut.neighborhood.push_back({id,c[side],c[1-side]});
                if(!tree.nodes[c[side]].leaf()) queue.push_back(c[side]);
            }
        }
        return cut;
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
        toward_parent[sibling]=changed_full.data()+sibling*block;
        toward_midpoint[sibling]=changed_half.data()+sibling*block;
        for(std::size_t i=0;i<width;++i) {
            const auto& row=inside[sibling*block+i];
            toward_parent[sibling][i]=project(suppressed[sibling].full,row);
            toward_midpoint[sibling][i]=project(suppressed[sibling].half,row);
        }
        for(auto id=g;id!=cut.anchor;id=*tree.nodes[id].parent) {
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
        auto score_edge=[&](NodeId parent,NodeId w,NodeId other) {
            const bool internal=!tree.nodes[w].leaf();
            const auto& matrix=w==sibling?suppressed[w]:edge[w];
            double sum=0.;
            for(std::size_t i=0;i<width;++i) {
                const auto adjacent=product(outside[parent*block+i],toward_parent[other][i]);
                if(internal) outside[w*block+i]=project(matrix.full,adjacent);
                const auto opposite=project(matrix.half,adjacent);
                sum+=patterns.weights[begin+i]*join_log_likelihood(model,toward_midpoint[w][i],opposite,full[u*block+i]);
            }
            cut.scores[w]+=sum;
        };
        bool complete=true;
        if(radius) {
            std::copy_n(source_outside.data()+cut.anchor*block,width,outside.data()+cut.anchor*block);
            for(const auto& step:cut.neighborhood) score_edge(step.parent,step.node,step.other);
            complete=!CpuBudget::expired();
        } else {
            pending.clear();pending.push_back(tree.root);
            while(!pending.empty()) {
                if(CpuBudget::expired()) {complete=false;break;}
                const auto parent=pending.back();pending.pop_back();
                const auto c=remaining_children(parent);
                for(unsigned side=0;side<2;++side) {
                    const auto w=c[side];
                    if(!tree.nodes[w].leaf()) pending.push_back(w);
                    score_edge(parent,w,c[1-side]);
                }
            }
        }
        for(auto id=sibling;id!=cut.anchor;id=(id==sibling?g:*tree.nodes[id].parent)) {
            toward_parent[id]=full.data()+id*block;
            toward_midpoint[id]=half.data()+id*block;
        }
        return complete;
    }

    bool fill(NodeId first) {
        TimingScope timing(TimingPhase::spr_midpoint_scoring);
        cuts.clear();
        for(auto i=position[first];i<order.size()&&cuts.size()<(radius?256:cuts_per_batch);++i) {
            const auto id=order[i];
            if(id!=tree.root&&tree.nodes[id].parent!=tree.root)
                cuts.push_back(prepare_cut(id));
        }
        for(std::size_t begin=0;begin<patterns.masks.size();begin+=block) {
            if(CpuBudget::expired()) return false;
            const auto width=std::min(block,patterns.masks.size()-begin);
            prepare_inside(begin,width);
            if(radius) prepare_original_outside(width);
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

SprSequenceLikelihood::SprSequenceLikelihood(const Tree& t,const Patterns& p,const Substitution& s,std::size_t radius) {
    if(s.states==4) impl_=std::make_unique<Workspace<4>>(t,p,s,radius);
    else if(s.states==20) impl_=std::make_unique<Workspace<20>>(t,p,s,radius);
    else invalid("SPR midpoint scoring requires DNA or protein states");
}
SprSequenceLikelihood::~SprSequenceLikelihood()=default;
std::optional<double> SprSequenceLikelihood::score(NodeId cut,NodeId target) {return impl_->score(cut,target);}
}
