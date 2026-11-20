#pragma once
#include "aioi/likelihood.hpp"
#include "aioi/reconciliation.hpp"

namespace aioi::detail {
struct TerminalNniResult {
    // Empty when the budget did not allow even the first complete root scan.
    std::optional<Tree> tree;
    double initial_joint=0, joint=0, log_sequence=0, log_reconciliation=0;
    std::size_t evaluations=0, sweeps=0, moves=0, neighbors=0;
    bool exhausted=false;
};
TerminalNniResult terminal_nni(const Tree&,SequenceLikelihood&,const Substitution&,
                               const ReconciliationBackend&,double eta,bool optimize_branches,
                               std::size_t budget);
}
