#include "aioi/error.hpp"
#include "aioi/input.hpp"
#include "aioi/json.hpp"
#include <iostream>

int main(int argc, char** argv) {
    const auto input = aioi::read_text(argv[1]);
    const auto rounds = std::stoi(argv[2]);
    std::size_t checksum = 0;
    for (int i = 0; i < rounds; ++i) {
        try {
            const auto parsed = aioi::parse_json(input);
            if (rounds == 1) {
                std::cout << parsed.dump() << '\n';
            } else {
                checksum += parsed.array().size();
            }
        } catch (const aioi::Error& e) {
            std::cout << static_cast<int>(e.code()) << ' ' << e.what() << '\n';
        }
    }
    if (rounds != 1) std::cout << checksum << '\n';
}
