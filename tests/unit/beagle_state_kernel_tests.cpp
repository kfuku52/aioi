#include <libhmsbeagle/beagle.h>
#include <algorithm>
#include <bit>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <vector>

namespace {
std::uint64_t rng=0x20261025abcddcbaULL,checks=0;
double value() {rng^=rng<<13;rng^=rng>>7;rng^=rng<<17;return static_cast<double>(rng%1000001)/1000000.;}
void checked(int code) {if(code<0) throw std::runtime_error("State/partial BEAGLE error "+std::to_string(code));}
void reference(double* out,const int* states,const double* m1,const double* p2,const double* m2,int patterns,int cats,int start,int end) {
    for(int cat=0;cat<cats;++cat) for(int site=start;site<end;++site) {
        const auto v=(cat*patterns+site)*20;
        for(int i=0;i<20;++i) {
            double a=0,b=0;
            for(int j=0;j<20;j+=4) {
                a+=m2[cat*400+i*20+j]*p2[v+j];b+=m2[cat*400+i*20+j+1]*p2[v+j+1];
                a+=m2[cat*400+i*20+j+2]*p2[v+j+2];b+=m2[cat*400+i*20+j+3]*p2[v+j+3];
            }
            out[v+i]=(states[site]==20?1.:m1[cat*400+i*20+states[site]])*(a+b);
        }
    }
}
}
int main() {try {
    bool require_vector=false,seen_vector=false;
#if AIOI_TEST_AVX20_ENABLED && defined(__x86_64__) && (defined(__GNUC__) || defined(__clang__))
    __builtin_cpu_init();require_vector=__builtin_cpu_supports("avx");
#endif
    for(bool vector:{false,true}) for(int patterns:{1,17,119}) for(int cats:{1,5}) {
        const long flags=BEAGLE_FLAG_PROCESSOR_CPU|BEAGLE_FLAG_PRECISION_DOUBLE|BEAGLE_FLAG_THREADING_NONE|BEAGLE_FLAG_SCALING_MANUAL|BEAGLE_FLAG_SCALERS_LOG|(vector?BEAGLE_FLAG_VECTOR_AVX:BEAGLE_FLAG_VECTOR_NONE);
        BeagleInstanceDetails info{};int handle=beagleCreateInstance(2,2,1,20,patterns,1,2,cats,1,nullptr,0,flags,flags,&info);
        if(handle<0&&vector&&!require_vector) continue;
        checked(handle);seen_vector|=vector;
        try {
            std::vector<int> states(patterns);for(int& s:states)s=static_cast<int>(value()*21)%21;
            checked(beagleSetTipStates(handle,0,states.data()));
            std::vector<double> tips(patterns*20,1),p2(patterns*20*cats),m1(cats*400),m2(cats*400);
            for(auto& x:p2)x=value();for(auto& x:m1)x=value();for(auto& x:m2)x=value();
            checked(beagleSetTipPartials(handle,1,tips.data()));
            const int cut=patterns/3;std::vector<int> partitions(patterns,0);
            if(cut)for(int s=cut;s<patterns;++s)partitions[s]=1;
            checked(beagleSetPatternPartitions(handle,cut?2:1,partitions.data()));
            for(unsigned matrix_case=0;matrix_case<3;++matrix_case) {
                if(matrix_case) for(int cat=0;cat<cats;++cat) for(int i=0;i<20;++i) for(int j=0;j<20;++j) {
                    m1[cat*400+i*20+j]=i==j?1.:0.;m2[cat*400+i*20+j]=i==j?1.:matrix_case==2?1e-200:0.;
                }
                checked(beagleSetTransitionMatrix(handle,0,m1.data(),1));checked(beagleSetTransitionMatrix(handle,1,m2.data(),1));
                for(bool alias:{false,true}) for(int partition:{-1,0,1}) {
                    if(partition==1&&!cut)continue;
                    const int dest=alias?1:2;auto expected=alias?p2:std::vector<double>(p2.size(),.123);std::vector<double> out(p2.size());
                    checked(beagleSetPartials(handle,1,p2.data()));checked(beagleSetPartials(handle,dest,expected.data()));
                    const int start=partition==1?cut:0,end=partition==0&&cut?cut:patterns;
                    reference(expected.data(),states.data(),m1.data(),alias?expected.data():p2.data(),m2.data(),patterns,cats,start,end);
                    if(partition<0) {BeagleOperation op{dest,BEAGLE_OP_NONE,BEAGLE_OP_NONE,0,0,1,1};checked(beagleUpdatePartials(handle,&op,1,BEAGLE_OP_NONE));}
                    else {BeagleOperationByPartition op{dest,BEAGLE_OP_NONE,BEAGLE_OP_NONE,0,0,1,1,partition,BEAGLE_OP_NONE};checked(beagleUpdatePartialsByPartition(handle,&op,1));}
                    checked(beagleGetPartials(handle,dest,BEAGLE_OP_NONE,out.data()));
                    for(std::size_t i=0;i<out.size();++i) {++checks;if(std::bit_cast<std::uint64_t>(out[i])!=std::bit_cast<std::uint64_t>(expected[i])) throw std::runtime_error("State/partial bit mismatch");}
                }
            }
        } catch(...) {beagleFinalizeInstance(handle);throw;}
        checked(beagleFinalizeInstance(handle));
    }
    if(require_vector&&!seen_vector)throw std::runtime_error("Required AVX state/partial resource absent");
    std::cout<<checks<<" exact state/partial values passed, including missing states, aliases and partitions\n";
} catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
