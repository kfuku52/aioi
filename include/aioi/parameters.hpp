#pragma once
#include "aioi/search.hpp"
#include <map>

namespace aioi {
class ParameterEstimator;
namespace detail {
// Validate and normalize a start after make_substitution has checked its dimensions.
void prepare_ml_start(const ValidationReport&,SubstitutionParameters&,const DtlParameters*);
std::string cli_parameter_diagnostics(ParameterEstimator&,const Tree&,unsigned requested_workers,unsigned* workers_used=nullptr);
}
// Per-family ML; observation probabilities and origin prior stay fixed.
class ParameterEstimator {
public:
    ParameterEstimator(const ValidationReport&,std::map<std::string,std::string>,
        std::string origin,bool ascertainment,bool estimate_eta,
        SubstitutionParameters&,DtlParameters&,std::unique_ptr<ReconciliationBackend>&,SearchModel&,
        bool reuse_rate_trials=true,bool analytic_rates=false);
    ParameterEstimator(const ValidationReport&,std::map<std::string,std::string>,
        std::string,bool,bool,SubstitutionParameters&,DtlParameters&,
        std::unique_ptr<UndatedDtl>&,SearchModel&,bool reuse_rate_trials=true,bool analytic_rates=false);
    bool eta_fitted() const {return eta_fitted_;}
    bool fit_reconciliation(const Tree&,JointScore&,std::size_t& evaluations,std::size_t budget);
    bool fit(const Tree&,JointScore&,std::size_t& evaluations,std::size_t budget);
    struct StartScreen {
        std::optional<double> ordinary,external;
        std::size_t trials=0;
        bool used_external=true,complete=false;
    };
    bool screen_model_start(const Tree&,JointScore&,std::size_t& evaluations,std::size_t budget,StartScreen&);
    bool screen_gtr_start(const Tree&,JointScore&,std::size_t& evaluations,std::size_t budget);
    bool screen_undated_dtl(const Tree&,JointScore&,std::size_t& evaluations,std::size_t budget);
    bool fit_sequence(const Tree&,JointScore&,std::size_t& evaluations,std::size_t budget);
    bool fit_sequence(const Tree&,JointScore&,std::size_t& evaluations,std::size_t budget,bool screen_r4_starts);
    bool fit_sequence(const Tree&,JointScore&,std::size_t& evaluations,std::size_t budget,bool initial_r4_fit,bool screen_r4_starts);
    std::string diagnostics(const Tree&);
    std::string diagnostics(const Tree&,unsigned requested_workers);
private:
    friend std::string detail::cli_parameter_diagnostics(ParameterEstimator&,const Tree&,unsigned,unsigned*);
    std::string diagnostics_impl(const Tree&,unsigned requested_workers,bool split_cli_eta,unsigned* workers_used=nullptr);
    bool fit_impl(const Tree&,JointScore&,std::size_t& evaluations,std::size_t budget,bool screen_only,bool rates_only=false);
    class BackendOwner {
    public:
        explicit BackendOwner(std::unique_ptr<ReconciliationBackend>& v):generic_(&v) {}
        explicit BackendOwner(std::unique_ptr<UndatedDtl>& v):undated_(&v) {}
        ReconciliationBackend* get() const {return generic_?generic_->get():undated_->get();}
        explicit operator bool() const {return get()!=nullptr;}
        ReconciliationBackend* operator->() const {return get();}
        BackendOwner& operator=(std::unique_ptr<ReconciliationBackend>);
    private:
        std::unique_ptr<ReconciliationBackend>* generic_=nullptr;
        std::unique_ptr<UndatedDtl>* undated_=nullptr;
    };
    ParameterEstimator(const ValidationReport&,std::map<std::string,std::string>,
        std::string,bool,bool,SubstitutionParameters&,DtlParameters&,BackendOwner,SearchModel&,bool,bool);
    const ValidationReport& report_;
    std::map<std::string,std::string> mapping_;
    std::string origin_;bool ascertainment_,estimate_eta_,first_=true;
    SubstitutionParameters& substitution_;DtlParameters& rates_;
    BackendOwner dtl_;SearchModel& model_;
    std::size_t trials_=0,infeasible_=0,updates_=0,profiles_=0;
    std::size_t backend_builds_=0,backend_reuses_=0;
    std::size_t eta_hint_starts_=0;
    bool reuse_rate_trials_,analytic_rates_;
    bool eta_fitted_=false;
    std::size_t gradient_trials_=0;
    std::size_t rate_score_hits_=0,rate_backend_hits_=0,rate_evictions_=0,rate_peak_bytes_=0;
    struct RateMemo {double likelihood,correction;bool infeasible;};
    std::map<std::array<std::uint64_t,4>,RateMemo> rate_memo_;
    std::string rate_topology_;
    std::unique_ptr<ReconciliationBackend> make_dtl(DtlParameters) const;
};
}
