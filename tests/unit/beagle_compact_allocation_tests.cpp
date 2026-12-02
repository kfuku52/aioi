#include <algorithm>
#include <array>
#include <cstdlib>
#include <cstddef>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <vector>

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
    const long flags=BEAGLE_FLAG_PROCESSOR_CPU|BEAGLE_FLAG_PRECISION_DOUBLE|BEAGLE_FLAG_THREADING_NONE|BEAGLE_FLAG_SCALING_MANUAL|BEAGLE_FLAG_SCALERS_LOG;
    constexpr int patterns=17;
    for(int states : {4,20}) for(int categories : {1,5}) {
        std::unique_ptr<Probe> probe(new Probe());
        expect(probe->createInstance(2,1,2,states,patterns,1,2,categories,1,0,0,flags,flags)==BEAGLE_SUCCESS);
        std::array<int,patterns> left{},right{};
        for(int site=0;site<patterns;++site) {
            left[site]=(site*3)%states;
            right[site]=(site*7+1)%states;
        }
        expect(probe->setTipStates(0,left.data())==BEAGLE_SUCCESS);
        const auto* old=probe->states(0);
        fail_allocation=true;
        expect(probe->setTipStates(0,right.data())==BEAGLE_ERROR_OUT_OF_MEMORY);
        expect(probe->states(0)==old && std::equal(left.begin(),left.end(),old));
        expect(probe->setTipStates(1,left.data())==BEAGLE_ERROR_OUT_OF_MEMORY && probe->states(1)==nullptr);
        fail_allocation=false;
        for(unsigned iteration=0;iteration<128;++iteration) {
            expect(probe->setTipStates(0,right.data())==BEAGLE_SUCCESS);
            expect(std::equal(right.begin(),right.end(),probe->states(0)));
        }
        expect(probe->setTipStates(1,left.data())==BEAGLE_SUCCESS);

        std::vector<double> first(categories*states*states),second(first.size());
        for(int cat=0;cat<categories;++cat) for(int row=0;row<states;++row) for(int col=0;col<states;++col) {
            const auto index=(cat*states+row)*states+col;
            const double diagonal=.5+.05*cat;
            first[index]=row==col?diagonal:(1-diagonal)/(states-1);
            second[index]=row==col?.6:.4/(states-1);
        }
        expect(probe->setTransitionMatrix(0,first.data(),1)==BEAGLE_SUCCESS);
        expect(probe->setTransitionMatrix(1,second.data(),1)==BEAGLE_SUCCESS);
        const int op[]{2,BEAGLE_OP_NONE,BEAGLE_OP_NONE,0,0,1,1};
        expect(probe->updatePartials(op,1,BEAGLE_OP_NONE)==BEAGLE_SUCCESS);
        std::vector<double> partials(categories*patterns*states);
        expect(probe->getPartials(2,BEAGLE_OP_NONE,partials.data())==BEAGLE_SUCCESS);
        for(int cat=0;cat<categories;++cat) for(int site=0;site<patterns;++site) for(int row=0;row<states;++row) {
            const auto offset=(cat*states+row)*states;
            expect(partials[(cat*patterns+site)*states+row]==first[offset+right[site]]*second[offset+left[site]]);
        }
    }
    std::cout<<"Compact tip allocation ownership, retry and exact DNA/AA partials passed\n";
} catch(const std::exception& e) {fail_allocation=false;std::cerr<<e.what()<<'\n';return 1;}}
