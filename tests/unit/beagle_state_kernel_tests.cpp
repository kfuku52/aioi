#include "beagle_private_row_pad.hpp"
#include "beagle_protein_identity.hpp"
#include <libhmsbeagle/beagle.h>
#include <array>
#include <algorithm>
#include <bit>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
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
void check_protein_identity_range() {
    constexpr int sites=43,begin=1,end=42;
    std::array<double,420> tip{},identity{};
    std::array<int,sites> states{};
    std::array<double,sites*20> partials{},expected{},got{};
    for(int i=0;i<20;++i) {
        identity[i*21+i]=1.;
        identity[i*21+20]=std::numeric_limits<double>::quiet_NaN();
        for(int j=0;j<=20;++j) tip[i*21+j]=(1+(i*7+j*3)%29)/31.;
    }
    for(int s=0;s<sites;++s) {
        states[s]=s%21;
        for(int j=0;j<20;++j) {
            const int k=s*20+j;
            partials[k]=(1+k%19)/23.;
            if(k%11==0) partials[k]=std::numeric_limits<double>::denorm_min();
            if(s>=begin && s<end) expected[k]=tip[j*21+states[s]]*partials[k];
        }
    }
    const auto run=[&](double* output) {
        return aioi_beagle::protein_identity_states(output,states.data()+begin,partials.data()+20*begin,
                                                     tip.data(),identity.data(),end-begin);
    };
    auto* dest=got.data()+20*begin;
    if(!run(dest) || std::memcmp(expected.data(),got.data(),sizeof got))
        throw std::runtime_error("Protein identity changed a compact state, missing pad or active range");
    if(run(partials.data()+20*begin+1))
        throw std::runtime_error("Protein identity accepted partial overlap");
    for(double x:{std::numeric_limits<double>::denorm_min(),-0.}) {
        identity[19*21+18]=x;
        if(run(dest)) throw std::runtime_error("Protein identity accepted a different matrix");
    }
    identity[19*21+18]=0.;
    for(double x:{-0.,-1.,std::numeric_limits<double>::infinity(),std::numeric_limits<double>::quiet_NaN()}) {
        partials[end*20-1]=x;
        if(run(dest)) throw std::runtime_error("Protein identity missed an exceptional final partial");
    }
    // Reverse the roles. All observed states select one of twenty
    // dense rows. The missing state still uses every row and its pad.
    partials[end*20-1]=0.125;
    for(int j=0;j<20;++j) identity[j*21+20]=(j+1)/32.;
    const auto reverse=[&] {
        return aioi_beagle::protein_identity_states(dest,states.data()+begin,partials.data()+20*begin,
                                                     identity.data(),tip.data(),end-begin);
    };
    if(!reverse()) throw std::runtime_error("Protein identity tip refused observed states");
    for(int s=begin;s<end;++s) for(int i=0;i<20;++i) {
        double even=0.,odd=0.;
        for(int j=0;j<20;j+=2) {
            even+=tip[i*21+j]*partials[s*20+j];
            odd+=tip[i*21+j+1]*partials[s*20+j+1];
        }
        const double result=identity[21*i+states[s]]*(even+odd);
        if(std::bit_cast<std::uint64_t>(result)!=std::bit_cast<std::uint64_t>(got[s*20+i]))
            throw std::runtime_error("Protein identity tip changed a projected state");
    }
    identity[1]=std::numeric_limits<double>::denorm_min();
    if(reverse()) throw std::runtime_error("Protein tip skipped a nonzero coefficient");
    identity[1]=0.;
    partials[end*20-1]=std::numeric_limits<double>::max();
    if(reverse()) throw std::runtime_error("Protein tip skipped an unbounded product");
    partials[end*20-1]=1.;
    tip[19*21+19]=-0.5;
    if(reverse()) throw std::runtime_error("Protein tip skipped a negative coefficient");
    tip[19*21+19]=0.;
    std::fill(states.begin(),states.end(),20);
    if(reverse()) throw std::runtime_error("An all-missing protein panel used observed-state work");
}
void check_dna_states(int cats) {
    // Gaps make the pinned CPU compute boundaries for empty partitions too.
    constexpr std::array bounds{0,3,3,12,13,36,37,37};
    constexpr int patterns=bounds.back(),partitions=bounds.size()-1;
    constexpr long flags=BEAGLE_FLAG_PROCESSOR_CPU|BEAGLE_FLAG_PRECISION_DOUBLE|
        BEAGLE_FLAG_THREADING_NONE|BEAGLE_FLAG_SCALING_MANUAL|BEAGLE_FLAG_SCALERS_LOG|
        BEAGLE_FLAG_VECTOR_NONE;
    BeagleInstanceDetails info{};
    const int handle=beagleCreateInstance(2,2,1,4,patterns,1,2,cats,1,nullptr,0,flags,flags,&info);
    checked(handle);
    try {
        if(!info.implName || std::string_view(info.implName)!="CPU-4State-Double")
            throw std::runtime_error("Expected the CPU4 double kernel");
        std::array<int,patterns> states{},ids{};
        for(int s=0;s<patterns;++s) states[s]=s<4?4:(s*3+s/5)%5;
        for(int p=0;p<partitions;++p) std::fill(ids.begin()+bounds[p],ids.begin()+bounds[p+1],p);
        std::vector<double> partials(4*patterns*cats),identity(16*cats),tip(16*cats),dense(16*cats);
        for(int c=0;c<cats;++c) {
            for(int j=0;j<16;++j) {
                identity[16*c+j]=j%5==0?1.:0.;
                tip[16*c+j]=(1+(j*11+c)%23)/29.;
                dense[16*c+j]=(1+(j*7+c)%31)/37.;
            }
            for(int s=0;s<patterns;++s) for(int i=0;i<4;++i) {
                // The first four sites expose even a one-bit off-diagonal change.
                partials[(c*patterns+s)*4+i]=s<4 ? double(s==i) : ((11*s+5*c+i)%29)/31.;
            }
        }
        // The final product at site 8 underflows to -0. Normalizing
        // zeros after multiplication would lose that sign.
        tip[0]=-0x1p-80;
        tip[1]=-0.;
        partials[4*8]=std::numeric_limits<double>::min();
        const std::vector<double> weights(patterns,1.);
        checked(beagleSetPatternWeights(handle,weights.data()));
        checked(beagleSetTipStates(handle,0,states.data()));
        checked(beagleSetPartials(handle,1,partials.data()));
        checked(beagleSetPatternPartitions(handle,partitions,ids.data()));

        const auto exercise=[&](const std::string& name,const auto& left,const auto& right,
                                const auto& input,bool all_ranges=true) {
            constexpr double pad=.75;
            checked(beagleSetTransitionMatrix(handle,0,left.data(),pad));
            checked(beagleSetTransitionMatrix(handle,1,right.data(),-3.));
            for(int part=-1;part<(all_ranges?partitions:0);++part)
            for(bool alias:{false,true}) for(int a:{0,1}) {
                const int dest=alias?1:2;
                auto expected=alias?input:std::vector<double>(input.size(),-9.);
                checked(beagleSetPartials(handle,1,input.data()));
                if(!alias) checked(beagleSetPartials(handle,dest,expected.data()));
                const int begin=part<0?0:bounds[part],end=part<0?patterns:bounds[part+1];
                for(int c=0;c<cats;++c) for(int s=begin;s<end;++s) for(int i=0;i<4;++i) {
                    const int v=(c*patterns+s)*4,row=c*16+i*4;
                    const double* p=input.data()+v;
                    const double* m=right.data()+row;
                    // Match CPU4's single left-associated expression, including
                    // the platform's normal FP contraction within the expression.
                    const double sum=m[0]*p[0]+m[1]*p[1]+m[2]*p[2]+m[3]*p[3];
                    expected[v+i]=(states[s]==4?pad:left[row+states[s]])*sum;
                }
                const int b=1-a;
                if(part<0) {
                    const BeagleOperation op{dest,BEAGLE_OP_NONE,BEAGLE_OP_NONE,a,a,b,b};
                    checked(beagleUpdatePartials(handle,&op,1,BEAGLE_OP_NONE));
                } else {
                    const BeagleOperationByPartition op{dest,BEAGLE_OP_NONE,BEAGLE_OP_NONE,a,a,b,b,part,BEAGLE_OP_NONE};
                    checked(beagleUpdatePartialsByPartition(handle,&op,1));
                }
                std::vector<double> actual(input.size());
                checked(beagleGetPartials(handle,dest,BEAGLE_OP_NONE,actual.data()));
                for(std::size_t i=0;i<actual.size();++i) {
                    ++checks;
                    if(std::bit_cast<std::uint64_t>(actual[i])!=std::bit_cast<std::uint64_t>(expected[i]))
                        throw std::runtime_error("CPU4 state/partial mismatch "+name+" cats="+std::to_string(cats)+
                            " partition="+std::to_string(part)+" alias="+std::to_string(alias)+
                            " first="+std::to_string(a)+" index="+std::to_string(i));
                }
            }
        };
        exercise("identity",tip,identity,partials);
        exercise("both identity",identity,identity,partials);
        exercise("tip identity",identity,dense,partials);
        exercise("dense",tip,dense,partials);
        const double tiny=std::numeric_limits<double>::denorm_min();
        for(int j=0;j<16;++j) {
            auto near=identity;
            near[16*(cats-1)+j]=j%5==0?std::nextafter(1.,0.):tiny;
            exercise("near identity "+std::to_string(j),tip,near,partials,false);
        }
        if(cats>=4) {
            auto mixed=identity;
            std::copy_n(dense.begin()+16,16,mixed.begin()+16);
            mixed[32+14]=0x1p-80;
            exercise("mixed",tip,mixed,partials);
        }
        auto unusual=partials;
        constexpr double inf=std::numeric_limits<double>::infinity();
        constexpr double nan=std::numeric_limits<double>::quiet_NaN();
        for(int c=0;c<cats;++c) {
            double* p=unusual.data()+4*c*patterns;
            p[4*4+1]=tiny;
            p[4*8+2]=-0.;
            p[4*9+3]=-0.5;
            p[4*13+1]=inf;
            p[4*22+2]=-inf;
            p[4*35]=nan;
            p[4*36+3]=std::numeric_limits<double>::max();
        }
        exercise("special partials",tip,identity,unusual);
        for(double last:{-0.,inf,nan}) {
            auto late=partials;
            late.back()=last;
            exercise("exceptional tail "+std::to_string(last),tip,identity,late,false);
        }
        auto special_tip=tip;
        special_tip[2]=inf;
        special_tip[3]=nan;
        exercise("special tip",special_tip,identity,partials);
        auto exceptional=identity;
        exceptional[14]=nan;
        exercise("NaN matrix",tip,exceptional,partials);
        exceptional[14]=inf;
        exercise("infinite matrix",tip,exceptional,partials);
    } catch(...) {beagleFinalizeInstance(handle);throw;}
    checked(beagleFinalizeInstance(handle));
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
    check_protein_identity_range();
    for(int cats:{1,4,5}) check_dna_states(cats);
    for(bool vector:{false,true}) for(int patterns:{1,4,6,11,17,119}) for(int cats:{1,5}) {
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
            for(unsigned matrix_case=0;matrix_case<6;++matrix_case) {
                if(matrix_case) for(int cat=0;cat<cats;++cat) for(int i=0;i<20;++i) for(int j=0;j<20;++j) {
                    m1[cat*400+i*20+j]=i==j?1.:0.;m2[cat*400+i*20+j]=i==j?1.:matrix_case==2?1e-200:0.;
                    if(matrix_case==3 || matrix_case==4) m1[cat*400+i*20+j]=(1+(cat*7+i*11+j)%31)/32.;
                    if(matrix_case==5) m2[cat*400+i*20+j]=(1+(cat*5+i*7+j)%29)/31.;
                }
                if(matrix_case==4) p2.back()=-0.25; // Replay a partially written final category.
                if(matrix_case==5) p2.back()=0.25;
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
