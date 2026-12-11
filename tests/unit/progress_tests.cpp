#include "aioi/progress.hpp"
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/detail/nni_progress_timing.hpp"
#include <cmath>
#include "aioi/json.hpp"
#include "aioi/error.hpp"
#include <chrono>
#include <csignal>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <thread>
#include <sys/resource.h>
#include <unistd.h>

namespace {
void expect(bool ok,const char* message) {if(!ok) throw std::runtime_error(message);}
void batched_spr_timing() {
    using namespace std::chrono_literals;
    aioi::detail::ProgressRate rate;
    const auto start=aioi::detail::ProgressRate::Clock::time_point{};
    rate.begin(start,true);
    expect(!rate.observe(200'000,start+1s).seconds_per_unit,"SPR burst created a cold ETA");
    expect(!rate.observe(400'000,start+11s).seconds_per_unit,"SPR ETA observed too little of the batch cadence");
    expect(!rate.observe(600'000,start+21s).seconds_per_unit,"SPR ETA used a sub-window pace");
    const auto initial=rate.observe(600'000,start+29s);
    expect(!initial.seconds_per_unit,"A quiet period created an SPR sample");
    const auto paced=rate.observe(800'000,start+31s);
    expect(paced.seconds_per_unit && std::abs(*paced.seconds_per_unit-31./800'000)<1e-12,
           "SPR pace excluded work between batches");
    expect(paced.stale_after_seconds==20. && paced.last_completion==start+31s,
           "SPR freshness did not account for the observed batch cadence");
    const auto updated=rate.observe(1'000'000,start+36s);
    expect(updated.seconds_per_unit && std::abs(*updated.seconds_per_unit-36./1'000'000)<1e-12,
           "SPR pace did not refresh within the measurement window");
    const auto paused=rate.observe(1'000'000,start+61s);
    expect(paused.last_completion==updated.last_completion && paused.stale_after_seconds==updated.stale_after_seconds,
           "SPR samples refreshed the stale window during a stall");
    auto estimate=paused;
    for(std::size_t batch=1;batch<=30;++batch) {
        estimate=rate.observe(1'000'000+batch*200'000,start+61s+std::chrono::seconds(batch*5));
    }
    expect(estimate.seconds_per_unit && std::abs(*estimate.seconds_per_unit-5./200'000)<1e-12,
           "SPR rolling pace did not adapt to a faster batch rate");
    expect(estimate.stale_after_seconds==10.,"SPR freshness retained an obsolete pause");
}
void ordered_nni_timing() {
    aioi::detail::NniProgressTiming timing;
    constexpr std::size_t total=2048;
    auto cost=[](std::size_t end) {
        const auto slow=std::clamp<std::size_t>(end,256,1536)-256;
        return static_cast<double>(end+19*slow)/100.;
    };
    auto train=[&](std::size_t key,std::size_t count,std::size_t finish) {
        timing.begin(key,count);
        for(std::size_t i=8;i<=finish;i+=8) timing.observe(i,cost(i));
        timing.finish();
    };
    train(1,total,total/2);
    timing.begin(1,total);
    timing.observe(512,cost(512));
    timing.observe(768,cost(768));
    expect(!timing.remaining(),"Incomplete NNI scan became timing history");
    train(1,total,total);
    timing.begin(1,total);
    expect(!timing.remaining(),"NNI estimate reused an unmeasured current pace");
    for(std::size_t i=8;i<=1024;i+=8) timing.observe(i,2*cost(i));
    auto eta=timing.remaining();
    expect(eta && std::abs(*eta-2*(cost(total)-cost(1024)))<1e-8,"NNI ETA ignored new allocation speed");
    for(std::size_t i=1032;i<=1280;i+=8) timing.observe(i,2*cost(1024)+(cost(i)-cost(1024))/2);
    eta=timing.remaining();
    expect(eta && std::abs(*eta-(cost(total)-cost(1280))/2)<1e-8,"NNI ETA did not follow a midpass speed change");
    timing.begin(1,total);
    for(std::size_t i=8;i<total;i+=8) {
        timing.observe(i,static_cast<double>(i)/20);
        expect(!timing.remaining(),"A flat new pass reused a heterogeneous old pass");
    }
    timing.begin(1,total);
    for(std::size_t i=8;i<=64;i+=8) timing.observe(i,static_cast<double>(i)/20);
    timing.finish();
    timing.begin(1,total);
    for(std::size_t i=8;i<=total;i+=8) timing.observe(i,static_cast<double>(i)/20);
    timing.finish();
    timing.begin(1,total);
    for(std::size_t i=8;i<=1280;i+=8) timing.observe(i,cost(i));
    expect(!timing.remaining(),"A newer uniform full pass retained the old heterogeneous profile");
    train(1,total/2,total/2);
    timing.begin(1,total);
    for(std::size_t i=8;i<=512;i+=8) timing.observe(i,cost(i));
    expect(!timing.remaining(),"NNI ETA crossed different candidate totals");
    train(1,total,total);
    timing.begin(2,total);
    for(std::size_t i=8;i<=512;i+=8) timing.observe(i,cost(i));
    expect(!timing.remaining(),"NNI ETA crossed independent searches");
}
std::vector<aioi::Json> records(const std::filesystem::path& path) {
    std::ifstream in(path);std::vector<aioi::Json> out;std::string line;
    while(std::getline(in,line)) {if(in.eof()) break;out.push_back(aioi::parse_json(line));}
    return out;
}
}
int main() {try {
    using namespace aioi;using namespace std::chrono_literals;
    batched_spr_timing();
    ordered_nni_timing();
    const auto directory=std::filesystem::temp_directory_path()/("aioi-progress-"+std::to_string(getpid()));
    std::filesystem::create_directory(directory);const auto path=directory/"live.jsonl";
    SearchResult result;result.score.sequence=-100;result.score.reconciliation=-20;result.score.parameter_prior=-2;result.score.objective=-122;result.evaluations=1;
    {
        ProgressSession session(path,.005,1000);session.auxiliary_evaluations(3);
        {
            ProgressStage stage("boundary");ProgressSearch search(result,"penalized_joint_tree");
            result.rounds=1;progress_round_start();
            const auto deadline=std::chrono::steady_clock::now()+2s;bool periodic=false;
            while(std::chrono::steady_clock::now()<deadline&&!periodic) {
                std::this_thread::sleep_for(5ms);
                for(const auto& row:records(path)) if(row.at("event").string()=="periodic"&&row.at("action").string()=="round_start") {
                    periodic=true;expect(row.at("snapshot_age_seconds").number()>0,"Snapshot age missing during long evaluation");
                    expect(row.at("round").number()==1&&row.at("evaluations").number()==1,"Periodic snapshot read a live counter");
                }
            }
            expect(periodic,"Periodic records were not flushed while inference thread was idle");
            result.evaluations=7;result.score.sequence=-95;result.score.objective=-117;progress_mark("accepted");
            {
                ProgressSession nested(directory/"nested.jsonl",100,100);
                SearchResult other;other.evaluations=2;other.score.objective=0;
                {ProgressSearch nested_search(other,"sequence_ml");progress_mark("nested");}
                nested.finish(other,6);
            }
            progress_mark("restored");
        }
        {
            ProgressStage stage("main");SearchResult next=result;next.evaluations=5;
            ProgressSearch search(next,"joint_tree_ml");
            const auto deadline=std::chrono::steady_clock::now()+2s;
            bool repeated_start=false;
            while(std::chrono::steady_clock::now()<deadline&&!repeated_start) {
                std::this_thread::sleep_for(5ms);
                for(const auto& row:records(path))
                    if(row.at("stage").string()=="main" && row.at("action").string()=="search_start" &&
                       row.at("event").string()=="periodic") repeated_start=true;
            }
            expect(repeated_start,"Missing periodic snapshot of the new search");
            progress_mark("different_objective");
        }
        result.evaluations=15;result.stop_reason="max-evaluations";result.budget_exhausted=true;session.finish(result,6);
        expect(records(path).back().at("event").string()=="complete","Completion was not flushed");
        std::this_thread::sleep_for(15ms);
        expect(records(path).back().at("event").string()=="complete","Periodic record followed completion");
    }
    auto rows=records(path);double total=0;bool gain=false,restored=false,new_scope=false;
    for(const auto& row:rows) {
        expect(row.at("total_evaluations").number()>=total,"Global evaluations decreased");total=row.at("total_evaluations").number();
        expect(row.at("rss_bytes").null()||row.at("rss_bytes").number()>0,"Invalid current RSS");
        expect(row.at("peak_rss_bytes").null()||row.at("peak_rss_bytes").number()>0,"Invalid peak RSS");
        if(row.at("action").string()=="accepted"&&row.at("event").string()=="update") {
            gain=true;expect(row.at("objective_delta_since_previous").number()==5,"Objective gain mismatch");
            expect(row.at("log_likelihood_delta_since_previous").number()==5,"Likelihood gain mismatch");
            expect(row.at("round_objective_improvement").number()==5,"Round gain mismatch");
        }
        if(row.at("action").string()=="restored") {restored=true;expect(row.at("search_id").number()==1,"Nested session did not restore outer search");}
        if(row.at("stage").string()=="main"&&row.at("action").string()=="search_start") {
            const auto& delta=row.at("objective_delta_since_previous");
            if(row.at("event").string()=="update") {
                new_scope=true;expect(delta.null(),"Gain crossed distinct searches/objectives");
            } else {
                expect(row.at("event").string()=="periodic" && delta.number()==0,
                       "Repeated search-start snapshot changed the objective");
            }
            expect(row.at("total_evaluations").number()==15,"Auxiliary/search total mismatch");
        }
    }
    expect(gain&&restored&&new_scope,"Missing checkpoint events");
    expect(rows.back().at("exit_code").number()==6&&rows.back().at("budget_exhausted").boolean(),"Partial reported as success");
    {
        const auto estimate_path=directory/"estimate.jsonl";
        detail::CpuBudget budget({},detail::process_cpu_seconds,30.);
        ProgressSession session(estimate_path,.01,1000);
        SearchResult advancing;
        {
            ProgressSearch search(advancing,"sequence_ml");
            ProgressPhase phase("spr_scan");
            ProgressWork work("candidate",1000);
            progress_mark("cold");
            std::this_thread::sleep_for(110ms);
            work.observe(8);
            progress_mark("initial_pace");
            for(std::size_t i=1;i<=5;++i) {
                std::this_thread::sleep_for(110ms);
                work.observe(8+100*i);
            }
            progress_mark("new_pace");
            work.advance_candidate({-6.,-2.,0.,-8.});
            work.advance_candidate({-7.,-2.,0.,-9.});
            progress_mark("candidate_score");
            const auto deadline=std::chrono::steady_clock::now()+3s;
            bool stale=false;
            while(std::chrono::steady_clock::now()<deadline&&!stale) {
                std::this_thread::sleep_for(25ms);
                const auto row=records(estimate_path).back();
                stale=row.at("event").string()=="periodic"&&
                    row.at("phase_work").at("estimated_remaining_seconds").null();
            }
            expect(stale,"Old phase ETA kept counting down during a stalled pass");
        }
        progress_mark("after_pass");
        budget.finish_search();
        session.finish(advancing,0);
        double initial=0,updated=0,remaining=0;
        for(const auto& row:records(estimate_path)) {
            if(row.at("event").string()!="update") continue;
            const auto action=row.at("action").string();
            const auto& work=row.at("phase_work");
            if(action=="cold") {
                expect(work.at("unit").string()=="candidate"&&work.at("total").number()==1000&&
                    work.at("completed").number()==0&&work.at("estimated_remaining_seconds").null(),"Cold ETA uses unobserved work");
                remaining=row.at("search_wall_budget_remaining_seconds").number();
            }
            if(action=="initial_pace") initial=work.at("estimated_remaining_seconds").number()/992.;
            if(action=="new_pace") {
                expect(work.at("completed").number()==508,"Completed work was lost");
                updated=work.at("estimated_remaining_seconds").number()/492.;
                expect(row.at("search_wall_budget_remaining_seconds").number()<remaining,"Wall allowance did not decrease");
            }
            if(action=="candidate_score") {
                const auto& candidate=work.at("best_evaluated_candidate");
                expect(candidate.at("position").number()==509 && candidate.at("objective").number()==-8. &&
                       candidate.at("log_sequence").number()==-6. && candidate.at("log_reconciliation").number()==-2.,
                       "Best candidate did not preserve the score and cursor position");
                expect(row.at("objective").null(),"Candidate score was reported as the committed tree");
            }
            if(action=="after_pass") expect(work.null(),"A finished pass leaked its ETA into the next work");
        }
        expect(initial>0&&updated>0&&updated<initial/3.,"ETA did not respond to measured throughput change");
        expect(records(estimate_path).back().at("search_wall_budget_remaining_seconds").null(),"Ended search kept its wall allowance");
    }
    bool refused=false;try {ProgressSession collision(path,1,10);}catch(const Error&) {refused=true;}expect(refused,"Existing log overwritten");
    for(double interval:{0.,.0001,86401.}) {refused=false;try {ProgressSession invalid(directory/"invalid",interval,10);}catch(const Error&) {refused=true;}expect(refused,"Invalid interval accepted");}
    try {ProgressSession unwind(directory/"unwind.jsonl",100,10);throw std::runtime_error("deliberate unwind");}catch(const std::runtime_error&) {}
    expect(records(directory/"unwind.jsonl").back().at("event").string()=="aborted","Unwind reported as completion");
    // This limit and signal disposition affect this isolated test process only.
    // A failed optional write must not throw or change the search result.
    {
        ProgressSession fault(directory/"fault.jsonl",100,10);const auto before=result.score.objective;
        rlimit saved{};expect(getrlimit(RLIMIT_FSIZE,&saved)==0,"Cannot read test file limit");
        auto limited=saved;limited.rlim_cur=0;const auto handler=std::signal(SIGXFSZ,SIG_IGN);
        expect(setrlimit(RLIMIT_FSIZE,&limited)==0,"Cannot set test file limit");
        {ProgressSearch search(result,"joint_tree_ml");progress_mark("write_failure");}
        expect(setrlimit(RLIMIT_FSIZE,&saved)==0,"Cannot restore test file limit");std::signal(SIGXFSZ,handler);
        fault.finish(result,6);expect(result.score.objective==before,"Logging failure changed inference state");
    }
    std::filesystem::remove_all(directory);
    std::cout<<"Live flush, idle heartbeat, scope/delta/total, nesting, completion, abort and write failure verified\n";
}catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
