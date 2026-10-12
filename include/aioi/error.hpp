#pragma once
#include <stdexcept>
#include <string>

namespace aioi {
enum class ExitCode : int { input = 2, unsupported = 3, numerical = 4, resource = 5 };
class Error : public std::runtime_error {
public:
    Error(ExitCode code, const std::string& message) : std::runtime_error(message), code_(code) {}
    [[nodiscard]] ExitCode code() const noexcept { return code_; }
private:
    ExitCode code_;
};
[[noreturn]] inline void invalid(const std::string& message) { throw Error(ExitCode::input, message); }
[[noreturn]] inline void unsupported(const std::string& message) { throw Error(ExitCode::unsupported, message); }
}

