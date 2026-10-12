#pragma once
#include "aioi/input.hpp"
#include <memory>

namespace aioi {
struct DtlParameters { double duplication=.1, transfer=.1, loss=.1; };
struct Inside {
    std::vector<double> values;
    std::vector<unsigned> counts;
    double log_scale = 0;
};
struct LinearSolverStatistics {std::size_t iterative=0,dense=0,triangular=0,max_iterations=0;double contraction_bound=1;};
struct ReconciliationScore {
    double log_unconditional = 0;
    double log_ascertainment_correction = 0;
    double log_likelihood = 0;
    std::size_t bilinear_operations = 0;
};
class UndatedDtl {
public:
    UndatedDtl(const Tree&, const QualityResult&, const std::map<std::string,std::string>&,
               DtlParameters, std::string origin="uniform", bool ascertainment=true,bool optimized=true);
    ~UndatedDtl();
    UndatedDtl(const UndatedDtl&) = delete;
    UndatedDtl& operator=(const UndatedDtl&) = delete;
    Inside leaf(const std::string&) const;
    Inside join(const Inside&, const Inside&) const;
    double log_probability(const Inside&) const;
    ReconciliationScore evaluate(const Tree&, double eta=0) const;
    const std::vector<double>& extinction() const;
    const std::vector<double>& biological_extinction() const;
    double ascertainment_probability() const;
    double extinction_residual() const;
    double finite_process_bound() const;
    LinearSolverStatistics linear_solver_statistics() const;
private:
    struct Impl;
    std::unique_ptr<Impl> impl_;
};
}
