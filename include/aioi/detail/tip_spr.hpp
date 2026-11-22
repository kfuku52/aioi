#pragma once
#include "aioi/search.hpp"

namespace aioi::detail {
struct TipSprProposal {
    SprMove move;
    double pendant_length;
};
// Proposal order follows the longest input pendant branches. The caller checks
// applicability on the incumbent, which can change after each accepted move.
std::vector<TipSprProposal> propose_tip_spr(const Tree&,const Patterns&);
std::vector<TipSprProposal> propose_clade_spr(const Tree&,const Patterns&);
}
