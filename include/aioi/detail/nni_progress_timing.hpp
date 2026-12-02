#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <optional>

namespace aioi::detail {
// Owner-thread timing of ordered cached NNI candidates in one search. The
// observer samples at its existing checkpoints, without timing each candidate.
class NniProgressTiming {
public:
    void begin(std::size_t search,std::size_t total) noexcept {
        if(search!=search_ || total!=total_) have_previous_=false;
        search_=search;
        total_=total;
        filled_=observations_=0;
        last_completed_=0;
        last_elapsed_=current_[0]=0;
        error_advantage_=0;
    }
    void observe(std::size_t completed,double elapsed) noexcept {
        if(completed<=last_completed_ || completed>total_ || elapsed<last_elapsed_) return;
        const double start=position(last_completed_),end=position(completed);
        while(filled_<bins && static_cast<double>(filled_+1)<=end) {
            ++filled_;
            const double fraction=(static_cast<double>(filled_)-start)/(end-start);
            current_[filled_]=last_elapsed_+fraction*(elapsed-last_elapsed_);
            if(have_previous_ && filled_>=2*window && filled_%window==0) compare_last_window();
        }
        ++observations_;
        last_completed_=completed;
        last_elapsed_=elapsed;
    }
    void finish() noexcept {
        // A truncated pass or a pass too short for the observer to sample
        // cannot describe the unseen part of a later scan.
        if(filled_!=bins) return;
        have_previous_=false;
        if(observations_<bins/4) return;
        // Uniform passes already have a local rate estimate. Require an
        // ordering effect of at least one second and one eighth of the pass.
        const double minimum=std::max(1.,last_elapsed_/8);
        for(std::size_t k=1;k<bins;++k) {
            const double uniform=last_elapsed_*static_cast<double>(k)/bins;
            if(std::abs(current_[k]-uniform)>minimum) {
                previous_=current_;
                have_previous_=true;
                break;
            }
        }
    }
    std::optional<double> remaining() const noexcept {
        if(!have_previous_ || observations_<2 || error_advantage_<0.25 || filled_<1 || filled_==bins) return {};
        const double fraction=position(last_completed_)-static_cast<double>(filled_);
        const double prior_now=previous_[filled_]+fraction*(previous_[filled_+1]-previous_[filled_]);
        // Four intervals follow sustained changes in the allocation or kernel
        // speed and average over variation between adjacent candidates.
        const auto anchor=filled_>window ? filled_-window : 0;
        const double prior_window=prior_now-previous_[anchor];
        const double current_window=last_elapsed_-current_[anchor];
        if(prior_window<=0 || current_window<=0) return {};
        return (previous_.back()-prior_now)*current_window/prior_window;
    }
private:
    static constexpr std::size_t bins=128,window=4;
    // Positive evidence requires predicting already completed work better
    // than the rolling estimate. Each fractional error lies between 0 and 1.
    void compare_last_window() noexcept {
        const auto k=filled_;
        const double actual=current_[k]-current_[k-window];
        const double recent=current_[k-window]-current_[k-2*window];
        const double last_reference=previous_[k-window]-previous_[k-2*window];
        if(actual<=0 || recent<=0 || last_reference<=0) return;
        const double predicted=recent*(previous_[k]-previous_[k-window])/last_reference;
        auto error=[actual](double v){return std::abs(v-actual)/(v+actual);};
        error_advantage_+=error(recent)-error(predicted);
    }
    double position(std::size_t completed) const noexcept {
        return static_cast<double>(completed)*bins/static_cast<double>(total_);
    }
    std::array<double,bins+1> previous_{},current_{};
    std::size_t search_=0,total_=0,filled_=0,observations_=0,last_completed_=0;
    double last_elapsed_=0,error_advantage_=0;
    bool have_previous_=false;
};
}
