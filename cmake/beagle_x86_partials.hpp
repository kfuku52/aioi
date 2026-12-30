// Copyright (c) 2026 aioi contributors. MIT license.
#pragma once
#include <immintrin.h>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#include "beagle_scale_policy.hpp"

namespace aioi_beagle {
#define AIOI_AVX __attribute__((target("avx")))
template<int States>
AIOI_AVX inline bool scale_four_categories(double* partials,double* scales,double* cumulative,int patterns,int padded) {
    const auto stride=static_cast<std::size_t>(padded)*States;
    int site=0;
    // Four DNA sites occupy four independent AVX registers. Merge
    // across categories in the original order, then transpose each
    // pair of state maxima into one lane per site for the division.
    if(States==4) for(;patterns-site>=4;site+=4) {
        auto* first=partials+static_cast<std::size_t>(site)*4;
        __m256d m[4]{};
        for(int cat=0;cat<4;++cat) for(int k=0;k<4;++k)
            m[k]=_mm256_max_pd(_mm256_loadu_pd(first+cat*stride+4*k),m[k]);
        const auto ab=_mm256_max_pd(_mm256_unpacklo_pd(m[0],m[1]),_mm256_unpackhi_pd(m[0],m[1]));
        const auto cd=_mm256_max_pd(_mm256_unpacklo_pd(m[2],m[3]),_mm256_unpackhi_pd(m[2],m[3]));
        const auto top=_mm256_max_pd(_mm256_permute2f128_pd(ab,cd,0x20),_mm256_permute2f128_pd(ab,cd,0x31));
        alignas(32) double peaks[4];
        _mm256_store_pd(peaks,top);
        const auto one=_mm256_set1_pd(1.);
        const auto empty=_mm256_cmp_pd(top,_mm256_setzero_pd(),_CMP_EQ_OQ);
        const auto flat=_mm256_or_pd(empty,_mm256_cmp_pd(top,one,_CMP_EQ_OQ));
        const unsigned skip=_mm256_movemask_pd(flat);
        if(skip==15) {
            _mm256_storeu_pd(scales+site,_mm256_setzero_pd());
            if(cumulative) _mm256_storeu_pd(cumulative+site,_mm256_add_pd(_mm256_loadu_pd(cumulative+site),_mm256_setzero_pd()));
            continue;
        }
        // Avoid a reciprocal of zero or overflow for a tiny maximum.
        // Such lanes either skip scaling or divide their rows directly.
        const auto tiny=_mm256_cmp_pd(top,_mm256_set1_pd(1./std::numeric_limits<double>::max()),_CMP_LE_OQ);
        alignas(32) double inverses[4];
        _mm256_store_pd(inverses,_mm256_div_pd(one,_mm256_blendv_pd(top,one,tiny)));
        for(int k=0;k<4;++k) {
            double factor=0.;
            if(!(skip&(1u<<k))) {
                const bool div=scale_requires_division(peaks[k]);
                const auto scale=_mm256_set1_pd(div?peaks[k]:inverses[k]);
                for(int cat=0;cat<4;++cat) {
                    auto* row=first+cat*stride+4*k;
                    auto p=_mm256_loadu_pd(row);
                    _mm256_storeu_pd(row,div?_mm256_div_pd(p,scale):_mm256_mul_pd(p,scale));
                }
                factor=std::log(peaks[k]);
            }
            scales[site+k]=factor;
            if(cumulative) cumulative[site+k]+=factor;
        }
    }
    for(;site<patterns;++site) {
        double* first=partials+static_cast<std::size_t>(site)*States;
        auto maxima=_mm256_setzero_pd();
        if(States==20) {
            // Keep four independent category maxima. The running
            // maximum stays second, including for unordered operands.
            auto second=maxima,third=maxima,fourth=maxima;
            for(int state=0;state<20;state+=4) {
                maxima=_mm256_max_pd(_mm256_loadu_pd(first+state),maxima);
                second=_mm256_max_pd(_mm256_loadu_pd(first+stride+state),second);
                third=_mm256_max_pd(_mm256_loadu_pd(first+2*stride+state),third);
                fourth=_mm256_max_pd(_mm256_loadu_pd(first+3*stride+state),fourth);
            }
            maxima=_mm256_max_pd(_mm256_max_pd(maxima,second),_mm256_max_pd(third,fourth));
        } else {
            for(int cat=0;cat<4;++cat)
                for(int state=0;state<States;state+=4)
                    maxima=_mm256_max_pd(_mm256_loadu_pd(first+cat*stride+state),maxima);
        }
        auto halves=_mm_max_pd(_mm256_castpd256_pd128(maxima),_mm256_extractf128_pd(maxima,1));
        const auto maximum=_mm_cvtsd_f64(_mm_max_sd(halves,_mm_unpackhi_pd(halves,halves)));
        double factor=0.;
        if(maximum!=0. && maximum!=1.) {
            const bool divide=scale_requires_division(maximum);
            const auto scale=_mm256_set1_pd(divide?maximum:1./maximum);
            for(int cat=0;cat<4;++cat)
                for(int state=0;state<States;state+=4) {
                    double* row=first+cat*stride+state;
                    const auto values=_mm256_loadu_pd(row);
                    _mm256_storeu_pd(row,divide?_mm256_div_pd(values,scale):_mm256_mul_pd(values,scale));
                }
            factor=std::log(maximum);
        }
        scales[site]=factor;
        if(cumulative) cumulative[site]+=factor;
    }
    return true;
}
template<int States> inline bool scale_four_categories(float*,float*,float*,int,int) {return false;}

struct DnaColumns { __m256d v[5]; };
AIOI_AVX inline DnaColumns dna_columns(const double* matrix) {
    DnaColumns out;
    for(int j=0;j<5;++j)
        out.v[j]=_mm256_setr_pd(matrix[j],matrix[5+j],matrix[10+j],matrix[15+j]);
    return out;
}
AIOI_AVX inline __m256d dna_project(const DnaColumns& m,const double* p) {
    auto sum=_mm256_mul_pd(m.v[0],_mm256_set1_pd(p[0]));
    for(int j=1;j<4;++j) sum=_mm256_add_pd(sum,_mm256_mul_pd(m.v[j],_mm256_set1_pd(p[j])));
    return sum;
}
inline bool overlaps(const double* a,const double* b,std::size_t count) {
    const auto x=reinterpret_cast<std::uintptr_t>(a),y=reinterpret_cast<std::uintptr_t>(b);
    return (x>=y?x-y:y-x)<count*sizeof(double);
}
inline bool exact_dna_identity(const double* matrix) {
    static const double identity[4][4]={{1},{0,1},{0,0,1},{0,0,0,1}};
    for(int row=0;row<4;++row)
        if(std::memcmp(matrix+row*5,identity[row],sizeof identity[row])) return false;
    return true;
}
AIOI_AVX inline bool dna_partials(double* dest,const double* p1,const double* m1,
                                  const double* p2,const double* m2,int padded,int cats,int begin,int end) {
    const auto stride=static_cast<std::size_t>(padded)*4;
    if(overlaps(dest,p1,stride*cats)||overlaps(dest,p2,stride*cats)) return false;
    for(int cat=0;cat<cats;++cat) {
        const auto* left=m1+cat*20;
        const auto* right=m2+cat*20;
        int site=begin;
        // An identity dot is the diagonal partial for finite,
        // nonnegative inputs under gradual underflow. Keep the sign
        // bits in the refusal mask, including -0. On the first
        // refusal, recompute that site and its suffix in full.
        if(end-begin>=8 && (left[0]==1. || right[0]==1.) && !(_mm_getcsr()&_MM_FLUSH_ZERO_MASK)) {
            const bool l=exact_dna_identity(left),r=exact_dna_identity(right);
            if(l || r) {
                const auto inf=_mm256_set1_pd(std::numeric_limits<double>::infinity());
                const auto dense=dna_columns(l?right:left);
                for(;site<end;++site) {
                    const auto offset=cat*stride+static_cast<std::size_t>(site)*4;
                    const auto x=_mm256_loadu_pd((l?p1:p2)+offset);
                    auto bad=_mm256_or_pd(x,_mm256_cmp_pd(x,inf,_CMP_NLT_UQ));
                    __m256d y;
                    if(l && r) {
                        y=_mm256_loadu_pd(p2+offset);
                        bad=_mm256_or_pd(bad,_mm256_or_pd(y,_mm256_cmp_pd(y,inf,_CMP_NLT_UQ)));
                    } else y=dna_project(dense,(l?p2:p1)+offset);
                    if(_mm256_movemask_pd(bad)) break;
                    _mm256_storeu_pd(dest+offset,_mm256_mul_pd(x,y));
                }
                if(site==end) continue;
            }
        }
        const auto a=dna_columns(left),b=dna_columns(right);
        for(;site<end;++site) {
            const auto offset=cat*stride+static_cast<std::size_t>(site)*4;
            _mm256_storeu_pd(dest+offset,_mm256_mul_pd(dna_project(a,p1+offset),dna_project(b,p2+offset)));
        }
    }
    return true;
}
inline bool dna_partials(float*,const float*,const float*,const float*,const float*,int,int,int,int) {return false;}
AIOI_AVX inline bool dna_states(double* dest,const int* states,const double* m1,
                                const double* p2,const double* m2,int padded,int cats,int begin,int end) {
    const auto stride=static_cast<std::size_t>(padded)*4;
    if(overlaps(dest,p2,stride*cats)) return false;
    if(begin>=end) return true;
    for(int cat=0;cat<cats;++cat) {
        const auto a=dna_columns(m1+cat*20);
        const auto* matrix=m2+cat*20;
        int site=begin;
        // With gradual underflow, 1*p is exact and the other products
        // are +0. FTZ alone could drop p before the final multiply.
        if(exact_dna_identity(matrix) && !(_mm_getcsr()&_MM_FLUSH_ZERO_MASK)) {
            const auto inf=_mm256_set1_pd(std::numeric_limits<double>::infinity());
            for(;site<end;++site) {
                const auto offset=cat*stride+static_cast<std::size_t>(site)*4;
                const auto p=_mm256_loadu_pd(p2+offset);
                // Keep the sign bits (including -0) and flag +Inf and NaNs.
                const auto invalid=_mm256_or_pd(p,_mm256_cmp_pd(p,inf,_CMP_NLT_UQ));
                if(_mm256_movemask_pd(invalid)) break;
                _mm256_storeu_pd(dest+offset,_mm256_mul_pd(a.v[states[site]],p));
            }
            if(site==end) continue;
        }
        const auto b=dna_columns(matrix);
        for(;site<end;++site) {
            const auto offset=cat*stride+static_cast<std::size_t>(site)*4;
            _mm256_storeu_pd(dest+offset,_mm256_mul_pd(a.v[states[site]],dna_project(b,p2+offset)));
        }
    }
    return true;
}
inline bool dna_states(float*,const int*,const float*,const float*,const float*,int,int,int,int) {return false;}
#undef AIOI_AVX
}
