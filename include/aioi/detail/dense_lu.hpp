#pragma once
#include <array>
#include <cstddef>
#include <span>
#include <vector>

namespace aioi::detail {
// Independent pivoted dense oracle. Each RHS retains scalar coefficient order
// and its own residual certificate. Tiles share matrix reads, not numeric state
// with an optimized backend. Owned scratch is completely overwritten per tile.
class DenseLu {
public:
    explicit DenseLu(std::vector<double>,bool reference=false);
    std::vector<double> solve(std::vector<double>) const;
    // For A=I-M, M>=0: construct h>0 and certify M*h<(1-margin)*h.
    // This is a positive witness, not an accurate solution of A*h=1.
    // Ordinary likelihood solves retain their per-RHS residual checks.
    std::vector<double> positive_witness(double margin) const;
    void certify_positive_witness(const std::vector<double>&,double margin) const;
    using Columns=std::vector<std::vector<double>>;
    // Segment boundaries preserve the tile sizes of separately evaluated
    // logical batches, including the scalar path for a singleton tail.
    Columns solve_many(const Columns&,std::span<const std::size_t> segment_ends={}) const;
    Columns solve_leaf_columns(const Columns&,Columns& products) const;
    static void check_leaf_residual(const std::vector<double>& source,const std::vector<double>& product);
    std::size_t working_memory_bytes() const;
    static constexpr std::size_t tile_width=8;
private:
    template<bool capture> Columns solve_columns(const Columns&,Columns*,std::span<const std::size_t> segment_ends={}) const;
    std::vector<double> substitute(std::vector<double>) const;
    struct Factor { std::size_t column; double coefficient; };
    struct FactorRow { std::size_t begin, diagonal; };
    std::vector<Factor> nonzero_factors_;
    std::vector<FactorRow> factor_rows_;
    void index_sparse_factors();
    void substitute_sparse(std::vector<double>&, bool backward) const;
    struct RowPattern {
        double common = 0;
        std::size_t first = 0, count = 0;
        bool usable = false;
    };
    struct Difference { std::size_t column; double delta, magnitude; };
    void prepare_residual_patterns();
    bool screen_residual(const std::vector<double>& tile, const std::vector<double>& source,
                         const std::array<double,tile_width>& norm, std::size_t width,
                         std::vector<std::size_t>& pending) const;
    std::vector<RowPattern> residual_patterns_;
    std::vector<Difference> residual_differences_;
    std::size_t n_;
    std::vector<double> original_,a_;
    std::vector<std::size_t> pivots_;
    bool reference_,exact_sparse_residual_=false;
    mutable std::vector<double> tile_,source_;
};
}
