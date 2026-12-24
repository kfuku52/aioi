#pragma once

#include "aioi/reconciliation.hpp"

namespace aioi::detail {

// One ordered root in one private profile lane. The cursor stays pinned
// until the last trial returns. Never reuse a program after a cursor edit.
class RootEtaPlan {
public:
    static std::unique_ptr<RootEtaPlan> make(const UndatedDtl&,const RootCandidates&);
    ~RootEtaPlan();
    ReconciliationScore score(double eta);
private:
    struct Workspace;
    RootEtaPlan(const UndatedDtl&,const RootCandidates&);
    std::unique_ptr<Workspace> workspace_;
};

}
