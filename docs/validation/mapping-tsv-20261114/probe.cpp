#include "aioi/input.hpp"
#include "aioi/error.hpp"
#include <cstdint>
#include <iostream>

int main(int argc, char** argv) {
    for (int i = 1; i < argc; ++i) {
        try {
            const auto mapping = aioi::parse_mapping(aioi::read_text(argv[i]));
            std::uint64_t digest = 14695981039346656037ull;
            for (const auto& [gene, species] : mapping) {
                for (const auto* cell : {&gene, &species}) {
                    for (unsigned char ch : *cell) digest = (digest ^ ch) * 1099511628211ull;
                    digest = (digest ^ 0xff) * 1099511628211ull;
                }
            }
            std::cout << "OK " << mapping.size() << ' ' << digest << '\n';
        } catch (const aioi::Error& e) {
            std::cout << "ERROR " << static_cast<int>(e.code()) << ' ' << e.what() << '\n';
        }
    }
}
