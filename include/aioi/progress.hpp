#pragma once
#include "aioi/search.hpp"
#include <array>
#include <chrono>
#include <filesystem>
#include <memory>
#include <string_view>

namespace aioi {
// Optional observation only. The writer thread receives owned snapshots and
// never reads a tree, model, search counter reference or numerical workspace.
class ProgressSearch;
class ProgressPhase;
class ProgressStage;
class ProgressWork;
class ProgressSession {
public:
    ProgressSession(const std::filesystem::path&,double interval_seconds,
                    std::size_t evaluation_cap,bool force=false);
    ~ProgressSession();
    ProgressSession(const ProgressSession&)=delete;
    ProgressSession& operator=(const ProgressSession&)=delete;
    void auxiliary_evaluations(std::size_t) noexcept;
    void analysis_state(std::string_view phase,const SearchResult&) noexcept;
    void finish(const SearchResult&,int exit_code) noexcept;
private:
    friend class ProgressSearch;friend class ProgressPhase;friend class ProgressStage;friend class ProgressWork;
    friend void progress_poll() noexcept;
    friend void progress_mark(std::string_view) noexcept;
    friend void progress_round_start() noexcept;
    struct Impl;
    std::unique_ptr<Impl> impl_;
    ProgressSession* previous_=nullptr;
    ProgressSearch* search_=nullptr;
    ProgressWork* work_=nullptr;
    std::string_view stage_="initialization",phase_="initialization";
    std::size_t completed_evaluations_=0,auxiliary_=0,next_search_=0;
    void publish(std::string_view,bool force,bool refresh=false) noexcept;
};
class ProgressSearch {
public:
    ProgressSearch(const SearchResult&,std::string_view objective_kind) noexcept;
    ~ProgressSearch();
    ProgressSearch(const ProgressSearch&)=delete;
    ProgressSearch& operator=(const ProgressSearch&)=delete;
private:
    friend class ProgressSession;
    friend class ProgressWork;
    friend void progress_round_start() noexcept;
    ProgressSession* session_=nullptr;
    ProgressSearch* previous_=nullptr;
    const SearchResult& result_;
    std::string_view objective_kind_;
    std::size_t id_=0;
    double round_start_=0;
    bool round_started_=false;
};
class ProgressPhase {
public:
    explicit ProgressPhase(std::string_view) noexcept;
    ~ProgressPhase();
    ProgressPhase(const ProgressPhase&)=delete;
    ProgressPhase& operator=(const ProgressPhase&)=delete;
private:
    ProgressSession* session_=nullptr;
    std::string_view previous_;
};
enum class ProgressOrder { unspecified, cached_nni };
// One pass with a known denominator. Report units after their work returns.
class ProgressWork {
public:
    ProgressWork(std::string_view unit,std::optional<std::size_t> total) noexcept;
    ProgressWork(std::string_view unit,std::optional<std::size_t> total,ProgressOrder order) noexcept;
    ~ProgressWork();
    ProgressWork(const ProgressWork&)=delete;
    ProgressWork& operator=(const ProgressWork&)=delete;
    static bool enabled() noexcept;
    void advance() noexcept {if(session_) observe(completed_+1);}
    void advance_candidate(const JointScore&) noexcept;
    void observe(std::size_t completed) noexcept;
private:
    friend class ProgressSession;
    using Clock=std::chrono::steady_clock;
    struct Sample {Clock::time_point time;std::size_t completed=0;};
    ProgressSession* session_=nullptr;
    ProgressWork* previous_=nullptr;
    std::string_view unit_;
    std::size_t total_=0,completed_=0,observed_completed_=0;
    std::optional<JointScore> best_candidate_;
    std::size_t best_candidate_position_=0;
    Clock::time_point last_completion_,pass_start_;
    bool ordered_nni_=false;
    std::array<Sample,5> samples_{};
    std::size_t oldest_=0,sample_count_=1;
    std::optional<double> seconds_per_unit(Clock::time_point now) noexcept;
};
class ProgressStage {
public:
    explicit ProgressStage(std::string_view) noexcept;
    ~ProgressStage();
    ProgressStage(const ProgressStage&)=delete;
    ProgressStage& operator=(const ProgressStage&)=delete;
private:
    ProgressSession* session_=nullptr;
    std::string_view previous_;
};
void progress_poll() noexcept;
void progress_mark(std::string_view action) noexcept;
void progress_round_start() noexcept;
}
