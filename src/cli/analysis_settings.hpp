#pragma once
#include "aioi/analysis.hpp"

namespace aioi::detail {
// Analysis and replay use the same validation and effective settings.
struct SearchSettings {
    bool free_rate,r4,fit_r4_line,explicit_positive_tree;
};
bool has_option(const AnalysisOptions&,std::string_view key);
void check_search_options(const AnalysisOptions&,bool infer);
std::size_t prepare_x_options(AnalysisOptions&,const ValidationReport&);
void search_limits(AnalysisOptions&,bool infer,std::size_t tips);
void check_event_options(const AnalysisOptions&,const ValidationReport&,bool infer);
bool configure_conversion(AnalysisOptions&,ValidationReport&,bool infer);
bool terminal_enabled(const AnalysisOptions&,const ValidationReport&,bool infer,bool loss_model);
SearchSettings configure_search(AnalysisOptions&,const ValidationReport&,bool infer);
std::string model_start(AnalysisOptions&,const ValidationReport&);
void check_diagnostics(const AnalysisOptions&,const ValidationReport&,bool infer);
void check_positive_start(const AnalysisOptions&,std::size_t available);
SubstitutionParameters initial_substitution(const AnalysisOptions&,const ValidationReport&,bool select_conversion);
Tree initial_gene_tree(const AnalysisOptions&,const ValidationReport&,bool infer,
                       std::size_t& initialized,std::size_t& repaired_zero_branches);
}
