#pragma once
#include <cstddef>
#include <vector>

namespace aioi::detail {
// Independent pivoted dense oracle. Each RHS retains scalar coefficient order
// and its own residual certificate. Tiles share matrix reads, not numeric state
// with an optimized backend. Owned scratch is completely overwritten per tile.
class DenseLu {
public:
    explicit DenseLu(std::vector<double>,bool reference=false);
    std::vector<double> solve(std::vector<double>) const;
    std::vector<std::vector<double>> solve_many(const std::vector<std::vector<double>>&) const;
    std::size_t working_memory_bytes() const;
    static constexpr std::size_t tile_width=8;
private:
    std::size_t n_;
    std::vector<double> original_,a_;
    std::vector<std::size_t> pivots_;
    bool reference_;
    mutable std::vector<double> tile_,source_;
};
}
