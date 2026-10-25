#include <cstdlib>
#include <cstddef>
#include <iostream>
#include <memory>
#include <stdexcept>

namespace {bool fail_allocation=false;}
int aioi_test_posix_memalign(void** pointer,std::size_t alignment,std::size_t bytes);
#define posix_memalign aioi_test_posix_memalign
#include "libhmsbeagle/CPU/BeagleCPUImpl.h"
#undef posix_memalign
int aioi_test_posix_memalign(void** pointer,std::size_t alignment,std::size_t bytes) {
    if(fail_allocation) return 12;
    return ::posix_memalign(pointer,alignment,bytes);
}
namespace {
class Probe final:public beagle::cpu::BeagleCPUImpl<double,1,0> {
public:
    const int* states(int tip) const {return gTipStates[tip];}
};
void expect(bool value) {if(!value) throw std::runtime_error("BEAGLE compact allocation ownership changed");}
}
int main() {try {
    std::unique_ptr<Probe> probe(new Probe());
    const long flags=BEAGLE_FLAG_PROCESSOR_CPU|BEAGLE_FLAG_PRECISION_DOUBLE|BEAGLE_FLAG_THREADING_NONE|BEAGLE_FLAG_SCALING_MANUAL|BEAGLE_FLAG_SCALERS_LOG;
    expect(probe->createInstance(2,1,2,4,3,1,2,1,1,0,0,flags,flags)==BEAGLE_SUCCESS);
    const int old_states[]{0,1,2},new_states[]{3,2,1};
    expect(probe->setTipStates(0,old_states)==BEAGLE_SUCCESS);
    const auto* old=probe->states(0);
    fail_allocation=true;
    expect(probe->setTipStates(0,new_states)==BEAGLE_ERROR_OUT_OF_MEMORY);
    expect(probe->states(0)==old&&old[0]==0&&old[1]==1&&old[2]==2);
    expect(probe->setTipStates(1,new_states)==BEAGLE_ERROR_OUT_OF_MEMORY&&probe->states(1)==nullptr);
    fail_allocation=false;
    for(unsigned iteration=0;iteration<128;++iteration) {
        expect(probe->setTipStates(0,new_states)==BEAGLE_SUCCESS);
        expect(probe->states(0)[0]==3&&probe->states(0)[2]==1);
    }
    expect(probe->setTipStates(1,old_states)==BEAGLE_SUCCESS);
    std::cout<<"Compact tip allocation failure, retry and 128 replacements passed\n";
} catch(const std::exception& e) {fail_allocation=false;std::cerr<<e.what()<<'\n';return 1;}}
