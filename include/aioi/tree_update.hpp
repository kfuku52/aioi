#pragma once
#include "aioi/tree.hpp"
#include <array>
#include <cstdint>
#include <optional>
#include <memory>
#include <span>

namespace aioi {
class NniCandidates;class SprCandidates;class RootCandidates;class UndatedDtl;class SequenceLikelihood;
namespace detail {
class LosslessSprScore;
struct CandidateEpoch {
    std::uint64_t revision=0;
    bool ready=false,roots=false;
    // NNI changes these two parents' child lists relative to one source tree.
    std::optional<std::array<NodeId,2>> nni_endpoints;
};
class CandidateTraversal;
void candidate_postorder(const Tree&,std::span<const NodeId>,std::vector<NodeId>& order,
                         std::vector<NodeId>& pending,std::vector<std::uint64_t>& marks,std::uint64_t& generation);
}
// A borrowed, immutable producer-owned tree and a certified edit frontier.
// next() and producer destruction invalidate the view. Arbitrary public Tree
// objects still take the fully checked path; callers cannot fabricate a view.
class CandidateTreeView {
public:
    const Tree& tree() const;
private:
    friend class detail::CandidateTraversal;friend class UndatedDtl;friend class SequenceLikelihood;
    friend class detail::LosslessSprScore;
    CandidateTreeView(const Tree*,std::weak_ptr<const detail::CandidateEpoch>,std::uint64_t,std::span<const NodeId>,std::span<const NodeId>);
    const Tree* tree_;
    std::weak_ptr<const detail::CandidateEpoch> owner_;
    std::uint64_t revision_;
    std::span<const NodeId> changed_;
    // SPR moves differ from one fixed source at these endpoint records.
    std::span<const NodeId> spr_edits_;
};
namespace detail {
// Only native candidate producers may publish a frontier. They record every
// edited node, including rollback/skipped proposals, before publishing it in
// the same child order as a full postorder traversal.
class CandidateTraversal {
    friend class ::aioi::NniCandidates;friend class ::aioi::SprCandidates;friend class ::aioi::RootCandidates;
    explicit CandidateTraversal(bool roots=false);
    CandidateTraversal(const CandidateTraversal&);
    CandidateTraversal& operator=(const CandidateTraversal&);
    CandidateTraversal(CandidateTraversal&&);
    CandidateTraversal& operator=(CandidateTraversal&&);
    void begin();
    void touch(NodeId);
    void prepare(const Tree&);
    void prepare_nni(const Tree&,std::array<NodeId,2> endpoints);
    void invalidate() noexcept;
    CandidateTreeView view(const Tree&,std::span<const NodeId> spr_edits={}) const;
    std::shared_ptr<CandidateEpoch> epoch_;
    std::vector<NodeId> seeds_,changed_,pending_;
    std::vector<std::uint64_t> marked_,seed_marked_;
    std::uint64_t generation_=0;
};
}
}
