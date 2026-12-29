#pragma once
#include <array>
#include <cstdint>
#include <filesystem>
#include <string>
#include <string_view>
namespace aioi {
namespace detail {
class Sha256 {
public:
    Sha256();
    void update(std::string_view);
    std::string digest() const;
private:
    std::array<std::uint32_t,8> state_;
    std::array<char,64> tail_;
    std::uint64_t bytes_=0;
};
}
std::string sha256(std::string_view);
std::string sha256_file(const std::filesystem::path&);
}
