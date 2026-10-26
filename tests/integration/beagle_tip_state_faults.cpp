// Direct API regression for compact-tip allocation failure and recovery.
// On Darwin inject the development allocator library. --no-fault performs only
// the portable mixed-tip/numerical path and does not claim OOM coverage.
#include "libhmsbeagle/beagle.h"
#include <array>
#include <cmath>
#include <cstddef>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
#if defined(__APPLE__)
#include <dlfcn.h>
#endif

namespace {
using Arm=void(*)() noexcept;
using Disarm=unsigned(*)() noexcept;
using FailureSize=std::size_t(*)() noexcept;
void require(bool ok,const char* message) {if(!ok) throw std::runtime_error(message);}
void checked(int code,const char* message) {require(code==BEAGLE_SUCCESS,message);}
struct Instance {
    int handle=-1;
    ~Instance() {if(handle>=0) beagleFinalizeInstance(handle);}
};
void probe(unsigned states,bool inject,Arm arm,Disarm disarm,FailureSize failure_size) {
    constexpr int sites=32,tips=4;
    const long flags=BEAGLE_FLAG_PROCESSOR_CPU|BEAGLE_FLAG_PRECISION_DOUBLE|
        BEAGLE_FLAG_THREADING_NONE|BEAGLE_FLAG_SCALING_MANUAL|BEAGLE_FLAG_SCALERS_LOG;
    BeagleInstanceDetails info{};
    Instance instance;
    // Total buffers remain 7: arbitrary mixed tip indices 0..3, internals 4..6.
    instance.handle=beagleCreateInstance(tips,5,2,static_cast<int>(states),sites,1,6,1,tips,
        nullptr,0,flags,flags,&info);
    require(instance.handle>=0,"BEAGLE instance creation failed");
    require((info.flags&BEAGLE_FLAG_PROCESSOR_CPU)&&(info.flags&BEAGLE_FLAG_PRECISION_DOUBLE),
        "Probe did not load the CPU/double backend");
    std::array<int,sites> observations{};
    std::vector<double> partials(static_cast<std::size_t>(sites)*states,0);
    for(int site=0;site<sites;++site) partials[static_cast<std::size_t>(site)*states]=1;
    checked(beagleSetTipPartials(instance.handle,0,partials.data()),"First partial tip failed");
    checked(beagleSetTipPartials(instance.handle,2,partials.data()),"Second partial tip failed");
    // Warm C API dispatch without replacing/leaking an existing tip buffer.
    checked(beagleSetTipStates(instance.handle,1,observations.data()),"First compact tip failed");
    if(inject) {
        // Nothing that allocates occurs between arm and setTipStates.
        arm();
        const int code=beagleSetTipStates(instance.handle,3,observations.data());
        const unsigned count=disarm();
        const auto bytes=failure_size();
        require(count==1,"The real C allocator fault was not consumed exactly once");
        require(bytes==sizeof(int)*sites,"The fault missed the compact tip-state allocation");
        require(code==BEAGLE_ERROR_OUT_OF_MEMORY,"Compact tip allocation did not return OOM");
    }
    checked(beagleSetTipStates(instance.handle,3,observations.data()),"Compact tip retry failed");
    std::vector<double> matrix(static_cast<std::size_t>(states)*states,0);
    for(unsigned state=0;state<states;++state) matrix[state*states+state]=1;
    for(int edge=0;edge<6;++edge)
        checked(beagleSetTransitionMatrix(instance.handle,edge,matrix.data(),1),"Identity matrix failed");
    std::array<double,sites> weights{};weights.fill(1);
    std::vector<double> frequencies(states,1.0/states);
    const double category_weight=1;
    checked(beagleSetPatternWeights(instance.handle,weights.data()),"Pattern weights failed");
    checked(beagleSetStateFrequencies(instance.handle,0,frequencies.data()),"Frequencies failed");
    checked(beagleSetCategoryWeights(instance.handle,0,&category_weight),"Category weights failed");
    const int none=BEAGLE_OP_NONE;
    const std::array<BeagleOperation,3> operations{{
        {4,none,none,0,0,1,1},
        {5,none,none,2,2,3,3},
        {6,none,none,4,4,5,5}
    }};
    checked(beagleUpdatePartials(instance.handle,operations.data(),static_cast<int>(operations.size()),none),"Mixed pruning failed");
    const int root=6,zero=0;
    double likelihood=0;
    checked(beagleCalculateRootLogLikelihoods(instance.handle,&root,&zero,&zero,&none,1,&likelihood),
        "Mixed root integration failed");
    require(std::isfinite(likelihood)&&std::abs(likelihood+sites*std::log(static_cast<double>(states)))<1e-10,
        "Recovered mixed-tip likelihood is wrong");
    checked(beagleFinalizeInstance(instance.handle),"BEAGLE finalization failed");
    instance.handle=-1;
}
}
int main(int argc,char** argv) {try {
    const bool inject=!(argc==2&&std::string(argv[1])=="--no-fault");
    require(argc==1||!inject,"usage: beagle_tip_state_faults [--no-fault]");
    Arm arm=nullptr;Disarm disarm=nullptr;FailureSize failure_size=nullptr;
    if(inject) {
#if defined(__APPLE__)
        arm=reinterpret_cast<Arm>(dlsym(RTLD_DEFAULT,"aioi_test_beagle_allocator_arm"));
        disarm=reinterpret_cast<Disarm>(dlsym(RTLD_DEFAULT,"aioi_test_beagle_allocator_disarm"));
        failure_size=reinterpret_cast<FailureSize>(dlsym(RTLD_DEFAULT,"aioi_test_beagle_allocator_failure_size"));
#endif
        require(arm&&disarm&&failure_size,"Darwin allocator interposer was not loaded");
    }
    for(unsigned repeat=0;repeat<3;++repeat) for(unsigned states:{4U,20U})
        probe(states,inject,arm,disarm,failure_size);
    std::cout<<"6 mixed DNA/AA backend recreations; "<<(inject?6:0)
        <<" real C allocator faults recovered; numerical checks passed\n";
} catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 1;}}
