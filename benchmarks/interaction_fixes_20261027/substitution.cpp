// Development-only repeated model preparation and full-bit transcript.
#include "aioi/likelihood.hpp"
#include <bit>
#include <chrono>
#include <iomanip>
#include <iostream>
#include <fstream>
#include <stdexcept>

std::uint64_t digest=1469598103934665603ULL;
std::size_t values=0;
std::ofstream transcript;
void record(const std::vector<double>& vector) {
    for(double x:vector) {
        const auto bits=std::bit_cast<std::uint64_t>(x);
        digest^=bits;digest*=1099511628211ULL;++values;
        if(transcript.is_open()) transcript.write(reinterpret_cast<const char*>(&bits),sizeof(bits));
    }
}
void record(const aioi::Substitution& s) {
    record(s.frequencies);record(s.q);record(s.rates);record(s.weights);
    record(s.eigenvalues);record(s.eigenvectors);record(s.empirical_exchangeabilities);
}
int main(int argc,char** argv) {try {
    if(argc!=4&&argc!=5) throw std::runtime_error("MODEL CALLS timed|audit [BIT_TRANSCRIPT]");
    if(argc==5) {transcript.open(argv[4],std::ios::binary);if(!transcript) throw std::runtime_error("Cannot open transcript");}
    const std::string name=argv[1];const auto calls=std::stoul(argv[2]);
    if(calls==0||calls>1000000) throw std::runtime_error("Call count out of bounds");
    const auto datatype=name.starts_with("LG")||name.starts_with("WAG")?aioi::Datatype::aa:aioi::Datatype::dna;
    const auto model=aioi::parse_model(name,datatype);
    aioi::SubstitutionParameters p;
    p.frequencies={.17,.23,.29,.31};p.exchangeabilities={.5,2,1,3,.7,1};
    const auto start=std::chrono::steady_clock::now();
    double checksum=0;
    for(unsigned i=0;i<calls;++i) {
        p.gamma_shape=.01+double(i%47)*.19;p.invariant_fraction=double(i%13)*.07;
        const auto s=aioi::make_substitution(model,datatype,p);
        checksum+=s.eigenvectors[i%s.eigenvectors.size()]+s.rates.back()+s.weights.front();
        if(std::string(argv[3])=="audit") {
            record(s);
            for(double length:{0.,1e-12,.2,2.}) record(s.transition(length));
            // Every result is owned: mutations of one call must not leak into
            // another empirical model, category count or subsequent return.
            auto edited=s;edited.q[0]=123;edited.eigenvectors[0]=456;
            record(aioi::make_substitution(model,datatype,p));
        }
    }
    const double seconds=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
    std::cout<<std::setprecision(17)<<"{\"seconds\":"<<seconds<<",\"checksum\":"<<checksum
             <<",\"hash\":\""<<digest<<"\",\"values\":"<<values<<"}\n";
} catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
