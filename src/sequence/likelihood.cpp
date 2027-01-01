#include <cstdlib>
#include "aioi/version.hpp"
#include "aioi/detail/branch_trials.hpp"
#include "aioi/likelihood.hpp"
#include "fixed_model_pattern_classes.hpp"
#include "beagle_private_row_pad.hpp"
#include "aioi/detail/codon.hpp"
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/tree_update.hpp"
#include "aioi/timing.hpp"
#include "aioi/error.hpp"
#include "aioi/memory.hpp"
#include "../numerics/workspace_memory.hpp"
#include "aioi/detail/empirical_aa.hpp"
#include <libhmsbeagle/beagle.h>
#include <libhmsbeagle/BeagleImpl.h>
#include <algorithm>
#include <bit>
#include <cassert>
#include <cfloat>
#include <cmath>
#include <cfenv>
#if defined(__aarch64__) && (defined(__APPLE__) || defined(AIOI_ARM_ORDERED_RELEASE))
#include <arm_neon.h>
#endif
#include <cstring>
#include <functional>
#include <exception>
#include <iomanip>
#include <limits>
#include <latch>
#include <map>
#include <numeric>
#include <numbers>
#include <set>
#include <sstream>
#include <span>
#include <stdexcept>
#include <string_view>
#include <thread>
#include <condition_variable>
#include <mutex>
#include <type_traits>
#include <unordered_map>
#include <unordered_set>
#include <utility>
#if defined(AIOI_NATIVE_AVX20_ENABLED) && AIOI_NATIVE_AVX20_ENABLED
#include <immintrin.h>
#endif

#if defined(__aarch64__) && defined(__apple_build_version__) && __clang_major__ == 21 && defined(NDEBUG) && defined(__OPTIMIZE__)
#define AIOI_APPLE_ARM64_CLANG21_RELEASE 1
#else
#define AIOI_APPLE_ARM64_CLANG21_RELEASE 0
#endif

#if defined(AIOI_LG_BRANCH_PROFILE_RELEASE) && defined(__linux__) && defined(__x86_64__) && \
    defined(__GNUC__) && !defined(__clang__) && __GNUC__ == 13 && defined(NDEBUG) && \
    defined(__OPTIMIZE__) && !defined(__FAST_MATH__) && defined(AIOI_NATIVE_AVX20_ENABLED) && AIOI_NATIVE_AVX20_ENABLED
#define AIOI_X86_LG_BRANCH_PROFILE_AVX 1
#else
#define AIOI_X86_LG_BRANCH_PROFILE_AVX 0
#endif

#if defined(AIOI_NATIVE_AVX20_ENABLED) && AIOI_NATIVE_AVX20_ENABLED && \
    defined(__linux__) && defined(__x86_64__) && defined(__GNUC__) && !defined(__clang__) && \
    defined(NDEBUG) && defined(__OPTIMIZE__) && defined(__SSE2_MATH__) && FLT_EVAL_METHOD == 0 && \
    !defined(__FMA__) && !defined(__FAST_MATH__)
#define AIOI_X86_DNA_BRANCH_ROWS_AVX 1
#else
#define AIOI_X86_DNA_BRANCH_ROWS_AVX 0
#endif

#if defined(__linux__) && defined(__aarch64__) && defined(__GNUC__) && !defined(__clang__) && __GNUC__ == 13 && \
    defined(AIOI_ARM_ORDERED_RELEASE) && defined(NDEBUG) && defined(__OPTIMIZE__) && !defined(__FAST_MATH__)
#define AIOI_ARM_NATIVE_BRANCH_SLICES 1
#endif

#if defined(__linux__) && defined(__x86_64__) && defined(__GNUC__) && !defined(__clang__) && \
    __GNUC__==13 && AIOI_NATIVE_AVX20_ENABLED && defined(NDEBUG) && defined(__OPTIMIZE__) && !defined(__FAST_MATH__)
#define AIOI_X86_BEAGLE_SPR_RECHECKS 1
#else
#define AIOI_X86_BEAGLE_SPR_RECHECKS 0
#endif

#if (AIOI_X86_DNA_BRANCH_ROWS_AVX && AIOI_X86_LG_BRANCH_PROFILE_AVX) || \
    (AIOI_APPLE_ARM64_CLANG21_RELEASE && defined(AIOI_ORDERED_APPLE_TRANSITION) && !defined(__FAST_MATH__))
#define AIOI_ORDERED_R4 1
#else
#define AIOI_ORDERED_R4 0
#endif

#if AIOI_APPLE_ARM64_CLANG21_RELEASE && AIOI_ORDERED_R4
#include "beagle_arm64_partials.hpp"
#include <dlfcn.h>
#include <mach-o/getsect.h>
#endif

namespace beagle { BeagleImpl* getBeagleInstance(int instance); }
namespace aioi {
namespace {
struct BeagleCandidatePruning;
#if AIOI_APPLE_ARM64_CLANG21_RELEASE && AIOI_ORDERED_R4
// CPU-Double also names the generic plugin when SIMD is disabled.
// The pinned plugin returns its own string literal as the implementation
// name. Query that loaded slice, failing closed for an unknown image.
bool has_neon20_partials(const char* implementation) {
    Dl_info image{};
    if (!dladdr(implementation, &image) || !image.dli_fbase) return false;
    unsigned long size = 0;
    const auto* version = getsectiondata(static_cast<const mach_header_64*>(image.dli_fbase),
                                         "__TEXT", "__aioi_neon20", &size);
    return version && size == 1 && *version == 1;
}
#endif
// A second scale buffer keeps long sums of BEAGLE's per-node log factors
// accurate on large trees in both cached and fresh evaluations.
bool group_root_scales(int tips) {return tips>=1000;}
constexpr std::size_t root_scale_group_size=64;

bool ordered_scale_group_environment() {
#if (AIOI_APPLE_ARM64_CLANG21_RELEASE && defined(AIOI_ORDERED_APPLE_TRANSITION) && !defined(__FAST_MATH__)) || \
    defined(AIOI_ARM_NATIVE_BRANCH_SLICES)
    std::uint64_t control;
    __asm__ volatile("mrs %0, fpcr" : "=r"(control));
    return control==0;
#elif defined(__linux__) && defined(__x86_64__) && defined(__GNUC__) && !defined(__clang__) && \
      __GNUC__==13 && defined(NDEBUG) && !defined(__FAST_MATH__)
    unsigned csr;
    unsigned short control;
    __asm__ volatile("stmxcsr %0" : "=m"(csr));
    __asm__ volatile("fnstcw %0" : "=m"(control));
    return (csr&0xffc0u)==0x1f80u && control==0x037fu;
#else
    return false;
#endif
}

// x86 can use fixed-width outside messages by default. ARM entry points
// check the model, branch workspace and floating-point controls at runtime.
#if defined(__x86_64__) && (defined(__GNUC__) || defined(__clang__))
constexpr bool native_fixed_rows=true;
#else
constexpr bool native_fixed_rows=false;
#endif

// SPR changes several internal pattern classes at a time. Reuse a small
// open-addressed table across rows instead of allocating a node for each
// distinct pair. The first occurrence still represents every pair.
class NativePatternPairs {
    struct Slot {
        std::uint64_t key=0;
        std::uint32_t first=0,generation=0;
    };
    std::vector<Slot> slots_;
    std::uint32_t generation_=0;
public:
    void begin(std::size_t sites) {
        const auto capacity=2*std::bit_ceil(sites);
        if(slots_.size()<capacity) slots_.resize(capacity);
        if(++generation_==0) {
            std::fill(slots_.begin(),slots_.end(),Slot{});
            ++generation_;
        }
    }
    std::size_t first(std::size_t left,std::size_t right,std::size_t site) {
        const auto key=(std::uint64_t{left}<<32)|std::uint64_t{right};
        auto hash=key^(key>>23);
        hash=(hash^(hash>>31))*0x9e3779b97f4a7c15ULL;
        const auto mask=slots_.size()-1;
        auto index=static_cast<std::size_t>(hash^(hash>>32))&mask;
        while(slots_[index].generation==generation_ && slots_[index].key!=key)
            index=(index+1)&mask;
        auto& slot=slots_[index];
        if(slot.generation!=generation_)
            slot={key,static_cast<std::uint32_t>(site),generation_};
        return slot.first;
    }
};
// Vectorize independent output states. Every state retains the original
// ascending input-state sum, normalization and log-scale addition order.
#if AIOI_APPLE_ARM64_CLANG21_RELEASE
constexpr bool ordered_arm_protein = true;
#else
constexpr bool ordered_arm_protein = false;
#endif
// These release kernels were compared against the full native workspace on
// each target. Other configurations keep the ordinary model-fit evaluator.
#if defined(__linux__) && (defined(__aarch64__) || defined(__x86_64__)) && defined(__GNUC__) && !defined(__clang__) && __GNUC__ == 13 && defined(NDEBUG) && defined(__OPTIMIZE__)
constexpr bool compact_model_fit_supported = true;
#else
constexpr bool compact_model_fit_supported = ordered_arm_protein;
#endif
#if defined(__aarch64__)
constexpr bool short_pattern_classes_supported = compact_model_fit_supported;
#else
constexpr bool short_pattern_classes_supported = false;
#endif
template<std::size_t N>
std::array<double,N*N> transpose_native(const double* matrix) {
    std::array<double,N*N> out;
    for(std::size_t j=0;j<N;++j) for(std::size_t i=0;i<N;++i)
        out[j*N+i]=matrix[i*N+j];
    return out;
}
template<std::size_t N,bool arm_protein,bool indexed>
void native_inside_class_rows(double* out,double* scales,const double* a,const double* as,
                        const double* c,const double* cs,const double* am,const double* cm,
                        std::size_t sites,std::size_t cats,std::size_t cat,bool identity,const std::size_t* representatives,
                        bool a_tip,bool c_tip,const detail::FixedModelPatternClasses::ChildClasses* children,
                        std::size_t first=0,bool defer_scaling=false) {
    std::array<double,N*N> at{},ct{};
    if(!identity) {at=transpose_native<N>(am);ct=transpose_native<N>(cm);}
    for(std::size_t site=first;site<sites;++site) {
        const auto k=site*cats+cat,offset=k*N;
        if(representatives && representatives[site]!=site && representatives[site]>=first) {
            const auto source=representatives[site]*cats+cat;
            std::copy_n(out+source*N,N,out+offset);scales[k]=scales[source];continue;
        }
        const std::size_t a_site=indexed?children[site][0]:site;
        const std::size_t c_site=indexed?children[site][1]:site;
        const auto ak=a_site*cats+cat,ck=c_site*cats+cat;
        const auto a_offset=(a_tip?a_site:ak)*N,c_offset=(c_tip?c_site:ck)*N;
        scales[k]=as[ak]+cs[ck];
        double maximum=0;
        if(identity) {
            for(std::size_t i=0;i<N;++i) {
                const double value=a[a_offset+i]*c[c_offset+i];out[offset+i]=value;
                maximum=std::max(maximum,value);
            }
        } else {
            std::array<double,N> x{},y{};
            if constexpr(arm_protein) {
                // Match the arm64 Release reduction: the vectorized prefix
                // rounds each product; the four scalar tail terms use FMA.
                // Each parent state still sums child states in ascending order.
#ifdef __clang__
#pragma clang fp contract(off)
#endif
                static_assert(N==20);
#if defined(__apple_build_version__)
                // UBSan bounds checks keep the original reduction scalar;
                // that build fuses all 20 multiply-adds.
                constexpr std::size_t rounded_prefix=__has_feature(undefined_behavior_sanitizer)?0:16;
#else
                constexpr std::size_t rounded_prefix=16;
#endif
                for(std::size_t j=0;j<rounded_prefix;++j) for(std::size_t i=0;i<N;++i) {
                    x[i]+=at[j*N+i]*a[a_offset+j];
                    y[i]+=ct[j*N+i]*c[c_offset+j];
                }
                for(std::size_t j=rounded_prefix;j<N;++j) for(std::size_t i=0;i<N;++i) {
                    x[i]=std::fma(at[j*N+i],a[a_offset+j],x[i]);
                    y[i]=std::fma(ct[j*N+i],c[c_offset+j],y[i]);
                }
            } else {
                for(std::size_t j=0;j<N;++j) for(std::size_t i=0;i<N;++i) {
                    x[i]+=at[j*N+i]*a[a_offset+j];y[i]+=ct[j*N+i]*c[c_offset+j];
                }
            }
            for(std::size_t i=0;i<N;++i) {out[offset+i]=x[i]*y[i];maximum=std::max(maximum,out[offset+i]);}
        }
        // Two unscaled children can cost at most 128 exponent bits.
        // Workspace::prepare_scaling bounds the remaining range at 800.
        if constexpr(indexed && N==4) {
            if(defer_scaling && maximum>=0x1p-64) continue;
        }
        if(maximum>0) {
            for(std::size_t i=0;i<N;++i) out[offset+i]/=maximum;
            scales[k]+=std::log(maximum);
        } else scales[k]=-std::numeric_limits<double>::infinity();
    }
}
// A certified edit usually changes one side of each ancestor. Remember the
// unchanged child's matrix product while the sweep visits that subtree.
struct BranchProjection {
    using ChildKey=std::array<std::uint64_t,2>;
    std::array<ChildKey,2> children{};
    NodeId parent=0;
    std::uint64_t model=0,classes=0;
    unsigned side=2;
    std::vector<double> projected;
};

#if AIOI_X86_DNA_BRANCH_ROWS_AVX
bool native_avx20_available();
// Keep the original source-state accumulation order in each output lane.
__attribute__((target("avx,no-fma")))
__m256d project_dna_branch(const double* transposed,const double* value) {
    auto sum=_mm256_setzero_pd();
    for(unsigned i=0;i<4;++i)
        sum=_mm256_add_pd(sum,_mm256_mul_pd(_mm256_loadu_pd(transposed+4*i),_mm256_set1_pd(value[i])));
    return sum;
}
__attribute__((target("avx,no-fma")))
void dna_branch_rows_avx(std::span<double> output,std::span<double> scales,
                         const std::array<std::span<const double>,2>& partials,
                         const std::array<std::span<double>,2>& child_scales,
                         const std::array<std::span<double>,2>& matrices,const std::array<bool,2>& tips,
                         std::span<const double> rates,std::span<const std::size_t> representatives,
                         unsigned stable,bool store,std::span<double> projected,
                         std::size_t first,std::size_t last) {
    const auto other=1-stable;
    std::array<std::array<double,16>,4> fixed_matrix,varying_matrix;
    for(unsigned cat=0;cat<4;++cat) if(rates[cat]!=0) {
        if(store) fixed_matrix[cat]=transpose_native<4>(matrices[stable].data()+cat*16);
        varying_matrix[cat]=transpose_native<4>(matrices[other].data()+cat*16);
    }
    for(std::size_t site=first;site<last;++site) {
        const auto rep=representatives[site];
        if(rep!=site && rep>=first) {
            std::copy_n(output.data()+rep*16,16,output.data()+site*16);
            std::copy_n(scales.data()+rep*4,4,scales.data()+site*4);
            continue;
        }
        for(unsigned cat=0;cat<4;++cat) {
            const auto k=site*4+cat;
            const auto* fixed=partials[stable].data()+(tips[stable]?site:k)*4;
            const auto* varying=partials[other].data()+(tips[other]?site:k)*4;
            auto* held=projected.data()+(store?k:(rep*4+cat))*4;
            const bool identity=rates[cat]==0;
            __m256d x;
            if(store) {
                x=identity?_mm256_loadu_pd(fixed):project_dna_branch(fixed_matrix[cat].data(),fixed);
                _mm256_storeu_pd(held,x);
            } else x=_mm256_loadu_pd(held);
            const auto y=identity?_mm256_loadu_pd(varying):project_dna_branch(varying_matrix[cat].data(),varying);
            const auto product=stable==0?_mm256_mul_pd(x,y):_mm256_mul_pd(y,x);
            auto* row=output.data()+k*4;
            _mm256_storeu_pd(row,product);
            double maximum=0.;
            for(unsigned state=0;state<4;++state) maximum=std::max(maximum,row[state]);
            scales[k]=child_scales[0][k]+child_scales[1][k];
            if(maximum>0) {
                _mm256_storeu_pd(row,_mm256_div_pd(product,_mm256_set1_pd(maximum)));
                scales[k]+=std::log(maximum);
            } else scales[k]=-std::numeric_limits<double>::infinity();
        }
    }
}
#endif

void dna_branch_rows(std::span<double> output,std::span<double> scales,
                     const std::array<std::span<const double>,2>& partials,
                     const std::array<std::span<double>,2>& child_scales,
                     const std::array<std::span<double>,2>& matrices,const std::array<bool,2>& tips,
                     std::span<const double> rates,std::span<const std::size_t> representatives,
                     unsigned stable,bool store,std::span<double> projected,
                     std::size_t first=0,std::size_t last=0) {
    if(!last) last=representatives.size();
#if AIOI_X86_DNA_BRANCH_ROWS_AVX
    if(last-first>=32 && native_avx20_available()) {
        dna_branch_rows_avx(output,scales,partials,child_scales,matrices,tips,rates,representatives,
                            stable,store,projected,first,last);
        return;
    }
#endif
    const auto other=1-stable;
    for(std::size_t site=first;site<last;++site) {
        const auto rep=representatives[site];
        if(rep!=site && rep>=first) {
            std::copy_n(output.data()+rep*16,16,output.data()+site*16);
            std::copy_n(scales.data()+rep*4,4,scales.data()+site*4);
            continue;
        }
        for(std::size_t cat=0;cat<4;++cat) {
            const auto k=site*4+cat;
            const auto fixed=partials[stable].data()+(tips[stable]?site:k)*4;
            const auto varying=partials[other].data()+(tips[other]?site:k)*4;
            auto held=projected.data()+(store?k:(rep*4+cat))*4;
            double maximum=0;
            for(std::size_t i=0;i<4;++i) {
                const auto index=cat*16+i*4;
                if(store) {
                    if(rates[cat]==0) held[i]=fixed[i];
                    else {
                        double x=0;
                        for(std::size_t v=0;v<4;++v) x+=matrices[stable][index+v]*fixed[v];
                        held[i]=x;
                    }
                }
                double y=0;
                if(rates[cat]==0) y=varying[i];
                else for(std::size_t v=0;v<4;++v) y+=matrices[other][index+v]*varying[v];
                const double value=stable==0?held[i]*y:y*held[i];
                output[k*4+i]=value;
                maximum=std::max(maximum,value);
            }
            scales[k]=child_scales[0][k]+child_scales[1][k];
            if(maximum>0) {
                for(std::size_t i=0;i<4;++i) output[k*4+i]/=maximum;
                scales[k]+=std::log(maximum);
            } else scales[k]=-std::numeric_limits<double>::infinity();
        }
    }
}
template<std::size_t N,bool arm_protein=false>
void native_inside_rows(double* out,double* scales,const double* a,const double* as,
                        const double* c,const double* cs,const double* am,const double* cm,
                        std::size_t sites,std::size_t cats,std::size_t cat,bool identity,const std::size_t* representatives,
                        bool a_tip,bool c_tip,std::size_t first=0) {
    native_inside_class_rows<N,arm_protein,false>(out,scales,a,as,c,cs,am,cm,sites,cats,cat,
                                                  identity,representatives,a_tip,c_tip,nullptr,first);
}
#if defined(AIOI_NATIVE_AVX20_ENABLED) && AIOI_NATIVE_AVX20_ENABLED
bool native_avx20_available() {
    static const bool available=[] {__builtin_cpu_init();return __builtin_cpu_supports("avx")!=0;}();
    return available;
}
#if AIOI_X86_LG_BRANCH_PROFILE_AVX
// Independent output states permit contiguous AVX lanes; each lane still
// accumulates the same 20 inputs in increasing state order.
template<bool observed>
__attribute__((target("avx")))
void lg_left_coefficients20(double* output,const double* outside,const double* left,const double* right) {
    const auto zero=_mm256_setzero_pd();
    __m256d sums[5]{zero,zero,zero,zero,zero};
    for(std::size_t input=0;input<20;++input) {
        const auto value=_mm256_set1_pd(outside[input]);
        const auto* basis=left+20*input;
        for(std::size_t lane=0;lane<5;++lane)
            sums[lane]=_mm256_add_pd(sums[lane],_mm256_mul_pd(value,_mm256_loadu_pd(basis+4*lane)));
    }
    for(std::size_t lane=0;lane<5;++lane) {
        auto inside=_mm256_loadu_pd(right+4*lane);
        if constexpr(observed) inside=_mm256_add_pd(inside,zero);
        _mm256_storeu_pd(output+4*lane,_mm256_mul_pd(sums[lane],inside));
    }
}
#endif
// AVX floating-point operations suffice; do not require AVX2 or fuse products.
template<bool Project>
__attribute__((target("avx")))
void native_inside_avx20_impl(double* out,double* scales,const double* a,const double* as,
                        const double* c,const double* cs,const double* am,const double* cm,
                        std::size_t sites,std::size_t cats,std::size_t cat,bool identity,
                        const std::size_t* representatives,bool a_tip,bool c_tip,std::size_t first,
                        unsigned stable=2,bool store=false,double* projected=nullptr) {
    if(identity) {
        native_inside_rows<20>(out,scales,a,as,c,cs,am,cm,sites,cats,cat,true,representatives,a_tip,c_tip,first);
        return;
    }
    std::array<double,400> at,ct;
    if(!Project || store || stable!=0) at=transpose_native<20>(am);
    if(!Project || store || stable!=1) ct=transpose_native<20>(cm);
    for(std::size_t site=first;site<sites;++site) {
        const auto k=site*cats+cat,offset=k*20;
        const auto representative=representatives?representatives[site]:site;
        if(representative!=site && representative>=first) {
            const auto source=representative*cats+cat;
            std::copy_n(out+source*20,20,out+offset);scales[k]=scales[source];continue;
        }
        const auto a_offset=(a_tip?site:k)*20,c_offset=(c_tip?site:k)*20;
        scales[k]=as[k]+cs[k];
        __m256d x[5],y[5];
        for(unsigned v=0;v<5;++v) {x[v]=_mm256_setzero_pd();y[v]=_mm256_setzero_pd();}
        for(std::size_t j=0;j<20;++j) {
            const auto aj=_mm256_set1_pd(a[a_offset+j]),cj=_mm256_set1_pd(c[c_offset+j]);
            for(unsigned v=0;v<5;++v) {
                if(!Project || store || stable!=0)
                    x[v]=_mm256_add_pd(x[v],_mm256_mul_pd(_mm256_loadu_pd(at.data()+j*20+v*4),aj));
                if(!Project || store || stable!=1)
                    y[v]=_mm256_add_pd(y[v],_mm256_mul_pd(_mm256_loadu_pd(ct.data()+j*20+v*4),cj));
            }
        }
        if constexpr(Project) {
            auto* row=projected+20*((store?site:representative)*cats+cat);
            auto& fixed=stable==0?x:y;
            for(unsigned v=0;v<5;++v) {
                if(store) _mm256_storeu_pd(row+4*v,fixed[v]);
                else fixed[v]=_mm256_loadu_pd(row+4*v);
            }
        }
        // A maximum in the second operand preserves the scalar selection
        // for equal values and unordered products.
        auto maxima=_mm256_setzero_pd();
        for(unsigned v=0;v<5;++v) {
            x[v]=_mm256_mul_pd(x[v],y[v]);
            maxima=_mm256_max_pd(x[v],maxima);
        }
        const auto half=_mm_max_pd(_mm256_castpd256_pd128(maxima),_mm256_extractf128_pd(maxima,1));
        const auto maximum=std::max(_mm_cvtsd_f64(half),_mm_cvtsd_f64(_mm_unpackhi_pd(half,half)));
        if(maximum>0) {
            const auto divisor=_mm256_set1_pd(maximum);
            for(unsigned v=0;v<5;++v) x[v]=_mm256_div_pd(x[v],divisor);
            scales[k]+=std::log(maximum);
        } else scales[k]=-std::numeric_limits<double>::infinity();
        for(unsigned v=0;v<5;++v) _mm256_storeu_pd(out+offset+v*4,x[v]);
    }
}
void native_inside_avx20(double* out,double* scales,const double* a,const double* as,
                        const double* c,const double* cs,const double* am,const double* cm,
                        std::size_t sites,std::size_t cats,std::size_t cat,bool identity,
                        const std::size_t* representatives,bool a_tip,bool c_tip,std::size_t first=0) {
    native_inside_avx20_impl<false>(out,scales,a,as,c,cs,am,cm,sites,cats,cat,
                                    identity,representatives,a_tip,c_tip,first);
}
void protein_branch_rows(std::span<double> output,std::span<double> scales,
                         const std::array<std::span<const double>,2>& partials,
                         const std::array<std::span<double>,2>& child_scales,
                         const std::array<std::span<double>,2>& matrices,const std::array<bool,2>& tips,
                         std::span<const double> rates,std::span<const std::size_t> representatives,
                         unsigned stable,bool store,std::span<double> projected,std::size_t first,std::size_t last) {
    for(std::size_t cat=0;cat<rates.size();++cat) {
        native_inside_avx20_impl<true>(output.data(),scales.data(),partials[0].data(),child_scales[0].data(),
            partials[1].data(),child_scales[1].data(),matrices[0].data()+cat*400,matrices[1].data()+cat*400,
            last,rates.size(),cat,rates[cat]==0,representatives.data(),tips[0],tips[1],first,
            stable,store,projected.data());
    }
}
#endif

// Queue only misses in the depth cache. The owner reserves all outputs and
// pins compact tips before dispatch. Each worker follows the dependencies in
// order for its own sites, including the final two basis projections.
struct OutsidePath {
    static constexpr std::size_t max_edges=63;
#if AIOI_X86_DNA_BRANCH_ROWS_AVX && __GNUC__ == 13
    static constexpr unsigned workers=8;
#else
    static constexpr unsigned workers=1;
#endif
    struct Step {
        double *out,*scales;
        const double *source,*source_scales,*matrix;
        const double *sibling,*sibling_scales;
        const std::size_t* representatives;
        bool tip;
    };
    Step steps[2*max_edges-1];
    std::size_t count=0;
    std::uint64_t pinned=0;

    std::array<double,4> log_weights{};
    void run_dna(std::size_t first,std::size_t last) const noexcept;

    using Row=std::array<double,20>;
    // One small direct-mapped table per slice and category. Only the input
    // projection repeats. The outside factor and scale are always site-local.
    struct Projections {
        std::size_t tags[64]{};
        Row rows[64];
    };

#if AIOI_X86_DNA_BRANCH_ROWS_AVX && __GNUC__ == 13
#define AIOI_LG_OUTSIDE_TARGET __attribute__((target("avx,no-fma")))
#else
#define AIOI_LG_OUTSIDE_TARGET
#endif
    template<bool sibling>
    AIOI_LG_OUTSIDE_TARGET static void project(Row& result,const double* matrix,const double* input) noexcept {
#if AIOI_X86_DNA_BRANCH_ROWS_AVX && __GNUC__ == 13
        __m256d sums[5]{};
        for(std::size_t i=0;i<20;++i) {
            const auto value=_mm256_set1_pd(input[i]);
            for(std::size_t lane=0;lane<5;++lane) {
                const auto row=_mm256_loadu_pd(matrix+20*i+4*lane);
                sums[lane]=_mm256_add_pd(sums[lane],_mm256_mul_pd(value,row));
            }
        }
        for(std::size_t lane=0;lane<5;++lane) _mm256_storeu_pd(result.data()+4*lane,sums[lane]);
#else
#ifdef __clang__
#pragma clang fp contract(off)
#endif
        // AppleClang rounds the first 16 sibling products separately. The
        // propagation and basis loops contract every multiply-add.
        constexpr std::size_t prefix=sibling?16:0;
        result.fill(0.);
        for(std::size_t i=0;i<prefix;++i) for(std::size_t j=0;j<20;++j)
            result[j]+=matrix[20*i+j]*input[i];
        for(std::size_t i=prefix;i<20;++i) for(std::size_t j=0;j<20;++j)
            result[j]=std::fma(matrix[20*i+j],input[i],result[j]);
#endif
    }

    template<bool sibling>
    AIOI_LG_OUTSIDE_TARGET static const Row& projection(Projections& cache,const double* matrix,
            const double* input,const std::size_t* representatives,std::size_t site) noexcept {
        const auto key=representatives?representatives[site]:site;
        const auto slot=key%std::size(cache.tags);
        if(cache.tags[slot]!=key+1) {
            project<sibling>(cache.rows[slot],matrix,input);
            cache.tags[slot]=key+1;
        }
        return cache.rows[slot];
    }

    template<bool sibling>
    AIOI_LG_OUTSIDE_TARGET static void advance(const Step& step,std::size_t first,std::size_t last) noexcept {
        std::array<std::array<double,400>,4> transposed;
        if constexpr(sibling)
            for(std::size_t cat=0;cat<4;++cat) transposed[cat]=transpose_native<20>(step.matrix+400*cat);
        Projections cache[4];
        for(std::size_t site=first;site<last;++site) {
            for(std::size_t cat=0;cat<4;++cat) {
                const auto* matrix=sibling?transposed[cat].data():step.matrix+400*cat;
                const auto k=4*site+cat;
                const auto* source=step.source+20*k;
                Row values;
                if constexpr(sibling) {
                    const auto* row=step.sibling+20*(step.tip?site:k);
                    const auto& product=projection<true>(cache[cat],matrix,row,step.representatives,site);
                    for(std::size_t i=0;i<20;++i) values[i]=source[i]*product[i];
                } else project<false>(values,matrix,source);
                const double maximum=*std::max_element(values.begin(),values.end());
                if(maximum!=0) for(auto& value:values) value/=maximum;
                std::copy_n(values.data(),20,step.out+20*k);
                const auto scale=maximum==0?-std::numeric_limits<double>::infinity():std::log(maximum);
                if constexpr(sibling) step.scales[k]=step.source_scales[k]+(step.sibling_scales[k]+scale);
                else step.scales[k]=step.source_scales[k]+scale;
            }
        }
    }

    struct {
        const double *outside,*outside_scales,*inside,*inside_scales;
        const std::size_t* representatives;
        bool tip;
        const double *left,*right;
        EdgeLikelihood* profile;
    } edge;

#if defined(__GNUC__) || defined(__clang__)
    __attribute__((noinline))
#endif
    AIOI_LG_OUTSIDE_TARGET void run(std::size_t first,std::size_t last) const noexcept {
        auto& profile=*edge.profile;
        for(std::size_t i=0;i<count;++i) {
            if(steps[i].sibling) advance<true>(steps[i],first,last);
            else advance<false>(steps[i],first,last);
        }
        Projections cache[4];
        for(std::size_t site=first;site<last;++site) {
            for(std::size_t cat=0;cat<4;++cat) {
                const auto k=4*site+cat,offset=20*k;
                const auto* inside=edge.inside+20*(edge.tip?site:k);
                const auto* outside=edge.outside+offset;
                std::copy_n(inside,20,profile.inside.data()+offset);
                std::copy_n(outside,20,profile.outside.data()+offset);
                profile.log_scales[k]=edge.outside_scales[k]+edge.inside_scales[k];
                const auto& b=projection<false>(cache[cat],edge.right,inside,edge.representatives,site);
                Row a;
                project<false>(a,edge.left,outside);
                for(std::size_t i=0;i<20;++i) profile.coefficients[offset+i]=a[i]*b[i];
            }
        }
    }
#undef AIOI_LG_OUTSIDE_TARGET
};

// One dispatch per branch path. All workers traverse the same dirty rows
// and each reads and writes only its own patterns. A repeated pattern owned
// by another worker is computed locally using the same child values.
class BranchRescoreWorkers {
public:
    static constexpr unsigned primary_workers=4; // Includes the calling thread.

    struct Row {
        std::span<double> output, scales;
        std::array<std::span<const double>,2> children;
        std::array<std::span<double>,2> child_scales, matrices;
        std::array<bool,2> tips;
        std::span<const std::size_t> representatives;
        std::span<double> projected;
        unsigned stable=2;
        bool store=false;
    };

    ~BranchRescoreWorkers() {
        {
            const std::lock_guard lock(mutex_);
            stopping_=true;
        }
        primary_ready_.notify_all();
        extra_ready_.notify_all();
    }

    // Workers inherit FP controls at creation and may predate this sweep.
    bool ordered_workers() const noexcept {return ordered_;}
    void prepare(unsigned workers) {
        if(threads_.size()+1<workers && !ordered_scale_group_environment()) ordered_=false;
        while(threads_.size()+1<workers) {
            const auto number=threads_.size()+1;
            const auto initial=generation_;
            threads_.emplace_back([this,number,initial] {work(number,initial);});
        }
    }

    // Each worker can integrate its root sites as soon as it finishes
    // the corresponding dirty rows. Only the caller sums across sites.
    struct Root {
        const Substitution& model;
        std::span<const double> weights;
        std::span<const double> mixtures{};
    };
    static constexpr std::size_t max_root_sites=2048;
    void dispatch(unsigned workers, unsigned states, std::span<const double> rates,
                  std::size_t sites, std::span<const Row> rows,
                  const OutsidePath* outside=nullptr, Root* root=nullptr) {
        {
            const std::lock_guard lock(mutex_);
            outside_=outside;
            root_=root;
            states_=states;
            rates_=rates;
            rows_=rows;
            sites_=sites;
            slices_=workers;
            workers=std::min(workers,static_cast<unsigned>(threads_.size()+1));
            active_=workers;
            pending_=workers-1;
            ++generation_;
        }
        primary_ready_.notify_all();
        // Branch optimization can leave eight workers resident. Topology
        // candidates use at most four, so keep the extra workers asleep.
        if(workers>primary_workers) extra_ready_.notify_all();
        run(0);
        std::unique_lock lock(mutex_);
        done_.wait(lock,[this] {return pending_==0;});
        outside_=nullptr;
        root_=nullptr;
        if(root) root->mixtures=std::span(mixtures_).first(sites);
    }

    void forget_rows() noexcept { rows_={}; }

    static constexpr std::size_t overflow_representative_sites=1024*1024/sizeof(std::size_t);
    std::span<std::size_t> prepare_overflow_representatives() {
        if(!overflow_representatives_)
            overflow_representatives_=std::make_unique_for_overwrite<std::size_t[]>(overflow_representative_sites);
        return {overflow_representatives_.get(),overflow_representative_sites};
    }

private:
    void integrate_root(std::size_t first,std::size_t last);
    void run(std::size_t number) {
        // Private rescue teams can be narrower than the logical partition.
        // Keep the original site ranges and representative reuse boundaries.
        for(;number<slices_;number+=active_) run_slice(number);
    }
    void run_slice(std::size_t number) {
        const auto first=number*sites_/slices_, last=(number+1)*sites_/slices_;
        if(outside_) {
            if(states_==4) outside_->run_dna(first,last);
            else outside_->run(first,last);
            return;
        }
        auto prune=states_==4?native_inside_rows<4>:native_inside_rows<20>;
#if AIOI_APPLE_ARM64_CLANG21_RELEASE && defined(AIOI_ORDERED_APPLE_TRANSITION)
        if(states_==20) prune=native_inside_rows<20,true>;
#endif
#if defined(AIOI_NATIVE_AVX20_ENABLED) && AIOI_NATIVE_AVX20_ENABLED
        if(states_==20 && native_avx20_available()) prune=native_inside_avx20;
#endif
        for(const auto& row:rows_) {
            if(row.stable<2) {
#if defined(AIOI_NATIVE_AVX20_ENABLED) && AIOI_NATIVE_AVX20_ENABLED
                if(states_==20) {
                    protein_branch_rows(row.output,row.scales,row.children,row.child_scales,row.matrices,row.tips,
                                        rates_,row.representatives,row.stable,row.store,row.projected,first,last);
                    continue;
                }
#endif
                dna_branch_rows(row.output,row.scales,row.children,row.child_scales,row.matrices,row.tips,
                                rates_,row.representatives,row.stable,row.store,row.projected,first,last);
                continue;
            }
            for(std::size_t cat=0;cat<rates_.size();++cat) {
                const auto matrix=cat*states_*states_;
                prune(row.output.data(),row.scales.data(),row.children[0].data(),row.child_scales[0].data(),
                      row.children[1].data(),row.child_scales[1].data(),row.matrices[0].data()+matrix,
                      row.matrices[1].data()+matrix,last,rates_.size(),cat,rates_[cat]==0,
                      row.representatives.data(),row.tips[0],row.tips[1],first);
            }
        }
        if(root_) integrate_root(first,last);
    }

    void work(std::size_t number,std::size_t seen) {
        auto& ready=number<primary_workers?primary_ready_:extra_ready_;
        std::unique_lock lock(mutex_);
        while(true) {
            ready.wait(lock,[&] {return stopping_ || (generation_!=seen && number<active_);});
            if(stopping_) return;
            seen=generation_;
            lock.unlock();
            run(number);
            lock.lock();
            if(--pending_==0) done_.notify_one();
        }
    }

    std::mutex mutex_;
    std::condition_variable primary_ready_,extra_ready_,done_;
    bool stopping_=false;
    unsigned active_=0, pending_=0, states_=0, slices_=0;
    std::size_t generation_=0,sites_=0;
    std::span<const double> rates_;
    const OutsidePath* outside_=nullptr;
    const Root* root_=nullptr;
    std::array<double,max_root_sites> mixtures_;
    bool ordered_=true;
    std::span<const Row> rows_;
    std::unique_ptr<std::size_t[]> overflow_representatives_;
    // Destroy and join the threads while their synchronization state is alive.
    std::vector<std::jthread> threads_;
};

template<bool compact>
void native_dna_edge_profile(EdgeLikelihood& profile,const double* inside,const double* outside,
                             const double* inside_scales,const double* outside_scales,
                             const double* left_basis,const double* right_basis,std::size_t sites,std::size_t first) {
    for(std::size_t site=first;site<sites;++site) for(std::size_t cat=0;cat<4;++cat) {
        const auto k=site*4+cat;
        const auto* x=outside+k*4;
        const auto* y=inside+(compact?site:k)*4;
        std::copy_n(x,4,profile.outside.data()+k*4);
        std::copy_n(y,4,profile.inside.data()+k*4);
        profile.log_scales[k]=outside_scales[k]+inside_scales[k];
        std::array<double,4> left{},right{};
        for(std::size_t i=0;i<4;++i) for(std::size_t component=0;component<4;++component) {
            left[component]+=x[i]*left_basis[i*4+component];
            right[component]+=y[i]*right_basis[i*4+component];
        }
        for(std::size_t component=0;component<4;++component)
            profile.coefficients[k*4+component]=left[component]*right[component];
    }
}

template<std::size_t N>
void native_sibling_rows(double* out,double* scales,const double* source,const double* ss,
                         const double* sibling,const double* bs,const double* matrix,
                         std::size_t sites,std::size_t cats,std::size_t cat,bool identity,bool sibling_tip) {
    std::array<double,N*N> mt{};if(!identity) mt=transpose_native<N>(matrix);
    for(std::size_t site=0;site<sites;++site) {
        const auto k=site*cats+cat,offset=k*N,sibling_offset=(sibling_tip?site:k)*N;
        if(identity) {
            for(std::size_t i=0;i<N;++i) out[offset+i]=source[offset+i]*sibling[sibling_offset+i];
        } else {
            std::array<double,N> sum{};
            for(std::size_t j=0;j<N;++j) for(std::size_t i=0;i<N;++i)
                sum[i]+=mt[j*N+i]*sibling[sibling_offset+j];
            for(std::size_t i=0;i<N;++i) out[offset+i]=source[offset+i]*sum[i];
        }
        const double maximum=*std::max_element(out+offset,out+offset+N);
        if(maximum!=0) for(std::size_t i=0;i<N;++i) out[offset+i]/=maximum;
        const double logscale=maximum==0?-std::numeric_limits<double>::infinity():std::log(maximum);
        scales[k]=ss[k];scales[k]+=bs[k]+logscale;
    }
}
// A representative is the first occurrence of its sibling input row.
template<bool apple_reduction=false>
void native_lg_sibling_repeat_rows(double* out,double* scales,const double* source,const double* ss,
                                   const double* sibling,const double* bs,const double* matrix,
                                   std::span<const std::size_t> representatives,
                                   std::size_t cat,bool sibling_tip) {
    constexpr std::size_t states=20,cats=4;
    const auto mt=transpose_native<states>(matrix);
    for(std::size_t site=0;site<representatives.size();++site) {
        if(representatives[site]!=site) continue;
        const auto k=site*cats+cat,sibling_offset=(sibling_tip?site:k)*states;
        std::array<double,states> sum{};
        if constexpr(apple_reduction) {
#ifdef __clang__
#pragma clang fp contract(off)
#endif
            // Match the ordered AppleClang LG reduction.
            for(std::size_t j=0;j<16;++j) for(std::size_t i=0;i<states;++i)
                sum[i]+=mt[j*states+i]*sibling[sibling_offset+j];
            for(std::size_t j=16;j<states;++j) for(std::size_t i=0;i<states;++i)
                sum[i]=std::fma(mt[j*states+i],sibling[sibling_offset+j],sum[i]);
        } else {
            for(std::size_t j=0;j<states;++j) for(std::size_t i=0;i<states;++i)
                sum[i]+=mt[j*states+i]*sibling[sibling_offset+j];
        }
        std::copy(sum.begin(),sum.end(),out+k*states);
    }
    // Consume projections before the first occurrence is overwritten.
    for(std::size_t site=representatives.size();site-- > 0;) {
        const auto k=site*cats+cat,offset=k*states;
        const auto projected=(representatives[site]*cats+cat)*states;
        for(std::size_t i=0;i<states;++i) out[offset+i]=source[offset+i]*out[projected+i];
        const double maximum=*std::max_element(out+offset,out+offset+states);
        if(maximum!=0) for(std::size_t i=0;i<states;++i) out[offset+i]/=maximum;
        const double logscale=maximum==0?-std::numeric_limits<double>::infinity():std::log(maximum);
        scales[k]=ss[k];scales[k]+=bs[k]+logscale;
    }
}
template<std::size_t N>
void native_propagated_rows(double* out,double* scales,const double* source,const double* ss,
                            const double* matrix,std::size_t sites,std::size_t cats,
                            std::size_t cat,bool identity) {
    for(std::size_t site=0;site<sites;++site) {
        const auto k=site*cats+cat,offset=k*N;
        std::array<double,N> sum{};
        if(identity) std::copy_n(source+offset,N,sum.data());
        else for(std::size_t i=0;i<N;++i) for(std::size_t j=0;j<N;++j)
            sum[j]+=source[offset+i]*matrix[i*N+j];
        const double maximum=*std::max_element(sum.begin(),sum.end());
        if(maximum!=0) for(double& value:sum) value/=maximum;
        std::copy_n(sum.data(),N,out+offset);
        scales[k]=ss[k];scales[k]+=maximum==0?-std::numeric_limits<double>::infinity():std::log(maximum);
    }
}

// Four positive categories. Follow the same site slice through every
// cache miss, both basis projections and the category normalization.
void OutsidePath::run_dna(std::size_t first,std::size_t last) const noexcept {
    const auto sites=last-first;
    for(std::size_t i=0;i<count;++i) {
        const auto& step=steps[i];
        for(std::size_t cat=0;cat<4;++cat) {
            const auto* matrix=step.matrix+16*cat;
            if(step.sibling) {
                native_sibling_rows<4>(step.out+16*first,step.scales+4*first,
                    step.source+16*first,step.source_scales+4*first,
                    step.sibling+(step.tip?4:16)*first,step.sibling_scales+4*first,
                    matrix,sites,4,cat,false,step.tip);
            } else {
                native_propagated_rows<4>(step.out+16*first,step.scales+4*first,
                    step.source+16*first,step.source_scales+4*first,matrix,sites,4,cat,false);
            }
        }
    }
    auto& profile=*edge.profile;
    const auto assemble=edge.tip?native_dna_edge_profile<true>:native_dna_edge_profile<false>;
    assemble(profile,edge.inside,edge.outside,edge.inside_scales,edge.outside_scales,
             edge.left,edge.right,last,first);
    for(std::size_t site=first;site<last;++site) {
        double center=-std::numeric_limits<double>::infinity();
        std::array<double,4> terms;
        for(std::size_t cat=0;cat<4;++cat) {
            terms[cat]=log_weights[cat]+profile.log_scales[4*site+cat];
            center=std::max(center,terms[cat]);
        }
        profile.mixture_centers[site]=center;
        for(std::size_t cat=0;cat<4;++cat)
            profile.category_scales[4*site+cat]=std::isfinite(center)?std::exp(terms[cat]-center):0.;
    }
}

void checked(int code, const char* operation) {
    if (code < 0) throw Error(code==BEAGLE_ERROR_OUT_OF_MEMORY?ExitCode::resource:ExitCode::numerical,std::string("BEAGLE ")+operation+" failed: "+std::to_string(code));
}
double gamma_cdf(double a, double x) {
    if (x<=0) return 0;
    constexpr double eps=2e-15, tiny=1e-300;
    const double factor=std::exp(a*std::log(x)-x-std::lgamma(a));
    if (x<a+1) {
        double term=1/a, sum=term;
        for (int k=1;k<10000;++k) {
            term*=x/(a+k); sum+=term;
            if (std::abs(term)<eps*sum) return sum*factor;
        }
    } else {
        double b=x+1-a,c=1/tiny,d=1/b,h=d;
        for (int k=1;k<10000;++k) {
            const double an=-static_cast<double>(k)*(k-a); b+=2;
            d=an*d+b; if(std::abs(d)<tiny) d=tiny;
            c=b+an/c; if(std::abs(c)<tiny) c=tiny;
            d=1/d; const double delta=d*c; h*=delta;
            if(std::abs(delta-1)<eps) return 1-factor*h;
        }
    }
    throw Error(ExitCode::numerical,"Gamma CDF did not converge");
}
double gamma_quantile(double a,double p) {
    double upper=std::max(1.0,a);while(gamma_cdf(a,upper)<p) upper*=2;
    // Quantiles for small shape can be far below 1e-100. Linear bisection
    // cannot resolve them reliably; bracket in log x instead.
    double lo=std::log(std::numeric_limits<double>::denorm_min()),hi=std::log(upper);
    for(int k=0;k<100;++k) {
        const double mid=(lo+hi)/2;
        const bool below=gamma_cdf(a,std::exp(mid))<p;
        // Once the rounded midpoint leaves its selected bound unchanged,
        // all remaining iterations would evaluate that same point.
        auto& bound=below?lo:hi;
        if(mid==bound) break;
        bound=mid;
    }
    return std::exp((lo+hi)/2);
}
void eigensystem(Substitution& s) {
    const auto n=s.states;
    std::vector<double> a(n*n); s.eigenvectors.assign(n*n,0);
    for(std::size_t i=0;i<n;++i) {
        s.eigenvectors[i*n+i]=1;
        for(std::size_t j=0;j<n;++j) a[i*n+j]=std::sqrt(s.frequencies[i]/s.frequencies[j])*s.q[i*n+j];
    }
    auto rotate=[&](size_t p,size_t r) {
        const double angle=.5*std::atan2(2*a[p*n+r],a[r*n+r]-a[p*n+p]);
        const double c=std::cos(angle),t=std::sin(angle);
        const double ap=a[p*n+p],ar=a[r*n+r],apr=a[p*n+r];
        a[p*n+p]=c*c*ap-2*c*t*apr+t*t*ar;
        a[r*n+r]=t*t*ap+2*c*t*apr+c*c*ar;
        a[p*n+r]=a[r*n+p]=0;
        for(std::size_t k=0;k<n;++k) {
            if(k!=p&&k!=r) {
                const double akp=a[k*n+p],akr=a[k*n+r];
                a[k*n+p]=a[p*n+k]=c*akp-t*akr;
                a[k*n+r]=a[r*n+k]=t*akp+c*akr;
            }
            const double vkp=s.eigenvectors[k*n+p],vkr=s.eigenvectors[k*n+r];
            s.eigenvectors[k*n+p]=c*vkp-t*vkr;
            s.eigenvectors[k*n+r]=t*vkp+c*vkr;
        }
    };
    bool converged=false;
    if(n>20) {
        // Cyclic Jacobi avoids a full 61x61 pivot search for every rotation.
        for(unsigned sweep=0;sweep<100;++sweep) {
            bool changed=false;
            for(size_t p=0;p<n;++p) for(size_t r=p+1;r<n;++r) {
                if(std::abs(a[p*n+r])<1e-14) continue;
                changed=true;rotate(p,r);
            }
            if(!changed) {converged=true;break;}
        }
    } else {
        for(std::size_t sweep=0;sweep<100*n*n;++sweep) {
            std::size_t p=0,r=1; double largest=0;
            for(std::size_t i=0;i<n;++i) for(std::size_t j=i+1;j<n;++j)
                if(std::abs(a[i*n+j])>largest) {largest=std::abs(a[i*n+j]);p=i;r=j;}
            if(largest<1e-14) {converged=true;break;}
            rotate(p,r);
        }
    }
    if(!converged) throw Error(ExitCode::numerical,"Substitution eigensystem did not converge");
    s.eigenvalues.resize(n);
    for(std::size_t i=0;i<n;++i) {
        const double eigenvalue=a[i*n+i];
        if(eigenvalue>1e-12) throw Error(ExitCode::numerical,"Positive generator eigenvalue");
        s.eigenvalues[i]=std::abs(eigenvalue)<1e-14?0:eigenvalue;
    }
}
double logadd(double a,double b) {
    if(a==-std::numeric_limits<double>::infinity()) return b;
    if(b==-std::numeric_limits<double>::infinity()) return a;
    const double m=std::max(a,b); return m+std::log(std::exp(a-m)+std::exp(b-m));
}

constexpr double short_transition_distance=1e-8;

std::vector<double> short_time_transition(const std::vector<double>& q, std::size_t n,
                                          double length, double rate) {
    // e^(Qt) = e^(-rate*t) sum_k [t(Q + rate I)]^k/k!.
    // The summands are nonnegative, including indirect paths between states.
    auto jump=q;
    for(std::size_t i=0;i<n;++i) jump[i*n+i]+=rate;
    for(auto& entry:jump) entry*=length;
    std::vector<double> result(n*n,0),next(n*n);
    for(std::size_t i=0;i<n;++i) result[i*n+i]=std::exp(-rate*length);
    auto term=result;
    auto multiply=[&](const std::vector<double>& left,std::vector<double>& product,std::size_t order) {
        for(std::size_t i=0;i<n;++i) for(std::size_t j=0;j<n;++j) {
            double entry=0;
            for(std::size_t k=0;k<n;++k) entry+=left[i*n+k]*jump[k*n+j];
            product[i*n+j]=entry/static_cast<double>(order);
        }
    };
    std::vector<double> bound(n*n);
    for(std::size_t order=1;order<=n+16;++order) {
        if(order==1) {
            // The initial term is a scalar times the identity.
            const double diagonal=term.front();
            std::transform(jump.begin(),jump.end(),next.begin(),
                           [diagonal](double entry) {return diagonal*entry+0.0;});
        } else multiply(term,next,order);
        bool unchanged=true;
        for(std::size_t i=0;i<result.size();++i) {
            const auto sum=result[i]+next[i];
            unchanged&=sum==result[i];
            result[i]=sum;
        }
        if(unchanged) {
            // If S*jump/(k+1) <= S/2 entrywise, every future term
            // contracts against the same envelope, even for tiny entries.
            multiply(result,bound,order+1);
            bool contracting=true;
            for(std::size_t i=0;i<result.size();++i) contracting&=bound[i]<=.5*result[i];
            if(contracting) return result;
        }
        term.swap(next);
    }
    throw Error(ExitCode::numerical,"Short-time substitution series did not converge");
}
}
std::vector<NodeId> postorder(const Tree& tree) {
    std::vector<NodeId> order;
    // Keep child order and vector growth: capacity participates in backend
    // memory accounting. A direct recursive call avoids type erasure per node.
    auto visit=[&](auto&& self,NodeId id)->void {for(auto c:tree.nodes.at(id).children) self(self,c);order.push_back(id);};
    visit(visit,tree.root);return order;
}
std::string canonical_newick(const Tree& tree,bool lengths) {
    auto visit=[&](auto&& self,NodeId id)->std::string {
        const auto& node=tree.nodes.at(id); std::string result;
        if(node.leaf()) {
            result="'"; for(char c:node.label) {result+=c;if(c=='\'') result+='\'';} result+="'";
        } else if(node.children.size()==2) {
            auto left=self(self,node.children[0]),right=self(self,node.children[1]);
            if(right<left) std::swap(left,right);
            if(!lengths && left.size()<=result.max_size()-3 && right.size()<=result.max_size()-3-left.size())
                result.reserve(left.size()+right.size()+3);
            result="(";result+=left;result+=",";result+=right;result+=")";
        } else {
            std::vector<std::string> children; for(auto c:node.children) children.push_back(self(self,c));
            std::sort(children.begin(),children.end()); result="(";
            for(std::size_t k=0;k<children.size();++k) {if(k) result+=",";result+=children[k];} result+=")";
        }
        if(lengths&&id!=tree.root) {std::ostringstream out;out<<std::setprecision(17)<<node.length.value_or(.1);result+=":"+out.str();}
        return result;
    };
    return visit(visit,tree.root)+";";
}
namespace {
std::vector<double> gamma_category_rates(std::size_t categories,double shape) {
    if(!(shape>0&&std::isfinite(shape))) invalid("Gamma shape must be finite and positive");
    if(shape<.01||shape>100) unsupported("Baseline gamma shape range is [0.01,100]");
    std::vector<double> rates;
    rates.reserve(categories);
    double previous=0;
    for(std::size_t i=1;i<=categories;++i) {
        const double current=i==categories?1:gamma_cdf(shape+1,gamma_quantile(shape,static_cast<double>(i)/static_cast<double>(categories)));
        rates.push_back(static_cast<double>(categories)*(current-previous));
        previous=current;
    }
    return rates;
}

void set_free_rate_categories(Substitution& model,const SubstitutionParameters& parameters) {
    const auto& rates=parameters.free_rate_rates;
    const auto& weights=parameters.free_rate_weights;
    std::vector<std::pair<double,double>> categories;
    categories.reserve(rates.size());
    for(std::size_t i=0;i<rates.size();++i) {
        if(!std::isfinite(rates[i])||rates[i]<0) invalid("FreeRate rates must be finite and nonnegative");
        if(!std::isfinite(weights[i])||weights[i]<=0) invalid("FreeRate weights must be finite and positive");
        categories.emplace_back(rates[i],weights[i]);
    }
    std::sort(categories.begin(),categories.end());
    const double max_rate=categories.back().first;
    const double max_weight=*std::max_element(weights.begin(),weights.end());
    if(max_rate==0) invalid("FreeRate weighted mean rate must be positive");
    long double weight_sum=0,weighted_rate=0;
    for(const auto& [rate,weight]:categories) {
        const long double scaled_weight=static_cast<long double>(weight)/max_weight;
        weight_sum+=scaled_weight;
        weighted_rate+=scaled_weight*(static_cast<long double>(rate)/max_rate);
    }
    const long double mean=weighted_rate/weight_sum;
    if(!(mean>0)) invalid("FreeRate weighted mean rate is below the supported numeric range");
    model.rates.clear();
    model.weights.clear();
    for(const auto& [rate,weight]:categories) {
        const double normalized_rate=static_cast<double>((static_cast<long double>(rate)/max_rate)/mean);
        const double normalized_weight=static_cast<double>((static_cast<long double>(weight)/max_weight)/weight_sum);
        if(!std::isfinite(normalized_rate)||normalized_weight==0||(rate>0&&normalized_rate==0))
            invalid("FreeRate mixture is outside the supported numeric range");
        model.rates.push_back(normalized_rate);
        model.weights.push_back(normalized_weight);
    }
}
}

void initialize_free_rate(const Model& model,SubstitutionParameters& parameters) {
    if(model.asrv!="free-rate") return;
    if(model.categories<1) invalid("FreeRate needs at least one category");
    const auto categories=static_cast<std::size_t>(model.categories);
    if(parameters.free_rate_rates.empty()&&parameters.free_rate_weights.empty()) {
        parameters.free_rate_rates=gamma_category_rates(categories,1.);
        parameters.free_rate_weights.assign(categories,1./static_cast<double>(categories));
    }
    if(parameters.free_rate_rates.size()!=categories||parameters.free_rate_weights.size()!=categories)
        invalid("FreeRate requires one rate and weight per category");
}

namespace {
void set_site_categories(Substitution& s,const Model& model,const SubstitutionParameters& p) {
    s.free_rate=false;
    s.rates={1};s.weights={1};
    if(model.asrv=="gamma") {
        const auto k=static_cast<std::size_t>(model.categories);
        s.rates=gamma_category_rates(k,p.gamma_shape);
        s.weights.assign(k,1.0/static_cast<double>(k));
    } else if(model.asrv=="free-rate") {
        s.free_rate=true;
        if(p.free_rate_rates.empty()&&p.free_rate_weights.empty()) {
            auto defaults=p;
            initialize_free_rate(model,defaults);
            set_free_rate_categories(s,defaults);
        } else {
            if(model.categories<1||p.free_rate_rates.size()!=static_cast<std::size_t>(model.categories)
               ||p.free_rate_weights.size()!=p.free_rate_rates.size())
                invalid("FreeRate requires one rate and weight per category");
            set_free_rate_categories(s,p);
        }
    } else if(model.asrv!="constant") unsupported("Undefined ASRV likelihood: "+model.asrv);
    if(model.invariant) {
        if(!(p.invariant_fraction>=0&&p.invariant_fraction<1)) invalid("Invariant fraction must be in [0,1)");
        for(double& r:s.rates) r/=1-p.invariant_fraction;
        for(double& w:s.weights) w*=1-p.invariant_fraction;
        s.rates.insert(s.rates.begin(),0);s.weights.insert(s.weights.begin(),p.invariant_fraction);
        if(model.asrv=="free-rate"&&(!std::isfinite(s.rates.back())||
           std::any_of(s.weights.begin()+1,s.weights.end(),[](double weight){return weight==0;})))
            invalid("FreeRate +I mixture is outside the supported numeric range");
    }
}
}

Substitution make_substitution(const Model& model,Datatype datatype,const SubstitutionParameters& p) {
    if(datatype==Datatype::aa&&!model.frequencies.empty()) unsupported("AA +F/+FO frequency modifiers are not implemented");
    Substitution s;
    if(datatype==Datatype::codon) detail::build_codon_generator(s,model,p);
    else if(datatype==Datatype::aa) {
        if(model.base!="LG"&&model.base!="WAG") unsupported("AA likelihood implements LG and WAG only");
        const auto& f=model.base=="LG"?detail::lg_frequencies:detail::wag_frequencies;
        const auto& r=model.base=="LG"?detail::lg_exchangeabilities:detail::wag_exchangeabilities;
        s.states=20;s.frequencies.assign(f.begin(),f.end());s.empirical_exchangeabilities.assign(r.begin(),r.end());
        s.q.assign(400,0);std::size_t pair=0;
        for(std::size_t i=0;i<20;++i) for(std::size_t j=i+1;j<20;++j) {
            s.q[i*20+j]=r[pair]*s.frequencies[j];s.q[j*20+i]=r[pair++]*s.frequencies[i];
        }
    } else {
    if(p.frequencies.size()!=4||p.exchangeabilities.size()!=6) invalid("DNA parameters need four frequencies and six exchangeabilities");
    s.frequencies=model.base=="JC"?std::vector<double>(4,.25):p.frequencies;
    double sum=0;for(double f:s.frequencies) {if(!(f>0&&std::isfinite(f))) invalid("State frequencies must be finite and positive");sum+=f;}
    if(std::abs(sum-1)>1e-10) invalid("State frequencies must sum to one");
    if(!(p.kappa>0&&std::isfinite(p.kappa))) invalid("Kappa must be finite and positive");
    int exchangeability_shift=0;
    if(model.base=="GTR") {
        for(double r:p.exchangeabilities)
            if(!(r>0&&std::isfinite(r))) invalid("Exchangeabilities must be finite and positive");
        const double largest=*std::max_element(p.exchangeabilities.begin(),p.exchangeabilities.end());
        if(largest<=16*std::numeric_limits<double>::min()) {
            // A common scale cancels in unit-mean normalization. Lift tiny
            // rates before multiplying by frequencies to retain their ratios.
            exchangeability_shift=-std::ilogb(largest);
        } else if(largest>std::numeric_limits<double>::max()/2) {
            // Frequencies may sum slightly above one within input tolerance.
            // Leave headroom for the row sums before normalization.
            exchangeability_shift=-1;
        }
    }
    s.q.assign(16,0);std::size_t pair=0;
    for(std::size_t i=0;i<4;++i) for(std::size_t j=i+1;j<4;++j) {
        double r=1;
        if(model.base=="HKY") r=((i==0&&j==2)||(i==1&&j==3))?p.kappa:1;
        else if(model.base=="GTR") {
            r=p.exchangeabilities[pair];
            if(exchangeability_shift) r=std::scalbn(r,exchangeability_shift);
        }
        else if(model.base!="JC") unsupported("Undefined DNA substitution model: "+model.base);
        ++pair;
        s.q[i*4+j]=r*s.frequencies[j];s.q[j*4+i]=r*s.frequencies[i];
    }
    }
    double mean=0;
    const auto n=s.states;
    for(std::size_t i=0;i<n;++i) {for(std::size_t j=0;j<n;++j) if(i!=j) s.q[i*n+i]-=s.q[i*n+j];mean-=s.frequencies[i]*s.q[i*n+i];}
    if(!(mean>0 && std::isfinite(mean))) invalid("Mean substitution rate is outside numeric range");
    for(double& x:s.q) x/=mean;
    set_site_categories(s,model,p);
    if(datatype==Datatype::aa) {
        // The supported empirical LG/WAG Q and frequencies are fixed. ASRV
        // changes rates/weights, never this decomposition. Keep just the two
        // immutable bases; every returned Substitution still owns its vectors.
        struct Basis {std::vector<double> values,vectors;};
        auto build=[&] {eigensystem(s);return Basis{std::move(s.eigenvalues),std::move(s.eigenvectors)};};
        const auto& basis=[&]() -> const Basis& {
            if(model.base=="LG") {static const Basis lg=build();return lg;}
            static const Basis wag=build();return wag;
        }();
        s.eigenvalues=basis.values;s.eigenvectors=basis.vectors;
    } else eigensystem(s);
    return s;
}
namespace {
#if AIOI_ORDERED_R4 && AIOI_X86_LG_BRANCH_PROFILE_AVX
// Share each column across four rows without reordering any dot product.
__attribute__((target("avx512f")))
static void lg_quads(double* out, const double* in, const double* columns, std::size_t count) {
    using Eight = double __attribute__((vector_size(64)));
    using Four = double __attribute__((vector_size(32)));
    // Exactly 20 destinations per row, including at the end of a buffer.
    for (std::size_t i = 0; i < count; i += 4) {
        Eight x[4]{}, y[4]{};
        Four z[4]{};
        for (unsigned k = 0; k < 20; ++k) {
            Eight a, b;
            Four c;
            std::memcpy(&a, columns + 20*k, sizeof(a));
            std::memcpy(&b, columns + 20*k + 8, sizeof(b));
            std::memcpy(&c, columns + 20*k + 16, sizeof(c));
#pragma GCC unroll 4
            for (unsigned j = 0; j < 4; ++j) {
                const auto weight = in[20*(i+j) + k];
                x[j] += a*weight;
                y[j] += b*weight;
                z[j] += c*weight;
            }
        }
        for (unsigned j = 0; j < 4; ++j) {
            auto* target = out + 20*(i+j);
            std::memcpy(target, &x[j], sizeof(Eight));
            std::memcpy(target + 8, &y[j], sizeof(Eight));
            std::memcpy(target + 16, &z[j], sizeof(Four));
        }
    }
}
#endif

#if AIOI_ARM_NATIVE_BRANCH_SLICES || AIOI_APPLE_ARM64_CLANG21_RELEASE
template<std::size_t Categories>
static void lg_pairs(double* output, const double* source, const double* columns,
                     std::size_t count, std::size_t category) {
    constexpr unsigned rounded = ordered_arm_protein ? 16 : 0;
    for (std::size_t row = 0; row < count; row += 2) {
        const auto* a = source + 20 * (Categories * row + category);
        const auto* b = row + 1 < count ? a + 20 * Categories : a;
        float64x2_t x[10]{}, y[10]{};
#if AIOI_APPLE_ARM64_CLANG21_RELEASE
        for (unsigned j = 0; j < rounded; ++j) {
#pragma clang fp contract(off)
#pragma GCC unroll 10
            for (unsigned i = 0; i < 10; ++i) {
                const auto col = vld1q_f64(columns + 20 * j + 2 * i);
                x[i] = vaddq_f64(x[i], vmulq_n_f64(col, a[j]));
                y[i] = vaddq_f64(y[i], vmulq_n_f64(col, b[j]));
            }
        }
#endif
#if AIOI_APPLE_ARM64_CLANG21_RELEASE
#pragma clang loop unroll(disable)
#endif
        for (unsigned j = rounded; j < 20; ++j) {
#pragma GCC unroll 10
            for (unsigned i = 0; i < 10; ++i) {
                const auto col = vld1q_f64(columns + 20 * j + 2 * i);
                x[i] = vfmaq_n_f64(x[i], col, a[j]);
                y[i] = vfmaq_n_f64(y[i], col, b[j]);
            }
        }
#pragma GCC unroll 10
        for (unsigned i = 0; i < 10; ++i) {
            vst1q_f64(output + row * 20 + 2 * i, x[i]);
            if (row + 1 < count) vst1q_f64(output + (row + 1) * 20 + 2 * i, y[i]);
        }
    }
}
#endif

void fill_protein_transition(const Substitution& model,double length,std::span<const double> factors,
                             std::span<const double> columns,std::span<double> out) {
    constexpr std::size_t states=20;
    // For small spectral arguments, avoid recovering rare transitions by
    // cancellation of order-one terms. Take I + tQ directly from the model
    // and transform only exp(x) - 1 - x. Beyond unit spectral radius use the
    // direct decays to avoid cancellation against a growing linear term.
    const double fastest=-*std::min_element(model.eigenvalues.begin(),model.eigenvalues.end());
    const bool centered=fastest*length<=1.;
    std::array<double,states> decay;
    for(std::size_t k=0;k<states;++k) {
        const double x=model.eigenvalues[k]*length;
        decay[k]=centered ? std::expm1(x)-x : std::exp(x);
    }
    std::array<double,states*states> weights;
    for(std::size_t i=0;i<states;++i)
        for(std::size_t k=0;k<states;++k)
            weights[i*states+k]=model.eigenvectors[i*states+k]*decay[k];

    // Use the fit sweep's ordered projection for public, cached and fit
    // matrices alike. Round the first product before reducing in k order.
#if AIOI_ORDERED_R4 && AIOI_APPLE_ARM64_CLANG21_RELEASE
    lg_pairs<1>(out.data(),weights.data(),columns.data(),states,0);
#else
#if AIOI_ORDERED_R4 && AIOI_X86_LG_BRANCH_PROFILE_AVX
    if(native_avx20_available() && __builtin_cpu_supports("avx512f"))
        lg_quads(out.data(),weights.data(),columns.data(),states);
    else
#endif
    {
        // Four destinations share each weighted source state. Keep the
        // contracted Apple tail even without the ordered fit dispatcher.
        constexpr std::size_t rounded=ordered_arm_protein?16:states;
        for(std::size_t i=0;i<states;++i) for(std::size_t j=0;j<states;j+=4) {
            std::array<double,4> sums{};
            {
#ifdef __clang__
#pragma clang fp contract(off)
#endif
                for(std::size_t k=0;k<rounded;++k)
                    for(std::size_t lane=0;lane<4;++lane)
                        sums[lane]+=weights[i*states+k]*columns[k*states+j+lane];
            }
            for(std::size_t k=rounded;k<states;++k)
                for(std::size_t lane=0;lane<4;++lane)
                    sums[lane]=std::fma(weights[i*states+k],columns[k*states+j+lane],sums[lane]);
            std::copy_n(sums.data(),4,out.data()+i*states+j);
        }
    }
#endif
    if(factors.empty()) {
        for(std::size_t i=0;i<states;++i) for(std::size_t j=0;j<states;++j)
            out[i*states+j]*=std::sqrt(model.frequencies[j]/model.frequencies[i]);
    } else {
        for(std::size_t i=0;i<400;++i) out[i]*=factors[i];
    }
    if(centered) {
        for(std::size_t i=0;i<400;++i) out[i]+=length*model.q[i];
        for(std::size_t i=0;i<400;i+=21) out[i]+=1.;
    }
    for(double& value:out) {
        if(value < -1e-12) throw Error(ExitCode::numerical,"Negative transition probability");
        value=std::max(0.,value);
    }
}

std::vector<double> transition_matrix(const Substitution& model,double length,std::span<const double> factors={}) {
    const auto states=model.states;
    const auto& frequencies=model.frequencies;
    const auto& q=model.q;
    const auto& eigenvalues=model.eigenvalues;
    const auto& eigenvectors=model.eigenvectors;
    if(!(length>=0&&std::isfinite(length))) invalid("Substitution branch length must be nonnegative and finite");
    if(length>0&&length<=short_transition_distance) {
        double rate=0;
        for(std::size_t i=0;i<states;++i) rate=std::max(rate,-q[i*states+i]);
        if(rate*length<=1e-6) return short_time_transition(q,states,length,rate);
    }
    std::vector<double> result(states*states,0);
    if(length==0) {for(std::size_t i=0;i<states;++i) result[i*states+i]=1;return result;}
    if(states==20) {
        const auto columns=transpose_native<20>(eigenvectors.data());
        fill_protein_transition(model,length,factors,columns,result);
        return result;
    }
    std::array<double,4> small_decay;std::vector<double> large_decay;
    double* decay=small_decay.data();
    if(states>small_decay.size()) {large_decay.resize(states);decay=large_decay.data();}
    for(std::size_t k=0;k<states;++k) decay[k]=std::exp(eigenvalues[k]*length);
    for(std::size_t i=0;i<states;++i) for(std::size_t j=0;j<states;++j) {
        double value=0;
        for(std::size_t k=0;k<states;++k) {
#if defined(__aarch64__) && defined(__GNUC__) && !defined(__clang__) && __GNUC__ >= 13
            // Keep the scalar accumulation used before transition decays were cached.
            value=__builtin_assoc_barrier(value)+eigenvectors[i*states+k]*decay[k]*eigenvectors[j*states+k];
#else
            value+=eigenvectors[i*states+k]*decay[k]*eigenvectors[j*states+k];
#endif
        }
        value*=factors.empty()?std::sqrt(frequencies[j]/frequencies[i]):factors[i*states+j];
        if(value < -1e-12) throw Error(ExitCode::numerical,"Negative transition probability");
        result[i*states+j]=std::max(0.0,value);
    }
    return result;
}

// A model-owned copy of the transposed eigenvectors lets four destination
// states share the same weighted source row throughout a fixed-basis fit.
void fill_cached_transition(const Substitution& model,double length,std::span<const double> factors,
                            std::span<const double> columns,std::span<double> out) {
    if(columns.empty() || !(length>short_transition_distance && std::isfinite(length))) {
        const auto matrix=transition_matrix(model,length,factors);
        std::copy(matrix.begin(),matrix.end(),out.begin());
        return;
    }
    fill_protein_transition(model,length,factors,columns,out);
}
}
std::vector<double> Substitution::transition(double length) const {
    return transition_matrix(*this,length);
}
Patterns compress_patterns(const Alignment& alignment) {
    Patterns p;std::vector<const std::vector<std::uint64_t>*> sequences;
    p.taxa.reserve(alignment.masks.size());sequences.reserve(alignment.masks.size());
    for(const auto& [label,masks]:alignment.masks) {p.taxa.push_back(label);sequences.push_back(&masks);}
    // Store indices instead of duplicating every full mask column in the
    // search tree. The comparator refers to the vector object, so growing its
    // row storage cannot invalidate the index; existing rows stay immutable.
    struct PatternLess {
        using is_transparent=void;
        const std::vector<std::vector<std::uint64_t>>* masks;
        bool operator()(std::size_t a,std::size_t b) const {return (*masks)[a]<(*masks)[b];}
        bool operator()(std::size_t a,const std::vector<std::uint64_t>& b) const {return (*masks)[a]<b;}
        bool operator()(const std::vector<std::uint64_t>& a,std::size_t b) const {return a<(*masks)[b];}
    };
    std::set<std::size_t,PatternLess> index(PatternLess{&p.masks});
    std::vector<std::uint64_t> pattern(sequences.size());
    for(std::size_t site=0;site<alignment.sites;++site) {
        for(std::size_t taxon=0;taxon<sequences.size();++taxon) pattern[taxon]=sequences[taxon]->at(site);
        // Retain first-occurrence ordering and the existing lexicographic
        // lookup, without a second owned copy of each unique column.
        auto it=index.lower_bound(pattern);
        if(it==index.end()||p.masks[*it]!=pattern) {
            const auto id=p.masks.size();p.masks.push_back(pattern);p.weights.push_back(0);
            it=index.emplace_hint(it,id);
        }
        p.weights[*it]+=1;
    }
    return p;
}
double reference_sequence_log_likelihood(const Tree& tree,const Patterns& p,const Substitution& s) {
    const auto order=postorder(tree);const auto n=s.states;
    std::map<std::string,std::size_t> tips;for(std::size_t i=0;i<p.taxa.size();++i) tips[p.taxa[i]]=i;
    double result=0;
    for(std::size_t site=0;site<p.masks.size();++site) {
        double mixture=-std::numeric_limits<double>::infinity();
        for(std::size_t cat=0;cat<s.rates.size();++cat) {
            if(s.weights[cat]==0) continue;
            std::vector<std::vector<double>> partial(tree.nodes.size(),std::vector<double>(n,1));
            std::vector<double> scale(tree.nodes.size(),0);
            for(auto id:order) {
                const auto& node=tree.nodes[id];
                if(node.leaf()) {const auto mask=p.masks[site][tips.at(node.label)];for(std::size_t i=0;i<n;++i) partial[id][i]=(mask&(std::uint64_t{1}<<i))?1:0;}
                else {
                    for(auto child:node.children) {
                        const auto matrix=s.transition(tree.nodes[child].length.value_or(.1)*s.rates[cat]);
                        scale[id]+=scale[child];
                        for(std::size_t i=0;i<n;++i) {double sum=0;for(std::size_t j=0;j<n;++j) sum+=matrix[i*n+j]*partial[child][j];partial[id][i]*=sum;}
                    }
                    const double maximum=*std::max_element(partial[id].begin(),partial[id].end());
                    if(maximum>0) {for(double& x:partial[id]) x/=maximum;scale[id]+=std::log(maximum);}
                }
            }
            double probability=0;for(std::size_t i=0;i<n;++i) probability+=s.frequencies[i]*partial[tree.root][i];
            if(probability>0) mixture=logadd(mixture,std::log(s.weights[cat])+std::log(probability)+scale[tree.root]);
        }
        result+=p.weights[site]*mixture;
    }
    return result;
}
namespace {
// Sequence workspaces retain traversal capacity. Keep the public postorder
// returning API unchanged: reconciliation capacity/accounting is independent.
void sequence_postorder(const Tree& tree,std::vector<NodeId>& order) {
    order.clear();
    auto visit=[&](auto&& self,NodeId id)->void {
        for(auto child:tree.nodes.at(id).children) self(self,child);
        order.push_back(id);
    };
    visit(visit,tree.root);
}
}
namespace {
struct LgFitRowPadRefusal final: Error {
    explicit LgFitRowPadRefusal(const char* reason):Error(ExitCode::resource,reason) {}
};

struct FixedRootMatrixIds {
    std::vector<int> id;
    std::vector<unsigned char> publisher;
    int count=0;
};

std::shared_ptr<const FixedRootMatrixIds> plan_fixed_root_matrices(const Tree& tree) {
    std::vector<NodeId> order;
    sequence_postorder(tree,order);
    auto plan=std::make_shared<FixedRootMatrixIds>();
    plan->id.assign(tree.nodes.size(),-1);
    plan->publisher.assign(tree.nodes.size(),0);
    std::unordered_map<std::uint64_t,int> ids;
    ids.reserve(order.size()-1);
    for(auto id:order) {
        if(id==tree.root) continue;
        const auto length=tree.nodes[id].length.value_or(.1);
        const auto [entry,first]=ids.try_emplace(std::bit_cast<std::uint64_t>(length),plan->count);
        plan->id[id]=entry->second;
        plan->publisher[id]=first;
        plan->count+=first;
    }
    // Leave near-unique trees on their existing matrix layout.
    if(static_cast<std::size_t>(plan->count)>(order.size()-1)-(order.size()-1)/8) return {};
    return plan;
}

struct FixedRootPartials {
    Tree tree;
    std::vector<int> slot;
    int capacity=0;

    bool matches(const Tree& other) const {
        if(other.unrooted || tree.root!=other.root || tree.nodes.size()!=other.nodes.size()) return false;
        for(NodeId id=0;id<tree.nodes.size();++id) {
            const auto& node=tree.nodes[id];
            const auto& check=other.nodes[id];
            if(node.children!=check.children || node.parent!=check.parent ||
               (node.leaf() && node.label!=check.label) ||
               (id!=tree.root && std::bit_cast<std::uint64_t>(node.length.value_or(.1))!=
                                 std::bit_cast<std::uint64_t>(check.length.value_or(.1)))) return false;
        }
        return true;
    }
};

constexpr bool standard_four_band_gtr_width(std::size_t patterns) {
    return patterns==768 || patterns==1414;
}

std::shared_ptr<const FixedRootPartials> make_fixed_root_partials(const Tree& tree) {
    if(tree.unrooted || tree.nodes.size()<3) return {};
    std::vector<NodeId> stack{tree.root}, reverse;
    std::vector<unsigned char> seen(tree.nodes.size());
    while(!stack.empty()) {
        const auto id=stack.back();stack.pop_back();
        if(id>=tree.nodes.size() || seen[id]) return {};
        seen[id]=1;reverse.push_back(id);
        const auto& children=tree.nodes[id].children;
        if(children.empty()) continue;
        if(children.size()!=2) return {};
        stack.insert(stack.end(),children.begin(),children.end());
    }
    if(reverse.size()!=tree.nodes.size()) return {};
    auto plan=std::make_shared<FixedRootPartials>();
    plan->tree=tree;
    plan->slot.assign(reverse.size(),-1);
    std::vector<int> available;
    for(auto it=reverse.rbegin();it!=reverse.rend();++it) {
        const auto& node=tree.nodes[*it];
        if(node.leaf()) continue;
        if(available.empty()) plan->slot[*it]=plan->capacity++;
        else {plan->slot[*it]=available.back();available.pop_back();}
        // Acquire the destination before either child becomes available.
        for(auto child:node.children)
            if(!tree.nodes[child].leaf()) available.push_back(plan->slot[child]);
    }
    if(plan->capacity>=static_cast<int>((tree.nodes.size()-1)/2)) return {};
    return plan;
}

std::shared_ptr<const FixedRootPartials> plan_fixed_root(
        const Tree* tree,const Patterns& patterns,const Substitution& model,bool share,std::size_t block,
        bool fixed_gtr_eight) {
#if defined(AIOI_NATIVE_AVX20_ENABLED) && AIOI_NATIVE_AVX20_ENABLED
    const auto taxa=patterns.taxa.size(),sites=patterns.masks.size();
    const bool narrow_gtr_width=sites>=512 && sites<768;
    const bool gtr=AIOI_ENABLE_COMPACT_TIPS && model.states==4 && fixed_gtr_eight &&
        taxa==10000 && (narrow_gtr_width || standard_four_band_gtr_width(sites));
    if(!tree || tree->unrooted || tree->nodes.size()<3 || tree->root>=tree->nodes.size() ||
       tree->nodes.size()!=2*taxa-1 || share || block || MemoryBudget::current() ||
       (model.states!=20 && !gtr) || !model.free_rate || model.rates.size()!=4 || !native_avx20_available()) return {};
    auto plan=make_fixed_root_partials(*tree);
    if(!plan) return {};
    if(gtr && narrow_gtr_width) {
        // Only retired partial rows count. Scales and matrices keep their
        // stable layout, regardless of how many internal rows are live.
        constexpr std::size_t bytes_per_pattern=4*4*sizeof(double);
        constexpr std::size_t minimum_saving=512*1024*1024;
        const auto retired=taxa-1-static_cast<std::size_t>(plan->capacity);
        if(retired*sites*bytes_per_pattern<minimum_saving) return {};
    }
    return plan;
#else
    (void)tree;(void)patterns;(void)model;(void)share;(void)block;(void)fixed_gtr_eight;
    return {};
#endif
}

}
struct SequenceLikelihood::Impl {
    // A stable CPU buffer can be reused above an SPR edit even when its
    // subtree token changed. Keep the ordered children and lengths from
    // the last write, scoped to one cursor, model and pruning kernel.
    struct SprPartialCheck {
        struct Inputs {
            std::size_t left=0,right=0;
            double first=0.,second=0.;
            bool operator==(const Inputs&) const = default;
        };
        std::vector<Inputs> rows;
        std::vector<double> partials;
        bool parallel=false;

        std::size_t plan(std::span<const BeagleOperation> ops,std::span<const double> lengths,
                         std::size_t tips,std::size_t sites,bool partitioned) {
            if(parallel!=partitioned) rows.clear();
            parallel=partitioned;
            try {
                rows.resize(tips);
                // Stable tip and internal buffer IDs below 2 * tips.
                std::array<bool,2000> dirty{};
                std::size_t tail=0,identities=0;
                for(const auto& op:ops) {
                    const Inputs now{
                        static_cast<std::size_t>(op.child1Partials),
                        static_cast<std::size_t>(op.child2Partials),
                        lengths[static_cast<std::size_t>(op.child1TransitionMatrix)],
                        lengths[static_cast<std::size_t>(op.child2TransitionMatrix)]};
                    const auto dest=static_cast<std::size_t>(op.destinationPartials);
                    auto& old=rows[dest-tips];
                    // In postorder a join of two dirty paths, a new pair
                    // of operands or a changed matrix ends the chain.
                    if(old==now && dirty[now.left]!=dirty[now.right]) ++tail;
                    else tail=0;
                    dirty[dest]=true;
                    old=now;
                    identities+=now.first==0. || now.second==0.;
                }
                // Cost gates only. Allow two more projections to remove
                // differences before testing at least eight ancestors.
                if(tail<10 || identities<4) return ops.size();
                partials.resize(2*16*sites);
                return ops.size()-tail+2;
            } catch(const std::bad_alloc&) {
                rows.clear();
                return ops.size();
            }
        }
    } spr_check;
    struct FailureGuard {
        Impl& owner;
        bool release_on_failure=true;
        int exceptions=std::uncaught_exceptions();
        ~FailureGuard() {
            // Rescue replicas are discarded on failure. Only the search
            // thread can finalize their handles, after every worker joins.
            if(release_on_failure && !owner.rescue_workers && std::uncaught_exceptions()>exceptions)
                owner.release_workspace();
        }
    };
    // Trial workspaces share these observations. Only a private site block
    // replaces the contents, while it owns the storage exclusively.
    std::shared_ptr<Patterns> pattern_storage;
    const Patterns& patterns;
    Substitution substitution;int handle=-1;std::string backend;
    std::shared_ptr<const FixedRootPartials> fixed_root;
    std::shared_ptr<const FixedRootMatrixIds> fixed_matrices;
    const bool private_fit_band;
    const bool private_nni_row_pad;
    const bool private_lg_row_pad;
    const bool private_lg_nni_row_pad;
    std::vector<unsigned char> lg_padded_matrices;
    aioi_beagle::RowPadUpload* row_pad_upload=nullptr;
    bool synchronous_cpu=false;
#if AIOI_APPLE_ARM64_CLANG21_RELEASE && AIOI_ORDERED_R4
    bool synchronous_neon20=false;
#endif
    bool synchronous_scalar_dna = false;
    bool incremental;
    bool shared_root; // Conservative measured large-family path; cache policy remains independent.
    bool share_requested=false;
    bool gtr_branch_root_fold=false;
    const bool compact_native_tips;
    const bool beagle_subtree_scales;
    std::size_t block_patterns=0,block_begin=std::numeric_limits<std::size_t>::max();
    std::unique_ptr<SequenceLikelihood> block;
    std::vector<unsigned char> compact_root_pending,compact_tips;
    std::vector<double> matrix_lengths,native_lengths;
    // A per-node exact signature, not a hash of a serialized subtree. Tokens
    // are never recycled, including across rollback, resizing or model updates.
    // This keeps storage linear and avoids O(depth) strings at every node.
    using Key=std::array<std::uint64_t,5>;
    std::uint64_t next_token=0,model_token=0;
    std::vector<Key> dependencies;
    std::vector<std::uint64_t> node_tokens,beagle_keys,native_keys;
    std::vector<std::string> leaf_labels;
    std::map<std::string,std::size_t> taxa;
    std::vector<int> buffer_layout;
    // Owned per-backend scratch, overwritten on every invocation. No result
    // or profile borrows these arrays; independent verifiers own their own.
    std::vector<NodeId> evaluation_order,native_order,edge_path;
    std::vector<double> edge_inside_projection;
    std::vector<int> evaluation_buffer,scale_indices;
    const bool cache_root_scale_groups;
    bool root_scale_groups_ready=false;
    std::vector<int> previous_root_scale_indices;
    std::vector<unsigned char> written_local_scales;
    std::weak_ptr<const detail::CandidateEpoch> source_scale_owner;
    std::vector<std::array<std::size_t,2>> source_scale_ranges;
    std::vector<int> source_scales;
    std::vector<int> source_scale_for_node;
#if AIOI_ARM_NATIVE_BRANCH_SLICES
    std::vector<unsigned char> spr_scale_changed;
    std::vector<std::pair<NodeId,bool>> spr_scale_pending;
#endif
    bool use_partitioned_candidate_pruning=false;
    bool use_partitioned_medium_pruning=false;
    bool use_partitioned_medium_branches=false;
    std::shared_ptr<BeagleCandidatePruning> candidate_pruning;
    std::vector<BeagleOperation> operations;
    std::vector<double> transition_buffer;
    unsigned model_fit_workers = 1;
    unsigned fit_threads_requested = 1;
    bool model_fit_supports_eight = false;
    unsigned model_fit_workers_used = 1;
    unsigned branch_rescore_workers_used = 1;
    unsigned rescue_workers=0;
    unsigned branch_team(unsigned slices) const {
        if(!rescue_workers) return slices;
        // Reserve the helper threads for BEAGLE on partitioned medium trees.
        if(use_partitioned_medium_branches && fit_threads_requested==8) return 1;
        return std::min(rescue_workers,slices);
    }
    unsigned nni_rescore_workers_used = 1;
    bool adaptive_model_fit_classes=false,model_fit_classes_used=false;
    bool four_category_dtlx_model_fit = false;
    // Both pruning workspaces request the same matrix at the same effective
    // length. The cache also survives category changes under the same Q.
    static constexpr std::size_t transition_slots=64;
    std::array<std::uint64_t,transition_slots> transition_keys{};
    std::size_t next_codon_slot=0;
    std::vector<double> transition_cache;
    std::vector<double> transition_factors;
    // Omit only the initially detached small clades from the native slab.
    // An edit can give any detached ID a dense row without moving other
    // rows or invalidating captured branch descriptors.
    static constexpr std::size_t maximum_branch_rows=32;
    static constexpr std::size_t cherry_slots=2*maximum_branch_rows, cherry_site_width=80;
    static_assert(cherry_slots<=std::numeric_limits<std::uint64_t>::digits);
    struct CherryRow {
        std::unique_ptr<double[]> values;
        std::vector<std::uint16_t> site_class;
        std::uint64_t classes=0;
        std::size_t size=0, packed_width=0, slot=cherry_slots;
        bool detached=false;
    };
    struct CherryStorage {
        std::vector<CherryRow> cherry_rows;
        std::vector<double> cherry_bank;
        std::array<NodeId,cherry_slots> cherry_owner{};
        std::vector<NodeId> cherry_pending;
        std::size_t cherry_next=0, cherry_last=cherry_slots, cherry_width=0;
        std::uint64_t cherry_pins=0;
        bool cherry_model=false,pack_triplets=false;
    };
    struct ProteinWorkspace {
        std::optional<std::array<double,400>> columns;
        std::unique_ptr<CherryStorage> cherries;
    };
    std::unique_ptr<ProteinWorkspace> protein_workspace;
    ProteinWorkspace& ensure_protein_workspace() {
        if(!protein_workspace) protein_workspace=std::make_unique<ProteinWorkspace>();
        return *protein_workspace;
    }
    CherryStorage* cherry_storage() const {
        return protein_workspace ? protein_workspace->cherries.get() : nullptr;
    }
    std::span<const double> protein_transition_columns() {
#if (AIOI_APPLE_ARM64_CLANG21_RELEASE && defined(AIOI_ORDERED_APPLE_TRANSITION)) || \
    (defined(__linux__) && AIOI_NATIVE_AVX20_ENABLED && defined(NDEBUG) && !defined(__FAST_MATH__))
        if(substitution.states==20 && substitution.free_rate && substitution.rates.size()==4) {
#if AIOI_NATIVE_AVX20_ENABLED
            if(!native_avx20_available()) return {};
#endif
            auto& columns=ensure_protein_workspace().columns;
            if(!columns) columns.emplace(transpose_native<20>(substitution.eigenvectors.data()));
            return *columns;
        }
#endif
        return {};
    }
    bool cache_transitions(const Substitution& model) const {
        return incremental && (model.free_rate || model.states==20 || model.states==61) && !MemoryBudget::current();
    }
    struct MatrixBatch;
    int transition_id(NodeId id) const {
        return fixed_matrices ? fixed_matrices->id[id] : static_cast<int>(id);
    }
    void publish_lg_matrix(int index,const double* data,const char* description) {
        if(private_lg_row_pad && lg_padded_matrices[static_cast<std::size_t>(index)]) {
            const int status=row_pad_upload->upload_row_pad(index,data);
            if(status==BEAGLE_ERROR_OUT_OF_RANGE)
                throw LgFitRowPadRefusal("Private LG row padding rejected a matrix");
            checked(status,description);
        } else checked(beagleSetTransitionMatrix(handle,index,data,1),description);
    }
    bool needs_matrix(const Tree& tree,NodeId id) const {
        return id!=tree.root && (!fixed_matrices || fixed_matrices->publisher[id]) &&
            matrix_lengths[id]!=tree.nodes[id].length.value_or(.1);
    }
    static std::pair<std::uint64_t,std::size_t> transition_slot(double length) {
        // Negative zero is the same identity transition as positive zero.
        const auto key=std::bit_cast<std::uint64_t>(length==0?0.:length);
        auto mixed=key^(key>>30);
        mixed*=0xbf58476d1ce4e5b9ULL;
        mixed^=mixed>>27;
        return {key,static_cast<std::size_t>(mixed%transition_slots)};
    }
    void copy_transition(double length,std::span<double> destination) {
        if(!cache_transitions(substitution) || !(length>=0 && std::isfinite(length))) {
            const auto matrix=substitution.transition(length);
            std::copy(matrix.begin(),matrix.end(),destination.begin());
            return;
        }
        const auto [key,direct_slot]=transition_slot(length);
        auto slot=direct_slot;
        const auto width=destination.size();
        if(transition_cache.empty()) {
            transition_cache.resize(transition_slots*width);
            transition_keys.fill(std::numeric_limits<std::uint64_t>::max());
        }
        // A 61-state matrix is expensive enough to search all 64 exact keys.
        // Round-robin eviction avoids losing colliding branch/category pairs.
        if(substitution.states==61 && transition_keys[slot]!=key) {
            const auto found=std::find(transition_keys.begin(),transition_keys.end(),key);
            if(found==transition_keys.end()) {
                slot=next_codon_slot;
                next_codon_slot=(next_codon_slot+1)%transition_slots;
            } else slot=static_cast<std::size_t>(found-transition_keys.begin());
        }
        auto* cached=transition_cache.data()+slot*width;
        if(transition_keys[slot]!=key) {
            if(transition_factors.empty()) {
                const auto n=substitution.states;
                transition_factors.resize(width);
                for(std::size_t i=0;i<n;++i) for(std::size_t j=0;j<n;++j)
                    transition_factors[i*n+j]=std::sqrt(substitution.frequencies[j]/substitution.frequencies[i]);
            }
            fill_cached_transition(substitution,length,transition_factors,protein_transition_columns(),
                                   std::span(cached,width));
            transition_keys[slot]=key;
        }
        std::copy_n(cached,width,destination.begin());
    }
    // Node rows share three owned slabs to avoid thousands of retained blocks.
    // A compact tip has one mask row per site and aliases the shared zero scales.
    std::vector<double> native_partial_storage,native_scale_storage,native_matrix_storage;
    std::vector<std::span<double>> native_partials,native_scales,native_matrices;
    // Per-node exact site representatives. A pair of child representatives
    // defines equal partials/scales for every category, independent of rates.
    std::vector<std::vector<std::size_t>> native_representatives;
    // Only internal rows occupy the compact representative slab.
    std::vector<std::uint16_t> compact_representative_storage;
    std::vector<std::size_t> compact_representative_offsets;
    // Deferred branch rows borrow these spans until synchronous dispatch
    // completes. A scalar row is consumed before preparing the next one.
    std::array<std::vector<std::size_t>,maximum_branch_rows> branch_representative_scratch;
    std::vector<std::size_t> scalar_representative_scratch;
    NativePatternPairs native_pattern_pairs;
    std::vector<Key> native_representative_keys;
    std::vector<std::uint64_t> native_representative_tokens;
    std::vector<unsigned char> native_tip_rows;
    std::vector<std::size_t> compact_row_taxon;
    std::vector<BranchProjection> branch_projections;
    std::unique_ptr<BranchRescoreWorkers> branch_workers;
    std::vector<BranchRescoreWorkers::Row> branch_rows;
    bool native_layout_valid=false;
    bool compact_tip(NodeId id) const {
        return compact_native_tips&&native_tip_rows[id];
    }
    static constexpr std::size_t observation_slots=64;
    bool bank_allowed=true,bounded_observations=false;
    std::vector<double> observation_rows;
    std::vector<std::size_t> observation_slot;
    std::array<std::size_t,observation_slots> observation_owner{};
    std::size_t next_observation=0,last_observation=observation_slots;
    static bool is_cherry(const Tree& tree,NodeId id) {
        const auto& children=tree.nodes[id].children;
        return children.size()==2 && tree.nodes[children[0]].leaf() && tree.nodes[children[1]].leaf();
    }
    static bool fits_packed_clade(const Tree& tree,NodeId id,bool pack_triplets) {
        if(!pack_triplets) return is_cherry(tree,id);
        const auto& children=tree.nodes[id].children;
        if(children.size()!=2) return false;
        const bool first_leaf=tree.nodes[children[0]].leaf(),second_leaf=tree.nodes[children[1]].leaf();
        return (first_leaf && second_leaf) ||
            (first_leaf!=second_leaf && is_cherry(tree,children[first_leaf?1:0]));
    }
    static bool eligible_cherry_model(const Substitution& model) {
        return model.states==20 && model.rates.size()==4 && model.free_rate &&
            std::equal(model.empirical_exchangeabilities.begin(),model.empirical_exchangeabilities.end(),
                       detail::lg_exchangeabilities.begin(),detail::lg_exchangeabilities.end());
    }
    void invalidate_cherry_slot(CherryStorage& cherries,NodeId id) {
        auto& row=cherries.cherry_rows[id];
        if(row.slot==cherry_slots) return;
        cherries.cherry_owner[row.slot]=cherries.cherry_rows.size();
        row.slot=cherry_slots;
    }
    std::span<double> cherry_workspace(CherryStorage& cherries,NodeId id,bool parallel,bool write) {
        auto& row=cherries.cherry_rows[id];
        if(row.slot==cherry_slots) {
            auto slot=cherries.cherry_next;
            // A queued row touches at most two bank slots: packed inputs,
            // or a packed output and at most one internal child. During
            // dispatch preparation last is already pinned,
            // so every miss before the 2*maximum_branch_rows limit has an
            // available slot. Serial reads only reserve the last slot.
            while(slot==cherries.cherry_last || (parallel && (cherries.cherry_pins & (std::uint64_t{1}<<slot))))
                slot=(slot+1)%cherry_slots;
            cherries.cherry_next=(slot+1)%cherry_slots;
            if(cherries.cherry_owner[slot]<cherries.cherry_rows.size()) cherries.cherry_rows[cherries.cherry_owner[slot]].slot=cherry_slots;
            cherries.cherry_owner[slot]=id;
            row.slot=slot;
            if(!write) {
                auto* out=cherries.cherry_bank.data()+slot*cherries.cherry_width;
                for(std::size_t site=0;site<row.site_class.size();++site)
                    std::memcpy(out+site*cherry_site_width,row.values.get()+row.site_class[site]*cherry_site_width,
                                cherry_site_width*sizeof(double));
            }
        }
        cherries.cherry_last=row.slot;
        if(parallel) cherries.cherry_pins|=std::uint64_t{1}<<row.slot;
        return {cherries.cherry_bank.data()+row.slot*cherries.cherry_width,cherries.cherry_width};
    }
    std::span<double> cherry_destination(CherryStorage& cherries,const Tree& tree,NodeId id,bool parallel) {
        auto& row=cherries.cherry_rows[id];
        const auto& reps=native_representatives[id];
        std::size_t width=cherries.cherry_width;
        if(cherries.cherry_model && fits_packed_clade(tree,id,cherries.pack_triplets)) {
            if(row.classes!=native_representative_tokens[id]) {
                std::size_t count=0;
                for(std::size_t site=0;site<reps.size();++site) count+=reps[site]==site;
                if(count<=reps.size()/4) {
                    row.site_class.resize(reps.size());
                    std::uint16_t next=0;
                    for(std::size_t site=0;site<reps.size();++site)
                        row.site_class[site]=reps[site]==site ? next++ : row.site_class[reps[site]];
                    row.packed_width=count*cherry_site_width;
                } else {
                    row.site_class.clear();
                    row.packed_width=0;
                }
                row.classes=native_representative_tokens[id];
            }
            if(row.packed_width) width=row.packed_width;
        } else {
            row.site_class.clear();
            row.classes=0;row.packed_width=0;
        }
        if(row.size!=width) {
            row.values=std::make_unique_for_overwrite<double[]>(width);
            row.size=width;
        }
        if(row.site_class.empty()) {
            invalidate_cherry_slot(cherries,id);
            return {row.values.get(),width};
        }
        if(parallel) cherries.cherry_pending.push_back(id);
        return cherry_workspace(cherries,id,parallel,true);
    }
    void commit_cherry(CherryStorage& cherries,NodeId id) {
        auto& row=cherries.cherry_rows[id];
        if(row.site_class.empty()) return;
        const auto& reps=native_representatives[id];
        const auto* dense=cherries.cherry_bank.data()+row.slot*cherries.cherry_width;
        for(std::size_t site=0;site<reps.size();++site)
            if(reps[site]==site)
                std::memcpy(row.values.get()+row.site_class[site]*cherry_site_width,dense+site*cherry_site_width,
                            cherry_site_width*sizeof(double));
    }
    std::span<const double> partial_row(NodeId id, std::uint64_t* pinned=nullptr) {
        return partial_row(id,pinned,cherry_storage());
    }
    std::span<const double> partial_row(NodeId id, std::uint64_t* pinned,CherryStorage* cherries) {
        if(cherries && cherries->cherry_rows[id].detached) {
            const auto& row=cherries->cherry_rows[id];
            if(!row.site_class.empty()) return cherry_workspace(*cherries,id,pinned!=nullptr,false);
            return {row.values.get(),row.size};
        }
        return dense_partial_row(id,pinned);
    }
    std::span<const double> dense_partial_row(NodeId id, std::uint64_t* pinned) {
        if(!bounded_observations || !compact_tip(id)) return native_partials[id];
        const std::size_t taxon=dependencies[id][1];
        auto slot=observation_slot[taxon];
        const auto n=substitution.states,sites=patterns.masks.size();
        const auto width=n*sites;
        if(slot==observation_slots) {
            slot=next_observation;
            // Reserve the last returned row when loading its sister.
            while(slot==last_observation || (pinned && (*pinned & (std::uint64_t{1}<<slot))))
                slot=(slot+1)%observation_slots;
            next_observation=(slot+1)%observation_slots;
            const auto old=observation_owner[slot];
            if(old<observation_slot.size()) observation_slot[old]=observation_slots;
            double* dest=observation_rows.data()+slot*width;
            auto fill=[&]<std::size_t states>() {
                for(std::size_t i=0;i<sites;++i) {
                    const auto mask=patterns.masks[i][taxon];
                    for(std::size_t k=0;k<states;++k) dest[i*states+k]=(mask&(std::uint64_t{1}<<k))?1.:0.;
                }
            };
            if(n==4)fill.template operator()<4>();else fill.template operator()<20>();
            observation_owner[slot]=taxon;observation_slot[taxon]=slot;
        }
        last_observation=slot;
        if(pinned) *pinned |= std::uint64_t{1}<<slot;
        return {observation_rows.data()+slot*width,width};
    }
    std::vector<double> left_basis,right_basis;
    std::uint64_t basis_token=0;
    void prepare_basis() {
        if(basis_token==model_token) return;
        const auto n=substitution.states;
        left_basis.resize(n*n);right_basis.resize(n*n);
        for(unsigned i=0;i<n;++i) for(unsigned k=0;k<n;++k) {
            const double root=std::sqrt(substitution.frequencies[i]);
            left_basis[i*n+k]=substitution.eigenvectors[i*n+k]/root;
            right_basis[i*n+k]=substitution.eigenvectors[i*n+k]*root;
        }
        basis_token=model_token;
    }
    struct Message {
        Key key{};std::uint64_t token=0;
        std::vector<double> values,scales;
    };
    std::vector<Message> incoming,outgoing;
    // Only search_joint's private branch scope can certify these length-only
    // edits. Public/interleaved trees and model/workspace changes invalidate it.
    const Tree* branch_tree=nullptr;NodeId branch_root=0;std::size_t branch_size=0;
    bool native_branch_ready=false,beagle_branch_ready=false;
#if AIOI_X86_LG_BRANCH_PROFILE_AVX
    bool prefit_lg_avx_requested = false;
    bool lg_branch_avx = false;
#endif
    std::vector<NodeId> branch_rank,native_dirty,beagle_dirty;
    std::vector<unsigned char> native_marked,beagle_marked;
    std::weak_ptr<const detail::CandidateEpoch> candidate_owner;
    std::uint64_t candidate_revision=0;
    std::optional<std::array<NodeId,2>> previous_beagle_nni_endpoints,previous_native_nni_endpoints;
    std::array<NodeId,6> previous_spr_edits{};
    std::size_t previous_spr_edit_count=0;
    std::uint64_t previous_native_model=0;
    std::vector<NodeId> candidate_gap_order,candidate_gap_pending;
    std::vector<std::uint64_t> candidate_gap_marks;
    std::uint64_t candidate_gap_generation=0;
    void end_branch() noexcept {
#if AIOI_X86_LG_BRANCH_PROFILE_AVX
        lg_branch_avx = false;
#endif
        branch_projections.clear();
        branch_tree=nullptr;native_branch_ready=beagle_branch_ready=false;
        branch_rank.clear();native_dirty.clear();beagle_dirty.clear();
    }
    bool branch_matches(const Tree& tree) {
        if(branch_tree&&(&tree!=branch_tree||tree.root!=branch_root||tree.nodes.size()!=branch_size||tree.unrooted)) end_branch();
        return branch_tree!=nullptr;
    }
    void begin_branch(const Tree& tree) {
#if AIOI_X86_LG_BRANCH_PROFILE_AVX
        const bool prefit = std::exchange(prefit_lg_avx_requested, false);
#endif
        promote_fixed_root();
        end_branch();if(!incremental) return;
        branch_tree=&tree;branch_root=tree.root;branch_size=tree.nodes.size();
        native_marked.assign(branch_size,0);beagle_marked.assign(branch_size,0);
#if AIOI_X86_LG_BRANCH_PROFILE_AVX
        lg_branch_avx = prefit && !tree.unrooted;
#endif
        timing_count(TimingCounter::sequence_branch_scopes);
    }
    void rank_branch(const Tree& tree,const std::vector<NodeId>& order) {
        if(branch_matches(tree)&&branch_rank.empty()) {
            branch_rank.resize(tree.nodes.size());
            for(std::size_t i=0;i<order.size();++i) branch_rank[order[i]]=i;
        }
    }
    void mark_branch(const Tree& tree,NodeId id) {
        if(!branch_matches(tree)) return;
        while(true) {
            if(native_branch_ready&&!native_marked[id]) {native_marked[id]=1;native_dirty.push_back(id);}
            if(beagle_branch_ready&&!beagle_marked[id]) {beagle_marked[id]=1;beagle_dirty.push_back(id);}
            if(id==tree.root) break;
            id=*tree.nodes[id].parent;
        }
    }
    void sort_branch(std::vector<NodeId>& dirty) {
        std::sort(dirty.begin(),dirty.end(),[&](NodeId a,NodeId b) {return branch_rank[a]<branch_rank[b];});
    }
    static void clean_branch(std::vector<NodeId>& dirty,std::vector<unsigned char>& marked) {
        for(auto id:dirty) marked[id]=0;dirty.clear();
    }
    std::uint64_t fresh_token() {
        if(next_token==std::numeric_limits<std::uint64_t>::max()) throw Error(ExitCode::resource,"Sequence dependency token space exhausted");
        return ++next_token;
    }
    void keys(const Tree& tree,std::span<const NodeId> order) {
        const auto n=tree.nodes.size();
        if(node_tokens.size()!=n) {
            // Publish the layout certificate only after every parallel array
            // is ready. A failed allocation must force initialization on retry.
            node_tokens.clear();
            dependencies.assign(n,{});leaf_labels.assign(n,"");
            incoming.assign(n,{});outgoing.assign(n,{});
            node_tokens.assign(n,0);
        }
        for(auto id:order) {
            const auto& node=tree.nodes[id];
            Key key{};
            if(node.leaf()) {
                // A tip's immutable alignment key cannot change while its
                // label and node kind match. Preserve its token directly,
                // avoiding a redundant 40-byte copy/comparison at every edge.
                if(node_tokens[id]&&dependencies[id][0]==0&&leaf_labels[id]==node.label) continue;
                key={0,taxa.at(node.label),0,0,0};leaf_labels[id]=node.label;
            }
            else {
                if(node.children.size()!=2) unsupported("Sequence likelihood requires a binary tree");
                const auto a=node.children[0],b=node.children[1];
                key={1,node_tokens[a],std::bit_cast<std::uint64_t>(tree.nodes[a].length.value_or(.1)),node_tokens[b],std::bit_cast<std::uint64_t>(tree.nodes[b].length.value_or(.1))};
            }
            if(!node_tokens[id]||dependencies[id]!=key) {dependencies[id]=key;node_tokens[id]=fresh_token();}
        }
    }
    bool long_branch_rows_fit(const Tree& tree,std::span<const NodeId> order) const {
        const auto* cherries=cherry_storage();
        std::size_t observation_reads=0,cherry_touches=0;
        for(auto id:order) {
            if(native_keys[id]==node_tokens[id]) continue;
            const auto& children=tree.nodes[id].children;
            if(children.empty()) continue;
            // Count possible packed outputs even if the stored row needs
            // expansion, and count detached inputs even when already dense.
            if(cherries && cherries->cherry_rows[id].detached && fits_packed_clade(tree,id,cherries->pack_triplets))
                ++cherry_touches;
            for(auto child:children) {
                observation_reads+=compact_tip(child);
                if(cherries && cherries->cherry_rows[child].detached) ++cherry_touches;
            }
            // One slot may still be reserved by a preceding serial read.
            if(observation_reads>=observation_slots || cherry_touches>=cherry_slots) return false;
        }
        return true;
    }
    bool long_dna_branch_rows_fit(const Tree& tree,std::span<const NodeId> order,std::size_t sites) const {
        const auto rows_limit=maximum_branch_rows+BranchRescoreWorkers::overflow_representative_sites/sites;
        std::size_t rows=0,observation_reads=0;
        for(auto id:order) {
            if(native_keys[id]==node_tokens[id] || compact_tip(id)) continue;
            if(++rows>rows_limit) return false;
            for(auto child:tree.nodes[id].children) observation_reads+=compact_tip(child);
            // The serial reader can still reserve one observation slot.
            if(observation_reads>=observation_slots) return false;
        }
        return true;
    }
    // Zero-rate categories have identity transitions, with unchanged positive
    // state products, normalization and log-scale addition order.
    void prepare_native(const Tree& tree,const std::span<const NodeId>* candidate_order=nullptr,
                        std::optional<NodeId> profile_edge=std::nullopt,bool topology_candidate=false,
                        [[maybe_unused]] bool nni_candidate=false,BranchRescoreWorkers::Root* root=nullptr) {
        TimingScope timing(TimingPhase::native_prepare);
        if(const auto* budget=MemoryBudget::current()) budget->check();
        const auto n=tree.nodes.size(),cats=substitution.rates.size(),sites=patterns.masks.size();
        bool frontier=candidate_order||(branch_matches(tree)&&native_branch_ready);
        bool rebuild=!native_layout_valid||native_keys.size()!=n;
        // Certified length, NNI, SPR and root edits preserve each node's kind.
        // A public tree may permute the same set of IDs across both kinds.
        if(compact_native_tips&&!rebuild&&!frontier) {
            for(NodeId id=0;id<n;++id) if(compact_tip(id)!=tree.nodes[id].leaf()) {
                rebuild=true;break;
            }
        }
        if(rebuild) {
            native_layout_valid=false;
            candidate_order=nullptr;
            frontier=false;
            auto product=[](std::size_t a,std::size_t b) {
                if(b&&a>std::numeric_limits<std::size_t>::max()/b) throw Error(ExitCode::resource,"Sequence workspace size overflow");
                return a*b;
            };
            const auto scale_width=product(sites,cats),partial_width=product(scale_width,substitution.states),matrix_width=product(cats,product(substitution.states,substitution.states));
            const auto full_partial_size=product(n,partial_width);
            // Keep one compact row per tip when a fixed observation bank
            // would hold the entire flat tree anyway.
            bounded_observations=bank_allowed && compact_native_tips && (shared_root || taxa.size()>observation_slots) &&
                substitution.free_rate && cats==4 &&
                (substitution.states==4 || substitution.states==20) && sites>=64 && !MemoryBudget::current();
            const auto observation_width=product(sites,substitution.states);
            const auto tip_width=bounded_observations?0:observation_width;
            if(bounded_observations) {
                observation_rows.resize(product(observation_slots,observation_width));
                observation_owner.fill(patterns.taxa.size());
                observation_slot.assign(patterns.taxa.size(),observation_slots);
                next_observation=0;last_observation=observation_slots;
            }
            std::size_t tips=0;
            if(compact_native_tips) {
                native_tip_rows.resize(n);
                for(NodeId id=0;id<n;++id) {
                    native_tip_rows[id]=tree.nodes[id].leaf();
                    tips+=native_tip_rows[id];
                }
            }
            const bool rebuilding_cherries=cherry_storage()!=nullptr;
            if(rebuilding_cherries) protein_workspace->cherries.reset();
            std::size_t cherries=0;
            if(native_fixed_rows && bounded_observations && shared_root && !block_patterns &&
               taxa.size()>=4096 && sites>=128 && sites<=512 &&
               eligible_cherry_model(substitution)) {
                // Count exact ordered pairs of leaf observation masks
                // before laying out the slab. For a cherry these classes
                // coincide with the existing native site representatives.
                using MaskPair=std::array<std::uint64_t,2>;
                auto hash=[](const MaskPair& pair) {
                    return pair[0]^(pair[1]+std::uint64_t{0x9e3779b9}+(pair[0]<<6)+(pair[0]>>2));
                };
                std::unordered_set<MaskPair,decltype(hash)> pairs(0,hash);
                const auto maximum_classes=sites/4;
                pairs.reserve(1+maximum_classes);
                const bool short_triplets=sites==184 || sites==195;
                bool scan_triplets=false;
#if defined(__linux__) && defined(__x86_64__) && defined(AIOI_NATIVE_AVX20_ENABLED) && AIOI_NATIVE_AVX20_ENABLED
                scan_triplets=taxa.size()==10000 && (short_triplets || sites==472) &&
                    model_fit_supports_eight && native_avx20_available();
#endif
                using MaskTriple=std::array<std::uint64_t,3>;
                auto triple_hash=[hash](const MaskTriple& triple) {
                    return hash({hash({triple[0],triple[1]}),triple[2]});
                };
                std::unordered_set<MaskTriple,decltype(triple_hash)> triples(0,triple_hash);
                if(scan_triplets) triples.reserve(1+maximum_classes);
                std::vector<NodeId> triplet_roots;
                std::size_t triplet_savings=0;
                auto& storage=*(ensure_protein_workspace().cherries=std::make_unique<CherryStorage>());
                storage.cherry_model=true;
                storage.cherry_rows.resize(n);
                for(NodeId id=0;id<n;++id) {
                    if(!is_cherry(tree,id)) continue;
                    const auto& children=tree.nodes[id].children;
                    const auto a=taxa.at(tree.nodes[children[0]].label);
                    const auto b=taxa.at(tree.nodes[children[1]].label);
                    const auto parent=tree.nodes[id].parent;
                    std::optional<std::size_t> third;
                    if(scan_triplets && parent) {
                        const auto& siblings=tree.nodes[*parent].children;
                        if(siblings.size()==2) {
                            const auto sibling=siblings[siblings[0]==id?1:0];
                            if(tree.nodes[sibling].leaf()) {
                                third=taxa.at(tree.nodes[sibling].label);
                                triples.clear();
                            }
                        }
                    }
                    pairs.clear();
                    for(const auto& site:patterns.masks) {
                        const auto left=site[a],right=site[b];
                        pairs.insert({left,right});
                        // A class on three masks can only refine the pair.
                        if(pairs.size()>maximum_classes) break;
                        if(third && triples.size()<=maximum_classes) triples.insert({left,right,site[*third]});
                    }
                    const bool detached=pairs.size()<=maximum_classes;
                    storage.cherry_rows[id].detached=detached;
                    cherries+=detached;
                    if(detached && third && triples.size()<=maximum_classes) {
                        triplet_roots.push_back(*parent);
                        triplet_savings+=(sites-triples.size())*cherry_site_width*sizeof(double)
                            -sites*sizeof(std::uint16_t);
                    }
                }
                const auto minimum_triplet_savings=(short_triplets?128ULL:256ULL)*1024*1024;
                if(triplet_savings>=minimum_triplet_savings) {
                    storage.pack_triplets=true;
                    for(auto id:triplet_roots) storage.cherry_rows[id].detached=true;
                    cherries+=triplet_roots.size();
                }
                if(cherries) {
                    storage.cherry_width=partial_width;
                    storage.cherry_bank.resize(product(cherry_slots,storage.cherry_width));
                    storage.cherry_owner.fill(n);
                    storage.cherry_next=0;storage.cherry_last=cherry_slots;
                    storage.cherry_pending.reserve(maximum_branch_rows);
                } else protein_workspace->cherries.reset();
            }
            // A public tree may rebuild this layout with a different number
            // of detached cherries. Release the old slab before resizing
            // so its capacity cannot retain dense rows or inflate peak RSS.
            if(cherries||rebuilding_cherries) std::vector<double>().swap(native_partial_storage);
            native_partial_storage.resize(full_partial_size-tips*(partial_width-tip_width)-cherries*partial_width);
            native_scale_storage.resize(product(n-tips+(tips!=0),scale_width));
            if(tips) std::fill_n(native_scale_storage.data(),scale_width,0.0);
            native_matrix_storage.resize(product(n,matrix_width));
            native_partials.resize(n);native_scales.resize(n);native_matrices.resize(n);
            const auto* cherry_layout=cherry_storage();
            const bool compact_classes=bounded_observations && shared_root && substitution.states==4 &&
                sizeof(std::size_t)>=sizeof(std::uint64_t) &&
                sites-1<=std::numeric_limits<std::uint16_t>::max();
            if(compact_classes) compact_representative_storage.resize(product(n-tips,sites));
            else std::vector<std::uint16_t>{}.swap(compact_representative_storage);
            compact_representative_offsets.assign(compact_classes?n:0,0);
            std::size_t partial_offset=0,scale_offset=tips?scale_width:0,representative_offset=0;
            for(std::size_t id=0;id<n;++id) {
                const bool tip=compact_tip(id);
                const bool detached=cherry_layout && cherry_layout->cherry_rows[id].detached;
                const auto width=tip?tip_width:detached?0:partial_width;
                native_partials[id]={native_partial_storage.data()+partial_offset,width};
                native_scales[id]={native_scale_storage.data()+(tip?0:scale_offset),scale_width};
                native_matrices[id]={native_matrix_storage.data()+id*matrix_width,matrix_width};
                partial_offset+=width;
                if(!tip) {
                    scale_offset+=scale_width;
                    if(compact_classes) {
                        compact_representative_offsets[id]=representative_offset;
                        representative_offset+=sites;
                    }
                }
            }
            compact_row_taxon.clear();
            if(compact_native_tips) compact_row_taxon.assign(n,std::numeric_limits<std::size_t>::max());
            native_representatives.assign(compact_classes?0:n,{});
            native_representative_keys.assign(n,{});
            native_representative_tokens.assign(n,0);
            native_keys.assign(n,0);native_lengths.assign(n,std::numeric_limits<double>::quiet_NaN());
            native_layout_valid=true;
            if(const auto* budget=MemoryBudget::current()) budget->check();
        }
        if(!candidate_order) {
            if(frontier) sort_branch(native_dirty);
            else {sequence_postorder(tree,native_order);rank_branch(tree,native_order);}
        }
        const std::span<const NodeId> order=candidate_order?*candidate_order:frontier?std::span<const NodeId>(native_dirty):std::span<const NodeId>(native_order);keys(tree,order);
        // An edge profile reads its own inside row and the siblings on its
        // path to the root. BEAGLE separately verifies the new branch length.
        // Keep stale strict ancestors for the first profile that needs them.
        // This also holds with flat BEAGLE scaling. Keep the full path
        // when the verifier consumes the shared native root.
        const bool flat_profile=share_requested && !shared_root && !beagle_subtree_scales &&
            taxa.size()<500 && (substitution.states==4 || substitution.states==20) &&
            substitution.free_rate && cats==4 && !block_patterns && !MemoryBudget::current();
        const bool defer=profile_edge && (beagle_subtree_scales || flat_profile) && frontier && !candidate_order;
        auto ancestor=defer?tree.nodes[*profile_edge].parent:std::nullopt;
        timing_count(candidate_order?TimingCounter::sequence_candidate_rows:frontier?TimingCounter::sequence_branch_rows:TimingCounter::sequence_checked_rows,order.size());
        bool protein_projection=false;
#if defined(AIOI_NATIVE_AVX20_ENABLED) && AIOI_NATIVE_AVX20_ENABLED
        // Reusing the projected row paid off on longer alignments. Short
        // protein alignments can spend more time maintaining the cache.
        protein_projection=substitution.states==20 && taxa.size()>=4096 && sites>=192 && native_avx20_available();
#endif
        const bool project=frontier && !candidate_order && shared_root && (substitution.states==4 || protein_projection) &&
            cats==4 && substitution.free_rate && sites>=64 && !block_patterns && !MemoryBudget::current();
        if(project && branch_projections.empty()) {
            constexpr std::size_t doubles_budget=12*1024*1024/sizeof(double);
            branch_projections.resize(std::min<std::size_t>(32,doubles_budget/sites/(cats*substitution.states)));
        }
        // SPR and NNI supply the same postorder guarantee for changed rows.
        // Limit the long paths by their scratch rows and held tip inputs.
        const bool parallel_candidate=topology_candidate && candidate_order && taxa.size()>=4096;
        const bool parallel_frontier=frontier && (!candidate_order || parallel_candidate);
        bool arm_dna_slices=false,arm_lg_slices=false;
#if AIOI_ARM_NATIVE_BRANCH_SLICES
        static const std::string_view arm_dna_mode=[] {
            const auto* value=std::getenv("AIOI_TEST_ARM_DNA_NATIVE_SLICES");
            return value?std::string_view(value):std::string_view{};
        }();
        static const std::string_view arm_lg_mode=[] {
            const auto* value=std::getenv("AIOI_TEST_ARM_LG_NATIVE_SLICES");
            return value?std::string_view(value):std::string_view{};
        }();
        const bool arm_slices=model_fit_workers>1 && frontier && (!candidate_order || nni_candidate) && shared_root &&
            !block_patterns && !MemoryBudget::current() && substitution.free_rate &&
            cats==4 && sites>=128 && taxa.size()>=4096;
        arm_dna_slices=arm_slices && arm_dna_mode!="off" && substitution.states==4;
        arm_lg_slices=arm_slices && arm_lg_mode!="off" && substitution.states==20 && order.size()>=5 &&
            (order.size()<=maximum_branch_rows || (order.size()<=96 && long_branch_rows_fit(tree,order)));
#elif AIOI_APPLE_ARM64_CLANG21_RELEASE && defined(AIOI_ORDERED_APPLE_TRANSITION)
        if(fit_threads_requested==8 && frontier && (!candidate_order || nni_candidate) && shared_root &&
           !block_patterns && !MemoryBudget::current() && substitution.free_rate &&
           cats==4 && sites>=128 && taxa.size()>=4096 && order.size()>=5) {
            const bool dna=substitution.states==4;
            const bool lg=eligible_cherry_model(substitution) && !cherry_storage() &&
                (order.size()<=maximum_branch_rows || (order.size()<=96 && long_branch_rows_fit(tree,order)));
            if(dna || lg) {
                std::uint64_t fp_control;
                __asm__("mrs %0, fpcr" : "=r"(fp_control));
                arm_dna_slices=dna && fp_control==0;
                arm_lg_slices=lg && fp_control==0;
            }
        }
#endif
        const bool dna_long=order.size()>maximum_branch_rows && substitution.states==4 &&
            (!profile_edge || arm_dna_slices) && parallel_frontier && (native_fixed_rows || arm_dna_slices) && shared_root &&
            substitution.free_rate && cats==4 && sites>=128 && !block_patterns && !MemoryBudget::current() &&
            bounded_observations && !compact_representative_offsets.empty() && model_fit_workers>1 &&
            long_dna_branch_rows_fit(tree,order,sites);
        // For medium trees with flat BEAGLE scaling, the edge profile
        // still needs its native changed rows. Give those sites the same
        // ordered pruning as a shared-root branch sweep, with a smaller team.
        const bool medium_profile=profile_edge && !candidate_order && frontier && share_requested &&
            !shared_root && !beagle_subtree_scales && taxa.size()>=400 && sites>=256;
        const auto sites_per_worker=arm_lg_slices?24u:arm_dna_slices?32u:64u;
        const auto requested_branch_workers=arm_lg_slices?fit_threads_requested:model_fit_workers;
        const auto branch_worker_limit=parallel_candidate||medium_profile
            ? BranchRescoreWorkers::primary_workers : arm_lg_slices?16u:8u;
        const unsigned workers=(native_fixed_rows || arm_dna_slices || arm_lg_slices) &&
            parallel_frontier && (shared_root || medium_profile) &&
            substitution.free_rate && cats==4 && (substitution.states==4||substitution.states==20) &&
            sites>=128 && !MemoryBudget::current() && order.size()>=5 &&
            (order.size()<=maximum_branch_rows || dna_long || arm_lg_slices ||
             (substitution.states==20 && !profile_edge && !block_patterns && bounded_observations && model_fit_workers>1 &&
              taxa.size()>=4096 && sites<=512 && eligible_cherry_model(substitution) &&
              long_branch_rows_fit(tree,order))) ?
            std::min({requested_branch_workers,static_cast<unsigned>(sites/sites_per_worker),branch_worker_limit}) : 1;
        bool parallel=workers>1;
        std::span<std::size_t> overflow_representatives;
        std::uint64_t pinned=0;
        if(parallel) {
            try {
                if(!branch_workers) branch_workers=std::make_unique<BranchRescoreWorkers>();
                branch_workers->prepare(branch_team(workers));
                branch_rows.clear();
                branch_rows.reserve(order.size());
                if(dna_long) overflow_representatives=branch_workers->prepare_overflow_representatives();
            } catch(const std::system_error&) {
                if(rescue_workers) throw;
                branch_workers.reset();
                parallel=false;
            } catch(const std::bad_alloc&) {
                if(rescue_workers) throw;
                branch_workers.reset();
                parallel=false;
            }
        }
        const bool dna_tip_masks=bounded_observations && substitution.states==4 &&
            sizeof(std::size_t)>=sizeof(std::uint64_t);
        if(auto* cherries=cherry_storage())
            prepare_native_rows<true>(tree,order,cats,sites,project,protein_projection,workers,parallel,pinned,dna_tip_masks,ancestor,cherries);
        else
            prepare_native_rows<false>(tree,order,cats,sites,project,protein_projection,workers,parallel,pinned,dna_tip_masks,ancestor,nullptr,overflow_representatives,arm_lg_slices,root);
        if(branch_matches(tree)) {
            native_branch_ready=true;
            if(defer) {
                std::erase_if(native_dirty,[&](NodeId id) {
                    if(native_keys[id]!=node_tokens[id]) return false;
                    native_marked[id]=0;
                    return true;
                });
            } else clean_branch(native_dirty,native_marked);
        }
    }
    template<bool packed>
    void prepare_native_rows(const Tree& tree,std::span<const NodeId> order,std::size_t cats,std::size_t sites,
                             bool project,[[maybe_unused]] bool protein_projection,unsigned workers,bool parallel,
                             std::uint64_t pinned,bool dna_tip_masks,std::optional<NodeId> ancestor,CherryStorage* cherries,
                             std::span<std::size_t> overflow_representatives={},[[maybe_unused]] bool preserve_observed_cherries=false,
                             BranchRescoreWorkers::Root* root=nullptr) {
        if constexpr (packed) {
            cherries->cherry_pending.clear();
            cherries->cherry_pins=0;
            cherries->cherry_last=cherry_slots;
        }
        auto child_row=[&](NodeId child) {
            auto* pins=parallel?&pinned:nullptr;
            if constexpr (packed) return partial_row(child,pins,cherries);
            else return dense_partial_row(child,pins);
        };
        const bool compact_classes=!packed && !compact_representative_offsets.empty();
        auto compact_representative_row=[&](NodeId id) {
            return std::span(compact_representative_storage).subspan(compact_representative_offsets[id],sites);
        };
        const bool flat_classes=(native_fixed_rows || ordered_arm_protein) && taxa.size()>=4096 && sites<=2048 &&
            (substitution.states==4 || substitution.states==20) && !MemoryBudget::current();
        std::size_t ancestors=order.size();
        for(auto id:order) {
            --ancestors;
            const auto& node=tree.nodes[id];
            if(id!=tree.root&&native_lengths[id]!=node.length.value_or(.1)) {
                timing_count(TimingCounter::native_matrices);
                const auto width=substitution.states*substitution.states;
                for(std::size_t cat=0;cat<substitution.rates.size();++cat)
                    copy_transition(node.length.value_or(.1)*substitution.rates[cat],native_matrices[id].subspan(cat*width,width));
                native_lengths[id]=node.length.value_or(.1);
            }
            if(incremental&&native_keys[id]==node_tokens[id]) continue;
            if(ancestor) {
                while(ancestor && branch_rank[*ancestor]<branch_rank[id])
                    ancestor=tree.nodes[*ancestor].parent;
                if(ancestor==id) continue;
            }
            timing_count(TimingCounter::native_partials);
            auto values=native_partials[id];auto scales=native_scales[id];
            const bool dna_repeats=shared_root && substitution.states==4 && substitution.free_rate && !MemoryBudget::current();
            const bool use_repeats=(dna_repeats || substitution.states==20 || (substitution.states==61 && !MemoryBudget::current())) && sites>=64;
            Key repeat_key{};
            if(use_repeats) {
                if(node.leaf()) repeat_key={0,dependencies[id][1],0,0,0};
                else repeat_key={1,native_representative_tokens[node.children[0]],native_representative_tokens[node.children[1]],0,0};
            }
            if(use_repeats && (!native_representative_tokens[id] || native_representative_keys[id]!=repeat_key)) {
            if(node.leaf()) {
                if(!dna_tip_masks || !compact_tip(id)) {
                    auto& representatives=native_representatives[id];
                    representatives.resize(sites);
                    std::unordered_map<std::uint64_t,std::size_t> first;
                    first.reserve(std::min(sites,std::size_t{256}));
                    for(std::size_t site=0;site<sites;++site) {
                        auto [it,added]=first.emplace(patterns.masks[site][dependencies[id][1]],site);
                        representatives[site]=it->second;
                    }
                }
            } else {
                const auto a=node.children[0],b=node.children[1];
                struct Pair {
                    std::size_t a,b;
                    bool operator==(const Pair&) const = default;
                };
                struct Hash {
                    std::size_t operator()(const Pair& p) const noexcept {
                        return p.a^(p.b+std::size_t{0x9e3779b9}+(p.a<<6)+(p.a>>2));
                    }
                };
                std::unordered_map<Pair,std::size_t,Hash> first;
                if(flat_classes) native_pattern_pairs.begin(sites);
                else first.reserve(sites);
                const auto representative=[&](std::size_t left,std::size_t right,std::size_t site) {
                    if(flat_classes) return native_pattern_pairs.first(left,right,site);
                    return first.try_emplace(Pair{left,right},site).first->second;
                };
                const bool masks_a=dna_tip_masks && compact_tip(a);
                const bool masks_b=dna_tip_masks && compact_tip(b);
                auto build_classes=[&](auto representatives,auto reps_a,auto reps_b) {
                    using Site=typename decltype(representatives)::value_type;
                    if(masks_a || masks_b) {
                        const auto taxon_a=dependencies[a][1],taxon_b=dependencies[b][1];
                        // Each key component uses a single representation across sites.
                        // Equal tip masks select the same first site as the old tip IDs.
                        for(std::size_t site=0;site<sites;++site) {
                            const std::size_t ra=masks_a?static_cast<std::size_t>(patterns.masks[site][taxon_a]):reps_a[site];
                            const std::size_t rb=masks_b?static_cast<std::size_t>(patterns.masks[site][taxon_b]):reps_b[site];
                            representatives[site]=static_cast<Site>(representative(ra,rb,site));
                        }
                    } else {
                        for(std::size_t site=0;site<sites;++site) {
                            representatives[site]=static_cast<Site>(representative(reps_a[site],reps_b[site],site));
                        }
                    }
                };
                if(compact_classes) {
                    const auto reps_a=masks_a?std::span<std::uint16_t>{}:compact_representative_row(a);
                    const auto reps_b=masks_b?std::span<std::uint16_t>{}:compact_representative_row(b);
                    build_classes(compact_representative_row(id),reps_a,reps_b);
                } else {
                    auto& wide=native_representatives[id];
                    wide.resize(sites);
                    build_classes(std::span(wide),std::span(native_representatives[a]),std::span(native_representatives[b]));
                }
            }
            // Repeat classes depend on masks/topology, not lengths or model.
            native_representative_keys[id]=repeat_key;
            native_representative_tokens[id]=fresh_token();
            }
            if(compact_tip(id)) {
                if(bounded_observations) {native_keys[id]=node_tokens[id];continue;}
                const auto states=substitution.states;
                const auto taxon=dependencies[id][1];
                // This compact row holds only observation masks. Its transition
                // matrix above still follows the current branch length and model.
                if(compact_row_taxon[id]==taxon) {
                    native_keys[id]=node_tokens[id];
                    continue;
                }
                for(std::size_t site=0;site<sites;++site) {
                    const auto mask=patterns.masks[site][taxon];
                    for(unsigned state=0;state<states;++state)
                        values[site*states+state]=(mask&(std::uint64_t{1}<<state))?1:0;
                }
                compact_row_taxon[id]=taxon;
                native_keys[id]=node_tokens[id];
                continue;
            }
            bool detached=false;
            if constexpr (packed) {
                detached=cherries->cherry_rows[id].detached;
                if(detached) values=cherry_destination(*cherries,tree,id,parallel);
            }
            std::span<const std::size_t> representatives;
            if(use_repeats) {
                if(compact_classes) {
                    const auto compact=compact_representative_row(id);
                    if(parallel && branch_rows.size()>=maximum_branch_rows) {
                        // Each descriptor borrows its own immutable slice until dispatch completes.
                        const auto start=(branch_rows.size()-maximum_branch_rows)*sites;
                        auto scratch=overflow_representatives.subspan(start,sites);
                        std::copy(compact.begin(),compact.end(),scratch.begin());
                        representatives=scratch;
                    } else {
                        auto& scratch=parallel?branch_representative_scratch[branch_rows.size()]:scalar_representative_scratch;
                        scratch.assign(compact.begin(),compact.end());
                        representatives=scratch;
                    }
                } else representatives=native_representatives[id];
            }
            std::span<const double> left_child,right_child;
            if(node.children.size()==2) {
                left_child=child_row(node.children[0]);
                right_child=child_row(node.children[1]);
            }
            auto append_branch_row=[&](unsigned stable,bool store,std::span<double> projected) {
                const auto a=node.children[0],b=node.children[1];
                branch_rows.push_back({values,scales,{left_child,right_child},{native_scales[a],native_scales[b]},
                                       {native_matrices[a],native_matrices[b]},{compact_tip(a),compact_tip(b)},
                                       representatives,
                                       projected,stable,store});
            };
            if(project && ancestors<branch_projections.size() && node.children.size()==2 &&
               !(tree.nodes[node.children[0]].leaf() && tree.nodes[node.children[1]].leaf())) {
                const auto a=node.children[0],b=node.children[1];
                auto& slot=branch_projections[ancestors];
                const std::array<BranchProjection::ChildKey,2> keys{{
                    {node_tokens[a],std::bit_cast<std::uint64_t>(native_lengths[a])},
                    {node_tokens[b],std::bit_cast<std::uint64_t>(native_lengths[b])}}};
                unsigned stable=2;
                if(slot.parent==id && slot.model==model_token && slot.classes==native_representative_tokens[id]) {
                    if(keys[0]==slot.children[0]) stable=0;
                    else if(keys[1]==slot.children[1]) stable=1;
                }
                const bool store=slot.side!=stable;
                slot.parent=id;slot.model=model_token;slot.classes=native_representative_tokens[id];
                slot.children=keys;slot.side=stable;
                if(stable<2) {
                    slot.projected.resize(sites*cats*substitution.states);
                    if(parallel) append_branch_row(stable,store,slot.projected);
#if defined(AIOI_NATIVE_AVX20_ENABLED) && AIOI_NATIVE_AVX20_ENABLED
                    else if(protein_projection)
                        protein_branch_rows(values,scales,{left_child,right_child},{native_scales[a],native_scales[b]},
                            {native_matrices[a],native_matrices[b]},{compact_tip(a),compact_tip(b)},substitution.rates,
                            representatives,
                            stable,store,slot.projected,0,sites);
#endif
                    else dna_branch_rows(values,scales,{left_child,right_child},{native_scales[a],native_scales[b]},
                                    {native_matrices[a],native_matrices[b]},{compact_tip(a),compact_tip(b)},
                                    substitution.rates,representatives,stable,store,slot.projected);
                    if constexpr (packed) {if(detached && !parallel) commit_cherry(*cherries,id);}
                    native_keys[id]=node_tokens[id];
                    continue;
                }
            }
            // Keep observed cherries on the original one-hot shortcut. Work
            // on a non-cherry row is independent across contiguous site slices.
            if(parallel && node.children.size()==2 &&
               (!preserve_observed_cherries || !(tree.nodes[node.children[0]].leaf() && tree.nodes[node.children[1]].leaf()))) {
                append_branch_row(2,false,{});
                native_keys[id]=node_tokens[id];
                continue;
            }
            // Internal rows write every state and set each scale from the
            // children, including rows copied from a site representative.
            // Expanded tips also overwrite every state, with zero log scales.
            if(node.leaf()) std::fill(scales.begin(),scales.end(),0.0);
#if AIOI_APPLE_ARM64_CLANG21_RELEASE && !defined(__FAST_MATH__)
#if defined(AIOI_ORDERED_APPLE_TRANSITION) || (__has_feature(address_sanitizer) && __has_feature(undefined_behavior_sanitizer))
            if(shared_root && substitution.free_rate && substitution.states==20 &&
               !MemoryBudget::current() && node.children.size()==2 &&
               !(tree.nodes[node.children[0]].leaf() && tree.nodes[node.children[1]].leaf())) {
                const auto a=node.children[0],c=node.children[1];
                for(std::size_t cat=0;cat<cats;++cat)
                    native_inside_rows<20,true>(values.data(),scales.data(),
                        left_child.data(),native_scales[a].data(),
                        right_child.data(),native_scales[c].data(),
                        native_matrices[a].data()+cat*400,native_matrices[c].data()+cat*400,
                        sites,cats,cat,substitution.rates[cat]==0,use_repeats?representatives.data():nullptr,
                        compact_tip(a),compact_tip(c));
                native_keys[id]=node_tokens[id];continue;
            }
#endif
#endif
            if(!native_fixed_rows || (substitution.states!=4 && substitution.states!=20)) {
            for(std::size_t site=0;site<sites;++site) for(std::size_t cat=0;cat<cats;++cat) {
                const auto k=site*cats+cat,offset=k*substitution.states;
                if(use_repeats && representatives[site]!=site) {
                    const auto source=representatives[site]*cats+cat;
                    if(dna_repeats) {
                        // At the first category, the whole repeated DNA site is contiguous.
                        std::copy_n(values.data()+source*4,cats*4,values.data()+offset);
                        std::copy_n(scales.data()+source,cats,scales.data()+k);
                        break;
                    }
                    std::copy_n(values.data()+source*substitution.states,substitution.states,values.data()+offset);scales[k]=scales[source];continue;
                }
                if(node.leaf()) {auto mask=patterns.masks[site][dependencies[id][1]];for(unsigned i=0;i<substitution.states;++i) values[offset+i]=(mask&(std::uint64_t{1}<<i))?1:0;}
                else {
                    if(node.children.size()!=2) unsupported("Edge likelihood requires binary tree");
                    const auto a=node.children[0],b=node.children[1];scales[k]=native_scales[a][k]+native_scales[b][k];
                    const auto a_offset=(compact_tip(a)?site:k)*substitution.states;
                    const auto b_offset=(compact_tip(b)?site:k)*substitution.states;
                    double maximum=0;
                    if(substitution.rates[cat]==0) {
                        for(unsigned i=0;i<substitution.states;++i) {const double value=left_child[a_offset+i]*right_child[b_offset+i];values[offset+i]=value;maximum=std::max(maximum,value);}
                    } else if((substitution.states==61 || (shared_root && substitution.states==20 && substitution.free_rate))
                              && tree.nodes[a].leaf() && tree.nodes[b].leaf()
                              && std::has_single_bit(patterns.masks[site][dependencies[a][1]])
                              && std::has_single_bit(patterns.masks[site][dependencies[b][1]])) {
                        const auto left=static_cast<std::size_t>(std::countr_zero(patterns.masks[site][dependencies[a][1]]));
                        const auto right=static_cast<std::size_t>(std::countr_zero(patterns.masks[site][dependencies[b][1]]));
                        const auto states=substitution.states;
                        for(std::size_t i=0;i<states;++i) {
                            const auto row=(cat*states+i)*states;
                            const double value=(native_matrices[a][row+left]+0.0)*(native_matrices[b][row+right]+0.0);
                            values[offset+i]=value;maximum=std::max(maximum,value);
                        }
                    } else if(substitution.states==4) {
                        for(unsigned i=0;i<4;++i) {double x=0,y=0;for(unsigned j=0;j<4;++j) {x+=native_matrices[a][cat*16+i*4+j]*left_child[a_offset+j];y+=native_matrices[b][cat*16+i*4+j]*right_child[b_offset+j];}values[offset+i]=x*y;maximum=std::max(maximum,x*y);}
                    } else {
                        for(unsigned i=0;i<substitution.states;++i) {double x=0,y=0;for(unsigned j=0;j<substitution.states;++j) {x+=native_matrices[a][cat*(substitution.states*substitution.states)+i*substitution.states+j]*left_child[a_offset+j];y+=native_matrices[b][cat*(substitution.states*substitution.states)+i*substitution.states+j]*right_child[b_offset+j];}values[offset+i]=x*y;maximum=std::max(maximum,x*y);}
                    }
                    if(maximum>0) {for(unsigned i=0;i<substitution.states;++i) values[offset+i]/=maximum;scales[k]+=std::log(maximum);}else scales[k]=-std::numeric_limits<double>::infinity();
                }
            }
            } else {
            if(node.leaf()) {
                for(std::size_t site=0;site<sites;++site) for(std::size_t cat=0;cat<cats;++cat) {
                    const auto offset=(site*cats+cat)*substitution.states;
                    auto mask=patterns.masks[site][dependencies[id][1]];
                    for(unsigned i=0;i<substitution.states;++i) values[offset+i]=(mask&(std::uint64_t{1}<<i))?1:0;
                }
            } else {
                if(node.children.size()!=2) unsupported("Edge likelihood requires binary tree");
                const auto a=node.children[0],c=node.children[1];
                for(std::size_t cat=0;cat<cats;++cat) {
                    auto kernel=substitution.states==20?native_inside_rows<20>:native_inside_rows<4>;
#if defined(AIOI_NATIVE_AVX20_ENABLED) && AIOI_NATIVE_AVX20_ENABLED
                    if(substitution.states==20 && native_avx20_available()) kernel=native_inside_avx20;
#endif
                    kernel(values.data(),scales.data(),left_child.data(),native_scales[a].data(),
                           right_child.data(),native_scales[c].data(),
                           native_matrices[a].data()+cat*substitution.states*substitution.states,
                           native_matrices[c].data()+cat*substitution.states*substitution.states,
                           sites,cats,cat,substitution.rates[cat]==0,use_repeats?representatives.data():nullptr,
                           compact_tip(a),compact_tip(c),0);
                }
            }
            }
            if constexpr (packed) {if(detached) commit_cherry(*cherries,id);}
            native_keys[id]=node_tokens[id];
        }
        if(parallel && !branch_rows.empty()) {
            if(root && (workers!=8 || !branch_workers->ordered_workers() ||
                        branch_rows.back().output.data()!=native_partials[tree.root].data())) root=nullptr;
            branch_workers->dispatch(workers,substitution.states,substitution.rates,sites,branch_rows,nullptr,root);
            if constexpr (packed) {
                branch_workers->forget_rows();
                branch_rows.clear();
                for(auto id:cherries->cherry_pending) commit_cherry(*cherries,id);
                cherries->cherry_pending.clear();
                cherries->cherry_pins=0;
                cherries->cherry_last=cherry_slots;
            }
            if(!overflow_representatives.empty()) {
                branch_workers->forget_rows();
                branch_rows.clear();
            }
            const auto used=branch_team(workers);
            branch_rescore_workers_used=std::max(branch_rescore_workers_used,used);
            if(auto* timing=TimingSession::current()) timing->note_concurrency(used);
        }
    }
    double normalize(double* values) const {
        const double maximum=*std::max_element(values,values+substitution.states);
        if(maximum==0) return -std::numeric_limits<double>::infinity();
        for(unsigned i=0;i<substitution.states;++i) values[i]/=maximum;
        return std::log(maximum);
    }
    void root_message(NodeId root) {
        auto& m=incoming[root];const Key key{model_token,0,0,0,1};
        if(m.token&&m.key==key) return;
        const auto size=patterns.masks.size()*substitution.rates.size();
        m.values.resize(size*substitution.states);m.scales.assign(size,0);
        for(std::size_t k=0;k<size;++k) std::copy_n(substitution.frequencies.data(),substitution.states,m.values.data()+k*substitution.states);
        m.key=key;m.token=fresh_token();
    }
    bool flat_branch_messages(const Tree& tree,std::size_t sites) const {
        return branch_tree==&tree && compact_native_tips && !shared_root && !beagle_subtree_scales &&
            !block_patterns && !MemoryBudget::current() && sites>=64 && substitution.free_rate &&
            substitution.rates.size()==4 && ordered_scale_group_environment();
    }
    bool use_arm_outside(const Tree& tree,std::size_t sites) const {
#if AIOI_ARM_NATIVE_BRANCH_SLICES
        return branch_tree==&tree && incremental && shared_root && !block_patterns && !MemoryBudget::current() &&
            fit_threads_requested==8 && sites>=128 && taxa.size()>=4096 && substitution.free_rate &&
            substitution.rates.size()==4 && (substitution.states==4 || eligible_cherry_model(substitution)) &&
            ordered_scale_group_environment();
#elif AIOI_APPLE_ARM64_CLANG21_RELEASE && AIOI_ORDERED_R4
        return substitution.states==4 && flat_branch_messages(tree,sites);
#else
        (void)tree;
        (void)sites;
        return false;
#endif
    }
    bool use_apple_lg_outside(const Tree& tree,std::size_t sites) const {
#if AIOI_APPLE_ARM64_CLANG21_RELEASE && defined(AIOI_ORDERED_APPLE_TRANSITION)
        if(flat_branch_messages(tree,sites)) return eligible_cherry_model(substitution);
        if(branch_tree!=&tree || !shared_root || fit_threads_requested!=8 || sites<128 || taxa.size()<4096 ||
           block_patterns || MemoryBudget::current() || !eligible_cherry_model(substitution)) return false;
        std::uint64_t fp_control;
        __asm__("mrs %0, fpcr" : "=r"(fp_control));
        return fp_control==0;
#else
        (void)tree;
        (void)sites;
        return false;
#endif
    }
    bool prepare_outside_path(std::size_t sites,std::size_t edges) {
#if (AIOI_X86_DNA_BRANCH_ROWS_AVX && __GNUC__ == 13) || \
    (AIOI_APPLE_ARM64_CLANG21_RELEASE && defined(AIOI_ORDERED_APPLE_TRANSITION) && !defined(__FAST_MATH__))
        // At most one pinned sibling per edge plus the final tip. Never
        // borrow a packed cherry or retain an evictable row across calls.
        static_assert(OutsidePath::max_edges+1<=observation_slots);
        const bool dna=substitution.states==4;
        if(fit_threads_requested!=8 || !shared_root || taxa.size()<4096 || sites<=512 || sites>2048 ||
           edges>OutsidePath::max_edges || cherry_storage() || !bounded_observations ||
           (dna ? !AIOI_ORDERED_R4 || substitution.weights.size()!=4 ||
                  !std::ranges::all_of(substitution.weights,[](double w){return w>0;})
                : !eligible_cherry_model(substitution)) || detail::CpuBudget::cpu_limited() ||
           !ordered_scale_group_environment() ||
           !std::ranges::all_of(substitution.rates,[](double rate){return rate>0;})) return false;
#if AIOI_X86_DNA_BRANCH_ROWS_AVX
        if(!native_avx20_available()) return false;
#endif
        if constexpr(OutsidePath::workers==1) return true;
        try {
            if(!branch_workers) branch_workers=std::make_unique<BranchRescoreWorkers>();
            branch_workers->prepare(branch_team(OutsidePath::workers));
            return branch_workers->ordered_workers();
        } catch(const std::system_error&) {
            if(rescue_workers) throw;
            branch_workers.reset();
        } catch(const std::bad_alloc&) {
            if(rescue_workers) throw;
            branch_workers.reset();
        }
#else
        (void)sites;
        (void)edges;
#endif
        return false;
    }
    const std::size_t* outside_classes(NodeId id) const {
        if(!compact_representative_offsets.empty()) return nullptr;
        const auto& reps=native_representatives[id];
        return native_representative_tokens[id] && reps.size()==patterns.masks.size()?reps.data():nullptr;
    }
    void sibling_message(const Tree& tree,NodeId child,NodeId parent_slot,NodeId child_slot,OutsidePath* batch) {
        const auto parent=*tree.nodes[child].parent;
        const auto sibling=tree.nodes[parent].children[tree.nodes[parent].children[0]==child?1:0];
        const auto& source=incoming[parent_slot];auto& m=outgoing[child_slot];
        const Key key{source.token,node_tokens[sibling],std::bit_cast<std::uint64_t>(tree.nodes[sibling].length.value_or(.1)),0,2};
        if(m.token&&m.key==key) {timing_count(TimingCounter::outside_reused);return;}
        const auto cats=substitution.rates.size(),sites=patterns.masks.size();
        m.values.resize(sites*cats*substitution.states);m.scales.resize(sites*cats);
        const auto sibling_row=partial_row(sibling,batch?&batch->pinned:nullptr);
        if(batch) {
            batch->steps[batch->count++]={m.values.data(),m.scales.data(),source.values.data(),source.scales.data(),
                native_matrices[sibling].data(),sibling_row.data(),native_scales[sibling].data(),
                outside_classes(sibling),compact_tip(sibling)};
            m.key=key;m.token=fresh_token();timing_count(TimingCounter::outside_messages);
            return;
        }
        const bool sibling_tip=compact_tip(sibling);
        const bool arm_rows=use_arm_outside(tree,sites);
        // A protein tip already has a direct one-hot column lookup.
        const bool fixed_rows=native_fixed_rows ||
            (arm_rows && (substitution.states==4 || !tree.nodes[sibling].leaf()));
        std::span<const std::size_t> apple_representatives;
        if(!tree.nodes[sibling].leaf() && use_apple_lg_outside(tree,sites) && native_representative_tokens[sibling]) {
            const auto& reps=native_representatives[sibling];
            if(reps.size()==sites) {
                std::size_t unique=0;
                for(std::size_t site=0;site<sites;++site) unique+=reps[site]==site;
                if(unique<=sites/2) apple_representatives=reps;
            }
        }
        if(!apple_representatives.empty()) {
            for(std::size_t cat=0;cat<cats;++cat) {
                const auto* matrix=native_matrices[sibling].data()+cat*400;
                if(substitution.rates[cat]==0)
                    native_sibling_rows<20>(m.values.data(),m.scales.data(),source.values.data(),source.scales.data(),
                        sibling_row.data(),native_scales[sibling].data(),matrix,sites,cats,cat,true,false);
                else
                    native_lg_sibling_repeat_rows<true>(m.values.data(),m.scales.data(),source.values.data(),source.scales.data(),
                        sibling_row.data(),native_scales[sibling].data(),matrix,apple_representatives,cat,false);
            }
        } else if(!fixed_rows || (substitution.states!=4 && substitution.states!=20)) {
            const auto states=substitution.states;
            const bool observed_sibling=(states==20||states==61)&&tree.nodes[sibling].leaf();
            for(std::size_t site=0;site<sites;++site) {
                std::size_t observed=states;
                if(observed_sibling) {
                    const auto mask=patterns.masks[site][dependencies[sibling][1]];
                    if(std::has_single_bit(mask)) observed=static_cast<std::size_t>(std::countr_zero(mask));
                }
                for(std::size_t cat=0;cat<cats;++cat) {
                    const auto k=site*cats+cat,offset=k*states;
                    const auto sibling_offset=(sibling_tip?site:k)*states;
                    const auto* matrix=native_matrices[sibling].data()+cat*states*states;
                    if(substitution.rates[cat]==0) {
                        for(unsigned i=0;i<states;++i) m.values[offset+i]=source.values[offset+i]*sibling_row[sibling_offset+i];
                    } else if(observed<states) {
                        // The original sum begins at positive zero and the tip is one-hot.
                        for(unsigned i=0;i<states;++i) m.values[offset+i]=source.values[offset+i]*(matrix[i*states+observed]+0.0);
                    } else {
                        for(unsigned i=0;i<states;++i) {
                            double value=0;
                            for(unsigned j=0;j<states;++j) value+=matrix[i*states+j]*sibling_row[sibling_offset+j];
                            m.values[offset+i]=source.values[offset+i]*value;
                        }
                    }
                    // Preserve the original two additions and normalization order.
                    m.scales[k]=source.scales[k];m.scales[k]+=native_scales[sibling][k]+normalize(m.values.data()+offset);
                }
            }
        } else {
        std::span<const std::size_t> sibling_representatives;
#if defined(__linux__) && defined(__x86_64__) && defined(__GNUC__) && !defined(__clang__)
        const bool reuse_rows=branch_tree==&tree && shared_root && !block_patterns && !MemoryBudget::current() &&
            incremental && model_fit_supports_eight && patterns.taxa.size()==10000 && sites==472 &&
            eligible_cherry_model(substitution);
#else
        const bool reuse_rows=arm_rows && substitution.states==20;
#endif
        if(reuse_rows && native_representative_tokens[sibling] && native_representatives[sibling].size()==sites) {
            const auto& reps=native_representatives[sibling];
            std::size_t unique=0;
            for(std::size_t site=0;site<sites;++site) unique+=reps[site]==site;
            if(unique<=sites/2) sibling_representatives=reps;
        }
        for(std::size_t cat=0;cat<cats;++cat) {
            const auto* matrix=native_matrices[sibling].data()+cat*substitution.states*substitution.states;
            if(!sibling_representatives.empty() && substitution.rates[cat]!=0) {
                native_lg_sibling_repeat_rows(m.values.data(),m.scales.data(),source.values.data(),source.scales.data(),
                                              sibling_row.data(),native_scales[sibling].data(),matrix,
                                              sibling_representatives,cat,sibling_tip);
            } else {
                auto kernel=substitution.states==20?native_sibling_rows<20>:native_sibling_rows<4>;
                kernel(m.values.data(),m.scales.data(),source.values.data(),source.scales.data(),
                       sibling_row.data(),native_scales[sibling].data(),matrix,
                       sites,cats,cat,substitution.rates[cat]==0,sibling_tip);
            }
        }
        }
        m.key=key;m.token=fresh_token();timing_count(TimingCounter::outside_messages);
    }
    void propagated_message(const Tree& tree,NodeId child,NodeId slot,OutsidePath* batch) {
        const auto& source=outgoing[slot];auto& m=incoming[slot];
        const Key key{source.token,std::bit_cast<std::uint64_t>(tree.nodes[child].length.value_or(.1)),0,0,3};
        if(m.token&&m.key==key) {timing_count(TimingCounter::outside_reused);return;}
        const auto cats=substitution.rates.size(),sites=patterns.masks.size();
        if(batch) {
            m.values.resize(sites*cats*substitution.states);m.scales.resize(sites*cats);
            batch->steps[batch->count++]={m.values.data(),m.scales.data(),source.values.data(),source.scales.data(),
                native_matrices[child].data(),nullptr,nullptr,nullptr,false};
            m.key=key;m.token=fresh_token();timing_count(TimingCounter::outside_messages);
            return;
        }
        const bool fixed_propagation=use_apple_lg_outside(tree,sites) || use_arm_outside(tree,sites);
        if(fixed_propagation) m.values.resize(sites*cats*substitution.states);
        else m.values.assign(sites*cats*substitution.states,0);
        m.scales.resize(sites*cats);
        if(!fixed_propagation && (!native_fixed_rows || (substitution.states!=4 && substitution.states!=20))) {
        if(substitution.states==20) {
            for(std::size_t site=0;site<sites;++site) for(std::size_t cat=0;cat<cats;++cat) {
                const auto k=site*cats+cat,offset=k*20;
                // Traverse contiguous rows while preserving every output's ascending-input sum.
                if(substitution.rates[cat]==0) std::copy_n(source.values.data()+offset,20,m.values.data()+offset);
                else for(unsigned i=0;i<20;++i) for(unsigned j=0;j<20;++j) m.values[offset+j]+=source.values[offset+i]*native_matrices[child][cat*400+i*20+j];
                m.scales[k]=source.scales[k];m.scales[k]+=normalize(m.values.data()+offset);
            }
        } else {
            for(std::size_t site=0;site<sites;++site) for(std::size_t cat=0;cat<cats;++cat) {
                const auto k=site*cats+cat,offset=k*substitution.states;
                if(substitution.rates[cat]==0) std::copy_n(source.values.data()+offset,substitution.states,m.values.data()+offset);
                else for(unsigned j=0;j<substitution.states;++j) for(unsigned i=0;i<substitution.states;++i) m.values[offset+j]+=source.values[offset+i]*native_matrices[child][cat*(substitution.states*substitution.states)+i*substitution.states+j];
                m.scales[k]=source.scales[k];m.scales[k]+=normalize(m.values.data()+offset);
            }
        }
        } else {
        for(std::size_t cat=0;cat<cats;++cat) {
            auto kernel=substitution.states==20?native_propagated_rows<20>:native_propagated_rows<4>;
            kernel(m.values.data(),m.scales.data(),source.values.data(),source.scales.data(),
                   native_matrices[child].data()+cat*substitution.states*substitution.states,
                   sites,cats,cat,substitution.rates[cat]==0);
        }
        }
        m.key=key;m.token=fresh_token();timing_count(TimingCounter::outside_messages);
    }
    Impl(Patterns p,Substitution s,bool cache,bool share,std::size_t maximum_block,
         std::shared_ptr<const FixedRootPartials> plan={},bool private_band=false,
         std::shared_ptr<const FixedRootMatrixIds> matrix_plan={},bool row_pad=false,
         bool lg_row_pad=false,bool lg_nni_row_pad=false)
        :Impl(std::make_shared<Patterns>(std::move(p)),std::move(s),cache,share,maximum_block,
              std::move(plan),private_band,std::move(matrix_plan),row_pad,lg_row_pad,lg_nni_row_pad) {}
    Impl(std::shared_ptr<Patterns> p,Substitution s,bool cache,bool share,std::size_t maximum_block,
         std::shared_ptr<const FixedRootPartials> plan={},bool private_band=false,
         std::shared_ptr<const FixedRootMatrixIds> matrix_plan={},bool row_pad=false,
         bool lg_row_pad=false,bool lg_nni_row_pad=false,bool compact_trial=false):pattern_storage(std::move(p)),patterns(*pattern_storage),substitution(std::move(s)),
        fixed_root(std::move(plan)),fixed_matrices(std::move(matrix_plan)),private_fit_band(private_band),private_nni_row_pad(row_pad),private_lg_row_pad(lg_row_pad),private_lg_nni_row_pad(lg_nni_row_pad),incremental(cache),
        // A private compact trial uses only native partials. It never needs
        // a second full-tree BEAGLE allocation or a concurrent backend install.
        shared_root(cache && share && (compact_trial || patterns.taxa.size()>=1000)),share_requested(share),
        // The native edge profile can share tip masks across categories
        // even when BEAGLE still verifies the root with flat scale factors.
        compact_native_tips(!MemoryBudget::current() && (shared_root ? substitution.rates.size()>1 :
            cache && share && !maximum_block && patterns.taxa.size()>=32 && substitution.free_rate &&
            substitution.rates.size()==4 && (substitution.states==4 || substitution.states==20))),
        beagle_subtree_scales(compact_native_tips && !shared_root && patterns.taxa.size()>=500),
        cache_root_scale_groups(cache && !share && !fixed_root && !maximum_block && !MemoryBudget::current() &&
                                patterns.taxa.size()>=4096 && patterns.weights.size()>=128 &&
                                substitution.rates.size()==4 &&
                                (substitution.states==4 || (substitution.states==20 &&
                                 std::ranges::equal(substitution.empirical_exchangeabilities,detail::lg_exchangeabilities))) &&
                                ordered_scale_group_environment()) {
        model_token=fresh_token();
        for(std::size_t i=0;i<patterns.taxa.size();++i) taxa[patterns.taxa[i]]=i;
        if(maximum_block&&maximum_block<patterns.masks.size()) {block_patterns=maximum_block;backend="site-blocked-CPU-double";}
        else if(shared_root) backend="aioi-native-double-shared";
        else initialize_backend();
    }
    SequenceLikelihood& load_block(std::size_t begin) {
        if(block&&block_begin==begin) return *block;
        if(const auto* budget=MemoryBudget::current()) budget->check();
        const auto end=begin+std::min(block_patterns,patterns.masks.size()-begin);
        if(block&&block->impl_->pattern_storage.use_count()==1&&block->impl_->patterns.masks.size()==end-begin) {
            auto& worker=*block->impl_;
            auto& selected=*worker.pattern_storage;
            for(std::size_t i=begin;i<end;++i)
                std::copy(patterns.masks[i].begin(),patterns.masks[i].end(),selected.masks[i-begin].begin());
            std::copy(patterns.weights.begin()+static_cast<std::ptrdiff_t>(begin),patterns.weights.begin()+static_cast<std::ptrdiff_t>(end),selected.weights.begin());
            const auto compact=worker.compact_policy();
            // BEAGLE's compact-tip storage layout is fixed at construction.
            // Rebuild when ambiguity changes that layout, keeping its exact
            // kernel and arithmetic. Equal layouts can reuse all allocations.
            if(worker.handle<0||compact==worker.compact_tips) {
                if(worker.handle>=0) worker.set_pattern_data(compact);
                worker.candidate_owner.reset();worker.end_branch();
                std::fill(worker.node_tokens.begin(),worker.node_tokens.end(),0);
                std::fill(worker.native_keys.begin(),worker.native_keys.end(),0);
                std::fill(worker.beagle_keys.begin(),worker.beagle_keys.end(),0);
                std::fill(worker.native_representative_tokens.begin(),worker.native_representative_tokens.end(),0);
                std::fill(worker.compact_row_taxon.begin(),worker.compact_row_taxon.end(),std::numeric_limits<std::size_t>::max());
                for(auto* messages:{&worker.incoming,&worker.outgoing})
                    for(auto& message:*messages) {message.key={};message.token=0;}
                // Matrices and eigensystem bases depend on the model/lengths,
                // not the site block. Every pattern-dependent value above is
                // invalidated before publishing the new block certificate.
                block_begin=begin;return *block;
            }
        }
        // Destroy the previous workspace before building a different shape.
        block.reset();
        Patterns part;part.taxa=patterns.taxa;
        part.masks.assign(patterns.masks.begin()+static_cast<std::ptrdiff_t>(begin),patterns.masks.begin()+static_cast<std::ptrdiff_t>(end));
        part.weights.assign(patterns.weights.begin()+static_cast<std::ptrdiff_t>(begin),patterns.weights.begin()+static_cast<std::ptrdiff_t>(end));
        block=std::unique_ptr<SequenceLikelihood>(new SequenceLikelihood(std::make_unique<Impl>(std::move(part),substitution,incremental,share_requested,0)));
        block->impl_->bank_allowed=false;
        block_begin=begin;backend="site-blocked:"+block->backend();return *block;
    }
    std::vector<unsigned char> compact_policy() const {
        std::vector<unsigned char> compact(patterns.taxa.size(),0);
#if AIOI_ENABLE_COMPACT_TIPS
        if(private_nni_row_pad || private_lg_row_pad || private_lg_nni_row_pad) {
            const auto full=(std::uint64_t{1}<<substitution.states)-1;
            for(std::size_t tip=0;tip<compact.size();++tip) {
                unsigned char kind=1;
                for(const auto& column:patterns.masks) {
                    const auto mask=column[tip];
                    if(mask==full) kind=2;
                    else if(mask>full || !std::has_single_bit(mask)) {
                        if(private_lg_row_pad || private_lg_nni_row_pad)
                            throw LgFitRowPadRefusal("Private LG row padding requires singleton or missing tips");
                        throw Error(ExitCode::resource,"Private NNI row padding requires singleton or missing tips");
                    }
                }
                compact[tip]=kind;
            }
            return compact;
        }
        for(std::size_t tip=0;tip<compact.size();++tip) {
            compact[tip]=std::all_of(patterns.masks.begin(),patterns.masks.end(),[&](const auto& column) {
                const auto mask=column[tip];
                return std::has_single_bit(mask)&&static_cast<std::size_t>(std::countr_zero(mask))<substitution.states;
            });
        }
#endif
        return compact;
    }
    void set_pattern_data(const std::vector<unsigned char>& compact) {
        for(std::size_t tip=0;tip<compact.size();++tip) {
            if(compact[tip]) {
                std::vector<int> states(patterns.masks.size());
                for(std::size_t site=0;site<states.size();++site) {
                    const auto mask=patterns.masks[site][tip];
                    states[site]=compact[tip]==2 && mask==((std::uint64_t{1}<<substitution.states)-1) ?
                    static_cast<int>(substitution.states) : std::countr_zero(mask);
                }
                checked(beagleSetTipStates(handle,static_cast<int>(tip),states.data()),"compact tip states");
            } else {
                std::vector<double> partial(patterns.masks.size()*substitution.states);
                for(std::size_t site=0;site<patterns.masks.size();++site) for(std::size_t state=0;state<substitution.states;++state)
                    partial[site*substitution.states+state]=(patterns.masks[site][tip]&(std::uint64_t{1}<<state))?1:0;
                checked(beagleSetTipPartials(handle,static_cast<int>(tip),partial.data()),"tip partials");
            }
        }
        compact_root_pending=compact;
        checked(beagleSetPatternWeights(handle,patterns.weights.data()),"pattern weights");
    }
    void initialize_backend() {
        if(handle>=0) return;
        const int tips=static_cast<int>(patterns.taxa.size());
        auto compact=compact_policy();
        const int compact_count=static_cast<int>(std::count_if(compact.begin(),compact.end(),[](auto kind) {return kind!=0;}));
        BeagleInstanceDetails info{};
        const long flags=BEAGLE_FLAG_PROCESSOR_CPU|BEAGLE_FLAG_PRECISION_DOUBLE|BEAGLE_FLAG_THREADING_NONE|BEAGLE_FLAG_SCALING_MANUAL|BEAGLE_FLAG_SCALERS_LOG;
        // Ordinary owners retain full virtual capacity for stable partial IDs
        // on promotion. Only private bands with an immutable tree can allocate
        // less. Scale and tip IDs keep their existing layout.
        const int internal=fixed_root && private_fit_band ? fixed_root->capacity : std::max(1,tips-1);
        const int matrices=fixed_matrices?fixed_matrices->count:2*tips;
        const int groups=cache_root_scale_groups ?
            static_cast<int>((patterns.taxa.size()-1+root_scale_group_size-1)/root_scale_group_size) :
            static_cast<int>(group_root_scales(tips));
        const bool separate_scales=beagle_subtree_scales && (fixed_root || substitution.states==4);
        const int scale_buffers=separate_scales ? 2*tips-1 : tips+groups;
        handle=beagleCreateInstance(tips,tips+internal-compact_count,compact_count,static_cast<int>(substitution.states),static_cast<int>(patterns.masks.size()),1,matrices,static_cast<int>(substitution.rates.size()),scale_buffers,nullptr,0,flags,flags,&info);
        checked(handle,"create CPU double instance");
        const auto required=flags|BEAGLE_FLAG_COMPUTATION_SYNCH;
        const bool synchronous=(info.flags&required)==required && !(info.flags&BEAGLE_FLAG_COMPUTATION_ASYNCH);
        const std::string_view implementation=info.implName?info.implName:"";
        synchronous_cpu=synchronous;
        synchronous_scalar_dna=synchronous && implementation=="CPU-4State-Double";
#if AIOI_APPLE_ARM64_CLANG21_RELEASE && defined(AIOI_ORDERED_APPLE_TRANSITION) && !defined(__FAST_MATH__)
        const bool partitioned_backend=implementation=="CPU-Double" &&
            std::string_view(info.resourceName?info.resourceName:"")=="CPU (arm64)";
        synchronous_neon20=synchronous && partitioned_backend && has_neon20_partials(info.implName);
#elif defined(__linux__) && defined(__x86_64__) && defined(__GNUC__) && !defined(__clang__) && \
      __GNUC__==13 && AIOI_NATIVE_AVX20_ENABLED && defined(NDEBUG) && !defined(__FAST_MATH__)
        const bool partitioned_backend=implementation=="CPU-AVX20-Double";
#elif AIOI_ARM_NATIVE_BRANCH_SLICES
        const bool partitioned_backend=implementation=="CPU-Double" &&
            std::string_view(info.resourceName?info.resourceName:"")=="CPU (arm64)";
#else
        constexpr bool partitioned_backend=false;
#endif
        use_partitioned_candidate_pruning=partitioned_backend && cache_root_scale_groups && synchronous &&
            substitution.states==20 && substitution.free_rate &&
            patterns.taxa.size()>=8192 && patterns.weights.size()>=128 &&
            patterns.weights.size()<=(10'000*512)/patterns.taxa.size();
#if AIOI_X86_BEAGLE_SPR_RECHECKS || AIOI_ARM_NATIVE_BRANCH_SLICES || (AIOI_APPLE_ARM64_CLANG21_RELEASE && defined(AIOI_ORDERED_APPLE_TRANSITION) && !defined(__FAST_MATH__))
        // Single-model evaluations traverse the whole tree. Short branch
        // checks need more tip-pattern work to amortize eight site ranges.
        // Only the x86 SPR recheck path admits cached subtree scales here.
        const bool medium_cpu=share_requested && synchronous &&
            (synchronous_scalar_dna || partitioned_backend) && patterns.taxa.size()>=250 &&
            (patterns.taxa.size()<500 || (AIOI_X86_BEAGLE_SPR_RECHECKS && beagle_subtree_scales)) &&
            patterns.weights.size()>=256;
        constexpr std::size_t minimum_states=2'000'000;
        use_partitioned_medium_branches=medium_cpu && patterns.taxa.size()>=400 &&
            (!beagle_subtree_scales || substitution.states==20 || synchronous_scalar_dna) &&
            patterns.weights.size()>(minimum_states-1)/(patterns.taxa.size()*substitution.states);
#if AIOI_ARM_NATIVE_BRANCH_SLICES || AIOI_X86_BEAGLE_SPR_RECHECKS
        use_partitioned_medium_pruning=medium_cpu;
#else
        use_partitioned_medium_pruning=use_partitioned_medium_branches;
#endif
#endif
        bool recycled_protein=synchronous && implementation=="CPU-AVX20-Double";
#if AIOI_ENABLE_COMPACT_TIPS && (AIOI_ARM_NATIVE_BRANCH_SLICES || AIOI_APPLE_ARM64_CLANG21_RELEASE)
        recycled_protein=recycled_protein || (private_fit_band && synchronous &&
            substitution.states==20 && implementation=="CPU-Double" &&
            std::string_view(info.resourceName?info.resourceName:"")=="CPU (arm64)");
#endif
        if(fixed_root && !(substitution.states==4?synchronous_scalar_dna:recycled_protein)) {
            fixed_root.reset();
            fixed_matrices.reset();
            if(private_fit_band) {
                beagleFinalizeInstance(handle);handle=-1;
                if(private_lg_row_pad)
                    throw LgFitRowPadRefusal("Private LG row padding requires synchronous AVX20");
                if(substitution.states==4)
                    throw Error(ExitCode::resource,"Fixed GTR fit bands require synchronous scalar CPU resources");
                initialize_backend();return;
            }
        }
        try {
            if(!(info.flags&BEAGLE_FLAG_PROCESSOR_CPU)||!(info.flags&BEAGLE_FLAG_PRECISION_DOUBLE)) throw Error(ExitCode::numerical,"BEAGLE did not provide required CPU/double resource");
            backend=std::string(beagleGetVersion())+":"+info.resourceName+":"+info.implName;
            if(private_nni_row_pad) {
                row_pad_upload=synchronous_scalar_dna?aioi_beagle::find_row_pad(handle):nullptr;
                if(!row_pad_upload)
                    throw Error(ExitCode::resource,"Private NNI row padding requires the bundled scalar CPU backend");
            }
            if(private_lg_row_pad || private_lg_nni_row_pad) {
                row_pad_upload=synchronous && implementation=="CPU-AVX20-Double" &&
                    (fixed_root || private_lg_nni_row_pad)?aioi_beagle::find_row_pad(handle):nullptr;
                if(!row_pad_upload || !aioi_beagle::row_pad_environment())
                    throw LgFitRowPadRefusal("Private LG row padding requires the bundled AVX20 backend");
            }
            if(private_lg_row_pad) {
                lg_padded_matrices.assign(fixed_matrices?static_cast<std::size_t>(fixed_matrices->count):
                                          fixed_root->tree.nodes.size(),0);
                for(NodeId id=0;id<fixed_root->tree.nodes.size();++id) {
                    const auto& node=fixed_root->tree.nodes[id];
                    if(id!=fixed_root->tree.root && node.leaf() && compact[taxa.at(node.label)]==2)
                        lg_padded_matrices[static_cast<std::size_t>(transition_id(id))]=1;
                }
            }
            set_pattern_data(compact);compact_tips=std::move(compact);
            checked(beagleSetStateFrequencies(handle,0,substitution.frequencies.data()),"state frequencies");
            checked(beagleSetCategoryWeights(handle,0,substitution.weights.data()),"category weights");
        } catch(...) {beagleFinalizeInstance(handle);handle=-1;throw;}
    }
    void promote_fixed_root() {
        if(!fixed_root) return;
        // A private band cannot use stable IDs at this capacity. Let the
        // scoped caller join both workers and restore the ordinary owner.
        if(private_fit_band) throw Error(ExitCode::resource,"Fixed model-fit band tree changed");
        fixed_root.reset();
        // Dependency keys certified recycled locations. Rebuild every
        // stable partial while keeping the original tip and matrix data.
        beagle_keys.clear();
        buffer_layout.clear();
        evaluation_buffer.clear();
    }
    void release_workspace() noexcept {
        block.reset();block_begin=std::numeric_limits<std::size_t>::max();
        candidate_owner.reset();
        end_branch();
        native_layout_valid=false;
        candidate_pruning.reset();
        if(handle>=0) {beagleFinalizeInstance(handle);handle=-1;}
        row_pad_upload=nullptr;
        auto drop=[](auto& values) noexcept {std::decay_t<decltype(values)> empty;values.swap(empty);};
        drop(spr_check.rows);drop(spr_check.partials);
        drop(matrix_lengths);drop(native_lengths);drop(dependencies);drop(node_tokens);
        drop(compact_root_pending);drop(compact_tips);
        drop(beagle_keys);drop(native_keys);drop(leaf_labels);drop(buffer_layout);
        drop(evaluation_order);drop(native_order);drop(edge_path);drop(evaluation_buffer);
        drop(candidate_gap_order);drop(candidate_gap_pending);drop(candidate_gap_marks);
        previous_spr_edit_count=0;
        previous_beagle_nni_endpoints.reset();
        previous_native_nni_endpoints.reset();
        drop(edge_inside_projection);
        root_scale_groups_ready=false;
        drop(previous_root_scale_indices);drop(written_local_scales);
        source_scale_owner.reset();
        drop(source_scale_ranges);drop(source_scales);drop(source_scale_for_node);
#if AIOI_ARM_NATIVE_BRANCH_SLICES
        drop(spr_scale_changed);drop(spr_scale_pending);
#endif
        drop(scale_indices);drop(operations);drop(transition_buffer);drop(transition_cache);drop(transition_factors);
        protein_workspace.reset();
        drop(native_representatives);drop(compact_representative_storage);drop(compact_representative_offsets);
        drop(native_representative_keys);drop(native_representative_tokens);
        drop(scalar_representative_scratch);
        native_pattern_pairs={};
        for(auto& scratch:branch_representative_scratch) drop(scratch);
        drop(native_partials);drop(native_scales);drop(native_matrices);drop(native_tip_rows);drop(compact_row_taxon);
        drop(native_partial_storage);drop(native_scale_storage);drop(native_matrix_storage);
        drop(observation_slot);drop(observation_rows);
        drop(incoming);drop(outgoing);
        branch_workers.reset();drop(branch_rows);
        drop(branch_rank);drop(native_dirty);drop(beagle_dirty);drop(native_marked);drop(beagle_marked);
    }
    ~Impl() {
        candidate_pruning.reset();
        if(handle>=0) beagleFinalizeInstance(handle);
    }
};
struct SequenceLikelihood::Impl::MatrixBatch {
    static constexpr std::size_t edges=128, categories=4, width=400, capacity=edges*categories;
    struct Miss {
        double length;
        std::uint64_t key;
        std::size_t slot;
        std::size_t position;
        std::exception_ptr failure;
    };

    explicit MatrixBatch(Impl& kernel) : owner(kernel) {}
    ~MatrixBatch() {
        {const std::lock_guard lock(mutex);stopping=true;}
        ready.notify_all();
        threads.clear();
    }

    // Only plan key ownership. Existing rows and published keys stay untouched
    // until the ordinary owner reaches each matrix request.
    bool plan(const Tree& tree,std::span<const NodeId> order,bool shared=false) {
        if(owner.transition_cache.empty() || owner.transition_factors.size()!=width) return false;
        auto keys=owner.transition_keys;
        if(shared) last_writer.fill(capacity);
        requests=0;misses=0;current=0;
        for(auto id:order) {
            const auto length=tree.nodes[id].length.value_or(.1);
            if(!owner.needs_matrix(tree,id)) continue;
            for(double rate:owner.substitution.rates) {
                const double effective=length*rate;
                if(!(effective>=0 && std::isfinite(effective))) return false;
                const auto [key,slot]=Impl::transition_slot(effective);
                if(keys[slot]==key) {
                    if(shared) {
                        const auto writer=last_writer[slot];
                        shared_copy[requests]=writer==capacity?capacity+slot:writer;
                    }
                    request[requests++]=capacity;
                } else {
                    if(shared) {
                        last_writer[slot]=requests;
                        shared_copy[requests]=capacity+Impl::transition_slots;
                    }
                    keys[slot]=key;
                    jobs[misses]={effective,key,slot,requests,{}};
                    request[requests++]=misses++;
                }
            }
        }
        return misses>=64;
    }

    void start(unsigned workers,bool private_storage=true) {
        if(!threads.empty()) return;
        if(private_storage) matrices=std::make_unique_for_overwrite<double[]>(capacity*width);
        threads.reserve(workers-1);
        for(unsigned number=1;number<workers;++number)
            threads.emplace_back([this,number]{work(number);});
    }

    void fill(double* shared_rows=nullptr) {
        auto calculate=[this,shared_rows](std::size_t worker) {run(worker,shared_rows);};
        dispatch(calculate,threads.size()+1);
    }

    template<class Task>
    void dispatch(Task& job, std::size_t concurrency) {
        {
            const std::lock_guard lock(mutex);
            context=&job;
            execute=[](void* task,std::size_t worker) {(*static_cast<Task*>(task))(worker);};
            active=concurrency;
            pending=concurrency-1;
            ++generation;
        }
        ready.notify_all();
        job(0);
        std::unique_lock lock(mutex);
        done.wait(lock,[&] {return !pending;});
    }

    void finish_shared(double* tile) {
        // Workers filled every miss in its final position. Resolve hits from
        // the last ordered writer or the pre-tile cache before replacing it.
        for(std::size_t i=0;i<misses;++i)
            if(jobs[i].failure) std::rethrow_exception(jobs[i].failure);
        for(std::size_t i=0;i<requests;++i) {
            const auto from=shared_copy[i];
            if(from>=capacity+Impl::transition_slots) continue;
            const auto* row=from<capacity?tile+from*width:
                owner.transition_cache.data()+(from-capacity)*width;
            std::copy_n(row,width,tile+i*width);
        }
        for(std::size_t slot=0;slot<Impl::transition_slots;++slot) {
            const auto position=last_writer[slot];
            if(position==capacity) continue;
            std::copy_n(tile+position*width,width,owner.transition_cache.data()+slot*width);
            owner.transition_keys[slot]=jobs[request[position]].key;
        }
    }

    void copy(double length,std::span<double> destination) {
        const auto matrix=request[current++];
        if(matrix!=capacity) {
            const auto& job=jobs[matrix];
            if(job.failure) std::rethrow_exception(job.failure);
            const auto* saved=matrices.get()+matrix*width;
            std::copy_n(saved,width,owner.transition_cache.data()+job.slot*width);
            owner.transition_keys[job.slot]=job.key;
            std::copy_n(saved,width,destination.begin());
        } else {
            // This slot can have been populated in this batch, or overwritten
            // several times. The ordered publisher sees the original value.
            const auto slot=Impl::transition_slot(length).second;
            std::copy_n(owner.transition_cache.data()+slot*width,width,destination.begin());
        }
    }

private:
    void run(std::size_t worker,double* shared_rows) {
        const auto count=threads.size()+1;
        const auto first=worker*misses/count,last=(worker+1)*misses/count;
        const auto& kernel=owner.substitution;
        const auto& workspace=owner.protein_workspace;
        const std::span<const double> columns=workspace&&workspace->columns?
            std::span<const double>(*workspace->columns):std::span<const double>{};
        for(auto i=first;i<last;++i) {
            auto& job=jobs[i];
            try {
                auto* destination=shared_rows?shared_rows+job.position*width:matrices.get()+i*width;
                fill_cached_transition(kernel,job.length,owner.transition_factors,columns,{destination,width});
            } catch(...) {job.failure=std::current_exception();}
        }
    }
    void work(std::size_t number) {
        std::unique_lock lock(mutex);
        std::size_t seen=0;
        while(true) {
            ready.wait(lock,[&] {return stopping||generation!=seen;});
            if(stopping) return;
            seen=generation;
            if(number>=active) continue;
            auto* task=context;
            const auto work=execute;
            lock.unlock();
            work(task,number);
            lock.lock();
            if(!--pending) done.notify_one();
        }
    }

    Impl& owner;
    std::unique_ptr<double[]> matrices;
    std::array<Miss,capacity> jobs;
    std::array<std::size_t,capacity> request,shared_copy;
    std::array<std::size_t,Impl::transition_slots> last_writer;
    std::size_t requests=0,misses=0,current=0;
    std::mutex mutex;
    std::condition_variable ready,done;
    std::size_t generation=0,pending=0,active=0;
    void* context=nullptr;
    void (*execute)(void*,std::size_t)=nullptr;
    bool stopping=false;
    std::vector<std::jthread> threads;
};

namespace {
bool parallel_matrix_environment() {
#if defined(__linux__) && defined(__x86_64__)
    // POSIX workers inherit the creating thread's floating-point environment.
    // Keep other control modes on the original serial path.
    unsigned csr;
    unsigned short control;
    __asm__("stmxcsr %0" : "=m"(csr));
    __asm__("fnstcw %0" : "=m"(control));
    return std::fegetround()==FE_TONEAREST && (csr&0xffc0u)==0x1f80u && control==0x037fu;
#else
    return false;
#endif
}
}
SequenceLikelihood::SequenceLikelihood(const Alignment& a,Substitution s,bool cache):SequenceLikelihood(a,std::move(s),cache,false) {}
SequenceLikelihood::SequenceLikelihood(const Alignment& a,Substitution s,bool cache,bool share):SequenceLikelihood(a,std::move(s),cache,share,0) {}
SequenceLikelihood::SequenceLikelihood(const Alignment& a,Substitution s,bool cache,bool share,
                                       std::size_t maximum_block)
    :SequenceLikelihood(a,std::move(s),cache,share,maximum_block,nullptr) {}
SequenceLikelihood::SequenceLikelihood(const Alignment& a,Substitution s,bool cache,bool share,
                                       std::size_t maximum_block,const Tree* fixed_root)
    :SequenceLikelihood(a,std::move(s),cache,share,maximum_block,fixed_root,0) {}
SequenceLikelihood::SequenceLikelihood(const Alignment& a,Substitution s,bool cache,bool share,
                                       std::size_t maximum_block,const Tree* fixed_root,unsigned fixed_gtr_workers):impl_([&] {
    TimingScope timing(TimingPhase::sequence_setup);
    if(const auto* budget=MemoryBudget::current()) {
        budget->check();const auto limit=budget->plan().block_patterns;
        if(!maximum_block||maximum_block>limit) maximum_block=limit;
    }
    auto patterns=compress_patterns(a);
    const bool fixed_gtr_eight=fixed_gtr_workers>=8 && s.states==4 && parallel_matrix_environment();
    auto plan=plan_fixed_root(fixed_root,patterns,s,share,maximum_block,fixed_gtr_eight);
    return std::make_unique<Impl>(std::move(patterns),std::move(s),cache,share,maximum_block,std::move(plan));
}()) {}
SequenceLikelihood::SequenceLikelihood(std::unique_ptr<Impl> impl):impl_(std::move(impl)) {}
SequenceLikelihood::~SequenceLikelihood()=default;
void detail::enable_gtr_branch_root_fold(SequenceLikelihood& sequence) noexcept {
    sequence.impl_->gtr_branch_root_fold=true;
}
void detail::set_prefit_lg_branch_profile_avx(SequenceLikelihood& sequence, bool enabled) noexcept {
#if AIOI_X86_LG_BRANCH_PROFILE_AVX
    auto& kernel = *sequence.impl_;
    // The CLI supplies the validated default LG+R4 model before its first branch scope.
    kernel.prefit_lg_avx_requested = enabled && kernel.shared_root && !kernel.block_patterns &&
        !MemoryBudget::current() && kernel.model_fit_supports_eight && kernel.taxa.size() == 10000 &&
        kernel.patterns.masks.size() == 256 && SequenceLikelihood::Impl::eligible_cherry_model(kernel.substitution) &&
        native_avx20_available() && parallel_matrix_environment();
#else
    (void)sequence;
    (void)enabled;
#endif
}
SequenceLikelihood::BranchScope::BranchScope(SequenceLikelihood& owner,const Tree& tree):owner_(owner) {owner_.impl_->begin_branch(tree);}
SequenceLikelihood::BranchScope::~BranchScope() {owner_.impl_->end_branch();}
void SequenceLikelihood::set_branch_length(Tree& tree,NodeId id,std::optional<double> value) {
    impl_->mark_branch(tree,id);tree.nodes.at(id).length=value;
}
const Substitution& SequenceLikelihood::current_substitution() const noexcept {return impl_->substitution;}
const Patterns& SequenceLikelihood::compressed_patterns() const noexcept {return impl_->patterns;}
std::size_t SequenceLikelihood::pattern_count() const {return impl_->patterns.masks.size();}
std::size_t SequenceLikelihood::site_block_patterns() const {return impl_->block_patterns?impl_->block_patterns:impl_->patterns.masks.size();}
std::string SequenceLikelihood::backend() const {return impl_->backend;}
bool SequenceLikelihood::uses_free_rate() const {return impl_->substitution.free_rate;}
namespace {
bool finite_root_term(double value) noexcept {
    constexpr auto exponent=0x7ff0000000000000ULL;
    return (std::bit_cast<std::uint64_t>(value)&exponent)!=exponent;
}

// The caller checks normal x86 controls and sticky inexact before the fold.
double logadd_branch_root(double a,double b) {
    const double negative=-std::numeric_limits<double>::infinity();
    if(a==negative) return b;
    if(b==negative) return a;
    if(!finite_root_term(a)||!finite_root_term(b)) return logadd(a,b);
    const double m=std::max(a,b);
    const double d=(a<b?a:b)-m;
    // The exponential is normal here, and 1+exp(d) rounds to 1.
    if(d < -38.0 && d >= -700.0) return m+0.0;
    return m+std::log(1.0+std::exp(d));
}

bool branch_root_environment() {
#if defined(__linux__) && defined(__x86_64__) && defined(__GNUC__) && !defined(__clang__)
    return parallel_matrix_environment() && std::fetestexcept(FE_INEXACT)!=0;
#else
    return false;
#endif
}

// Expand the root classes in global site order. Preserve the order of every
// floating-point sum, including when several global sites share a root row.
template<bool BranchRoot, bool Emit=false>
double weighted_root_fold(const Substitution& model, std::span<const double> weights,
                                    std::span<const double> partials, std::span<const double> scales,
                                    bool tip, std::span<const std::uint32_t> classes, double initial,
                                    std::span<double> mixtures = {}) {
    const auto categories = BranchRoot || Emit ? 4 : model.rates.size();
    const auto states = BranchRoot || Emit ? 4 : model.states;
    auto log_weights = [&] {
        if constexpr (BranchRoot || Emit) return std::array<double,4>{};
        else return std::vector<double>(categories);
    }();
    for (std::size_t cat = 0; cat < categories; ++cat)
        if (model.weights[cat] > 0) log_weights[cat] = std::log(model.weights[cat]);
    double result = initial;
    for (std::size_t site = 0; site < weights.size(); ++site) {
        const std::size_t row = BranchRoot || classes.empty() ? site : classes[site];
        double mixture = -std::numeric_limits<double>::infinity();
        for (std::size_t cat = 0; cat < categories; ++cat) {
            if (model.weights[cat] <= 0) continue;
            const auto k = row * categories + cat;
            const auto offset = (!BranchRoot && tip ? row : k) * states;
            double probability = 0;
            for (std::size_t i = 0; i < states; ++i)
                probability += model.frequencies[i] * partials[offset + i];
            if (probability > 0) {
                const double term = log_weights[cat] + std::log(probability) + scales[k];
                if constexpr (BranchRoot) mixture = logadd_branch_root(mixture,term);
                else mixture = logadd(mixture,term);
            }
        }
        if constexpr (Emit) mixtures[site] = mixture;
        else result += weights[site] * mixture;
    }
    if (std::isnan(result) || result == std::numeric_limits<double>::infinity())
        throw Error(ExitCode::numerical, "Invalid sequence log likelihood");
    return result;
}

void BranchRescoreWorkers::integrate_root(std::size_t first,std::size_t last) {
    const auto& row=rows_.back();
    const auto count=last-first;
    weighted_root_fold<AIOI_X86_DNA_BRANCH_ROWS_AVX,true>(root_->model,root_->weights.subspan(first,count),
        row.output.subspan(16*first,16*count),row.scales.subspan(4*first,4*count),false,{},0.,
        std::span(mixtures_).subspan(first,count));
}

double weighted_root_log_likelihood(const Substitution& model,std::span<const double> weights,
                                    std::span<const double> partials,std::span<const double> scales,
                                    bool tip,std::span<const std::uint32_t> classes,double initial) {
    return weighted_root_fold<false>(model,weights,partials,scales,tip,classes,initial);
}
}

struct SequenceLikelihood::FixedModelFit::PatternBand {
    struct Buffer {
        std::vector<double> partials;
        std::vector<double> scales;
    };
    using Layout = detail::FixedModelPatternClasses;
    const std::shared_ptr<const Layout> layout;
    const Layout& classes;
    bool defer_scaling = false;
#if AIOI_ORDERED_R4
    bool projected_dna = false;
#endif
    struct PruningBuffers {
        std::vector<Buffer> slots;
        std::vector<double> projected_classes;
    };
    struct CategoryBuffers {
        PruningBuffers pruning;
        std::array<std::uint64_t, Impl::transition_slots> keys;
        std::vector<double> matrices;
    };
    PruningBuffers serial;
    std::array<CategoryBuffers, 4> categories;
    Buffer combined_root;
    std::array<CategoryBuffers, 4> frontier_categories;
    std::vector<unsigned char> remote_nodes;
    std::size_t frontier_end = 0;
    std::size_t frontier_join = 0;

    static void allocate(PruningBuffers& pruning, std::span<const std::size_t> slot_sizes,
                         std::size_t states, std::size_t stride) {
        pruning.slots.resize(slot_sizes.size());
        for (std::size_t i = 0; i < pruning.slots.size(); ++i) {
            const auto rows = slot_sizes[i] * stride;
            pruning.slots[i].partials.resize(rows * states);
            pruning.slots[i].scales.resize(rows);
        }
    }

    bool prepare_frontier(const Tree& tree, Layout& mutable_classes, std::size_t states, bool forest) {
        std::vector<double> own(tree.nodes.size()), subtree(tree.nodes.size()), ancestors(tree.nodes.size());
        auto rows = [&](NodeId id) {
            const auto& entry = classes.nodes[id];
            return tree.nodes[id].leaf() ? entry.masks.size() : entry.children.size();
        };
        for (const auto id : classes.order) {
            const auto& children = tree.nodes[id].children;
            const auto parent_rows = rows(id);
            if (children.empty()) {
                own[id] = static_cast<double>(1 + parent_rows);
            } else {
                const auto child_rows = rows(children[0]) + rows(children[1]);
                const bool projected = parent_rows >= 8 && child_rows <= parent_rows + parent_rows / 2 &&
                                       child_rows <= (2 * 1024 * 1024) / (states * sizeof(double));
                // Balance DNA by parent classes plus a fixed allowance per
                // transition pair. LG counts child projections as before.
                own[id] = static_cast<double>(states == 4 ? 16 + parent_rows :
                    86 + (projected ? child_rows + parent_rows : 3 * parent_rows));
            }
            subtree[id] = own[id];
            for (const auto child : children) subtree[id] += subtree[child];
        }
        const auto total = subtree[tree.root];
        enum class Region : unsigned char { main, frontier, ancestors };
        std::vector<Region> regions(tree.nodes.size(), Region::main);
        if (forest) {
            // A postorder prefix is a forest of complete subtrees, even when
            // no single balanced cut exists. Only their ancestors must wait.
            double prefix = 0, tail = 0;
            std::size_t joins = 0;
            for (const auto id : classes.order) {
                if (prefix < total / 2) {
                    regions[id] = Region::frontier;
                    prefix += own[id];
                } else {
                    for (const auto child : tree.nodes[id].children) {
                        if (regions[child] == Region::main) continue;
                        regions[id] = Region::ancestors;
                        tail += own[id];
                        ++joins;
                        break;
                    }
                }
            }
            // Bound the serial suffix and the live rows held across the latch.
            if (!joins || joins > 64 || prefix + tail > 0.56 * total) return false;
        } else {
            std::optional<NodeId> frontier_root;
            double best = 0.6 * total;
            for (auto it = classes.order.rbegin(); it != classes.order.rend(); ++it) {
                const auto id = *it;
                if (const auto parent = tree.nodes[id].parent) {
                    ancestors[id] = ancestors[*parent] + own[*parent];
                    if (ancestors[id] <= 0.02 * total) {
                        const auto critical = std::max(subtree[id], total - subtree[id] - ancestors[id]) + ancestors[id];
                        if (critical < best) {
                            best = critical;
                            frontier_root = id;
                        }
                    }
                }
            }
            if (!frontier_root) return false;
            const auto cut = *frontier_root;
            regions[cut] = Region::frontier;
            for (auto it = classes.order.rbegin(); it != classes.order.rend(); ++it)
                if (regions[*it] == Region::frontier)
                    for (const auto child : tree.nodes[*it].children) regions[child] = Region::frontier;
            for (auto parent = tree.nodes[cut].parent; parent; parent = tree.nodes[*parent].parent)
                regions[*parent] = Region::ancestors;
        }

        remote_nodes.resize(tree.nodes.size());
        for (const auto id : classes.order) remote_nodes[id] = regions[id] == Region::frontier;
        std::vector<NodeId> order;
        order.reserve(classes.order.size());
        for (const auto id : classes.order)
            if (regions[id] == Region::frontier) order.push_back(id);
        frontier_end = order.size();
        for (const auto id : classes.order)
            if (regions[id] == Region::main) order.push_back(id);
        frontier_join = order.size();
        for (const auto id : classes.order)
            if (regions[id] == Region::ancestors) order.push_back(id);
        mutable_classes.order.swap(order);

        auto slots_for = [&](std::span<const NodeId> schedule, bool uses_external_child) {
            std::vector<std::size_t> sizes, reusable;
            for (const auto id : schedule) {
                auto& entry = mutable_classes.nodes[id];
                if (reusable.empty()) {
                    entry.slot = sizes.size();
                    sizes.push_back(rows(id));
                } else {
                    entry.slot = reusable.back();
                    reusable.pop_back();
                    sizes[entry.slot] = std::max(sizes[entry.slot], rows(id));
                }
                for (const auto child : tree.nodes[id].children)
                    if (!uses_external_child || !remote_nodes[child]) reusable.push_back(classes.nodes[child].slot);
            }
            return sizes;
        };
        const auto schedule = std::span(classes.order);
        const auto remote = slots_for(schedule.first(frontier_end), false);
        const auto main = slots_for(schedule.subspan(frontier_end), true);
        for (std::size_t cat = 0; cat < categories.size(); ++cat) {
            allocate(categories[cat].pruning, main, states, 1);
            auto& extra = frontier_categories[cat];
            allocate(extra.pruning, remote, states, 1);
            extra.matrices.resize(extra.keys.size() * states * states);
        }
        return true;
    }

#if AIOI_APPLE_ARM64_CLANG21_RELEASE || AIOI_NATIVE_AVX20_ENABLED || AIOI_ARM_NATIVE_BRANCH_SLICES
    template<std::size_t States, std::size_t Categories>
#if AIOI_NATIVE_AVX20_ENABLED
    __attribute__((target("avx")))
#endif
    static void project_classes(double* output, const Buffer& input, std::size_t count,
                                std::span<const std::uint64_t> masks, std::size_t category,
                                const std::array<double, States * States>& matrix, [[maybe_unused]] bool grouped) {
        const auto transposed = transpose_native<States>(matrix.data());
        std::size_t row = 0;
#if AIOI_X86_LG_BRANCH_PROFILE_AVX
        // Two independent LG rows share each transition column. Ten AVX
        // accumulators retain the ascending sum for all forty outputs.
        if constexpr (States == 20 && Categories == 1) {
            if (grouped && masks.empty()) {
#if AIOI_ORDERED_R4
                if (__builtin_cpu_supports("avx512f")) {
                    row = count - count % 4;
                    lg_quads(output, input.partials.data(), transposed.data(), row);
                }
#endif
                for (; row + 1 < count; row += 2) {
                    const auto* source = input.partials.data() + 20*row;
                    __m256d x[5]{}, y[5]{};
                    for (unsigned j = 0; j < 20; ++j) {
                        const auto a = _mm256_set1_pd(source[j]);
                        const auto b = _mm256_set1_pd(source[j+20]);
#pragma GCC unroll 5
                        for (unsigned k = 0; k < 5; ++k) {
                            const auto col = _mm256_loadu_pd(transposed.data() + 20*j + 4*k);
                            x[k] = _mm256_add_pd(x[k], _mm256_mul_pd(col, a));
                            y[k] = _mm256_add_pd(y[k], _mm256_mul_pd(col, b));
                        }
                    }
                    for (unsigned k = 0; k < 5; ++k) {
                        _mm256_storeu_pd(output + 20*row + 4*k, x[k]);
                        _mm256_storeu_pd(output + 20*(row+1) + 4*k, y[k]);
                    }
                }
            }
        }
#endif
        for (; row < count; ++row) {
            if constexpr (States == 20 && Categories == 1) {
                if (!masks.empty() && masks[row] < (1u << 20) && std::has_single_bit(masks[row])) {
                    const auto state = static_cast<std::size_t>(std::countr_zero(masks[row]));
                    std::copy_n(transposed.data() + States * state, States, output + States * row);
                    continue;
                }
            }
            const double* partial = input.partials.data() + States * (masks.empty() ? Categories * row + category : row);
            std::array<double, States> projected{};
            for (std::size_t state = 0; state < States; ++state)
                for (std::size_t parent = 0; parent < States; ++parent)
                    projected[parent] += transposed[States * state + parent] * partial[state];
            std::copy(projected.begin(), projected.end(), output + States * row);
        }
    }
#endif

#if AIOI_ARM_NATIVE_BRANCH_SLICES || AIOI_APPLE_ARM64_CLANG21_RELEASE
    // Reuse the four transition rows for independent internal classes.
    // A leaf has a single category and shares the scalar remainder.
    template<std::size_t Categories>
    static void project_dna_classes(double* output, const Buffer& input, std::size_t count,
                                    std::span<const std::uint64_t> masks, std::size_t category,
                                    const std::array<double, 16>& matrix) {
        const auto t = transpose_native<4>(matrix.data());
        std::size_t row = 0;
        if (masks.empty()) {
            for (; row + 4 <= count; row += 4) {
                float64x2_t lo[4]{}, hi[4]{};
                const auto* source = input.partials.data() + 4 * (Categories * row + category);
#pragma GCC unroll 4
                for (unsigned j = 0; j < 4; ++j) {
                    const auto left = vld1q_f64(t.data() + 4 * j);
                    const auto right = vld1q_f64(t.data() + 4 * j + 2);
#pragma GCC unroll 4
                    for (unsigned k = 0; k < 4; ++k) {
                        const auto a = source[4 * Categories * k + j];
                        lo[k] = vfmaq_n_f64(lo[k], left, a);
                        hi[k] = vfmaq_n_f64(hi[k], right, a);
                    }
                }
#pragma GCC unroll 4
                for (unsigned k = 0; k < 4; ++k) {
                    vst1q_f64(output + 4 * (row + k), lo[k]);
                    vst1q_f64(output + 4 * (row + k) + 2, hi[k]);
                }
            }
        }
        for (; row < count; ++row) {
            const auto source = input.partials.data() + 4 * (masks.empty() ? Categories * row + category : row);
            std::array<double, 4> result{};
            for (unsigned j = 0; j < 4; ++j)
                for (unsigned i = 0; i < 4; ++i)
                    result[i] += t[4 * j + i] * source[j];
            std::copy_n(result.data(), 4, output + 4 * row);
        }
    }
    // Project each distinct child row once. A single observed residue
    // selects a transition column. Ambiguous tips use the full reduction.
    template<std::size_t Categories>
    static void project_lg_classes(double* output, const Buffer& input, std::size_t count,
                                   std::span<const std::uint64_t> masks, std::size_t category,
                                   const std::array<double, 400>& matrix) {
        const auto t = transpose_native<20>(matrix.data());
        // Apple rounds the first 16 products before addition. The ordered
        // Linux Arm kernel fuses every term, as in the original projection.
        const auto* source = input.partials.data();
        if (!masks.empty()) {
            for (std::size_t row = 0; row < count; ++row) {
                const auto mask = masks[row];
                if (mask < (1u << 20) && std::has_single_bit(mask)) {
                    std::copy_n(t.data() + 20 * static_cast<std::size_t>(std::countr_zero(mask)), 20, output + 20 * row);
                } else {
                    std::array<double, 20> sum{};
#if AIOI_APPLE_ARM64_CLANG21_RELEASE
                    constexpr unsigned rounded = 16;
                    {
#pragma clang fp contract(off)
                        for (unsigned j = 0; j < rounded; ++j)
                            for (unsigned i = 0; i < 20; ++i)
                                sum[i] += t[20 * j + i] * source[20 * row + j];
                    }
                    for (unsigned j = rounded; j < 20; ++j)
                        for (unsigned i = 0; i < 20; ++i)
                            sum[i] = std::fma(t[20 * j + i], source[20 * row + j], sum[i]);
#else
                    for (std::size_t j = 0; j < 20; ++j)
                        for (std::size_t i = 0; i < 20; ++i)
                            sum[i] += t[20 * j + i] * source[20 * row + j];
#endif
                    std::copy_n(sum.data(), 20, output + 20 * row);
                }
            }
            return;
        }
        lg_pairs<Categories>(output, source, t.data(), count, category);
    }
#endif

    PatternBand(const Tree& tree, const Impl& kernel, std::span<const std::vector<std::uint64_t>> masks,
                bool serial_fit, std::shared_ptr<const Layout> shared = {}, bool planning_frontier = false)
        : layout(shared ? std::move(shared) : std::make_shared<Layout>(tree, masks, kernel.taxa)),
          classes(*layout) {
        const auto states = kernel.substitution.states;
        if (serial_fit) {
            allocate(serial, classes.slot_sizes, states, 4);
        } else {
            for (auto& category : categories) {
                // A split traversal assigns fresh slots to both sides of its cut.
                if (!planning_frontier) allocate(category.pruning, classes.slot_sizes, states, 1);
                category.matrices.resize(category.keys.size() * states * states);
            }
            const auto rows = classes.nodes[tree.root].children.size() * 4;
            combined_root.partials.resize(rows * states);
            combined_root.scales.resize(rows);
        }
    }

    template<std::size_t States>
    static std::array<double, States * States> log_transition(
            const std::array<double, States * States>& matrix, const Substitution& model,
            double length, double rate) {
        constexpr double impossible = -std::numeric_limits<double>::infinity();
        const double log_time = length > 0 && rate > 0 ? std::log(length) + std::log(rate) : impossible;
        std::array<double, States * States> result;
        for (std::size_t k = 0; k < matrix.size(); ++k) {
            // Fixed-model GTR exchangeabilities and frequency ratios are bounded
            // by ParameterEstimator; LG has a fixed positive generator. At times
            // below 2^-512 the omitted terms in a positive off-diagonal Qij*t
            // are smaller than binary64 relative precision even at those bounds.
            if (log_time != impossible && log_time < -512 * std::numbers::ln2 &&
                k / States != k % States && matrix[k] < std::numeric_limits<double>::min())
                result[k] = std::log(model.q[k]) + log_time;
            else
                result[k] = matrix[k] > 0 ? std::log(matrix[k]) : impossible;
        }
        return result;
    }

    // A node with an unsafe lower bound carries logarithmic partials.
    // Safe parents can read a log-space child across a positive transition.
    template<std::size_t States, std::size_t Categories>
    static void log_rows(Buffer& dst, const Buffer& left, const Buffer& right,
                         const std::array<double, States * States>& left_matrix,
                         const std::array<double, States * States>& right_matrix,
                         std::span<const detail::FixedModelPatternClasses::ChildClasses> children,
                         std::size_t cat, bool left_tip, bool right_tip, bool left_log, bool right_log,
                         bool output_log, bool root, const Substitution& model,
                         double left_length, double right_length, double rate) {
        constexpr double impossible = -std::numeric_limits<double>::infinity();
        const auto lm = log_transition<States>(left_matrix, model, left_length, rate);
        const auto rm = log_transition<States>(right_matrix, model, right_length, rate);
        const auto& frequencies = model.frequencies;
        for (std::size_t row = 0; row < children.size(); ++row) {
            const auto l = children[row][0], r = children[row][1];
            const auto li = l * Categories + cat, ri = r * Categories + cat;
            const auto target = row * Categories + cat;
            const double inherited = left.scales[li] + right.scales[ri];
            auto* output = dst.partials.data() + target * States;
            const auto* lp = left.partials.data() + States * (left_tip ? l : li);
            const auto* rp = right.partials.data() + States * (right_tip ? r : ri);
            std::array<double, States> lx, rx;
            for (std::size_t i = 0; i < States; ++i) {
                lx[i] = left_log ? lp[i] : std::log(lp[i]);
                rx[i] = right_log ? rp[i] : std::log(rp[i]);
            }
            double maximum = impossible;
            for (std::size_t i = 0; i < States; ++i) {
                double a = impossible, b = impossible;
                for (std::size_t j = 0; j < States; ++j) {
                    a = logadd(a, lm[i * States + j] + lx[j]);
                    b = logadd(b, rm[i * States + j] + rx[j]);
                }
                output[i] = a + b;
                maximum = std::max(maximum, output[i]);
            }
            if (root) {
                // The existing root reduction reads linear partials. Store
                // the already integrated category likelihood in its scale.
                double score = impossible;
                for (std::size_t i = 0; i < States; ++i)
                    score = logadd(score, std::log(frequencies[i]) + output[i]);
                const auto peak = static_cast<std::size_t>(std::max_element(frequencies.begin(), frequencies.end()) - frequencies.begin());
                dst.scales[target] = inherited + score - std::log(frequencies[peak]);
                std::fill_n(output, States, 0.0);
                output[peak] = 1.0;
            } else if (maximum == impossible) {
                dst.scales[target] = impossible;
                std::fill_n(output, States, output_log ? impossible : 0.0);
            } else {
                dst.scales[target] = inherited + maximum;
                for (std::size_t i = 0; i < States; ++i) {
                    output[i] -= maximum;
                    if (!output_log) output[i] = std::exp(output[i]);
                }
            }
        }
    }

#if AIOI_ORDERED_R4
    // One decay per eigenvalue. Keep k ascending and reuse the first
    // product across all four targets, without allocating per cache miss.
    static void fit_dna_transition(const Substitution& model, double length,
                                   std::span<const double> factors, double* out) {
        std::array<double, 4> decay;
        for (unsigned k = 0; k < 4; ++k) decay[k] = std::exp(model.eigenvalues[k] * length);
        for (unsigned i = 0; i < 4; ++i) {
            std::array<double, 4> sum{};
            for (unsigned k = 0; k < 4; ++k) {
                const auto weight = model.eigenvectors[4*i+k] * decay[k];
                for (unsigned j = 0; j < 4; ++j)
                    sum[j] += weight * model.eigenvectors[4*j+k];
            }
            for (unsigned j = 0; j < 4; ++j) {
                const auto value = sum[j] * factors[4*i+j];
                if (value < -1e-12) throw Error(ExitCode::numerical, "Negative transition probability");
                out[4*i+j] = std::max(0., value);
            }
        }
    }

    // At rate zero every transition is the identity. Each product
    // intersects the child masks, with unit or impossible scale. A
    // full-pattern forest can write the corresponding root slot directly.
    template<std::size_t States>
    void identity_root(const Patterns& patterns, unsigned cat) {
        for (std::size_t site = 0; site < patterns.masks.size(); ++site) {
            auto mask = (std::uint64_t{1} << States) - 1;
            for (const auto tip : patterns.masks[site]) {
                mask &= tip;
                if (!mask) break;
            }
            const std::size_t row = classes.root_classes[site];
            const auto k = 4 * row + cat;
            combined_root.scales[k] = mask ? 0. : -std::numeric_limits<double>::infinity();
            for (unsigned j = 0; j < States; ++j)
                combined_root.partials[k*States+j] = static_cast<double>((mask >> j) & 1U);
        }
    }

    // Keep libm calls out of the projection loop. Each row still adds the
    // two inherited scales first, then its own log in the same precision.
    // Deferred DNA usually needs only a few of the logarithms in a tile.
    template<std::size_t States, bool Defer>
#if AIOI_X86_DNA_BRANCH_ROWS_AVX
    __attribute__((target("avx,no-fma")))
#endif
    static void combine_rows(Buffer& dst, const double* left, const double* right,
                             const Buffer& a, const Buffer& b,
                             std::span<const Layout::ChildClasses> children,
                             const std::array<double, 16>* incoming = nullptr) {
        static_assert(States == 4 || (States == 20 && !Defer));
        using Row = double __attribute__((vector_size(32)));
        Row columns[4];
        if (incoming) {
            const auto t = transpose_native<4>(incoming->data());
            std::memcpy(columns, t.data(), sizeof(columns));
        }
        constexpr std::size_t tile = 128;
        double maxima[tile];
        unsigned char scaled[tile];
        for (std::size_t start = 0; start < children.size(); start += tile) {
            const auto count = std::min(tile, children.size() - start);
            std::size_t used = 0;
            for (std::size_t i = 0; i < count; ++i) {
                const auto row = start + i;
                const auto [l, r] = children[row];
                Row product[States/4], peak{};
#pragma GCC unroll 5
                for (unsigned k = 0; k < States/4; ++k) {
                    Row x, y;
                    std::memcpy(&x, left + States*l + 4*k, sizeof(x));
                    std::memcpy(&y, right + States*r + 4*k, sizeof(y));
                    product[k] = x*y;
                    if constexpr (States == 4) peak = product[k];
                    else peak = product[k] > peak ? product[k] : peak;
                }
                auto scale = a.scales[l] + b.scales[r];
                if (!Defer || !(peak[0] >= 0x1p-64)) {
                    // Products are nonnegative. Only the value of the
                    // maximum enters normalization, never its index.
#if AIOI_APPLE_ARM64_CLANG21_RELEASE
                    float64x2_t halves[2];
                    std::memcpy(halves, &peak, sizeof(peak));
                    const auto maximum = vmaxvq_f64(vmaxq_f64(halves[0], halves[1]));
#else
                    const auto maximum = std::max(std::max(peak[0], peak[1]), std::max(peak[2], peak[3]));
#endif
                    if (!Defer || !(maximum >= 0x1p-64)) {
                        if (maximum > 0) {
#pragma GCC unroll 5
                            for (unsigned k = 0; k < States/4; ++k) product[k] /= maximum;
                            if constexpr (Defer) {
                                maxima[used] = maximum;
                                scaled[used++] = static_cast<unsigned char>(i);
                            }
                        } else scale = -std::numeric_limits<double>::infinity();
                        if constexpr (!Defer) maxima[i] = maximum;
                    }
                }
                dst.scales[row] = scale;
                // Project normalized DNA once for the sole consuming
                // parent, including across a forest cut. Leave roots linear.
                if constexpr (States == 4) {
                    if (incoming) {
                        Row sum{};
#pragma GCC unroll 4
                        for (unsigned j = 0; j < 4; ++j) {
#if AIOI_APPLE_ARM64_CLANG21_RELEASE
                            const auto v = product[0][j];
                            sum = __builtin_elementwise_fma(columns[j], Row{v,v,v,v}, sum);
#else
                            sum += columns[j]*product[0][j];
#endif
                        }
                        product[0] = sum;
                    }
                }
                std::memcpy(dst.partials.data() + States*row, product, sizeof(product));
            }
            if constexpr (Defer) {
                for (std::size_t j = 0; j < used; ++j)
                    dst.scales[start + scaled[j]] += std::log(maxima[j]);
            } else {
                for (std::size_t j = 0; j < count; ++j)
                    if (maxima[j] > 0) dst.scales[start + j] += std::log(maxima[j]);
            }
        }
    }

    void combine_dna(Buffer& dst, const double* left, const double* right,
                     const Buffer& a, const Buffer& b, std::span<const Layout::ChildClasses> children,
                     const std::array<double, 16>* incoming = nullptr) const {
        if (defer_scaling) combine_rows<4, true>(dst, left, right, a, b, children, incoming);
        else combine_rows<4, false>(dst, left, right, a, b, children, incoming);
    }

    template<class CopyTransition>
    void prune_projected_dna(const Tree& tree, PruningBuffers& storage, double rate,
                             CopyTransition copy_transition, std::span<const NodeId> order,
                             const PruningBuffers* external) const {
        for (const auto id : order) {
            const auto& node = tree.nodes[id];
            const auto& entry = classes.nodes[id];
            auto& dst = storage.slots[entry.slot];
            std::array<double, 16> matrix;
            if (id != tree.root) copy_transition(node.length.value_or(.1) * rate, matrix);
            if (node.leaf()) {
                for (std::size_t row = 0; row < entry.masks.size(); ++row) {
                    const auto mask = entry.masks[row];
                    if (mask < 16 && std::has_single_bit(mask)) {
                        const auto state = static_cast<unsigned>(std::countr_zero(mask));
                        for (unsigned i = 0; i < 4; ++i) dst.partials[4*row+i] = matrix[4*i+state];
                        continue;
                    }
                    for (unsigned i = 0; i < 4; ++i) {
                        double sum = 0;
                        for (unsigned j = 0; j < 4; ++j)
                            if (mask & (1u << j)) sum += matrix[4*i+j];
                        dst.partials[4*row+i] = sum;
                    }
                }
                std::fill_n(dst.scales.begin(), entry.masks.size(), 0.);
                continue;
            }
            const auto child = [&](NodeId c) -> const Buffer& {
                const auto& slots = external && remote_nodes[c] ? external->slots : storage.slots;
                return slots[classes.nodes[c].slot];
            };
            const auto& a = child(node.children[0]);
            const auto& b = child(node.children[1]);
            combine_dna(dst, a.partials.data(), b.partials.data(), a, b, entry.children,
                        id == tree.root ? nullptr : &matrix);
        }
    }

#endif

    template<std::size_t States, std::size_t Categories, class CopyTransition>
    void prune(const Tree& tree, const Substitution& model, PruningBuffers& storage,
               unsigned first_category, std::span<const std::uint8_t> log_categories, CopyTransition copy_transition,
               std::span<const NodeId> order, const PruningBuffers* external = nullptr) {
#if AIOI_ORDERED_R4
        if constexpr (States == 4 && Categories == 1) {
            if (projected_dna && model.rates[first_category] != 0) {
                prune_projected_dna(tree, storage, model.rates[first_category], copy_transition, order, external);
                return;
            }
        }
#endif
        auto& buffers = storage.slots;
#if AIOI_APPLE_ARM64_CLANG21_RELEASE || AIOI_NATIVE_AVX20_ENABLED || AIOI_ARM_NATIVE_BRANCH_SLICES
        auto& projected_classes = storage.projected_classes;
#if AIOI_NATIVE_AVX20_ENABLED
        const bool share_projections = native_avx20_available();
#elif AIOI_ARM_NATIVE_BRANCH_SLICES
        std::uint64_t fpcr = 0;
        __asm__ volatile("mrs %0, fpcr" : "=r"(fpcr));
        // The compact LG fit includes the subtree-scale backend from
        // 500 tips (999 nodes on a rooted binary tree).
        const bool share_projections = States == 4 || (States == 20 && tree.nodes.size() >= 999 && !fpcr);
#else
        // Keep the serial traversal as a reference. Each parallel category
        // owns both projection buffers until it has combined the parent rows.
        const bool paired = Categories == 1 && tree.nodes.size() >= 8191 && ordered_scale_group_environment();
        const bool share_projections = States == 4 || paired;
#endif
#endif
        for (const NodeId id : order) {
            const auto& node = tree.nodes[id];
            const auto& entry = classes.nodes[id];
            auto& dst = buffers[entry.slot];
            if (node.leaf()) {
                for (std::size_t site = 0; site < entry.masks.size(); ++site) {
                    for (std::size_t i = 0; i < States; ++i)
                        dst.partials[site * States + i] = (entry.masks[site] >> i) & 1U;
                }
                std::fill_n(dst.scales.begin(), entry.masks.size() * Categories, 0.);
                continue;
            }
            const auto left = node.children[0];
            const auto right = node.children[1];
            const auto child_buffer = [&](NodeId child) -> const Buffer& {
                const auto& slots = external && remote_nodes[child] ? external->slots : buffers;
                return slots[classes.nodes[child].slot];
            };
            const auto& a = child_buffer(left);
            const auto& b = child_buffer(right);
            std::array<double, States * States> left_matrix, right_matrix;
            for (std::size_t cat = 0; cat < Categories; ++cat) {
                const auto rate = model.rates[first_category + cat];
                copy_transition(tree.nodes[left].length.value_or(.1) * rate, left_matrix);
                copy_transition(tree.nodes[right].length.value_or(.1) * rate, right_matrix);
                const auto bit = 1U << (first_category + cat);
                if ((log_categories[id] | log_categories[left] | log_categories[right]) & bit) {
                    log_rows<States, Categories>(dst, a, b, left_matrix, right_matrix, entry.children, cat,
                        tree.nodes[left].leaf(), tree.nodes[right].leaf(), log_categories[left] & bit,
                        log_categories[right] & bit, log_categories[id] & bit, id == tree.root, model,
                        tree.nodes[left].length.value_or(.1), tree.nodes[right].length.value_or(.1), rate);
                    continue;
                }
#if AIOI_APPLE_ARM64_CLANG21_RELEASE || AIOI_NATIVE_AVX20_ENABLED || AIOI_ARM_NATIVE_BRANCH_SLICES
                if (share_projections) {
                    const auto& left_classes = classes.nodes[left];
                    const auto& right_classes = classes.nodes[right];
                    const bool left_tip = tree.nodes[left].leaf(), right_tip = tree.nodes[right].leaf();
                    const auto left_rows = left_tip ? left_classes.masks.size() : left_classes.children.size();
                    const auto right_rows = right_tip ? right_classes.masks.size() : right_classes.children.size();
                    const auto child_rows = left_rows + right_rows, parent_rows = entry.children.size();
                    constexpr auto max_rows = (2 * 1024 * 1024) / (States * sizeof(double));
                    // Projecting multiple rows at once can pay even when most classes are unique.
                    const bool reuse = child_rows <= parent_rows + parent_rows / 2;
#if AIOI_ARM_NATIVE_BRANCH_SLICES
                    const bool grouped = States == 20 || (tree.nodes.size() >= 8191 && !fpcr);
#elif AIOI_APPLE_ARM64_CLANG21_RELEASE
                    const bool grouped = paired;
#elif AIOI_X86_LG_BRANCH_PROFILE_AVX
                    const bool grouped = Categories == 1 && tree.nodes.size() >= 8191 &&
                        (States == 20 || (AIOI_ORDERED_R4 && frontier_end != 0));
#else
                    constexpr bool grouped = false;
#endif
                    if (rate != 0 && parent_rows >= 8 && (reuse || grouped) &&
                        child_rows <= max_rows) {
                        // Both projections overwrite every entry. Avoid clearing
                        // scratch when a larger parent follows a smaller one.
                        if (projected_classes.size() < States * child_rows)
                            projected_classes.resize(States * child_rows);
                        double* left_projected = projected_classes.data();
                        double* right_projected = left_projected + States * left_rows;
#if AIOI_ARM_NATIVE_BRANCH_SLICES || AIOI_APPLE_ARM64_CLANG21_RELEASE
                        if constexpr (States == 20) {
                            project_lg_classes<Categories>(left_projected, a, left_rows, left_classes.masks, cat, left_matrix);
                            project_lg_classes<Categories>(right_projected, b, right_rows, right_classes.masks, cat, right_matrix);
                        } else if (grouped) {
                            project_dna_classes<Categories>(left_projected, a, left_rows, left_classes.masks, cat, left_matrix);
                            project_dna_classes<Categories>(right_projected, b, right_rows, right_classes.masks, cat, right_matrix);
                        } else
#endif
                        {
                            project_classes<States, Categories>(left_projected, a, left_rows, left_classes.masks, cat, left_matrix, grouped);
                            project_classes<States, Categories>(right_projected, b, right_rows, right_classes.masks, cat, right_matrix, grouped);
                        }
#if AIOI_ORDERED_R4
                        if constexpr (States == 20 && Categories == 1) {
                            if (grouped) {
                                combine_rows<20, false>(dst, left_projected, right_projected, a, b, entry.children);
                                continue;
                            }
                        }
                        if constexpr (States == 4 && Categories == 1) {
                            if (grouped && parent_rows >= 32 && classes.root_classes.size() <= 2048 &&
                                classes.root_classes.size() >= 512) {
                                combine_dna(dst, left_projected, right_projected, a, b, entry.children);
                                continue;
                            }
                        }
#endif
                        // The projected buffers hold one vector per class. Scales retain the current category stride.
                        native_inside_class_rows<States, false, true>(
                            dst.partials.data(), dst.scales.data(), left_projected, a.scales.data(),
                            right_projected, b.scales.data(), left_matrix.data(), right_matrix.data(),
                            parent_rows, Categories, cat, true, nullptr, true, true, entry.children.data(), 0, defer_scaling);
                        continue;
                    }
                }
#endif
                native_inside_class_rows<States, States == 20 && ordered_arm_protein, true>(
                    dst.partials.data(), dst.scales.data(), a.partials.data(), a.scales.data(),
                    b.partials.data(), b.scales.data(), left_matrix.data(), right_matrix.data(),
                    entry.children.size(), Categories, cat, rate == 0, nullptr,
                    tree.nodes[left].leaf(), tree.nodes[right].leaf(), entry.children.data(), 0, defer_scaling);
            }
        }
    }

    template<std::size_t States>
    void prune_category(const Tree& tree, const Substitution& model, unsigned cat,
                        std::span<const double> factors,std::span<const double> columns,
                        std::span<const std::uint8_t> log_categories, bool frontier_worker = false,
                        std::latch* frontier_ready = nullptr, const std::exception_ptr* remote_error = nullptr) {
        auto& storage = frontier_worker ? frontier_categories[cat] : categories[cat];
        // A different model can have different eigenvectors even at the same effective length.
        // Both signed zeros map to positive zero, so this key cannot be a cache hit.
        storage.keys.fill(std::bit_cast<std::uint64_t>(-0.0));
        auto copy_transition = [&](double length, std::span<double> out) {
            const auto key = std::bit_cast<std::uint64_t>(length == 0 ? 0. : length);
            auto mixed = (key ^ (key >> 30)) * UINT64_C(0xbf58476d1ce4e5b9);
            mixed ^= mixed >> 27;
            const auto slot = mixed % storage.keys.size();
            auto* cached = storage.matrices.data() + slot * States * States;
            if (storage.keys[slot] != key) {
#if AIOI_ORDERED_R4
                if (States == 4 && projected_dna && length > short_transition_distance && std::isfinite(length)) {
                    fit_dna_transition(model, length, factors, cached);
                } else
#endif
                    fill_cached_transition(model,length,factors,columns,std::span(cached,States*States));
                storage.keys[slot] = key;
            }
            std::copy_n(cached, out.size(), out.begin());
        };
        const auto schedule = std::span(classes.order);
        if (frontier_worker) {
            prune<States, 1>(tree, model, storage.pruning, cat, log_categories, copy_transition,
                             schedule.first(frontier_end));
            return;
        }
        if (frontier_ready) {
            prune<States, 1>(tree, model, storage.pruning, cat, log_categories, copy_transition,
                             schedule.subspan(frontier_end, frontier_join - frontier_end));
            frontier_ready->wait();
            if (*remote_error) return;
            const auto& external = frontier_categories[cat].pruning;
            prune<States, 1>(tree, model, storage.pruning, cat, log_categories, copy_transition,
                             schedule.subspan(frontier_join), &external);
        } else {
            prune<States, 1>(tree, model, storage.pruning, cat, log_categories, copy_transition, schedule);
        }
        const auto& entry = classes.nodes[tree.root];
        const auto& root = storage.pruning.slots[entry.slot];
        for (std::size_t row = 0; row < entry.children.size(); ++row) {
            const auto dest = row * 4 + cat;
            std::copy_n(root.partials.data() + row * States, States, combined_root.partials.data() + dest * States);
            combined_root.scales[dest] = root.scales[row];
        }
    }

    double add_root_score(const Tree& tree, const Impl& kernel, std::span<const double> weights,
                          bool serial_fit, double accumulated) const {
        const auto& root = serial_fit ? serial.slots[classes.nodes[tree.root].slot] : combined_root;
        return weighted_root_log_likelihood(kernel.substitution, weights, root.partials, root.scales,
                                            tree.nodes[tree.root].leaf(), classes.root_classes, accumulated);
    }
};

namespace {
struct ModelFitLaneResourceRefusal {};
bool recoverable_fit_resource_failure(std::exception_ptr failure);
}

namespace {
constexpr unsigned maximum_fit_trials=8;
class FitTasks {
public:
    explicit FitTasks(std::size_t width) {
        threads_.reserve(width-1);
        for(std::size_t lane=1; lane<width; ++lane)
            threads_.emplace_back([this,lane](std::stop_token stop) { worker(stop,lane); });
    }

    template<class Task>
    void run(Task& task,std::size_t width) {
        {
            std::lock_guard lock(mutex_);
            context_=&task;
            invoke_=[](const void* context,std::size_t lane) { (*static_cast<const Task*>(context))(lane); };
            width_=width;
            pending_=width-1;
            ++generation_;
        }
        ready_.notify_all();
        task(0);
        std::unique_lock lock(mutex_);
        done_.wait(lock,[this] { return pending_==0; });
    }

private:
    void worker(std::stop_token stop,std::size_t lane) {
        std::size_t seen=0;
        std::unique_lock lock(mutex_);
        while(ready_.wait(lock,stop,[&] { return seen!=generation_; })) {
            seen=generation_;
            if(lane>=width_) continue;
            auto* context=context_;
            const auto invoke=invoke_;
            lock.unlock();
            invoke(context,lane);
            lock.lock();
            if(--pending_==0) done_.notify_one();
        }
    }

    std::mutex mutex_;
    std::condition_variable_any ready_;
    std::condition_variable done_;
    std::size_t generation_=0,width_=0,pending_=0;
    const void* context_=nullptr;
    void (*invoke_)(const void*,std::size_t)=nullptr;
    std::vector<std::jthread> threads_;
};

struct BeagleCandidatePruning {
    static constexpr unsigned width=8;
    BeagleCandidatePruning(int handle,std::size_t patterns,unsigned limit)
        : instance(beagle::getBeagleInstance(handle)),concurrency(limit ? std::min(width,limit) : width),
          workers(concurrency) {
        if(!instance) throw Error(ExitCode::resource,"Missing synchronous BEAGLE instance");
        std::vector<int> partitions(patterns);
        for(std::size_t site=0;site<patterns;++site)
            partitions[site]=static_cast<int>(site*width/patterns);
        checked(beagleSetPatternPartitions(handle,width,partitions.data()),"candidate pruning partitions");
    }

    void prepare(std::size_t operations) {
        for(auto& batch:batches) batch.resize(operations*BEAGLE_PARTITION_OP_COUNT);
    }

    void update(std::span<const BeagleOperation> operations) {
        std::array<std::exception_ptr,width> errors;
        auto run=[&](std::size_t lane) noexcept {
            auto& batch=batches[lane];
            for(std::size_t i=0;i<operations.size();++i) {
                const auto& op=operations[i];
                const std::array<int,BEAGLE_PARTITION_OP_COUNT> fields{
                    op.destinationPartials,op.destinationScaleWrite,op.destinationScaleRead,
                    op.child1Partials,op.child1TransitionMatrix,op.child2Partials,op.child2TransitionMatrix,
                    static_cast<int>(lane),BEAGLE_OP_NONE};
                std::copy(fields.begin(),fields.end(),batch.data()+i*fields.size());
            }
            try {
                // The pinned synchronous CPU implementation writes only the
                // partition's site range in each partial and local scaler.
                // Matrices and the instance registry are outside this dispatch.
                checked(instance->updatePartialsByPartition(batch.data(),static_cast<int>(operations.size())),
                        "partitioned candidate pruning");
            } catch(...) {errors[lane]=std::current_exception();}
        };
        auto prune=[&](std::size_t worker) {
            for(auto lane=worker;lane<width;lane+=concurrency) run(lane);
        };
        workers.run(prune,concurrency);
        for(const auto& error:errors) if(error) std::rethrow_exception(error);
    }

    beagle::BeagleImpl* const instance;
    std::array<std::vector<int>,width> batches;
    const unsigned concurrency;
    FitTasks workers;
};
}

struct SequenceLikelihood::FixedModelFit::Workspace {
    const unsigned workers;
    const bool recover_lane_resources;
    const bool persistent_category_workers;
    std::vector<double> edge_log_length;
    std::vector<std::array<double,4>> state_width;
    std::size_t max_span = 0;
    bool has_log_categories = false;
    std::vector<std::uint8_t> log_categories;
    double shortest_log_length=std::numeric_limits<double>::infinity();
    std::optional<PatternBand> first;
    std::unique_ptr<PatternBand> second;
    std::unique_ptr<FitTasks> pruning_workers;

#if AIOI_APPLE_ARM64_CLANG21_RELEASE && AIOI_ORDERED_R4
    // The serial CPU fit uses one local scale across all four categories.
    // Unlike the shared-root evaluator, it must never sum subtree totals
    // or normalize categories separately. Keep only the observation plan
    // across trials. Every projected vector is overwritten after install.
    std::vector<double> flat_scales;

    Workspace() : workers(1), recover_lane_resources(false), persistent_category_workers(false) {}

    bool prepare_flat(const Tree& tree, const Impl& kernel) {
        const auto sites = kernel.patterns.masks.size();
        auto layout = std::make_shared<PatternBand::Layout>(
            tree, kernel.patterns.masks, kernel.taxa, true);
        std::size_t rows = 0;
        for (const auto& node : layout->nodes) rows += node.children.size();
        // On a comb almost every internal row can be unique. Avoid the
        // indexed gathers unless they remove at least half the rows.
        if (!rows || rows > layout->scale_classes.size() / 2) return false;
        // Upload LG root rows directly in BEAGLE pattern order. Interning
        // gives consecutive first-occurrence IDs, so this requires unique
        // root patterns, as supplied by global pattern compression.
        if (kernel.substitution.states == 20 && layout->nodes[tree.root].size() != sites) return false;
        attach_flat(tree, kernel, std::move(layout));
        return true;
    }

    void attach_flat(const Tree& tree, const Impl& kernel, std::shared_ptr<const PatternBand::Layout> layout) {
        flat_scales.resize(kernel.patterns.masks.size());
        first.emplace(tree, kernel, kernel.patterns.masks, true, std::move(layout));
    }

    // Match the pinned CPU4 expression, including contraction of its
    // initial pair. The shared-root DNA projection starts from zero.
    static double cpu4_dot(const double* row, const double* x) {
        return row[0]*x[0] + row[1]*x[1] + row[2]*x[2] + row[3]*x[3];
    }

    static void project_flat_dna(double* rows, const PatternBand::Layout::NodeClasses& entry,
                                 const std::array<double,16>& matrix, bool compact) {
        const auto columns = transpose_native<4>(matrix.data());
        for (std::size_t k = 0; k < entry.masks.size(); ++k) {
            const auto mask = entry.masks[k];
            if (compact) {
                std::copy_n(columns.data() + 4*std::countr_zero(mask), 4, rows + k*4);
            } else {
                std::array<double,4> tip;
                for (unsigned j = 0; j < 4; ++j) tip[j] = (mask >> j) & 1u;
                for (unsigned i = 0; i < 4; ++i) rows[k*4+i] = cpu4_dot(matrix.data()+4*i, tip.data());
            }
        }
        // Vectorize over destination states, retaining the same dot product.
        for (std::size_t k = 0; k < entry.children.size(); ++k) {
            auto* x = rows + k*4;
            const double a = x[0], b = x[1], c = x[2], d = x[3];
            for (unsigned i = 0; i < 4; ++i)
                x[i] = columns[i]*a + columns[i+4]*b + columns[i+8]*c + columns[i+12]*d;
        }
    }

    // The compact fit projects in place. Finish the entire tile before
    // overwriting any input needed for the remaining parent states.
    template<unsigned Rows>
    static void project_lg_tile(double* rows, const double* matrix) {
        double out[Rows*20];
        aioi_beagle::protein_project_tile<Rows, 5, 20>(rows, matrix, [&](int k, int p, double sum) {
            out[k*20+p] = sum;
        });
        std::copy_n(out, Rows*20, rows);
    }

    static void project_flat_lg(double* rows, const PatternBand::Layout::NodeClasses& entry,
                                const std::array<double,400>& matrix, bool compact) {
        const auto count = entry.size();
        if (compact) {
            const auto columns = transpose_native<20>(matrix.data());
            for (std::size_t k = 0; k < count; ++k)
                std::copy_n(columns.data() + 20*std::countr_zero(entry.masks[k]), 20, rows + k*20);
            return;
        }
        for (std::size_t k = 0; k < entry.masks.size(); ++k)
            for (unsigned j = 0; j < 20; ++j) rows[k*20+j] = (entry.masks[k] >> j) & 1u;

        std::size_t k = 0;
        for (; k+4 <= count; k+=4) project_lg_tile<4>(rows + 20*k, matrix.data());
        for (; k < count; ++k) project_lg_tile<1>(rows + 20*k, matrix.data());
    }

    template<std::size_t States>
    double score_flat(const Tree& tree, Impl& kernel) {
        const auto& model = kernel.substitution;
        const auto& layout = first->classes;
        auto& slots = first->serial.slots;
        const auto* indices = layout.scale_classes.data();
        std::fill(flat_scales.begin(), flat_scales.end(), 0.);
        for (const auto id : layout.order) {
            const auto& node = tree.nodes[id];
            const auto& entry = layout.nodes[id];
            auto& dst = slots[entry.slot];
            const auto count = entry.size();
            if (!node.leaf()) {
                const auto& left = layout.nodes[node.children[0]];
                const auto& right = layout.nodes[node.children[1]];
                for (std::size_t cat = 0; cat < 4; ++cat) {
                    const auto* a = slots[left.slot].partials.data() + cat*left.size()*States;
                    const auto* b = slots[right.slot].partials.data() + cat*right.size()*States;
                    auto* out = dst.partials.data() + cat*count*States;
                    for (std::size_t k = 0; k < count; ++k) {
                        const auto [l,r] = entry.children[k];
                        for (unsigned i = 0; i < States; ++i) out[k*States+i] = a[l*States+i]*b[r*States+i];
                    }
                }
                aioi_beagle::scale_four_categories<States>(dst.partials.data(), dst.scales.data(), nullptr,
                                                          static_cast<int>(count), static_cast<int>(count));
                for (auto& sum : flat_scales) sum += dst.scales[*indices++];
            }
            if (id == tree.root) break;
            // Project on the incoming edge once per distinct child row.
            // A mixed tip uses dense partials even at its singleton sites.
            const bool compact = node.leaf() && kernel.compact_tips[kernel.taxa.at(node.label)];
            for (std::size_t cat = 0; cat < 4; ++cat) {
                std::array<double,States*States> matrix;
                kernel.copy_transition(node.length.value_or(.1)*model.rates[cat], matrix);
                auto* rows = dst.partials.data() + cat*count*States;
                if constexpr (States == 4) project_flat_dna(rows, entry, matrix, compact);
                else project_flat_lg(rows, entry, matrix, compact);
            }
        }
        timing_count(TimingCounter::native_matrices, layout.order.size()-1);
        timing_count(TimingCounter::native_partials, layout.order.size()/2);
        const auto& root = layout.nodes[tree.root];
        auto& output = slots[root.slot];
        const auto* partials = output.partials.data();
        double score = 0;
        if constexpr (States == 20) {
            // Let CPU-Double integrate categories and frequencies with its
            // actual contraction order. The model change invalidated all
            // internal buffers. Reuse one and leave its cache key invalid.
            const int buffer = static_cast<int>(kernel.taxa.size()), zero = 0, none = BEAGLE_OP_NONE;
            checked(beagleSetPartials(kernel.handle,buffer,partials),"root partials");
            double unscaled = 0;
            checked(beagleCalculateRootLogLikelihoods(kernel.handle,&buffer,&zero,&zero,&none,1,&unscaled),
                    "root likelihood");
            auto* logs = output.scales.data(); // local scales already consumed
            checked(beagleGetSiteLogLikelihoods(kernel.handle,logs),"root site likelihoods");
            for (std::size_t site = 0; site < flat_scales.size(); ++site)
                score += (logs[site] + flat_scales[site])*kernel.patterns.weights[site];
        } else {
            const auto stride = States * root.children.size();
            for (std::size_t site = 0; site < flat_scales.size(); ++site) {
                const auto* row = partials + States * layout.root_classes[site];
                std::array<double,States> integrated;
                for (unsigned i = 0; i < States; ++i) integrated[i] = row[i]*model.weights[0];
                for (unsigned cat = 1; cat < 4; ++cat)
                    for (unsigned i = 0; i < States; ++i) integrated[i] += row[cat*stride+i]*model.weights[cat];
                const double sum = cpu4_dot(model.frequencies.data(), integrated.data());
                score += (std::log(sum) + flat_scales[site])*kernel.patterns.weights[site];
            }
        }
        if (std::isnan(score)) checked(BEAGLE_ERROR_FLOATING_POINT,"root likelihood");
        if (score == std::numeric_limits<double>::infinity())
            throw Error(ExitCode::numerical,"Invalid sequence log likelihood");
        return score;
    }
#endif

    static constexpr std::size_t apple_lg_gradient_cells = 10'000 * 512;
    static bool lg_forest(const Impl& kernel) {
#if AIOI_ORDERED_R4
        // Two site bands repeat the complete edge schedule and often
        // project the same child classes. Keep the smaller Apple fits
        // on independent gradient lanes and bound the live forest slots.
        return kernel.substitution.states == 20 && kernel.shared_root && kernel.fit_threads_requested == 8 &&
               kernel.patterns.masks.size() <= 2048 && !detail::CpuBudget::cpu_limited() &&
               ordered_scale_group_environment() &&
               (!ordered_arm_protein || kernel.patterns.masks.size() > apple_lg_gradient_cells / kernel.taxa.size());
#else
        (void)kernel;
        return false;
#endif
    }
    static bool consider_frontier(const Tree& tree, const Impl& kernel, unsigned count) {
#if AIOI_NATIVE_AVX20_ENABLED || AIOI_ARM_NATIVE_BRANCH_SLICES || AIOI_APPLE_ARM64_CLANG21_RELEASE
        if (count != 8) return false;
        if (kernel.substitution.states == 4) {
#if AIOI_ORDERED_R4
#if AIOI_X86_DNA_BRANCH_ROWS_AVX
            if (!native_avx20_available()) return false;
#endif
            return kernel.shared_root && kernel.fit_threads_requested == 8 &&
                   kernel.patterns.masks.size() >= 512 && kernel.patterns.masks.size() <= 2048 &&
                   !detail::CpuBudget::cpu_limited() && ordered_scale_group_environment();
#else
            return false;
#endif
        }
        if (kernel.substitution.states != 20) return false;
#if AIOI_NATIVE_AVX20_ENABLED
        if (!native_avx20_available()) return false;
#elif AIOI_APPLE_ARM64_CLANG21_RELEASE
        // Preserve the two-band layout used by independent gradient trials.
        if (!ordered_scale_group_environment() ||
            kernel.patterns.masks.size() <= apple_lg_gradient_cells / kernel.taxa.size()) return false;
#else
        std::uint64_t fpcr = 0;
        __asm__ volatile("mrs %0, fpcr" : "=r"(fpcr));
        if (fpcr) return false;
#endif
        if (lg_forest(kernel)) return true;
        // Reject markedly unbalanced topologies before constructing a full
        // class layout. The exact work estimate can narrow eligibility again.
        const auto minimum = (tree.nodes.size() * 36 + 99) / 100;
        const auto maximum = tree.nodes.size() * 64 / 100;
        std::vector<std::size_t> subtree_size(tree.nodes.size(),1);
        for (const auto id : postorder(tree)) {
            for (const auto child : tree.nodes[id].children) subtree_size[id] += subtree_size[child];
            if (subtree_size[id] >= minimum && subtree_size[id] <= maximum) return true;
        }
        return false;
#else
        (void)tree;
        (void)kernel;
        (void)count;
        return false;
#endif
    }

    Workspace(const Tree& tree, const Impl& kernel, unsigned worker_count,
              bool recover_resources = false, bool persistent_categories = false,
              std::shared_ptr<const PatternBand::Layout> layout = {})
        : workers(worker_count), recover_lane_resources(recover_resources),
          persistent_category_workers(persistent_categories),
          edge_log_length(tree.nodes.size()),log_categories(tree.nodes.size()) {
        const auto masks = std::span(kernel.patterns.masks);
        const bool try_frontier = consider_frontier(tree, kernel, workers);
        if (workers == 8) {
            if (try_frontier) {
                const bool forest = kernel.substitution.states == 4 || lg_forest(kernel);
                try {
                    auto frontier_layout=std::make_shared<PatternBand::Layout>(tree,masks,kernel.taxa);
                    first.emplace(tree,kernel,masks,false,frontier_layout,true);
                    if (!first->prepare_frontier(tree,*frontier_layout,kernel.substitution.states,forest)) first.reset();
                } catch (const std::bad_alloc&) {
                    if (!forest) throw;
                    first.reset(); // Retry with the original two smaller site bands.
                }
            }
            if (!first) {
                first.emplace(tree, kernel, masks.first(masks.size() / 2), false);
                second = std::make_unique<PatternBand>(tree, kernel, masks.subspan(masks.size() / 2), false);
            }
        } else first.emplace(tree, kernel, masks, workers == 1, std::move(layout));
        std::vector<std::size_t> span_counts(tree.nodes.size());
        for (NodeId id : first->classes.order) {
            for (NodeId child : tree.nodes[id].children) {
                const double length = tree.nodes[child].length.value_or(.1);
                edge_log_length[child] = length > 0 ? std::log2(length) : -std::numeric_limits<double>::infinity();
                if (length > 0) shortest_log_length = std::min(shortest_log_length, edge_log_length[child]);
                span_counts[id] += length > 0 ? 1 : span_counts[child];
            }
            max_span = std::max(max_span, span_counts[id]);
        }
    }

    void prepare_scaling(const Tree& tree, const Substitution& model) {
        // If t>0, uniformization of e^(sQ) at s=min(t,1/lambda) gives
        // Pij(t) >= e^-1 min(qij) s. Multiplication by P(t-s) preserves
        // that floor. The sum of the two child widths bounds each positive
        // parent partial relative to its maximum, including along zero edges.
        double minimum_q = std::numeric_limits<double>::infinity(), lambda = 0;
        for (std::size_t i = 0; i < model.states; ++i) {
            lambda = std::max(lambda, -model.q[i * model.states + i]);
            for (std::size_t j = 0; j < model.states; ++j)
                if (i != j) minimum_q = std::min(minimum_q, model.q[i * model.states + j]);
        }
        constexpr double safe_width = 800.0;  // Leave room for the last transition product and root integration.
        const bool extreme_root = *std::min_element(model.frequencies.begin(), model.frequencies.end()) < 0x1p-64;
        const double offset = std::numbers::log2e - std::log2(minimum_q);
        const double log_lambda = std::log2(lambda);
        std::array<double, 4> rate_bits;
        double widest_edge = 0;
        for (std::size_t cat = 0; cat < 4; ++cat) {
            rate_bits[cat] = model.rates[cat] > 0 ? -std::log2(model.rates[cat]) : 0.0;
            if (model.rates[cat] > 0 && std::isfinite(shortest_log_length))
                widest_edge = std::max(widest_edge, offset + std::max(log_lambda, rate_bits[cat] - shortest_log_length));
        }
        if (!extreme_root && (max_span == 0 || widest_edge * static_cast<double>(max_span) <= safe_width)) {
            if (has_log_categories) std::fill(log_categories.begin(), log_categories.end(), 0);
            has_log_categories = false;
            return;
        }
        has_log_categories = true;
        state_width.resize(tree.nodes.size());
        for (NodeId id : first->classes.order) {
            if (tree.nodes[id].leaf()) continue;
            std::uint8_t mask = 0;
            for (std::size_t cat = 0; cat < 4; ++cat) {
                double width = 0;
                if (model.rates[cat] > 0) {
                    for (NodeId child : tree.nodes[id].children) {
                        const double log_length = edge_log_length[child];
                        width += std::isfinite(log_length)
                            ? offset + std::max(log_lambda, rate_bits[cat] - log_length)
                            : state_width[child][cat];
                    }
                }
                state_width[id][cat] = width;
                if (width > safe_width || (id == tree.root && extreme_root)) {
                    mask |= static_cast<std::uint8_t>(1U << cat);
                }
            }
            log_categories[id] = mask;
        }
    }
    void ensure_pruning_workers() {
        if(!pruning_workers) pruning_workers=std::make_unique<FitTasks>(workers);
    }

    template<std::size_t States>
    void prune_parallel(const Tree& tree, Impl& kernel) {
        const auto& model=kernel.substitution;
        const auto columns=kernel.protein_transition_columns();
        std::array<double, States * States> factors;
        for (std::size_t i = 0; i < States; ++i)
            for (std::size_t j = 0; j < States; ++j)
                factors[i * States + j] = std::sqrt(model.frequencies[j] / model.frequencies[i]);
        std::array<std::exception_ptr, 8> errors{};
        std::array<std::latch, 4> ready{std::latch{1}, std::latch{1}, std::latch{1}, std::latch{1}};
        const bool frontier = first->frontier_end != 0;
        auto run = [&](unsigned worker) {
            if (frontier) {
                const auto cat = worker % 4;
                const bool cut_worker = worker >= 4;
#if AIOI_ORDERED_R4
                // Both workers see the same rate. There is no cut to
                // join when the consumer can compute the root directly.
                if (model.rates[cat] == 0 && !has_log_categories &&
                    tree.nodes.size() == 2 * kernel.taxa.size() - 1) {
                    if (!cut_worker) first->identity_root<States>(kernel.patterns, cat);
                    return;
                }
#endif
                try {
                    first->prune_category<States>(tree, model, cat, factors, columns, log_categories,
                                                 cut_worker, &ready[cat], &errors[cat + 4]);
                } catch (...) {
                    errors[worker] = std::current_exception();
                }
                if (cut_worker) ready[cat].count_down();
                return;
            }
            try {
                const unsigned jobs = second ? 8 : 4;
                for (unsigned job = worker; job < jobs; job += workers) {
                    auto& band = job < 4 ? *first : *second;
                    band.prune_category<States>(tree, model, job % 4, factors, columns, log_categories);
                }
            } catch (...) {
                errors[worker] = std::current_exception();
            }
        };
        auto* session = TimingSession::current();
        std::array<TimingSession::WorkerMetrics, 7> metrics{};
        std::exception_ptr launch_error;
        if(persistent_category_workers || std::getenv("AIOI_FIT_REUSE")) {
            try {
                ensure_pruning_workers();
            } catch(...) {
                if(!recover_lane_resources) throw;
                launch_error=std::current_exception();
            }
            if(!launch_error) {
                const auto prune=[&](std::size_t worker) noexcept {
                    if(worker==0) { run(0); return; }
                    TimingSession local(session!=nullptr);
                    { TimingScope pruning(TimingPhase::native_prepare); run(static_cast<unsigned>(worker)); }
                    if(session) metrics[worker-1]=local.worker_metrics();
                };
                TimingScope dispatch(TimingPhase::fit_band_dispatch);
                pruning_workers->run(prune,workers);
            }
        } else {
            std::vector<std::jthread> threads;
            auto launch = [&](unsigned worker) {
                threads.emplace_back([&, worker] {
                    TimingSession local(session != nullptr);
                    {
                        TimingScope pruning(TimingPhase::native_prepare);
                        run(worker);
                    }
                    if (session) metrics[worker - 1] = local.worker_metrics();
                });
            };
            try {
                threads.reserve(workers - 1);
                // Start every producer before consumers can block on their latch.
                if (frontier)
                    for (unsigned worker = 4; worker < 8; ++worker) launch(worker);
                for (unsigned worker = 1; worker < (frontier ? 4 : workers); ++worker) launch(worker);
            } catch (...) {
                if (!recover_lane_resources) throw;
                // The four-category layout has no inter-worker dependencies.
                // Join launched workers before deciding whether to retry.
                launch_error = std::current_exception();
            }
            if (!launch_error) run(0);
        }
        if (session && !launch_error)
            for (unsigned w = 1; w < workers; ++w) session->merge_worker(metrics[w - 1], workers);
        for (const auto& error : errors)
            if (error) std::rethrow_exception(error);
        if (launch_error) {
            if (recoverable_fit_resource_failure(launch_error)) throw ModelFitLaneResourceRefusal{};
            std::rethrow_exception(launch_error);
        }
    }

    template<std::size_t States>
    double score(const Tree& tree, Impl& kernel, bool defer_gtr_scaling = false) {
        prepare_scaling(tree,kernel.substitution);
        if constexpr (States == 4) {
            first->defer_scaling = defer_gtr_scaling && !has_log_categories;
#if AIOI_ORDERED_R4
            // A whole traversal must agree on the slot representation.
            // In particular, never feed a projected vector into log_rows.
            first->projected_dna = !has_log_categories && !second && workers > 1 &&
                kernel.shared_root && tree.nodes.size() >= 8191 && first->classes.root_classes.size() <= 2048 &&
                ordered_scale_group_environment();
#if AIOI_X86_DNA_BRANCH_ROWS_AVX
            // Each of four category workers owns a full postorder's slots,
            // even when two warm trials share the immutable class layout.
            const auto tips = kernel.taxa.size();
            const bool whole_tree = workers == 4 && tips >= 8192 && tips <= 16384 &&
                tree.nodes.size() == 2 * tips - 1 && first->classes.root_classes.size() >= 512 &&
                !MemoryBudget::current() && !detail::CpuBudget::cpu_limited();
            first->projected_dna = first->projected_dna && (first->frontier_end || whole_tree) &&
                native_avx20_available();
#endif
#endif
            if (second) second->defer_scaling = first->defer_scaling;
        }
        {
            TimingScope timing(TimingPhase::native_prepare);
            timing_count(TimingCounter::sequence_checked_rows, first->classes.order.size());
            timing_count(TimingCounter::native_partials, first->classes.order.size());
            timing_count(TimingCounter::native_matrices, first->classes.order.size() - 1);
            if (workers == 1) {
                first->prune<States, 4>(tree, kernel.substitution, first->serial, 0, log_categories, [&](double length, std::span<double> out) {
                    kernel.copy_transition(length, out);
                }, first->classes.order);
            } else {
                prune_parallel<States>(tree, kernel);
                kernel.model_fit_workers_used = std::max(kernel.model_fit_workers_used, workers);
            }
        }
        // Carry the first band's sum into the second to retain the original pattern order.
        const auto weights = std::span(kernel.patterns.weights);
        const auto split = first->classes.root_classes.size();
        const double total = first->add_root_score(tree, kernel, weights.first(split), workers == 1, 0.);
        return second ? second->add_root_score(tree, kernel, weights.subspan(split), false, total) : total;
    }

};

namespace {
bool recoverable_fit_resource_failure(std::exception_ptr failure) {
    try {
        std::rethrow_exception(failure);
    } catch (const std::bad_alloc&) {
        return true;
    } catch (const std::system_error& error) {
        return error.code() == std::errc::resource_unavailable_try_again ||
               error.code() == std::errc::not_enough_memory;
    } catch (const Error& error) {
        return error.code() == ExitCode::resource;
    } catch (...) {
        return false;
    }
}
}

struct SequenceLikelihood::FixedModelFit::BeagleBands {
    static constexpr std::size_t minimum_patterns = 256, maximum_patterns = 512;
    static constexpr std::size_t minimum_gtr_patterns = 768, maximum_gtr_patterns = 1536;
    static constexpr std::size_t minimum_two_band_gtr_patterns_at_eight = 512;
    const std::shared_ptr<const FixedRootMatrixIds> matrix_plan;
    const std::size_t count;
    const bool matrix_fit;
    const bool lg_row_pad;
    std::array<std::size_t, 5> offsets{};
    const unsigned lane_workers;
    std::array<std::unique_ptr<SequenceLikelihood>, 4> lanes;
    std::array<double, maximum_gtr_patterns> sites;
    std::unique_ptr<FitTasks> pruning_workers;
    std::unique_ptr<Impl::MatrixBatch> shared_matrix_workers;
    std::unique_ptr<double[]> shared_matrix_tile;

    static bool supports_pattern_count(std::size_t states, std::size_t count, bool exactly_eight_workers) {
        if (states == 4) {
            const auto minimum = exactly_eight_workers ? minimum_two_band_gtr_patterns_at_eight : minimum_gtr_patterns;
            const bool short_exact_eight = exactly_eight_workers && count < minimum_gtr_patterns;
            return count >= minimum && count <= maximum_gtr_patterns &&
                   (short_exact_eight || count % 2 == 0);
        }
        return count >= minimum_patterns && count <= maximum_patterns && count % 2 == 0;
    }

    static bool worth_splitting(const Impl& kernel) {
        const auto& masks = kernel.patterns.masks;
        const auto width = masks.size() / 2;
        const auto states = kernel.substitution.states;
        const auto state_limit = std::uint64_t{1} << states;
        std::size_t compact_site_gain = 0;
        for (std::size_t tip = 0; tip < kernel.patterns.taxa.size(); ++tip) {
            const auto one_hot = [tip, state_limit](const auto& column) {
                return std::has_single_bit(column[tip]) && column[tip] < state_limit;
            };
            const bool left = std::all_of(masks.begin(), masks.begin() + width, one_hot);
            const bool right = std::all_of(masks.begin() + width, masks.end(), one_hot);
            if (left != right) compact_site_gain += left ? width : masks.size() - width;
        }
        // Charge the second transition-matrix allocation against the saving
        // in tip partials. These layouts have 2 matrix rows per tip.
        const auto bytes_saved = compact_site_gain * states * 4 * sizeof(double);
        // The four-state BEAGLE resource allocates an extra column.
        const auto matrix_columns = states == 4 ? 5 : states;
        const auto extra_matrix_bytes = kernel.patterns.taxa.size() * 2 * 4 * states * matrix_columns * sizeof(double);
        return bytes_saved >= 2 * extra_matrix_bytes;
    }

    static bool supports_four_gtr_bands(const Impl& kernel) {
        if (kernel.substitution.states != 4 || !kernel.model_fit_supports_eight || !kernel.synchronous_scalar_dna)
            return false;
        const auto sites = kernel.patterns.masks.size();
        if (standard_four_band_gtr_width(sites)) return true;
        if (sites < minimum_two_band_gtr_patterns_at_eight || sites >= minimum_gtr_patterns || sites % 2)
            return false;
        const auto& masks = kernel.patterns.masks;
        const auto tips = kernel.taxa.size();
        std::array<std::size_t, 5> offsets{};
        for (std::size_t lane = 0; lane < offsets.size(); ++lane)
            offsets[lane] = sites * lane / 4;
        std::array<std::size_t, 4> quarter_compact{};
        std::array<std::size_t, 2> half_compact{};
        for (std::size_t tip = 0; tip < tips; ++tip) {
            const auto one_hot = [tip](const auto& column) {
                const auto mask = column[tip];
                return std::has_single_bit(mask) && mask < 16;
            };
            std::array<bool, 4> compact{};
            for (std::size_t lane = 0; lane < compact.size(); ++lane) {
                compact[lane] = std::all_of(masks.begin() + offsets[lane], masks.begin() + offsets[lane + 1], one_hot);
                quarter_compact[lane] += compact[lane];
            }
            half_compact[0] += compact[0] && compact[1];
            half_compact[1] += compact[2] && compact[3];
        }

        // Scalar four-state BEAGLE has no site/partial padding and one extra
        // transition matrix column. Count packed tip states as integer rows.
        constexpr std::size_t dense_tip_site_bytes = 4 * 4 * sizeof(double);
        constexpr std::size_t matrix_bytes = 4 * 5 * 4 * sizeof(double);
        const auto payload = [tips](std::size_t width, std::size_t compact) {
            return (tips - compact) * width * dense_tip_site_bytes + compact * width * sizeof(int) +
                   2 * tips * matrix_bytes;
        };
        std::size_t quarter_total = 0, quarter_peak = 0, half_total = 0, half_peak = 0;
        for (std::size_t lane = 0; lane < quarter_compact.size(); ++lane) {
            const auto bytes = payload(offsets[lane + 1] - offsets[lane], quarter_compact[lane]);
            quarter_total += bytes;
            quarter_peak = std::max(quarter_peak, bytes);
        }
        for (const auto compact : half_compact) {
            const auto bytes = payload(sites / 2, compact);
            half_total += bytes;
            half_peak = std::max(half_peak, bytes);
        }
        return half_total >= quarter_total + 128ULL * 1024 * 1024 && 5 * quarter_peak <= 3 * half_peak;
    }

    static constexpr std::size_t lg_four_patterns = 472;
    static constexpr std::size_t lg_four_taxa = 10000;

    static std::size_t lg_tip_matrix_bytes(std::size_t bands,std::size_t compact_tips,std::size_t matrix_count) {
        // CPU-AVX20-Double has 20 partial states, 21 matrix columns,
        // four categories and no pattern padding. Compact states use ints.
        constexpr std::size_t dense_bytes=20*4*sizeof(double);
        constexpr std::size_t matrix_bytes=20*21*4*sizeof(double);
        const auto width=lg_four_patterns/bands;
        return width*((bands*lg_four_taxa-compact_tips)*dense_bytes + compact_tips*sizeof(int))
            + bands*matrix_count*matrix_bytes;
    }

    static std::shared_ptr<const FixedRootMatrixIds> lg_matrix_plan(
            const Impl& kernel,const Tree& tree,bool matrix_fit) {
        if(!matrix_fit || !kernel.model_fit_supports_eight || kernel.taxa.size()!=lg_four_taxa ||
           kernel.patterns.masks.size()!=lg_four_patterns || !kernel.fixed_root || !kernel.fixed_root->matches(tree))
            return {};
        auto matrices=plan_fixed_root_matrices(tree);
        if(!matrices) return {};
        const auto& masks=kernel.patterns.masks;
        constexpr std::size_t width=lg_four_patterns/4;
        constexpr std::uint64_t state_limit=std::uint64_t{1}<<20;
        std::size_t compact_two=0,compact_four=0;
        for(std::size_t tip=0;tip<lg_four_taxa;++tip) {
            const auto one_hot=[tip](const auto& column) {
                return std::has_single_bit(column[tip]) && column[tip]<state_limit;
            };
            std::array<bool,4> compact{};
            for(std::size_t lane=0;lane<compact.size();++lane) {
                const auto begin=masks.begin()+static_cast<std::ptrdiff_t>(lane*width);
                compact[lane]=std::all_of(begin,begin+width,one_hot);
                compact_four+=compact[lane];
            }
            compact_two+=(compact[0] && compact[1])+(compact[2] && compact[3]);
        }
        if(lg_tip_matrix_bytes(4,compact_four,static_cast<std::size_t>(matrices->count))>
           lg_tip_matrix_bytes(2,compact_two,2*lg_four_taxa)) return {};
        return matrices;
    }

    static constexpr std::size_t lg_interned_two_patterns = 195;

    static std::shared_ptr<const FixedRootMatrixIds> short_lg_matrix_plan(const Impl& kernel, const Tree& tree) {
        if (!kernel.model_fit_supports_eight || kernel.taxa.size() != lg_four_taxa ||
            kernel.patterns.masks.size() != lg_interned_two_patterns || !kernel.fixed_root ||
            !kernel.fixed_root->matches(tree)) return {};

        auto matrices = plan_fixed_root_matrices(tree);
        if (!matrices) return {};
        const auto& masks = kernel.patterns.masks;
        constexpr auto left_width = lg_interned_two_patterns / 2;
        constexpr auto right_width = lg_interned_two_patterns - left_width;
        std::size_t compact_site_gain = 0;
        for (std::size_t tip = 0; tip < kernel.taxa.size(); ++tip) {
            const auto one_hot = [tip](const auto& column) {
                return std::has_single_bit(column[tip]) && column[tip] < (std::uint64_t{1} << 20);
            };
            const bool left = std::all_of(masks.begin(), masks.begin() + left_width, one_hot);
            const bool right = std::all_of(masks.begin() + left_width, masks.end(), one_hot);
            if (left != right) compact_site_gain += left ? left_width : right_width;
        }

        // The ordinary owner's matrix bank has 2 slots per tip. Each
        // private bank has one slot per distinct exact length.
        constexpr std::size_t compact_site_saving = 20 * 4 * sizeof(double) - sizeof(int);
        constexpr std::size_t matrix_bytes = 20 * 21 * 4 * sizeof(double);
        constexpr std::size_t required_saving = 128 * 1024 * 1024;
        const auto ordinary_matrices = 2 * kernel.taxa.size();
        const auto split_matrices = 2 * static_cast<std::size_t>(matrices->count);
        if (compact_site_gain * compact_site_saving + ordinary_matrices * matrix_bytes <
            split_matrices * matrix_bytes + required_saving) return {};
        return matrices;
    }

    static bool uninterned_narrow_lg_width(std::size_t width) {
        return width >= 176 && width <= 255 && width != lg_interned_two_patterns;
    }

    static bool supports_narrow_lg_bands(const Impl& kernel, const Tree& tree) {
        const auto& masks=kernel.patterns.masks;
        if(!kernel.model_fit_supports_eight || kernel.taxa.size()!=lg_four_taxa ||
           !uninterned_narrow_lg_width(masks.size()) || !kernel.fixed_root || !kernel.fixed_root->matches(tree))
            return false;
        const auto left_width=masks.size()/2;
        const auto right_width=masks.size()-left_width;
        const auto split=masks.begin()+static_cast<std::ptrdiff_t>(left_width);
        std::size_t compact_site_gain=0;
        for(std::size_t tip=0;tip<kernel.taxa.size();++tip) {
            const auto compact=[tip](const auto& column) {
                return std::has_single_bit(column[tip]) && column[tip]<(std::uint64_t{1}<<20);
            };
            const bool left=std::all_of(masks.begin(),split,compact);
            const bool right=std::all_of(split,masks.end(),compact);
            if(left!=right) compact_site_gain+=left?left_width:right_width;
        }
        constexpr std::size_t bytes_saved_per_site=20*4*sizeof(double)-sizeof(int);
        constexpr std::size_t bytes_per_matrix=20*21*4*sizeof(double);
        constexpr std::size_t required_saving=128*1024*1024;
        const auto extra_matrix_bytes=2*kernel.taxa.size()*bytes_per_matrix;
        return compact_site_gain*bytes_saved_per_site>=extra_matrix_bytes+required_saving;
    }

    static bool supports_three_lg_bands(const Impl& kernel, const Tree& tree, bool matrix_fit) {
        if (!matrix_fit || !kernel.model_fit_supports_eight || kernel.taxa.size() != lg_four_taxa ||
            kernel.patterns.masks.size() != 256 || !kernel.fixed_root || !kernel.fixed_root->matches(tree))
            return false;

        // These intervals refine both the two- and three-band partitions.
        constexpr std::array<std::ptrdiff_t, 5> offsets{0, 85, 128, 170, 256};
        constexpr std::uint64_t state_limit = std::uint64_t{1} << 20;
        const auto& masks = kernel.patterns.masks;
        std::size_t compact_two_sites = 0, compact_three_sites = 0;
        for (std::size_t tip = 0; tip < kernel.taxa.size(); ++tip) {
            const auto one_hot = [tip](const auto& column) {
                return std::has_single_bit(column[tip]) && column[tip] < state_limit;
            };
            std::array<bool, 4> compact{};
            for (std::size_t i = 0; i < compact.size(); ++i)
                compact[i] = std::all_of(masks.begin() + offsets[i], masks.begin() + offsets[i + 1], one_hot);
            compact_two_sites += 128 * ((compact[0] && compact[1]) + (compact[2] && compact[3]));
            compact_three_sites += 85 * (compact[0] + (compact[1] && compact[2])) + 86 * compact[3];
        }

        // Both partitions have 256 columns in total. Compare savings from
        // compact tips with the cost of one additional AVX20 matrix bank.
        constexpr auto bytes_saved_per_site = 20 * 4 * sizeof(double) - sizeof(int);
        constexpr auto bytes_per_matrix = 20 * 21 * 4 * sizeof(double);
        constexpr auto allowed_extra_bytes = 1024 * 1024;
        const auto extra_matrix_bytes = 2 * kernel.taxa.size() * bytes_per_matrix;
        return compact_three_sites * bytes_saved_per_site + allowed_extra_bytes >=
               compact_two_sites * bytes_saved_per_site + extra_matrix_bytes;
    }

    static bool supports_arm_two_bands(const Impl& kernel,bool matrix_fit) {
#if AIOI_ENABLE_COMPACT_TIPS && AIOI_ARM_NATIVE_BRANCH_SLICES
        if(!matrix_fit || kernel.share_requested || kernel.taxa.size()<8192 ||
           kernel.patterns.masks.size()<256 || kernel.model_fit_workers<4) return false;
        // The ordered site scores must use the same default FP modes in
        // every band and in the ordinary fixed-tree evaluator.
        std::uint64_t control=0;
        __asm__ volatile("mrs %0, fpcr" : "=r"(control));
        constexpr std::uint64_t special=(3ULL<<22)|(1ULL<<24)|(0x1fULL<<8)|(1ULL<<15)|3ULL;
        return !(control&special);
#else
        (void)kernel;
        (void)matrix_fit;
        return false;
#endif
    }

    BeagleBands(SequenceLikelihood& owner,const Tree& tree,bool beagle_matrix_fit,
                std::shared_ptr<const FixedRootMatrixIds> short_plan = {},bool row_pad=false,
                const BeagleBands* matching_bands=nullptr)
        : matrix_plan(short_plan ? std::move(short_plan) : lg_matrix_plan(*owner.impl_,tree,beagle_matrix_fit)),
          count(supports_arm_two_bands(*owner.impl_,beagle_matrix_fit) ? 2 :
                (!beagle_matrix_fit && supports_four_gtr_bands(*owner.impl_)) ||
                (matrix_plan && owner.impl_->patterns.masks.size() == lg_four_patterns)
                ? 4 : supports_three_lg_bands(*owner.impl_, tree, beagle_matrix_fit) ? 3 : 2),
          matrix_fit(beagle_matrix_fit),
          lg_row_pad(row_pad && matrix_fit && aioi_beagle::row_pad_environment() &&
              ((count==4 && matrix_plan) ||
               (count==2 && matrix_plan && owner.impl_->patterns.masks.size()==lg_interned_two_patterns &&
                owner.impl_->taxa.size()==10000) ||
               (count==2 && !matrix_plan && (owner.impl_->patterns.masks.size()==176 ||
                                             owner.impl_->patterns.masks.size()==184) &&
                owner.impl_->taxa.size()==10000) ||
               (count==3 && !matrix_plan && owner.impl_->patterns.masks.size()==256 &&
                owner.impl_->taxa.size()==10000))),
          lane_workers(matrix_fit ? owner.impl_->model_fit_workers / static_cast<unsigned>(count) : 1) {
        auto& kernel = *owner.impl_;
        if(kernel.fixed_root && !kernel.fixed_root->matches(tree)) kernel.promote_fixed_root();
        auto fixed_partials=kernel.fixed_root;
        if(!fixed_partials && supports_arm_two_bands(kernel,matrix_fit) &&
           tree.nodes.size()==2*kernel.taxa.size()-1) {
            // These private bands keep the same tree throughout the fit.
            // Trial replicas can use the same immutable slot layout.
            fixed_partials=matching_bands ? matching_bands->lanes.front()->impl_->fixed_root
                                        : make_fixed_root_partials(tree);
        }
        const auto& full = kernel.patterns;
        auto matrix_layout=matrix_plan;
        if(!matrix_layout && fixed_partials && full.masks.size()<=512 &&
           supports_arm_two_bands(kernel,matrix_fit)) {
            // Each exact branch length needs one matrix per private handle.
            matrix_layout=matching_bands ? matching_bands->lanes.front()->impl_->fixed_matrices
                                         : plan_fixed_root_matrices(tree);
        }
        owner.release_workspace();
        for (std::size_t lane = 0; lane <= count; ++lane)
            offsets[lane] = lane * full.masks.size() / count;
        for (std::size_t lane = 0; lane < count; ++lane) {
            const auto begin = static_cast<std::ptrdiff_t>(offsets[lane]);
            const auto end = static_cast<std::ptrdiff_t>(offsets[lane + 1]);
            auto part=matching_bands && matching_bands->count==count
                ? matching_bands->lanes[lane]->impl_->pattern_storage
                : std::make_shared<Patterns>(Patterns{full.taxa,
                    {full.masks.begin() + begin, full.masks.begin() + end},
                    {full.weights.begin() + begin, full.weights.begin() + end}});
            lanes[lane].reset(new SequenceLikelihood(
                std::make_unique<Impl>(std::move(part), kernel.substitution, kernel.incremental, false, 0,
                                       fixed_partials,true,matrix_layout,false,lg_row_pad)));
            lanes[lane]->set_model_fit_workers(lane_workers);
            if (full.masks.size() == lg_interned_two_patterns &&
                (!lanes[lane]->impl_->fixed_root || lanes[lane]->impl_->fixed_matrices != matrix_plan))
                throw Error(ExitCode::resource, "Short interned LG fit bands require synchronous fixed-root CPU resources");
            if (matrix_fit && uninterned_narrow_lg_width(full.masks.size()) && !lanes[lane]->impl_->fixed_root)
                throw Error(ExitCode::resource, "Narrow LG fit bands require synchronous fixed-root CPU resources");
            if (count == 3 && !lanes[lane]->impl_->fixed_root)
                throw Error(ExitCode::resource, "Three LG fit bands require synchronous fixed-root CPU resources");
            if (count == 4) {
                const auto& private_kernel=*lanes[lane]->impl_;
                if (matrix_fit && (!private_kernel.fixed_root || !private_kernel.fixed_matrices))
                    throw Error(ExitCode::resource, "Four LG fit bands require synchronous fixed-root CPU resources");
                if (!matrix_fit && !private_kernel.synchronous_scalar_dna)
                    throw Error(ExitCode::resource, "Four fit bands require synchronous scalar CPU resources");
            }
        }
    }

    bool share_matrices(const Tree& tree) {
        bool arm_share=false;
#if defined(__linux__) && AIOI_ENABLE_COMPACT_TIPS && AIOI_ARM_NATIVE_BRANCH_SLICES
        if(count==2 && matrix_fit &&
           lanes[0]->impl_->patterns.masks.size()+lanes[1]->impl_->patterns.masks.size()<=512) {
            std::uint64_t control=0;
            __asm__ volatile("mrs %0, fpcr" : "=r"(control));
            constexpr std::uint64_t special=(3ULL<<22)|(1ULL<<24)|(0x1fULL<<8)|(1ULL<<15)|3ULL;
            arm_share=!(control&special);
        }
#endif
        if (matrix_plan || MemoryBudget::current() ||
            (!arm_share && (count!=3 || !parallel_matrix_environment())))
            return false;
        std::array<Impl*,3> working{lanes[0]->impl_.get(),lanes[1]->impl_.get(),
                                   count==3?lanes[2]->impl_.get():nullptr};
        auto bands=std::span(working).first(count);
        auto& source=*bands.front();
        using Batch=Impl::MatrixBatch;
        constexpr auto values=Batch::categories*Batch::width;
        const auto nodes=tree.nodes.size();
        if ((!arm_share && !source.fixed_root) ||
            (source.fixed_root && !source.fixed_root->matches(tree)) ||
            source.evaluation_order.size()!=nodes || source.transition_cache.empty() ||
            !source.cache_transitions(source.substitution) || source.substitution.states!=20 ||
            source.substitution.rates.size()!=Batch::categories)
            return false;
        for (const auto* band:bands)
            if (band->fixed_root!=source.fixed_root || band->fixed_matrices!=source.fixed_matrices || band->handle<0 ||
                band->backend!=source.backend || band->model_token!=source.model_token ||
                !band->matrix_lengths.empty() || band->matrix_lengths.capacity()<nodes ||
                band->transition_cache.size()!=source.transition_cache.size() ||
                band->transition_keys!=source.transition_keys ||
                (arm_share ? band->evaluation_order!=source.evaluation_order : !band->protein_workspace))
                return false;
        if (!(arm_share ? source.backend.ends_with(":CPU (arm64):CPU-Double") :
                          source.backend.ends_with(":CPU-AVX20-Double")))
            return false;
        double max_rate=0;
        for (auto rate:source.substitution.rates) {
            if (!(rate>=0 && std::isfinite(rate))) return false;
            max_rate=std::max(max_rate,rate);
        }
        for (auto id:source.evaluation_order) {
            if (id==tree.root) continue;
            const auto length=tree.nodes[id].length.value_or(.1);
            if (!(length>=0 && std::isfinite(length) && std::isfinite(length*max_rate))) return false;
        }

        std::unique_ptr<double[]> tile;
        std::unique_ptr<Batch> temporary;
        auto* packet=shared_matrix_workers.get();
        const unsigned workers=arm_share?2:count*lane_workers;
        try {
            if(!packet) {
                tile=std::make_unique_for_overwrite<double[]>(Batch::edges*values);
                temporary=std::make_unique<Batch>(source);
                temporary->start(workers,false);
                packet=temporary.get();
                if(std::getenv("AIOI_FIT_MATRIX_REUSE")) {
                    shared_matrix_tile=std::move(tile);
                    shared_matrix_workers=std::move(temporary);
                }
            }
        } catch(const std::bad_alloc&) {
            return false;
        } catch(const std::system_error&) {
            return false;
        }
        auto& batch=*packet;
        double* const matrix_tile=shared_matrix_tile ? shared_matrix_tile.get() : tile.get();
        if (auto* timing=TimingSession::current()) timing->note_concurrency(workers);
        for (auto* band:bands)
            band->matrix_lengths.resize(nodes,std::numeric_limits<double>::quiet_NaN());
        const std::span<const NodeId> order=source.evaluation_order;
        std::array<NodeId,Batch::edges> edges;
        for (std::size_t begin=0;begin<order.size();begin+=Batch::edges) {
            const auto chunk=order.subspan(begin,std::min(Batch::edges,order.size()-begin));
            const bool computed=batch.plan(tree,chunk,true);
            if (computed) {
                batch.fill(matrix_tile);
                batch.finish_shared(matrix_tile);
            }
            std::size_t rows=0;
            for (auto id:chunk) {
                if (!source.needs_matrix(tree,id)) continue;
                if (!computed) {
                    const auto length=tree.nodes[id].length.value_or(.1);
                    for (std::size_t cat=0;cat<Batch::categories;++cat) {
                        const double effective=length*source.substitution.rates[cat];
                        source.copy_transition(effective,{matrix_tile+rows*values+cat*Batch::width,Batch::width});
                    }
                }
                edges[rows++]=id;
            }
            std::array<std::exception_ptr,3> errors;
            auto publish=[&](std::size_t lane) noexcept {
                auto& band=*bands[lane];
                try {
                    for (std::size_t row=0;row<rows;++row) {
                        const auto id=edges[row];
                        band.publish_lg_matrix(band.transition_id(id),matrix_tile+row*values,
                                               "shared fit transition matrix");
                        band.matrix_lengths[id]=tree.nodes[id].length.value_or(.1);
                    }
                } catch (...) {
                    errors[lane]=std::current_exception();
                }
            };
            batch.dispatch(publish,bands.size());
            for (const auto& error:errors)
                if (error && !recoverable_fit_resource_failure(error)) std::rethrow_exception(error);
            for (const auto& error:errors)
                if (error) std::rethrow_exception(error);
            timing_count(TimingCounter::sequence_matrices,bands.size()*rows);
        }
        for (std::size_t lane=1;lane<bands.size();++lane) {
            auto& band=*bands[lane];
            std::copy(source.transition_cache.begin(),source.transition_cache.end(),band.transition_cache.begin());
            band.transition_keys=source.transition_keys;
            band.transition_factors=source.transition_factors;
            if(!arm_share) band.protein_workspace->columns=source.protein_workspace->columns;
        }
        for (auto* band:bands) band->model_fit_workers_used=arm_share?1:lane_workers;
        if(arm_share) timing_count(TimingCounter::arm_shared_matrix_fits);
        return true;
    }

    void install(const Substitution& model) {
        for(std::size_t lane=0;lane<count;++lane) lanes[lane]->set_substitution(model);
    }

    unsigned workers_used() const {
        unsigned total=0;
        for(std::size_t lane=0;lane<count;++lane)
            total+=std::max(1u,lanes[lane]->model_fit_workers_used());
        return total;
    }

    double evaluate(const Tree& tree, const Patterns& patterns) {
        { TimingScope matrices(TimingPhase::fit_matrices); share_matrices(tree); }
        std::array<std::exception_ptr, 4> errors;
        std::exception_ptr launch_error;
        const auto run = [&](std::size_t lane) {
            try {
                auto& sequence = *lanes[lane];
                // Each lane owns its BEAGLE handle through the worker join.
                sequence.evaluate_impl(tree, nullptr, nullptr, matrix_fit ? FitWork::matrices : FitWork::none, false);
                checked(beagleGetSiteLogLikelihoods(sequence.impl_->handle, sites.data() + offsets[lane]), "fit band site likelihoods");
            } catch (...) {
                errors[lane] = std::current_exception();
            }
        };
        auto* session = TimingSession::current();
        std::array<TimingSession::WorkerMetrics, 3> metrics;
        const auto prune=[&](std::size_t lane) noexcept {
            if(lane==0) {run(lane); return;}
            try {
                TimingSession local(session!=nullptr);
                run(lane);
                if(session) metrics[lane-1]=local.worker_metrics();
            } catch(...) { errors[lane]=std::current_exception(); }
        };
        {
            TimingScope dispatch(TimingPhase::fit_band_dispatch);
            if(std::getenv("AIOI_FIT_REUSE")) {
                if(!pruning_workers) pruning_workers=std::make_unique<FitTasks>(count);
                pruning_workers->run(prune,count);
            } else {
                std::array<std::jthread, 3> workers;
                try {
                    for(std::size_t lane=1;lane<count;++lane)
                        workers[lane-1]=std::jthread(prune,lane);
                } catch(...) { launch_error=std::current_exception(); }
                if(!launch_error) prune(0);
            }
        }
        if (session && !launch_error)
            for (std::size_t lane = 1; lane < count; ++lane)
                session->merge_worker(metrics[lane - 1], count * lane_workers);
        // A recoverable failure may be retried; an independent scientific
        // error from either lane must still propagate.
        for (const auto& error : errors)
            if (error && !recoverable_fit_resource_failure(error)) std::rethrow_exception(error);
        if (launch_error) std::rethrow_exception(launch_error);
        for (const auto& error : errors)
            if (error) std::rethrow_exception(error);
        TimingScope reduce(TimingPhase::fit_ordered_sum);
        double total=0;
        for(std::size_t site=0;site<patterns.weights.size();++site)
            total+=sites[site]*patterns.weights[site];
        if (std::isnan(total) || total == std::numeric_limits<double>::infinity())
            throw Error(ExitCode::numerical, "Invalid sequence log likelihood");
        return total;
    }
};

SequenceLikelihood::FixedModelFit::FixedModelFit(SequenceLikelihood& owner, const Tree& tree, const Model& model,
                                               bool allow_category_trials, bool initial_fit)
    : owner_(owner), tree_(tree), model_(model), allow_category_trials_(allow_category_trials),
      use_classes_(false), defer_gtr_scaling_(initial_fit && model.base == "GTR"), beagle_matrix_fit_(false),
      four_category_dtlx_model_fit_(std::exchange(owner.impl_->four_category_dtlx_model_fit, false)) {
    const auto& kernel = *owner.impl_;
    // Model trials use a fixed tree. The compact workspace can also group
    // identical DNA subpatterns when branch verification uses flat scales.
    const bool flat_scales = kernel.incremental && kernel.share_requested && kernel.taxa.size() < 500;
    const bool flat_dna = flat_scales && model.base == "GTR";
    const bool eligible_backend=kernel.shared_root ||
        (kernel.adaptive_model_fit_classes && (kernel.beagle_subtree_scales || flat_dna));
    beagle_matrix_fit_=!kernel.shared_root && !kernel.block_patterns && !MemoryBudget::current() &&
        model.base=="LG" && model.asrv=="free-rate" && model.categories==4 && !model.invariant &&
        kernel.substitution.states==20 && kernel.substitution.rates.size()==4 && kernel.substitution.free_rate &&
        kernel.model_fit_workers>1 && tree.nodes.size()>=2047 && !tree.unrooted;
    try_beagle_bands_=BeagleBands::supports_arm_two_bands(kernel,beagle_matrix_fit_);
#if AIOI_ENABLE_COMPACT_TIPS && defined(AIOI_NATIVE_AVX20_ENABLED) && AIOI_NATIVE_AVX20_ENABLED
    const bool gtr_bands = !kernel.shared_root && !kernel.block_patterns && !MemoryBudget::current() &&
        !tree.unrooted && model.base=="GTR" && model.asrv=="free-rate" && model.categories==4 && !model.invariant &&
        kernel.substitution.states==4 && kernel.substitution.rates.size()==4 && kernel.substitution.free_rate;
    const auto pattern_count = kernel.patterns.masks.size();
    const bool supported_workers = kernel.model_fit_workers == 8 ||
        (gtr_bands && (kernel.model_fit_workers == 2 || kernel.model_fit_workers == 4)) ||
        (beagle_matrix_fit_ && kernel.model_fit_workers == 4);
    try_beagle_bands_ = (beagle_matrix_fit_ || gtr_bands) && !kernel.share_requested && supported_workers &&
        kernel.taxa.size() >= 8192 &&
        (BeagleBands::supports_pattern_count(kernel.substitution.states, pattern_count,kernel.model_fit_supports_eight) ||
         (beagle_matrix_fit_ && kernel.model_fit_supports_eight &&
          (BeagleBands::uninterned_narrow_lg_width(pattern_count) || pattern_count == BeagleBands::lg_interned_two_patterns))) &&
        native_avx20_available() && parallel_matrix_environment();
#endif
    use_classes_ = compact_model_fit_supported && eligible_backend && !kernel.block_patterns && !MemoryBudget::current() && !tree.unrooted &&
                   model.asrv == "free-rate" && model.categories == 4 && !model.invariant &&
                   ((model.base == "GTR" && kernel.substitution.states == 4) ||
                    (model.base == "LG" && kernel.substitution.states == 20)) &&
                   kernel.substitution.free_rate && kernel.substitution.rates.size() == 4 &&
                   (kernel.patterns.weights.size() >= 64 ||
                    (short_pattern_classes_supported && kernel.taxa.size() >= 8192 &&
                     kernel.patterns.weights.size() >= 16)) &&
                   kernel.patterns.weights.size() <= std::numeric_limits<std::uint32_t>::max();
#if AIOI_APPLE_ARM64_CLANG21_RELEASE && AIOI_ORDERED_R4
    // Several trials can run together while each prunes serially. Exclude
    // the eight-worker team that divides a single model among site ranges.
    const bool split_sites = kernel.use_partitioned_medium_pruning &&
        kernel.fit_threads_requested == BeagleCandidatePruning::width;
    const bool flat_lg = flat_scales && model.base == "LG" && kernel.substitution.states == 20 &&
        !kernel.adaptive_model_fit_classes && kernel.synchronous_neon20;
    if (!use_classes_ && (flat_lg || (flat_dna && kernel.synchronous_scalar_dna && kernel.substitution.states == 4)) &&
        kernel.handle >= 0 && !kernel.fixed_root &&
        !split_sites && !kernel.block_patterns && !tree.unrooted &&
        !MemoryBudget::current() && !detail::CpuBudget::cpu_limited() && ordered_scale_group_environment() &&
        model.asrv == "free-rate" && model.categories == 4 && !model.invariant &&
        kernel.substitution.free_rate && kernel.substitution.rates.size() == 4 &&
        kernel.taxa.size() >= 16 && tree.nodes.size() == 2*kernel.taxa.size()-1 &&
        kernel.patterns.weights.size() >= 64 && kernel.patterns.weights.size() <= 4096) {
        try {
            workspace_ = std::make_unique<Workspace>();
        } catch (const std::bad_alloc&) {
            // The ordinary CPU fit needs no extra layout.
        }
    }
#endif
}
struct SequenceLikelihood::FixedModelFit::TrialLanes {
    struct Replica {
        std::unique_ptr<SequenceLikelihood> sequence;
        std::unique_ptr<FixedModelFit> fit;
        std::unique_ptr<BeagleBands> bands;
    };
    explicit TrialLanes(std::size_t width,bool separate_primary)
        : independent_primary(separate_primary),replicas(width-(separate_primary?0:1)),workers(width) {}
    const bool independent_primary;
    std::vector<Replica> replicas;
    FitTasks workers;
};

SequenceLikelihood::FixedModelFit::~FixedModelFit() = default;

bool detail::compact_trial_environment() noexcept {
#if AIOI_ORDERED_R4 && AIOI_X86_LG_BRANCH_PROFILE_AVX
    return native_avx20_available() && ordered_scale_group_environment();
#else
    return false;
#endif
}

bool SequenceLikelihood::FixedModelFit::use_parallel_compact_trials() const {
    const auto& kernel=*owner_.impl_;
    const auto patterns=kernel.patterns.weights.size();
    return use_classes_ && kernel.adaptive_model_fit_classes && allow_category_trials_ &&
           kernel.fit_threads_requested==8 && kernel.taxa.size()>=400 && kernel.taxa.size()<=600 &&
           patterns>=500 && patterns<=2500 && !MemoryBudget::current() &&
           !detail::CpuBudget::cpu_limited() && detail::compact_trial_environment();
}

bool SequenceLikelihood::FixedModelFit::use_independent_gradient_trials() const {
#if AIOI_APPLE_ARM64_CLANG21_RELEASE && defined(AIOI_ORDERED_APPLE_TRANSITION)
    const auto& kernel=*owner_.impl_;
    const bool dna=kernel.substitution.states==4;
    const std::size_t maximum_cells=dna ? 10'000*1536 : Workspace::apple_lg_gradient_cells;
    if(!workspace_ || workspace_->workers!=8 || !kernel.shared_root ||
       (!workspace_->second && !(dna && workspace_->first->frontier_end)) ||
       (!dna && !Impl::eligible_cherry_model(kernel.substitution)) || kernel.taxa.size()<8192 ||
       kernel.fit_threads_requested!=8 || kernel.patterns.masks.size()>maximum_cells/kernel.taxa.size()) return false;
    std::uint64_t control;
    __asm__("mrs %0, fpcr" : "=r"(control));
    return control==0;
#else
    return false;
#endif
}

unsigned SequenceLikelihood::FixedModelFit::default_trial_width(bool initial_fit) const {
    const auto& kernel=*owner_.impl_;
    // Refits have no screening pass. Request pairs now and let trial_width
    // wait for the first scalar pair to establish the four-category layout.
    if(use_parallel_compact_trials()) return 2;
    if(initial_fit && use_parallel_gtr_band_trials()) return 2;
    if(initial_fit && workspace_ && workspace_->persistent_category_workers &&
       kernel.fit_threads_requested/workspace_->workers>=2) return 2;
    if(initial_fit && use_parallel_arm_fit_trials()) {
        // Keep the extra pruning replicas within the tested short-band
        // workspace size. The larger-input eight-core route uses two trials.
        constexpr std::size_t max_eight_core_cells=10'000*512;
        const bool short_fit=kernel.patterns.masks.size()<=max_eight_core_cells/kernel.taxa.size();
        // The reduced partial layout amortizes the additional private
        // pruning state. Each complete trial still uses two site bands.
        if(short_fit && kernel.fit_threads_requested>=2*maximum_fit_trials &&
           beagle_bands_->lanes.front()->impl_->fixed_root)
            return maximum_fit_trials;
        const bool short_eight_core_fit=kernel.fit_threads_requested==8 && short_fit;
        return kernel.fit_threads_requested>=32 || short_eight_core_fit ? 4u : 2u;
    }
    if(initial_fit && use_independent_gradient_trials()) return 2;
    if(initial_fit && kernel.taxa.size()>=8192 && kernel.fit_threads_requested>=16) {
        if(beagle_bands_ && kernel.fit_threads_requested>=32) return 4;
        if(beagle_bands_ && BeagleBands::supports_arm_two_bands(kernel,beagle_matrix_fit_)) return 2;
        if(model_.base=="GTR" || (model_.base=="LG" && kernel.shared_root)) return 2;
    }
    if(initial_fit && use_parallel_serial_classes()) return 4;
    if(!use_parallel_serial_trials()) return 0;
#if AIOI_ENABLE_COMPACT_TIPS && AIOI_APPLE_ARM64_CLANG21_RELEASE
    // Six trials finish a twelve-point LG gradient in two equal batches.
    // Scalar and line-search trials still divide sites among eight workers.
    if(kernel.use_partitioned_medium_pruning && kernel.fit_threads_requested==8 &&
       !MemoryBudget::current() && ordered_scale_group_environment()) return 6;
#endif
#if AIOI_ARM_NATIVE_BRANCH_SLICES
    constexpr std::size_t max_dna_fit_cells=10'000*1536;
    if(initial_fit && !MemoryBudget::current() && kernel.substitution.states==4 &&
       kernel.synchronous_scalar_dna && kernel.taxa.size()>=8192 &&
       kernel.fit_threads_requested>=maximum_fit_trials &&
       kernel.patterns.masks.size()<=max_dna_fit_cells/kernel.taxa.size()) {
        std::uint64_t control=0;
        __asm__ volatile("mrs %0, fpcr" : "=r"(control));
        constexpr std::uint64_t special=(3ULL<<22)|(1ULL<<24)|(0x1fULL<<8)|(1ULL<<15)|3ULL;
        if(!(control&special)) return std::min(maximum_fit_trials,kernel.fit_threads_requested);
    }
#endif
    return std::min(4u,kernel.fit_threads_requested);
}

bool SequenceLikelihood::FixedModelFit::use_parallel_serial_classes() const {
    // The compact scorer already knows the actual workers it can use on
    // this immutable tree. Fill idle cores with independent stencil trials.
    const auto& kernel=*owner_.impl_;
    return workspace_ && workspace_->workers==1 && kernel.shared_root &&
           kernel.taxa.size()>=8192 && kernel.fit_threads_requested>=8;
}

bool SequenceLikelihood::FixedModelFit::use_parallel_serial_trials() const {
    const auto& kernel=*owner_.impl_;
    if(use_classes_ || beagle_matrix_fit_ || try_beagle_bands_ || kernel.shared_root ||
       kernel.beagle_subtree_scales || kernel.block_patterns || tree_.unrooted ||
       kernel.fit_threads_requested<4 || model_.asrv!="free-rate" || model_.categories!=4 ||
       model_.invariant || (model_.base!="GTR" && model_.base!="LG")) return false;
    // A serial trial visits the node, pattern and state rows. Small fits
    // seldom repay a second workspace and a worker handoff.
    constexpr std::size_t minimum_work=1'000'000;
    const auto rows=tree_.nodes.size()*kernel.substitution.states;
    return rows && kernel.patterns.weights.size()>=(minimum_work-1)/rows+1;
}

bool SequenceLikelihood::FixedModelFit::use_parallel_arm_fit_trials() const {
    const auto& kernel=*owner_.impl_;
    return kernel.fit_threads_requested>=8 && beagle_bands_ &&
           BeagleBands::supports_arm_two_bands(kernel,beagle_matrix_fit_) &&
           beagle_bands_->workers_used()==2;
}

bool SequenceLikelihood::FixedModelFit::use_parallel_gtr_band_trials() const {
    const auto& kernel=*owner_.impl_;
    return kernel.fit_threads_requested==8 && beagle_bands_ && beagle_bands_->count==4 &&
        !beagle_matrix_fit_ && model_.base=="GTR" && !MemoryBudget::current();
}

void SequenceLikelihood::FixedModelFit::prepare_workspace() {
    const auto& kernel=*owner_.impl_;
    if (!workspace_) {
        const bool parallel = kernel.adaptive_model_fit_classes ||
            (short_pattern_classes_supported && kernel.taxa.size() >= 8192);
        const unsigned requested = parallel && !tree_.nodes[tree_.root].leaf() ? kernel.model_fit_workers : 1;
        const bool split_patterns = kernel.taxa.size() >= 8192 && kernel.patterns.masks.size() >= 128;
        const unsigned workers = split_patterns && requested == 8 ? 8 : std::min(requested, 4u);
        // Give an otherwise serial large native fit up to four category
        // workers. Two independent stencils still require eight workers.
        const bool persistent_categories=allow_category_trials_ && kernel.shared_root &&
            kernel.taxa.size()>=8192 && kernel.fit_threads_requested>=2 && kernel.fit_threads_requested<16;
        const bool category_lanes = (four_category_dtlx_model_fit_ || persistent_categories) &&
            workers == 1 && parallel_matrix_environment();
        if (category_lanes) {
            const auto category_workers=std::min(kernel.fit_threads_requested,4u);
            try {
                workspace_ = std::make_unique<Workspace>(tree_, kernel, category_workers, true, persistent_categories);
            } catch (const std::bad_alloc&) {
                four_category_dtlx_model_fit_ = false;
            }
        }
        if (!workspace_) workspace_ = std::make_unique<Workspace>(tree_, kernel, workers);
    }
}

bool detail::warm_r4_trial_environment() noexcept {
#if AIOI_X86_DNA_BRANCH_ROWS_AVX && AIOI_X86_LG_BRANCH_PROFILE_AVX
    return native_avx20_available() && parallel_matrix_environment();
#else
    return false;
#endif
}

bool SequenceLikelihood::FixedModelFit::can_pair_warm_trials() const {
    const auto& kernel=*owner_.impl_;
    return use_classes_ && allow_category_trials_ && kernel.shared_root && kernel.compact_native_tips &&
           !kernel.adaptive_model_fit_classes &&
           detail::warm_r4_trial_shape(kernel.fit_threads_requested,kernel.taxa.size(),
                                       kernel.substitution.states,kernel.patterns.masks.size()) &&
           tree_.nodes.size()==2*kernel.taxa.size()-1 && detail::warm_r4_trial_environment();
}

std::size_t SequenceLikelihood::FixedModelFit::trial_width(unsigned requested,bool warm_pair) {
    if(trial_lanes_refused_) return 0;
    if(warm_pair) {
        // No start was scored. Prepare the ordinary compact workspace only after
        // the caller has checked the deadline and has room for both evaluations.
        prepare_workspace();
        if(!workspace_->persistent_category_workers || workspace_->workers!=4) return 0;
        requested=2;
    }
    const auto& kernel=*owner_.impl_;
    const bool serial_trials=use_parallel_serial_trials();
    const bool compact_trials=workspace_ && workspace_->workers==4 && use_parallel_compact_trials();
    const bool category_trials=compact_trials || (workspace_ && workspace_->persistent_category_workers);
    const bool arm_trials=use_parallel_arm_fit_trials();
    const bool independent_primary=use_independent_gradient_trials();
    const bool gtr_band_trials=use_parallel_gtr_band_trials();
    if(!serial_trials && !arm_trials && !independent_primary && !gtr_band_trials &&
       ((!beagle_bands_ && (!workspace_ || !use_classes_)) ||
        (kernel.fit_threads_requested<16 && !use_parallel_serial_classes() && !category_trials))) return 0;
    const auto lane_width=independent_primary || gtr_band_trials ? 4u : arm_trials ? 2u :
                          beagle_bands_ ? kernel.model_fit_workers :
                          workspace_ ? workspace_->workers : 1u;
    const auto width=std::min({requested,kernel.fit_threads_requested/lane_width,maximum_fit_trials});
    if(width<2) return 0;
    if(trial_lanes_) return std::min<std::size_t>(width,
        trial_lanes_->replicas.size()+(trial_lanes_->independent_primary?0:1));
    try {
        if(warm_pair) {
            const auto& classes=workspace_->first->classes;
            const auto rows=std::accumulate(classes.slot_sizes.begin(),classes.slot_sizes.end(),
                                            classes.root_classes.size());
            if(!detail::warm_r4_trial_memory(kernel.substitution.states,rows,detail::available_workspace_bytes(),
                                             process_resident_bytes().value_or(0))) {
                trial_lanes_refused_=true;
                return 0;
            }
        }
#if AIOI_APPLE_ARM64_CLANG21_RELEASE && AIOI_ORDERED_R4
        // An unscreened fit may start with a gradient. Build at most one
        // observation map before launching the trial team.
        if(serial_trials && workspace_ && !workspace_->first &&
           !workspace_->prepare_flat(tree_,kernel)) workspace_.reset();
#endif
        auto group=std::make_unique<TrialLanes>(width,independent_primary);
        std::shared_ptr<const PatternBand::Layout> gradient_layout;
        std::shared_ptr<const FixedRootPartials> trial_partials;
#if AIOI_ENABLE_COMPACT_TIPS && AIOI_APPLE_ARM64_CLANG21_RELEASE
        // The owner keeps its full tree. Private gradient replicas can
        // recycle a child slot after its parent has read both partials.
        if(width==6 && serial_trials && kernel.use_partitioned_medium_pruning &&
           !MemoryBudget::current() && tree_.nodes.size()==2*kernel.taxa.size()-1)
            trial_partials=make_fixed_root_partials(tree_);
#elif AIOI_ARM_NATIVE_BRANCH_SLICES
        if(width==maximum_fit_trials && serial_trials && kernel.substitution.states==4 &&
           kernel.synchronous_scalar_dna && !MemoryBudget::current() &&
           tree_.nodes.size()==2*kernel.taxa.size()-1) {
            // Each replica evaluates only this immutable tree. Partial slots
            // can retire on schedule while the scales keep their stable IDs.
            trial_partials=make_fixed_root_partials(tree_);
        }
#endif
        for(auto& replica:group->replicas) {
            if(beagle_bands_) {
                replica.bands=std::make_unique<BeagleBands>(owner_,tree_,beagle_matrix_fit_,
                    beagle_bands_->matrix_plan,beagle_bands_->lg_row_pad,beagle_bands_.get());
            } else {
                replica.sequence.reset(new SequenceLikelihood(std::make_unique<Impl>(
                    kernel.pattern_storage,kernel.substitution,kernel.incremental,
                    kernel.share_requested,0,trial_partials,bool(trial_partials),nullptr,false,false,false,compact_trials)));
                auto& state=*replica.sequence->impl_;
                state.model_fit_workers=kernel.model_fit_workers;
                state.model_fit_supports_eight=kernel.model_fit_supports_eight;
                state.fit_threads_requested=kernel.fit_threads_requested;
                replica.fit=std::make_unique<FixedModelFit>(*replica.sequence,tree_,model_,allow_category_trials_,defer_gtr_scaling_);
                replica.fit->try_beagle_bands_=false;
                replica.fit->use_classes_=use_classes_;
                replica.fit->four_category_dtlx_model_fit_=four_category_dtlx_model_fit_;
                state.adaptive_model_fit_classes=kernel.adaptive_model_fit_classes;
                if(independent_primary) {
                    // Gradient replicas share one immutable full-site layout.
                    // Scalar and line-search trials keep their site bands.
                    replica.fit->workspace_=std::make_unique<Workspace>(tree_,state,4,true,true,gradient_layout);
                    gradient_layout=replica.fit->workspace_->first->layout;
#if AIOI_APPLE_ARM64_CLANG21_RELEASE && AIOI_ORDERED_R4
                } else if(serial_trials) {
                    // Respect each handle's CPU capabilities. The local
                    // scaling sums and all numeric rows stay lane-private.
                    if(!workspace_) replica.fit->workspace_.reset();
                    else if(replica.fit->workspace_)
                        replica.fit->workspace_->attach_flat(tree_,state,workspace_->first->layout);
#endif
                } else if(workspace_ && (workspace_->workers==1 || category_trials)) {
                    // A stencil shares observations and tree shape. Matrices,
                    // scaling and pruning buffers belong to each trial.
                    replica.fit->workspace_=std::make_unique<Workspace>(tree_,state,workspace_->workers,
                        workspace_->recover_lane_resources,category_trials,workspace_->first->layout);
                    if(warm_pair) {
                        // Start both teams before installing either trial so a failed
                        // launch can drop the replica and retain the owner's workspace.
                        workspace_->ensure_pruning_workers();
                        replica.fit->workspace_->ensure_pruning_workers();
                    }
                }
            }
        }
        trial_lanes_=std::move(group);
    } catch(...) {
        if(!recoverable_fit_resource_failure(std::current_exception())) throw;
        trial_lanes_refused_=true;
        return 0;
    }
    return width;
}

bool SequenceLikelihood::FixedModelFit::evaluate_trials(std::span<Substitution> models,std::span<double> scores) {
    TimingScope dispatch(TimingPhase::fit_trial_dispatch);
    const auto width=models.size();
    auto* timing=TimingSession::current();
    std::array<std::exception_ptr,maximum_fit_trials> errors;
    std::array<TimingSession::WorkerMetrics,maximum_fit_trials-1> metrics;
    auto& kernel=*owner_.impl_;
    const auto run=[&](std::size_t lane) noexcept {
        try {
            TimingSession local(timing && lane!=0);
            if(beagle_bands_) {
                auto& scorer=lane==0 ? *beagle_bands_ : *trial_lanes_->replicas[lane-1].bands;
                { TimingScope install(TimingPhase::fit_install); scorer.install(models[lane]); }
                scores[lane]=scorer.evaluate(tree_,kernel.patterns);
            } else {
                auto& fit=trial_lanes_->independent_primary ? *trial_lanes_->replicas[lane].fit
                         : lane==0 ? *this : *trial_lanes_->replicas[lane-1].fit;
                { TimingScope install(TimingPhase::fit_install); fit.install(std::move(models[lane])); }
                scores[lane]=fit.evaluate(true);
            }
            if(timing && lane!=0) metrics[lane-1]=local.worker_metrics();
        } catch(...) { errors[lane]=std::current_exception(); }
    };
    trial_lanes_->workers.run(run,width);
    for(const auto& error:errors)
        if(error && !recoverable_fit_resource_failure(error)) std::rethrow_exception(error);
    if(std::any_of(errors.begin(),errors.end(),[](const auto& error) { return bool(error); })) {
        trial_lanes_.reset();
        trial_lanes_refused_=true;
        return false;
    }
    const auto independent=trial_lanes_->independent_primary;
    unsigned workers=independent ? 0 : beagle_bands_ ? beagle_bands_->workers_used() : workspace_ ? workspace_->workers : 1;
    for(std::size_t lane=0;lane<width-(independent?0:1);++lane) {
        const auto& replica=trial_lanes_->replicas[lane];
        workers+=replica.bands ? replica.bands->workers_used() : replica.sequence->model_fit_workers_used();
    }
    kernel.model_fit_workers_used=std::max(kernel.model_fit_workers_used,workers);
    if(timing) for(std::size_t lane=1;lane<width;++lane) timing->merge_worker(metrics[lane-1],workers);
    return true;
}

void SequenceLikelihood::FixedModelFit::install(Substitution model) {
    if (!beagle_bands_) {
        owner_.set_substitution(std::move(model));
        return;
    }
    owner_.set_substitution_impl(std::move(model), false);
    try {
        beagle_bands_->install(owner_.impl_->substitution);
    } catch (...) {
        beagle_bands_.reset();
        try_beagle_bands_ = false;
        if (owner_.impl_->substitution.states==4) owner_.impl_->promote_fixed_root();
        if (!recoverable_fit_resource_failure(std::current_exception())) throw;
    }
}

bool SequenceLikelihood::FixedModelFit::begin_scalar_refinement() {
    // Only compact GTR trials need the normalized incumbent and weight fit.
    return std::exchange(defer_gtr_scaling_, false) && use_classes_ && workspace_;
}

double SequenceLikelihood::FixedModelFit::evaluate(bool batched) {
    while (try_beagle_bands_) {
        try {
            if (!beagle_bands_) {
                auto& kernel = *owner_.impl_;
                const auto width = kernel.patterns.masks.size();
                std::shared_ptr<const FixedRootMatrixIds> short_plan;
                if (BeagleBands::supports_arm_two_bands(kernel,beagle_matrix_fit_)) {
                    try_beagle_bands_=true;
                } else if (width == BeagleBands::lg_interned_two_patterns) {
                    short_plan = BeagleBands::short_lg_matrix_plan(kernel, tree_);
                    try_beagle_bands_ = bool(short_plan);
                } else {
                    try_beagle_bands_ = beagle_matrix_fit_ && BeagleBands::uninterned_narrow_lg_width(width)
                        ? BeagleBands::supports_narrow_lg_bands(kernel,tree_)
                        : BeagleBands::worth_splitting(kernel);
                }
                if (try_beagle_bands_)
                    beagle_bands_ = std::make_unique<BeagleBands>(owner_, tree_, beagle_matrix_fit_,
                                                                 std::move(short_plan),try_lg_row_pad_);
            }
            if(beagle_bands_) {
                auto& kernel=*owner_.impl_;
                const double score=beagle_bands_->evaluate(tree_,kernel.patterns);
                kernel.model_fit_workers_used=std::max(kernel.model_fit_workers_used,beagle_bands_->workers_used());
                return score;
            }
            break;
        } catch (const LgFitRowPadRefusal&) {
            beagle_bands_.reset();
            try_lg_row_pad_ = false;
        } catch (...) {
            beagle_bands_.reset();
            try_beagle_bands_ = false;
            if (owner_.impl_->substitution.states==4) owner_.impl_->promote_fixed_root();
            if (!recoverable_fit_resource_failure(std::current_exception())) throw;
        }
    }
    if (!use_classes_) {
#if AIOI_APPLE_ARM64_CLANG21_RELEASE && AIOI_ORDERED_R4
        // A repeated install may retain valid CPU partials. Never borrow a
        // buffer for LG integration while any cached rows could be reused.
        if (workspace_ && !MemoryBudget::current() && ordered_scale_group_environment() &&
            (owner_.impl_->substitution.states == 4 || owner_.impl_->beagle_keys.empty())) {
            auto& kernel = *owner_.impl_;
            Impl::FailureGuard recovery{kernel};
            if (!workspace_->first) {
                try {
                    if (!workspace_->prepare_flat(tree_,kernel)) workspace_.reset();
                } catch (const std::bad_alloc&) {
                    workspace_.reset();
                }
            }
            if (workspace_) {
                TimingScope timing(TimingPhase::sequence_evaluate);
                return kernel.substitution.states == 4 ? workspace_->score_flat<4>(tree_,kernel)
                                                       : workspace_->score_flat<20>(tree_,kernel);
            }
        }
#endif
        // A gradient batch already fills its trial workspaces. Only a
        // single-model evaluation may use the team to divide sites.
        auto work=beagle_matrix_fit_ ? FitWork::matrices : FitWork::none;
        if(!batched && owner_.impl_->fit_threads_requested==BeagleCandidatePruning::width &&
           use_parallel_serial_trials()) work=FitWork::sites;
        return owner_.evaluate_impl(tree_,nullptr,nullptr,work);
    }
    TimingScope timing(TimingPhase::sequence_evaluate);
    auto& kernel = *owner_.impl_;
    Impl::FailureGuard recovery{kernel};
    prepare_workspace();
    kernel.model_fit_classes_used=true;
    auto score = [&] {
        return kernel.substitution.states == 4 ? workspace_->score<4>(tree_, kernel, defer_gtr_scaling_)
                                               : workspace_->score<20>(tree_, kernel);
    };
    try {
        return score();
    } catch (const ModelFitLaneResourceRefusal&) {
        workspace_.reset();
        four_category_dtlx_model_fit_ = false;
        workspace_ = std::make_unique<Workspace>(tree_, kernel, 1);
        return score();
    }
}
void detail::enable_four_category_dtlx_model_fit(SequenceLikelihood& sequence) noexcept {
#if defined(__linux__) && defined(__x86_64__) && AIOI_NATIVE_AVX20_ENABLED && !defined(__FAST_MATH__)
    auto& kernel = *sequence.impl_;
    const auto patterns = kernel.patterns.masks.size();
    const auto states = kernel.substitution.states;
    kernel.four_category_dtlx_model_fit = compact_model_fit_supported && native_avx20_available() && kernel.shared_root &&
        kernel.model_fit_supports_eight && kernel.taxa.size() == 10000 &&
        ((states == 4 && patterns == 768) || (states == 20 && patterns == 256));
#else
    (void)sequence;
#endif
}
void SequenceLikelihood::enable_model_fit_pattern_classes() {impl_->adaptive_model_fit_classes=true;}
bool SequenceLikelihood::model_fit_pattern_classes_used() const {return impl_->model_fit_classes_used;}
void SequenceLikelihood::set_model_fit_workers(unsigned workers) {
    if(workers<8 && impl_->substitution.states==4 && !impl_->private_fit_band)
        impl_->promote_fixed_root();
    impl_->model_fit_workers = std::clamp(workers, 1u, 8u);
    impl_->fit_threads_requested = workers;
    impl_->model_fit_supports_eight = workers >= 8;
}
unsigned SequenceLikelihood::fit_worker_limit() const { return impl_->model_fit_workers; }
unsigned SequenceLikelihood::model_fit_workers_used() const { return impl_->model_fit_workers_used; }
unsigned SequenceLikelihood::branch_rescore_workers_used() const { return impl_->branch_rescore_workers_used; }
unsigned SequenceLikelihood::nni_rescore_workers_used() const { return impl_->nni_rescore_workers_used; }
void SequenceLikelihood::release_workspace() noexcept {impl_->release_workspace();}
std::unique_ptr<SequenceLikelihood> SequenceLikelihood::rescue_workspace(unsigned workers) const {
    const auto& source=*impl_;
    const auto& model=source.substitution;
    if(!workers || !source.incremental || !source.share_requested || source.block_patterns ||
       source.fixed_root || source.fixed_matrices || source.branch_tree || source.rescue_workers ||
       (!source.shared_root && (!source.synchronous_cpu || source.handle<0)) ||
       !model.free_rate || model.rates.size()!=4 || (model.states!=4 && !Impl::eligible_cherry_model(model)) ||
       MemoryBudget::current() || !ordered_scale_group_environment()) return {};
#if AIOI_X86_LG_BRANCH_PROFILE_AVX
    if(source.prefit_lg_avx_requested) return {};
#endif
    // Only the input patterns are shared. Construct all BEAGLE instances
    // before launching any work so the handle registry stays read-only.
    auto copy=std::make_unique<Impl>(source.pattern_storage,model,true,true,0);
    if(copy->backend!=source.backend || copy->synchronous_cpu!=source.synchronous_cpu ||
       copy->beagle_subtree_scales!=source.beagle_subtree_scales ||
       copy->compact_native_tips!=source.compact_native_tips || copy->compact_tips!=source.compact_tips ||
       copy->use_partitioned_medium_pruning!=source.use_partitioned_medium_pruning ||
       copy->use_partitioned_medium_branches!=source.use_partitioned_medium_branches) return {};
    copy->gtr_branch_root_fold=source.gtr_branch_root_fold;
    copy->rescue_workers=workers;
    auto replica=std::unique_ptr<SequenceLikelihood>(new SequenceLikelihood(std::move(copy)));
    // Preserve kernel choices, including packed trials and root folding.
    replica->set_model_fit_workers(source.fit_threads_requested);
    return replica;
}
void SequenceLikelihood::update_site_categories(const Model& model,const SubstitutionParameters& parameters) {
    auto next=impl_->substitution;
    set_site_categories(next,model,parameters);
    set_substitution(std::move(next));
}
void SequenceLikelihood::set_substitution(Substitution s) {
    set_substitution_impl(std::move(s), true);
}

void SequenceLikelihood::set_substitution_impl(Substitution s, bool update_backend) {
    assert(update_backend || impl_->handle < 0);
    if(s.states!=impl_->substitution.states||s.rates.size()!=impl_->substitution.rates.size())
        unsupported("Updating a substitution model cannot change its state/category count");
    Impl::FailureGuard recovery{*impl_};
    const auto& old=impl_->substitution;
    const bool reuse_transition_basis=impl_->cache_transitions(s)&&impl_->cache_transitions(old);
    const auto identical=[](const auto& a,const auto& b) {
        return a.size()==b.size() && (a.empty() || std::memcmp(a.data(),b.data(),a.size()*sizeof(double))==0);
    };
    const bool same_frequencies=reuse_transition_basis&&identical(s.frequencies,old.frequencies);
    const bool same_basis=same_frequencies&&identical(s.q,old.q)&&identical(s.eigenvalues,old.eigenvalues)
        &&identical(s.eigenvectors,old.eigenvectors);
    bool cherry_model_changed=false;
    if(auto* cherries=impl_->cherry_storage()) {
        const bool eligible=Impl::eligible_cherry_model(s);
        cherry_model_changed=eligible!=cherries->cherry_model;
        cherries->cherry_model=eligible;
    }
    if(same_basis&&identical(s.rates,old.rates)&&identical(s.weights,old.weights)&&
       !cherry_model_changed&&!MemoryBudget::current()) {
        impl_->substitution=std::move(s);
        return;
    }
    if(impl_->block_patterns) {
        impl_->block.reset();impl_->block_begin=std::numeric_limits<std::size_t>::max();
        impl_->substitution=std::move(s);impl_->model_token=impl_->fresh_token();return;
    }
    impl_->candidate_owner.reset();
    impl_->end_branch();
    if(update_backend && !impl_->shared_root) {
        impl_->initialize_backend();
        checked(beagleSetStateFrequencies(impl_->handle,0,s.frequencies.data()),"state frequencies");
        checked(beagleSetCategoryWeights(impl_->handle,0,s.weights.data()),"category weights");
    }
    if(!impl_->transition_cache.empty()&&!same_basis) impl_->transition_keys.fill(std::numeric_limits<std::uint64_t>::max());
    if(!same_basis && impl_->protein_workspace) impl_->protein_workspace->columns.reset();
    if(!same_frequencies) impl_->transition_factors.clear();
    impl_->substitution=std::move(s);impl_->matrix_lengths.clear();impl_->beagle_keys.clear();
    // Pattern classes depend on immutable masks and topology, not Q or rates.
    // Invalidate every numeric partial and transition while retaining classes.
    std::fill(impl_->native_keys.begin(),impl_->native_keys.end(),0);
    std::fill(impl_->native_lengths.begin(),impl_->native_lengths.end(),std::numeric_limits<double>::quiet_NaN());
    impl_->model_token=impl_->fresh_token();impl_->incoming.clear();impl_->outgoing.clear();impl_->node_tokens.clear();
}
EdgeLikelihood SequenceLikelihood::edge_likelihood(const Tree& tree,NodeId edge) const {
    EdgeLikelihood profile;prepare_edge_likelihood(tree,edge,profile);return profile;
}
void SequenceLikelihood::prepare_edge_likelihood(const Tree& tree,NodeId edge,EdgeLikelihood& profile) const {
    impl_->candidate_owner.reset();
    profile.zero_rate_slots.clear();
    profile.zero_rate_probabilities.clear();
    profile.lg_branch_category_packets=false;
    TimingScope timing(TimingPhase::edge_prepare);
    if(edge==tree.root||tree.unrooted) invalid("An edge likelihood requires a non-root edge of a rooted tree");
    impl_->promote_fixed_root();
    Impl::FailureGuard recovery{*impl_};
    const auto& s=impl_->substitution;const auto& patterns=impl_->patterns;
#if defined(AIOI_NATIVE_AVX20_ENABLED) && AIOI_NATIVE_AVX20_ENABLED
    profile.lg_branch_category_packets=impl_->branch_tree==&tree && impl_->shared_root &&
        !impl_->block_patterns && !MemoryBudget::current() && patterns.weights.size()>=128 &&
        Impl::eligible_cherry_model(s) && native_avx20_available();
#endif
    if(impl_->block_patterns) {
        const auto cats=s.rates.size(),states=s.states,count=patterns.masks.size();
        profile.substitution=s;profile.pattern_weights=patterns.weights;
        for(auto* values:{&profile.coefficients,&profile.inside,&profile.outside}) values->resize(count*cats*states);
        profile.log_scales.resize(count*cats);
        if(impl_->incremental) {profile.mixture_centers.resize(count);profile.category_scales.resize(count*cats);}
        else {profile.mixture_centers.clear();profile.category_scales.clear();}
        EdgeLikelihood part;
        auto copy=[](const auto& from,auto& to,std::size_t offset) {std::copy(from.begin(),from.end(),to.begin()+static_cast<std::ptrdiff_t>(offset));};
        // The profile writes each pattern at its original position. Start at the
        // resident endpoint to reuse its pruning workspace across edge and
        // root evaluations. The ordered likelihood reduction stays unchanged.
        const auto blocks=1+(count-1)/impl_->block_patterns;
        const bool reverse=impl_->block && impl_->block_begin!=0;
        for(std::size_t i=0;i<blocks;++i) {
            const auto begin=(reverse?blocks-1-i:i)*impl_->block_patterns;
            impl_->load_block(begin).prepare_edge_likelihood(tree,edge,part);
            copy(part.coefficients,profile.coefficients,begin*cats*states);
            copy(part.inside,profile.inside,begin*cats*states);copy(part.outside,profile.outside,begin*cats*states);
            copy(part.log_scales,profile.log_scales,begin*cats);
            if(impl_->incremental) {copy(part.mixture_centers,profile.mixture_centers,begin);copy(part.category_scales,profile.category_scales,begin*cats);}
            if(const auto* budget=MemoryBudget::current()) budget->check();
        }
        return;
    }
    profile.substitution=s;profile.pattern_weights=patterns.weights;
    const auto n=s.states,categories=s.rates.size(),count=patterns.masks.size();
    profile.coefficients.resize(count*categories*n);profile.log_scales.resize(count*categories);
    profile.inside.resize(count*categories*n);profile.outside.resize(count*categories*n);
    impl_->prepare_native(tree,nullptr,edge);
    const bool arm_profile=impl_->use_arm_outside(tree,count);
    const bool fixed_profile=native_fixed_rows || arm_profile;
    const bool observed_leaf=fixed_profile && n==20 && tree.nodes[edge].leaf();
    const bool edge_tip=impl_->compact_tip(edge);
    auto& path=impl_->edge_path;path.clear();for(auto id=*tree.nodes[edge].parent;id!=tree.root;id=*tree.nodes[id].parent) path.push_back(id);std::reverse(path.begin(),path.end());
    timing_count(TimingCounter::edge_path_hops,path.size()+1);
    timing_count(TimingCounter::edge_path_pattern_categories,(path.size()+1)*count*categories);
    impl_->prepare_basis();
    const auto& left_basis=impl_->left_basis;const auto& right_basis=impl_->right_basis;
    auto normalize=[n](double* values) {const double maximum=*std::max_element(values,values+n);if(maximum==0) return -std::numeric_limits<double>::infinity();for(unsigned i=0;i<n;++i) values[i]/=maximum;return std::log(maximum);};
    TimingScope outside_timing(TimingPhase::edge_outside);
    NodeId edge_slot=edge;
    bool by_depth=false;
    OutsidePath planned;
    OutsidePath* batch=nullptr;
    if(impl_->incremental) {
        // The branch sweep follows the entire root-to-edge path. Reuse its common
        // prefix across visits. At most one pair of numeric buffers per visited
        // depth is needed, including on highly unbalanced trees.
        by_depth=impl_->branch_matches(tree) && (impl_->shared_root || impl_->compact_native_tips) &&
            s.free_rate && categories==4 && (n==4 || n==20) && count>=64 &&
            !impl_->block_patterns && !MemoryBudget::current();
        // Assign tokens in the original order. No other caller can see
        // unfinished rows, and FailureGuard drops them if planning throws.
        if(by_depth && impl_->prepare_outside_path(count,path.size()+1)) {
            batch=&planned;
            if(n==4) {
                profile.mixture_centers.resize(count);
                profile.category_scales.resize(4*count);
                profile.zero_rate_slots.clear();
                profile.zero_rate_probabilities.clear();
                for(unsigned cat=0;cat<4;++cat) batch->log_weights[cat]=std::log(s.weights[cat]);
            }
        }
        auto slot=by_depth?NodeId{0}:tree.root;
        const auto child_slot=[&](NodeId child) {return by_depth?slot+1:child;};
        impl_->root_message(slot);
        for(auto child:path) {
            const auto next=child_slot(child);
            impl_->sibling_message(tree,child,slot,next,batch);
            impl_->propagated_message(tree,child,next,batch);
            slot=next;
        }
        edge_slot=child_slot(edge);
        impl_->sibling_message(tree,edge,slot,edge_slot,batch);
    }
    const auto edge_row=impl_->partial_row(edge,batch?&batch->pinned:nullptr);
    if(batch) {
        const auto& message=impl_->outgoing[edge_slot];
        batch->edge={message.values.data(),message.scales.data(),edge_row.data(),impl_->native_scales[edge].data(),
                     impl_->outside_classes(edge),edge_tip,left_basis.data(),right_basis.data(),&profile};
        constexpr auto workers=OutsidePath::workers;
        if constexpr(workers==1) {
            if(n==4) batch->run_dna(0,count);
            else batch->run(0,count);
        } else {
            impl_->branch_workers->dispatch(workers,static_cast<unsigned>(n),s.rates,count,{},batch);
            const auto used=impl_->branch_team(workers);
            if(impl_->rescue_workers)
                impl_->branch_rescore_workers_used=std::max(impl_->branch_rescore_workers_used,used);
            if(auto* session=TimingSession::current()) session->note_concurrency(used);
        }
        outside_timing.finish();
        if(n==20) profile.prepare_mixture();
        return;
    }
    if(by_depth && n==4 && (arm_profile || (impl_->shared_root && count>=128))) {
        bool use_dna_profile=fixed_profile;
#if AIOI_APPLE_ARM64_CLANG21_RELEASE && defined(AIOI_ORDERED_APPLE_TRANSITION)
        if(impl_->fit_threads_requested==8 && impl_->taxa.size()>=4096) {
            std::uint64_t fp_control;
            __asm__("mrs %0, fpcr" : "=r"(fp_control));
            use_dna_profile=fp_control==0;
        }
#endif
        if(use_dna_profile) {
            const auto& message=impl_->outgoing[edge_slot];
            const auto kernel=edge_tip?native_dna_edge_profile<true>:native_dna_edge_profile<false>;
            kernel(profile,edge_row.data(),message.values.data(),impl_->native_scales[edge].data(),message.scales.data(),
                   left_basis.data(),right_basis.data(),count,0);
            outside_timing.finish();
            profile.prepare_mixture();
            return;
        }
    }
    // Bound retained scratch to one profile. The native representative row is
    // valid after prepare_native, and the projection is overwritten on each call.
    constexpr std::size_t max_projection_patterns=2048;
    const bool reuse_projection=native_fixed_rows && n==20 && s.free_rate && categories==4 &&
        impl_->incremental && !tree.nodes[edge].leaf() && !MemoryBudget::current() &&
        count>=64 && count<=max_projection_patterns && impl_->native_representative_tokens[edge] &&
        impl_->native_representatives[edge].size()==count &&
        std::ranges::equal(s.empirical_exchangeabilities,detail::lg_exchangeabilities);
    auto& projected=impl_->edge_inside_projection;
    if(reuse_projection) projected.resize(count*categories*n);
#if AIOI_X86_LG_BRANCH_PROFILE_AVX
    const bool avx_left = impl_->lg_branch_avx && by_depth &&
        (reuse_projection || observed_leaf) && parallel_matrix_environment();
#endif
    auto assemble_profile=[&]<bool Reuse>() {
    std::span<const std::size_t> representatives;
    if constexpr(Reuse) representatives=impl_->native_representatives[edge];
    for(std::size_t site=0;site<count;++site) {
        for(std::size_t cat=0;cat<categories;++cat) {
            const auto k=site*categories+cat,offset=k*n,inside_offset=(edge_tip?site:k)*n;
            const auto& matrices=impl_->native_matrices;
            const auto& partial=impl_->native_partials;
            const auto& scales=impl_->native_scales;
            std::array<double,61> recomputed{};const double* outside=nullptr;double log_scale=0;NodeId parent=tree.root;
            if(impl_->incremental) {
                // Messages stay immutable while this profile is assembled. Read
                // their state values directly instead of allocating per pattern.
                const auto& message=impl_->outgoing[edge_slot];outside=message.values.data()+offset;log_scale=message.scales[k];
            } else std::copy_n(s.frequencies.data(),n,recomputed.data());
            auto through_sibling=[&](NodeId child) {
                const auto sibling=tree.nodes[parent].children[tree.nodes[parent].children[0]==child?1:0];
                const auto sibling_offset=(impl_->compact_tip(sibling)?site:k)*n;
                for(unsigned i=0;i<n;++i) {double value=0;for(unsigned j=0;j<n;++j) value+=matrices[sibling][cat*(n*n)+i*n+j]*partial[sibling][sibling_offset+j];recomputed[i]*=value;}
                log_scale+=scales[sibling][k]+normalize(recomputed.data());
            };
            if(!impl_->incremental) for(auto child:path) {
                through_sibling(child);std::array<double,61> next{};for(unsigned j=0;j<n;++j) for(unsigned i=0;i<n;++i) next[j]+=recomputed[i]*matrices[child][cat*(n*n)+i*n+j];
                recomputed=std::move(next);log_scale+=normalize(recomputed.data());parent=child;
            }
            if(!impl_->incremental) {through_sibling(edge);outside=recomputed.data();}
            profile.log_scales[site*categories+cat]=log_scale+scales[edge][k];
            for(unsigned i=0;i<n;++i) {profile.inside[offset+i]=edge_row[inside_offset+i];profile.outside[offset+i]=outside[i];}
            std::size_t observed=n;
            if(observed_leaf) {
                const auto mask=patterns.masks[site][impl_->dependencies[edge][1]];
                if(std::has_single_bit(mask)) observed=static_cast<std::size_t>(std::countr_zero(mask));
            }
            if constexpr(Reuse) {
                const auto representative=representatives[site];
                if(representative==site) {
                    for(unsigned k=0;k<n;++k) {
                        double left=0,right=0;
                        for(unsigned i=0;i<n;++i) {
                            left+=outside[i]*left_basis[i*n+k];
                            right+=edge_row[inside_offset+i]*right_basis[i*n+k];
                        }
                        projected[offset+k]=right;
                        profile.coefficients[offset+k]=left*right;
                    }
                } else {
                    // Only the inside vector is shared. Keep the outside dot
                    // product ordered and independent for every site.
                    const auto source=(representative*categories+cat)*n;
#if AIOI_X86_LG_BRANCH_PROFILE_AVX
                    if (avx_left) {
                        lg_left_coefficients20<false>(profile.coefficients.data()+offset,outside,
                            left_basis.data(),projected.data()+source);
                        continue;
                    }
#endif
                    for(unsigned k=0;k<n;++k) {
                        double left=0;
                        for(unsigned i=0;i<n;++i) left+=outside[i]*left_basis[i*n+k];
                        profile.coefficients[offset+k]=left*projected[source+k];
                    }
                }
            } else if(observed<n) {
                // The native leaf vector is exactly one-hot. Adding positive
                // zero preserves the old dot product's signed-zero result.
#if AIOI_X86_LG_BRANCH_PROFILE_AVX
                if (avx_left) {
                    lg_left_coefficients20<true>(profile.coefficients.data()+offset,outside,
                        left_basis.data(),right_basis.data()+observed*n);
                    continue;
                }
#endif
                if(!native_fixed_rows) {
                    // Visit adjacent eigenvectors together, retaining the
                    // ascending row order within each dot product.
                    std::array<double,20> left{};
                    for(unsigned i=0;i<20;++i) for(unsigned k=0;k<20;++k)
                        left[k]+=outside[i]*left_basis[i*20+k];
                    for(unsigned k=0;k<20;++k)
                        profile.coefficients[offset+k]=left[k]*(right_basis[observed*20+k]+0.);
                    continue;
                }
                for(unsigned k=0;k<n;++k) {
                    double left=0;for(unsigned i=0;i<n;++i) left+=outside[i]*left_basis[i*n+k];
                    profile.coefficients[offset+k]=left*(right_basis[observed*n+k]+0.0);
                }
            } else {
            if(n==20&&!native_fixed_rows) {
                // The portable AA path uses contiguous basis rows with unchanged sums.
                std::array<double,20> projected_left{},projected_right{};
                for(unsigned i=0;i<20;++i) for(unsigned k=0;k<20;++k) {
                    projected_left[k]+=outside[i]*left_basis[i*20+k];
                    projected_right[k]+=edge_row[inside_offset+i]*right_basis[i*20+k];
                }
                for(unsigned k=0;k<20;++k) profile.coefficients[offset+k]=projected_left[k]*projected_right[k];
            } else {
                for(unsigned k=0;k<n;++k) {
                    double left=0,right=0;for(unsigned i=0;i<n;++i) {left+=outside[i]*left_basis[i*n+k];right+=edge_row[inside_offset+i]*right_basis[i*n+k];}
                    profile.coefficients[offset+k]=left*right;
                }
            }
            }
        }
    }
    };
    if(reuse_projection) assemble_profile.template operator()<true>();
    else assemble_profile.template operator()<false>();
    outside_timing.finish();
    if(impl_->incremental) profile.prepare_mixture();
    else {profile.mixture_centers.clear();profile.category_scales.clear();}
}
void EdgeLikelihood::prepare_mixture() {
    const auto cats=substitution.rates.size();mixture_centers.assign(pattern_weights.size(),-std::numeric_limits<double>::infinity());category_scales.assign(pattern_weights.size()*cats,0);
    // Category weights do not vary across sites. Cache libm's exact values,
    // preserving both additions and the original per-site normalization.
    std::vector<double> log_weights(cats);
    for(std::size_t cat=0;cat<cats;++cat) if(substitution.weights[cat]>0) log_weights[cat]=std::log(substitution.weights[cat]);
    if(cats==1 && substitution.weights.front()>0 && std::isfinite(log_weights.front())) {
        // The only finite category defines the center and has exp(0)=1.
        for(std::size_t site=0;site<pattern_weights.size();++site) {
            mixture_centers[site]=std::max(mixture_centers[site],log_weights.front()+log_scales[site]);
            if(std::isfinite(mixture_centers[site])) category_scales[site]=1;
        }
    } else {
        for(std::size_t site=0;site<pattern_weights.size();++site) {
            for(std::size_t cat=0;cat<cats;++cat) if(substitution.weights[cat]>0) mixture_centers[site]=std::max(mixture_centers[site],log_weights[cat]+log_scales[site*cats+cat]);
            if(std::isfinite(mixture_centers[site])) for(std::size_t cat=0;cat<cats;++cat) if(substitution.weights[cat]>0) category_scales[site*cats+cat]=std::exp(log_weights[cat]+log_scales[site*cats+cat]-mixture_centers[site]);
        }
    }
    zero_rate_slots.clear();
    zero_rate_probabilities.clear();
    if(!substitution.free_rate || MemoryBudget::current() || pattern_weights.empty()) return;
    const auto zero_count=static_cast<std::size_t>(std::count(substitution.rates.begin(),substitution.rates.end(),0.));
    constexpr std::size_t max_cached_values=131072;
    if(!zero_count || zero_count>max_cached_values/pattern_weights.size()) return;
    const auto sites=pattern_weights.size(), states=substitution.states;
    if(inside.size()!=outside.size() || inside.size()!=log_scales.size()*states) return;
    const auto absent=std::numeric_limits<std::size_t>::max();
    zero_rate_slots.assign(cats,absent);
    zero_rate_probabilities.reserve(zero_count*sites);
    for(std::size_t cat=0;cat<cats;++cat) {
        if(substitution.rates[cat]!=0 || substitution.weights[cat]==0) continue;
        zero_rate_slots[cat]=zero_rate_probabilities.size();
        for(std::size_t site=0;site<sites;++site) {
            const auto offset=(site*cats+cat)*states;
            double probability=0;
            for(std::size_t i=0;i<states;++i) probability+=outside[offset+i]*inside[offset+i];
            zero_rate_probabilities.push_back(probability);
        }
    }
}
namespace {
// Signed spectral sums can lose a small site likelihood even when every
// category passed the individual checks. With the maximum category scale
// factored out, at most one unit of scale per category remains. Retry with
// positive products below 2^-18 of that scale (about a third of binary64
// precision lost to cancellation). This heuristic only requests a retry.
constexpr double protein_retry_threshold(std::size_t categories) {
    return 0x1p-18*static_cast<double>(categories);
}

// Form (rate Q)P and (rate Q)^2 P. Vectorize independent destinations,
// keeping each dot product in increasing source order.
void protein_derivatives(const Substitution& model,double rate,const double* matrix,
                         double* first,double* second) {
#if AIOI_ORDERED_R4 && AIOI_X86_LG_BRANCH_PROFILE_AVX
    if(native_avx20_available() && __builtin_cpu_supports("avx512f")) {
        std::array<double,400> generator;
        for(unsigned i=0;i<400;++i) generator[i]=rate*model.q[i];
        lg_quads(first,generator.data(),matrix,20);
        lg_quads(second,generator.data(),first,20);
        return;
    }
#endif
    auto apply=[&](const double* input,double* out) {
        for(unsigned i=0;i<20;++i) {
            std::array<double,20> row{};
            for(unsigned k=0;k<20;++k) {
                const double factor=rate*model.q[20*i+k];
                for(unsigned j=0;j<20;++j) row[j]+=factor*input[20*k+j];
            }
            std::copy_n(row.data(),20,out+20*i);
        }
    };
    apply(matrix,first);
    apply(first,second);
}

// The packet kernels have four positive categories. Keep their ordered
// results on regular lanes. Only the first suspect site builds matrices,
// sharing the transpose and frequency factors across all four rates.
template<bool Derivatives>
class ProteinRetry {
    using Matrix=std::array<double,400>;
    using Category=std::array<Matrix,Derivatives?3:1>;
    std::unique_ptr<Category[]> matrices;
public:
    std::optional<std::array<double,3>> site(const EdgeLikelihood& edge,double length,std::size_t site_index) {
        if(!matrices) {
            // On a constrained run or a failed allocation use the ordinary
            // scalar fallback, which also handles impossible sites.
            if(MemoryBudget::current()) return std::nullopt;
            try {matrices=std::make_unique_for_overwrite<Category[]>(4);}
            catch(const std::bad_alloc&) {return std::nullopt;}
            const auto& s=edge.substitution;
            const auto columns=transpose_native<20>(s.eigenvectors.data());
            Matrix factors;
            for(unsigned i=0;i<20;++i) for(unsigned j=0;j<20;++j)
                factors[20*i+j]=std::sqrt(s.frequencies[j]/s.frequencies[i]);
            for(unsigned c=0;c<4;++c) {
                auto& m=matrices[c];
                fill_cached_transition(s,length*s.rates[c],factors,columns,m[0]);
                if constexpr(Derivatives)
                    protein_derivatives(s,s.rates[c],m[0].data(),m[1].data(),m[2].data());
            }
        }
        std::array<double,3> sums{};
        for(unsigned c=0;c<4;++c) {
            const auto& m=matrices[c];
            const auto index=site_index*4+c;
            const auto* left=edge.outside.data()+20*index;
            const auto* right=edge.inside.data()+20*index;
            double p=0,a=0,b=0;
            for(unsigned i=0;i<20;++i) for(unsigned j=0;j<20;++j) {
                const unsigned k=i*20+j;
                if constexpr(Derivatives) {
                    const double v=left[i]*right[j];
                    p+=v*m[0][k];
                    a+=v*m[1][k];
                    b+=v*m[2][k];
                } else {
                    p+=left[i]*m[0][k]*right[j];
                }
            }
            const double scale=edge.category_scales[index];
            sums[0]+=scale*p;
            if constexpr(Derivatives) {
                sums[1]+=scale*a;
                sums[2]+=scale*b;
            }
        }
        return sums;
    }
};

double edge_decay(double eigenvalue,double length,double rate) {
    const double exponent_per_rate=eigenvalue*length;
    // A small category rate can keep the effective distance finite even
    // when the unscaled product overflows.
    if(rate<1 && std::isinf(exponent_per_rate))
        return std::exp(eigenvalue*(length*rate));
    return std::exp(exponent_per_rate*rate);
}
}
#if AIOI_APPLE_ARM64_CLANG21_RELEASE || AIOI_NATIVE_AVX20_ENABLED || AIOI_ARM_NATIVE_BRANCH_SLICES
namespace {
// Maintain independent ordered state and category sums for each lane.
template<bool Derivatives,unsigned States>
bool edge_pattern_packets(const EdgeLikelihood& edge, double length,
                          std::array<double,3>& result) {
    const auto& model=edge.substitution;
    if(model.states!=States || model.rates.size()!=4 || model.weights.size()!=4 ||
       edge.pattern_weights.size()<32 ||
       edge.mixture_centers.size()!=edge.pattern_weights.size() ||
       edge.category_scales.size()!=4*edge.pattern_weights.size())
        return false;
    std::array<double,4*States> decay, slope;
    for(unsigned c=0;c<4;++c) {
        if(!(model.rates[c]*length>short_transition_distance) || model.weights[c]<=0) return false;
        for(unsigned s=0;s<States;++s) {
            decay[c*States+s]=edge_decay(model.eigenvalues[s],length,model.rates[c]);
            slope[c*States+s]=model.eigenvalues[s]*model.rates[c];
        }
    }
    ProteinRetry<Derivatives> retry;
    constexpr std::size_t stride=4*States;
    for(std::size_t site=0;site<edge.pattern_weights.size();site+=2) {
        const auto other=std::min(site+1,edge.pattern_weights.size()-1);
        const auto* a=edge.coefficients.data()+site*stride;
        const auto* b=edge.coefficients.data()+other*stride;
        std::array<double,2> mixture{}, d1{}, d2{};
        for(unsigned c=0;c<4;++c) {
            std::array<double,2> prob{}, first{}, second{};
            for(unsigned s=0;s<States;++s) {
                const unsigned offset=c*States+s;
                const std::array<double,2> coeff{a[offset],b[offset]};
                for(unsigned lane=0;lane<2;++lane) {
                    if constexpr(Derivatives) {
                        const auto value=coeff[lane]*decay[offset], lambda=slope[offset];
                        prob[lane]+=value;
                        first[lane]+=value*lambda;
                        second[lane]+=value*lambda*lambda;
                    } else prob[lane]+=coeff[lane]*decay[offset];
                }
            }
            const std::array<double,2> w{edge.category_scales[site*4+c],edge.category_scales[other*4+c]};
            for(unsigned lane=0;lane<2;++lane) {
                if(!(prob[lane]>=1e-9)) return false;
                mixture[lane]+=w[lane]*prob[lane];
                if constexpr(Derivatives) {
                    d1[lane]+=w[lane]*first[lane];
                    d2[lane]+=w[lane]*second[lane];
                }
            }
        }
        for(std::size_t k=site;k<=other;++k) {
            const auto lane=k-site;
            double total=mixture[lane];
            const auto center=edge.mixture_centers[k];
            if constexpr(States==20) if(total<protein_retry_threshold(4)) {
                const auto corrected=retry.site(edge,length,k);
                if(!corrected) return false;
                total=(*corrected)[0];d1[lane]=(*corrected)[1];d2[lane]=(*corrected)[2];
            }
            if(!(total>1e-200) || !std::isfinite(center)) return false;
            result[0]+=edge.pattern_weights[k]*(std::log(total)+center);
            if constexpr(Derivatives) {
                const auto d=d1[lane]/total, curvature=d2[lane]/total-d*d;
                result[1]+=edge.pattern_weights[k]*d;
                result[2]+=edge.pattern_weights[k]*curvature;
            }
        }
    }
    return true;
}
}
#endif
#if defined(AIOI_NATIVE_AVX20_ENABLED) && AIOI_NATIVE_AVX20_ENABLED
namespace {
bool lg_edge_category_packet_shape(const EdgeLikelihood& edge) {
    const auto& model=edge.substitution;
    return model.states==20 && model.rates.size()==4 && model.weights.size()==4 &&
        model.eigenvalues.size()==20 && edge.pattern_weights.size()<=edge.coefficients.size()/80 &&
        native_avx20_available();
}
template<bool Derivatives>
__attribute__((target("avx")))
bool lg_edge_category_packets(const EdgeLikelihood& edge,double length,std::array<double,3>& result) {
    const auto& model=edge.substitution;
    const auto sites=edge.pattern_weights.size();
    if(edge.mixture_centers.size()!=sites || edge.category_scales.size()!=4*sites) return false;
    ProteinRetry<Derivatives> retry;
    __m256d decay[20],slope[20];
    alignas(32) std::array<double,4> decays,slopes;
    for(unsigned cat=0;cat<4;++cat)
        if(!(model.rates[cat]*length>short_transition_distance) || !(model.weights[cat]>0)) return false;
    for(unsigned state=0;state<20;++state) {
        for(unsigned cat=0;cat<4;++cat) {
            decays[cat]=edge_decay(model.eigenvalues[state],length,model.rates[cat]);
            if constexpr(Derivatives) slopes[cat]=model.eigenvalues[state]*model.rates[cat];
        }
        decay[state]=_mm256_load_pd(decays.data());
        if constexpr(Derivatives) slope[state]=_mm256_load_pd(slopes.data());
    }
    for(std::size_t site=0;site<sites;++site) {
        const auto* coefficients=edge.coefficients.data()+site*80;
        auto probability=_mm256_setzero_pd(),first=probability,second=probability;
        for(unsigned block=0;block<20;block+=4) {
            const auto a=_mm256_loadu_pd(coefficients+block);
            const auto b=_mm256_loadu_pd(coefficients+20+block);
            const auto c=_mm256_loadu_pd(coefficients+40+block);
            const auto d=_mm256_loadu_pd(coefficients+60+block);
            const auto ab0=_mm256_unpacklo_pd(a,b),ab1=_mm256_unpackhi_pd(a,b);
            const auto cd0=_mm256_unpacklo_pd(c,d),cd1=_mm256_unpackhi_pd(c,d);
            const __m256d rows[4]{
                _mm256_permute2f128_pd(ab0,cd0,0x20),_mm256_permute2f128_pd(ab1,cd1,0x20),
                _mm256_permute2f128_pd(ab0,cd0,0x31),_mm256_permute2f128_pd(ab1,cd1,0x31)
            };
            for(unsigned offset=0;offset<4;++offset) {
                const auto state=block+offset;
                const auto value=_mm256_mul_pd(rows[offset],decay[state]);
                probability=_mm256_add_pd(probability,value);
                if constexpr(Derivatives) {
                    const auto weighted=_mm256_mul_pd(value,slope[state]);
                    first=_mm256_add_pd(first,weighted);
                    second=_mm256_add_pd(second,_mm256_mul_pd(weighted,slope[state]));
                }
            }
        }
        alignas(32) std::array<double,4> p,a,b;
        _mm256_store_pd(p.data(),probability);
        if constexpr(Derivatives) {_mm256_store_pd(a.data(),first);_mm256_store_pd(b.data(),second);}
        // A category failure still restarts the trial in the scalar path.
        // A small mixture alone needs only the current site recomputed.
        double total=0,d1=0,d2=0;
        for(unsigned cat=0;cat<4;++cat) {
            if(!(p[cat]>=1e-9)) return false;
            const double weight=edge.category_scales[site*4+cat];
            total+=weight*p[cat];
            if constexpr(Derivatives) {d1+=weight*a[cat];d2+=weight*b[cat];}
        }
        const auto center=edge.mixture_centers[site];
        if(total<protein_retry_threshold(4)) {
            const auto corrected=retry.site(edge,length,site);
            if(!corrected) return false;
            total=(*corrected)[0];d1=(*corrected)[1];d2=(*corrected)[2];
        }
        if(!(total>1e-200) || !std::isfinite(center)) return false;
        result[0]+=edge.pattern_weights[site]*(std::log(total)+center);
        if constexpr(Derivatives) {
            const auto first_derivative=d1/total;
            result[1]+=edge.pattern_weights[site]*first_derivative;
            result[2]+=edge.pattern_weights[site]*(d2/total-first_derivative*first_derivative);
        }
    }
    return true;
}
}
#endif

// Transpose once per coordinate. Each lane visits all states, then all
// categories in order. Only independent sites run side by side.
#if (AIOI_X86_DNA_BRANCH_ROWS_AVX && __GNUC__ == 13) || \
    (AIOI_APPLE_ARM64_CLANG21_RELEASE && defined(AIOI_ORDERED_APPLE_TRANSITION) && !defined(__FAST_MATH__))
#define AIOI_PACKED_BRANCH_TRIALS 1
namespace {
constexpr unsigned branch_lanes=8;

// An identity edge has neither spectral decay nor a transition product.
// Use the original side rows and preserve the scalar reduction order.
template<unsigned States>
bool identity_endpoint(const EdgeLikelihood& edge,double& score) {
    if(edge.inside.size()!=edge.coefficients.size() ||
       edge.outside.size()!=edge.coefficients.size()) return false;
    for(std::size_t site=0;site<edge.pattern_weights.size();++site) {
        const auto begin=site*4;
        double sums[4]{};
        for(unsigned k=0;k<States;++k) for(unsigned c=0;c<4;++c) {
            const auto offset=(begin+c)*States+k;
            sums[c]+=edge.outside[offset]*edge.inside[offset];
        }
        double total=0.;
        for(unsigned c=0;c<4;++c) total+=edge.category_scales[begin+c]*sums[c];
        if(!(total>1.e-200) || !std::isfinite(total) ||
           !std::isfinite(edge.mixture_centers[site])) return false;
        score+=edge.pattern_weights[site]*(std::log(total)+edge.mixture_centers[site]);
    }
    return true;
}

template<bool Derivatives,unsigned States,bool Repair=false>
#if AIOI_X86_DNA_BRANCH_ROWS_AVX
__attribute__((target("avx512f")))
#endif
bool packed_branch_trial(const EdgeLikelihood& edge,const double* packed,double length,
                         std::array<double,3>& result,std::size_t resume=0) {
#if AIOI_APPLE_ARM64_CLANG21_RELEASE
    #pragma clang fp contract(off)
#endif
    using Lanes=double __attribute__((vector_size(branch_lanes*sizeof(double))));
    const auto& model=edge.substitution;
    ProteinRetry<Derivatives> retry;
    double decay[4][States],slope[4][States];
    for(unsigned c=0;c<4;++c) {
        if(!(model.rates[c]*length>short_transition_distance)) return false;
        for(unsigned k=0;k<States;++k) {
            decay[c][k]=edge_decay(model.eigenvalues[k],length,model.rates[c]);
            if constexpr(Derivatives) slope[c][k]=model.eigenvalues[k]*model.rates[c];
        }
    }
    for(std::size_t site=resume-resume%branch_lanes;site<edge.pattern_weights.size();site+=branch_lanes) {
        Lanes total{},d1{},d2{};
        auto valid=total==0.;
        for(unsigned c=0;c<4;++c) {
            Lanes probability{},first{},second{};
            for(unsigned k=0;k<States;++k) {
                Lanes coeff;
                std::memcpy(&coeff,packed,sizeof(coeff));
                packed+=branch_lanes;
                const auto value=coeff*decay[c][k];
#if AIOI_APPLE_ARM64_CLANG21_RELEASE
                // AppleClang contracts the scalar tail of a 20-state dot
                // and all four terms of a DNA dot. The derivative's
                // probability sum always uses a rounded product.
                if(States==4 || k>=16) {
                    if constexpr(Derivatives) {
                        probability+=value;
                        const Lanes lambda=Lanes{}+slope[c][k];
                        first=__builtin_elementwise_fma(value,lambda,first);
                        second=__builtin_elementwise_fma(value*lambda,lambda,second);
                    } else {
                        probability=__builtin_elementwise_fma(coeff,Lanes{}+decay[c][k],probability);
                    }
                    continue;
                }
#endif
                probability+=value;
                if constexpr(Derivatives) {
                    const auto weighted=value*slope[c][k];
                    first+=weighted;
                    second+=weighted*slope[c][k];
                }
            }
            valid&=probability>=1e-9;
            Lanes scale;
            std::memcpy(&scale,packed,sizeof(scale));
            packed+=branch_lanes;
#if AIOI_APPLE_ARM64_CLANG21_RELEASE
            total=__builtin_elementwise_fma(scale,probability,total);
            if constexpr(Derivatives) {
                d1=__builtin_elementwise_fma(scale,first,d1);
                d2=__builtin_elementwise_fma(scale,second,d2);
            }
#else
            total+=scale*probability;
            if constexpr(Derivatives) {d1+=scale*first;d2+=scale*second;}
#endif
        }
        const auto begin=Repair && resume>site ? static_cast<unsigned>(resume-site) : 0u;
        for(unsigned i=begin;i<branch_lanes;++i) {
            const auto center=edge.mixture_centers[site+i],weight=edge.pattern_weights[site+i];
            if(!valid[i] || !std::isfinite(center)) return false;
            if constexpr(States==20) if(total[i]<protein_retry_threshold(4)) {
                if constexpr(!Repair) {
                    // Leave the regular kernel free of lane writes and matrix
                    // ownership. Resume at this lane, replaying at most one
                    // packet without adding any completed site twice.
                    return packed_branch_trial<Derivatives,States,true>(
                        edge,packed-4*(States+1)*branch_lanes,length,result,site+i);
                } else {
                    const auto corrected=retry.site(edge,length,site+i);
                    if(!corrected) return false;
                    total[i]=(*corrected)[0];d1[i]=(*corrected)[1];d2[i]=(*corrected)[2];
                }
            }
            if(!(total[i]>1e-200)) return false;
#if AIOI_APPLE_ARM64_CLANG21_RELEASE
            result[0]=std::fma(weight,std::log(total[i])+center,result[0]);
            if constexpr(Derivatives) {
                const auto d=d1[i]/total[i];
                result[1]=std::fma(weight,d,result[1]);
                result[2]=std::fma(weight,std::fma(-d,d,d2[i]/total[i]),result[2]);
            }
#else
            result[0]+=weight*(std::log(total[i])+center);
            if constexpr(Derivatives) {
                const auto d=d1[i]/total[i];
                result[1]+=weight*d;
                result[2]+=weight*(d2[i]/total[i]-d*d);
            }
#endif
        }
    }
    return true;
}
}
#else
#define AIOI_PACKED_BRANCH_TRIALS 0
#endif

bool SequenceLikelihood::pack_branch_trials() const {
    return AIOI_PACKED_BRANCH_TRIALS && impl_->branch_tree && impl_->shared_root && !impl_->block_patterns &&
        impl_->patterns.taxa.size()>=4096 && impl_->fit_threads_requested==8 && !MemoryBudget::current();
}

detail::BranchTrials::BranchTrials(const EdgeLikelihood& edge,std::vector<double>* scratch):edge_(edge) {
#if AIOI_PACKED_BRANCH_TRIALS
    if(!scratch) return;
    const auto& model=edge.substitution;
    const auto sites=edge.pattern_weights.size(),states=model.states;
    if(!model.free_rate || model.rates.size()!=4 || model.weights.size()!=4 ||
       (states!=4 && !(states==20 && std::ranges::equal(model.empirical_exchangeabilities,lg_exchangeabilities))) ||
       sites<512 || sites>2048 || sites%branch_lanes || model.eigenvalues.size()!=states ||
       edge.mixture_centers.size()!=sites || edge.category_scales.size()!=sites*4 ||
       edge.coefficients.size()!=sites*4*states || !ordered_scale_group_environment()) return;
#if AIOI_X86_DNA_BRANCH_ROWS_AVX
    if((states==20 && !edge.lg_branch_category_packets) ||
       !native_avx20_available() || !__builtin_cpu_supports("avx512f")) return;
#endif
    for(unsigned c=0;c<4;++c)
        if(!(model.weights[c]>0 && model.rates[c]>0)) return;
    // At most 1,376,256 bytes for 2048 sites, 4 categories and 20 states.
    try {scratch->resize(sites*4*(states+1));}
    catch(const std::bad_alloc&) {return;}
    auto* out=scratch->data();
    for(std::size_t site=0;site<sites;site+=branch_lanes) {
        for(unsigned c=0;c<4;++c) {
            for(std::size_t k=0;k<states;++k)
                for(unsigned i=0;i<branch_lanes;++i)
                    *out++=edge.coefficients[((site+i)*4+c)*states+k];
            for(unsigned i=0;i<branch_lanes;++i)
                *out++=edge.category_scales[(site+i)*4+c];
        }
    }
    packed_=scratch->data();
#else
    (void)scratch;
#endif
}
double EdgeLikelihood::evaluate(double length) const {
    return evaluate_impl(length,nullptr);
}
double EdgeLikelihood::evaluate_impl(double length,const double* packed) const {
    MemoryBudget::poll();
    TimingScope timing(TimingPhase::edge_evaluate);
    if(!(length>=0&&std::isfinite(length))) invalid("Edge length must be finite and nonnegative");
#if AIOI_PACKED_BRANCH_TRIALS
    if(packed) {
        std::array<double,3> ordered{};
        if(length==0.) {
            double score=0.;
            if(substitution.states==4 ? identity_endpoint<4>(*this,score) : identity_endpoint<20>(*this,score))
                return score;
        }
        if(substitution.states==4 ? packed_branch_trial<false,4>(*this,packed,length,ordered) :
                                    packed_branch_trial<false,20>(*this,packed,length,ordered)) return ordered[0];
    }
#else
    (void)packed;
#endif
#if AIOI_APPLE_ARM64_CLANG21_RELEASE || AIOI_NATIVE_AVX20_ENABLED || AIOI_ARM_NATIVE_BRANCH_SLICES
    std::array<double,3> packet{};
#if AIOI_ARM_NATIVE_BRANCH_SLICES
    if(substitution.free_rate && pattern_weights.size()>=128 && substitution.states==20 &&
       edge_pattern_packets<false,20>(*this,length,packet)) return packet[0];
    packet={};
    if(substitution.free_rate && pattern_weights.size()>=128 &&
       edge_pattern_packets<false,4>(*this,length,packet)) return packet[0];
#else
    if(edge_pattern_packets<false,4>(*this,length,packet)) return packet[0];
#endif
#endif
#if defined(AIOI_NATIVE_AVX20_ENABLED) && AIOI_NATIVE_AVX20_ENABLED
    if(lg_branch_category_packets && lg_edge_category_packet_shape(*this)) {
        std::array<double,3> category_packet{};
        if(lg_edge_category_packets<false>(*this,length,category_packet)) return category_packet[0];
    }
#endif
    const auto& s=substitution;const auto n=s.states;const auto categories=s.rates.size();std::vector<double> decay(categories*n);
    for(std::size_t cat=0;cat<categories;++cat) for(unsigned k=0;k<n;++k) decay[cat*n+k]=edge_decay(s.eigenvalues[k],length,s.rates[cat]);
    std::vector<std::vector<double>> fallback(categories);double result=0;
    const bool cached=mixture_centers.size()==pattern_weights.size()&&category_scales.size()==pattern_weights.size()*categories;
    if(categories==1 && n==4 && cached && length*s.rates[0]>short_transition_distance && s.weights[0]>0) {
        // The scalar dot keeps the original addition order. A tiny or
        // impossible site still needs the general positive-product path.
        bool all_regular=true;
        for(std::size_t site=0;site<pattern_weights.size();++site) {
            const auto offset=4*site;
            double probability=0;
            for(std::size_t state=0;state<4;++state) probability+=coefficients[offset+state]*decay[state];
            if(!(probability>=1e-9) || category_scales[site]!=1) {all_regular=false;break;}
            result+=pattern_weights[site]*(std::log(probability)+mixture_centers[site]);
        }
        if(all_regular) return result;
        result=0;
    }
    std::vector<double> probabilities(categories);
    const bool guard=n==20 && length>0;
    const double threshold=guard && !cached ? std::log(protein_retry_threshold(categories)) : 0.;
    for(std::size_t site=0;site<pattern_weights.size();++site) for(bool retry : {false,true}) {
        double mixture=-std::numeric_limits<double>::infinity(),total=0;
        double center=-std::numeric_limits<double>::infinity();
        for(std::size_t cat=0;cat<categories;++cat) {
            if(s.weights[cat]==0) continue;const auto offset=(site*categories+cat)*n;double probability=0;
            const double distance=length*s.rates[cat];
            if(!retry && distance>short_transition_distance) for(unsigned k=0;k<n;++k) probability+=coefficients[offset+k]*decay[cat*n+k];
            // Cancellation at very short edges can obscure a genuinely zero
            // probability. Recompute as a sum of positive transition products.
            if(distance==0) {
                // The transition is exactly identity at zero distance.
                if(s.rates[cat]==0 && zero_rate_slots.size()==categories &&
                   zero_rate_slots[cat]!=std::numeric_limits<std::size_t>::max())
                    probability=zero_rate_probabilities[zero_rate_slots[cat]+site];
                else for(std::size_t i=0;i<s.states;++i) probability+=outside[offset+i]*inside[offset+i];
            } else if(retry||distance<=short_transition_distance||probability<1e-9) {
                if(fallback[cat].empty()) fallback[cat]=s.transition(distance);probability=0;
                for(unsigned i=0;i<n;++i) for(unsigned j=0;j<n;++j) probability+=outside[offset+i]*fallback[cat][i*n+j]*inside[offset+j];
            }
            probabilities[cat]=probability;
            if(cached) total+=category_scales[site*categories+cat]*probability;
            else {
                const auto log_weight=std::log(s.weights[cat]);
                const auto scale=log_scales[site*categories+cat];
                if(guard) center=std::max(center,log_weight+scale);
                if(probability>0) mixture=logadd(mixture,log_weight+std::log(probability)+scale);
            }
        }
        if(guard && !retry && (cached ? total<protein_retry_threshold(categories) : mixture<center+threshold))
            continue;
        if(cached) {
            if(total>1e-200) mixture=std::log(total)+mixture_centers[site];
            else for(std::size_t cat=0;cat<categories;++cat) if(s.weights[cat]>0&&probabilities[cat]>0) mixture=logadd(mixture,std::log(s.weights[cat])+std::log(probabilities[cat])+log_scales[site*categories+cat]);
        }
        result+=pattern_weights[site]*mixture;
        break;
    }
    return result;
}


#if AIOI_APPLE_ARM64_CLANG21_RELEASE && defined(AIOI_ORDERED_APPLE_TRANSITION)
namespace {

bool apple_lg_derivative_pairs(const EdgeLikelihood& edge,double length,std::array<double,3>& result) {
    // Match the 16 vectorized terms and 4 contracted tail terms of the
    // reference 20-state branch derivative, then reduce in category order.
    #pragma clang fp contract(off)
    const auto& model=edge.substitution;
    const auto sites=edge.pattern_weights.size();
    if(model.states!=20 || !model.free_rate || model.rates.size()!=4 || model.weights.size()!=4 ||
       model.eigenvalues.size()!=20 || sites<128 || sites>edge.coefficients.size()/80 ||
       !std::ranges::equal(model.empirical_exchangeabilities,detail::lg_exchangeabilities) ||
       edge.mixture_centers.size()!=sites || edge.category_scales.size()!=4*sites ||
       !ordered_scale_group_environment()) return false;
    for(unsigned cat=0;cat<4;++cat)
        if(!(length*model.rates[cat]>short_transition_distance) || !(model.weights[cat]>0)) return false;
    ProteinRetry<true> retry;
    float64x2_t decays[2][20],slopes[2][20];
    for(unsigned pair=0;pair<2;++pair) {
        const double left=model.rates[2*pair],right=model.rates[2*pair+1];
        for(unsigned state=0;state<20;++state) {
            const double eigenvalue=model.eigenvalues[state];
            const double decay[2]{edge_decay(eigenvalue,length,left),edge_decay(eigenvalue,length,right)};
            const double slope[2]{eigenvalue*left,eigenvalue*right};
            decays[pair][state]=vld1q_f64(decay);
            slopes[pair][state]=vld1q_f64(slope);
        }
    }
    for(std::size_t site=0;site<sites;++site) {
        double p[4],a[4],b[4];
        for(unsigned pair=0;pair<2;++pair) {
            auto probability=vdupq_n_f64(0),first=probability,second=probability;
            const double* left=edge.coefficients.data()+site*80+pair*40;
            const double* right=left+20;
            const auto add=[&]<bool fused>(unsigned state,float64x2_t coeff) {
                #pragma clang fp contract(off)
                const auto value=vmulq_f64(coeff,decays[pair][state]);
                const auto slope=slopes[pair][state];
                const auto weighted=vmulq_f64(value,slope);
                probability=vaddq_f64(probability,value);
                if constexpr(fused) {
                    first=vfmaq_f64(first,value,slope);
                    second=vfmaq_f64(second,weighted,slope);
                } else {
                    first=vaddq_f64(first,weighted);
                    second=vaddq_f64(second,vmulq_f64(weighted,slope));
                }
            };
            for(unsigned state=0;state<16;state+=2) {
                const auto l=vld1q_f64(left+state), r=vld1q_f64(right+state);
                add.template operator()<false>(state,vzip1q_f64(l,r));
                add.template operator()<false>(state+1,vzip2q_f64(l,r));
            }
            for(unsigned state=16;state<20;state+=2) {
                const auto l=vld1q_f64(left+state), r=vld1q_f64(right+state);
                add.template operator()<true>(state,vzip1q_f64(l,r));
                add.template operator()<true>(state+1,vzip2q_f64(l,r));
            }
            vst1q_f64(p+2*pair,probability);
            vst1q_f64(a+2*pair,first);
            vst1q_f64(b+2*pair,second);
        }
        double total=0,d1=0,d2=0;
        for(unsigned cat=0;cat<4;++cat) {
            if(!(p[cat]>=1e-9)) return false;
            const auto weight=edge.category_scales[site*4+cat];
            total=std::fma(weight,p[cat],total);
            d1=std::fma(weight,a[cat],d1);
            d2=std::fma(weight,b[cat],d2);
        }
        const auto center=edge.mixture_centers[site];
        if(total<protein_retry_threshold(4)) {
            const auto corrected=retry.site(edge,length,site);
            if(!corrected) return false;
            total=(*corrected)[0];d1=(*corrected)[1];d2=(*corrected)[2];
        }
        if(!(total>1e-200) || !std::isfinite(center)) return false;
        const auto weight=edge.pattern_weights[site];
        const auto slope=d1/total;
        result[0]=std::fma(weight,std::log(total)+center,result[0]);
        result[1]=std::fma(weight,slope,result[1]);
        result[2]=std::fma(weight,std::fma(-slope,slope,d2/total),result[2]);
    }
    return true;
}

}
#endif

std::array<double,3> EdgeLikelihood::derivatives(double length) const {
    return derivatives_impl(length,nullptr);
}
std::array<double,3> EdgeLikelihood::derivatives_impl(double length,const double* packed) const {
    MemoryBudget::poll();
    TimingScope timing(TimingPhase::edge_derivatives);
    if(!(length>=0&&std::isfinite(length))) invalid("Edge length must be finite and nonnegative");
#if AIOI_PACKED_BRANCH_TRIALS
    if(packed) {
        std::array<double,3> ordered{};
        if(substitution.states==4 ? packed_branch_trial<true,4>(*this,packed,length,ordered) :
                                    packed_branch_trial<true,20>(*this,packed,length,ordered)) return ordered;
    }
#else
    (void)packed;
#endif
#if AIOI_APPLE_ARM64_CLANG21_RELEASE || AIOI_NATIVE_AVX20_ENABLED || AIOI_ARM_NATIVE_BRANCH_SLICES
    std::array<double,3> packet{};
#if AIOI_ARM_NATIVE_BRANCH_SLICES
    if(substitution.free_rate && pattern_weights.size()>=128 && substitution.states==20 &&
       edge_pattern_packets<true,20>(*this,length,packet)) return packet;
    packet={};
    if(substitution.free_rate && pattern_weights.size()>=128 &&
       edge_pattern_packets<true,4>(*this,length,packet)) return packet;
#else
    if(edge_pattern_packets<true,4>(*this,length,packet)) return packet;
#endif
#endif
#if defined(AIOI_NATIVE_AVX20_ENABLED) && AIOI_NATIVE_AVX20_ENABLED
    if(lg_branch_category_packets && lg_edge_category_packet_shape(*this)) {
        std::array<double,3> category_packet{};
        if(lg_edge_category_packets<true>(*this,length,category_packet)) return category_packet;
    }
#endif

#if AIOI_APPLE_ARM64_CLANG21_RELEASE && defined(AIOI_ORDERED_APPLE_TRANSITION)
    std::array<double,3> apple_trial{};
    if(apple_lg_derivative_pairs(*this,length,apple_trial)) return apple_trial;
#endif
    const auto& s=substitution;const auto n=s.states;const auto cats=s.rates.size();std::vector<double> decay(cats*n);
    for(std::size_t cat=0;cat<cats;++cat) for(unsigned k=0;k<n;++k) decay[cat*n+k]=edge_decay(s.eigenvalues[k],length,s.rates[cat]);
    std::vector<std::vector<double>> matrix(cats),first(cats),second(cats);std::array<double,3> result{};
    const bool cached=mixture_centers.size()==pattern_weights.size()&&category_scales.size()==pattern_weights.size()*cats;
    for(std::size_t site=0;site<pattern_weights.size();++site) for(bool retry : {false,true}) {
        double center=-std::numeric_limits<double>::infinity();
        if(cached) center=mixture_centers[site];
        else for(std::size_t cat=0;cat<cats;++cat) if(s.weights[cat]>0) center=std::max(center,std::log(s.weights[cat])+log_scales[site*cats+cat]);
        if(!std::isfinite(center)) return {-std::numeric_limits<double>::infinity(),NAN,NAN};
        double total=0,d1=0,d2=0;
        for(std::size_t cat=0;cat<cats;++cat) {
            if(s.weights[cat]==0) continue;const auto offset=(site*cats+cat)*n;double p=0,a=0,b=0;
            const double distance=length*s.rates[cat];
            if(!retry && distance>short_transition_distance) for(unsigned k=0;k<n;++k) {const double v=coefficients[offset+k]*decay[cat*n+k],lambda=s.eigenvalues[k]*s.rates[cat];p+=v;a+=v*lambda;b+=v*lambda*lambda;}
            if(s.rates[cat]==0) {
                p=a=b=0;
                if(zero_rate_slots.size()==cats && zero_rate_slots[cat]!=std::numeric_limits<std::size_t>::max())
                    p=zero_rate_probabilities[zero_rate_slots[cat]+site];
                else for(std::size_t i=0;i<s.states;++i) p+=outside[offset+i]*inside[offset+i];
            } else if(retry||distance<=short_transition_distance||p<1e-9) {
                if(matrix[cat].empty()) {
                    matrix[cat]=s.transition(distance);first[cat].assign((n*n),0);second[cat].assign((n*n),0);
                    if(n==20) {
                        protein_derivatives(s,s.rates[cat],matrix[cat].data(),first[cat].data(),second[cat].data());
                    } else {
                        for(unsigned i=0;i<n;++i) for(unsigned j=0;j<n;++j) for(unsigned k=0;k<n;++k) first[cat][i*n+j]+=s.rates[cat]*s.q[i*n+k]*matrix[cat][k*n+j];
                        for(unsigned i=0;i<n;++i) for(unsigned j=0;j<n;++j) for(unsigned k=0;k<n;++k) second[cat][i*n+j]+=s.rates[cat]*s.q[i*n+k]*first[cat][k*n+j];
                    }
                }
                p=a=b=0;
                for(unsigned i=0;i<n;++i) for(unsigned j=0;j<n;++j) {const double v=outside[offset+i]*inside[offset+j];p+=v*matrix[cat][i*n+j];a+=v*first[cat][i*n+j];b+=v*second[cat][i*n+j];}
            }
            const double weight=cached?category_scales[site*cats+cat]:std::exp(std::log(s.weights[cat])+log_scales[site*cats+cat]-center);total+=weight*p;d1+=weight*a;d2+=weight*b;
        }
        if(!retry && n==20 && length>0 && total<protein_retry_threshold(cats)) continue;
        if(!(total>1e-200)) return {evaluate(length),NAN,NAN};
        const double slope=d1/total;result[0]+=pattern_weights[site]*(std::log(total)+center);result[1]+=pattern_weights[site]*slope;result[2]+=pattern_weights[site]*(d2/total-slope*slope);
        break;
    }
    return result;
}
bool SequenceLikelihood::can_pad_cold_lg_nni_recheck() const noexcept {
#if AIOI_GNU_X86_ROW_PAD && AIOI_ENABLE_COMPACT_TIPS && AIOI_NATIVE_AVX20_ENABLED
    const auto& model=impl_->substitution;
    return impl_->handle<0 && impl_->incremental && !impl_->shared_root && !impl_->share_requested &&
        !impl_->fixed_root && !impl_->fixed_matrices && !impl_->block_patterns && !MemoryBudget::current() &&
        impl_->patterns.taxa.size()==10'000 && impl_->patterns.masks.size()==256 &&
        model.states==20 && model.free_rate && model.rates.size()==4 && model.weights.size()==4 &&
        std::ranges::equal(model.empirical_exchangeabilities,detail::lg_exchangeabilities) &&
        aioi_beagle::row_pad_environment();
#else
    return false;
#endif
}

std::optional<double> SequenceLikelihood::try_lg_nni_recheck(std::unique_ptr<SequenceLikelihood>& owner,
                                                             const CandidateTreeView& view) const {
    if(!can_pad_cold_lg_nni_recheck()) {
        owner.reset();
        return std::nullopt;
    }
    try {
        if(!owner) {
            owner.reset(new SequenceLikelihood(std::make_unique<Impl>(
                impl_->patterns,impl_->substitution,impl_->incremental,false,0,nullptr,false,nullptr,false,false,true)));
            owner->impl_->bank_allowed=false;
        }
        return owner->evaluate(view);
    } catch(const Error& error) {
        owner.reset();
        if(error.code()!=ExitCode::resource) throw;
    } catch(const std::bad_alloc&) {
        owner.reset();
    }
    return std::nullopt;
}

bool SequenceLikelihood::can_stream_cold_nni_recheck() const noexcept {
#if defined(__x86_64__) || defined(_M_X64)
    return impl_->handle<0 && !impl_->shared_root && !impl_->share_requested &&
        !impl_->fixed_root && !impl_->block_patterns && impl_->substitution.states==4 &&
        impl_->substitution.free_rate && impl_->substitution.rates.size()==4 && !MemoryBudget::current();
#else
    return false;
#endif
}
std::unique_ptr<SequenceLikelihood> SequenceLikelihood::make_nni_recheck_full_width() const {
#if AIOI_GNU_X86_ROW_PAD && AIOI_ENABLE_COMPACT_TIPS && AIOI_NATIVE_AVX20_ENABLED
    if(!impl_->synchronous_scalar_dna || impl_->patterns.taxa.size()!=10'000 ||
       impl_->patterns.masks.size()!=768 || !aioi_beagle::row_pad_environment())
        return {};
    auto owner=std::unique_ptr<SequenceLikelihood>(new SequenceLikelihood(std::make_unique<Impl>(
        impl_->patterns,impl_->substitution,impl_->incremental,false,0,nullptr,false,nullptr,true)));
    owner->impl_->bank_allowed=false;
    return owner;
#else
    return {};
#endif
}
std::optional<SequenceLikelihood::NniRecheckBlocks> SequenceLikelihood::make_nni_recheck_blocks() const {
    constexpr std::size_t block_patterns=192;
    if(!can_stream_cold_nni_recheck() || !impl_->synchronous_scalar_dna ||
       impl_->patterns.masks.size()!=block_patterns*NniRecheckBlocks{}.size()) return std::nullopt;
    NniRecheckBlocks blocks;
    const auto& patterns=impl_->patterns;
    try {
        for(std::size_t block=0;block<blocks.size();++block) {
            const auto begin=block*block_patterns,end=begin+block_patterns;
            Patterns part{patterns.taxa,{patterns.masks.begin()+begin,patterns.masks.begin()+end},
                                       {patterns.weights.begin()+begin,patterns.weights.begin()+end}};
            auto owner=std::unique_ptr<SequenceLikelihood>(new SequenceLikelihood(std::make_unique<Impl>(
                std::move(part),impl_->substitution,impl_->incremental,false,0)));
            if(!owner->impl_->synchronous_scalar_dna) return std::nullopt;
            owner->impl_->bank_allowed=false;
            blocks[block]=std::move(owner);
        }
    } catch(const Error& error) {
        if(error.code()!=ExitCode::resource) throw;
        return std::nullopt;
    }
    return blocks;
}
double SequenceLikelihood::score_nni_recheck_blocks(NniRecheckBlocks& blocks,const CandidateTreeView& view) {
    const auto& tree=view.tree();
    double result=0;
    if(blocks.front()->impl_->private_nni_row_pad)
        return blocks.front()->evaluate_impl(tree,&view,&result);
    for(auto& block:blocks) block->evaluate_impl(tree,&view,&result);
    return result;
}
std::optional<double> SequenceLikelihood::try_nni_recheck_blocks(
    std::optional<NniRecheckBlocks>& blocks,const CandidateTreeView& view) const {
    if(!can_stream_cold_nni_recheck()) {
        blocks.reset();
        return std::nullopt;
    }
    if(!blocks || blocks->front()->impl_->private_nni_row_pad) {
        try {
            if(!blocks) {
                if(auto owner=make_nni_recheck_full_width()) {
                    blocks.emplace();
                    blocks->front()=std::move(owner);
                }
            }
            if(blocks) return score_nni_recheck_blocks(*blocks,view);
        } catch(const Error& error) {
            if(error.code()!=ExitCode::resource) throw;
        } catch(const std::bad_alloc&) {}
        // Drop the full-width owner's allocations before reserving the bands.
        blocks.reset();
    }
    try {
        if(!blocks) blocks=make_nni_recheck_blocks();
        if(blocks) return score_nni_recheck_blocks(*blocks,view);
    } catch(const Error& error) {
        if(error.code()!=ExitCode::resource) throw;
    } catch(const std::bad_alloc&) {}
    blocks.reset();
    return std::nullopt;
}
void SequenceLikelihood::prepare_nni_scale_order(const Tree& source,const CandidateTreeView& candidate) {
    if(!impl_->cache_root_scale_groups || MemoryBudget::current()) return;
    impl_->source_scale_owner.reset();
    try {
        auto& ranges=impl_->source_scale_ranges;
        auto& ordered=impl_->source_scales;
        auto& slots=impl_->source_scale_for_node;
        ranges.resize(source.nodes.size());
        slots.resize(source.nodes.size());
        int next_scale=0;
        for(NodeId id=0;id<source.nodes.size();++id)
            slots[id]=source.nodes[id].leaf() ? -1 : next_scale++;
        sequence_postorder(source,impl_->evaluation_order);
        ordered.clear();
        ordered.reserve(static_cast<std::size_t>(next_scale));
        for(const auto id:impl_->evaluation_order) {
            const auto& node=source.nodes[id];
            const auto first=node.leaf() ? ordered.size() : ranges[node.children[0]][0];
            if(!node.leaf()) ordered.push_back(slots[id]);
            ranges[id]={first,ordered.size()};
        }
#if AIOI_ARM_NATIVE_BRANCH_SLICES
        if(!candidate.spr_edits_.empty()) {
            impl_->spr_scale_changed.resize(source.nodes.size());
            impl_->spr_scale_pending.reserve(source.nodes.size());
            impl_->scale_indices.reserve(ordered.size());
        }
#endif
        impl_->source_scale_owner=candidate.owner_;
    } catch(const std::bad_alloc&) {
        // The ordinary traversal still supplies the exact ordered scale list.
    }
}

double SequenceLikelihood::evaluate(const Tree& tree) {
    return evaluate_impl(tree,nullptr);
}
double SequenceLikelihood::evaluate(const CandidateTreeView& view) {
    return evaluate_impl(view.tree(),&view);
}
double SequenceLikelihood::evaluate_impl(const Tree& tree,const CandidateTreeView* view,double* ordered_accumulator,
                                         FitWork work, bool release_on_failure) {
    MemoryBudget::poll();
    TimingScope timing(TimingPhase::sequence_evaluate);
    if(tree.unrooted) unsupported("Baseline likelihood needs a rooted binary gene tree; unrooted root search is pending");
    if(impl_->fixed_root && (view || MemoryBudget::current() || !impl_->fixed_root->matches(tree)))
        impl_->promote_fixed_root();
    Impl::FailureGuard recovery{*impl_,release_on_failure};
    if(impl_->private_nni_row_pad && !aioi_beagle::row_pad_environment())
        throw Error(ExitCode::resource,"Private NNI row padding requires normal floating-point controls");
    if((impl_->private_lg_row_pad || impl_->private_lg_nni_row_pad) && !aioi_beagle::row_pad_environment())
        throw LgFitRowPadRefusal("Private LG row padding requires normal floating-point controls");
    if(impl_->block_patterns) {
        double result=ordered_accumulator?*ordered_accumulator:0;
        for(std::size_t begin=0;begin<impl_->patterns.masks.size();begin+=impl_->block_patterns) {
            impl_->load_block(begin).evaluate_impl(tree,nullptr,&result);
            if(const auto* budget=MemoryBudget::current()) budget->check();
        }
        if(ordered_accumulator) *ordered_accumulator=result;
        return result;
    }
    const auto owner=view?view->owner_.lock():std::shared_ptr<const detail::CandidateEpoch>{};
    const bool same_owner=impl_->incremental&&owner&&owner==impl_->candidate_owner.lock();
    const bool consecutive=same_owner&&
        (view->revision_==impl_->candidate_revision||view->revision_-impl_->candidate_revision==1);
    const std::span<const NodeId> changed=consecutive&&view->revision_!=impl_->candidate_revision?view->changed_:std::span<const NodeId>{};
    impl_->candidate_owner.reset();
    if(view) impl_->end_branch();
    auto remember=[&] {impl_->candidate_owner=owner;if(view) impl_->candidate_revision=view->revision_;};
    if(impl_->shared_root) {
        // The search and edge profiles own one scaled pruning workspace.
        // Nonincremental final verification below uses fresh full BEAGLE
        // partials and scaling independently of this native arithmetic.
        std::span<const NodeId> gap_order;
        const auto nni_endpoints=owner ? owner->nni_endpoints : std::nullopt;
        if(same_owner && !consecutive && impl_->previous_native_model==impl_->model_token &&
           impl_->native_layout_valid && impl_->native_keys.size()==tree.nodes.size() && !MemoryBudget::current()) {
            auto use_gap=[&](std::span<const NodeId> edits) {
                try {
                    detail::candidate_postorder(tree,edits,impl_->candidate_gap_order,impl_->candidate_gap_pending,
                                                impl_->candidate_gap_marks,impl_->candidate_gap_generation);
                    gap_order=impl_->candidate_gap_order;
                } catch(const std::bad_alloc&) {
                    // The cached native rows still support the ordinary full scan.
                }
            };
            if(nni_endpoints && impl_->previous_native_nni_endpoints) {
                const auto& previous=*impl_->previous_native_nni_endpoints;
                // These two NNI views differ from the immutable source at two
                // parents each. Follow the current paths from all four.
                const std::array edits{previous[0],previous[1],(*nni_endpoints)[0],(*nni_endpoints)[1]};
                use_gap(edits);
            } else if(!view->spr_edits_.empty() && impl_->previous_spr_edit_count) {
                std::array<NodeId,12> edits;
                const auto previous=std::span(impl_->previous_spr_edits).first(impl_->previous_spr_edit_count);
                const auto next=std::copy(previous.begin(),previous.end(),edits.begin());
                const auto end=std::copy(view->spr_edits_.begin(),view->spr_edits_.end(),next);
                use_gap(std::span(edits.begin(),end));
            }
        }
        const auto& model=impl_->substitution;
        // Preparing the certified frontier consumes its dirty rows.
        const bool dirty_branch_root=impl_->gtr_branch_root_fold && !view && model.free_rate &&
            model.states==4 && model.rates.size()==4 && !tree.nodes[tree.root].leaf() &&
            !MemoryBudget::current() && impl_->native_layout_valid && impl_->native_keys.size()==tree.nodes.size() &&
            impl_->native_branch_ready && !impl_->native_dirty.empty() && impl_->branch_matches(tree);
        BranchRescoreWorkers::Root root{model,impl_->patterns.weights};
        const bool parallel_root=AIOI_ORDERED_R4 && dirty_branch_root &&
            impl_->fit_threads_requested==8 && impl_->taxa.size()>=4096 && !impl_->block_patterns &&
            root.weights.size()>=512 && root.weights.size()<=BranchRescoreWorkers::max_root_sites &&
            !detail::CpuBudget::cpu_limited() && ordered_scale_group_environment() &&
            (!AIOI_X86_DNA_BRANCH_ROWS_AVX || branch_root_environment());
        impl_->prepare_native(tree,consecutive?&changed:gap_order.empty()?nullptr:&gap_order,
                              std::nullopt,owner && !owner->roots,nni_endpoints.has_value(),parallel_root?&root:nullptr);
        const auto partials=impl_->partial_row(tree.root);
        const auto& scales=impl_->native_scales[tree.root];
        const bool tip=impl_->compact_tip(tree.root);
        const double initial=ordered_accumulator?*ordered_accumulator:0;
        double result=initial;
        if(!root.mixtures.empty()) {
            for(std::size_t site=0;site<root.weights.size();++site)
                result+=root.weights[site]*root.mixtures[site];
            if(std::isnan(result) || result==std::numeric_limits<double>::infinity())
                throw Error(ExitCode::numerical,"Invalid sequence log likelihood");
        } else {
            result=dirty_branch_root && !tip && branch_root_environment() ?
                weighted_root_fold<true>(model,impl_->patterns.weights,partials,scales,false,{},initial) :
                weighted_root_log_likelihood(model,impl_->patterns.weights,partials,scales,tip,{},initial);
        }
        if(ordered_accumulator) *ordered_accumulator=result;
        impl_->previous_native_nni_endpoints=nni_endpoints;
        impl_->previous_native_model=impl_->model_token;
        impl_->previous_spr_edit_count=view?view->spr_edits_.size():0;
        if(impl_->previous_spr_edit_count) {
            std::copy(view->spr_edits_.begin(),view->spr_edits_.end(),impl_->previous_spr_edits.begin());
        }
        remember();return result;
    }
    // A failed or intervening ordinary evaluation can rewrite local scales
    // or reuse the first scratch group. Certify the cache only after scoring.
    const bool reusable_scale_groups=std::exchange(impl_->root_scale_groups_ready,false);
    const bool cache_scale_groups=impl_->cache_root_scale_groups && owner && !owner->roots && !MemoryBudget::current() &&
        ordered_scale_group_environment();
    impl_->initialize_backend();
    const auto& s=impl_->substitution;const auto& patterns=impl_->patterns;
    const bool branch_frontier=impl_->branch_matches(tree)&&impl_->beagle_branch_ready;
    const auto nni_endpoints=cache_scale_groups ? owner->nni_endpoints : std::nullopt;
    bool candidate_gap=false;
    if(cache_scale_groups && same_owner && !consecutive) {
        auto use_gap=[&](std::span<const NodeId> edits) {
            try {
                detail::candidate_postorder(tree,edits,impl_->candidate_gap_order,impl_->candidate_gap_pending,
                                            impl_->candidate_gap_marks,impl_->candidate_gap_generation);
                candidate_gap=!impl_->candidate_gap_order.empty();
            } catch(const std::bad_alloc&) {
                // No BEAGLE dependencies were touched. Use a regular full scan.
            }
        };
        if(nni_endpoints && impl_->previous_beagle_nni_endpoints) {
            const auto& previous=*impl_->previous_beagle_nni_endpoints;
            const std::array edits{previous[0],previous[1],(*nni_endpoints)[0],(*nni_endpoints)[1]};
            use_gap(edits);
        }
#if AIOI_ARM_NATIVE_BRANCH_SLICES || AIOI_X86_BEAGLE_SPR_RECHECKS
        else if(!view->spr_edits_.empty() && impl_->previous_spr_edit_count) {
            // Both placements are edits of the same immutable source tree.
            // Follow the current paths from both sets of changed parents.
            std::array<NodeId,12> edits;
            const auto previous=std::span(impl_->previous_spr_edits).first(impl_->previous_spr_edit_count);
            const auto next=std::copy(previous.begin(),previous.end(),edits.begin());
            const auto end=std::copy(view->spr_edits_.begin(),view->spr_edits_.end(),next);
            use_gap(std::span(edits.begin(),end));
        }
#endif
    }
    impl_->previous_beagle_nni_endpoints.reset();
    const bool candidate_frontier=consecutive||candidate_gap;
    const bool frontier=candidate_frontier||branch_frontier;
    const bool same_scale_source=candidate_frontier && owner==impl_->source_scale_owner.lock();
    const bool splice_nni_scales=same_scale_source && nni_endpoints;
#if AIOI_ARM_NATIVE_BRANCH_SLICES
    const bool splice_spr_scales=same_scale_source && cache_scale_groups && !view->spr_edits_.empty();
#else
    constexpr bool splice_spr_scales=false;
#endif
    if(branch_frontier) impl_->sort_branch(impl_->beagle_dirty);
    else if(!splice_nni_scales && !splice_spr_scales) {
        sequence_postorder(tree,impl_->evaluation_order);
        impl_->rank_branch(tree,impl_->evaluation_order);
    }
    const std::span<const NodeId> order=consecutive?changed:candidate_gap?std::span<const NodeId>(impl_->candidate_gap_order):
        branch_frontier?std::span<const NodeId>(impl_->beagle_dirty):std::span<const NodeId>(impl_->evaluation_order);
    timing_count(candidate_frontier?TimingCounter::sequence_candidate_rows:frontier?TimingCounter::sequence_branch_rows:TimingCounter::sequence_checked_rows,order.size());
    const int tips=static_cast<int>(patterns.taxa.size());
    if(impl_->matrix_lengths.size()!=tree.nodes.size()) impl_->matrix_lengths.assign(tree.nodes.size(),std::numeric_limits<double>::quiet_NaN());
    auto& buffer=impl_->evaluation_buffer;if(!frontier) buffer.assign(tree.nodes.size(),-1);
    auto& operations=impl_->operations;operations.clear();auto& scale_indices=impl_->scale_indices;if(!branch_frontier) scale_indices.clear();
    impl_->keys(tree,order);
    if(impl_->beagle_keys.size()!=tree.nodes.size()) impl_->beagle_keys.assign(tree.nodes.size(),0);
    if(!frontier) {
        int internal=0;for(NodeId id=0;id<tree.nodes.size();++id) buffer[id]=tree.nodes[id].leaf()?static_cast<int>(impl_->dependencies[id][1]):tips+internal++;
        if(buffer!=impl_->buffer_layout) impl_->beagle_keys.assign(tree.nodes.size(),0);
        impl_->buffer_layout=buffer;
        // A fixed tree can only reuse its entire completed root or recompute
        // every operation after a parameter change. Dependency keys still
        // follow the original logic, while stable IDs own all local scales.
        if(impl_->fixed_root)
            for(NodeId id=0;id<tree.nodes.size();++id)
                if(!tree.nodes[id].leaf()) buffer[id]=tips+impl_->fixed_root->slot[id];
    }
    // The flat scale sum uses every subtree's local factors. The cached
    // subtree totals can use the same frontier as the partial updates.
    const bool subtree_scales=impl_->beagle_subtree_scales;
    if(splice_nni_scales) {
        const auto child=(*nni_endpoints)[0],parent=(*nni_endpoints)[1];
        const auto& ranges=impl_->source_scale_ranges;
        const auto& source=impl_->source_scales;
        auto insert=[&](std::size_t first,std::size_t last) {
            scale_indices.insert(scale_indices.end(),source.begin()+first,source.begin()+last);
        };
        insert(0,ranges[parent][0]);
        for(const auto id:tree.nodes[parent].children) {
            if(id==child) {
                for(const auto grandchild:tree.nodes[id].children)
                    insert(ranges[grandchild][0],ranges[grandchild][1]);
                scale_indices.push_back(impl_->source_scale_for_node[child]);
            } else insert(ranges[id][0],ranges[id][1]);
        }
        insert(ranges[parent][1]-1,source.size()); // Includes the parent scale.
#if AIOI_ARM_NATIVE_BRANCH_SLICES
    } else if(splice_spr_scales) {
        // Only the ancestors of edited parents need a traversal. Copy each
        // unchanged subtree's internal scale IDs in source postorder.
        auto& marked=impl_->spr_scale_changed;
        std::fill(marked.begin(),marked.end(),0);
        for(auto id:view->spr_edits_) {
            for(;; id=*tree.nodes[id].parent) {
                if(marked[id]) break;
                marked[id]=1;
                if(id==tree.root) break;
            }
        }
        auto& pending=impl_->spr_scale_pending;
        pending.clear();
        pending.emplace_back(tree.root,false);
        const auto& source=impl_->source_scales;
        while(!pending.empty()) {
            const auto [id,emit]=pending.back();
            pending.pop_back();
            const auto& node=tree.nodes[id];
            if(!marked[id]) {
                const auto [first,last]=impl_->source_scale_ranges[id];
                scale_indices.insert(scale_indices.end(),source.begin()+first,source.begin()+last);
            } else if(emit) {
                scale_indices.push_back(impl_->source_scale_for_node[id]);
            } else if(!node.leaf()) {
                pending.emplace_back(id,true);
                for(auto it=node.children.rbegin();it!=node.children.rend();++it)
                    pending.emplace_back(*it,false);
            }
        }
#endif
    } else if(candidate_frontier&&!subtree_scales)
        for(auto id:impl_->evaluation_order) if(!tree.nodes[id].leaf()) scale_indices.push_back(buffer[id]-tips);

    auto visit=[&]<bool Batch>(NodeId id,Impl::MatrixBatch* packet) {
        const auto& node=tree.nodes[id];
        if(node.leaf()) buffer[id]=static_cast<int>(impl_->dependencies[id][1]);
        else {
            if(node.children.size()!=2) unsupported("Baseline sequence backend requires binary gene tree");
            const int scale=(impl_->fixed_root?impl_->buffer_layout[id]:buffer[id])-tips;
            if(!frontier&&!subtree_scales) scale_indices.push_back(scale);
            if(!impl_->incremental||impl_->beagle_keys[id]!=impl_->node_tokens[id])
                operations.push_back({buffer[id],scale,BEAGLE_OP_NONE,buffer[node.children[0]],impl_->transition_id(node.children[0]),buffer[node.children[1]],impl_->transition_id(node.children[1])});
            impl_->beagle_keys[id]=impl_->node_tokens[id];
        }
        if(impl_->needs_matrix(tree,id)) {
            auto& matrices=impl_->transition_buffer;
            if(impl_->cache_transitions(s)) {
                const auto width=s.states*s.states;
                matrices.resize(width*s.rates.size());
                for(std::size_t cat=0;cat<s.rates.size();++cat) {
                    const double length=node.length.value_or(.1)*s.rates[cat];
                    auto destination=std::span(matrices).subspan(cat*width,width);
                    if constexpr(Batch) packet->copy(length,destination);
                    else impl_->copy_transition(length,destination);
                }
            } else {
                matrices.clear();
                for(double rate:s.rates) {auto matrix=s.transition(node.length.value_or(.1)*rate);matrices.insert(matrices.end(),matrix.begin(),matrix.end());}
            }
            timing_count(TimingCounter::sequence_matrices);
            const int matrix_id=impl_->transition_id(id);
            if(impl_->private_nni_row_pad && node.leaf() && impl_->compact_tips[buffer[id]]==2) {
                const int status=impl_->row_pad_upload->upload_row_pad(matrix_id,matrices.data());
                if(status==BEAGLE_ERROR_OUT_OF_RANGE)
                    throw Error(ExitCode::resource,"Private NNI row padding rejected the terminal matrix");
                checked(status,"private NNI transition matrix");
            } else if(impl_->private_lg_nni_row_pad && node.leaf() && impl_->compact_tips[buffer[id]]==2) {
                const int status=impl_->row_pad_upload->upload_row_pad(matrix_id,matrices.data());
                if(status==BEAGLE_ERROR_OUT_OF_RANGE)
                    throw LgFitRowPadRefusal("Private LG NNI row padding rejected a terminal matrix");
                checked(status,"private LG NNI transition matrix");
            } else {
                impl_->publish_lg_matrix(matrix_id,matrices.data(),"transition matrix");
            }
            impl_->matrix_lengths[id]=node.length.value_or(.1);
        }
    };
    const bool beagle_matrix_fit=work==FitWork::matrices;
    const bool parallel_fit=beagle_matrix_fit && !frontier && impl_->cache_transitions(s) &&
        parallel_matrix_environment() && std::any_of(order.begin(),order.end(),[&](NodeId id) {
            return impl_->needs_matrix(tree,id);
        });
    auto fit_timing=beagle_matrix_fit || impl_->private_fit_band ? TimingPhase::fit_matrices : TimingPhase::count;
    std::optional<TimingScope> matrices_timing;
    if(fit_timing!=TimingPhase::count) matrices_timing.emplace(fit_timing);
    if(!parallel_fit) {
        for(auto id:order) visit.template operator()<false>(id,nullptr);
    } else {
        std::unique_ptr<Impl::MatrixBatch> packet;
        bool allow_setup=true;
        for(std::size_t begin=0;begin<order.size();begin+=Impl::MatrixBatch::edges) {
            const auto chunk=order.subspan(begin,std::min(Impl::MatrixBatch::edges,order.size()-begin));
            bool ready=false;
            // The first serial chunk initializes the model-owned factors and
            // optional protein columns before any worker reads their storage.
            if(begin && allow_setup) {
                try {
                    if(!packet) packet=std::make_unique<Impl::MatrixBatch>(*impl_);
                    ready=packet->plan(tree,chunk);
                    if(ready) {
                        packet->start(impl_->model_fit_workers);
                        packet->fill(); // All worker reads finish before any publication.
                    }
                } catch(const std::system_error&) {
                    packet.reset();allow_setup=false;ready=false;
                } catch(const std::bad_alloc&) {
                    packet.reset();allow_setup=false;ready=false;
                }
            }
            if(ready) {
                impl_->model_fit_workers_used=impl_->model_fit_workers;
                if(auto* timing=TimingSession::current()) timing->note_concurrency(impl_->model_fit_workers);
                for(auto id:chunk) visit.template operator()<true>(id,packet.get());
            } else for(auto id:chunk) visit.template operator()<false>(id,nullptr);
        }
    }
    matrices_timing.reset();
    std::optional<TimingScope> pruning_timing;
    if(fit_timing!=TimingPhase::count) pruning_timing.emplace(TimingPhase::fit_prune);
    auto& check=impl_->spr_check;
    const auto sites=patterns.weights.size();
    const bool probe=same_owner && subtree_scales && tips>=500 && tips<1000 &&
        !view->spr_edits_.empty() && impl_->synchronous_scalar_dna &&
        s.states==4 && s.free_rate && s.rates.size()==4 && sites<=8192 &&
        operations.size()>10 && !MemoryBudget::current() && !detail::CpuBudget::cpu_limited() &&
        ordered_scale_group_environment();
    const bool compact_scales=subtree_scales && !impl_->fixed_root && s.states==20;
    if(!probe) {
        check.rows.clear();
        // The next SPR probe starts with empty input tags. It must
        // write a local scale before it can skip that operation.
        if(subtree_scales && !compact_scales && !impl_->fixed_root)
            for(auto& op:operations) op.destinationScaleWrite=op.destinationPartials;
    }
    const int root=buffer[tree.root];
    int cumulative=tips-1;
    if(!subtree_scales||root<tips) checked(beagleResetScaleFactors(impl_->handle,cumulative),"reset scale");
    if(!operations.empty()) {
        auto& workers=impl_->candidate_pruning;
#if AIOI_ARM_NATIVE_BRANCH_SLICES
        const bool partitioned_candidate=cache_scale_groups && view && !view->spr_edits_.empty();
#elif AIOI_X86_BEAGLE_SPR_RECHECKS
        const bool partitioned_candidate=nni_endpoints.has_value() ||
            (cache_scale_groups && view && !view->spr_edits_.empty());
#else
        const bool partitioned_candidate=nni_endpoints.has_value();
#endif
        const bool medium=impl_->use_partitioned_medium_pruning &&
            impl_->fit_threads_requested==BeagleCandidatePruning::width &&
            !MemoryBudget::current() && ordered_scale_group_environment();
        const bool partitioned_fit=medium && work==FitWork::sites;
        // Cached DNA checks need a full team and at least 1,250 dirty
        // row-pattern pairs per worker on average to amortize dispatch.
        // Private rescue teams are narrower than the outer thread request.
        constexpr std::size_t minimum_cached_dna_work=10'000;
        const bool cached_dna=subtree_scales && s.states==4;
        // Each lane verifies the same dirty path for its own sites. Local
        // scale accumulation and the root reduction stay in the original order.
        const bool partitioned_branch=medium && impl_->use_partitioned_medium_branches &&
            branch_frontier && !view && !impl_->block_patterns &&
            operations.size()>=5 && s.free_rate && s.rates.size()==4 && (s.states==4 || s.states==20) &&
            (!cached_dna || (!impl_->rescue_workers && sites>(minimum_cached_dna_work-1)/operations.size()));
        const bool partitioned_spr=medium && subtree_scales && view && !view->spr_edits_.empty() &&
            operations.size()>=5 && s.free_rate && s.rates.size()==4;
        const bool partitioned=(partitioned_fit || partitioned_branch || partitioned_spr ||
            (partitioned_candidate && impl_->use_partitioned_candidate_pruning)) &&
            impl_->fit_threads_requested>=BeagleCandidatePruning::width && !detail::CpuBudget::cpu_limited();
        if(partitioned) {
            try {
                if(!workers) workers=std::make_shared<BeagleCandidatePruning>(
                    impl_->handle,patterns.weights.size(),impl_->rescue_workers);
                workers->prepare(operations.size());
            } catch(...) {
                if(impl_->rescue_workers || !recoverable_fit_resource_failure(std::current_exception())) throw;
                impl_->use_partitioned_candidate_pruning=false;
                impl_->use_partitioned_medium_pruning=false;
                workers.reset();
            }
        }
        const bool parallel=partitioned && workers;
        if(parallel) {
            if(auto* session=TimingSession::current()) session->note_concurrency(workers->concurrency);
            if(partitioned_branch) impl_->branch_rescore_workers_used=workers->concurrency;
            if(nni_endpoints) impl_->nni_rescore_workers_used=BeagleCandidatePruning::width;
            if(partitioned_fit) impl_->model_fit_workers_used=std::max(impl_->model_fit_workers_used,
                                                                      BeagleCandidatePruning::width);
        }
        const auto update=[&](std::span<const BeagleOperation> batch) {
            timing_count(TimingCounter::sequence_partials,batch.size());
            if(parallel) workers->update(batch);
            else checked(beagleUpdatePartials(impl_->handle,batch.data(),static_cast<int>(batch.size()),BEAGLE_OP_NONE),"scaled pruning");
        };
        const auto split=probe ?
            check.plan(operations,impl_->matrix_lengths,patterns.taxa.size(),sites,parallel) : operations.size();
        if(split==operations.size()) update(operations);
        else {
            const int pivot=operations[split-1].destinationPartials;
            auto* before=check.partials.data();
            auto* after=before+16*sites;
            checked(beagleGetPartials(impl_->handle,pivot,BEAGLE_OP_NONE,before),"previous SPR partials");
            update(std::span(operations).first(split));
            checked(beagleGetPartials(impl_->handle,pivot,BEAGLE_OP_NONE,after),"updated SPR partials");
            // Equality across *every* state, rate and pattern leaves all
            // ancestor partials and local scales unchanged. Subtree scale
            // totals below still include every operation in postorder.
            if(std::memcmp(before,after,16*sites*sizeof(double))!=0)
                update(std::span(operations).subspan(split));
        }
    }
    if(subtree_scales) {
        // Stable protein buffers use the local slot for the total.
        // A DNA probe may skip an ancestor partial and still need
        // that ancestor's original scale for a new subtree total.
        const int offset=compact_scales?tips:0;
        for(const auto& operation:operations) {
            const int dest=operation.destinationPartials-offset;
            if(dest!=operation.destinationScaleWrite)
                checked(beagleCopyScaleFactors(impl_->handle,dest,operation.destinationScaleWrite),"copy local subtree scale");
            std::array<int,2> children;
            int count=0;
            for(const int child:{operation.child1Partials,operation.child2Partials})
                if(child>=tips) children[static_cast<std::size_t>(count++)]=child-offset;
            if(count) checked(beagleAccumulateScaleFactors(impl_->handle,children.data(),count,dest),"accumulate child scale totals");
        }
        if(root>=tips) cumulative=root-offset;
    } else if(group_root_scales(tips)) {
        // The independent CPU backend stores per-node log scale factors. Sum
        // short groups first so 10,000 consecutive additions do not lose the
        // low bits that the native, tree-ordered scale sum preserves.
        auto& previous=impl_->previous_root_scale_indices;
        auto& written=impl_->written_local_scales;
        const bool reuse=cache_scale_groups && reusable_scale_groups && previous.size()==scale_indices.size();
        if(reuse) {
            written.assign(static_cast<std::size_t>(tips),0);
            for(const auto& operation:operations) written[operation.destinationScaleWrite]=1;
        }
        for(std::size_t first=0;first<scale_indices.size();first+=root_scale_group_size) {
            const auto count=std::min(root_scale_group_size,scale_indices.size()-first);
            const auto* ids=scale_indices.data()+first;
            const int group_buffer=cache_scale_groups ? tips+static_cast<int>(first/root_scale_group_size) : tips;
            // Reusing a group requires identical scale IDs in identical order
            // and no local scale write into that group on this evaluation.
            const bool unchanged=reuse && std::equal(ids,ids+count,previous.data()+first,[&](int id,int saved) {
                return id==saved && !written[id];
            });
            if(!unchanged) {
                checked(beagleResetScaleFactors(impl_->handle,group_buffer),"reset group scale");
                checked(beagleAccumulateScaleFactors(impl_->handle,ids,static_cast<int>(count),group_buffer),"accumulate group scales");
            }
            checked(beagleAccumulateScaleFactors(impl_->handle,&group_buffer,1,cumulative),"accumulate group totals");
        }
        if(cache_scale_groups) previous.assign(scale_indices.begin(),scale_indices.end());
    } else if(!scale_indices.empty()) checked(beagleAccumulateScaleFactors(impl_->handle,scale_indices.data(),static_cast<int>(scale_indices.size()),cumulative),"accumulate cached scales");
    const int zero=0;double result=0;
    // A leaf may itself be the root, including a public-API subtree query.
    // BEAGLE's root integrator reads partials, even when pruning uses states.
    if(tree.nodes[tree.root].leaf()&&impl_->compact_root_pending[static_cast<std::size_t>(root)]) {
        std::vector<double> partial(patterns.masks.size()*s.states);
        for(std::size_t site=0;site<patterns.masks.size();++site) for(std::size_t state=0;state<s.states;++state)
            partial[site*s.states+state]=(patterns.masks[site][static_cast<std::size_t>(root)]&(std::uint64_t{1}<<state))?1:0;
        checked(beagleSetTipPartials(impl_->handle,root,partial.data()),"root tip partials");
        impl_->compact_root_pending[static_cast<std::size_t>(root)]=0;
    }
    checked(beagleCalculateRootLogLikelihoods(impl_->handle,&root,&zero,&zero,&cumulative,1,&result),"root likelihood");
    if(ordered_accumulator) {
        std::vector<double> sites(patterns.masks.size());
        checked(beagleGetSiteLogLikelihoods(impl_->handle,sites.data()),"site likelihoods for ordered streaming sum");
        for(std::size_t i=0;i<sites.size();++i) *ordered_accumulator+=sites[i]*patterns.weights[i];
        result=*ordered_accumulator;
    }
    if(std::isnan(result)||result==std::numeric_limits<double>::infinity()) throw Error(ExitCode::numerical,"Invalid sequence log likelihood");
    if(impl_->branch_matches(tree)) {impl_->beagle_branch_ready=true;Impl::clean_branch(impl_->beagle_dirty,impl_->beagle_marked);}
    impl_->root_scale_groups_ready=cache_scale_groups;
    impl_->previous_beagle_nni_endpoints=nni_endpoints;
#if AIOI_ARM_NATIVE_BRANCH_SLICES || AIOI_X86_BEAGLE_SPR_RECHECKS
    impl_->previous_spr_edit_count=view?view->spr_edits_.size():0;
    if(impl_->previous_spr_edit_count)
        std::copy(view->spr_edits_.begin(),view->spr_edits_.end(),impl_->previous_spr_edits.begin());
#endif
    remember();return result;
}
std::string beagle_resources_json() {
    const auto* resources=beagleGetResourceList();std::ostringstream out;
    if(!resources) throw Error(ExitCode::resource,"BEAGLE resource discovery failed");
    out<<"{\"software_name\":\"aioi\",\"software_version\":" << json_string(software_version) << ",\"schema_version\":\"0.1.0\",\"model_id\":\"resources\",\"backend\":\"BEAGLE\",\"backend_version\":"<<json_string(beagleGetVersion())<<",\"cpu_likelihood_available\":";
    bool available=false;for(int i=0;i<resources->length;++i) if(resources->list[i].supportFlags&BEAGLE_FLAG_PROCESSOR_CPU) available=true;
    out<<(available?"true":"false")<<",\"effective_threads\":1,\"resources\":[";
    for(int i=0;i<resources->length;++i) {if(i) out<<",";out<<"{\"name\":"<<json_string(resources->list[i].name)<<",\"flags\":"<<resources->list[i].supportFlags<<"}";}out<<"]}\n";return out.str();
}
}
