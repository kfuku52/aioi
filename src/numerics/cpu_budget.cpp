#include "aioi/detail/cpu_budget.hpp"
#include "aioi/error.hpp"
#include <cmath>
#include <chrono>
#include <time.h>

namespace aioi::detail {
double process_cpu_seconds() {
    timespec now{};
    if(clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&now)!=0)
        throw Error(ExitCode::resource,"Cannot read the process CPU clock");
    return static_cast<double>(now.tv_sec)+static_cast<double>(now.tv_nsec)*1e-9;
}
thread_local CpuBudget* CpuBudget::active_=nullptr;
double monotonic_seconds() {
    return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
}
CpuBudget::CpuBudget(std::optional<double> limit, Clock clock, std::optional<double> wall_limit, Clock wall_clock)
    : previous_(active_),limit_(limit),clock_(clock),start_(clock_()),wall_limit_(wall_limit),
      wall_clock_(wall_clock),wall_start_(wall_clock_()) {
    if(limit && (!std::isfinite(*limit) || *limit<=0)) invalid("max-cpu-seconds must be positive and finite");
    if(wall_limit && (!std::isfinite(*wall_limit) || *wall_limit<=0)) invalid("max-wall-seconds must be positive and finite");
    active_=this;
}
CpuBudget::~CpuBudget() { active_=previous_; }
}
