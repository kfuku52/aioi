#pragma once
#include "aioi/history.hpp"
#include "aioi/reconciliation.hpp"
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
};
// Conditional MC supports integrate H, reconciliation and G root, keeping one
// shared fitted parameter vector. Marginal mode first refits that vector against
// the sum over roots of the returned unrooted G. No native Python dependency.
std::string event_decision_json(const Tree&,const QualityResult&,
    const std::map<std::string,std::string>&,DtlParameters,const std::string&,bool,
    const Tree&,double,const std::string&,double,const EventDecisionOptions&);
}
