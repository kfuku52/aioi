#pragma once
#include <filesystem>
#include <string>
#include <string_view>
namespace aioi {
std::string sha256(std::string_view);
std::string sha256_file(const std::filesystem::path&);
}
