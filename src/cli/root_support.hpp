#pragma once
#include "aioi/analysis.hpp"
#include "aioi/detail/directional.hpp"
#include "root_topology_text.hpp"

namespace aioi::detail {
struct RootPolicy {
    bool directional, alternative, homogeneous, profile;
};
RootPolicy root_policy(const AnalysisOptions&,const ValidationReport&);

std::string root_report_kind(bool mad,bool sequence,const std::string& evidence,const std::string& model);

struct RootSupportReport {
    struct Row {
        std::pair<NodeId, NodeId> edge;
        std::string fields;
    };
    std::string header = "null";
    std::vector<Row> rows;
    std::optional<detail::RootTopologyText> topology;

    void write(std::ostream& output);
};
struct RootEvidence {
    double reconciliation,prior,diagnostic,sampling;
    bool returned;
};
using RootEvidenceMap=std::map<std::pair<NodeId,NodeId>,RootEvidence>;
RootSupportReport conditional_roots(const Tree& tree,const ReconciliationBackend& dtl,double eta,bool mad_rooting,
                              bool emit_diagnostics,LossRootWeights* loss_weights,
                              const std::string& evidence,const detail::EdgeLogLikelihoods* seq,unsigned root_cycles,
                              const std::string& root_model,const detail::DirectionalFits& fits,bool dense_constant,
                              unsigned reference_workers,RootEvidenceMap* verified=nullptr);
}
