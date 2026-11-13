#include "aioi/likelihood.hpp"

#include <chrono>
#include <iomanip>
#include <iostream>
#include <string>

int main(int argc,char** argv) {
    if(argc!=3) return 2;
    const auto category_count=std::stoi(argv[1]);
    const auto rounds=std::stoi(argv[2]);
    const auto model=aioi::parse_model("LG+G"+std::to_string(category_count),aioi::Datatype::aa);
    const auto start=std::chrono::steady_clock::now();
    double checksum=0;
    for(int i=0;i<rounds;++i) {
        aioi::SubstitutionParameters p;
        p.gamma_shape=.01+static_cast<double>(i%501)*(100-.01)/500;
        const auto fit=aioi::make_substitution(model,aioi::Datatype::aa,p);
        for(auto value:fit.rates) checksum+=value*value;
    }
    std::cout<<std::setprecision(17)<<checksum<<' '<<
        std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()<<'\n';
}
