#include "aioi/likelihood.hpp"
#include <array>
#include <bit>
#include <iostream>
#include <string_view>

int main() {
    for(std::string_view name:{"JC","HKY","GTR","LG","WAG"}) {
        const auto type=name=="LG"||name=="WAG"?aioi::Datatype::aa:aioi::Datatype::dna;
        aioi::SubstitutionParameters parameters;
        parameters.frequencies={.12,.21,.27,.4};
        parameters.exchangeabilities={1.,2.,3.,4.,5.,6.};
        const auto model=aioi::make_substitution(aioi::parse_model(name,type),type,parameters);
        for(double scale:{1e-320,1e-200,1e-15,1e-10,9e-9,1e-8,1e-7}) {
            for(int i=0;i<100;++i) {
                const auto matrix=model.transition(scale*(1+static_cast<double>(i)*.003));
                for(double value:matrix) {
                    const auto bytes=std::bit_cast<std::array<char,sizeof(double)>>(value);
                    std::cout.write(bytes.data(),bytes.size());
                }
            }
        }
    }
}
