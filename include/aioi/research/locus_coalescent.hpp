#pragma once
#include "aioi/research/coalescent.hpp"
#include <array>
#include <memory>
#include <cstdint>

namespace aioi::research {
struct LocusModelOptions {
    double duplication=0,transfer=0,loss=0,population_size=1;
    unsigned steps_per_epoch=4,max_events=2;
    std::size_t history_limit=200000;
    bool allow_transfer=false,ascertain_nonempty=true;
    bool continuous_monte_carlo=false;
    std::size_t samples=4096;
    std::uint64_t seed=0;
};
struct LocusModelScore {
    double log_probability=0,copy_count_probability=0,nonempty_probability=0;
    std::array<double,3> conditional_event_expectations{};
    std::size_t matching_histories=0,label_assignments=0;
    bool feasible=true;
    double monte_carlo_standard_error=0;
};
class LocusCoalescentModel {
    struct Impl;std::shared_ptr<Impl> impl_;
public:
    LocusCoalescentModel(const Tree& species,const LocusModelOptions&);
    LocusModelScore evaluate(const Tree& gene,const std::map<std::string,std::string>& mapping) const;
    std::size_t histories() const;
    double total_history_mass() const;
    double nonempty_probability() const;
    std::map<std::string,double> copy_count_distribution() const;
};
}
