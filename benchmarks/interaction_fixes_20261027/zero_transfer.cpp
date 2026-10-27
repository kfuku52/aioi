// Development-only fixed-work zero-transfer context preparation.
#include "aioi/reconciliation.hpp"
#include "aioi/likelihood.hpp"
#include <bit>
#include <chrono>
#include <iomanip>
#include <iostream>
#include <fstream>
#include <stdexcept>

std::string balanced(unsigned first,unsigned last) {
    if(last-first==1) return "S"+std::to_string(first);
    const auto mid=(first+last)/2;
    return "("+balanced(first,mid)+","+balanced(mid,last)+")";
}
int main(int argc,char** argv) {try {
    if(argc!=3&&argc!=4) throw std::runtime_error("SPECIES REPEATS [BIT_TRANSCRIPT]");
    std::ofstream transcript;
    if(argc==4) {transcript.open(argv[3],std::ios::binary);if(!transcript) throw std::runtime_error("Cannot open transcript");}
    const auto species=static_cast<unsigned>(std::stoul(argv[1])),repeats=static_cast<unsigned>(std::stoul(argv[2]));
    if(species<4||species>2000||!repeats||repeats>10000) throw std::runtime_error("Work bounds");
    const auto tree=aioi::parse_newick(balanced(0,species)+";",true);
    const auto gene=aioi::parse_newick("((a,c),(b,d));",false);
    aioi::QualityResult quality;for(const auto& name:tree.leaf_labels()) quality.species[name].detection=.8;
    const std::map<std::string,std::string> mapping{{"a","S0"},{"b","S1"},{"c","S2"},{"d","S3"}};
    std::uint64_t digest=1469598103934665603ULL;std::size_t values=0;
    auto record=[&](double value) {
        const auto bits=std::bit_cast<std::uint64_t>(value);
        digest^=bits;digest*=1099511628211ULL;++values;
        if(transcript.is_open()) transcript.write(reinterpret_cast<const char*>(&bits),sizeof(bits));
    };
    const auto start=std::chrono::steady_clock::now();
    for(unsigned i=0;i<repeats;++i) {
        aioi::UndatedDtl model(tree,quality,mapping,{.02,0,.3});
        record(model.evaluate(gene,.3).log_likelihood);
        record(model.extinction_residual());record(model.ascertainment_probability());
        record(model.finite_process_bound());
        for(auto value:model.extinction()) record(value);
        for(auto value:model.biological_extinction()) record(value);
    }
    const auto seconds=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
    std::cout<<std::setprecision(17)<<"{\"seconds\":"<<seconds<<",\"hash\":\""<<digest<<"\",\"values\":"<<values<<"}\n";
} catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
