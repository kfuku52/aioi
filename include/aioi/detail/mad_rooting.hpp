#pragma once

#include "aioi/tree.hpp"
#include <array>
#include <map>
#include <memory>
#include <utility>

namespace aioi {
struct JointScore;

namespace detail {

// Mean-one MAD weights for the edges of a single unrooted phylogram. Rooted
// views of that phylogram retain the same edge endpoint IDs across a root scan.
class MadRootWeights {
public:
    explicit MadRootWeights(const Tree&,
                            std::optional<std::pair<NodeId,double>> branch_trial = {});
    double log_weight(const Tree& rooted_view) const;

private:
    std::map<std::pair<NodeId,NodeId>,double> log_weights_;
};

// One topology and root per branch-optimization scope. Read the current
// lengths on each trial so accepted coordinates never leave stale weights.
class MadBranchTrials {
public:
    explicit MadBranchTrials(const Tree&);
    ~MadBranchTrials();
    double log_weight(const Tree&, NodeId branch, double length);
    // First and second derivatives of the normalized log root weight.
    std::optional<std::array<double,2>> derivatives(const Tree&, NodeId branch, double length);

private:
    struct Workspace;
    std::unique_ptr<Workspace> workspace_;
};

void apply_mad_root_weight(JointScore&, const Tree&);

}
}
