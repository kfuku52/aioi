#pragma once
#include "aioi/search.hpp"

namespace aioi::detail {
struct DistanceSprProposal {
    SprMove move;
    double stem_length;
};
// Proposal order follows the longest input pendant branches. The caller checks
// applicability on the incumbent, which can change after each accepted move.
std::vector<DistanceSprProposal> propose_tip_spr(const Tree&,const Patterns&);
// All small-clade proposals refer to the same incumbent and are scored before a move.
std::vector<DistanceSprProposal> propose_clade_spr(const Tree&,const Patterns&);
}
