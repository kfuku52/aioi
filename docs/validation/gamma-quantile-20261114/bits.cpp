#include "aioi/likelihood.hpp"

#include <array>
#include <bit>
#include <cstdint>
#include <iostream>

int main() {
    for(int categories:{1,4,8,32,128,1024}) {
        const auto model=aioi::parse_model("LG+G"+std::to_string(categories),aioi::Datatype::aa);
        for(int i=0;i<=500;++i) {
            aioi::SubstitutionParameters p;
            p.gamma_shape=i==500?100:.01+static_cast<double>(i)*(100-.01)/500;
            const auto fit=aioi::make_substitution(model,aioi::Datatype::aa,p);
            for(auto value:fit.rates) {
                const auto bits=std::bit_cast<std::array<char,sizeof(double)>>(value);
                std::cout.write(bits.data(),bits.size());
            }
        }
    }
}
