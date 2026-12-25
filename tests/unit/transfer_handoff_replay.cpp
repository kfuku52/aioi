// Standalone paired replay. Link this file to each Release library.
// Define AIOI_HANDOFF_BASELINE for the original scalar entry point.
#include "aioi/search.hpp"
#include "aioi/timing.hpp"
#include "aioi/memory.hpp"
#include "aioi/detail/cpu_budget.hpp"
#ifndef AIOI_HANDOFF_BASELINE
#include "aioi/detail/transfer_handoff.hpp"
#endif
#include <cmath>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <stdexcept>

using namespace aioi;

static void require(bool ok,const char* message) {
    if(!ok) throw std::runtime_error(message);
}

int main(int argc,char** argv) try {
    require(argc==6,"Expected directory, dna|aa, D, T and L");
    const std::string dir=std::string(argv[1])+"/",type=argv[2];
    const auto read=[&](const char* file) {
        std::ifstream input(dir+file);
        require(bool(input),"Missing input");
        return std::string(std::istreambuf_iterator<char>(input),{});
    };
    const auto species=parse_newick(read("species.nwk"),true);
    const auto gene=parse_newick(read("start.nwk"),false);
    std::map<std::string,std::string> mapping;
    std::ifstream input(dir+"mapping.tsv");
    std::string g,s;
    input>>g>>s;
    while(input>>g>>s) mapping.emplace(g,s);
    require(mapping.size()==10000 && species.leaf_labels().size()==1000,"Unexpected input dimensions");
    QualityResult quality;
    for(const auto& label:species.leaf_labels()) quality.species[label].detection=1.;
    const DtlParameters rates{std::stod(argv[3]),std::stod(argv[4]),std::stod(argv[5])};
    UndatedDtl dtl(species,quality,mapping,rates);
    require(dtl.supports_positive_nni_workers(),"Expected positive transfer with tree elimination");
    const auto alignment=parse_fasta(read("alignment.fa"),type);
    const auto model=parse_model(type=="dna"?"GTR+R4":"LG+R4",alignment.datatype);
    SequenceLikelihood sequence(alignment,make_substitution(model,alignment.datatype),true,true,0,nullptr,8);
    const auto initial=score_tree(gene,sequence,&dtl,0.);
    require(std::isfinite(initial.objective),"Infeasible start");
    TimingSession timing(true);
    std::size_t charged=0;
    unsigned workers=1;
    const auto wall=detail::monotonic_seconds(),cpu=detail::process_cpu_seconds();
#ifdef AIOI_HANDOFF_BASELINE
    const auto result=profile_root_eta(gene,dtl,initial,0.,0.,charged,99);
#else
    const auto result=detail::profile_handoff_eta(gene,dtl,initial,0.,charged,99,0.,0.,{},8,workers);
    require(workers==8,"Missed parallel handoff");
#endif
    const auto seconds=detail::monotonic_seconds()-wall,used=detail::process_cpu_seconds()-cpu;
    const auto count=[&](TimingCounter id){return timing.counters()[static_cast<std::size_t>(id)];};
    std::cerr<<std::setprecision(9)<<seconds<<' '<<used<<' '<<workers<<' '
             <<count(TimingCounter::dtl_joins)<<' '<<count(TimingCounter::dtl_recipient_calls)<<' '
             <<count(TimingCounter::dtl_tree_solves)<<' '<<count(TimingCounter::dtl_tree_fallbacks)<<'\n';
    require(result.complete && charged==result.evaluations && charged<=99,"Incomplete profile or charge mismatch");
    const bool verify=result.eta>0. && result.score.objective>initial.objective+1e-8;
    auto checked=initial;
    if(verify) {
        ++charged;
        checked=score_tree(gene,sequence,&dtl,result.eta);
        require(std::isfinite(checked.objective) && std::abs(checked.objective-result.score.objective)<=1e-7,
                "Profile verification failed");
    }
    std::cout<<std::setprecision(17)<<initial.sequence<<' '<<initial.objective<<' '<<result.evaluations<<' '
             <<result.eta<<' '<<result.score.reconciliation<<' '<<result.score.ascertainment_correction<<' '
             <<result.score.objective<<' '<<charged<<' '<<checked.objective<<' '
             <<(checked.objective>initial.objective+1e-8)<<'\n';
    std::cerr<<"peak_bytes "<<process_peak_bytes()<<'\n';
    return 0;
} catch(const std::exception& error) {
    std::cerr<<error.what()<<'\n';
    return 1;
}
