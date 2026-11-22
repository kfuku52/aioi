#pragma once
#include <algorithm>

namespace aioi::detail {
inline constexpr unsigned max_postsearch_workers=4;
inline thread_local unsigned verification_workers=1;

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
