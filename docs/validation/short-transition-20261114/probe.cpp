#include "aioi/likelihood.hpp"
#include <chrono>
#include <iomanip>
#include <iostream>
#include <string_view>
int main(int argc,char** argv) {
    if(argc!=4) return 2;
    const std::string_view mode=argv[1];
    const auto datatype=mode=="GTR"?aioi::Datatype::dna:aioi::Datatype::aa;
    aioi::SubstitutionParameters parameters;
    parameters.frequencies={.12,.21,.27,.4};
    parameters.exchangeabilities={1.,2.,3.,4.,5.,6.};
    const auto model=aioi::make_substitution(aioi::parse_model(mode,datatype),datatype,parameters);
    const double scale=std::stod(argv[2]);
    const auto repetitions=std::stoi(argv[3]);
    const auto start=std::chrono::steady_clock::now();
    double sum=0;
    for(int i=0;i<repetitions;++i) {
        const auto matrix=model.transition(scale*(1+static_cast<double>(i%23)*.01));
        for(auto value:matrix) sum+=value*value;
    }
    std::cout<<std::setprecision(17)<<sum<<' '<<std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()<<'\n';
}
