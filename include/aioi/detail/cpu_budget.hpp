#pragma once
#include <optional>

namespace aioi::detail {
// Process user + system time, in seconds. All nested searches share the
// analysis origin. Out-of-search final verification can still read elapsed time.
double process_cpu_seconds();
class CpuBudget {
public:
    using Clock = double (*)();
    explicit CpuBudget(std::optional<double> limit, Clock clock=process_cpu_seconds);
    ~CpuBudget();
    CpuBudget(const CpuBudget&)=delete;
    CpuBudget& operator=(const CpuBudget&)=delete;
    double elapsed() const { return clock_()-start_; }
    void finish_search() { limit_.reset(); }
    static bool expired() { return active_ && active_->limit_ && active_->elapsed()>=*active_->limit_; }
    static std::optional<double> snapshot() {
        return active_ ? std::optional<double>(active_->elapsed()) : std::nullopt;
    }
private:
    static thread_local CpuBudget* active_;
    CpuBudget* previous_;
    std::optional<double> limit_;
    Clock clock_;
    double start_;
};
}
