#pragma once
#include "aioi/search.hpp"

namespace aioi::detail {

// Confined to one immutable handoff tree and D/T/L generation. The caller
// still owns every trial, deadline poll and incumbent verification.
class TransferHandoff {
public:
    TransferHandoff(const Tree&,const ReconciliationBackend&,unsigned workers,unsigned& used);
    ~TransferHandoff();
    class RateTrials;
    ReconciliationScore score(double eta);
private:
    struct Workspace;
    const Tree& tree_;
    const ReconciliationBackend& model_;
    unsigned& used_;
    bool eligible_,primed_=false;
    std::unique_ptr<Workspace> workspace_;
};

// A separate, cold graph. Only ordered incidence, copy factors and storage
// survive a rate change. No access to the ordinary eta profile's LRU.
class TransferHandoff::RateTrials {
public:
    RateTrials(const Tree& tree,const ReconciliationBackend& dtl,unsigned workers,unsigned& used)
        :plan_(tree,dtl,workers,used) {}
    bool enabled() const {return plan_.eligible_;}
    std::optional<ReconciliationScore> score(DtlParameters,double eta);
private:
    TransferHandoff plan_;
};

struct RateRefinement {
    std::size_t trials=0,checks=0;
    unsigned workers=1;
    bool accepted=false;
    std::string stop;
};
RateRefinement refine_handoff_rates(const Tree&,JointScore&,SearchModel&,DtlParameters&,
    std::unique_ptr<ReconciliationBackend>&,std::size_t& evaluations,std::size_t budget,unsigned workers);

RootEtaProfile profile_handoff_eta(const Tree&,const ReconciliationBackend&,const JointScore&,
    double penalty,std::size_t& evaluations,std::size_t budget,double precision,double center,
    std::optional<double> hint,unsigned workers,unsigned& used);
}
