#pragma once
#include "aioi/search.hpp"
#include <array>
#include <span>

namespace aioi::detail {

// Reuse the original inside rows and solver factors while one tree and one
// DTL parameter generation are fixed. Each block follows the native SPR cursor.
class SprDtlNeighborhood {
public:
    struct Block {
        std::vector<double> values;
        double ascertainment = 0.;
        unsigned workers = 0;
    };

    struct NniScores {
        std::vector<std::array<double, 2>> values;
        double ascertainment = 0.;
    };

    static NniScores score_nni(const Tree&, const UndatedDtl&, unsigned workers);
    static bool supports(const UndatedDtl&);
    static std::unique_ptr<SprDtlNeighborhood> make(const Tree&, const UndatedDtl&, unsigned workers);
    ~SprDtlNeighborhood();
    Block score(std::span<const SprMove>);

private:
    friend class SprNeighborhoodStream;
    void prepare_outside(bool allow_weights);
    struct Workspace;
    static std::unique_ptr<SprDtlNeighborhood> make_workspace(const Tree&, const UndatedDtl&,
                                                              unsigned workers, bool keep_nni_shapes);
    explicit SprDtlNeighborhood(std::unique_ptr<Workspace>);
    std::unique_ptr<Workspace> workspace_;
};

class SprNeighborhoodStream {
public:
    SprNeighborhoodStream(const Tree& tree, const UndatedDtl& model,
                          const SprCandidates& origin, unsigned workers)
        : tree_(tree), model_(model), producer_(origin), requested_(workers) {}
    std::optional<ReconciliationScore> next(SprMove, std::size_t remaining);
    unsigned workers_used() const { return workers_; }
private:
    const Tree& tree_;
    const UndatedDtl& model_;
    SprCandidates producer_;
    unsigned requested_, workers_ = 0;
    std::size_t index_ = 0;
    bool disabled_ = false;
    std::vector<SprMove> moves_;
    SprDtlNeighborhood::Block block_;
    std::unique_ptr<SprDtlNeighborhood> workspace_;
};
}
