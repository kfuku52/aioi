// Copyright (c) 2026 aioi contributors. MIT license.
// Extends the pinned MIT BEAGLE generic CPU implementation. It retains that
// implementation's even/odd sum order while vectorizing independent states.
#include "libhmsbeagle/CPU/BeagleCPUImpl.h"
#include <immintrin.h>
#include <memory>
#include <array>
#include <cstdint>
#include <cstring>
#include "beagle_private_row_pad.hpp"
#include "beagle_protein_identity.hpp"
namespace {
using Base=beagle::cpu::BeagleCPUImpl<double,1,0>;
class Avx20 final:public Base
#if AIOI_GNU_X86_ROW_PAD
    ,public aioi_beagle::RowPadUpload
#endif
{
public:
    const char* getName() override {return "CPU-AVX20-Double";}
    const long getFlags() override {return (Base::getFlags()&~BEAGLE_FLAG_VECTOR_NONE)|BEAGLE_FLAG_VECTOR_AVX;}
#if AIOI_GNU_X86_ROW_PAD
    bool supports_row_pad() const noexcept override {
        return kStateCount==20 && (kPatternCount==118 || kPatternCount==85 || kPatternCount==86 ||
                                   kPatternCount==97 || kPatternCount==98 || kPatternCount==92 ||
                                   kPatternCount==88 || kPatternCount==256) && kCategoryCount==4 &&
               kMatrixSize==420 && __builtin_cpu_supports("avx");
    }
    int upload_row_pad(int index,const double* matrix) noexcept override {
        if(!matrix || index<0 || static_cast<unsigned>(index)>=kMatrixCount ||
           !supports_row_pad() || !aioi_beagle::row_pad_environment())
            return BEAGLE_ERROR_OUT_OF_RANGE;
        for(int i=0;i<1600;++i) {
            std::uint64_t bits;
            std::memcpy(&bits,matrix+i,sizeof bits);
            if(bits && (bits<0x0010000000000000ULL || bits>0x3ff0000000000000ULL))
                return BEAGLE_ERROR_OUT_OF_RANGE;
        }
        auto* destination=gTransitionMatrices[index];
        for(int row=0;row<80;++row) {
            const auto* source=matrix+row*20;
            double even=0.,odd=0.;
            for(int j=0;j<20;j+=2) {
                even+=source[j];
                odd+=source[j+1];
            }
            std::memcpy(destination,source,20*sizeof(double));
            destination[20]=even+odd;
            destination+=21;
        }
        return BEAGLE_SUCCESS;
    }
#endif
protected:
    __attribute__((target("avx")))
    void calcStatesPartials(double* dest,const int* states,const double* m1,
        const double* p2,const double* m2,int start,int end) override {
        const auto bytes=static_cast<std::uintptr_t>(kPatternCount)*20*static_cast<std::uintptr_t>(kCategoryCount)*sizeof(double);
        const auto d=reinterpret_cast<std::uintptr_t>(dest),b=reinterpret_cast<std::uintptr_t>(p2);
        if(d<b+bytes&&b<d+bytes) {
            Base::calcStatesPartials(dest,states,m1,p2,m2,start,end);return;
        }
        alignas(32) std::array<double,400> transposed;
        for(int cat=0;cat<kCategoryCount;++cat) {
            const auto* q1=m1+cat*kMatrixSize;const auto* q2=m2+cat*kMatrixSize;
            const auto offset=static_cast<std::size_t>(cat)*20*static_cast<std::size_t>(kPatternCount);
            const auto begin=offset+static_cast<std::size_t>(start)*20;
            if(aioi_beagle::protein_identity_states(dest+begin,states+start,p2+begin,q1,q2,end-start)) continue;
            for(int j=0;j<20;++j) for(int i=0;i<20;++i) transposed[j*20+i]=q2[i*21+j];
            for(int site=start;site<end;++site) {
                const auto v=offset+static_cast<std::size_t>(site)*20;const int state=states[site];
                for(int i=0;i<20;i+=4) {
                    auto a=_mm256_setzero_pd(),bpart=_mm256_setzero_pd();
                    for(int j=0;j<20;j+=4) {
                        a=_mm256_add_pd(a,_mm256_mul_pd(_mm256_load_pd(transposed.data()+j*20+i),_mm256_set1_pd(p2[v+j])));
                        bpart=_mm256_add_pd(bpart,_mm256_mul_pd(_mm256_load_pd(transposed.data()+(j+1)*20+i),_mm256_set1_pd(p2[v+j+1])));
                        a=_mm256_add_pd(a,_mm256_mul_pd(_mm256_load_pd(transposed.data()+(j+2)*20+i),_mm256_set1_pd(p2[v+j+2])));
                        bpart=_mm256_add_pd(bpart,_mm256_mul_pd(_mm256_load_pd(transposed.data()+(j+3)*20+i),_mm256_set1_pd(p2[v+j+3])));
                    }
                    const auto tip=_mm256_setr_pd(q1[i*21+state],q1[(i+1)*21+state],q1[(i+2)*21+state],q1[(i+3)*21+state]);
                    _mm256_storeu_pd(dest+v+i,_mm256_mul_pd(tip,_mm256_add_pd(a,bpart)));
                }
            }
        }
    }
    __attribute__((target("avx")))
    void calcPartialsPartials(double* dest,const double* p1,const double* m1,
        const double* p2,const double* m2,int start,int end) override {
        const auto bytes=static_cast<std::uintptr_t>(kPatternCount)*20*static_cast<std::uintptr_t>(kCategoryCount)*sizeof(double);
        const auto d=reinterpret_cast<std::uintptr_t>(dest),a=reinterpret_cast<std::uintptr_t>(p1),b=reinterpret_cast<std::uintptr_t>(p2);
        if((d<a+bytes&&a<d+bytes)||(d<b+bytes&&b<d+bytes)) {
            Base::calcPartialsPartials(dest,p1,m1,p2,m2,start,end);return;
        }
        alignas(32) std::array<double,400> t1,t2;
        for(int cat=0;cat<kCategoryCount;++cat) {
            const auto* q1=m1+cat*kMatrixSize;const auto* q2=m2+cat*kMatrixSize;
            bool identity=true;
            for(int i=0;identity&&i<20;++i) for(int j=0;j<20;++j) {
                const double expected=i==j?1.0:0.0;
                if(q1[i*21+j]!=expected||q2[i*21+j]!=expected) {identity=false;break;}
            }
            if(identity) {
                const auto offset=static_cast<std::size_t>(cat)*20*static_cast<std::size_t>(kPatternCount);
                for(int site=start;site<end;++site) for(int i=0;i<20;i+=4) {
                    const auto v=offset+static_cast<std::size_t>(site)*20+i;
                    _mm256_storeu_pd(dest+v,_mm256_add_pd(_mm256_mul_pd(_mm256_loadu_pd(p1+v),_mm256_loadu_pd(p2+v)),_mm256_setzero_pd()));
                }
                continue;
            }
            const auto offset=static_cast<std::size_t>(cat)*20*static_cast<std::size_t>(kPatternCount);
            const auto begin=offset+static_cast<std::size_t>(start)*20;
            const bool left=aioi_beagle::protein_identity_operand(q1,p1+begin,end-start);
            if(left || aioi_beagle::protein_identity_operand(q2,p2+begin,end-start)) {
                const auto* dense=left?q2:q1;
                const auto* input=left?p2:p1;
                const auto* fixed=left?p1:p2;
                for(int j=0;j<20;++j) for(int i=0;i<20;++i) t1[j*20+i]=dense[i*21+j];
                for(int site=start;site<end;++site) {
                    const auto v=offset+static_cast<std::size_t>(site)*20;
                    for(int i=0;i<20;i+=4) {
                        auto even=_mm256_setzero_pd(),odd=even;
                        for(int j=0;j<20;j+=2) {
                            even=_mm256_add_pd(even,_mm256_mul_pd(_mm256_load_pd(t1.data()+j*20+i),_mm256_set1_pd(input[v+j])));
                            odd=_mm256_add_pd(odd,_mm256_mul_pd(_mm256_load_pd(t1.data()+(j+1)*20+i),_mm256_set1_pd(input[v+j+1])));
                        }
                        const auto value=_mm256_add_pd(_mm256_loadu_pd(fixed+v+i),_mm256_setzero_pd());
                        _mm256_storeu_pd(dest+v+i,_mm256_mul_pd(value,_mm256_add_pd(even,odd)));
                    }
                }
                continue;
            }
            for(int j=0;j<20;++j) for(int i=0;i<20;++i) {t1[j*20+i]=q1[i*21+j];t2[j*20+i]=q2[i*21+j];}
            for(int site=start;site<end;++site) {
                const auto v=offset+static_cast<std::size_t>(site)*20;
                for(int i=0;i<20;i+=4) {
                    auto a1=_mm256_setzero_pd(),a2=_mm256_setzero_pd(),b1=_mm256_setzero_pd(),b2=_mm256_setzero_pd();
                    for(int j=0;j<20;j+=4) {
                        a1=_mm256_add_pd(a1,_mm256_mul_pd(_mm256_load_pd(t1.data()+j*20+i),_mm256_set1_pd(p1[v+j])));
                        a2=_mm256_add_pd(a2,_mm256_mul_pd(_mm256_load_pd(t2.data()+j*20+i),_mm256_set1_pd(p2[v+j])));
                        b1=_mm256_add_pd(b1,_mm256_mul_pd(_mm256_load_pd(t1.data()+(j+1)*20+i),_mm256_set1_pd(p1[v+j+1])));
                        b2=_mm256_add_pd(b2,_mm256_mul_pd(_mm256_load_pd(t2.data()+(j+1)*20+i),_mm256_set1_pd(p2[v+j+1])));
                        a1=_mm256_add_pd(a1,_mm256_mul_pd(_mm256_load_pd(t1.data()+(j+2)*20+i),_mm256_set1_pd(p1[v+j+2])));
                        a2=_mm256_add_pd(a2,_mm256_mul_pd(_mm256_load_pd(t2.data()+(j+2)*20+i),_mm256_set1_pd(p2[v+j+2])));
                        b1=_mm256_add_pd(b1,_mm256_mul_pd(_mm256_load_pd(t1.data()+(j+3)*20+i),_mm256_set1_pd(p1[v+j+3])));
                        b2=_mm256_add_pd(b2,_mm256_mul_pd(_mm256_load_pd(t2.data()+(j+3)*20+i),_mm256_set1_pd(p2[v+j+3])));
                    }
                    _mm256_storeu_pd(dest+v+i,_mm256_mul_pd(_mm256_add_pd(a1,b1),_mm256_add_pd(a2,b2)));
                }
            }
        }
    }
};
class Factory final:public beagle::cpu::BeagleCPUImplFactory<double> {
public:
    const char* getName() override {return "CPU-AVX20-Double";}
    const long getFlags() override {return (beagle::cpu::BeagleCPUImplFactory<double>::getFlags()&~BEAGLE_FLAG_VECTOR_NONE)|BEAGLE_FLAG_VECTOR_AVX;}
    beagle::BeagleImpl* createImpl(int tips,int partials,int compact,int states,int patterns,int eigen,int matrices,int cats,int scales,
        int resource,int plugin,long preference,long requirement,int* error) override {
        if(states!=20) {*error=BEAGLE_ERROR_NO_RESOURCE;return nullptr;}
        // Value initialization also zeros optional flags left untouched by Base.
        std::unique_ptr<Avx20> impl(new Avx20());
        *error=impl->createInstance(tips,partials,compact,states,patterns,eigen,matrices,cats,scales,resource,plugin,preference,requirement);
        return *error==BEAGLE_SUCCESS?impl.release():nullptr;
    }
};
}
beagle::BeagleImplFactory* aioi_beagle_avx20_factory() {return new Factory;}
