#pragma once
#include "aioi/error.hpp"
#include <atomic>
#include <iostream>
#include <signal.h>

namespace aioi::detail {
struct ReportInterrupted {};
// Only the CLI owns signal handling. Never touch workspaces, locks, streams
// or the allocator from a handler. Existing deadline polls on the controlling
// thread decide when it is safe to leave a candidate or parameter fit.
class SearchInterrupt {
    static inline std::atomic<int> pending{0};
    static_assert(std::atomic<int>::is_always_lock_free);
    struct sigaction previous_int{}, previous_term{};
    static void receive(int number) noexcept {
        int none=0;
        pending.compare_exchange_strong(none,number,std::memory_order_relaxed);
    }
public:
    SearchInterrupt() {
        pending=0;
        struct sigaction action{};
        action.sa_handler=receive;
        sigemptyset(&action.sa_mask);
        action.sa_flags=SA_RESTART;
        if(sigaction(SIGINT,&action,&previous_int))
            throw Error(ExitCode::resource,"Cannot monitor SIGINT");
        if(sigaction(SIGTERM,&action,&previous_term)) {
            sigaction(SIGINT,&previous_int,nullptr);
            throw Error(ExitCode::resource,"Cannot monitor SIGTERM");
        }
    }
    SearchInterrupt(const SearchInterrupt&)=delete;
    SearchInterrupt& operator=(const SearchInterrupt&)=delete;
    ~SearchInterrupt() {
        sigaction(SIGTERM,&previous_term,nullptr);
        sigaction(SIGINT,&previous_int,nullptr);
    }
    const std::atomic<int>* flag() const {return &pending;}
    int status() const {
        const auto number=pending.load();
        return number?128+number:0;
    }
    void check_report() const {
        if(status()) throw ReportInterrupted{};
    }
    // Keep both handlers installed through cleanup. A second signal
    // cannot kill the recovery writer or change its recorded outcome.
    template<class Publish> int publish(Publish& write) const {
        if(!status()) {
            try {
                const int code=write(0);
                if(!status()) return code;
                std::cerr<<"aioi: signal during commit, ordinary output already published\n";
                return status();
            } catch(const ReportInterrupted&) {
                // Only thrown before the transaction starts withdrawing files.
            }
        }
        return write(status());
    }
};
}
