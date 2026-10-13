#pragma once
#include "aioi/likelihood.hpp"
#include <array>

namespace aioi {
struct LocalMscEtaHint {
    double sequence_discordance=0,MSC_discordance=0,slope=0,information=0,anchor=0;
    double precision_factor() const {return information*slope*slope;}
    std::string json(std::string_view mode,double strength) const;
};
struct LocalMscOptions {
    double prior_mean=1;
    std::size_t max_windows=16,evaluation_budget=8192,profile_budget=96;
};
struct LocalMscWindow {
    std::array<std::string,4> genes,species;
    unsigned species_split=0,multicopy_species=0;
    std::array<double,3> prior{},log_sequence{},log_weight{};
    std::array<Tree,3> fitted_trees;
    bool profile_budget_limited=false;
};
// Proposal/diagnostic statistic only: never part of the DTLX objective or an
// event posterior. The effective quartet edge has an explicit exponential prior.
class LocalMscGuide {
    LocalMscOptions options_;
    std::vector<LocalMscWindow> windows_;
    std::size_t potential_windows_=0,evaluations_=0;
    mutable std::size_t rank_calls_=0,cache_hits_=0;
    mutable std::map<std::string,double> cache_;
public:
    LocalMscGuide(const Tree&,const std::map<std::string,std::string>&,
                  const Alignment&,LocalMscOptions={});
    static std::array<double,3> prior(double mean,unsigned concordant);
    static unsigned quartet_split(const Tree&,const std::array<std::string,4>&);
    const std::vector<LocalMscWindow>& windows() const {return windows_;}
    std::size_t evaluations() const {return evaluations_;}
    LocalMscEtaHint eta_hint() const;
    double rank(const Tree&) const;
    std::string diagnostics(const Tree&,std::string_view mode) const;
};
}
