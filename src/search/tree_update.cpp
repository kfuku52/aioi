#include "aioi/tree_update.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <limits>

namespace aioi {
CandidateTreeView::CandidateTreeView(const Tree* tree,std::weak_ptr<const detail::CandidateEpoch> owner,std::uint64_t revision,std::span<const NodeId> changed,std::span<const NodeId> spr_edits)
    :tree_(tree),owner_(std::move(owner)),revision_(revision),changed_(changed),spr_edits_(spr_edits) {}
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
void candidate_postorder(const Tree& tree,std::span<const NodeId> seeds,std::vector<NodeId>& order,
                         std::vector<NodeId>& pending,std::vector<std::uint64_t>& marks,std::uint64_t& generation) {
    if(marks.size()!=tree.nodes.size()) marks.assign(tree.nodes.size(),0);
    if(++generation==0) {std::fill(marks.begin(),marks.end(),0);generation=1;}
    for(auto id:seeds) {
        std::size_t steps=0;
        while(id<tree.nodes.size()&&marks[id]!=generation) {
            marks[id]=generation;
            if(!tree.nodes[id].parent) break;
            id=*tree.nodes[id].parent;
            if(++steps>tree.nodes.size()) invalid("Candidate frontier contains a parent cycle");
        }
    }
    order.clear();pending.clear();
    if(tree.root<marks.size()&&marks[tree.root]==generation) pending.push_back(tree.root);
    // Reverse preorder with reversed child visits equals ordered postorder.
    while(!pending.empty()) {
        const auto id=pending.back();pending.pop_back();order.push_back(id);
        for(auto child:tree.nodes[id].children) if(marks[child]==generation) pending.push_back(child);
    }
    std::reverse(order.begin(),order.end());
}
void CandidateTraversal::prepare(const Tree& tree) {
    epoch_->ready=false;
    candidate_postorder(tree,seeds_,changed_,pending_,marked_,generation_);
    epoch_->ready=true;
}
void CandidateTraversal::prepare_nni(const Tree& tree,std::array<NodeId,2> endpoints) {
    epoch_->nni_endpoints=endpoints;
    prepare(tree);
}
CandidateTreeView CandidateTraversal::view(const Tree& tree,std::span<const NodeId> spr_edits) const {
    if(!epoch_->ready) invalid("Candidate view requires a successful next()");
    return CandidateTreeView(&tree,epoch_,epoch_->revision,changed_,spr_edits);
}
}
}
