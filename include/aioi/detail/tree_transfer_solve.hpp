#pragma once
#include "aioi/tree.hpp"

namespace aioi::detail {
// Exact hierarchical elimination for a binary tree with uniform transfer to
// incomparable branches. Solve a_i*x_i-l_i*x_L-r_i*x_R-c_i*sum_incomparable(x)=b_i.
// c includes the recipient-count divisor. Dense LU remains an independent oracle.
// Owned scratch is reset for each RHS; no warm start or cross-generation state.
class TreeTransferSolve {
public:
    TreeTransferSolve(const Tree&, std::vector<double> diagonal,
                      std::vector<double> left, std::vector<double> right,
                      std::vector<double> recipient_coefficient, bool process_certificate=false);
    std::vector<double> solve(const std::vector<double>&, double tolerance=1e-10) const;
    // Reuse an owned RHS as the result. On failure its original bytes are
    // restored so the caller can retry the same equation with another solver.
    void solve_inplace(std::vector<double>&, double tolerance=1e-10) const;
    std::size_t working_memory_bytes() const;
private:
    std::size_t size_; NodeId root_;
    std::vector<NodeId> order_,left_child_,right_child_;
    std::vector<double> diagonal_,left_,right_,recipient_;
    std::vector<long double> total_gain_,node_gain_,left_gain_,right_gain_,denominator_;
    mutable std::vector<long double> node_source_,total_source_,left_source_,right_source_,
        incoming_,subtree_,incomparable_;
    bool provably_non_m_matrix() const;
};
}
