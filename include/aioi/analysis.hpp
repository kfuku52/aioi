#pragma once
#include "aioi/search.hpp"
namespace aioi {
struct AnalysisOptions {
    ValidationOptions input;
    std::string parameter_mode="ml",root_search="adaptive";
    std::optional<std::filesystem::path> dtl_parameters,prefix;
    SubstitutionParameters substitution;
    SearchOptions search;
    bool force=false;
    bool sequence_seed=true;
    bool root_eta_profile=true;
    bool root_support=true;
    double x_penalty=0;
    std::vector<std::string> arguments;
};
int run_analysis(const AnalysisOptions&,bool infer);
}
