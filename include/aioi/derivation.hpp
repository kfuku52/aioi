#pragma once
#include "aioi/tree.hpp"
#include <array>
#include <limits>
#include <map>

namespace aioi {
struct QualityResult;
struct DtlParameters;
inline constexpr NodeId absent_node=std::numeric_limits<NodeId>::max();
enum class DlEventKind {leaf,duplication,speciation,hidden_speciation};
// Children are ordered event slots. Empty side trees remain marginalized in E.
struct DlDerivationEvent {
    DlEventKind kind=DlEventKind::leaf;
    NodeId gene=absent_node,species=absent_node;
    std::array<NodeId,2> gene_children{absent_node,absent_node};
    std::array<NodeId,2> species_children{absent_node,absent_node};
    NodeId marginalized_species=absent_node;
};
struct DlDerivation {
    Tree latent_tree;
    NodeId origin=absent_node;
    std::vector<DlDerivationEvent> events;
    double log_unconditional=0,log_ascertainment_correction=0,log_weight=0;
    double hidden_contraction_bound=1;
    std::size_t cells=0;
};
struct DlReplayScore {
    double log_unconditional=0,log_ascertainment_correction=0,log_weight=0;
};
// Fresh analytic DL extinction and event replay: no native inside/max cache,
// stored event factors or reconstructed score is used to calculate this weight.
DlReplayScore replay_dl_derivation(const Tree& species,const QualityResult&,
    const std::map<std::string,std::string>& mapping,DtlParameters,
    const std::string& origin,bool ascertainment,const Tree& observed,
    const DlDerivation&);
std::string dl_derivation_json(const DlDerivation&,const Tree& species);
namespace detail {
struct DlWeights {
    const std::vector<double>& ps;
    const std::vector<double>& pd;
    const std::vector<double>& extinction;
    const std::vector<double>& detection;
    const std::vector<double>& origin;
    const std::vector<double>& certificate;
    double mean_bound,z;
    bool ascertainment;
};
DlDerivation traceback_dl(const Tree&,const std::map<std::string,std::string>&,
    const Tree&,const DlWeights&,std::size_t max_cells);
std::vector<std::string> derivation_node_ids(const Tree&,const std::string& space);
std::vector<NodeId> derivation_postorder(const Tree&);
}
}
