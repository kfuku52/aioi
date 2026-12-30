#pragma once
#include <optional>
#include <atomic>

namespace aioi::detail {
// Process user + system time, in seconds. All nested searches share the
// analysis origin. Out-of-search final verification can still read elapsed time.
double process_cpu_seconds();
double monotonic_seconds();
class CpuBudget {
public:
    using Clock = double (*)();
    explicit CpuBudget(std::optional<double> limit, Clock clock=process_cpu_seconds,
                       std::optional<double> wall_limit={}, Clock wall_clock=monotonic_seconds);
    ~CpuBudget();
    CpuBudget(const CpuBudget&)=delete;
    CpuBudget& operator=(const CpuBudget&)=delete;
    double elapsed() const { return clock_()-start_; }
    double wall_elapsed() const { return wall_clock_()-wall_start_; }
    void watch(const std::atomic<int>* flag) { interrupt_=flag; }
    void finish_search() { interrupt_=nullptr; finish_boundary(); limit_.reset(); wall_limit_.reset(); reason_=nullptr; }
    // The boundary uses the analysis origin. Releasing its local stop must
    // neither restart the clocks nor clear a previously detected global stop.
    void start_boundary(double seconds) { boundary_limit_=seconds; }
    bool finish_boundary() {
        const bool reached=boundary_reached_;
        boundary_limit_.reset();
        boundary_reached_=false;
        return reached;
    }
    static bool boundary_reached() { return active_ && active_->boundary_reached_; }
    static bool expired() {
        if(!active_) return false;
        if(active_->interrupt_ && active_->interrupt_->load(std::memory_order_relaxed)) {
            active_->boundary_reached_=false;
            active_->reason_="interrupted";
        }
        if(!active_->reason_ && !active_->boundary_reached_) {
            const double wall=active_->wall_limit_?active_->wall_elapsed():0.;
            if(active_->wall_limit_ && wall>=*active_->wall_limit_) active_->reason_="max-wall-seconds";
            else if(active_->limit_&&active_->elapsed()>=*active_->limit_) active_->reason_="max-cpu-seconds";
            else if(active_->boundary_limit_ && wall>=*active_->boundary_limit_) active_->boundary_reached_=true;
        }
        return active_->reason_ || active_->boundary_reached_;
    }
    // Valid after a successful deadline poll during the search.
    static const char* stop_reason() { return active_->boundary_reached_?"dtlx-boundary-wall-fraction":active_->reason_; }
    static bool cpu_limited() { return active_ && active_->limit_.has_value(); }
    static std::optional<double> snapshot() {
        return active_ ? std::optional<double>(active_->elapsed()) : std::nullopt;
    }
    // Workers plan against the next stop. Progress reports the global allowance.
    static std::optional<double> wall_remaining() {
        if(active_ && active_->boundary_limit_) return *active_->boundary_limit_-active_->wall_elapsed();
        return global_wall_remaining();
    }
    static std::optional<double> global_wall_remaining() {
        if(!active_||!active_->wall_limit_) return std::nullopt;
        return *active_->wall_limit_-active_->wall_elapsed();
    }
private:
    static thread_local CpuBudget* active_;
    CpuBudget* previous_;
    std::optional<double> limit_;
    Clock clock_;
    double start_;
    std::optional<double> wall_limit_;
    Clock wall_clock_;
    double wall_start_;
    std::optional<double> boundary_limit_;
    bool boundary_reached_=false;
    const char* reason_=nullptr;
    const std::atomic<int>* interrupt_=nullptr;
};
}
