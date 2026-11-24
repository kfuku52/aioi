// Emit the ordered (cut, target) stream for exact cross-build comparisons.
#include "aioi/search.hpp"
#include <charconv>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string_view>

namespace {
std::size_t integer(std::string_view text) {
    std::size_t value = 0;
    const auto parsed = std::from_chars(text.data(), text.data() + text.size(), value);
    if (parsed.ec != std::errc{} || parsed.ptr != text.data() + text.size())
        throw std::invalid_argument("Expected a nonnegative integer");
    return value;
}
}

int main(int argc, char** argv) {
    if (argc != 5) {
        std::cerr << "usage: move_prefix ROOTED_TREE RADIUS MAX_MOVES OUTPUT.bin\n";
        return 2;
    }
    try {
        const auto tree = aioi::parse_newick(aioi::read_text(argv[1]), false);
        const auto radius = integer(argv[2]);
        const auto limit = integer(argv[3]);
        std::ofstream output(argv[4], std::ios::binary);
        output.exceptions(std::ios::badbit | std::ios::failbit);
        const auto start = std::chrono::steady_clock::now();
        aioi::SprCandidates stream(tree, radius);
        std::size_t count = 0;
        while ((!limit || count < limit) && stream.next()) {
            const auto move = stream.move();
            const std::uint64_t ids[] = {move.pruned, move.target};
            output.write(reinterpret_cast<const char*>(ids), sizeof(ids));
            ++count;
        }
        output.close();
        std::cout << count << ' ' << std::setprecision(10)
                  << std::chrono::duration<double>(std::chrono::steady_clock::now() - start).count() << '\n';
    } catch (const std::exception& e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
}
