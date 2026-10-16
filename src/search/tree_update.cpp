#include "aioi/tree_update.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <limits>

namespace aioi {
CandidateTreeView::CandidateTreeView(const Tree* tree,std::weak_ptr<const detail::CandidateEpoch> owner,std::uint64_t revision,std::span<const NodeId> changed)
    :tree_(tree),owner_(std::move(owner)),revision_(revision),changed_(changed) {}
const Tree& CandidateTreeView::tree() const {
    const auto owner=owner_.lock();
    if(!owner||!owner->ready||owner->revision!=revision_) invalid("Candidate tree view expired after producer advance/destruction");
    return *tree_;
}
namespace detail {
CandidateTraversal::CandidateTraversal(bool roots):epoch_(std::make_shared<CandidateEpoch>()) {epoch_->roots=roots;}
CandidateTraversal::CandidateTraversal(const CandidateTraversal& other):epoch_(std::make_shared<CandidateEpoch>(*other.epoch_)),seeds_(other.seeds_),changed_(other.changed_),pending_(other.pending_),marked_(other.marked_),seed_marked_(other.seed_marked_),generation_(other.generation_) {}
CandidateTraversal& CandidateTraversal::operator=(const CandidateTraversal& other) {
    if(this==&other) return *this;
    CandidateTraversal copy(other);epoch_.swap(copy.epoch_);seeds_.swap(copy.seeds_);changed_.swap(copy.changed_);pending_.swap(copy.pending_);marked_.swap(copy.marked_);seed_marked_.swap(copy.seed_marked_);std::swap(generation_,copy.generation_);return *this;
}
CandidateTraversal::CandidateTraversal(CandidateTraversal&& other):epoch_(std::make_shared<CandidateEpoch>(*other.epoch_)),seeds_(std::move(other.seeds_)),changed_(std::move(other.changed_)),pending_(std::move(other.pending_)),marked_(std::move(other.marked_)),seed_marked_(std::move(other.seed_marked_)),generation_(other.generation_) {other.invalidate();}
CandidateTraversal& CandidateTraversal::operator=(CandidateTraversal&& other) {
    if(this==&other) return *this;
    CandidateTraversal moved(std::move(other));epoch_.swap(moved.epoch_);seeds_.swap(moved.seeds_);changed_.swap(moved.changed_);pending_.swap(moved.pending_);marked_.swap(moved.marked_);seed_marked_.swap(moved.seed_marked_);std::swap(generation_,moved.generation_);return *this;
}
void CandidateTraversal::begin() {
    epoch_->ready=false;
    if(epoch_->revision==std::numeric_limits<std::uint64_t>::max()) throw Error(ExitCode::resource,"Candidate revision space exhausted");
    ++epoch_->revision;seeds_.clear();changed_.clear();
}
void CandidateTraversal::touch(NodeId id) {
    // Skipped duplicate proposals can be numerous. Retain each edited node at
    // most once per next(), bounding the frontier workspace by tree size.
    if(id>=seed_marked_.size()) seed_marked_.resize(id+1,0);
    if(seed_marked_[id]!=epoch_->revision) {seeds_.push_back(id);seed_marked_[id]=epoch_->revision;}
}
void CandidateTraversal::invalidate() noexcept {epoch_->ready=false;}
void CandidateTraversal::prepare(const Tree& tree) {
    epoch_->ready=false;
    if(marked_.size()!=tree.nodes.size()) marked_.assign(tree.nodes.size(),0);
    if(++generation_==0) {std::fill(marked_.begin(),marked_.end(),0);generation_=1;}
    for(auto id:seeds_) {
        std::size_t steps=0;
        while(id<tree.nodes.size()&&marked_[id]!=generation_) {
            marked_[id]=generation_;
            if(!tree.nodes[id].parent) break;
            id=*tree.nodes[id].parent;
            if(++steps>tree.nodes.size()) invalid("Candidate frontier contains a parent cycle");
        }
    }
    changed_.clear();pending_.clear();
    if(tree.root<marked_.size()&&marked_[tree.root]==generation_) pending_.push_back(tree.root);
    // Reverse preorder with reversed child visits equals ordered postorder.
    while(!pending_.empty()) {
        const auto id=pending_.back();pending_.pop_back();changed_.push_back(id);
        for(auto child:tree.nodes[id].children) if(marked_[child]==generation_) pending_.push_back(child);
    }
    std::reverse(changed_.begin(),changed_.end());epoch_->ready=true;
}
CandidateTreeView CandidateTraversal::view(const Tree& tree) const {
    if(!epoch_->ready) invalid("Candidate view requires a successful next()");
    return CandidateTreeView(&tree,epoch_,epoch_->revision,changed_);
}
}
}
