#pragma once
#include "aioi/search.hpp"

namespace aioi {
// Per-family ML; observation probabilities and origin prior stay fixed.
class ParameterEstimator {
public:
    ParameterEstimator(const ValidationReport&,std::map<std::string,std::string>,
        std::string origin,bool ascertainment,bool estimate_eta,
        SubstitutionParameters&,DtlParameters&,std::unique_ptr<UndatedDtl>&,SearchModel&);
    bool fit(const Tree&,JointScore&,std::size_t& evaluations,std::size_t budget);
    bool fit_sequence(const Tree&,JointScore&,std::size_t& evaluations,std::size_t budget);
    std::string diagnostics(const Tree&);
private:
    const ValidationReport& report_;
    std::map<std::string,std::string> mapping_;
    std::string origin_;bool ascertainment_,estimate_eta_,first_=true;
    SubstitutionParameters& substitution_;DtlParameters& rates_;
    std::unique_ptr<UndatedDtl>& dtl_;SearchModel& model_;
    std::size_t trials_=0,infeasible_=0,updates_=0,profiles_=0;
    std::size_t backend_builds_=0,backend_reuses_=0;
    std::size_t eta_hint_starts_=0;
    std::unique_ptr<UndatedDtl> make_dtl(DtlParameters) const;
};
}
