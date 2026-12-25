#pragma once
#include "aioi/search.hpp"

namespace aioi::detail {

// Confined to one immutable handoff tree and D/T/L generation. The caller
// still owns every trial, deadline poll and incumbent verification.
class TransferHandoff {
public:
    TransferHandoff(const Tree&,const ReconciliationBackend&,unsigned workers,unsigned& used);
    ~TransferHandoff();
    ReconciliationScore score(double eta);
private:
    struct Workspace;
    const Tree& tree_;
    const ReconciliationBackend& model_;
    unsigned& used_;
    bool eligible_,primed_=false;
    std::unique_ptr<Workspace> workspace_;
};

RootEtaProfile profile_handoff_eta(const Tree&,const ReconciliationBackend&,const JointScore&,
    double penalty,std::size_t& evaluations,std::size_t budget,double precision,double center,
    std::optional<double> hint,unsigned workers,unsigned& used);
}
