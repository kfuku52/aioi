#include "aioi/search.hpp"
#include "spr_clade.hpp"
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/detail/tip_spr.hpp"
#include "aioi/detail/zero_length_spr.hpp"
#include <array>
#include <bit>
#include <numeric>
#include "aioi/error.hpp"
#include "aioi/timing.hpp"
#include <algorithm>
#include <limits>
#include <stdexcept>

namespace aioi {
namespace {
std::vector<NodeId> ordered_tips(const Tree& tree,const Patterns& patterns) {
    std::vector<NodeId> tips;
    tips.reserve(patterns.taxa.size());
    for(NodeId id=0;id<tree.nodes.size();++id) if(tree.nodes[id].leaf()) tips.push_back(id);
    std::sort(tips.begin(),tips.end(),[&](NodeId a,NodeId b){return tree.nodes[a].label<tree.nodes[b].label;});
    if(tips.size()!=patterns.taxa.size()) invalid("SPR probe requires the complete alignment");
    for(std::size_t i=0;i<tips.size();++i)
        if(tree.nodes[tips[i]].label!=patterns.taxa[i]) invalid("SPR probe tip and alignment labels differ");

    return tips;
}
}
std::vector<detail::DistanceSprProposal> detail::propose_tip_spr(const Tree& tree,const Patterns& patterns) {
    const auto tips=ordered_tips(tree,patterns);
    std::vector<std::size_t> rank(tips.size());
    std::iota(rank.begin(),rank.end(),0);
    const auto count=std::min<std::size_t>(4,rank.size());
    std::partial_sort(rank.begin(),rank.begin()+count,rank.end(),[&](auto a,auto b) {
        auto x=tree.nodes[tips[a]].length.value_or(0),y=tree.nodes[tips[b]].length.value_or(0);
        return x!=y?x>y:a<b;
    });
    struct Counts {double overlap=0,differences=0;};
    std::vector<Counts> counts(tips.size());
    const double sites=std::accumulate(patterns.weights.begin(),patterns.weights.end(),0.);
    std::vector<DistanceSprProposal> proposals;
    for(std::size_t q=0;q<count;++q) {
        const auto query=rank[q];
        std::fill(counts.begin(),counts.end(),Counts{});
        for(std::size_t site=0;site<patterns.masks.size();++site) {
            if(site%32==0 && CpuBudget::expired()) return proposals;
            const auto& masks=patterns.masks[site];
            if(!std::has_single_bit(masks[query])) continue;
            const auto weight=patterns.weights[site];
            for(std::size_t j=0;j<tips.size();++j) {
                if(!std::has_single_bit(masks[j])) continue;
                counts[j].overlap+=weight;
                if(masks[query]!=masks[j]) counts[j].differences+=weight;
            }
        }
        double best=std::numeric_limits<double>::infinity();
        std::size_t nearest=query;
        for(std::size_t j=0;j<tips.size();++j) {
            if(j==query || counts[j].overlap==0 || counts[j].overlap*2<sites) continue;
            const double distance=counts[j].differences/counts[j].overlap;
            if(distance<best) {best=distance;nearest=j;}
        }
        if(nearest!=query) proposals.push_back({{tips[query],tips[nearest]},best*.5});
    }
    return proposals;
}

std::vector<detail::DistanceSprProposal> detail::propose_clade_spr(const Tree& tree,const Patterns& patterns) {
    struct Summary {
        std::size_t size=0;
        std::size_t first_tip=0;
        double height=0;
    };
    const auto tips=ordered_tips(tree,patterns);
    std::vector<Summary> info(tree.nodes.size());
    for(std::size_t i=0;i<tips.size();++i) info[tips[i]]={1,i,0};
    std::vector<NodeId> eligible;
    for(NodeId id:postorder(tree)) {
        const auto& node=tree.nodes[id];
        if(node.leaf()) continue;
        auto& summary=info[id];
        summary.first_tip=tips.size();
        for(NodeId child:node.children) {
            const auto& below=info[child];
            summary.size+=below.size;
            summary.first_tip=std::min(summary.first_tip,below.first_tip);
            summary.height+=(below.height+tree.nodes[child].length.value_or(.1))*static_cast<double>(below.size);
        }
        summary.height/=static_cast<double>(summary.size);
        if(summary.size<=8 && node.parent && *node.parent!=tree.root) eligible.push_back(id);
    }
    if(eligible.empty()) return {};
    const auto length=[&](NodeId id){return tree.nodes[id].length.value_or(.1);};
    auto middle=eligible.begin()+static_cast<std::ptrdiff_t>(eligible.size()/2);
    std::nth_element(eligible.begin(),middle,eligible.end(),[&](NodeId a,NodeId b){return length(a)<length(b);});
    const double minimum=3*length(*middle);
    std::erase_if(eligible,[&](NodeId id){return length(id)<=minimum;});
    const auto count=std::min<std::size_t>(4,eligible.size());
    std::partial_sort(eligible.begin(),eligible.begin()+count,eligible.end(),[&](NodeId a,NodeId b) {
        if(length(a)!=length(b)) return length(a)>length(b);
        if(info[a].first_tip!=info[b].first_tip) return info[a].first_tip<info[b].first_tip;
        return info[a].size<info[b].size;
    });
    eligible.resize(count);
    const auto sites=std::accumulate(patterns.weights.begin(),patterns.weights.end(),0.);
    struct Counts {double overlap=0,mismatch=0;};
    if(eligible.empty()) return {};
    std::vector<Counts> counts(tips.size());
    std::vector<DistanceSprProposal> proposals;
    for(NodeId cut:eligible) {
        std::vector<std::size_t> members;
        auto visit=[&](auto&& self,NodeId id)->void {
            if(tree.nodes[id].leaf()) members.push_back(info[id].first_tip);
            else for(NodeId child:tree.nodes[id].children) self(self,child);
        };
        visit(visit,cut);
        std::fill(counts.begin(),counts.end(),Counts{});
        for(std::size_t site=0;site<patterns.masks.size();++site) {
            if(site%32==0 && CpuBudget::expired()) return proposals;
            const auto& masks=patterns.masks[site];
            std::array<unsigned char,64> frequency{};
            unsigned observed=0;
            for(auto i:members) if(std::has_single_bit(masks[i])) {
                ++frequency[std::countr_zero(masks[i])];++observed;
            }
            if(!observed) continue;
            const double weight=patterns.weights[site];
            for(std::size_t j=0;j<tips.size();++j) if(std::has_single_bit(masks[j])) {
                counts[j].overlap+=weight*observed;
                counts[j].mismatch+=weight*(observed-frequency[std::countr_zero(masks[j])]);
            }
        }
        for(auto i:members) counts[i].overlap=0;
        double best=std::numeric_limits<double>::infinity();
        NodeId target=tree.root;
        for(std::size_t j=0;j<tips.size();++j) {
            const auto& value=counts[j];
            if(value.overlap==0 || value.overlap*2<sites*static_cast<double>(members.size())) continue;
            const double distance=value.mismatch/value.overlap;
            if(distance<best) {best=distance;target=tips[j];}
        }
        if(target==tree.root) continue;
        auto ancestor=[&](NodeId a,NodeId b) {
            while(b!=a && tree.nodes[b].parent) b=*tree.nodes[b].parent;
            return a==b;
        };
        const double stem=std::max(0.,best*.5-info[cut].height);
        for(NodeId edge:{target,*tree.nodes[target].parent}) {
            if(edge==tree.root || tree.nodes[cut].parent==tree.nodes[edge].parent ||
               ancestor(cut,edge) || ancestor(edge,cut)) continue;
            proposals.push_back({{cut,edge},stem});
        }
    }
    return proposals;
}

namespace {
void regraft(Tree& tree,NodeId u,NodeId p,NodeId g,NodeId v,NodeId w) {
    for(auto& child:tree.nodes[g].children) if(child==p) child=v;
    tree.nodes[v].parent=g;tree.nodes[v].length=tree.nodes[v].length.value_or(.1)+tree.nodes[p].length.value_or(.1);
    const auto parent=*tree.nodes[w].parent;
    for(auto& child:tree.nodes[parent].children) if(child==w) child=p;
    const double length=tree.nodes[w].length.value_or(.1);
    tree.nodes[p].parent=parent;tree.nodes[p].length=length*.5;tree.nodes[p].children={u,w};
    tree.nodes[u].parent=p;tree.nodes[w].parent=p;tree.nodes[w].length=length*.5;
}
}
void detail::ZeroLengthSpr::prepare_components() {
    if(!top_.empty()) return;
    const auto order=postorder(tree_);
    top_.resize(tree_.nodes.size());
    for(auto it=order.rbegin();it!=order.rend();++it) {
        const auto id=*it;
        top_[id]=id==tree_.root || !zero(id) ? id : top_[*tree_.nodes[id].parent];
    }
}

void detail::ZeroLengthSpr::prepare_masks() {
    // A zero edge has the identity transition in every rate category.
    // Intersect only observations connected to the node by zero edges.
    const auto n=patterns_.masks.size();
    masks_.assign(tree_.nodes.size()*n,~std::uint64_t{0});
    for(auto id:postorder(tree_)) {
        const auto& node=tree_.nodes[id];
        auto* row=masks_.data()+id*n;
        if(node.leaf()) {
            const auto& taxa=patterns_.taxa;
            const auto i=std::lower_bound(taxa.begin(),taxa.end(),node.label)-taxa.begin();
            for(std::size_t j=0;j<n;++j) row[j]=patterns_.masks[j][static_cast<std::size_t>(i)];
        } else for(auto child:node.children) if(zero(child)) {
            const auto* from=masks_.data()+child*n;
            for(std::size_t j=0;j<n;++j) row[j]&=from[j];
        }
    }
}

bool detail::ZeroLengthSpr::impossible(SprMove move) {
    // Suppression preserves every zero path between remaining tips. The cut
    // keeps its stem and splitting the target edge halves its length. If both
    // are zero, the target component and the cut's zero descendants must
    // agree at every observed site. The original sibling is a special case
    // because suppression may lengthen its edge before the split.
    if(!zero(move.pruned) || !zero(move.target) ||
       tree_.nodes[move.target].parent==tree_.nodes[move.pruned].parent) return false;
    const auto n=patterns_.masks.size();
    constexpr std::size_t max_bytes=64u*1024*1024;
    if(!n || n>max_bytes/sizeof(std::uint64_t)/tree_.nodes.size()) return false;
    prepare_components();
    if(top_[move.pruned]==top_[move.target]) return false;
    if(masks_.empty()) prepare_masks();
    const auto* x=masks_.data()+move.pruned*n;
    const auto* y=masks_.data()+top_[move.target]*n;
    for(std::size_t j=0;j<n;++j)
        if(!(x[j]&y[j]) && patterns_.weights[j]>0.) return true;
    return false;
}

bool detail::ZeroLengthSpr::same_component(SprMove move) {
    // Reassociating products on a connected set of zero edges leaves all
    // incident positive edges (including the cut stem) unchanged.
    const auto parent=*tree_.nodes[move.pruned].parent;
    if(!zero(move.target) || !zero(parent)) return false;
    prepare_components();
    return top_[parent]==top_[move.target];
}

void apply_spr(Tree& tree,SprMove move) {
    const auto u=move.pruned,w=move.target;
    if(u>=tree.nodes.size()||w>=tree.nodes.size()||u==tree.root||!tree.nodes[u].parent) invalid("Invalid SPR move");
    const auto p=*tree.nodes[u].parent;
    if(p==tree.root||tree.nodes[p].children.size()!=2||!tree.nodes[p].parent) invalid("Invalid SPR prune parent");
    const auto g=*tree.nodes[p].parent,v=tree.nodes[p].children[tree.nodes[p].children[0]==u?1:0];
    if(w==tree.root||w==p) invalid("Invalid SPR target");
    for(auto id=w;;) {if(id==u) invalid("SPR target belongs to the pruned subtree");if(!tree.nodes[id].parent) break;id=*tree.nodes[id].parent;}
    regraft(tree,u,p,g,v,w);
}
struct SprCandidates::Impl {
    Impl(const Tree&,std::size_t,std::uint64_t);
    bool next(bool defer=false);
    bool deferred_=false;
    void apply(NodeId u,NodeId p,NodeId g,NodeId v,NodeId w);
    void ensure_tree();
    void defer() {traversal_.invalidate();deferred_=true;}
    detail::CandidateTraversal traversal_;
    using ShapeKey=std::array<std::uint64_t,3>;
    struct ShapeHash {std::uint64_t mask=~std::uint64_t{0};std::size_t operator()(const ShapeKey&) const noexcept;};
    Tree source_,candidate_;
    std::vector<NodeId> order_,pending_;
    std::vector<std::size_t> order_rank_,targets_;
    std::vector<std::size_t> subtree_begin_;
    std::vector<std::size_t> distance_;
    // SPR preserves child counts and labels. The immutable source owns
    // pre-move fields; retain only the bounded set of edited NodeIds.
    std::array<NodeId,6> undo_{};
    std::size_t undo_size_=0;
    std::vector<ShapeKey> dependencies_;
    std::vector<std::uint64_t> tokens_,leaves_;
    std::unordered_map<ShapeKey,std::uint64_t,ShapeHash> shapes_;
    std::unordered_set<std::uint64_t> visited_;
    // On a uniquely labelled binary tree, only one-edge (NNI) changes can
    // arise from two different cuts. Record their single added clade.
    bool unique_binary_=false;
    std::unordered_set<ShapeKey,ShapeHash> nni_clades_;
    std::uint64_t next_token_=1;
    std::size_t radius_,cut_=0,target_=0;
    bool ready_=false;
    SprMove move_;
    std::uint64_t shape();
    std::optional<ShapeKey> adjacent_clade(NodeId cut,NodeId parent,NodeId grandparent,NodeId sibling,NodeId target) const noexcept;
    bool new_binary_neighbor(NodeId cut,NodeId parent,NodeId grandparent,NodeId sibling,NodeId target);
    // The caller has already excluded the root, suppressed edges and
    // pruned subtree at target_. Adjacent NNI moves must still pass
    // through exact clade interning, in their original order.
    template<class Rank>
    std::size_t distinct_end(NodeId cut,NodeId grandparent,NodeId sibling,NodeId target,
                             std::size_t room,Rank rank) const {
        const auto& nodes=source_.nodes;
        if(target==grandparent || nodes[target].parent==grandparent || nodes[target].parent==sibling)
            return target_;
        auto last=target_+std::min(room,order_.size()-1-target_);
        const auto stop=[&](std::size_t i){if(i>target_) last=std::min(last,i);};
        stop(subtree_begin_[cut]);
        stop(rank(sibling));
        stop(rank(grandparent));
        for(auto id:nodes[grandparent].children) stop(rank(id));
        for(auto id:nodes[sibling].children) stop(rank(id));
        return last;
    }
    void rollback();
};
std::size_t SprCandidates::Impl::ShapeHash::operator()(const ShapeKey& key) const noexcept {
    std::size_t hash=0;
    for(auto value:key) hash^=std::hash<std::uint64_t>{}(value)+0x9e3779b97f4a7c15ULL+(hash<<6)+(hash>>2);
    return hash&mask;
}
SprCandidates::Impl::Impl(const Tree& tree,std::size_t radius,std::uint64_t fingerprint_mask):source_(tree),candidate_(tree),
    order_(postorder(tree)),subtree_begin_(tree.nodes.size()),
    distance_(radius?tree.nodes.size():0,tree.nodes.size()),
    shapes_(0,ShapeHash{fingerprint_mask}),nni_clades_(0,ShapeHash{fingerprint_mask}),radius_(radius) {
    TimingScope timing(TimingPhase::spr_generation);
    std::unordered_map<std::string,std::uint64_t> labels;
    for(auto id:order_) if(tree.nodes[id].leaf()) {
        if(labels.emplace(tree.nodes[id].label,next_token_).second) ++next_token_;
    }
    unique_binary_=labels.size()==(order_.size()+1)/2&&std::all_of(order_.begin(),order_.end(),[&](NodeId id) {
        return tree.nodes[id].leaf()||tree.nodes[id].children.size()==2;
    });
    if(radius_ || unique_binary_) order_rank_.resize(tree.nodes.size());
    for(std::size_t i=0;i<order_.size();++i) {
        const auto id=order_[i];
        if(!order_rank_.empty()) order_rank_[id]=i;
        const auto& children=tree.nodes[id].children;
        subtree_begin_[id]=children.empty()?i:subtree_begin_[children.front()];
    }
    // Unique binary cursors never build canonical subtree tokens.
    if(!unique_binary_) {
        dependencies_.resize(tree.nodes.size());
        tokens_.resize(tree.nodes.size());
        leaves_.resize(tree.nodes.size());
        for(auto id:order_) if(tree.nodes[id].leaf()) leaves_[id]=labels.at(tree.nodes[id].label);
        visited_.insert(shape());
    }
}
std::optional<SprCandidates::Impl::ShapeKey> SprCandidates::Impl::adjacent_clade(
        NodeId cut,NodeId parent,NodeId grandparent,NodeId sibling,NodeId target) const noexcept {
    // Suppress the original cut parent. In the remaining tree the old and
    // new graft edges can coincide after a *different* cut only when both
    // meet the parent suppressed by that cut. All nonadjacent grafts are unique.
    NodeId a=cut,b=target;
    if(target==grandparent) {
        // Moving above the grandparent joins the two subtrees left behind.
        const auto& children=source_.nodes[grandparent].children;
        a=sibling;b=children[children[0]==parent?1:0];
    } else {
        const auto target_parent=*source_.nodes[target].parent;
        if(target_parent!=sibling&&target_parent!=grandparent) return std::nullopt;
    }
    // The two original subtrees forming the single new clade identify this
    // NNI exactly in a tree with distinct tip labels, irrespective of the cut.
    return ShapeKey{std::min(a,b),std::max(a,b),0};
}
bool SprCandidates::Impl::new_binary_neighbor(NodeId cut,NodeId parent,NodeId grandparent,NodeId sibling,NodeId target) {
    if(target==sibling) return false;
    const auto key=adjacent_clade(cut,parent,grandparent,sibling,target);
    return !key || nni_clades_.insert(*key).second;
}
std::uint64_t SprCandidates::Impl::shape() {
    // After initial interning, only edited nodes and their current ancestors
    // can have different shapes. The frontier follows exact postorder, so new
    // intern tokens and visited-candidate ordering stay identical.
    std::vector<NodeId> initial;
    std::span<const NodeId> order;
    if(!tokens_[candidate_.root]) {initial=postorder(candidate_);order=initial;}
    else {traversal_.prepare(candidate_);order=traversal_.changed_;}
    for(auto id:order) {
        const auto& node=candidate_.nodes[id];
        if(node.leaf()) {tokens_[id]=leaves_[id];continue;}
        if(node.children.size()>3) unsupported("SPR canonical topology requires binary tree or degree-three root");
        ShapeKey key{};
        for(std::size_t i=0;i<node.children.size();++i) key[i]=tokens_[node.children[i]];
        std::sort(key.begin(),key.end());
        if(tokens_[id]&&dependencies_[id]==key) continue;
        if(next_token_==std::numeric_limits<std::uint64_t>::max()) throw Error(ExitCode::resource,"SPR topology token space exhausted");
        const auto [entry,inserted]=shapes_.emplace(key,next_token_);
        if(inserted) ++next_token_;
        tokens_[id]=entry->second;dependencies_[id]=key;
    }
    return tokens_[candidate_.root];
}
void SprCandidates::Impl::rollback() {
    for(std::size_t i=0;i<undo_size_;++i) {
        const auto id=undo_[i];traversal_.touch(id);
        auto& node=candidate_.nodes[id];const auto& original=source_.nodes[id];
        node.parent=original.parent;node.length=original.length;
        std::copy(original.children.begin(),original.children.end(),node.children.begin());
    }
    undo_size_=0;
}
void SprCandidates::Impl::apply(NodeId u,NodeId p,NodeId g,NodeId v,NodeId w) {
    const auto parent=w==v?g:*source_.nodes[w].parent;
    for(auto id:{u,p,g,v,w,parent}) if(std::find(undo_.begin(),undo_.begin()+undo_size_,id)==undo_.begin()+undo_size_) {undo_[undo_size_++]=id;traversal_.touch(id);}
    regraft(candidate_,u,p,g,v,w);
    if(unique_binary_) traversal_.prepare(candidate_);
}
void SprCandidates::Impl::ensure_tree() {
    if(!deferred_) return;
    traversal_.begin();
    rollback();
    const auto u=move_.pruned,p=*source_.nodes[u].parent,g=*source_.nodes[p].parent;
    const auto& children=source_.nodes[p].children;
    const auto v=children[children[0]==u?1:0];
    apply(u,p,g,v,move_.target);
    deferred_=false;
}
bool SprCandidates::Impl::next(bool defer) {
    deferred_=false;
    // Revisions track materialized moves. A skipped move still expires
    // the previous view, but leaves its rollback frontier intact.
    const bool lazy=defer && unique_binary_;
    if(lazy) traversal_.invalidate();
    else traversal_.begin();
    while(cut_<order_.size()) {
        if(!lazy) rollback();
        const auto u=order_[cut_];
        if(u==source_.root||*source_.nodes[u].parent==source_.root) {++cut_;ready_=false;continue;}
        const auto p=*source_.nodes[u].parent,g=*source_.nodes[p].parent;
        const auto v=source_.nodes[p].children[source_.nodes[p].children[0]==u?1:0];
        if(!ready_) {
            if(radius_) {
                // Preserve the FIFO workspace and reset only its previous
                // neighborhood. Unrestricted SPR does not need distances.
                for(auto id:pending_) distance_[id]=source_.nodes.size();
                pending_.clear();pending_.push_back(p);distance_[p]=0;
                for(std::size_t head=0;head<pending_.size();++head) {
                    const auto id=pending_[head];
                    if(distance_[id]>=radius_) continue;
                    const auto visit=[&](NodeId neighbor) {
                        if(distance_[neighbor]==source_.nodes.size()) {pending_.push_back(neighbor);distance_[neighbor]=distance_[id]+1;}
                    };
                    for(auto child:source_.nodes[id].children) visit(child);
                    if(source_.nodes[id].parent) visit(*source_.nodes[id].parent);
                }
                targets_.clear();
                if(pending_.size()!=order_.size()) {
                    for(auto id:pending_) targets_.push_back(order_rank_[id]);
                    std::sort(targets_.begin(),targets_.end());
                }
                // Empty targets_ means all targets in their original order.
            }
            target_=0;ready_=true;
        }
        while(target_<(targets_.empty()?order_.size():targets_.size())) {
            if(!lazy) rollback();
            const auto position=targets_.empty()?target_:targets_[target_];++target_;
            const auto w=order_[position];
            if(w==source_.root||w==p||(position>=subtree_begin_[u]&&position<=cut_)) continue;
            if(unique_binary_&&!new_binary_neighbor(u,p,g,v,w)) continue;
            move_={u,w};
            if(lazy) {
                deferred_=true;
                return true;
            }
            apply(u,p,g,v,w);
            if(!unique_binary_ && !visited_.insert(shape()).second) continue;
            return true;
        }
        ++cut_;ready_=false;
    }
    if(lazy) traversal_.begin();
    rollback();traversal_.invalidate();return false;
}
SprCandidates::SprCandidates(const Tree& tree,std::size_t radius,std::uint64_t mask):impl_(std::make_unique<Impl>(tree,radius,mask)) {}
SprCandidates::~SprCandidates()=default;
SprCandidates::SprCandidates(const SprCandidates& other):impl_(other.impl_?std::make_unique<Impl>(*other.impl_):nullptr) {}
SprCandidates& SprCandidates::operator=(const SprCandidates& other) {if(this!=&other) {SprCandidates copy(other);impl_.swap(copy.impl_);}return *this;}
SprCandidates::SprCandidates(SprCandidates&&) noexcept=default;
SprCandidates& SprCandidates::operator=(SprCandidates&&) noexcept=default;
bool SprCandidates::unrestricted_binary() const noexcept {
    return impl_ && !impl_->radius_ && impl_->unique_binary_;
}
SprCandidates::DeferredRollback::DeferredRollback(SprCandidates& producer,const std::vector<SprMove>& moves) noexcept
    :cursor_(producer.impl_.get()),moves_(moves),cut_(cursor_->cut_),target_(cursor_->target_),
     move_(cursor_->move_),ready_(cursor_->ready_),deferred_(cursor_->deferred_),
     view_ready_(cursor_->traversal_.epoch_->ready) {}
SprCandidates::DeferredRollback::~DeferredRollback() {
    if(!cursor_) return;
    auto& c=*cursor_;
    // The endpoint buffer doubles as the undo log. Every successful clade
    // insertion is followed by a nonthrowing append, and duplicates never
    // reach the buffer. Erasing by exact key also survives a set rehash.
    const auto& nodes=c.source_.nodes;
    for(const auto [u,w]:moves_) {
        const auto p=*nodes[u].parent,g=*nodes[p].parent;
        const auto v=nodes[p].children[nodes[p].children[0]==u?1:0];
        if(const auto key=c.adjacent_clade(u,p,g,v,w)) c.nni_clades_.erase(*key);
    }
    c.cut_=cut_;c.target_=target_;c.ready_=ready_;
    c.move_=move_;c.deferred_=deferred_;
    c.traversal_.epoch_->ready=view_ready_;
}
bool SprCandidates::next() {
    if(!impl_) return false;
    TimingScope timing(TimingPhase::spr_generation);
    if(!impl_->next()) return false;
    timing_count(TimingCounter::spr_candidates);
    return true;
}
bool SprCandidates::next_deferred() {
    if(!impl_) return false;
    TimingScope timing(TimingPhase::spr_generation);
    if(!impl_->next(true)) return false;
    timing_count(TimingCounter::spr_candidates);
    return true;
}
std::size_t SprCandidates::skip_deferred(std::size_t count,std::span<const std::array<NodeId,3>> support) {
    return take_deferred(count,support,nullptr);
}
std::size_t SprCandidates::append_deferred(std::size_t count,std::span<const std::array<NodeId,3>> support,
                                           std::vector<SprMove>& moves) {
    return take_deferred(count,support,&moves);
}
std::size_t SprCandidates::take_deferred(std::size_t count,std::span<const std::array<NodeId,3>> support,
                                         std::vector<SprMove>* moves,bool count_candidates) {
    if(!count || !unrestricted_binary()) return 0;
    TimingScope timing(TimingPhase::spr_generation);
    auto& c=*impl_;
    const auto& nodes=c.source_.nodes;
    if(!support.empty() && support.size()!=nodes.size()) invalid("Missing SPR support entries");
    // Grow the endpoint buffer before advancing. The search normally
    // reserves the whole panel before entering here.
    if(moves && count>moves->capacity()-moves->size()) {
        if(count>moves->max_size()-moves->size()) throw std::length_error("SPR endpoint buffer too large");
        moves->reserve(moves->size()+count);
    }
    std::size_t done=0;
    // As in next(), keep the exact set of adjacent NNI clades across
    // cuts. One invalidation is enough for a run with no borrowed view.
    while(c.cut_<c.order_.size() && done<count) {
        const auto u=c.order_[c.cut_];
        if(u==c.source_.root || *nodes[u].parent==c.source_.root) {++c.cut_;c.ready_=false;continue;}
        const auto p=*nodes[u].parent,g=*nodes[p].parent;
        const auto v=nodes[p].children[nodes[p].children[0]==u?1:0];
        if(!c.ready_) {c.target_=0;c.ready_=true;}
        while(c.target_<c.order_.size() && done<count) {
            if(c.target_>=c.subtree_begin_[u] && c.target_<=c.cut_) {c.target_=c.cut_+1;continue;}
            const auto w=c.order_[c.target_];
            if(w==c.source_.root || w==p || w==v) {++c.target_;continue;}
            if(support.empty() && count-done>1) {
                const auto first=c.target_;
                const auto last=c.distinct_end(u,g,v,w,count-done,[&](NodeId id){return c.order_rank_[id];});
                if(last>first) {
                    if(moves) for(auto i=first;i<last;++i) moves->push_back({u,c.order_[i]});
                    c.target_=last;
                    c.move_={u,c.order_[last-1]};
                    done+=last-first;
                    continue;
                }
            }
            if(!support.empty()) {
                const auto& a=support[u];
                const auto& b=support[w];
                if(a[0]==b[0] || a[0]==b[1] || a[0]==b[2] ||
                   a[1]==b[0] || a[1]==b[1] || a[1]==b[2] ||
                   a[2]==b[0] || a[2]==b[1] || a[2]==b[2]) break;
            }
            ++c.target_;
            if(!c.new_binary_neighbor(u,p,g,v,w)) continue;
            c.move_={u,w};
            if(moves) moves->push_back(c.move_);
            ++done;
        }
        if(done==count || c.target_<c.order_.size()) break;
        ++c.cut_;
        c.ready_=false;
    }
    if(done) {
        c.defer();
        if(count_candidates) timing_count(TimingCounter::spr_candidates,done);
    }
    return done;
}
std::size_t detail::SprClade::advance(SprCandidates& cursor,const CladeRecBound& bound,
                                      std::size_t count,std::vector<SprIntervals::Range>* runs) {
    if(!count || !cursor.impl_ || cursor.impl_->radius_ || !cursor.impl_->unique_binary_) return 0;
    TimingScope timing(TimingPhase::spr_generation);
    auto& c=*cursor.impl_;
    const auto& nodes=c.source_.nodes;
    const auto order=bound.subtree(c.source_.root);
    const auto index=[&](NodeId v){return static_cast<std::size_t>(&bound.subtree(v).back()-order.data());};
    std::size_t done=0;
    while(c.cut_<order.size() && done<count) {
        if(runs && CpuBudget::expired()) break;
        const auto u=order[c.cut_];
        if(u==c.source_.root || nodes[u].parent==c.source_.root) {++c.cut_;c.ready_=false;continue;}
        const auto p=*nodes[u].parent,g=*nodes[p].parent;
        const auto& pair=nodes[p].children;
        const auto v=pair[pair.front()==u];
        if(!c.ready_) {c.target_=0;c.ready_=true;}
        // Only the cut interval, suppressed edges and adjacent NNI cases
        // can interrupt a run of unique endpoints. Visit exceptions in
        // canonical order, including their exact clade interning.
        while(c.target_<order.size() && done<count) {
            const auto first=c.target_;
            if(first>=c.subtree_begin_[u] && first<=c.cut_) {c.target_=c.cut_+1;continue;}
            const auto w=order[first];
            if(w==c.source_.root || w==p || w==v) {++c.target_;continue;}
            const auto last=c.distinct_end(u,g,v,w,count-done,index);
            if(last==first) {
                ++c.target_;
                if(!c.new_binary_neighbor(u,p,g,v,w)) continue;
            } else c.target_=last;
            if(runs) runs->push_back({u,first,c.target_,done,-INFINITY});
            done+=c.target_-first;
            c.move_={u,order[c.target_-1]};
        }
        if(done<count) {++c.cut_;c.ready_=false;}
    }
    if(done) {
        c.defer();
        if(!runs) timing_count(TimingCounter::spr_candidates,done);
    }
    return done;
}

bool SprCandidates::has_remaining(std::size_t minimum) const {
    if(!minimum) return true;
    if(!impl_) return false;
    TimingScope timing(TimingPhase::spr_generation);
    Impl probe(*impl_);
    for(;minimum;--minimum) if(!probe.next()) return false;
    return true;
}
std::optional<std::size_t> SprCandidates::unrestricted_size() const {
    if(!unrestricted_binary()) return std::nullopt;
    const auto& tree=impl_->source_;
    const auto nodes=impl_->order_.size();
    if(nodes<=3) return 0;
    // Every internal edge gives two distinct rooted NNIs. The other moves
    // have exactly one (cut, target) representation.
    std::size_t count=nodes-3;
    for(std::size_t i=0;i<nodes;++i) {
        const auto cut=impl_->order_[i];
        if(cut==tree.root) continue;
        const auto parent=*tree.nodes[cut].parent;
        if(parent==tree.root) continue;
        const auto& children=tree.nodes[parent].children;
        const auto sibling=children[children[0]==cut?1:0];
        const auto subtree=i-impl_->subtree_begin_[cut]+1;
        // Exclude the cut subtree, root, parent, original sibling, and
        // neighboring graft edges already represented by the rooted NNIs.
        const auto distant=nodes-subtree-4-tree.nodes[sibling].children.size()-
                           static_cast<std::size_t>(tree.nodes[parent].parent!=tree.root);
        if(distant>std::numeric_limits<std::size_t>::max()-count) return std::nullopt;
        count+=distant;
    }
    return count;
}
std::size_t SprCandidates::prune_scan_size() const {return impl_?impl_->order_.size():0;}
std::size_t SprCandidates::completed_prune_entries() const {return impl_?impl_->cut_:0;}
const Tree& SprCandidates::tree() const {if(!impl_) invalid("Moved-from SPR iterator");impl_->ensure_tree();return impl_->candidate_;}
SprMove SprCandidates::move() const {if(!impl_) invalid("Moved-from SPR iterator");return impl_->move_;}
CandidateTreeView SprCandidates::view() const {if(!impl_) invalid("Moved-from SPR iterator");impl_->ensure_tree();return impl_->traversal_.view(impl_->candidate_,std::span(impl_->undo_).first(impl_->undo_size_));}

}
