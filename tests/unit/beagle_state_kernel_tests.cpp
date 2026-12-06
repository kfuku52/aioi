#include "beagle_private_row_pad.hpp"
#include <libhmsbeagle/beagle.h>
#include <array>
#include <algorithm>
#include <bit>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <string_view>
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
#if AIOI_GNU_X86_ROW_PAD && AIOI_TEST_AVX20_ENABLED
template<int states,int patterns>
void private_row_pad() {
    if(!__builtin_cpu_supports("avx")) return;
    constexpr int cats=4,missing_site=states;
    constexpr long flags=BEAGLE_FLAG_PROCESSOR_CPU|BEAGLE_FLAG_PRECISION_DOUBLE|
        BEAGLE_FLAG_THREADING_NONE|BEAGLE_FLAG_SCALING_MANUAL|BEAGLE_FLAG_SCALERS_LOG|
        (states==20?BEAGLE_FLAG_VECTOR_AVX:0);
    constexpr std::string_view implementation=states==20?"CPU-AVX20-Double":"CPU-4State-Double";
    std::array<int,2> handles{-1,-1};
    for(bool compact:{false,true}) {
        BeagleInstanceDetails info{};
        handles[compact]=beagleCreateInstance(2,compact?1:3,compact?2:0,states,patterns,
                                              1,2,cats,1,nullptr,0,flags,flags,&info);
        if(handles[compact]<0) {
            if(handles[0]>=0) beagleFinalizeInstance(handles[0]);
            checked(handles[compact]);
        }
        if(!info.implName || info.implName!=implementation) {
            for(int handle:handles) if(handle>=0) beagleFinalizeInstance(handle);
            throw std::runtime_error("Unexpected private row padding backend");
        }
    }

    const struct RestoreMxcsr {
        unsigned state=_mm_getcsr();
        ~RestoreMxcsr() { _mm_setcsr(state); }
    } restore;
    _mm_setcsr(restore.state|0x20u);
    try {
        auto* upload=aioi_beagle::find_row_pad(handles[1]);
        if(!upload) throw std::runtime_error("Missing private row padding capability");
        std::array<double,cats*states*states> matrix{};
        for(int tip=0;tip<2;++tip) {
            std::vector<int> observed(patterns);
            std::vector<double> partials(patterns*states);
            for(int site=0;site<patterns;++site) {
                observed[site]=(site+tip*(site/(states+1)%2))%(states+1);
                for(int state=0;state<states;++state)
                    partials[site*states+state]=observed[site]==states || observed[site]==state ? 1. : 0.;
            }
            checked(beagleSetTipPartials(handles[0],tip,partials.data()));
            checked(beagleSetTipStates(handles[1],tip,observed.data()));
            for(std::size_t i=0;i<matrix.size();++i) matrix[i]=static_cast<double>(1+(i+tip)%16)*0x1p-6;
            if constexpr(states==20) {
                // Three odd columns survive the AVX20 two-stream sum.
                // A left fold starting at one would discard all three.
                std::fill_n(matrix.begin(),states,0.);
                matrix[0]=1.;
                matrix[1]=matrix[3]=matrix[5]=0x1p-54;
            } else {
                matrix[0]=1.;matrix[1]=matrix[2]=matrix[3]=0x1p-54;
            }
            checked(beagleSetTransitionMatrix(handles[0],tip,matrix.data(),1.));
            checked(upload->upload_row_pad(tip,matrix.data()));
        }
        const auto prune=[](int handle) {
            const BeagleOperation op{2,BEAGLE_OP_NONE,BEAGLE_OP_NONE,0,0,1,1};
            checked(beagleUpdatePartials(handle,&op,1,BEAGLE_OP_NONE));
            std::vector<double> partials(patterns*states*cats);
            checked(beagleGetPartials(handle,2,BEAGLE_OP_NONE,partials.data()));
            return partials;
        };
        const auto reference=prune(handles[0]),actual=prune(handles[1]);
        const auto missing_offset=missing_site*states;
        if constexpr(states==20) {
            if(reference[missing_offset]!=0x1.0000000000002p0)
                throw std::runtime_error("LG dense row did not distinguish the two accumulation orders");
        }
        for(std::size_t i=0;i<actual.size();++i) {
            ++checks;
            if(std::bit_cast<std::uint64_t>(actual[i])!=std::bit_cast<std::uint64_t>(reference[i]))
                throw std::runtime_error("Private row pad partial bit mismatch");
        }
        checked(beagleSetTransitionMatrix(handles[1],0,matrix.data(),.5));
        checked(beagleSetTransitionMatrix(handles[1],1,matrix.data(),.75));
        const auto stock=prune(handles[1]);
        if(stock[missing_offset]!=.375 || stock[missing_offset]==actual[missing_offset])
            throw std::runtime_error("Ordinary BEAGLE upload did not retain its scalar pad");
    } catch(...) {
        for(int handle:handles) beagleFinalizeInstance(handle);
        throw;
    }
    for(int handle:handles) checked(beagleFinalizeInstance(handle));
}
#endif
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
#if AIOI_GNU_X86_ROW_PAD && AIOI_TEST_AVX20_ENABLED
    private_row_pad<4,768>();
    private_row_pad<20,118>();
    private_row_pad<20,85>();
    private_row_pad<20,86>();
    private_row_pad<20,97>();
    private_row_pad<20,98>();
    private_row_pad<20,92>();
    private_row_pad<20,88>();
    private_row_pad<20,256>();
#endif
    std::cout<<checks<<" exact state/partial values passed, including missing states, aliases and partitions\n";
} catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
