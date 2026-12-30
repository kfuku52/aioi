#pragma once
#include "support.hpp"
#include "aioi/memory.hpp"

namespace aioi::detail {
struct SupportSource {
    Json record;
    std::string digest;
    AnalysisOptions settings;
    int code;
    bool bound;
    bool interrupted() const {return code==130 || code==143;}
};
struct VerifiedFit {
    ValidationReport data;
    Tree gene;
    DtlParameters rates;
    double eta;
    Substitution substitution;
};
struct ReplaySampling {
    SupportedEvents events;
    std::size_t draws;
    std::uint32_t seed;
    bool mixed, directional, reuse;
    LossRootWeights weights;
};

SupportSource read_source(const SupportOptions&,std::optional<MemoryBudget>&);
ValidationReport original_data(const SupportSource&,AnalysisOptions&,
                               std::vector<std::filesystem::path>&,std::optional<DtlParameters>& start);
void verify_completion(const SupportSource&,const AnalysisOptions&,const ValidationReport&,const Tree&);
VerifiedFit verify_fit(const SupportSource&,std::optional<MemoryBudget>&,
                       std::vector<std::filesystem::path>&);
ReplaySampling replay_sampling(const SupportSource&,const VerifiedFit&,const AnalysisOptions&);
}
