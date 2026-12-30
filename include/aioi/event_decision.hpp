#pragma once
#include "aioi/history.hpp"
#include "aioi/reconciliation.hpp"
#include "aioi/json.hpp"
#include <cstdint>
namespace aioi {
struct EventDecisionOptions {
    std::string mode="off";
    std::string decoder="viterbi";
    std::size_t draws=512,refit_rounds=1;
    std::size_t candidates=128;
    double x_beta=1;
    double stability_margin=-1;
    std::uint64_t seed=0;
    bool hold_eta=false; // Preserve a constrained eta during marginal rate refits.
};
// Conditional MC supports integrate H, reconciliation and G root, keeping one
// shared fitted parameter vector. Marginal mode first refits that vector against
// the sum over roots of the returned unrooted G. No native Python dependency.
std::string event_decision_json(const Tree&,const QualityResult&,
    const std::map<std::string,std::string>&,DtlParameters,const std::string&,bool,
    const Tree&,double,const std::string&,double,const EventDecisionOptions&);
// Marginal occurrence counts on the fixed returned root, before hidden-cycle removal.
Json observable_loss_support(const Tree&, const QualityResult&,
    const std::map<std::string,std::string>&, DtlParameters, const std::string&, bool,
    const Tree&, double eta, std::size_t draws, std::uint32_t seed);
// Probabilities are keyed by the two original endpoints of the suppressed
// root edge. A one-tip tree uses (root, root).
using LossRootWeights = std::map<std::pair<NodeId,NodeId>,double>;
namespace detail {
Json::Array root_weight_rows(const Tree&,const LossRootWeights&,std::size_t draws=0,std::uint32_t seed=0);
inline std::string support_conditioning(bool mixed,bool mad) {
    return !mixed ? "returned_rooted_tree_and_fitted_parameters" :
        mad ? "unrooted_tree_and_fitted_parameters_mad_root_prior" :
              "unrooted_tree_and_fitted_parameters_equal_root_prior";
}
}
enum class SupportedEvents { off, dx, dtx };
struct SupportedCalls { Json losses, events, sampling; };
SupportedCalls observable_support(const Tree&, const QualityResult&,
    const std::map<std::string,std::string>&, DtlParameters, const std::string&, bool,
    const Tree&, double eta, std::size_t draws, std::uint32_t seed,
    const LossRootWeights* mixed_weights, bool mad_rooting, SupportedEvents);
Json mixed_root_loss_support(const Tree&, const QualityResult&,
    const std::map<std::string,std::string>&, DtlParameters, const std::string&, bool,
    const Tree&, double eta, std::size_t draws, std::uint32_t seed,
    const LossRootWeights&, bool mad_rooting);

}
