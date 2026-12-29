#include "aioi/detail/cpu_budget.hpp"
#include "aioi/detail/gzip.hpp"
#include "aioi/detail/nni_progress_timing.hpp"
#include "aioi/progress.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <chrono>
#include <cerrno>
#include <cmath>
#include <condition_variable>
#include <cstdio>
#include <cstring>
#include <ctime>
#include <exception>
#include <fcntl.h>
#include <fstream>
#include <iomanip>
#include <limits>
#include <mutex>
#include <sstream>
#include <thread>
#include <unistd.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <zlib.h>
#ifdef __APPLE__
#include <mach/mach.h>
#endif

namespace aioi {
namespace {
using Clock=std::chrono::steady_clock;
thread_local ProgressSession* active=nullptr;
struct WorkSnapshot {
    std::string unit;
    std::size_t completed,total;
    std::optional<double> seconds_per_unit,ordered_remaining;
    Clock::time_point last_completion;
    double stale_after_seconds;
    std::optional<JointScore> best_candidate;
    std::size_t best_candidate_position;
};
struct Snapshot {
    std::string scope="analysis",stage="initialization",phase="initialization",action="analysis_start",kind="unknown",stop_reason;
    std::size_t search_id=0,round=0,evaluations=0,total=0,accepted=0,branch_updates=0;
    JointScore score;
    bool has_score=false,has_round_delta=false,budget_exhausted=false;
    double round_delta=0;
    std::optional<double> cpu=detail::CpuBudget::snapshot();
    std::optional<double> wall_budget_remaining=detail::CpuBudget::global_wall_remaining();
    std::optional<WorkSnapshot> work;
    int exit_code=-1;
    Clock::time_point observed=Clock::now();
};
std::string num(double value) {if(!std::isfinite(value)) return "null";std::ostringstream out;out<<std::setprecision(17)<<value;return out.str();}
std::optional<double> remaining_time(const WorkSnapshot& work,Clock::time_point now) {
    if(work.completed==work.total) return 0.;
    if(!work.seconds_per_unit) return std::nullopt;
    const auto pace=*work.seconds_per_unit;
    const double age=std::chrono::duration<double>(now-work.last_completion).count();
    const double remaining=work.ordered_remaining.value_or(pace*static_cast<double>(work.total-work.completed))-age;
    if(age>std::max(work.stale_after_seconds,3*pace)||remaining<=0) return std::nullopt;
    return remaining;
}
std::optional<std::uint64_t> resident_bytes() {
#ifdef __APPLE__
    mach_task_basic_info_data_t info{};mach_msg_type_number_t count=MACH_TASK_BASIC_INFO_COUNT;
    if(task_info(mach_task_self(),MACH_TASK_BASIC_INFO,reinterpret_cast<task_info_t>(&info),&count)!=KERN_SUCCESS) return {};
    return info.resident_size;
#elif defined(__linux__)
    std::ifstream in("/proc/self/statm");std::uint64_t size=0,pages=0;const auto page_size=sysconf(_SC_PAGESIZE);
    if(!(in>>size>>pages)||page_size<=0) return {};
    return pages*static_cast<std::uint64_t>(page_size);
#else
    return {};
#endif
}
std::optional<std::uint64_t> peak_bytes() {
    rusage usage{};if(getrusage(RUSAGE_SELF,&usage)!=0) return {};
    auto value=static_cast<std::uint64_t>(usage.ru_maxrss);
#ifndef __APPLE__
    value*=1024;
#endif
    return value;
}
std::string timestamp() {
    const auto now=std::chrono::system_clock::now();const auto seconds=std::chrono::system_clock::to_time_t(now);
    std::tm utc{};gmtime_r(&seconds,&utc);char buffer[32];std::strftime(buffer,sizeof(buffer),"%Y-%m-%dT%H:%M:%SZ",&utc);return buffer;
}
}
struct ProgressSession::Impl {
    std::unique_ptr<std::FILE,decltype(&std::fclose)> file{nullptr,&std::fclose};
    std::unique_ptr<gzFile_s,decltype(&gzclose)> gzip{nullptr,&gzclose};
    std::mutex mutex;std::condition_variable changed;std::thread worker;
    Snapshot state,previous_record;bool stopping=false,failed=false,finished=false,have_previous=false;
    detail::NniProgressTiming nni_timing;
    std::size_t cap,sequence=0;double interval;Clock::time_point start=Clock::now(),next_poll=start;
    int exceptions=std::uncaught_exceptions();
    Impl(const std::filesystem::path& path,double seconds,std::size_t evaluation_cap,bool force):cap(evaluation_cap),interval(seconds) {
        if(!std::isfinite(seconds)||seconds<.001||seconds>86400) invalid("progress-interval must be in [0.001,86400] seconds");
        int flags=O_WRONLY|O_CREAT|O_NONBLOCK|(force?O_TRUNC:O_EXCL);
#ifdef O_NOFOLLOW
        flags|=O_NOFOLLOW;
#endif
        const int fd=::open(path.c_str(),flags,0666);
        if(fd<0) {if(errno==EEXIST) invalid("Progress output exists (use --force): "+path.string());throw Error(ExitCode::resource,"Cannot open progress log: "+path.string()+": "+std::strerror(errno));}
        struct stat info{};
        if(fstat(fd,&info)!=0||!S_ISREG(info.st_mode)) {::close(fd);invalid("Progress log must be a regular file");}
        if(detail::gzip_path(path)) gzip.reset(gzdopen(fd,"wb"));
        else file.reset(fdopen(fd,"w"));
        if(!file && !gzip) {::close(fd);throw Error(ExitCode::resource,"Cannot open progress stream");}
        write(state,"analysis_start");
        worker=std::thread([this] {
            try {
            std::unique_lock lock(mutex);
            while(!changed.wait_for(lock,std::chrono::duration<double>(interval),[this]{return stopping;})) write(state,"periodic");
            } catch(...) {disable();}
        });
    }
    void failure() noexcept {
        if(!failed) std::fputs("aioi: progress logging failed; inference continues without further progress records\n",stderr);
        failed=true;
    }
    void disable() noexcept {
        try {std::lock_guard lock(mutex);failure();} catch(...) {/* A broken observer must not terminate inference. */}
    }
    bool write_line(std::string_view line) {
        if(!gzip)
            return std::fwrite(line.data(),1,line.size(),file.get())==line.size() && std::fflush(file.get())==0;
        // Finish a member per snapshot so even a live reader sees complete
        // records with CRCs. The next gzwrite starts another member.
        return line.size()<=std::numeric_limits<int>::max() &&
               gzwrite(gzip.get(),line.data(),static_cast<unsigned>(line.size()))==static_cast<int>(line.size()) &&
               gzflush(gzip.get(),Z_FINISH)==Z_OK;
    }
    void write(const Snapshot& value,std::string_view event) noexcept {
        if(failed) return;
        try {
            const auto now=Clock::now();const bool same=have_previous&&value.scope==previous_record.scope&&value.search_id==previous_record.search_id&&value.stage==previous_record.stage;
            const double age=std::chrono::duration<double>(now-value.observed).count();
            const double ll=value.score.sequence+value.score.reconciliation;
            std::ostringstream out;out<<std::setprecision(17);
            out<<"{\"schema_version\":\"0.1.0\",\"kind\":\"aioi_inference_progress\",\"record\":"<<++sequence
               <<",\"timestamp_utc\":"<<json_string(timestamp())<<",\"elapsed_seconds\":"<<std::chrono::duration<double>(now-start).count()
               <<",\"snapshot_cpu_seconds\":"<<(value.cpu?num(*value.cpu):"null")
               <<",\"snapshot_age_seconds\":"<<age
               <<",\"event\":"<<json_string(event)<<",\"scope\":"<<json_string(value.scope)<<",\"stage\":"<<json_string(value.stage)
               <<",\"phase\":"<<json_string(value.phase)<<",\"action\":"<<json_string(value.action)
               <<",\"search_id\":"<<(value.search_id?std::to_string(value.search_id):"null")<<",\"round\":"<<value.round
               <<",\"evaluations\":"<<value.evaluations<<",\"total_evaluations\":"<<value.total<<",\"evaluation_cap\":"<<cap
               <<",\"score_semantics\":\"committed_incumbent_at_last_safe_checkpoint\",\"objective_kind\":"<<json_string(value.kind)
               <<",\"log_sequence\":"<<(value.has_score?num(value.score.sequence):"null")
               <<",\"log_reconciliation\":"<<(value.has_score?num(value.score.reconciliation):"null")
               <<",\"log_parameter_prior\":"<<(value.has_score?num(value.score.parameter_prior):"null")
               <<",\"log_likelihood\":"<<(value.has_score?num(ll):"null")<<",\"objective\":"<<(value.has_score?num(value.score.objective):"null")
               <<",\"objective_delta_since_previous\":"<<(same&&value.has_score&&previous_record.has_score?num(value.score.objective-previous_record.score.objective):"null")
               <<",\"log_likelihood_delta_since_previous\":"<<(same&&value.has_score&&previous_record.has_score?num(ll-(previous_record.score.sequence+previous_record.score.reconciliation)):"null")
               <<",\"round_objective_improvement\":"<<(value.has_round_delta?num(value.round_delta):"null")
               <<",\"accepted_moves\":"<<value.accepted<<",\"branch_updates\":"<<value.branch_updates
               <<",\"budget_exhausted\":"<<(value.budget_exhausted?"true":"false")<<",\"stop_reason\":"<<json_string(value.stop_reason)
               <<",\"exit_code\":"<<(value.exit_code<0?"null":std::to_string(value.exit_code));
            out<<",\"search_wall_budget_remaining_seconds\":";
            if(value.wall_budget_remaining&&event!="aborted"&&event!="complete")
                out<<num(std::max(0.,*value.wall_budget_remaining-age));
            else out<<"null";
            out<<",\"phase_work\":";
            if(value.work&&!value.budget_exhausted&&event!="aborted") {
                const auto& work=*value.work;
                const auto remaining=remaining_time(work,now);
                out<<"{\"unit\":"<<json_string(work.unit)<<",\"completed\":"<<work.completed
                   <<",\"total\":"<<work.total<<",\"estimated_remaining_seconds\":"<<(remaining?num(*remaining):"null");
                if(work.best_candidate) {
                    const auto& score=*work.best_candidate;
                    out<<",\"best_evaluated_candidate\":{\"position\":"<<work.best_candidate_position
                       <<",\"objective\":"<<num(score.objective)
                       <<",\"log_sequence\":"<<num(score.sequence)
                       <<",\"log_reconciliation\":"<<num(score.reconciliation)<<'}';
                }
                out<<'}';
            } else out<<"null";
            const auto rss=resident_bytes(),peak=peak_bytes();
            out<<",\"rss_bytes\":"<<(rss?std::to_string(*rss):"null")<<",\"peak_rss_bytes\":"<<(peak?std::to_string(*peak):"null")<<"}\n";
            if(!write_line(out.view())) {failure();return;}
            previous_record=value;have_previous=true;
        } catch(...) {failure();}
    }
    void store(Snapshot value,bool force) noexcept {
        try {std::lock_guard lock(mutex);state=std::move(value);if(force) write(state,"update");} catch(...) {disable();}
    }
    ~Impl() {
        {std::lock_guard lock(mutex);stopping=true;if(!finished) {state.action=std::uncaught_exceptions()>exceptions?"exception":"session_closed";write(state,"aborted");}}
        changed.notify_all();if(worker.joinable()) worker.join();
        if(gzip && gzclose(gzip.release())!=Z_OK) failure();
        if(file && std::fclose(file.release())!=0) failure();
    }
};
ProgressSession::ProgressSession(const std::filesystem::path& path,double interval,std::size_t cap,bool force)
    :impl_(std::make_unique<Impl>(path,interval,cap,force)),previous_(active) {active=this;}
ProgressSession::~ProgressSession() {active=previous_;}
void ProgressSession::publish(std::string_view action,bool force,bool refresh) noexcept {
    try {
        const auto now=Clock::now();if(!force&&!refresh&&now<impl_->next_poll) return;
        impl_->next_poll=now+detail::ProgressRate::checkpoint_interval;
        Snapshot value;value.stage=stage_;value.phase=phase_;value.action=action;value.observed=now;value.total=completed_evaluations_+auxiliary_;
        if(search_) {
            const auto& result=search_->result_;value.scope="search";value.search_id=search_->id_;value.round=result.rounds;
            value.evaluations=result.evaluations;value.total+=result.evaluations;value.score=result.score;value.has_score=result.evaluations!=0;
            value.kind=search_->objective_kind_;value.accepted=result.accepted_moves;value.branch_updates=result.branch_updates;
            value.budget_exhausted=result.budget_exhausted && !detail::CpuBudget::boundary_reached();
            value.stop_reason=result.stop_reason;
            value.has_round_delta=search_->round_started_;value.round_delta=result.score.objective-search_->round_start_;
        }
        if(work_) {
            const auto rate=work_->rate_.observe(work_->completed_,now);
            std::optional<double> ordered_remaining;
            if(work_->ordered_nni_) {
                impl_->nni_timing.observe(work_->completed_,std::chrono::duration<double>(now-work_->pass_start_).count());
                ordered_remaining=impl_->nni_timing.remaining();
            }
            value.work=WorkSnapshot{std::string(work_->unit_),work_->completed_,work_->total_,rate.seconds_per_unit,
                                    ordered_remaining,rate.last_completion,rate.stale_after_seconds,
                                    work_->best_candidate_,work_->best_candidate_position_};
        }
        impl_->store(std::move(value),force);
    } catch(...) {impl_->disable();}
}
void ProgressSession::auxiliary_evaluations(std::size_t n) noexcept {auxiliary_=n;publish("auxiliary_evaluations",true);}
void ProgressSession::analysis_state(std::string_view phase,const SearchResult& result) noexcept {
    try {
    Snapshot value;value.stage="finalization";value.phase=phase;value.action="phase_start";value.kind="returned_result_objective";
        if(phase=="complete") value.wall_budget_remaining.reset();
    value.round=result.rounds;value.evaluations=value.total=result.evaluations;value.score=result.score;value.has_score=result.evaluations!=0;
    value.accepted=result.accepted_moves;value.branch_updates=result.branch_updates;value.budget_exhausted=result.budget_exhausted;value.stop_reason=result.stop_reason;
    impl_->store(std::move(value),true);
    } catch(...) {impl_->disable();}
}
void ProgressSession::finish(const SearchResult& result,int code) noexcept {
    try {
    analysis_state("complete",result);
    {std::lock_guard lock(impl_->mutex);impl_->state.action="complete";impl_->state.exit_code=code;impl_->state.observed=Clock::now();impl_->write(impl_->state,"complete");impl_->finished=true;impl_->stopping=true;}
    impl_->changed.notify_all();
    } catch(...) {impl_->disable();}
}
ProgressSearch::ProgressSearch(const SearchResult& result,std::string_view kind) noexcept:session_(active),result_(result),objective_kind_(kind) {
    if(session_) {previous_=session_->search_;session_->search_=this;id_=++session_->next_search_;session_->publish("search_start",true);}
}
ProgressSearch::~ProgressSearch() {
    if(session_) {session_->publish("search_end",true);session_->completed_evaluations_+=result_.evaluations;session_->search_=previous_;}
}
ProgressPhase::ProgressPhase(std::string_view phase) noexcept:session_(active) {if(session_) {previous_=session_->phase_;session_->phase_=phase;session_->publish("checkpoint",false);}}
ProgressPhase::~ProgressPhase() {if(session_) {session_->phase_=previous_;session_->publish("checkpoint",false);}}
bool ProgressWork::enabled() noexcept {return active!=nullptr;}
ProgressWork::ProgressWork(std::string_view unit,std::optional<std::size_t> total) noexcept
    :ProgressWork(unit,total,ProgressOrder::unspecified) {}
ProgressWork::ProgressWork(std::string_view unit,std::optional<std::size_t> total,ProgressOrder order) noexcept {
    if(!active||!total||!*total) return;
    session_=active;
    unit_=unit;
    total_=*total;
    previous_=session_->work_;
    session_->work_=this;
    pass_start_=Clock::now();
    rate_.begin(pass_start_,order==ProgressOrder::batched_spr);
    ordered_nni_=order==ProgressOrder::cached_nni && session_->search_ && !previous_;
    if(ordered_nni_) session_->impl_->nni_timing.begin(session_->search_->id_,total_);
    session_->publish("checkpoint",/*force=*/false,/*refresh=*/true);
}
ProgressWork::~ProgressWork() {
    if(!session_) return;
    if(ordered_nni_) {
        auto& timing=session_->impl_->nni_timing;
        timing.observe(completed_,std::chrono::duration<double>(Clock::now()-pass_start_).count());
        timing.finish();
    }
    session_->work_=previous_;
    session_->publish("checkpoint",/*force=*/false,/*refresh=*/true);
}
void ProgressWork::observe(std::size_t completed) noexcept {
    if(!session_||completed<=completed_) return;
    completed_=std::min(completed,total_);
    session_->publish("checkpoint",false);
}
void ProgressWork::advance_candidate(const JointScore& score) noexcept {
    if(!session_ || completed_==total_) return;
    if(std::isfinite(score.objective) && (!best_candidate_ || score.objective>best_candidate_->objective)) {
        best_candidate_=score;
        best_candidate_position_=completed_+1;
    }
    advance();
}
ProgressStage::ProgressStage(std::string_view stage) noexcept:session_(active) {if(session_) {previous_=session_->stage_;session_->stage_=stage;}}
ProgressStage::~ProgressStage() {if(session_) session_->stage_=previous_;}
void progress_poll() noexcept {if(active) active->publish("checkpoint",false);}
void progress_mark(std::string_view action) noexcept {if(active) active->publish(action,true);}
void progress_round_start() noexcept {if(active&&active->search_) {active->search_->round_start_=active->search_->result_.score.objective;active->search_->round_started_=true;active->publish("round_start",true);}}
}
