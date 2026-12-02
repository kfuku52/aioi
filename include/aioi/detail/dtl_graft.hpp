#pragma once

#include "aioi/reconciliation.hpp"
#include <array>
#include <optional>

namespace aioi::detail {
// Compact, constant-rate bilinear DTL operator for one SPR round.
// The inverse maps a new visible-event source to a solved species inside row.
struct DtlGraftModel {
    std::vector<double> inverse, duplication, transfer, speciation, origin, detection;
    std::vector<NodeId> species_order, species_left, species_right, gene_species;
    std::vector<std::size_t> recipients;
    NodeId species_root = 0;
    double ascertainment = 0;
};
class DtlGraftLikelihood {
  public:
    // The source tree must outlive the round. An unavailable or poorly
    // conditioned species operator leaves the ordinary DTL scorer in charge.
    static std::unique_ptr<DtlGraftLikelihood> make(const UndatedDtl&, const Tree&, unsigned workers,
                                                    std::size_t radius = 0);
    // A legal move from SprCandidates on that tree and radius. An empty value
    // signals an expired search clock. A nonfinite score needs full evaluation.
    std::optional<ReconciliationScore> score(NodeId cut, NodeId target, std::size_t remaining);

  private:
    DtlGraftLikelihood(const Tree&, DtlGraftModel, unsigned workers, std::size_t radius);
    static constexpr std::size_t max_states = 63;
    using Row = std::array<double, max_states>;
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
    OutsideRow root_;
    std::vector<OutsideRow> outside_;
    std::size_t radius_;
    std::vector<NodeId> order_, cuts_;
    std::vector<std::vector<double>> scores_;
    std::size_t first_cut_ = 0, ready_ = 0;
    unsigned workers_;
    double label_factor_ = 0;
    void incomparable(const Row&, Row&) const;
    void means(InsideRow&) const;
    void multiply(const Row&, Row&, bool transpose) const;
    double normalize(Row&) const;
    void source(const InsideRow&, const InsideRow&, Row&) const;
    InsideRow join(const InsideRow&, const InsideRow&) const;
    void outside_child(const OutsideRow&, const InsideRow&, OutsideRow&) const;
    std::vector<double> score_cut(NodeId) const;
};
}
