#pragma once

#include <algorithm>
#include <array>
#include <chrono>
#include <cstddef>
#include <optional>

namespace aioi::detail {

class ProgressRate {
public:
    using Clock=std::chrono::steady_clock;
    static constexpr auto checkpoint_interval=std::chrono::milliseconds(100);
    struct Estimate {
        std::optional<double> seconds_per_unit;
        Clock::time_point last_completion;
        double stale_after_seconds=1.;
    };

    void begin(Clock::time_point start,bool batched) noexcept {
        batched_=batched;
        last_completion_=samples_[0].time=start;
    }

    Estimate observe(std::size_t completed,Clock::time_point now) noexcept {
        if(completed>observed_) {
            if(batched_ && observed_)
                current_gap_=std::max(current_gap_,std::chrono::duration<double>(now-last_completion_).count());
            observed_=completed;
            last_completion_=now;
        }
        const auto interval=batched_?std::chrono::seconds(5):checkpoint_interval;
        const auto n=batched_?samples_.size():5;
        const auto latest=(oldest_+count_-1)%n;
        const auto& previous=samples_[latest];
        if(completed>previous.completed && now-previous.time>=interval) {
            samples_[(latest+1)%n]={now,completed,current_gap_};
            current_gap_=0.;
            if(count_==n) oldest_=(oldest_+1)%n;
            else ++count_;
        }
        Estimate estimate;
        estimate.last_completion=last_completion_;
        const auto& last=samples_[(oldest_+count_-1)%n];
        const auto& first=samples_[oldest_];
        const auto units=last.completed-first.completed;
        const auto measured=last.time-first.time;
        if(units<4 || (batched_ && measured<std::chrono::seconds(30))) return estimate;
        estimate.seconds_per_unit=std::chrono::duration<double>(measured).count()/static_cast<double>(units);
        if(batched_) {
            double pause=current_gap_;
            for(std::size_t i=1;i<count_;++i) pause=std::max(pause,samples_[(oldest_+i)%n].gap_seconds);
            estimate.stale_after_seconds=std::clamp(2.*pause,1.,60.);
        }
        return estimate;
    }

private:
    struct Sample {Clock::time_point time;std::size_t completed=0;double gap_seconds=0.;};
    // Keep up to a minute of 5-second observations for batched scans.
    std::array<Sample,13> samples_{};
    Clock::time_point last_completion_;
    std::size_t oldest_=0,count_=1,observed_=0;
    double current_gap_=0.;
    bool batched_=false;
};

}
