#include "aioi/search.hpp"
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/detail/tip_spr.hpp"
#include <bit>
#include <numeric>
#include "aioi/error.hpp"
#include "aioi/timing.hpp"
#include <algorithm>
#include <limits>

namespace aioi {
std::vector<detail::TipSprProposal> detail::propose_tip_spr(const Tree& tree,const Patterns& patterns) {
    std::vector<NodeId> tips;
    tips.reserve(patterns.taxa.size());
    for(NodeId id=0;id<tree.nodes.size();++id) if(tree.nodes[id].leaf()) tips.push_back(id);
    std::sort(tips.begin(),tips.end(),[&](NodeId a,NodeId b){return tree.nodes[a].label<tree.nodes[b].label;});
    if(tips.size()!=patterns.taxa.size()) invalid("SPR probe requires the complete alignment");
    for(std::size_t i=0;i<tips.size();++i)
        if(tree.nodes[tips[i]].label!=patterns.taxa[i]) invalid("SPR probe tip and alignment labels differ");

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
    std::vector<TipSprProposal> proposals;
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

void apply_spr(Tree& tree,SprMove move) {
    const auto u=move.pruned,w=move.target;
    if(u>=tree.nodes.size()||w>=tree.nodes.size()||u==tree.root||!tree.nodes[u].parent) invalid("Invalid SPR move");
    const auto p=*tree.nodes[u].parent;
    if(p==tree.root||tree.nodes[p].children.size()!=2||!tree.nodes[p].parent) invalid("Invalid SPR prune parent");
    const auto g=*tree.nodes[p].parent,v=tree.nodes[p].children[tree.nodes[p].children[0]==u?1:0];
    if(w==tree.root||w==p) invalid("Invalid SPR target");
    for(auto id=w;;) {if(id==u) invalid("SPR target belongs to the pruned subtree");if(!tree.nodes[id].parent) break;id=*tree.nodes[id].parent;}
    for(auto& child:tree.nodes[g].children) if(child==p) child=v;
    tree.nodes[v].parent=g;tree.nodes[v].length=tree.nodes[v].length.value_or(.1)+tree.nodes[p].length.value_or(.1);
    const auto parent=*tree.nodes[w].parent;
    for(auto& child:tree.nodes[parent].children) if(child==w) child=p;
    const double length=tree.nodes[w].length.value_or(.1);
    tree.nodes[p].parent=parent;tree.nodes[p].length=length*.5;tree.nodes[p].children={u,w};
    tree.nodes[u].parent=p;tree.nodes[w].parent=p;tree.nodes[w].length=length*.5;
}
struct SprCandidates::Impl {
    Impl(const Tree&,std::size_t,std::uint64_t);
    bool next();
    detail::CandidateTraversal traversal_;
    using ShapeKey=std::array<std::uint64_t,3>;
    struct ShapeHash {std::uint64_t mask=~std::uint64_t{0};std::size_t operator()(const ShapeKey&) const noexcept;};
    Tree source_,candidate_;
    std::vector<NodeId> order_,pending_;
    std::vector<std::size_t> order_rank_,targets_;
    std::vector<bool> pruned_;
    std::vector<std::size_t> distance_;
    // SPR preserves child counts and labels. The immutable source owns
    // pre-move fields; retain only the bounded set of edited NodeIds.
    std::array<NodeId,6> undo_{};
    std::size_t undo_size_=0;
    std::vector<ShapeKey> dependencies_;
    std::vector<std::uint64_t> tokens_,leaves_;
    std::unordered_map<ShapeKey,std::uint64_t,ShapeHash> shapes_;
    std::unordered_set<std::uint64_t> visited_;
    std::uint64_t next_token_=1;
    std::size_t radius_,cut_=0,target_=0;
    bool ready_=false;
    SprMove move_;
    std::uint64_t shape();
    void rollback();
};
std::size_t SprCandidates::Impl::ShapeHash::operator()(const ShapeKey& key) const noexcept {
    std::size_t hash=0;
    for(auto value:key) hash^=std::hash<std::uint64_t>{}(value)+0x9e3779b97f4a7c15ULL+(hash<<6)+(hash>>2);
    return hash&mask;
}
SprCandidates::Impl::Impl(const Tree& tree,std::size_t radius,std::uint64_t fingerprint_mask):source_(tree),candidate_(tree),
    order_(postorder(tree)),order_rank_(radius?tree.nodes.size():0),pruned_(tree.nodes.size()),
    distance_(radius?tree.nodes.size():0,tree.nodes.size()),
    dependencies_(tree.nodes.size()),tokens_(tree.nodes.size()),leaves_(tree.nodes.size()),shapes_(0,ShapeHash{fingerprint_mask}),radius_(radius) {
    TimingScope timing(TimingPhase::spr_generation);
    if(radius_) for(std::size_t i=0;i<order_.size();++i) order_rank_[order_[i]]=i;
    std::unordered_map<std::string,std::uint64_t> labels;
    for(auto id:order_) if(tree.nodes[id].leaf()) {
        const auto [entry,inserted]=labels.emplace(tree.nodes[id].label,next_token_);
        if(inserted) ++next_token_;
        leaves_[id]=entry->second;
    }
    visited_.insert(shape());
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
bool SprCandidates::Impl::next() {
    TimingScope timing(TimingPhase::spr_generation);
    traversal_.begin();
    while(cut_<order_.size()) {
        rollback();const auto u=order_[cut_];
        if(u==source_.root||*source_.nodes[u].parent==source_.root) {++cut_;ready_=false;continue;}
        const auto p=*source_.nodes[u].parent,g=*source_.nodes[p].parent;
        const auto v=source_.nodes[p].children[source_.nodes[p].children[0]==u?1:0];
        if(!ready_) {
            std::fill(pruned_.begin(),pruned_.end(),false);std::vector<NodeId> stack{u};
            while(!stack.empty()) {const auto id=stack.back();stack.pop_back();pruned_[id]=true;for(auto child:source_.nodes[id].children) stack.push_back(child);}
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
            rollback();const auto position=targets_.empty()?target_:targets_[target_];++target_;
            const auto w=order_[position];
            if(w==source_.root||w==p||pruned_[w]) continue;
            const auto parent=w==v?g:*source_.nodes[w].parent;
            for(auto id:{u,p,g,v,w,parent}) if(std::find(undo_.begin(),undo_.begin()+undo_size_,id)==undo_.begin()+undo_size_) {undo_[undo_size_++]=id;traversal_.touch(id);}
            move_={u,w};apply_spr(candidate_,move_);
            if(!visited_.insert(shape()).second) continue;
            timing_count(TimingCounter::spr_candidates);return true;
        }
        ++cut_;ready_=false;
    }
    rollback();traversal_.invalidate();return false;
}
SprCandidates::SprCandidates(const Tree& tree,std::size_t radius,std::uint64_t mask):impl_(std::make_unique<Impl>(tree,radius,mask)) {}
SprCandidates::~SprCandidates()=default;
SprCandidates::SprCandidates(const SprCandidates& other):impl_(other.impl_?std::make_unique<Impl>(*other.impl_):nullptr) {}
SprCandidates& SprCandidates::operator=(const SprCandidates& other) {if(this!=&other) {SprCandidates copy(other);impl_.swap(copy.impl_);}return *this;}
SprCandidates::SprCandidates(SprCandidates&&) noexcept=default;
SprCandidates& SprCandidates::operator=(SprCandidates&&) noexcept=default;
bool SprCandidates::next() {return impl_&&impl_->next();}
const Tree& SprCandidates::tree() const {if(!impl_) invalid("Moved-from SPR iterator");return impl_->candidate_;}
SprMove SprCandidates::move() const {if(!impl_) invalid("Moved-from SPR iterator");return impl_->move_;}
CandidateTreeView SprCandidates::view() const {if(!impl_) invalid("Moved-from SPR iterator");return impl_->traversal_.view(impl_->candidate_);}

}
