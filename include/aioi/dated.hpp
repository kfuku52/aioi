#pragma once
#include "aioi/reconciliation.hpp"

namespace aioi {
// Fourth-order ODE and cubic Hermite time functions. Parameters use ORIGINAL
// input time units; grid steps use crown-normalized internal time units.
class DatedDtl : public ReconciliationBackend {
public:
    DatedDtl(const Tree&,const TimeMetadata&,const QualityResult&,
        const std::map<std::string,std::string>&,DtlParameters,
        std::string origin="uniform",bool ascertainment=true,double max_step=.005);
    ~DatedDtl();
    Inside leaf(const std::string&) const;
    Inside join(const Inside&,const Inside&) const;
    double log_probability(const Inside&) const;
    ReconciliationScore evaluate(const Tree&,double eta=0) const override;
    std::unique_ptr<ReconciliationBackend> clone_parameters(DtlParameters) const override;
    double ascertainment_probability() const override;
    std::size_t working_memory_bytes() const override;
    std::string numerical_diagnostics() const override;
    const std::vector<double>& extinction() const;
    const std::vector<double>& biological_extinction() const;
    // Positive-duration epoch membership; no zero-duration transfer states.
    std::vector<std::vector<NodeId>> contemporaneous_branches() const;
private:
    struct Impl;
    std::unique_ptr<Impl> impl_;
};
std::vector<double> substitution_branch_weights(const Tree&);
std::unique_ptr<ReconciliationBackend> make_reconciliation(const ValidationReport&,
    const std::map<std::string,std::string>&,DtlParameters,const std::string& origin,
    bool ascertainment,bool final_verifier=false);
}
