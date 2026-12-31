#pragma once

#include "aioi/detail/spr_dtl_neighborhood.hpp"
#include "aioi/reconciliation.hpp"
#include "aioi/tree_update.hpp"
#include <optional>

namespace aioi::detail {
class TreeTransferSolve;
// One immutable zero-transfer, zero-loss SPR, NNI or root scan with complete
// detection. Every feasible inside row is supported at just its LCA.
class LosslessSprScore {
public:
    LosslessSprScore(const UndatedDtl& model,double eta) : model_(model),eta_(eta) {}
    std::optional<ReconciliationScore> score(const CandidateTreeView&);
    // Structural test, independent of the numerical log-likelihood.
    std::optional<bool> has_support(const CandidateTreeView&);
private:
    struct Row {NodeId id;double scale;};
    const UndatedDtl& model_;
    double eta_,correction_=0.;
    std::vector<Row> rows_;
    std::weak_ptr<const CandidateEpoch> owner_;
    std::uint64_t revision_=0;
};

// Compact, constant-rate bilinear DTL operator for one SPR round.
// The inverse maps a new visible-event source to a solved species inside row.
struct DtlGraftModel {
    std::vector<double> inverse, duplication, transfer, speciation, origin, detection;
    std::vector<NodeId> species_order, species_left, species_right, gene_species;
    std::vector<std::size_t> recipients;
    NodeId species_root = 0;
    double ascertainment = 0, eta = 0;
    const TreeTransferSolve* factor = nullptr;
    bool allow_rejoin = false;
};
class DtlGraftLikelihood {
  public:
    static constexpr std::size_t dense_max_states = 511;
    virtual ~DtlGraftLikelihood() = default;
    // Scores indexed by the child and exchanged side in the original tree.
    // An unsupported model or an expired clock leaves the table empty.
    virtual SprDtlNeighborhood::NniScores nni_scores() const = 0;
    // The source tree must outlive the round. An unavailable or poorly
    // conditioned species operator leaves the ordinary DTL scorer in charge.
    static std::unique_ptr<DtlGraftLikelihood> make(const UndatedDtl&, const Tree&, unsigned workers,
                                                    std::size_t radius = 0,
                                                    std::size_t workspace_bytes = default_workspace_bytes, double eta=0);
    // Minimum scan size for amortizing setup, or no value when ineligible.
    static std::optional<std::size_t> minimum_placements(const UndatedDtl&, std::size_t gene_nodes);
    static bool supports_zero_transfer_screen(const UndatedDtl&);
    static constexpr std::size_t default_workspace_bytes = 128 * 1024 * 1024;
    // A legal move from SprCandidates on that tree and radius. An empty value
    // signals an expired search clock. A nonfinite score needs full evaluation.
    virtual std::optional<ReconciliationScore> score(NodeId cut, NodeId target, std::size_t remaining) = 0;

private:
    static constexpr std::size_t small_max_states = 63;
    static bool workspace_fits(const Tree&, std::size_t species_nodes, unsigned workers, std::size_t radius,
                               std::size_t budget, DtlGraftModel&);
    static std::unique_ptr<DtlGraftLikelihood> build(const Tree&, DtlGraftModel, unsigned workers, std::size_t radius);
};
}
