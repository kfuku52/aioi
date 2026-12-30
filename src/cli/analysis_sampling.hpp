#pragma once
#include "aioi/analysis.hpp"

namespace aioi {
class ProgressSession;
namespace detail {
void directional_support(SupportedCalls&,const AnalysisOptions&,const Tree&,const LossRootWeights&);

// One decision about eligibility and explicit controls governs root
// preparation, resource errors and the final support reports.
class AnalysisSampling {
    const AnalysisOptions& options;
    bool loss_model,explicit_sampling,sampling_enabled;
    bool mix_losses=false,event_possible=false,skip_mixed_weights=false;
public:
    AnalysisSampling(const AnalysisOptions&,bool constant_dtlx,bool legacy=false);
    bool required() const {return explicit_sampling;}
    bool enabled() const {return sampling_enabled;}
    bool prepare_roots(const ValidationReport&,const SearchResult&,DtlParameters,double eta,
                       bool profile,bool interrupted);
    SupportedCalls report_calls(const ValidationReport&,const SearchResult&,DtlParameters,double eta,
                                const LossRootWeights&,bool directional,bool interrupted,ProgressSession*) const;
};
}
}
