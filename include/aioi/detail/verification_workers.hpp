#pragma once
#include <algorithm>
#include <cstddef>

namespace aioi::detail {
inline constexpr unsigned max_postsearch_workers=4;
inline thread_local unsigned verification_workers=1;
bool reference_lu_prefers_paired_backward();
bool reference_lu_supports_four_workers();
constexpr unsigned positive_dtlx_verification_workers(unsigned requested,std::size_t tips,
        std::size_t species_nodes,bool intel_avx512) noexcept {
    if(requested==8 && tips>=8192 && species_nodes>=1999 && intel_avx512) return max_postsearch_workers;
    return std::min(2u,requested);
}

class VerificationWorkers {
public:
    explicit VerificationWorkers(unsigned requested) noexcept : previous_(verification_workers) {
        verification_workers=std::clamp(requested,1u,max_postsearch_workers);
    }
    ~VerificationWorkers() { verification_workers=previous_; }
    VerificationWorkers(const VerificationWorkers&)=delete;
    VerificationWorkers& operator=(const VerificationWorkers&)=delete;
private:
    unsigned previous_;
};
}
