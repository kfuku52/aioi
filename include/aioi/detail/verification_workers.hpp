#pragma once
#include <algorithm>
#include <cstddef>
#include <string_view>

namespace aioi::detail {
inline constexpr unsigned max_postsearch_workers=4;
inline constexpr unsigned max_dense_verification_workers=8;
constexpr unsigned postsearch_diagnostic_workers(unsigned requested,bool memory_limited,
        bool constant_undated,std::string_view reconciliation,double eta,
        std::size_t tips,std::size_t species_nodes) noexcept {
    if(requested<=1 || memory_limited || !constant_undated || tips<1000) return 1;
    if(reconciliation=="DTL") return std::min(requested,max_postsearch_workers);
    if(reconciliation=="DTLX" && tips>=8192 && species_nodes>=1999) {
        if(eta>0) return std::min(requested,max_postsearch_workers);
        if(eta==0 && requested>=max_postsearch_workers) return max_postsearch_workers;
    }
    return 1;
}
inline thread_local unsigned verification_workers=1;
bool reference_lu_prefers_paired_backward();
bool reference_lu_supports_four_workers();
bool reference_lu_supports_eight_workers();
constexpr unsigned positive_dtlx_verification_workers(unsigned requested,std::size_t tips,
        std::size_t species_nodes,bool intel_avx512) noexcept {
    if(requested>=8 && tips>=8192 && species_nodes>=1999 && intel_avx512) return max_postsearch_workers;
    return std::min(2u,requested);
}

class VerificationWorkers {
public:
    explicit VerificationWorkers(unsigned requested) noexcept : previous_(verification_workers) {
        verification_workers=std::clamp(requested,1u,max_dense_verification_workers);
    }
    ~VerificationWorkers() { verification_workers=previous_; }
    VerificationWorkers(const VerificationWorkers&)=delete;
    VerificationWorkers& operator=(const VerificationWorkers&)=delete;
private:
    unsigned previous_;
};
}
