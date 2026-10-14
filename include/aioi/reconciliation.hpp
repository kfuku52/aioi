#pragma once
#include "aioi/input.hpp"
#include <cstdint>
#include <memory>

namespace aioi {
struct DtlParameters { double duplication=.1, transfer=.1, loss=.1; };
enum class RecipientAggregation {explicit_sum,positive_subtrees};
enum class ReferenceSolve {scalar,batched};
enum class OptimizedRecipients {legacy,positive_exceptions};
struct Inside {
    std::vector<double> values;
    std::vector<unsigned> counts;
    double log_scale = 0;
};
struct LinearSolverStatistics {std::size_t iterative=0,dense=0,triangular=0,max_iterations=0;double contraction_bound=1;};
struct ReconciliationCacheStatistics {
    std::size_t subtree_hits=0,raw_join_hits=0,joins=0,clears=0,entries=0,bytes=0;
    std::size_t topology_builds=0,topology_reuses=0,metadata_entries=0;
    std::size_t directional_hits=0,directional_stores=0,directional_evictions=0,directional_peak_bytes=0;
};
struct ReconciliationScore {
    double log_unconditional = 0;
    double log_ascertainment_correction = 0;
    double log_likelihood = 0;
    std::size_t bilinear_operations = 0;
};
class ReconciliationBackend {
public:
    virtual ~ReconciliationBackend()=default;
    virtual ReconciliationScore evaluate(const Tree&,double eta=0) const=0;
    virtual std::unique_ptr<ReconciliationBackend> clone_parameters(DtlParameters) const=0;
    virtual double ascertainment_probability() const=0;
    virtual double extinction_residual() const {return 0;}
    virtual double finite_process_bound() const {return 0;}
    virtual LinearSolverStatistics linear_solver_statistics() const {return {};}
    virtual ReconciliationCacheStatistics cache_statistics() const {return {};}
    virtual std::size_t working_memory_bytes() const=0;
    virtual void enter_root_scan(const Tree&) const {}
    virtual void leave_root_scan() const {}
    virtual std::string numerical_diagnostics() const {return "null";}
};
class UndatedDtl : public ReconciliationBackend {
public:
    UndatedDtl(const Tree&, const QualityResult&, const std::map<std::string,std::string>&,
               DtlParameters, std::string origin="uniform", bool ascertainment=true,bool optimized=true,
               bool reuse_inside=true,RecipientAggregation reference_aggregation=RecipientAggregation::explicit_sum,
               ReferenceSolve reference_solve=ReferenceSolve::scalar,
               OptimizedRecipients optimized_recipients=OptimizedRecipients::positive_exceptions,
               std::vector<double> branch_weights={});
    ~UndatedDtl();
    UndatedDtl(const UndatedDtl&) = delete;
    UndatedDtl& operator=(const UndatedDtl&) = delete;
    Inside leaf(const std::string&) const;
    Inside join(const Inside&, const Inside&) const;
    double log_probability(const Inside&) const;
    ReconciliationScore evaluate(const Tree&, double eta=0) const override;
    const std::vector<double>& extinction() const;
    const std::vector<double>& biological_extinction() const;
    double ascertainment_probability() const override;
    double extinction_residual() const override;
    double finite_process_bound() const override;
    LinearSolverStatistics linear_solver_statistics() const override;
    ReconciliationCacheStatistics cache_statistics() const override;
    // Estimated owned working storage, excluding the shared immutable context.
    // Includes vector capacities and bounded inside-cache accounting, not RSS.
    std::size_t working_memory_bytes() const override;
    // Shares only immutable species/mapping/observation/origin configuration.
    // Rate-dependent extinction, solvers and inside caches are always rebuilt.
    std::unique_ptr<UndatedDtl> with_parameters(DtlParameters) const;
    std::unique_ptr<ReconciliationBackend> clone_parameters(DtlParameters p) const override {return with_parameters(p);}
    void enter_root_scan(const Tree& t) const override {begin_root_reuse(t);}
    void leave_root_scan() const override {end_root_reuse();}
private:
    friend class RootInsideReuse;
    void begin_root_reuse(const Tree&) const;
    void end_root_reuse() const;
    struct Impl;
    ReconciliationScore evaluate_legacy(const Tree&,double) const;
    ReconciliationScore evaluate_batched(const Tree&,double) const;
    std::vector<Inside> join_batched(const std::vector<std::pair<const Inside*,const Inside*>>&) const;
    explicit UndatedDtl(std::unique_ptr<Impl>);
    std::unique_ptr<Impl> impl_;
};
// Borrow one rate generation for a root scan. Only evaluated directions are
// stored; destruction (including an interrupted scan) releases all storage.
// No values are shared with a new parameter generation or the final verifier.
class RootInsideReuse {
public:
    RootInsideReuse(const ReconciliationBackend* model,const Tree& tree):model_(model) {if(model_) model_->enter_root_scan(tree);}
    ~RootInsideReuse() {if(model_) model_->leave_root_scan();}
    RootInsideReuse(const RootInsideReuse&)=delete;
    RootInsideReuse& operator=(const RootInsideReuse&)=delete;
private:
    const ReconciliationBackend* model_;
};
}
