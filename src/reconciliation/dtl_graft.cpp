#include "aioi/detail/dtl_graft.hpp"
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/detail/spr_equivalence.hpp"
#include "aioi/detail/tree_transfer_solve.hpp"
#include "aioi/error.hpp"
#include "aioi/likelihood.hpp"
#include "aioi/memory.hpp"
#include "aioi/timing.hpp"
#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <deque>
#include <future>
#include <limits>
#include <map>
#include <new>
#include <numeric>
#include <span>
#include <system_error>
#include <type_traits>

namespace aioi::detail {
std::optional<double> x1_rejoin_shift(double shift,std::span<const double> p,std::span<const double> ref_p,
                                      double parent_shift,std::span<const double> g,std::span<const double> ref_g,
                                      bool enclose) {
    // Both normalized rows peak at one, so each scale shift lies between
    // its component extrema. Reject a wide gap before scanning either row.
    constexpr double limit=1.e-10;
    const double gap=std::abs(shift-parent_shift);
    if(!(gap<=2*limit) || p.empty() || g.empty() || p.size()!=ref_p.size() || g.size()!=ref_g.size()) return {};

    // Keep the original certificate and its exact choice of shift first.
    const auto same_weights=[](auto a,auto b) {
        for(std::size_t i=0;i<a.size();++i) {
            const double x=a[i],y=b[i];
            if(!(x>=0. && y>=0. && std::isfinite(x) && std::isfinite(y))) return false;
            if(x!=y && (!(x>0. && y>0.) || std::abs(x-y)/std::min(x,y)>1.e-12)) return false;
        }
        return true;
    };
    if(gap<=1.e-11 && same_weights(p,ref_p) && same_weights(g,ref_g)) return shift;
    if(!enclose) return {};

    constexpr double eps=std::numeric_limits<double>::epsilon();
    constexpr double minimum_weight=std::numeric_limits<double>::min()/eps;
    double lower=std::numeric_limits<double>::infinity(),upper=-lower;
    const auto include=[&](double s,auto a,auto b) {
        double low=1.,high=-1.;
        for(std::size_t i=0;i<a.size();++i) {
            const double x=a[i],y=b[i];
            if(x==0. && y==0.) continue;
            // Identical support, with even adjacent differences normal.
            if(!(x>=minimum_weight && x<=1. && y>=minimum_weight && y<=1.)) return false;
            const double d=(x-y)/y;
            if(std::abs(d)>2*limit) return false;
            low=std::min(low,d);
            high=std::max(high,d);
        }
        if(low>high) return false;
        // d/(1+d) <= log(x/y) <= d. Both bounds are increasing, so
        // only the two extrema need translating into log scale.
        lower=std::min(lower,s+low/(1.+low));
        upper=std::max(upper,s+high);
        return true;
    };
    if(!include(shift,p,ref_p) || !include(parent_shift,g,ref_g)) return {};
    const double mid=std::midpoint(lower,upper);
    // Measure both distances to the rounded midpoint. Allow for scale
    // subtraction, endpoint addition and rounding of the tiny ratios.
    const double margin=4*eps*std::max({1.,std::abs(shift),std::abs(parent_shift)});
    if(std::max(mid-lower,upper-mid)+margin<=limit) return mid;
    return {};
}

namespace {
constexpr double impossible = -std::numeric_limits<double>::infinity();
constexpr unsigned max_graft_lanes=8;
unsigned graft_lanes(unsigned requested, bool large_x1) {return std::clamp(requested,1u,large_x1?max_graft_lanes:4u);}
std::size_t graft_window(unsigned lanes,bool local_x1) {
    return local_x1 && lanes>1 ? 8u*lanes : lanes;
}

// A local cut touches only a few dozen IDs, including some beyond the
// target radius. Appending to a deque keeps parent and sibling references
// valid without a hard cap or a separate allocation for every key.
template<class T>
class LocalRows {
    std::deque<std::pair<NodeId,T>> rows_;
public:
    const T* find(NodeId id) const {
        for(const auto& [key,value]:rows_) if(key==id) return &value;
        return nullptr;
    }
    T& operator[](NodeId id) {
        for(auto& [key,value]:rows_) if(key==id) return value;
        return rows_.emplace_back(id,T{}).second;
    }
};
template<bool Local, class T>
using CutTable = std::conditional_t<Local,LocalRows<T>,std::vector<T>>;

template<std::size_t Width>
class DtlGraftWorkspace final : public DtlGraftLikelihood {
public:
    DtlGraftWorkspace(const Tree&, DtlGraftModel, unsigned workers, std::size_t radius);
    SprDtlNeighborhood::NniScores nni_scores() const override;
    std::optional<ReconciliationScore> score(NodeId cut, NodeId target, std::size_t remaining) override;

private:
    using Row = std::conditional_t<Width==0, std::vector<double>, std::array<double, Width>>;
    struct InsideRow {
        Row value{}, means{};
        double scale = 0;
    };
    struct OutsideRow {
        Row adjoint{};
        double scale = 0;
    };
    const Tree& tree_;
    DtlGraftModel model_;
    std::size_t count_;
    std::vector<double> transposed_inverse_;
    std::vector<InsideRow> inside_;
    // Store the unrotated join and the child-uncle joins already
    // computed for each residual-tree-independent X1 inside row.
    std::vector<InsideRow> direct_, uncle_;
    OutsideRow root_;
    std::vector<OutsideRow> outside_;
    // Immutable linear forms on the cut's inside row, indexed by target.
    struct TargetRows {OutsideRow leaf,internal;};
    std::vector<TargetRows> targets_;
    struct TargetIndex {NodeId id,group;};
    std::vector<TargetIndex> by_shape_;
    bool prepare_rejoins();
    bool cut_rotations(NodeId,NodeId,unsigned,InsideRow&,InsideRow&,Row&) const;
    std::size_t radius_;
    std::vector<NodeId> order_, cuts_;
    std::vector<std::vector<double>> scores_;
    std::vector<LocalRows<double>> local_scores_;
    std::size_t first_cut_ = 0, ready_ = 0;
    unsigned workers_;
    double label_factor_ = 0;
    std::vector<TreeTransferSolve> factors_;
    bool disabled_ = false, large_rejoins_ = false;
    std::vector<NodeId> shape_;
    CutEquivalence equivalent_;
    // All members of a complete subtree occupy one postorder interval.
    // Keep the upper connecting nodes on the caller and hand disjoint
    // intervals to independent solver lanes in either direction.
    template<class Visit>
    bool traverse(bool upward, const Visit& visit) const {
        if(Width!=0 || model_.eta==0. || workers_==1 || order_.size()<512) {
            for(std::size_t i=0;i<order_.size();++i) {
                if(CpuBudget::expired()) return false;
                visit(order_[upward?i:order_.size()-1-i],0);
            }
            return true;
        }
        struct Block {std::size_t first,last;};
        std::vector<std::size_t> sizes(order_.size(),1);
        for(auto n:order_) for(auto c:tree_.nodes[n].children) sizes[n]+=sizes[c];
        std::vector<Block> tasks;
        std::vector<NodeId> trunk;
        const auto limit=std::max<std::size_t>(64,order_.size()/(workers_*4));
        for(std::size_t end=order_.size();end;) {
            const auto id=order_[end-1];
            if(sizes[id]>limit) {
                --end;
                trunk.push_back(id);
            } else {
                tasks.push_back({end-sizes[id],end});
                end-=sizes[id];
            }
        }
        if(!upward) for(auto node:trunk) {
            if(CpuBudget::expired()) return false;
            visit(node,0);
        }
        std::atomic_size_t next=0;
        std::atomic_bool abort=false;
        auto stop=[&](unsigned lane) {
            if(!lane && CpuBudget::expired()) abort.store(true,std::memory_order_relaxed);
            return abort.load(std::memory_order_relaxed);
        };
        auto consume=[&](unsigned lane) {
            for(auto i=next.fetch_add(1,std::memory_order_relaxed);i<tasks.size();
                i=next.fetch_add(1,std::memory_order_relaxed)) {
                const auto [first,last]=tasks[i];
                for(auto j=first;j<last;++j) {
                    if(stop(lane)) return;
                    visit(order_[upward?j:last-1-(j-first)],lane);
                }
            }
        };
        std::vector<std::future<void>> jobs;
        for(unsigned lane=1;lane<workers_ && lane<tasks.size();++lane) {
            try {
                jobs.push_back(std::async(std::launch::async,consume,lane));
            } catch(const std::system_error&) {
                // Active lanes and the caller can drain the full queue.
                break;
            }
        }
        consume(0);
        for(auto& f:jobs) {
            while(f.wait_for(std::chrono::milliseconds(2))!=std::future_status::ready) stop(0);
            f.get();
        }
        if(stop(0)) return false;
        if(upward) for(auto i=trunk.rbegin();i!=trunk.rend();++i) {
            if(CpuBudget::expired()) return false;
            visit(*i,0);
        }
        return true;
    }
    NodeId representative(NodeId cut) const {
        if constexpr (Width==0) if(!radius_ && model_.eta>0) return equivalent_.representative(cut);
        return cut;
    }
    Row row() const {
        if constexpr (Width==0) return Row(count_);
        else return {};
    }
    double weight(NodeId id) const {return model_.eta/(tree_.nodes[id].leaf()?2.:4.);}
    void combine(Row& row,double& scale,const Row& other,double s,double weight) const {
        s+=std::log(weight);
        if (!std::isfinite(s)) return;
        const double next=std::max(s,scale);
        const double a=std::exp(scale-next),b=std::exp(s-next);
        for (std::size_t i=0;i<count_;++i) row[i]=a*row[i]+b*other[i];
        scale=next;
    }
    // Suppressing a cut parent changes at most five ancestral rows locally.
    // Own these rows for exactly one cut and read everything else in place.
    struct LocalDown {
        const std::vector<InsideRow>& original;
        LocalRows<InsideRow> path;
        const InsideRow* operator[](NodeId id) const {
            if(const auto* changed=path.find(id)) return changed;
            return &original[id];
        }
    };
    template<bool Local>
    using DownRows = std::conditional_t<Local,LocalDown,std::vector<const InsideRow*>>;
    struct RejoinState {std::size_t rejoins=0,targets=0;bool enclose=false;};
    template<bool Local>
    CutTable<Local,double> score_x1(NodeId,unsigned,RejoinState*) const;
    template<bool Local=false>
    InsideRow mixed(NodeId,NodeId,const DownRows<Local>&,NodeId,NodeId,unsigned,bool=false,
                    CutTable<Local,InsideRow>* =nullptr,InsideRow* =nullptr,
                    std::optional<NodeId> swapped={}) const;
    void incomparable(const Row&, Row&) const;
    void means(InsideRow&) const;
    void multiply(const Row&, Row&, bool transpose, unsigned lane) const;
    double normalize(Row&) const;
    void source(const InsideRow&, const InsideRow&, Row&) const;
    InsideRow join(const InsideRow&, const InsideRow&, unsigned lane) const;
    void x1_outside(std::vector<OutsideRow>& weights,NodeId t,unsigned lane) const {
        const auto sibling=[&](NodeId x) {
            const auto& pair=tree_.nodes[*tree_.nodes[x].parent].children;
            return pair[pair[0]==x?1:0];
        };
        const auto back=[&](const OutsideRow& w,const InsideRow& x,bool project) {
            OutsideRow v;
            outside_child(w,x,v,lane,project);
            return v;
        };
        // Combine the ordinary parent message, both rotations through
        // the sibling and the two terms which bypass the parent.
        const auto p=*tree_.nodes[t].parent,s=sibling(t);
        auto incoming=back(weights[p],inside_[s],false);
        incoming.scale+=std::log1p(-model_.eta);
        const auto add=[&](const OutsideRow& v,double factor) {
            combine(incoming.adjoint,incoming.scale,v.adjoint,v.scale,factor);
        };
        for(auto b:tree_.nodes[s].children)
            add(back(back(weights[p],inside_[b],true),inside_[sibling(b)],false),weight(b));
        if(p!=tree_.root) {
            const auto g=*tree_.nodes[p].parent,u=sibling(p);
            add(back(back(weights[g],inside_[s],true),inside_[u],false),weight(s));
            add(back(weights[g],uncle_[s],false),model_.eta/4.);
        }
        auto& projected=weights[t];
        multiply(incoming.adjoint,projected.adjoint,true,lane);
        projected.scale=incoming.scale+normalize(projected.adjoint);
    }
    void outside_child(const OutsideRow&, const InsideRow&, OutsideRow&, unsigned lane, bool project=true) const;
    std::vector<double> score_cut(NodeId, unsigned lane,RejoinState&) const;
};

template<std::size_t Width>
DtlGraftWorkspace<Width>::DtlGraftWorkspace(const Tree& tree, DtlGraftModel model, unsigned workers,
                                               std::size_t radius)
    : tree_(tree), model_(std::move(model)), count_(model_.origin.size()), inside_(tree.nodes.size()),
      radius_(radius), order_(postorder(tree)), workers_(graft_lanes(workers,Width==0 && model_.eta>0)) {
    if constexpr (Width==0) {
        factors_.assign(workers_,*model_.factor);
        if(model_.eta>0) {
            // Equivalent cuts preserve scores but can map a local
            // placement beyond the radius of its representative.
            if(!radius_) {
                // The binary tree has 2*tips-1 nodes. Use the requested
                // worker count here, before the lane cap loses that distinction.
                large_rejoins_=model_.allow_rejoin && workers==8 &&
                    inside_.size()>=2*8192-1 && inside_.size()<=2*10000-1;
                equivalent_.prepare(tree_,order_,model_.gene_species,count_);
                // Rooted mapped topology is enough to identify equivalent
                // inside terms. Child order and gene names do not contribute.
                std::map<std::pair<NodeId,NodeId>,NodeId> labels;
                shape_.resize(inside_.size());
                for(auto v:order_) {
                    const auto& children=tree_.nodes[v].children;
                    if(children.empty()) shape_[v]=model_.gene_species[v];
                    else {
                        const auto pair=std::minmax(shape_[children[0]],shape_[children[1]]);
                        shape_[v]=labels.try_emplace(pair,count_+labels.size()).first->second;
                    }
                }
            }
            direct_.resize(inside_.size());
            uncle_.resize(inside_.size());
        }
    } else {
        transposed_inverse_.resize(count_ * count_);
        for (std::size_t i = 0; i < count_; ++i)
            for (std::size_t j = 0; j < count_; ++j)
                transposed_inverse_[j * count_ + i] = model_.inverse[i * count_ + j];
    }
    std::vector<unsigned> copies(count_);
    std::vector<const InsideRow*> down;
    if (model_.eta>0) for (const auto& r:inside_) down.push_back(&r);
    for (auto id:order_) {
        const auto& node=tree_.nodes[id];
        if(node.leaf()) ++copies[model_.gene_species[id]];
        if(node.parent && *node.parent!=tree.root && representative(id)==id) cuts_.push_back(id);
    }
    const auto fill=[&](NodeId id,unsigned lane) {
        const auto& node = tree.nodes[id];
        if (node.leaf()) {
            const auto species = model_.gene_species[id];
            auto rhs=row();
            rhs[species] = model_.speciation[species] * model_.detection[species];
            auto& tip = inside_[id];
            tip.value=row();
            tip.means=row();
            multiply(rhs, tip.value, false, lane);
            tip.scale = normalize(tip.value);
            means(tip);
        } else if (model_.eta>0)
            inside_[id]=mixed(node.children[0],node.children[1],down,tree.root,tree.root,lane,false,
                              Width==0?&uncle_:nullptr,Width==0?&direct_[id]:nullptr);
        else
            inside_[id] = join(inside_[node.children[0]], inside_[node.children[1]], lane);
    };
    if(!traverse(true,fill)) {disabled_=true;return;}
    auto origin=row();
    root_.adjoint=row();
    std::copy(model_.origin.begin(), model_.origin.end(), origin.begin());
    multiply(origin, root_.adjoint, true, 0);
    root_.scale = normalize(root_.adjoint);
    if (radius_) {
        outside_.resize(tree.nodes.size());
        outside_[tree.root] = root_;
        if(model_.eta>0) {
            const auto visit=[&](NodeId id,unsigned lane) {
                if(id!=tree_.root && !tree_.nodes[id].leaf()) x1_outside(outside_,id,lane);
            };
            if(!traverse(false,visit)) {disabled_=true;return;}
        } else for (auto it = order_.rbegin(); it != order_.rend(); ++it) {
            const auto& children = tree.nodes[*it].children;
            if (children.empty())
                continue;
            const auto left = children[0], right = children[1];
            outside_child(outside_[*it], inside_[right], outside_[left], 0);
            outside_child(outside_[*it], inside_[left], outside_[right], 0);
        }
    }
    // The label factors in the joins telescope to one inverse factorial per
    // represented species. This constant is shared by every rooted candidate.
    for (auto n : copies)
        label_factor_ -= std::lgamma(n + 1.);
}
template<std::size_t Width>
double DtlGraftWorkspace<Width>::normalize(Row& row) const {
    const double peak = *std::max_element(row.begin(), row.begin() + count_);
    if (!(peak > 0) || !std::isnormal(peak))
        return impossible;
    for (std::size_t i = 0; i < count_; ++i)
        row[i] /= peak;
    return std::log(peak);
}
template<std::size_t Width>
void DtlGraftWorkspace<Width>::multiply(const Row& rhs, Row& result, bool transpose, unsigned lane) const {
    if constexpr (Width==0) {
        if (transpose) result=model_.eta>0 ?
            factors_[lane].solve_graft_transposed(rhs) : factors_[lane].solve_transposed(rhs);
        else {
            result=rhs;
            if(model_.eta>0) factors_[lane].solve_graft_inplace(result);
            else factors_[lane].solve_inplace(result,1e-12);
        }
        return;
    }
    const auto& matrix = transpose ? transposed_inverse_ : model_.inverse;
    std::fill_n(result.begin(), count_, 0.);
    for (std::size_t i = 0; i < count_; ++i) {
        const double value = rhs[i];
        if (value == 0)
            continue;
        const auto* column = matrix.data() + i * count_;
        for (std::size_t j = 0; j < count_; ++j)
            result[j] += column[j] * value;
    }
}
template<std::size_t Width>
void DtlGraftWorkspace<Width>::incomparable(const Row& row, Row& sums) const {
    for (auto id : model_.species_order) {
        const auto l = model_.species_left[id], r = model_.species_right[id];
        sums[id] = l == id ? row[id] : row[id] + sums[l] + sums[r];
    }
    sums[model_.species_root] = 0;
    for (auto it = model_.species_order.rbegin(); it != model_.species_order.rend(); ++it) {
        const auto id = *it, l = model_.species_left[id], r = model_.species_right[id];
        if (l == id)
            continue;
        const auto left = sums[id] + sums[r], right = sums[id] + sums[l];
        sums[l] = left;
        sums[r] = right;
    }
}
template<std::size_t Width>
void DtlGraftWorkspace<Width>::means(InsideRow& row) const {
    incomparable(row.value, row.means);
    for (std::size_t i = 0; i < count_; ++i)
        if (model_.recipients[i])
            row.means[i] /= double(model_.recipients[i]);
}
template<std::size_t Width>
void DtlGraftWorkspace<Width>::source(const InsideRow& a, const InsideRow& b, Row& rhs) const {
    for (std::size_t i = 0; i < count_; ++i) {
        rhs[i] = 2 * model_.duplication[i] * a.value[i] * b.value[i] +
                 model_.transfer[i] * (a.value[i] * b.means[i] + b.value[i] * a.means[i]);
        const auto l = model_.species_left[i], r = model_.species_right[i];
        if (l != i)
            rhs[i] += model_.speciation[i] * (a.value[l] * b.value[r] + a.value[r] * b.value[l]);
    }
}
template<std::size_t Width>
typename DtlGraftWorkspace<Width>::InsideRow DtlGraftWorkspace<Width>::join(const InsideRow& a, const InsideRow& b,
                                                                            unsigned lane) const {
    InsideRow result{row(),row()};
    auto rhs=row();
    source(a, b, rhs);
    multiply(rhs, result.value, false, lane);
    result.scale = a.scale + b.scale + normalize(result.value);
    means(result);
    return result;
}
template<std::size_t Width>
void DtlGraftWorkspace<Width>::outside_child(const OutsideRow& parent, const InsideRow& sibling,
                                       OutsideRow& child, unsigned lane, bool project) const {
    // For a join with inside row A^-1 b(left,right), parent.adjoint weights b.
    // Holding the sibling fixed gives a linear form in the child's inside row.
    // Apply A^-T to turn that form into weights on the child's event source.
    auto transfers=row();
    auto rhs=row();
    for (std::size_t i = 0; i < count_; ++i) {
        if (model_.recipients[i])
            transfers[i] =
                parent.adjoint[i] * model_.transfer[i] * sibling.value[i] / double(model_.recipients[i]);
    }
    incomparable(transfers, rhs);
    for (std::size_t i = 0; i < count_; ++i) {
        const auto w = parent.adjoint[i];
        rhs[i] += w * (2 * model_.duplication[i] * sibling.value[i] + model_.transfer[i] * sibling.means[i]);
        const auto l = model_.species_left[i], r = model_.species_right[i];
        if (l != i) {
            rhs[l] += w * model_.speciation[i] * sibling.value[r];
            rhs[r] += w * model_.speciation[i] * sibling.value[l];
        }
    }
    if (project) multiply(rhs, child.adjoint, true, lane);
    else child.adjoint=std::move(rhs);
    child.scale = parent.scale + sibling.scale + normalize(child.adjoint);
}
// For a fixed cut, the X1 inside recurrence depends on the two children
// and (only in the rotation terms) the grandchildren. A reverse pass
// therefore has both direct and grandparent contributions.
template<std::size_t Width>
template<bool Local>
typename DtlGraftWorkspace<Width>::InsideRow
DtlGraftWorkspace<Width>::mixed(NodeId a, NodeId b, const DownRows<Local>& down,
                                NodeId removed, NodeId sibling, unsigned lane, bool unsolved,
                                CutTable<Local,InsideRow>* rotated,InsideRow* direct,std::optional<NodeId> swapped) const {
    const auto eta=model_.eta;
    // Rotations and the ordinary join share the same linear system.
    // In local mixed rows solve their weighted sources together after
    // combining. Keep a separately requested direct join unchanged.
    const bool grouped=Width==0 && radius_ && !unsolved && !direct &&
        (!tree_.nodes[a].leaf() || !tree_.nodes[b].leaf());
    const auto last=[&](const InsideRow& x,const InsideRow& y) {
        if (!unsolved && !grouped) return join(x,y,lane);
        // The local rotation terms contribute only their event source.
        InsideRow r{row(),Local ? Row{} : row(),x.scale+y.scale};
        source(x,y,r.value);
        return r;
    };
    auto result=last(*down[a],*down[b]);
    if constexpr (Width==0) if(direct) *direct=result;
    if (tree_.nodes[a].leaf() && tree_.nodes[b].leaf()) return result;
    result.scale += std::log1p(-eta);
    const auto rotate=[&](NodeId u,NodeId other) {
        if (tree_.nodes[u].leaf()) return;
        const auto& c=tree_.nodes[u].children;
        for (unsigned side=0;side<2;++side) {
            auto x=c[side], y=c[1-side];
            if (x==removed) x=sibling;
            if (y==removed) y=sibling;
            // Rotating through the exchanged edge restores the original
            // child pair or joins the exchanged child to its former uncle.
            if constexpr (Width==0) if(swapped && u==*swapped) {
                const auto& known=x==sibling ? uncle_[removed] : direct_[u];
                const auto term=last(known,*down[y]);
                combine(result.value,result.scale,term.value,term.scale,weight(y));
                continue;
            }
            // An unedited child and its original uncle already have this
            // exact ordered join. Suppression can change either relationship.
            const bool original=Local && x==c[side] && tree_.nodes[u].parent==tree_.nodes[other].parent &&
                down[x]==&inside_[x] && down[other]==&inside_[other];
            auto inner=original ? uncle_[x] : join(*down[x],*down[other],lane);
            const auto term=last(inner,*down[y]);
            combine(result.value,result.scale,term.value,term.scale,weight(y));
            // A path row supplies both child-uncle joins. For an unsolved
            // graft only the rotations through its target are used below.
            if constexpr (Width==0) if(rotated && (direct || (Local && !unsolved) || other==a))
                (*rotated)[x]=std::move(inner);
        }
    };
    rotate(a,b);
    rotate(b,a);
    if constexpr (Width==0) if(grouped) {
        factors_[lane].solve_graft_inplace(result.value);
        result.scale+=normalize(result.value);
    }
    if (!unsolved) {
        if constexpr(Local) result.means.resize(count_);
        means(result);
    }
    return result;
}

template<std::size_t Width>
SprDtlNeighborhood::NniScores DtlGraftWorkspace<Width>::nni_scores() const {
    if constexpr (Width!=0) return {};
    else {
        if(disabled_ || !(model_.eta>0) || radius_) return {};
        // A rotation at the parent of the exchanged edge can use
        // its two new children separately. All other ancestral terms
        // act linearly on the parent's unprojected event source.
        std::vector<OutsideRow> weights(inside_.size());
        weights[tree_.root]=root_;
        const auto sibling=[&](NodeId x) {
            const auto& pair=tree_.nodes[*tree_.nodes[x].parent].children;
            return pair[pair[0]==x?1:0];
        };
        std::vector<std::array<double,2>> scores(inside_.size(),{impossible,impossible});
        std::vector<std::vector<const InsideRow*>> rows(workers_);
        for(auto& down:rows) {
            down.reserve(inside_.size());
            for(const auto& r:inside_) down.push_back(&r);
        }
        const auto& root=inside_[tree_.root];
        const double mass=std::inner_product(root.value.begin(),root.value.end(),model_.origin.begin(),0.);
        const double original=mass>0.?root.scale+std::log(mass)+label_factor_+model_.ascertainment:impossible;
        const auto score=[&](NodeId t,unsigned lane) {
            if(tree_.nodes[t].leaf() || t==tree_.root) return;
            auto& down=rows[lane];
            const auto p=*tree_.nodes[t].parent,s=sibling(t);
            const auto& pair=tree_.nodes[t].children;
            // This message can only be read by an internal descendant.
            if(!tree_.nodes[pair[0]].leaf() || !tree_.nodes[pair[1]].leaf()) {
                x1_outside(weights,t,lane);
            }
            const auto dot=[&](const OutsideRow& w,const InsideRow& r) {
                double total=0.;
                for(std::size_t j=0;j<count_;++j) total+=w.adjoint[j]*r.value[j];
                return total>0.?w.scale+r.scale+std::log(total):impossible;
            };
            const auto sum=[](double a,double b) {
                if(!std::isfinite(a)) return b;
                if(!std::isfinite(b)) return a;
                return std::max(a,b)+std::log1p(std::exp(-std::abs(a-b)));
            };
            InsideRow buffer;
            buffer.value=row();
            for(unsigned k=0;k<2;++k) {
                const auto x=pair[k],y=pair[1-k];
                if(shape_[x]==shape_[s]) {scores[t][k]=original;continue;}
                if(k && shape_[x]==shape_[y]) {scores[t][k]=scores[t][0];continue;}
                // For leaf pairs the existing uncle join is the entire
                // proposed lower row, including when eta is exactly one.
                InsideRow changed;
                const bool terminal=tree_.nodes[s].leaf() && tree_.nodes[y].leaf();
                if(!terminal)
                    changed=mixed(k==0?s:pair[0],k==1?s:pair[1],down,tree_.root,tree_.root,lane);
                const auto& lower=terminal ? uncle_[y] : changed;
                down[t]=&lower;
                const bool left=tree_.nodes[p].children[0]==t;
                const auto upper=mixed(left?t:x,left?x:t,down,x,s,lane,true,nullptr,nullptr,t);
                down[t]=&inside_[t];
                auto total=dot(weights[p],upper);
                if(p!=tree_.root) {
                    const auto g=*tree_.nodes[p].parent,u=sibling(p);
                    const auto skip=[&](const InsideRow& a,const InsideRow& b,double factor) {
                        const auto r=join(a,inside_[u],lane);
                        source(r,b,buffer.value);
                        buffer.scale=r.scale+b.scale;
                        total=sum(total,dot(weights[g],buffer)+std::log(factor));
                    };
                    skip(lower,inside_[x],weight(x));
                    skip(inside_[x],lower,weight(t));
                }
                scores[t][k]=total+label_factor_+model_.ascertainment;
            }
        };
        if(!traverse(false,score)) return {};
        return {std::move(scores),model_.ascertainment};
    }
}

template<std::size_t Width>
bool DtlGraftWorkspace<Width>::prepare_rejoins() {
    // Build privately. A clock stop or a failed optional solve must not
    // expose a partial reference traversal, even on a later retry.
    std::vector<OutsideRow> weights(inside_.size());
    std::vector<TargetRows> targets(inside_.size());
    weights[tree_.root]=root_;
    const auto visit=[&](NodeId t,unsigned lane) {
        if(t==tree_.root) return;
        const auto p=*tree_.nodes[t].parent;
        const auto& pair=tree_.nodes[p].children;
        const auto s=pair[pair[0]==t?1:0];
        // Even a terminal target would be replaced by an internal graft.
        x1_outside(weights,t,lane);
        const auto& wt=weights[t];
        const auto& wp=weights[p];
        const auto back=[&](const OutsideRow& w,const InsideRow& f,bool project=false) {
            OutsideRow r;
            outside_child(w,f,r,lane,project);
            if(!std::isfinite(r.scale))
                throw Error(ExitCode::numerical,"Degenerate X1 target projection");
            return r;
        };
        const auto add=[&](OutsideRow& dest,const OutsideRow& term,double factor) {
            combine(dest.adjoint,dest.scale,term.adjoint,term.scale,factor);
        };
        // Pull the two bypasses Wp.S(B(x,Fs),Ft) and Wp.S(direct[p],x)
        // back to x. Start with the weights for an internal cut.
        auto& [leaf,internal]=targets[t];
        internal=back(back(wp,inside_[t],true),inside_[s]);
        internal.scale+=std::log(weight(t));
        leaf=back(wp,direct_[p]);
        leaf.scale+=std::log(model_.eta/4.);
        add(internal,leaf,1.);

        // Add Wt.S(x,Ft) and each Wt.S(B(x,Fa),Fb). Only the inner
        // join in a rotation requires the inverse transpose.
        const auto direct=back(wt,inside_[t]);
        add(internal,direct,1.-model_.eta);
        const auto& kids=tree_.nodes[t].children;
        for(auto b:kids) {
            const auto a=kids[kids[0]==b?1:0];
            add(internal,back(back(wt,inside_[b],true),inside_[a]),weight(b));
        }
        // A leaf cut doubles the second bypass and, for a cherry,
        // restores the direct weight to one. Both changes are additive.
        if(kids.empty()) add(leaf,direct,model_.eta);
        add(leaf,internal,1.);
    };
    if(!traverse(false,visit)) return false;
    // Group identical inputs to the cut rotations. Shape alone can
    // hide rounding differences after a reversal of the child order.
    std::vector<TargetIndex> by_shape;
    by_shape.reserve(order_.size());
    for(auto t:order_) if(t!=tree_.root) by_shape.push_back({t,t});
    std::sort(by_shape.begin(),by_shape.end(),[&](auto a,auto b){return shape_[a.id]<shape_[b.id];});
    for(std::size_t i=1;i<by_shape.size();++i) {
        if(CpuBudget::expired()) return false;
        auto& [t,group]=by_shape[i];
        const auto last=by_shape[i-1].group;
        const auto& a=inside_[t];
        const auto& b=inside_[last];
        if(shape_[t]==shape_[last] && a.scale==b.scale && a.value==b.value && a.means==b.means) group=last;
    }
    outside_=std::move(weights);
    targets_=std::move(targets);
    by_shape_=std::move(by_shape);
    timing_count(TimingCounter::dtl_graft_reference_rows,targets_.size()-1);
    return true;
}

template<std::size_t Width>
bool DtlGraftWorkspace<Width>::cut_rotations(NodeId cut,NodeId t,unsigned lane,InsideRow& result,
                                           InsideRow& inner,Row& rhs) const {
    // Sum the two sources S(B(Fa,Ft),Fb) before applying Wt.
    const auto& kids=tree_.nodes[cut].children;
    for(unsigned side=0;side<2;++side) {
        const auto a=kids[side],b=kids[1-side];
        source(inside_[a],inside_[t],inner.value);
        factors_[lane].solve_graft_inplace(inner.value);
        const auto scale=inside_[a].scale+inside_[t].scale+normalize(inner.value)+inside_[b].scale;
        if(!std::isfinite(scale)) return false;
        means(inner);
        source(inner,inside_[b],side?rhs:result.value);
        if(!side) result.scale=scale+std::log(weight(b));
        else combine(result.value,result.scale,rhs,scale,weight(b));
    }
    return true;
}

template<std::size_t Width>
template<bool Local>
CutTable<Local,double> DtlGraftWorkspace<Width>::score_x1(NodeId cut,unsigned lane,RejoinState* reuse) const {
    const auto parent=*tree_.nodes[cut].parent;
    const auto& arms=tree_.nodes[parent].children;
    const auto other=arms[arms[0]==cut?1:0];
    const auto child=[&](NodeId v){return v==parent?other:v;};
    auto anchor=tree_.root;
    // A parent of a valid target can itself lie outside the radius.
    constexpr unsigned char expand_children=1,inside_ball=2;
    CutTable<Local,unsigned char> expand;
    if constexpr(Local) {
        // Score both children of a visited parent. A target four
        // edges above the removed node still needs its own parent.
        anchor=parent;
        for(std::size_t i=0;i<=radius_ && tree_.nodes[anchor].parent;++i)
            anchor=*tree_.nodes[anchor].parent;
        const auto mark=[&](auto&& self,NodeId id,NodeId from,std::size_t distance)->void {
            const auto& node=tree_.nodes[id];
            expand[id]|=inside_ball;
            if(node.parent) expand[*node.parent]|=expand_children;
            if(distance==radius_) return;
            if(node.parent && *node.parent!=from) self(self,*node.parent,id,distance+1);
            for(auto c:node.children) if(c!=cut && c!=from) self(self,c,id,distance+1);
        };
        mark(mark,parent,parent,0);
        expand[*tree_.nodes[parent].parent]|=expand_children;
    }
    std::vector<InsideRow> path;
    auto down=[&]() -> DownRows<Local> {
        if constexpr(Local) return {inside_,{}};
        else {
            std::vector<const InsideRow*> rows;
            rows.reserve(inside_.size());
            for(const auto& r:inside_) rows.push_back(&r);
            std::size_t depth=0;
            for(auto v=parent;v!=anchor;v=*tree_.nodes[v].parent) ++depth;
            path.reserve(depth);
            return rows;
        }
    }();
    CutTable<Local,InsideRow> path_uncle;
    for (auto p=tree_.nodes[parent].parent;p;p=tree_.nodes[*p].parent) {
        const auto& pair=tree_.nodes[*p].children;
        auto changed=mixed<Local>(child(pair[0]),child(pair[1]),down,parent,other,lane,false,
                                  Local ? &path_uncle : nullptr);
        if constexpr(Local) down.path[*p]=std::move(changed);
        else {
            path.push_back(std::move(changed));
            down[*p]=&path.back();
        }
        if(*p==anchor) break;
    }
    CutTable<Local,double> scores;
    CutTable<Local,OutsideRow> outside;
    if constexpr(!Local) {
        scores.assign(inside_.size(),impossible);
        outside.resize(inside_.size());
    }
    if(anchor==tree_.root) outside[anchor]=root_;
    // An adjoint is used only for a parent and its internal children's
    // bypass terms. Release it as soon as all of those children ran.
    CutTable<Local,unsigned char> readers;
    if constexpr (Width==0 && !Local) readers.resize(inside_.size());
    const auto back=[&](const OutsideRow& w,const InsideRow& row,bool project=true) {
        OutsideRow o;
        outside_child(w,row,o,lane,project);
        return o;
    };
    const auto add=[&](OutsideRow& o,const OutsideRow& v,double factor) {
        combine(o.adjoint,o.scale,v.adjoint,v.scale,factor);
    };
    const auto dot=[&](const OutsideRow& w,const InsideRow& r,double minimum=0.) {
        if (!std::isfinite(w.scale+r.scale)) return impossible;
        double total=0;
        for (std::size_t i=0;i<count_;++i) total+=w.adjoint[i]*r.value[i];
        return total>minimum ? w.scale+r.scale+std::log(total) : impossible;
    };
    const auto logadd=[](double a,double b) {
        if (!std::isfinite(a)) return b;
        if (!std::isfinite(b)) return a;
        return std::max(a,b)+std::log1p(std::exp(-std::abs(a-b)));
    };
    // Each sibling rotation also needs the inner projection for a
    // grandchild bypass at the next level. Consume it there exactly once.
    CutTable<Local,OutsideRow> bypass;
    // A descendant's rotation uses a child joined to the cut. That
    // row is also the bypass score input at its sibling one level down.
    CutTable<Local,InsideRow> rotated;
    if constexpr (Width==0 && !Local) {
        bypass.resize(inside_.size());
        rotated.resize(inside_.size());
    }
    struct Pending {NodeId id,grandparent,uncle;};
    InsideRow rhs; rhs.value=row();
    // Two equal residual sister subtrees have corresponding scores
    // throughout. Track pairs until the first subtree has been visited.
    std::vector<std::pair<NodeId,NodeId>> mirrors;
    std::conditional_t<Width==0 && !Local,std::vector<double>,std::nullptr_t> shifts{};
    const auto mark_children=[&](const auto& pair,double shift) {
        shifts[pair[0]]=shift;
        if(shape_[pair[0]]==shape_[pair[1]]) mirrors.emplace_back(pair[1],pair[0]);
        else shifts[pair[1]]=shift;
    };
    const auto matched=[&](NodeId a,NodeId b,unsigned side) {
        const auto& x=tree_.nodes[a].children;
        const auto& y=tree_.nodes[b].children;
        return y[shape_[x[0]]==shape_[y[0]]?side:1-side];
    };
    CutTable<Local,InsideRow> leaves;
    if constexpr (Width==0 && !Local) leaves.resize(count_);
    std::vector<Pending> stack;
    if(anchor==tree_.root) stack.push_back({anchor,anchor,anchor});
    else {
        // The original incoming messages above the edited path are
        // valid. Seed both rotations bypassing the local root too.
        const auto g=*tree_.nodes[anchor].parent;
        const auto& pair=tree_.nodes[g].children;
        const auto uncle=pair[pair[0]==anchor?1:0];
        outside[anchor]=outside_[anchor];
        outside[g]=outside_[g];
        readers[g]=1;
        for(auto v:tree_.nodes[anchor].children) {
            const auto t=child(v);
            bypass[t]=back(outside[g],*down[t]);
            rotated[t]=join(*down[t],*down[cut],lane);
        }
        stack.push_back({anchor,g,uncle});
    }
    while (!stack.empty()) {
        auto [p,g,u]=stack.back();
        stack.pop_back();
        const auto& pair=tree_.nodes[p].children;
        if (pair.empty()) continue;
        const auto release=[&] {
            for(auto v:pair) rotated[child(v)]=InsideRow{};
            if(!readers[p]) outside[p].adjoint=Row{};
            if(p!=tree_.root && !--readers[g]) outside[g].adjoint=Row{};
        };
        // p is already scored. Below p, rotations that skip it depend
        // on g too. An unchanged subtree at g fixes all sibling and
        // child-uncle pairs. Each remaining step is nonnegative and
        // linear in this pair, so it preserves their common log bounds.
        if constexpr (Width==0 && !Local) if(reuse && p!=tree_.root && down[g]==&inside_[g] && tree_.nodes[p].parent==g) {
            if(const auto shift=x1_rejoin_shift(
                   outside[p].scale-outside_[p].scale,outside[p].adjoint,outside_[p].adjoint,
                   outside[g].scale-outside_[g].scale,outside[g].adjoint,outside_[g].adjoint,reuse->enclose)) {
                if(shifts.empty()) shifts.assign(inside_.size(),impossible);
                mark_children(pair,*shift);
                ++reuse->rejoins;
                for(auto v:pair) bypass[v].adjoint=Row{};
                release();
                continue;
            }
        }
        // Only ancestors of this cut have a different child pair.
        InsideRow recomputed;
        const auto& via2=Width==0 && down[p]==&inside_[p] ? direct_[p] :
            (recomputed=join(*down[child(pair[0])],*down[child(pair[1])],lane));
        const auto raw_dot=[&](const OutsideRow& w,const InsideRow& a,const InsideRow& b) {
            source(a,b,rhs.value);
            rhs.scale=a.scale+b.scale;
            return dot(w,rhs);
        };
        const auto common=raw_dot(outside[p],via2,*down[cut])+std::log(weight(cut));
        // Each residual grandchild has one uncle. An edited grandparent
        // already joined them in this order while rebuilding the path.
        const auto known_uncle=[&](NodeId s) -> const InsideRow* {
            if constexpr (Width==0) if(p!=anchor) {
                if(down[g]==&inside_[g]) return &uncle_[s];
                if constexpr(Local) return path_uncle.find(s);
            }
            return nullptr;
        };
        for (unsigned side=0;side<2;++side) {
            const auto t=child(pair[side]),s=child(pair[1-side]);
            if constexpr (Width==0 && !Local) {
                if(side && shape_[t]==shape_[s] && down[t]==&inside_[t] && down[s]==&inside_[s]) {
                    if(tree_.nodes[t].leaf()) scores[t]=scores[s];
                    else {
                        // The first side prepared the bypass messages for
                        // this side. Move them to the corresponding edges.
                        for(unsigned j=0;j<2;++j)
                            bypass[tree_.nodes[s].children[j]]=std::move(bypass[matched(s,t,j)]);
                        mirrors.emplace_back(t,s);
                    }
                    rotated[s]=InsideRow{};
                    bypass[s].adjoint=Row{};
                    continue;
                }
            }
            const auto& wp=outside[p];
            const auto& sib=*down[s];
            if constexpr (Local) if(!expand[t]) {
                // This side lies beyond the ball. Its opposite side
                // can still require projections for grandchild bypasses.
                if(expand[s]&expand_children) {
                    for(auto v:tree_.nodes[s].children) {
                        const auto b=child(v);
                        bypass[b]=back(wp,*down[b]);
                    }
                }
                continue;
            }
            // A terminal target does not need an adjoint for descendants.
            // Evaluate its inside row directly against each parent or
            // grandparent source, including the two bypass contributions.
            const bool leaf=tree_.nodes[t].leaf();
            if constexpr (Width==0) if(leaf || (Local && !(expand[t]&expand_children))) {
                // Only leaves can reuse the same-species cache. Internal
                // targets on the fringe have no visited descendants.
                InsideRow edge;
                auto& graft=leaf ? leaves[model_.gene_species[t]] : edge;
                if(graft.value.empty()) graft=mixed<Local>(cut,t,down,parent,other,lane);
                double total=raw_dot(wp,graft,sib)+std::log1p(-model_.eta);
                if (!tree_.nodes[s].leaf()) {
                    const auto& kids=tree_.nodes[s].children;
                    for(unsigned j=0;j<2;++j) {
                        const auto a=child(kids[j]),b=child(kids[1-j]);
                        bypass[b]=back(wp,*down[b]);
                        total=logadd(total,raw_dot(bypass[b],graft,*down[a])+std::log(weight(b)));
                    }
                }
                if(p!=tree_.root) {
                    total=logadd(total,raw_dot(bypass[s],graft,*down[u])+std::log(weight(s)));
                    bypass[s].adjoint=Row{};
                    InsideRow changed;
                    const auto* known=known_uncle(s);
                    const auto& other_side=known ? *known : (changed=join(sib,*down[u],lane));
                    total=logadd(total,raw_dot(outside[g],graft,other_side)+std::log(model_.eta/4.));
                }
                InsideRow from_root;
                const auto& via1=p!=tree_.root ? rotated[s] : (from_root=join(*down[cut],sib,lane));
                const auto skip=logadd(raw_dot(wp,via1,*down[t])+std::log(weight(t)),common);
                scores[t]=logadd(total,skip)+label_factor_;
                continue;
            }
            // A new graft is always internal. Only internal targets
            // have descendants which need an adjoint on the residual tree.
            // Combine the direct and bypass sources before the common
            // inverse transpose. Nested child contributions still need
            // their own projection before entering this level.
            auto incoming=back(wp,sib,false);
            incoming.scale+=std::log1p(-model_.eta);
            if (!tree_.nodes[s].leaf()) {
                const auto& kids=tree_.nodes[s].children;
                for (unsigned j=0;j<2;++j) {
                    const auto a=child(kids[j]),b=child(kids[1-j]);
                    if constexpr (Width==0) {
                        bypass[b]=back(wp,*down[b]);
                        add(incoming,back(bypass[b],*down[a],false),weight(b));
                    } else add(incoming,back(back(wp,*down[b]),*down[a],false),weight(b));
                }
            }
            if (p!=tree_.root) {
                // Rotating p at its parent skips the entire F_p row.
                if constexpr (Width==0) {
                    add(incoming,back(bypass[s],*down[u],false),weight(s));
                    bypass[s].adjoint=Row{};
                } else add(incoming,back(back(outside[g],sib),*down[u],false),weight(s));
                if(const auto* known=known_uncle(s))
                    add(incoming,back(outside[g],*known,false),model_.eta/4.);
                else add(incoming,back(outside[g],join(sib,*down[u],lane),false),model_.eta/4.);
            }
            auto& projected=outside[t];
            multiply(incoming.adjoint,projected.adjoint,true,lane);
            projected.scale=incoming.scale+normalize(projected.adjoint);
            if (!tree_.nodes[t].leaf() && (!Local || (expand[t]&expand_children))) {
                stack.push_back({t,p,s});
                if constexpr (Width==0) ++readers[p];
            }
            const auto graft=mixed<Local>(cut,t,down,parent,other,lane,true,&rotated);
            // Score by combining the ordinary graft and the two terms
            // that bypass it when p rotates through its new child.
            const auto& tip=*down[cut];
            const auto& target=*down[t];
            InsideRow from_root;
            const auto& via1=Width==0 && p!=tree_.root ? rotated[s] : (from_root=join(tip,sib,lane));

            const auto skip=logadd(raw_dot(wp,via1,target)+std::log(weight(t)),
                                   common);
            scores[t]=logadd(dot(projected,graft),skip)+label_factor_;
        }
        if constexpr (Width==0) release();
    }
    if constexpr (Width==0 && !Local) if(!shifts.empty()) {
        // Propagate a single shift to strict descendants. No reused
        // message participates in another rejoin test.
        for(auto it=order_.rbegin();it!=order_.rend();++it)
            if(shifts[*it]!=impossible && !tree_.nodes[*it].leaf())
                mark_children(tree_.nodes[*it].children,shifts[*it]);
        // Only rotations internal to the cut still require solves. Visit
        // like shapes together so a single pair of solves can serve all
        // identical targets, each with its own original outside weights.
        const bool leaf=tree_.nodes[cut].leaf();
        InsideRow inner,sum;
        if(!leaf) {inner.value=row();inner.means=row();sum.value=row();}
        auto last=tree_.root;
        std::size_t filled=0;
        // Leave headroom for underflow in either order of evaluation.
        constexpr double minimum_dot=1.e-100;
        for(auto [t,group]:by_shape_) {
            if(shifts[t]==impossible) continue;
            const auto& r=targets_[t];
            auto total=dot(leaf?r.leaf:r.internal,inside_[cut],minimum_dot);
            if(!std::isfinite(total)) return {};
            if(!leaf) {
                if(group!=last) {
                    if(!cut_rotations(cut,t,lane,sum,inner,rhs.value)) return {};
                    last=group;
                }
                const auto term=dot(outside_[t],sum,minimum_dot);
                if(!std::isfinite(term)) return {};
                total=logadd(total,term);
            }
            scores[t]=total+shifts[t]+label_factor_;
            if(!std::isfinite(scores[t])) return {};
            ++filled;
        }
        reuse->targets+=filled;
    }
    if constexpr (Width==0 && !Local) while(!mirrors.empty()) {
        const auto [dst,src]=mirrors.back();
        mirrors.pop_back();
        scores[dst]=scores[src];
        if(!tree_.nodes[dst].leaf())
            for(unsigned j=0;j<2;++j)
                mirrors.emplace_back(tree_.nodes[dst].children[j],matched(dst,src,j));
    }
    return scores;
}

template<std::size_t Width>
std::vector<double> DtlGraftWorkspace<Width>::score_cut(NodeId cut, unsigned lane,RejoinState& reuse) const {
    if (model_.eta>0) {
        if constexpr (Width==0) if(!targets_.empty()) {
            auto scores=score_x1<false>(cut,lane,&reuse);
            if(!scores.empty()) return scores;
            // A degenerate projection or tiny dot invalidates the whole
            // attempt. Retry after releasing all scratch for this cut.
            reuse={};
        }
        return score_x1<false>(cut,lane,nullptr);
    }
    const auto parent = *tree_.nodes[cut].parent;
    const auto& arms = tree_.nodes[parent].children;
    const auto sibling = arms[arms[0] == cut ? 1 : 0];
    auto child = [&](NodeId id) { return id == parent ? sibling : id; };
    NodeId anchor = tree_.root;
    std::vector<unsigned char> needed;
    if (radius_) {
        // All legal targets lie within this many edges of the old cut parent.
        // The original outside row at their common ancestor remains valid.
        anchor = parent;
        for (std::size_t step = 0; step < radius_ && tree_.nodes[anchor].parent; ++step)
            anchor = *tree_.nodes[anchor].parent;
        needed.resize(tree_.nodes.size());
        auto visit = [&](auto&& self, NodeId id, NodeId from, std::size_t distance) -> void {
            needed[id] = 1;
            if (distance == radius_)
                return;
            const auto& n = tree_.nodes[id];
            if (n.parent && *n.parent != from)
                self(self, *n.parent, id, distance + 1);
            for (auto c : n.children)
                if (c != from && c != cut)
                    self(self, c, id, distance + 1);
        };
        visit(visit, parent, parent, 0);
    }
    // Only ancestors of the suppressed cut parent need new inside rows.
    std::vector<const InsideRow*> down;
    down.reserve(inside_.size());
    for (const auto& row : inside_)
        down.push_back(&row);
    std::vector<InsideRow> path;
    std::size_t depth = 0;
    for (auto p = parent; p != anchor; p = *tree_.nodes[p].parent)
        ++depth;
    path.reserve(depth);
    for (auto p = tree_.nodes[parent].parent; p; p = tree_.nodes[*p].parent) {
        const auto& c = tree_.nodes[*p].children;
        path.push_back(join(*down[child(c[0])], *down[child(c[1])], lane));
        down[*p] = &path.back();
        if (*p == anchor)
            break;
    }
    std::vector<double> logs(tree_.nodes.size(), impossible);
    // Keep only the active outside path; gene trees may be highly unbalanced.
    std::vector<std::pair<NodeId, OutsideRow>> pending;
    pending.emplace_back(anchor, radius_ ? outside_[anchor] : root_);
    auto rhs=row();
    while (!pending.empty()) {
        auto [id, above] = std::move(pending.back());
        pending.pop_back();
        source(inside_[cut], *down[id], rhs);
        // The outside weights already include the solve at the graft node.
        double dot = 0;
        for (std::size_t i = 0; i < count_; ++i)
            dot += above.adjoint[i] * rhs[i];
        if (dot > 0 && std::isnormal(dot))
            logs[id] = above.scale + inside_[cut].scale + down[id]->scale + std::log(dot) + label_factor_;
        const auto& c = tree_.nodes[id].children;
        if (!c.empty()) {
            const auto l = child(c[0]), r = child(c[1]);
            if (!radius_ || needed[r]) {
                pending.emplace_back();
                pending.back().first = r;
                outside_child(above, *down[l], pending.back().second, lane);
            }
            if (!radius_ || needed[l]) {
                pending.emplace_back();
                pending.back().first = l;
                outside_child(above, *down[r], pending.back().second, lane);
            }
        }
    }
    return logs;
}
template<std::size_t Width>
std::optional<ReconciliationScore> DtlGraftWorkspace<Width>::score(NodeId cut, NodeId target,
                                                                        std::size_t remaining) {
    if (CpuBudget::expired())
        return {};
    if (disabled_) {
        ReconciliationScore result;
        result.log_likelihood = impossible;
        return result;
    }
    const auto answer=[&](double value) {
        timing_count(TimingCounter::dtl_graft_scores);
        ReconciliationScore result;
        result.log_unconditional=value;
        result.log_ascertainment_correction=model_.ascertainment;
        result.log_likelihood=result.log_unconditional+model_.ascertainment;
        return result;
    };
    if constexpr (Width==0) if(!radius_ && model_.eta>0) {
        const auto id=representative(cut);
        if(id!=cut) target=equivalent_.target(cut,target);
        cut=id;
        if(const auto* old=equivalent_.lookup(id)) return answer((*old)[target]);
    }
    const bool local=Width==0 && radius_==4 && model_.eta>0;
    auto found = std::find(cuts_.begin() + first_cut_, cuts_.begin() + first_cut_ + ready_, cut);
    if (found == cuts_.begin() + first_cut_ + ready_) {
        TimingScope phase(TimingPhase::dtl_graft_scoring);
        found = std::find(cuts_.begin(), cuts_.end(), cut);
        if (found == cuts_.end())
            throw std::logic_error("Ineligible DTL cut");
        // NNI uses this same workspace. Defer the extra pass until an
        // unrestricted SPR scan can afford at least eight full cuts.
        if constexpr (Width==0) if(model_.allow_rejoin && remaining/inside_.size()>=8) {
            try {
                if(!prepare_rejoins()) return {};
            } catch(const Error& error) {
                if(error.code()!=ExitCode::numerical) throw;
            } catch(const std::bad_alloc&) {
                // The ordinary factored workspace remains usable.
            }
            model_.allow_rejoin=false;
            if(CpuBudget::expired()) return {};
        }
        if constexpr (Width==0) if(!radius_ && model_.eta>0)
            for(std::size_t j=0;j<ready_;++j) equivalent_.retain(cuts_[first_cut_+j],scores_[j]);
        first_cut_ = static_cast<std::size_t>(found - cuts_.begin());
        ready_ = 0;
        // A binary radius-four ball has at most 46 nodes. Work
        // per cut is bounded independently of the full tree size.
        const auto size=local ? std::size_t{46} : tree_.nodes.size();
        // Across local cuts the number of targets and legal rotations
        // varies. Share a window while keeping solver scratch per lane.
        const auto window=graft_window(workers_,local);
        const auto count = std::min({window, cuts_.size() - first_cut_,
                           std::max(std::size_t(1), remaining / size)});
        timing_count(TimingCounter::dtl_graft_cuts, count);
        const auto lanes=static_cast<unsigned>(std::min<std::size_t>(workers_,count));
        if (auto* session = TimingSession::current())
            session->note_concurrency(lanes);
        if(local) local_scores_.resize(count);
        else scores_.resize(count);
        try {
            std::array<RejoinState,max_graft_lanes> reuse{};
            // Only the caller sees the thread-local budgets. Reference rows
            // already require unrestricted factored X1 with positive transfer.
            if constexpr (Width==0) if(large_rejoins_ && !targets_.empty() &&
                !MemoryBudget::current() && !CpuBudget::cpu_limited() && !CpuBudget::wall_remaining())
                for(auto& r:reuse) r.enclose=true;
            std::atomic<std::size_t> next{lanes};
            const auto work=[&](unsigned lane) {
                std::size_t index=lane;
                do {
                    const auto id=cuts_[first_cut_+index];
                    if(!local) scores_[index]=score_cut(id,lane,reuse[lane]);
                    else if constexpr (Width==0) local_scores_[index]=score_x1<true>(id,lane,nullptr);
                    if(count==lanes) return;
                    // The submitting thread owns the clock. Do not
                    // publish a partially populated set of scores.
                    if(!lane && CpuBudget::expired()) {
                        next.store(count,std::memory_order_relaxed);
                        return;
                    }
                    index=next.fetch_add(1,std::memory_order_relaxed);
                } while(index<count);
            };
            std::vector<std::future<void>> tasks;
            for(unsigned lane=1;lane<lanes;++lane)
                tasks.push_back(std::async(std::launch::async,work,lane));
            work(0);
            for(auto& task:tasks) task.get();
            if(count>lanes && CpuBudget::expired()) return {};
            if constexpr (Width==0) if(!targets_.empty()) for(const auto& r:reuse) {
                timing_count(TimingCounter::dtl_graft_rejoins,r.rejoins);
                timing_count(TimingCounter::dtl_graft_reused_targets,r.targets);
            }
        } catch (const Error& error) {
            if (error.code()!=ExitCode::numerical) throw;
            // One failed factored block invalidates this optional scorer.
            // The cursor evaluates this and subsequent moves normally.
            disabled_=true;
            ReconciliationScore result;
            result.log_likelihood=impossible;
            return result;
        }
        // Publish only fully populated cuts. A retry rebuilds an interrupted batch.
        ready_ = count;
    }
    const auto index=static_cast<std::size_t>(found-cuts_.begin())-first_cut_;
    if(local) {
        const auto* value=local_scores_[index].find(target);
        return answer(value ? *value : impossible);
    }
    return answer(scores_[index][target]);
}
} // namespace

bool DtlGraftLikelihood::workspace_fits(const Tree& tree, std::size_t states, unsigned workers, std::size_t radius,
                                       std::size_t budget,DtlGraftModel& model) {
    const auto* factor=model.factor;
    const bool x1=model.eta>0;
    auto charge = [&](std::size_t count, std::size_t bytes) {
        if (count>budget/bytes) return false;
        budget-=count*bytes;
        return true;
    };
    const auto nodes=tree.nodes.size();
    const auto lanes=graft_lanes(workers,factor && x1);
    // Account for metadata, scores, solver scratch and allocator overhead
    // before considering the larger rows and the two optional dense matrices.
    if (!charge(1,1024*1024) || !charge(nodes,256+lanes*64) || !charge(states,128+lanes*64)) return false;
    if (factor && !charge(lanes,factor->working_memory_bytes())) return false;
    if (!factor && !charge(states,states*2*sizeof(double))) return false;
    const auto width=factor ? states : states<=small_max_states ? small_max_states : states<=255 ? 255 : dense_max_states;
    const auto row_bytes=width*sizeof(double)+64;
    if (!charge(nodes,(radius ? 3 : 2)*row_bytes)) return false;

    std::size_t depth=2*radius+(x1?2:0);
    if (!radius) {
        std::vector<std::size_t> heights(nodes);
        for (const auto id:postorder(tree))
            for (const auto child:tree.nodes[id].children)
                heights[id]=std::max(heights[id],heights[child]+1);
        depth=heights[tree.root];
    }
    // The changed inside path uses two rows per level. During growth the
    // DFS frontier can hold its old and new buffers at the same time.
    // A dense X1 lane retains one adjoint per node. On the factored
    // path, outside and bypass vectors live along the pending DFS path.
    // Each unvisited branch can retain its sibling and both bypass rows.
    if(x1) {
        if(factor) {
            // Keep the same conservative admission for local cuts. The
            // metadata allowance covers the compact tables and score keys.
            // At most 16 parents expand (2+4+8 neighbors and two higher
            // ancestors). Even retaining all projections takes at most
            // 18 outside, 66 bypass and 64 rotated rows. Each of five
            // ancestors adds at most five inside pairs (its own and four
            // child-uncle joins), for 198 of the 224 scratch rows below.
            const auto extra=graft_window(lanes,radius==4)-lanes;
            if(extra && !charge(nodes,extra*sizeof(double))) return false;
            if(!charge(lanes*states,4*sizeof(double))) return false;
            // Only species represented by a target leaf receive two
            // full rows. Unrestricted cuts also index every species node.
            const auto leaves=std::min((nodes+1)/2,(states+1)/2);
            if(!charge(lanes*states,64) || !charge(lanes*leaves,2*row_bytes)) return false;
            if(!charge(nodes,224+CutEquivalence::limit*(sizeof(double)+sizeof(NodeId)))) return false;
            if(!charge(nodes,4*row_bytes+lanes*224) || !charge(lanes*(11*depth+48),row_bytes)) return false;
        } else if(!charge(nodes,lanes*(row_bytes+64)) || !charge(lanes*48,row_bytes)) return false;
    }
    if(!charge(lanes*(5*depth+16),row_bytes)) return false;
    // Keep the ordinary workspace when the optional reference adjoint,
    // two target rows, traversal order and per-lane shifts and rotation
    // scratch do not fit.
    model.allow_rejoin=factor && x1 && !radius && nodes>=512 && model.eta<.95 && std::isnormal(model.eta/4.) &&
        charge(nodes,3*row_bytes+2*sizeof(NodeId)+lanes*sizeof(double)) && charge(lanes,4*row_bytes);
    return true;
}

std::unique_ptr<DtlGraftLikelihood> DtlGraftLikelihood::build(const Tree& tree, DtlGraftModel model,
                                                            unsigned workers, std::size_t radius) {
    if (model.factor)
        return std::make_unique<DtlGraftWorkspace<0>>(tree, std::move(model), workers, radius);
    if (model.origin.size() <= small_max_states)
        return std::make_unique<DtlGraftWorkspace<small_max_states>>(tree, std::move(model), workers, radius);
    if (model.origin.size() <= 255)
        return std::make_unique<DtlGraftWorkspace<255>>(tree, std::move(model), workers, radius);
    return std::make_unique<DtlGraftWorkspace<dense_max_states>>(tree, std::move(model), workers, radius);
}
}
