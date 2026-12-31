#pragma once
#include "aioi/tree.hpp"
#include <array>
#include <cstdint>
#include <memory>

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
    // Certify a positive vector for A=I-M directly, without requiring the
    // approximate solve to attain a small absolute unit-RHS residual.
    std::vector<double> positive_witness(double margin) const;
    std::vector<double> solve_transposed(const std::vector<double>& rhs,double tolerance=1e-12) const;
    // Nonnegative adjoints used in the optional graft scorer only.
    std::vector<double> solve_graft_transposed(const std::vector<double>& rhs) const;
    void solve_graft_inplace(std::vector<double>&) const;
    std::size_t working_memory_bytes() const;
private:
    struct Fork {NodeId id,left,right;bool left_leaf,right_leaf,symmetric_cherry;};
    std::size_t size_; NodeId root_;
    std::vector<NodeId> leaves_;
    std::vector<Fork> forks_;
    std::vector<double> diagonal_,left_,right_,recipient_;
    // After factorization left/right gains store the rounded (1+sibling gain)
    // incoming multipliers. Setup and residual equations are unchanged.
    std::vector<long double> total_gain_,node_gain_,left_gain_,right_gain_,denominator_;
    mutable std::vector<long double> node_source_,left_source_,right_source_,incoming_;
    mutable std::vector<double> original_rhs_;
    struct PrecisionWork {
        using DD=std::array<double,2>;
        std::vector<DD> inverse_diagonal,inverse_fork_pivot;
        std::vector<double> solution;
        struct Gain { double node,total,left,right; };
        std::vector<Gain> compact;
        bool eligible=true;
        // Largest |c_i| * recipient count in the bounded x86 graft path.
        // A zero count marks an uninitialized pair.
        std::uint16_t graft_row=0,graft_count=0;
    };
    mutable std::shared_ptr<PrecisionWork> precision_work_;
    PrecisionWork& arm_work() const;
    PrecisionWork& graft_work() const;
    bool graft_proposal(std::vector<double>&) const;
    bool arm_round_certified(std::vector<double>&,double,bool) const;
    std::array<double,4> residual_coefficients_{};
    void solve_impl(std::vector<double>&,double,bool verify_residual) const;
    template<bool graft=false>
    bool nominal_residual_certified(const std::vector<double>&,const std::vector<double>&,double,double,double) const;
    long double transposed_violation(const std::vector<double>&,const std::vector<double>&,double) const;
    bool transposed_residual_enclosed(const std::vector<double>&,const std::vector<double>&,double) const;
    bool residual_enclosed(const std::vector<double>&,const std::vector<double>&,double) const;
    bool provably_non_m_matrix(const std::vector<NodeId>& order,
                              const std::vector<NodeId>& left,
                              const std::vector<NodeId>& right) const;
};
}
