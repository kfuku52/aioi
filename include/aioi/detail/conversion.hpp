#pragma once
#include "aioi/json.hpp"
#include "aioi/likelihood.hpp"
#include <functional>

namespace aioi { struct DtlParameters; }
namespace aioi::detail {
// Read-only for all workers in a topology scan. Rates may change only
// between scans, when the new opportunity set must be scored again.
struct ConversionAncestry {
    const QualityResult& quality;
    const DtlParameters& rates;
    const double& eta;
    const std::string& origin;
    bool conditioned;
};
// Conditional on the returned rooted gene tree and fitted model. The
// conversion process acts on DNA emissions and leaves copy counts unchanged.
Json recurrent_conversion_profile(const Tree&,const Tree& species,const Alignment&,const Substitution&,
                        const std::map<std::string,std::string>& mapping,
                        double log_sequence,double mean_length,double distance,
                        const ConversionAncestry* ancestry=nullptr);
// Scope to one serial branch sweep. All referenced inputs must outlive
// the scorer and only the gene edge lengths may change between calls.
// Each call takes the trial's background log likelihood for replay.
std::function<double(double)> recurrent_branch_scorer(const Tree&,const Tree& species,
                        const Alignment&,const Substitution&,const std::map<std::string,std::string>& mapping,
                        double mean_length,double distance,const ConversionAncestry* ancestry=nullptr);
Json ancestral_conversion_profile(const Tree&,const Tree& species,const Alignment&,const Substitution&,
                        const std::map<std::string,std::string>& mapping,
                        double log_sequence,double mean_length,double distance,
                        const ConversionAncestry* ancestry=nullptr);
double terminal_log_ratio(const Tree&,const Alignment&,const Substitution&,
                          const std::map<std::string,std::string>& mapping,
                          double log_sequence,double mean_length,double distance);
Json conversion_profile(const Tree&,const Alignment&,const Substitution&,
                        const std::map<std::string,std::string>& mapping,
                        double log_sequence,double log_reconciliation,
                        double mean_length,double distance);
}
