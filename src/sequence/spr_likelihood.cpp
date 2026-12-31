#include "aioi/detail/spr_likelihood.hpp"
#include "aioi/detail/zero_length_spr.hpp"
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/detail/empirical_aa.hpp"
#include "../numerics/workspace_memory.hpp"
#include "aioi/error.hpp"
#include "aioi/memory.hpp"
#include "aioi/search.hpp"
#include <bit>
#include <cfenv>
#include "aioi/timing.hpp"
#include <algorithm>
#include <atomic>
#include <condition_variable>
#include <exception>
#include <functional>
#include <mutex>
#include <system_error>
#include <thread>
#include <array>
#include <cmath>
#include <cstdint>
#include <numbers>
#include <numeric>
#ifdef AIOI_TEST_SPR_PANEL_PROBE
#include "spr_panel_probe.hpp"
#endif
#if defined(__linux__)
#include <cerrno>
#include <limits>
#include <new>
#include <sys/mman.h>
#include <type_traits>
#endif
#if AIOI_NATIVE_AVX20_ENABLED
#include <immintrin.h>
#if defined(__linux__) && defined(__x86_64__) && defined(__GNUC__) && !defined(__clang__) && \
    __GNUC__==13 && defined(NDEBUG) && defined(__OPTIMIZE__) && !defined(__FAST_MATH__)
#define AIOI_GNU_X86_ORDERED_PROTEIN_SPR 1
#endif
#endif
#if ((defined(__linux__) && defined(__aarch64__) && defined(__GNUC__) && !defined(__clang__) && __GNUC__ == 13 && \
    defined(AIOI_ARM_ORDERED_RELEASE)) || \
    (defined(__APPLE__) && defined(__aarch64__) && defined(__apple_build_version__) && __clang_major__ == 21 && \
    defined(AIOI_ORDERED_APPLE_TRANSITION))) && defined(NDEBUG) && defined(__OPTIMIZE__) && !defined(__FAST_MATH__)
#include <arm_neon.h>
#include <cstdlib>
#include <string_view>
#define AIOI_ARM_PROTEIN_SPR 1
#if defined(__APPLE__)
#define AIOI_SPR_UNROLL_PROJECTIONS _Pragma("unroll 10")
#else
#define AIOI_SPR_UNROLL_PROJECTIONS _Pragma("GCC unroll 10")
#endif
#endif

namespace aioi::detail {
namespace {
#ifdef AIOI_TEST_SPR_PANEL_PROBE
namespace panel_storage = panel_test;
#else
namespace panel_storage = std;
#endif

// One team per scan batch. Reuse it across the preparation and scoring
// of each site block so a wide pass does not spawn threads for every block.
class SiteBlockWorkers {
public:
    ~SiteBlockWorkers() {
        {
            std::lock_guard lock(mutex_);
            stopping_=true;
        }
        ready_.notify_all();
    }

    void start(std::size_t width) {
        // Only grow between completed dispatches. A new index is outside
        // every earlier dispatch, even if its thread starts immediately.
        for(std::size_t worker=threads_.size()+1;worker<width;++worker) {
#ifdef AIOI_TEST_SPR_PANEL_PROBE
            // Inject a single launch failure so an ordinary retry can run.
            if(auto* p=panel_test::Probe::active; p && p->fault==panel_test::Probe::threads && !p->denied && worker==4) {
                p->denied=true;
                throw std::system_error(std::make_error_code(std::errc::resource_unavailable_try_again));
            }
#endif
            threads_.emplace_back([this,worker] {work(worker);});
        }
    }

    std::size_t grow(std::size_t width) {
        try {start(width);}
        catch(const std::system_error&) {}
        catch(const std::bad_alloc&) {}
        // The coordinator can always score the remaining cuts itself.
        return std::min(width,threads_.size()+1);
    }

    void dispatch(std::size_t width,std::function<void(std::size_t)> task) {
        {
            std::lock_guard lock(mutex_);
            task_=std::move(task);
            error_=nullptr;
            pending_=width-1;
            width_=width;
            ++generation_;
        }
        ready_.notify_all();
        execute(0);
        std::unique_lock lock(mutex_);
        done_.wait(lock,[&] {return pending_==0;});
        task_=nullptr;
        if(error_) std::rethrow_exception(error_);
    }

private:
    void execute(std::size_t worker) noexcept {
        try {
            task_(worker);
        } catch(...) {
            std::lock_guard lock(mutex_);
            if(!error_) error_=std::current_exception();
        }
    }
    void work(std::size_t worker) {
        std::size_t seen=0;
        std::unique_lock lock(mutex_);
        while(true) {
            ready_.wait(lock,[&] {return stopping_ || (seen!=generation_ && worker<width_);});
            if(stopping_) return;
            seen=generation_;
            lock.unlock();
            execute(worker);
            lock.lock();
            if(--pending_==0) done_.notify_one();
        }
    }

    std::mutex mutex_;
    std::condition_variable ready_,done_;
    bool stopping_=false;
    std::size_t width_=0,pending_=0,generation_=0;
    std::function<void(std::size_t)> task_;
    std::exception_ptr error_;
    std::vector<std::jthread> threads_;
};

template<unsigned States> using Matrix=std::array<std::array<double,States*States>,4>;
template<unsigned States> struct Site {
    double values[4][States];
    int exponent;
};
// Keep direct node offsets and pointer lifetimes while the optional Linux
// backing lets the kernel commit only the pages touched by the site passes.
template<class Row>
class SprSiteBuffer {
public:
    SprSiteBuffer()=default;
    SprSiteBuffer(std::size_t rows,bool lazy) {allocate(rows,lazy);}
    SprSiteBuffer(const SprSiteBuffer&)=delete;
    SprSiteBuffer& operator=(const SprSiteBuffer&)=delete;
    ~SprSiteBuffer() {
#if defined(__linux__)
        if(mapped_) munmap(mapped_,bytes_);
#endif
    }

    void allocate(std::size_t rows,[[maybe_unused]] bool lazy) {
#if defined(__linux__)
        static_assert(std::is_trivial_v<Row>);
        if(lazy && rows && rows<=std::numeric_limits<std::size_t>::max()/sizeof(Row)) {
            const auto bytes=rows*sizeof(Row);
            const int saved_errno=errno;
            void* memory=mmap(nullptr,bytes,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
            if(memory!=MAP_FAILED) {
                if(memory && madvise(memory,bytes,MADV_NOHUGEPAGE)==0) {
                    // Nonallocating placement array-new starts every Row's
                    // lifetime without initializing its trivial members.
                    mapped_=::new(memory) Row[rows];
                    bytes_=bytes;
                } else {
                    munmap(memory,bytes);
                }
            }
            errno=saved_errno;
            if(mapped_) return;
        }
#endif
        ordinary_.resize(rows);
    }

    Row* data() noexcept {return mapped_?mapped_:ordinary_.data();}
    Row& operator[](std::size_t row) noexcept {return data()[row];}
    void discard_pages() noexcept {
#if defined(__linux__)
        if(mapped_) {
            const int saved_errno=errno;
            // A refusal leaves old pages resident. Preparation overwrites
            // every row used in the next fill regardless.
            madvise(mapped_,bytes_,MADV_DONTNEED);
            errno=saved_errno;
        }
#endif
    }
private:
    std::vector<Row> ordinary_;
    Row* mapped_=nullptr;
#if defined(__linux__)
    std::size_t bytes_=0;
#endif
};

template<unsigned States> struct EdgeMatrices {Matrix<States> full,half;};

bool zero_length_bits(double value) noexcept {
    return (std::bit_cast<std::uint64_t>(value)<<1)==0;
}
bool default_projection_policy() noexcept {
#if AIOI_NATIVE_AVX20_ENABLED
    // Ignore sticky exception flags. Match default masks, rounding, and gradual underflow.
    return (_mm_getcsr() & ~0x3fU)==0x1f80U && std::fegetround()==FE_TONEAREST;
#else
    return false;
#endif
}

template<unsigned States>
Matrix<States> transition_matrix(const Substitution& model,double length) {
    Matrix<States> matrix;
    for(unsigned category=0;category<4;++category) {
        const auto probabilities=model.transition(length*model.rates[category]);
        // The innermost loop in project() runs over parent states.
        for(unsigned parent=0;parent<States;++parent) for(unsigned child=0;child<States;++child)
            matrix[category][child*States+parent]=probabilities[parent*States+child];
    }
    return matrix;
}
template<unsigned States>
EdgeMatrices<States> edge_matrices(const Substitution& model,double length) {
    return {transition_matrix<States>(model,length),transition_matrix<States>(model,length*.5)};
}

std::size_t tip_index(const Patterns& patterns,const std::string& label) {
    const auto it=std::lower_bound(patterns.taxa.begin(),patterns.taxa.end(),label);
    if(it==patterns.taxa.end()||*it!=label) invalid("Tree tip missing from alignment");
    return static_cast<std::size_t>(it-patterns.taxa.begin());
}
template<unsigned States>
Site<States> tip_likelihood(std::uint64_t mask) {
    Site<States> site;
    site.exponent=0;
    for(auto& category:site.values) for(unsigned state=0;state<States;++state)
        category[state]=static_cast<double>((mask>>state)&1U);
    return site;
}

#if AIOI_NATIVE_AVX20_ENABLED
bool avx_grafts_available() {
    static const bool available=[] {__builtin_cpu_init();return __builtin_cpu_supports("avx")!=0;}();
    return available;
}

#if AIOI_GNU_X86_ORDERED_PROTEIN_SPR
// Share the same transition rows across adjacent sites. Lanes
// only span parent states. Each site accumulates in child order.
__attribute__((target("avx512f")))
void project_protein_block(const Matrix<20>& matrix,const Site<20>* source,Site<20>* out) {
    constexpr unsigned count=2;
    for(unsigned i=0;i<count;++i) out[i].exponent=source[i].exponent;
    for(unsigned k=0;k<4;++k) {
        __m512d low[count],high[count];
        __m256d tail[count];
        const auto* m=matrix[k].data();
        const auto first=_mm512_loadu_pd(m),second=_mm512_loadu_pd(m+8);
        const auto last=_mm256_loadu_pd(m+16);
        for(unsigned i=0;i<count;++i) {
            const auto a=_mm512_set1_pd(source[i].values[k][0]);
            low[i]=_mm512_mul_pd(first,a);
            high[i]=_mm512_mul_pd(second,a);
            tail[i]=_mm256_mul_pd(last,_mm256_set1_pd(source[i].values[k][0]));
        }
        for(unsigned j=1;j<20;++j) {
            m+=20;
            const auto x=_mm512_loadu_pd(m),y=_mm512_loadu_pd(m+8);
            const auto z=_mm256_loadu_pd(m+16);
            for(unsigned i=0;i<count;++i) {
                const auto v=_mm512_set1_pd(source[i].values[k][j]);
                low[i]=_mm512_add_pd(low[i],_mm512_mul_pd(x,v));
                high[i]=_mm512_add_pd(high[i],_mm512_mul_pd(y,v));
                tail[i]=_mm256_add_pd(tail[i],_mm256_mul_pd(z,_mm256_set1_pd(source[i].values[k][j])));
            }
        }
        for(unsigned i=0;i<count;++i) {
            _mm512_storeu_pd(out[i].values[k],low[i]);
            _mm512_storeu_pd(out[i].values[k]+8,high[i]);
            _mm256_storeu_pd(out[i].values[k]+16,tail[i]);
        }
    }
}

// Accumulate eight, eight and four parent states independently.
// Every parent still visits the twenty children in the same order.
__attribute__((target("avx512f")))
Site<20> project_protein_wide(const Matrix<20>& matrix,const Site<20>& inside) {
    Site<20> out;
    out.exponent=inside.exponent;
    for(unsigned k=0;k<4;++k) {
        const auto* m=matrix[k].data();
        const auto head=_mm512_set1_pd(inside.values[k][0]);
        auto low=_mm512_mul_pd(_mm512_loadu_pd(m),head);
        auto high=_mm512_mul_pd(_mm512_loadu_pd(m+8),head);
        auto tail=_mm256_mul_pd(_mm256_loadu_pd(m+16),_mm256_set1_pd(inside.values[k][0]));
        for(unsigned j=1;j<20;++j) {
            m+=20;
            const auto w=_mm512_set1_pd(inside.values[k][j]);
            low=_mm512_add_pd(low,_mm512_mul_pd(_mm512_loadu_pd(m),w));
            high=_mm512_add_pd(high,_mm512_mul_pd(_mm512_loadu_pd(m+8),w));
            tail=_mm256_add_pd(tail,_mm256_mul_pd(_mm256_loadu_pd(m+16),_mm256_set1_pd(inside.values[k][j])));
        }
        _mm512_storeu_pd(out.values[k],low);
        _mm512_storeu_pd(out.values[k]+8,high);
        _mm256_storeu_pd(out.values[k]+16,tail);
    }
    return out;
}
#endif

template<unsigned States>
__attribute__((target("avx")))
Site<States> project_avx(const Matrix<States>& matrix,const Site<States>& inside) {
#if AIOI_GNU_X86_ORDERED_PROTEIN_SPR
    if constexpr(States==20)
        if(__builtin_cpu_supports("avx512f")) return project_protein_wide(matrix,inside);
#endif
    Site<States> out;
    out.exponent=inside.exponent;
    for(unsigned k=0;k<4;++k) {
        __m256d sums[States/4];
        const auto first=_mm256_set1_pd(inside.values[k][0]);
        for(unsigned lane=0;lane<States/4;++lane)
            sums[lane]=_mm256_mul_pd(_mm256_loadu_pd(matrix[k].data()+4*lane),first);
        for(unsigned j=1;j<States;++j) {
            const auto partial=_mm256_set1_pd(inside.values[k][j]);
            for(unsigned lane=0;lane<States/4;++lane) {
                const auto coefficients=_mm256_loadu_pd(matrix[k].data()+States*j+4*lane);
                sums[lane]=_mm256_add_pd(sums[lane],_mm256_mul_pd(coefficients,partial));
            }
        }
        for(unsigned lane=0;lane<States/4;++lane) _mm256_storeu_pd(out.values[k]+4*lane,sums[lane]);
    }
    return out;
}

template<unsigned States>
__attribute__((target("avx")))
double product_avx(const Site<States>& a,const Site<States>& b,Site<States>& out) {
#if AIOI_GNU_X86_ORDERED_PROTEIN_SPR
    if constexpr(States==20) {
        auto lo=_mm256_setzero_pd(),hi=lo;
        for(unsigned k=0;k<4;++k) for(unsigned i=0;i<20;i+=4) {
            const auto values=_mm256_mul_pd(_mm256_loadu_pd(a.values[k]+i),_mm256_loadu_pd(b.values[k]+i));
            _mm256_storeu_pd(out.values[k]+i,values);
            auto& dest=i%8?hi:lo;
            dest=_mm256_max_pd(values,dest);
        }
        double maxima[4];
        _mm256_storeu_pd(maxima,_mm256_max_pd(lo,hi));
        return std::max({maxima[0],maxima[1],maxima[2],maxima[3]});
    }
#endif
    auto maximum=_mm256_setzero_pd();
    for(unsigned k=0;k<4;++k) for(unsigned i=0;i<States;i+=4) {
        const auto values=_mm256_mul_pd(_mm256_loadu_pd(a.values[k]+i),_mm256_loadu_pd(b.values[k]+i));
        _mm256_storeu_pd(out.values[k]+i,values);
        maximum=_mm256_max_pd(values,maximum);
    }
    double maxima[4];
    _mm256_storeu_pd(maxima,maximum);
    return std::max({maxima[0],maxima[1],maxima[2],maxima[3]});
}
#endif

template<unsigned States>
void rescale_product(Site<States>& out,double maximum) {
    if(maximum>0.&&maximum<1e-65) {
        int exponent=0;
        std::frexp(maximum,&exponent);
#if AIOI_ARM_PROTEIN_SPR || AIOI_GNU_X86_ORDERED_PROTEIN_SPR
        if(States==20 && -exponent<std::numeric_limits<double>::max_exponent) {
            // All products are nonnegative. Scaling up by this exact power
            // of two leaves even the largest entry below one.
            const double factor=std::ldexp(1.,-exponent);
            for(auto& row:out.values) for(double& x:row) x*=factor;
        } else
#endif
        {
            for(auto& row:out.values) for(double& x:row) x=std::ldexp(x,-exponent);
        }
        out.exponent+=exponent;
    }
}

template<unsigned States>
Site<States> product(const Site<States>& a,const Site<States>& b) {
    Site<States> out;
    out.exponent=a.exponent+b.exponent;
    double maximum=0.;
#if AIOI_ARM_PROTEIN_SPR
    if constexpr(States==4 || States==20) {
        // Independent maxima avoid serializing all four rate classes.
        // Both state counts are multiples of four.
        auto lo=vdupq_n_f64(0.),hi=lo;
        for(unsigned k=0;k<4;++k) for(unsigned j=0;j<States;j+=4) {
            const auto x=vmulq_f64(vld1q_f64(a.values[k]+j),vld1q_f64(b.values[k]+j));
            const auto y=vmulq_f64(vld1q_f64(a.values[k]+j+2),vld1q_f64(b.values[k]+j+2));
            vst1q_f64(out.values[k]+j,x);
            vst1q_f64(out.values[k]+j+2,y);
            lo=vmaxnmq_f64(lo,x);
            hi=vmaxnmq_f64(hi,y);
        }
        maximum=vmaxnmvq_f64(vmaxnmq_f64(lo,hi));
    } else
#endif
#if AIOI_NATIVE_AVX20_ENABLED
    if(avx_grafts_available()) maximum=product_avx(a,b,out);
    else
#endif
    for(unsigned k=0;k<4;++k) for(unsigned j=0;j<States;++j) {
        out.values[k][j]=a.values[k][j]*b.values[k][j];
        maximum=std::max(maximum,out.values[k][j]);
    }
    rescale_product(out,maximum);
    return out;
}

template<unsigned States>
Site<States> project(const Matrix<States>& matrix,const Site<States>& inside) {
#if AIOI_NATIVE_AVX20_ENABLED
    if(avx_grafts_available()) return project_avx(matrix,inside);
#endif
    Site<States> out;
    out.exponent=inside.exponent;
    for(unsigned k=0;k<4;++k) {
        for(unsigned i=0;i<States;++i) out.values[k][i]=matrix[k][i]*inside.values[k][0];
        for(unsigned j=1;j<States;++j) for(unsigned i=0;i<States;++i)
            out.values[k][i]+=matrix[k][j*States+i]*inside.values[k][j];
    }
    return out;
}

#if AIOI_ARM_PROTEIN_SPR
enum class ArmProteinSpr { off, on, audit };
ArmProteinSpr arm_protein_spr_mode() {
    std::uint64_t control=0;
    __asm__ volatile("mrs %0, fpcr" : "=r"(control));
    constexpr std::uint64_t special=(3ULL<<22)|(1ULL<<24)|(0x1fULL<<8)|(1ULL<<15)|3ULL;
    if(control&special) return ArmProteinSpr::off;
    static const auto mode=[] {
        const auto* value=std::getenv("AIOI_TEST_ARM_PROTEIN_SPR");
        const auto option=value?std::string_view(value):std::string_view{};
        return option=="off"?ArmProteinSpr::off:option=="audit"?ArmProteinSpr::audit:ArmProteinSpr::on;
    }();
    return mode;
}

// Each vector owns two output states. Retain the original coefficient
// order and keep the full and half projections together on internal edges.
template<bool Pair>
__attribute__((noinline))
void project_protein_arm(const Matrix<20>& a,const Matrix<20>& b,const Site<20>& inside,
                         Site<20>& first,Site<20>& second) {
    first.exponent=inside.exponent;
    if constexpr(Pair) second.exponent=inside.exponent;
    constexpr unsigned states=20,lanes=states/2;
    for(unsigned k=0;k<4;++k) {
        float64x2_t left[lanes],right[lanes];
        AIOI_SPR_UNROLL_PROJECTIONS
        for(unsigned i=0;i<lanes;++i) {
            left[i]=vmulq_n_f64(vld1q_f64(a[k].data()+2*i),inside.values[k][0]);
            if constexpr(Pair) right[i]=vmulq_n_f64(vld1q_f64(b[k].data()+2*i),inside.values[k][0]);
        }
        for(unsigned j=1;j<states;++j) {
            const double partial=inside.values[k][j];
            AIOI_SPR_UNROLL_PROJECTIONS
            for(unsigned i=0;i<lanes;++i) {
                left[i]=vfmaq_n_f64(left[i],vld1q_f64(a[k].data()+j*states+2*i),partial);
                if constexpr(Pair) right[i]=vfmaq_n_f64(right[i],vld1q_f64(b[k].data()+j*states+2*i),partial);
            }
        }
        AIOI_SPR_UNROLL_PROJECTIONS
        for(unsigned i=0;i<lanes;++i) {
            vst1q_f64(first.values[k]+2*i,left[i]);
            if constexpr(Pair) vst1q_f64(second.values[k]+2*i,right[i]);
        }
    }
}

// Share the matrix loads while keeping the original state and site sums.
__attribute__((noinline))
void project_protein_arm_site_pair(const Matrix<20>& matrix,
        const Site<20>& first,const Site<20>& second,Site<20>& output_first,Site<20>& output_second) {
    output_first.exponent=first.exponent;
    output_second.exponent=second.exponent;
    constexpr unsigned states=20,lanes=states/2;
    for(unsigned k=0;k<4;++k) {
        float64x2_t left[lanes],right[lanes];
        AIOI_SPR_UNROLL_PROJECTIONS
        for(unsigned i=0;i<lanes;++i) {
            const auto coefficient=vld1q_f64(matrix[k].data()+2*i);
            left[i]=vmulq_n_f64(coefficient,first.values[k][0]);
            right[i]=vmulq_n_f64(coefficient,second.values[k][0]);
        }
        for(unsigned j=1;j<states;++j) {
            const double a=first.values[k][j],b=second.values[k][j];
            AIOI_SPR_UNROLL_PROJECTIONS
            for(unsigned i=0;i<lanes;++i) {
                const auto coefficient=vld1q_f64(matrix[k].data()+j*states+2*i);
                left[i]=vfmaq_n_f64(left[i],coefficient,a);
                right[i]=vfmaq_n_f64(right[i],coefficient,b);
            }
        }
        AIOI_SPR_UNROLL_PROJECTIONS
        for(unsigned i=0;i<lanes;++i) {
            vst1q_f64(output_first.values[k]+2*i,left[i]);
            vst1q_f64(output_second.values[k]+2*i,right[i]);
        }
    }
}

void audit_arm_projection(const Site<20>& actual,const Site<20>& expected) {
    if(actual.exponent!=expected.exponent) throw Error(ExitCode::numerical,"Arm protein SPR projection scale mismatch");
    for(unsigned category=0;category<4;++category) for(unsigned i=0;i<20;++i)
        if(std::bit_cast<std::uint64_t>(actual.values[category][i])!=std::bit_cast<std::uint64_t>(expected.values[category][i]))
            throw Error(ExitCode::numerical,"Arm protein SPR projection arithmetic mismatch");
}
#endif

#if AIOI_ARM_PROTEIN_SPR || AIOI_GNU_X86_ORDERED_PROTEIN_SPR
// Write the selected columns straight into the panel. Returning a Site by
// value can put all four categories on the stack before copying them out.
void project_observed_protein_tip(const Matrix<20>& matrix,unsigned state,Site<20>& result) {
    result.exponent=0;
    for(unsigned category=0;category<4;++category) {
        // Addition to zero reproduces the sign of zeros in the dot product.
#if AIOI_ARM_PROTEIN_SPR
        // Apple Clang scalarizes the loop when writing into a caller's row.
        for(unsigned parent=0;parent<20;parent+=2) {
            const auto pair=vld1q_f64(&matrix[category][state*20+parent]);
            vst1q_f64(result.values[category]+parent,vaddq_f64(pair,vdupq_n_f64(0.)));
        }
#else
        for(unsigned parent=0;parent<20;++parent)
            result.values[category][parent]=matrix[category][state*20+parent]+0.;
#endif
    }
}
#endif

template<unsigned States>
double join_log_likelihood(const Substitution& model,const Site<States>& a,const Site<States>& b,const Site<States>& c) {
    double probability=0.;
    for(unsigned k=0;k<4;++k) {
        double conditional=0.;
        for(unsigned state=0;state<States;++state)
            conditional+=model.frequencies[state]*a.values[k][state]*b.values[k][state]*c.values[k][state];
        probability+=model.weights[k]*conditional;
    }
    return std::log(probability)+std::numbers::ln2*(a.exponent+b.exponent+c.exponent);
}

#if AIOI_NATIVE_AVX20_ENABLED
// Keep the adjacent partial in the AVX kernel across both edge projections.
// The four state products are independent; reduce them in the scalar order.
__attribute__((target("avx")))
double dna_edge_sites(const Substitution& model,const EdgeMatrices<4>& edge,const Site<4>* above,
                      const Site<4>* sister,const Site<4>* midpoint,const Site<4>* cut,
                      Site<4>* below,const double* weights,std::size_t width) {
    const auto frequencies=_mm256_loadu_pd(model.frequencies.data());
    double sum=0.;
    for(std::size_t site=0;site<width;++site) {
        Site<4> adjacent;
        adjacent.exponent=above[site].exponent+sister[site].exponent;
        const double maximum=product_avx(above[site],sister[site],adjacent);
        rescale_product(adjacent,maximum);
        if(below) below[site]=project_avx(edge.full,adjacent);
        const auto opposite=project_avx(edge.half,adjacent);
        double probability=0.;
        for(unsigned k=0;k<4;++k) {
            auto terms=_mm256_mul_pd(frequencies,_mm256_loadu_pd(midpoint[site].values[k]));
            terms=_mm256_mul_pd(terms,_mm256_loadu_pd(opposite.values[k]));
            terms=_mm256_mul_pd(terms,_mm256_loadu_pd(cut[site].values[k]));
            double states[4];
            _mm256_storeu_pd(states,terms);
            const double conditional=((0.+states[0])+states[1])+states[2]+states[3];
            probability+=model.weights[k]*conditional;
        }
        const auto exponent=midpoint[site].exponent+opposite.exponent+cut[site].exponent;
        sum+=weights[site]*(std::log(probability)+std::numbers::ln2*exponent);
    }
    return sum;
}

#if AIOI_GNU_X86_ORDERED_PROTEIN_SPR
// Keep the adjacent partial in AVX until it has been propagated and scored.
// The 20 state products are independent, and the sum is left-to-right.
__attribute__((target("avx")))
double lg_edge_sites(const Substitution& model,const Matrix<20>& full,const Matrix<20>& half,
                     const Site<20>* above,const Site<20>* sister,const Site<20>* midpoint,
                     const Site<20>* cut,Site<20>* below,const double* weights,std::size_t width) {
    __m256d frequencies[5];
    for(unsigned block=0;block<5;++block) frequencies[block]=_mm256_loadu_pd(model.frequencies.data()+4*block);
    double sum=0.;
    for(std::size_t site=0;site<width;++site) {
        Site<20> adjacent;
        adjacent.exponent=above[site].exponent+sister[site].exponent;
        const auto maximum=product_avx(above[site],sister[site],adjacent);
        rescale_product(adjacent,maximum);
        if(below) below[site]=project_avx(full,adjacent);
        const auto opposite=project_avx(half,adjacent);
        double probability=0.;
        for(unsigned cat=0;cat<4;++cat) {
            double ordered=0.;
            for(unsigned packet=0;packet<5;++packet) {
                const auto first=packet*4;
                auto terms=_mm256_mul_pd(frequencies[packet],_mm256_loadu_pd(midpoint[site].values[cat]+first));
                terms=_mm256_mul_pd(terms,_mm256_loadu_pd(opposite.values[cat]+first));
                terms=_mm256_mul_pd(terms,_mm256_loadu_pd(cut[site].values[cat]+first));
                double values[4];
                _mm256_storeu_pd(values,terms);
                for(double value:values) ordered+=value;
            }
            probability+=model.weights[cat]*ordered;
        }
        const auto scale=midpoint[site].exponent+opposite.exponent+cut[site].exponent;
        sum+=weights[site]*(std::log(probability)+std::numbers::ln2*scale);
    }
    return sum;
}
#endif
#endif
template<unsigned States>
std::optional<std::vector<std::array<double,2>>> nni_scores(const Tree& tree,const Patterns& patterns,
                                                          const Substitution& model,unsigned requested) {
    TimingScope timing(TimingPhase::nni_sequence_scoring);
#if AIOI_GNU_X86_ORDERED_PROTEIN_SPR
    const bool observed_tips=States==20 && model.free_rate && patterns.taxa.size()>=4096 &&
        patterns.masks.size()>=128 && avx_grafts_available() && default_projection_policy() &&
        std::ranges::equal(model.empirical_exchangeabilities,lg_exchangeabilities);
#endif
    const auto block=std::max<std::size_t>(States==4?64:16,std::min(64u,requested));
    const auto workers=std::clamp<std::size_t>(requested,1,std::max<std::size_t>(1,std::min(block,patterns.masks.size())));
    const auto order=postorder(tree);
    std::optional<SiteBlockWorkers> pool;
    if(workers>1) {
        pool.emplace();
        pool->start(workers);
        if(auto* session=TimingSession::current()) session->note_concurrency(static_cast<unsigned>(workers));
    }
    std::vector<Matrix<States>> edge(tree.nodes.size());
    std::vector<std::size_t> taxon(tree.nodes.size());
    std::vector<NodeId> outside_row(tree.nodes.size());
    outside_row[tree.root]=tree.root;
    for(auto id:order) {
        const auto& node=tree.nodes[id];
        if(node.leaf()) taxon[id]=tip_index(patterns,node.label);
        else if(node.children.size()!=2) invalid("NNI scoring requires a binary tree");
        if(!node.leaf()) {
            outside_row[node.children[0]]=node.children[1];
            outside_row[node.children[1]]=node.children[0];
        }
    }
    auto prepare_edges=[&](std::size_t lane) {
        for(std::size_t i=lane;i<order.size();i+=workers) {
            const auto id=order[i];
            if(id!=tree.root) edge[id]=transition_matrix<States>(model,tree.nodes[id].length.value_or(.1));
        }
    };
    if(pool) pool->dispatch(workers,prepare_edges);
    else prepare_edges(0);
    std::vector<std::array<double,2>> scores(tree.nodes.size());
    std::vector<std::array<double,2>> contributions(pool?tree.nodes.size()*block:0);
    std::vector<Site<States>> full(tree.nodes.size()*block);
    for(std::size_t i=0;i<block;++i) {
        auto& root=full[tree.root*block+i];
        for(auto& category:root.values) std::fill_n(category,States,1.);
    }
    for(std::size_t begin=0;begin<patterns.masks.size();begin+=block) {
        const auto width=std::min(block,patterns.masks.size()-begin);
        const auto bands=std::min(width,workers);
        std::atomic_bool cancelled=false;
        auto prune=[&](std::size_t lane) {
            const auto first=lane*width/bands,last=(lane+1)*width/bands;
            auto expired=[&] {
                if(lane==0 && CpuBudget::expired()) cancelled.store(true,std::memory_order_relaxed);
                return cancelled.load(std::memory_order_relaxed);
            };
            for(auto id:order) {
                if(expired()) return;
                if(id==tree.root) continue;
                const auto& node=tree.nodes[id];
                for(std::size_t i=first;i<last;++i) {
                    Site<States> row;
                    if(node.leaf()) {
                        const auto mask=patterns.masks[begin+i][taxon[id]];
#if AIOI_GNU_X86_ORDERED_PROTEIN_SPR
                        if constexpr(States==20) if(observed_tips && std::has_single_bit(mask)) {
                            const auto state=static_cast<unsigned>(std::countr_zero(mask));
                            if(state<States) {
                                project_observed_protein_tip(edge[id],state,full[id*block+i]);
                                continue;
                            }
                        }
#endif
                        row=tip_likelihood<States>(mask);
                    } else row=product(full[node.children[0]*block+i],full[node.children[1]*block+i]);
                    full[id*block+i]=project(edge[id],row);
                }
            }
            for(auto it=order.rbegin();it!=order.rend();++it) {
                if(expired()) return;
                const auto parent=*it;
                const auto& kids=tree.nodes[parent].children;
                const auto* outside_parent=full.data()+outside_row[parent]*block;
                for(std::size_t side=0;side<kids.size();++side) {
                    const auto id=kids[side],sibling=kids[1-side];
                    const auto& children=tree.nodes[id].children;
                    if(children.empty()) continue;
                    for(std::size_t i=first;i<last;++i) {
                        const auto& up=outside_parent[i];
                        auto& other=full[sibling*block+i];
                        for(unsigned which=0;which<2;++which) {
                            // apply_nni swaps these subtrees with their stem lengths intact.
                            const auto retained=children[1-which],exchanged=children[which];
                            const auto pair=project(edge[id],product(full[retained*block+i],other));
                            const double weighted=patterns.weights[begin+i]*join_log_likelihood(
                                model,up,full[exchanged*block+i],pair);
                            if(pool) contributions[id*block+i][which]=weighted;
                            else scores[id][which]+=weighted;
                        }
                        // The sibling's inside row has had its last reader. Reuse
                        // its slot for this child's outside row on the next level.
                        other=project(edge[id],product(up,other));
                    }
                }
            }
        };
        if(pool) {
            pool->dispatch(bands,prune);
            if(cancelled.load(std::memory_order_relaxed) || CpuBudget::expired()) return std::nullopt;
            // Sum each candidate in input pattern order regardless of the
            // site bands that computed its contributions.
            pool->dispatch(workers,[&](std::size_t lane) {
                for(std::size_t j=lane;j<order.size();j+=workers) {
                    const auto id=order[j];
                    if(id==tree.root || tree.nodes[id].leaf()) continue;
                    for(std::size_t i=0;i<width;++i)
                        for(unsigned which=0;which<2;++which)
                            scores[id][which]+=contributions[id*block+i][which];
                }
            });
        } else {
            prune(0);
            if(cancelled.load(std::memory_order_relaxed)) return std::nullopt;
        }
    }
    return scores;
}

}

#ifdef AIOI_TEST_SPR_PANEL_PROBE
int probe_protein_projection(const std::array<std::array<double,400>,4>& matrix,
                             const std::array<double,80>& input,std::array<double,80>& output) {
    Site<20> inside{};
    inside.exponent=-27;
    for(unsigned j=0;j<80;++j) inside.values[j/20][j%20]=input[j];
    const auto value=project(matrix,inside);
    for(unsigned j=0;j<80;++j) output[j]=value.values[j/20][j%20];
    return value.exponent;
}

template<unsigned States>
int probe_spr_product(const std::array<double,4*States>& a,const std::array<double,4*States>& b,
                      std::array<double,4*States>& output) {
    Site<States> left{},right{};
    left.exponent=-17;
    right.exponent=-38;
    for(unsigned j=0;j<4*States;++j) {
        left.values[j/States][j%States]=a[j];
        right.values[j/States][j%States]=b[j];
    }
    const auto value=product(left,right);
    for(unsigned j=0;j<4*States;++j) output[j]=value.values[j/States][j%States];
    return value.exponent;
}
template int probe_spr_product<4>(const std::array<double,16>&,const std::array<double,16>&,std::array<double,16>&);
template int probe_spr_product<20>(const std::array<double,80>&,const std::array<double,80>&,std::array<double,80>&);
#endif

std::optional<std::vector<std::array<double,2>>> nni_sequence_likelihoods(
    const Tree& tree,const Patterns& patterns,const Substitution& model,unsigned workers) {
    if(model.rates.size()!=4||model.weights.size()!=4) invalid("NNI scoring requires four rate categories");
    if(model.states==4) return nni_scores<4>(tree,patterns,model,workers);
    if(model.states==20) return nni_scores<20>(tree,patterns,model,workers);
    invalid("NNI scoring requires DNA or protein states");
}

struct SprSequenceLikelihood::Impl {
    unsigned workers_used=1;
    bool cache_sparse_outside=false;
    bool lg_certificates=false,allow_lg_paths=false;
    bool medium_screen=false;
    bool dna_panel_reuse=false;
    virtual ~Impl()=default;
    virtual bool filter_intervals(SprIntervals&)=0;
    virtual bool enable_medium_screen()=0;
    virtual bool enable_transfer_lg_screen(bool incumbent_only)=0;
    virtual bool enable_high_rate_guard(const Tree&,const Substitution&)=0;
    virtual std::optional<double> score(NodeId cut,NodeId target,std::size_t remaining)=0;
    virtual std::optional<std::vector<double>> score_selected(
        std::span<const SprMove>,std::span<const double> floors={},std::span<unsigned char> dropped={})=0;
};

template<unsigned States>
struct SprSequenceLikelihood::Workspace final:Impl {
    const bool large_local, large_broad_protein, pooled_half, default_matrix_policy, lazy_site_storage;
    const bool parallel_broad, medium_cuts;
    bool identity_projection=false,has_zero_edge=false;
    bool transfer_lg=false;
    struct Component {NodeId top,tip;};
    panel_storage::vector<Component> components;
    unsigned zero_classes=0; // Bit mask published only after transfer guard admission.
#if AIOI_GNU_X86_ORDERED_PROTEIN_SPR
    bool fused_protein_projection=false;
#endif
#if AIOI_ARM_PROTEIN_SPR
    ArmProteinSpr arm_projection=ArmProteinSpr::off;
    const bool wide_local_protein;
#else
    static constexpr bool wide_local_protein=false;
#endif
    const std::size_t block;
    struct Step {
        NodeId node, other;
        std::size_t parent_row, node_row;
    };
    // A conditional lower bound at an unchanged target midpoint.
    // Code zero leaves the ordinary likelihood ceiling unchanged.
    static constexpr double levels[]={.0625,.125,.25,.375,.4375,.46875,.5,.75};
    static constexpr unsigned codes=1+States*std::size(levels);
    static_assert(codes<=256);
#if AIOI_ARM_PROTEIN_SPR
    // One byte per downward-rounded reduction permits table lookups
    // across 16 targets. Clipping a reduction only loosens the bound.
    static constexpr std::size_t target_width=16;
    static constexpr double penalty_scale=128.;
    using PenaltyValue=std::uint8_t;
#else
    static constexpr std::size_t target_width=1;
    static constexpr double penalty_scale=4096.;
    using PenaltyValue=std::uint16_t;
#endif
    using Penalty=std::array<PenaltyValue,codes>;
    bool target_ready=false;
    panel_storage::vector<unsigned char> target_hint;
    std::vector<NodeId> context_root;
    struct Cut {
        NodeId node,anchor;
        EdgeMatrices<States> sibling_edge;
        std::vector<double> scores;
        std::vector<Step> neighborhood;
        bool sibling_identity;
        std::vector<double> upper{},minimum{},discrimination{},ordered{};
        std::vector<std::uint32_t> column{};
        std::size_t stride=0;
        bool measuring=false,check_stem=false;
        std::vector<NodeId> conflicts{};
        std::vector<Penalty> penalties{};
        // Disjoint panel storage, in path order within each site block.
        Site<States>* measured=nullptr;
        std::size_t path_rows=0;
#ifdef AIOI_TEST_SPR_PANEL_PROBE
        std::size_t restored_sites=0;
#endif
        std::vector<std::uint32_t> remaining_penalty{};
        std::span<const SprIntervals::Range> runs{};
        std::size_t early=0,grouped=0,largest=0;
    };
    const std::size_t radius;
    std::size_t cuts_per_batch;
    const Tree& tree;
    std::vector<std::array<double,States>> profile;
    const Patterns& patterns;
    const Substitution& model;
    const std::vector<NodeId> order;
    std::vector<std::size_t> position,taxon;
    // Only internal nodes propagate a downward message to another edge.
    std::vector<std::size_t> outside_offset;
    std::size_t internal_nodes=0;
    std::vector<EdgeMatrices<States>> edge;
    std::vector<Matrix<States>> original_full;
    static constexpr std::size_t half_chunk_size=128;
    std::vector<std::unique_ptr<Matrix<States>[]>> half_chunks;
    std::vector<Matrix<States>*> original_half,free_half;
    std::vector<NodeId> live_half;
    std::vector<bool> required_half;
    // Site blocking bounds memory independently of the alignment length.
    std::vector<Site<States>> inside,full;
    SprSiteBuffer<Site<States>> half,source_outside;
    Site<States>* active_full=full.data();
    Site<States>* active_half=half.data();
    std::unique_ptr<Site<States>[]> cached_sites;
    std::unique_ptr<Site<States>[]> cached_outside;
    std::vector<std::size_t> subtree_begin;
    std::vector<bool> sites_ready;
    bool try_cache_sites=false;
    bool seen_large_panel=false,seen_sparse_panel=false,cache_full_only=false;
    struct Scratch {
        std::vector<Site<States>> outside,changed_full,changed_half;
        std::vector<std::size_t> changed_slot;
        std::vector<NodeId> pending;
        static constexpr std::size_t original_slot=std::numeric_limits<std::size_t>::max();
        Scratch(std::size_t nodes,std::size_t internal_nodes,std::size_t depth,std::size_t block):
            outside(internal_nodes*block),changed_full((depth+1)*block),changed_half(changed_full.size()),
            changed_slot(nodes,original_slot) {}
    };
    unsigned requested_workers;
    static constexpr std::size_t max_panel_nodes=2*10'000-1;
    bool wide_panel=false;
    SprScoringActivity* activity;
    std::size_t maximum_depth=0;
    std::vector<Scratch> workers;
    std::vector<Cut> cuts;
    std::vector<bool> half_needed,outside_needed;
    // On the path above a suppressed parent only the inside changes.
    // Share the opposite projections across cuts in one local site pass.
    bool local_reuse=false;
    panel_storage::vector<std::size_t> opposite_row;
    std::vector<Site<States>> opposite_half;
    std::size_t current_cut=0;

    Workspace(const Tree& t,const Patterns& p,const Substitution& s,std::size_t maximum_radius,unsigned threads,SprScoringActivity* shared_activity):
        large_local(maximum_radius==4 && p.taxa.size()>=4096 && supports_large_local(States)),
        large_broad_protein(States==20 && maximum_radius==0 && p.taxa.size()>=4096),
        pooled_half(States==20 && large_local && s.free_rate &&
                    std::ranges::equal(s.empirical_exchangeabilities,lg_exchangeabilities)),
        default_matrix_policy(pooled_half && !MemoryBudget::current() && default_projection_policy()),
        lazy_site_storage(default_matrix_policy && threads>=8 && p.taxa.size()==10'000 && p.masks.size()==472),
        parallel_broad(!maximum_radius && p.taxa.size()>=4096 && threads>1 && !MemoryBudget::current()),
        medium_cuts(p.taxa.size()<1000 && (p.taxa.size()>=500 ||
            (p.taxa.size()>=400 && s.free_rate && threads>=8 && !maximum_radius && !MemoryBudget::current()))),
#if AIOI_ARM_PROTEIN_SPR
        wide_local_protein(States==20 && large_local && threads>=8 && !MemoryBudget::current()),
#endif
        block(States==4 ? ((large_local || (!maximum_radius && p.taxa.size()>=4096)) ? 16 : 64)
                        : ((large_local || large_broad_protein) && !wide_local_protein ? 8 : 16)),
        radius(maximum_radius),
        cuts_per_batch(!maximum_radius && States==4 && p.taxa.size()>=4096 ? 8 :
            (States==4 || (threads>=8 && medium_cuts) ? 128 : 16)),
        tree(t),patterns(p),model(s),order(postorder(t)),position(t.nodes.size()),taxon(t.nodes.size()),outside_offset(t.nodes.size()),
        edge(pooled_half?0:t.nodes.size()),original_full(pooled_half?t.nodes.size():0),
        original_half(original_full.size()),inside(large_local||large_broad_protein ? 0 : t.nodes.size()*block),full(t.nodes.size()*block),
        half(full.size(),lazy_site_storage),
        requested_workers(std::clamp(threads,1u,
            large_local && !MemoryBudget::current() &&
                (threads>8 || (threads==8 && s.free_rate && !CpuBudget::cpu_limited())) ? 64u :
            shared_activity && maximum_radius==4 && threads>4 ? 16u :
            !maximum_radius && medium_cuts ? 8u : 4u)),activity(shared_activity) {
        if(s.states!=States||s.rates.size()!=4||s.weights.size()!=4)
            invalid("SPR midpoint scoring requires four rate categories");
        std::vector<std::size_t> depth(t.nodes.size());
        for(auto it=order.rbegin();it!=order.rend();++it) {
            for(auto child:t.nodes[*it].children) depth[child]=depth[*it]+1;
            maximum_depth=std::max(maximum_depth,depth[*it]);
        }
        for(std::size_t i=0;i<order.size();++i) {
            const auto id=order[i];
            const auto& node=t.nodes[id];
            position[id]=i;
            if(node.leaf()) taxon[id]=tip_index(p,node.label);
            else {
                if(node.children.size()!=2) invalid("SPR midpoint scoring requires a binary tree");
                outside_offset[id]=internal_nodes++*block;
            }
            if(id==t.root) continue;
            const auto length=node.length.value_or(.1);
            if(length==0.) has_zero_edge=true;
            if(pooled_half) original_full[id]=transition_matrix<States>(s,length);
            else edge[id]=edge_matrices<States>(s,length);
        }
        if(parallel_broad) {
#if defined(AIOI_ARM_ORDERED_RELEASE) || defined(AIOI_ORDERED_APPLE_TRANSITION)
            if constexpr(States==4)
                try_cache_sites=threads>=8 && p.taxa.size()>=8192 && p.masks.size()>=128;
#endif
            // Each cut worker holds an outside pass and two changed inside
            // paths. Size the team from these rows before reserving workers.
            const auto scratch=(internal_nodes+2*(maximum_depth+1))*block*sizeof(Site<States>)
                +2*t.nodes.size()*sizeof(Site<States>*);
            constexpr std::size_t scratch_budget=4ull*1024*1024*1024;
            const auto width=std::min<std::size_t>({threads,64,scratch_budget/scratch});
            requested_workers=std::max(requested_workers,static_cast<unsigned>(width));
            wide_panel=wide_spr_panel(threads) && width>=8 && !activity && s.free_rate &&
                p.taxa.size()>=8192 && p.taxa.size()<=10'000 && order.size()==t.nodes.size() &&
                order.size()<=max_panel_nodes && !CpuBudget::cpu_limited();
            cuts_per_batch=std::max<std::size_t>(cuts_per_batch,requested_workers);
        }
        workers.reserve(requested_workers);
        if(radius) source_outside.allocate(internal_nodes*block,lazy_site_storage);
    }

    const Matrix<States>& full_matrix(NodeId id) const {
        if constexpr(States==20) if(pooled_half) return original_full[id];
        return edge[id].full;
    }

    const Matrix<States>& half_matrix(NodeId id) const {
        if constexpr(States==20) if(pooled_half) return *original_half[id];
        return edge[id].half;
    }

    bool original_identity(NodeId id) const noexcept {
        if constexpr(States==20)
            return identity_projection && zero_length_bits(tree.nodes[id].length.value_or(.1));
        else return false;
    }

    static Site<States> graft_project(const Matrix<States>& matrix,const Site<States>& row,
                                      bool identity) {
        if constexpr(States==20) if(identity) return row;
        return project(matrix,row);
    }

    void prepare_local_paths() {
        opposite_row.assign(order.size(),Scratch::original_slot);
        std::size_t rows=0;
        for(const auto& cut:cuts) {
            const auto parent=*tree.nodes[cut.node].parent;
            for(auto id=*tree.nodes[parent].parent;id!=cut.anchor;id=*tree.nodes[id].parent) {
                if(opposite_row[id]!=Scratch::original_slot) continue;
                opposite_row[id]=rows;
                rows+=block;
            }
        }
        opposite_half.resize(rows);
        // The anchor and its ancestors are already marked. Extend the
        // original outside pass down to each cut's grandparent.
        for(auto id:order) if(opposite_row[id]!=Scratch::original_slot) outside_needed[id]=true;
    }

    // The measurement pass already projects the fused sibling and
    // each changed ancestor up to the root. Reuse the full rows for
    // this panel only, including their exact scaling exponents.
    std::unique_ptr<Site<States>[]> measured_paths;
    bool plan_measured_paths(std::size_t blocks) {
        constexpr std::size_t capacity=(160ull<<20)/sizeof(Site<States>);
        if(!blocks || blocks>capacity/block) return false;
        const auto sites=blocks*block;
        std::size_t offset=0;
        for(auto& cut:cuts) {
            std::size_t rows=1;
            const auto parent=*tree.nodes[cut.node].parent;
            for(auto id=*tree.nodes[parent].parent;id!=tree.root;id=*tree.nodes[id].parent) ++rows;
            if(rows>(capacity-offset)/sites) continue;
            if(!measured_paths) measured_paths=panel_storage::make_unique_for_overwrite<Site<States>[]>(capacity);
            cut.measured=measured_paths.get()+offset;
            cut.path_rows=rows;
            offset+=rows*sites;
        }
        return offset!=0;
    }

    // Above a suppressed parent, the outside message on the changed
    // path uses the original parent context and the original sister.
    // Share these rows across nearby cuts for just one exact site block.
    struct OutsideStep { NodeId node,sister; };
    std::vector<OutsideStep> shared_path;
    std::vector<Site<States>> shared_outside;
    void plan_shared_path() {
        opposite_row.assign(order.size(),Scratch::original_slot);
        bool shared=false;
        for(const auto& cut:cuts) {
            const auto parent=*tree.nodes[cut.node].parent;
            const auto start=shared_path.size();
            for(auto id=*tree.nodes[parent].parent;id!=tree.root;id=*tree.nodes[id].parent) {
                if(opposite_row[id]!=Scratch::original_slot) {shared=true;break;}
                if(shared_path.size()+2>(4ull<<20)/block/sizeof(Site<States>)) {
                    shared_path.clear();
                    return;
                }
                const auto& pair=tree.nodes[*tree.nodes[id].parent].children;
                shared_path.push_back({id,pair[pair.front()==id]});
                opposite_row[id]=shared_path.size()*block;
            }
            // The first already recorded ancestor precedes this entire path.
            std::reverse(shared_path.begin()+static_cast<std::ptrdiff_t>(start),shared_path.end());
        }
        if(!shared) {
            shared_path.clear();
            return;
        }
        opposite_row[tree.root]=0;
        shared_outside.resize((shared_path.size()+1)*block);
        opposite_half.resize(shared_outside.size());
    }
    void prepare_shared_path(std::size_t first,std::size_t last) {
        set_outside_root(shared_outside.data(),0,first,last);
        for(const auto [id,sister]:shared_path) {
            const auto from=opposite_row[*tree.nodes[id].parent];
            const auto to=opposite_row[id];
            for(auto i=first;i<last;++i) {
                const auto row=product(shared_outside[from+i],active_full[sister*block+i]);
                shared_outside[to+i]=project(full_matrix(id),row);
                opposite_half[to+i]=project(half_matrix(id),row);
            }
        }
    }

    void prepare_half_matrices() {
        // The original-tree site pass uses the attachment edges. Each cut
        // also projects changed inside messages on its path to the anchor.
        required_half=half_needed;
        for(const auto& cut:cuts) {
            const auto parent=*tree.nodes[cut.node].parent;
            for(auto id=*tree.nodes[parent].parent;id!=cut.anchor;id=*tree.nodes[id].parent)
                required_half[id]=true;
        }

        // Fill runs after the previous workers joined. Return obsolete slots
        // before allocating new ones, retaining the batch intersection.
        for(auto id:live_half) {
            if(required_half[id]) continue;
            if(original_half[id]!=&original_full[id]) free_half.push_back(original_half[id]);
            original_half[id]=nullptr;
        }
        live_half.clear();
        for(auto id:order) {
            if(!required_half[id]) continue;
            if(!original_half[id]) {
                const auto length=tree.nodes[id].length.value_or(.1);
                if(length==0.) original_half[id]=&original_full[id];
                else {
                    if(free_half.empty()) {
                        // Stable matrix addresses, at most one partial chunk.
                        auto& chunk=half_chunks.emplace_back(std::make_unique_for_overwrite<Matrix<States>[]>(half_chunk_size));
                        for(std::size_t i=0;i<half_chunk_size;++i) free_half.push_back(chunk.get()+i);
                    }
                    auto* slot=free_half.back();
                    free_half.pop_back();
                    *slot=transition_matrix<States>(model,length*.5);
                    original_half[id]=slot;
                }
            }
            live_half.push_back(id);
        }
    }

    // The workspace owns one immutable source generation. Index by original
    // site block and node, independent of the exact pass's block permutation.
    // A dense bank holds complete blocks of full and midpoint projections.
    // The smaller bank reserves every internal full row and spends the rest
    // on midpoints in order of first use. Neither a skipped subtree nor a
    // measurement-only visit implies that its midpoint has been built.
    struct SourceBank {
        static constexpr auto missing=std::numeric_limits<std::uint32_t>::max();
        struct Slot {std::uint32_t full=missing,half=missing;};
        std::vector<Slot> index;
        std::vector<unsigned char> slabs;
        std::unique_ptr<Site<States>[]> rows;
        std::size_t ready=0,next=0,half_left=0;
    };
    SourceBank source_bank;

    // A block borrows only rows published before preparation. Misses stay
    // in the ordinary buffers for this pass, as do tips and restored roots
    // without slots. Never retain this view across a barrier into a new block.
    struct SourceView {
        const typename SourceBank::Slot* slots=nullptr;
        const Site<States>* rows=nullptr;
        std::size_t ready=0;
#ifdef AIOI_TEST_SPR_PANEL_PROBE
        panel_test::Probe* probe=slots?panel_test::Probe::active:nullptr;
#endif
    };

    const Site<States>* source_full(NodeId id,const SourceView& source) const {
        if constexpr(States==20) if(source.slots && source.slots[id].full<source.ready)
            return source.rows+source.slots[id].full;
        return active_full+id*block;
    }

    const Site<States>* source_half(NodeId id,const SourceView& source) const {
        if constexpr(States==20) if(source.slots && source.slots[id].half<source.ready)
            return source.rows+source.slots[id].half;
        return active_half+id*block;
    }

    // Resolve both children once per edge, outside the site loop.
    auto source_inside(NodeId id,std::size_t begin,const SourceView& source={}) const {
        const auto& c=tree.nodes[id].children;
        const auto* left=c.empty()?nullptr:source_full(c[0],source);
        const auto* right=c.empty()?nullptr:source_full(c[1],source);
        return [=,this](std::size_t i) {
            if(!left) return tip_likelihood<States>(patterns.masks[begin+i][taxon[id]]);
            return product(left[i],right[i]);
        };
    }

    void index_subtrees() {
        subtree_begin=position;
        for(auto id:order) if(!tree.nodes[id].leaf())
            subtree_begin[id]=subtree_begin[tree.nodes[id].children.front()];
    }

    // Called only after the first transfer panel has populated its guards.
    // Check before multiplying and keep a quarter of the request in reserve.
    bool prepare_dense_source(std::size_t blocks) {
        constexpr auto limit=20ull<<30;
        if(order.size()<16383 || !blocks || blocks>limit || full.empty() ||
           full.size()>(limit/blocks-1)/2/sizeof(Site<States>)) return false;
        const auto count=blocks*2*full.size();
        const auto bytes=count*sizeof(Site<States>)+blocks;
        bool large=patterns.masks.size()>=512;
#ifdef AIOI_TEST_SPR_PANEL_PROBE
        auto* probe=panel_test::Probe::active;
        if(probe && probe->try_dense) large=true;
#endif
        if(!large) return false;
        try {
            auto available=available_workspace_bytes();
#ifdef AIOI_TEST_SPR_PANEL_PROBE
            if(probe && probe->try_dense) available=probe->dense_available;
#endif
            if(available<bytes+bytes/4) return false;
#ifdef AIOI_TEST_SPR_PANEL_PROBE
            if(probe) probe->allocate_dense(bytes);
#endif
            std::vector<unsigned char> ready(blocks,0);
            auto rows=std::make_unique_for_overwrite<Site<States>[]>(count);
            source_bank.rows=std::move(rows);
            source_bank.slabs=std::move(ready);
            return true;
        } catch(const std::bad_alloc&) {return false;}
    }

    bool prepare_source_bank(std::size_t blocks) {
        if(source_bank.rows || prepare_dense_source(blocks)) return true;
        constexpr std::size_t limit=6ull<<30;
        const auto index_bytes=position.size()*sizeof(std::size_t);
        if(index_bytes>=limit) return false;
        const auto budget=limit-index_bytes;
        using Slot=typename SourceBank::Slot;
        if(!blocks || !internal_nodes || blocks>budget/sizeof(Slot)/order.size()) return false;
        const auto entries=blocks*order.size();
        const auto capacity=(budget-entries*sizeof(Slot))/sizeof(Site<States>)/block;
        if(blocks>capacity/internal_nodes) return false;
        const auto full_slots=blocks*internal_nodes;
        const auto extra=std::min(full_slots/4,capacity-full_slots);
        const auto rows=(full_slots+extra)*block;
        if(rows>=SourceBank::missing) return false;
        try {
            std::vector<Slot> index(entries);
#ifdef AIOI_TEST_SPR_PANEL_PROBE
            if(auto* probe=panel_test::Probe::active)
                probe->allocate_source(rows*sizeof(Site<States>)+entries*sizeof(Slot)+index_bytes);
#endif
            index_subtrees();
            source_bank.rows=std::make_unique_for_overwrite<Site<States>[]>(rows);
            source_bank.index=std::move(index);
            source_bank.half_left=extra;
            return true;
        } catch(const std::bad_alloc&) {return false;}
    }

    bool needs_midpoint(NodeId id,bool full_only,std::span<const unsigned char> live) const {
        return !full_only && (half_needed.empty() || half_needed[id]) && (live.empty() || live[id]);
    }

    // The sparse walk marks both cut children and every surviving target.
    // An unmarked subtree off all those paths contributes only its full
    // root projection. Drop its entire interval on a published hit, even
    // when it was too small to qualify as a saved region. Previously
    // restored intervals contain no live edge either.
    void trim_source_walk(std::size_t bid,std::vector<NodeId>& visit,
                          std::span<const unsigned char> live) const {
        const auto* slots=source_bank.index.data()+bid*order.size();
        std::size_t kept=0,after_live=0;
        for(auto id:visit) {
            if(live[id]) after_live=position[id]+1;
            if(slots[id].full<source_bank.ready && after_live<=subtree_begin[id]) {
                while(kept && position[visit[kept-1]]>=subtree_begin[id]) {
                    --kept;
#ifdef AIOI_TEST_SPR_PANEL_PROBE
                    if(auto* probe=panel_test::Probe::active; probe && probe->fault==panel_test::Probe::source_view) {
                        const auto omitted=visit[kept];
                        probe->omitted_tips+=tree.nodes[omitted].leaf();
                        probe->mark_hit(active_full+omitted*block,block);
                        probe->mark_hit(active_half+omitted*block,block);
                    }
#endif
                }
            } else visit[kept++]=id;
        }
        visit.resize(kept);
    }

    // Only the coordinator assigns slots. Until both preparation dispatches
    // join, offsets at or above ready are write-only, even for split site
    // ranges. A failed dispatch discards unpublished storage on unwind.
    SourceView plan_source_block(std::size_t bid,std::span<const NodeId> visit,
                                 bool full_only,std::span<const unsigned char> live) {
        auto& bank=source_bank;
        auto* slots=bank.index.data()+bid*order.size();
        const SourceView source{slots,bank.rows.get(),bank.ready};
        for(auto id:visit) {
            if(id==tree.root || tree.nodes[id].leaf()) continue;
            auto& slot=slots[id];
            if(slot.full==SourceBank::missing) {
                slot.full=static_cast<std::uint32_t>(bank.next);
                bank.next+=block;
            }
            if(bank.half_left && slot.half==SourceBank::missing && needs_midpoint(id,full_only,live)) {
                slot.half=static_cast<std::uint32_t>(bank.next);
                bank.next+=block;
                --bank.half_left;
            }
#ifdef AIOI_TEST_SPR_PANEL_PROBE
            if(source.probe && source.probe->fault==panel_test::Probe::source_view) {
                if(slot.full<source.ready) source.probe->mark_hit(active_full+id*block,block);
                if(slot.half<source.ready) source.probe->mark_hit(active_half+id*block,block);
            }
#endif
        }
        return source;
    }

    void prepare_inside(std::size_t begin,std::size_t first,std::size_t last,bool full_only,
                        std::span<const NodeId> visit,std::span<const unsigned char> live,
                        const SourceView& source={}) {
#if AIOI_ARM_PROTEIN_SPR
        const bool observed_tips=arm_projection!=ArmProteinSpr::off;
#elif AIOI_GNU_X86_ORDERED_PROTEIN_SPR
        const bool observed_tips=local_reuse || (large_broad_protein && parallel_broad && avx_grafts_available() &&
            default_projection_policy() && std::ranges::equal(model.empirical_exchangeabilities,lg_exchangeabilities));
#endif
        for(auto id:visit) {
            if(id==tree.root) continue;
            const auto identity=original_identity(id);
            const bool midpoint=needs_midpoint(id,full_only,live);
#if AIOI_ARM_PROTEIN_SPR || AIOI_GNU_X86_ORDERED_PROTEIN_SPR
            if constexpr(States==20) {
                if(observed_tips && tree.nodes[id].leaf()) {
                    const auto& full_edge=full_matrix(id);
                    const auto& half_edge=midpoint?half_matrix(id):full_edge;
                    for(std::size_t i=first;i<last;++i) {
                        const auto mask=patterns.masks[begin+i][taxon[id]];
                        const auto state=static_cast<unsigned>(std::countr_zero(mask));
                        // The medium workspace also reads an unprojected
                        // sister after a cut. Keep the leaf row in its slot.
                        if(!inside.empty()) inside[id*block+i]=tip_likelihood<States>(mask);
                        auto& full_row=active_full[id*block+i];
                        auto& half_row=active_half[id*block+i];
                        if(state<States && std::has_single_bit(mask)) {
                            project_observed_protein_tip(full_edge,state,full_row);
                            if(midpoint) project_observed_protein_tip(half_edge,state,half_row);
#if AIOI_ARM_PROTEIN_SPR
                            if(arm_projection==ArmProteinSpr::audit) {
                                const auto row=tip_likelihood<States>(mask);
                                audit_arm_projection(full_row,graft_project(full_edge,row,identity));
                                if(midpoint) audit_arm_projection(half_row,graft_project(half_edge,row,identity));
                            }
#endif
                        } else {
                            const auto row=tip_likelihood<States>(mask);
                            full_row=graft_project(full_edge,row,identity);
                            if(midpoint) half_row=graft_project(half_edge,row,identity);
                        }
                    }
                    continue;
                }
            }
#endif
            if constexpr(States==20) if(source.slots && !tree.nodes[id].leaf()) {
                const auto slot=source.slots[id];
                const bool hit=slot.full<source.ready;
                const bool half_hit=midpoint && slot.half<source.ready;
                if(!hit || (midpoint && !half_hit)) {
                    const auto inside_at=source_inside(id,begin,source);
                    auto* above=active_full+id*block;
                    auto* middle=active_half+id*block;
                    for(auto i=first;i<last;++i) {
                        const auto row=inside_at(i);
                        if(!hit) above[i]=graft_project(full_matrix(id),row,identity);
                        if(midpoint && !half_hit) middle[i]=graft_project(half_matrix(id),row,identity);
                    }
                    if(!hit) std::copy_n(above+first,last-first,source_bank.rows.get()+slot.full+first);
                    if(midpoint && !half_hit && slot.half!=SourceBank::missing)
                        std::copy_n(middle+first,last-first,source_bank.rows.get()+slot.half+first);
                }
#ifdef AIOI_TEST_SPR_PANEL_PROBE
                if(source.probe) source.probe->source_row(first,last,hit,midpoint,half_hit,
                                                         active_full+id*block,active_half+id*block);
#endif
                continue;
            }
            const auto inside_at=source_inside(id,begin);
            for(std::size_t i=first;i<last;++i) {
                const auto row=inside_at(i);
                if(!large_local && !large_broad_protein && !cached_sites) inside[id*block+i]=row;
                active_full[id*block+i]=graft_project(full_matrix(id),row,identity);
                if(midpoint)
                    active_half[id*block+i]=graft_project(half_matrix(id),row,identity);
            }
        }
        if(!radius && visit.back()==tree.root) for(auto& worker:workers)
            set_outside_root(worker.outside.data(),outside_offset[tree.root],first,last);
    }

    void set_outside_root(Site<States>* rows,std::size_t offset,std::size_t first,std::size_t last) {
        for(std::size_t i=first;i<last;++i) {
            auto& root=rows[offset+i];
            for(auto& category:root.values) std::fill_n(category,States,1.);
            root.exponent=0;
        }
    }

    void prepare_original_outside(std::size_t first,std::size_t last,Site<States>* output) {
        set_outside_root(output,outside_offset[tree.root],first,last);
        for(auto it=order.rbegin();it!=order.rend();++it) {
            const auto parent=*it;
            const auto& c=tree.nodes[parent].children;
            for(std::size_t side=0;side<c.size();++side) {
                const auto child=c[side];
                if(tree.nodes[child].leaf()||(!outside_needed.empty()&&!outside_needed[child])) continue;
                const auto identity=original_identity(child);
                for(std::size_t i=first;i<last;++i) {
                    const auto row=product(output[outside_offset[parent]+i],active_full[c[1-side]*block+i]);
                    output[outside_offset[child]+i]=graft_project(full_matrix(child),row,identity);
                    if(local_reuse && opposite_row[child]!=Scratch::original_slot)
                        opposite_half[opposite_row[child]+i]=graft_project(half_matrix(child),row,identity);
                }
            }
        }
    }
    Cut prepare_cut(NodeId node) const {
        const auto parent=*tree.nodes[node].parent;
        const auto& pair=tree.nodes[parent].children;
        const auto sibling=pair[pair[0]==node?1:0];
        const auto length=tree.nodes[sibling].length.value_or(.1)+tree.nodes[parent].length.value_or(.1);
        Cut cut{node,tree.root,edge_matrices<States>(model,length),
                std::vector<double>(radius?0:tree.nodes.size()),{},identity_projection&&zero_length_bits(length)};
        if(!radius) return cut;
        cut.anchor=*tree.nodes[parent].parent;
        for(std::size_t i=0;i<radius&&cut.anchor!=tree.root;++i)
            cut.anchor=*tree.nodes[cut.anchor].parent;
        // Mark the source distances used by the ordinary bounded SPR iterator.
        const auto no_distance=tree.nodes.size();
        std::vector<std::size_t> distance(tree.nodes.size(),no_distance);
        std::vector<NodeId> queue{parent};
        distance[parent]=0;
        for(std::size_t head=0;head<queue.size();++head) {
            const auto id=queue[head];
            if(distance[id]>=radius) continue;
            auto visit=[&](NodeId neighbor) {
                if(distance[neighbor]==no_distance) {distance[neighbor]=distance[id]+1;queue.push_back(neighbor);}
            };
            for(auto child:tree.nodes[id].children) visit(child);
            if(tree.nodes[id].parent) visit(*tree.nodes[id].parent);
        }
        queue.assign(1,cut.anchor);
        for(std::size_t head=0;head<queue.size();++head) {
            const auto id=queue[head];
            const auto& kids=tree.nodes[id].children;
            const std::array<NodeId,2> c{kids[0]==parent?sibling:kids[0],kids[1]==parent?sibling:kids[1]};
            for(std::size_t side=0;side<2;++side) if(distance[c[side]]<=radius) {
                // Queue positions index the worker's outside rows. A leaf
                // never needs its own row since it cannot propagate a message.
                // At the outward radius boundary no descendant can read
                // this row. The inward edge just below the anchor continues.
                const bool terminal=local_reuse && distance[c[side]]==radius && distance[id]<radius;
                cut.neighborhood.push_back({c[side],c[1-side],head*block,
                                            terminal?Scratch::original_slot:queue.size()*block});
                if(!terminal && !tree.nodes[c[side]].leaf()) queue.push_back(c[side]);
            }
        }
        cut.scores.resize(cut.neighborhood.size());
        return cut;
    }

    struct MatrixSlack { double reversal,split; };
    std::vector<std::optional<MatrixSlack>> matrix_slack;
    double site_mass=0.;

    // On zero-edge or high-rate scans a finite root score cannot certify a
    // finite midpoint. A rate class can vanish when the path is reversed.
    // Work in unscaled powers of two. For every path down to a possible
    // target, bound the product of the off-path sibling peaks and the
    // target inside peak. Off-path rows are identical in both evaluations.
    struct PathScale {
        // See clade-zero-20261224.md for the rescaling and split margins.
        static constexpr int max_loss_bits=190;
        int peak=0,path=0;
        // For frexp power e the stored stem peak is at least 2^(e-1).
        // Each bit above 2^-255 halves the worst final join loss in peak
        // units. Cap at 128 so earlier two-factor path products still fit
        // the same allowance (10^154 * 2^128 < 10^207).
        int guarded_peak(int exponent) const {
            const int power=peak-exponent;
            return peak-std::clamp(255+power-1,0,128);
        }
        static bool safe(double site,int residual,int stem) {
            return site>std::numbers::ln2*(residual+stem-max_loss_bits);
        }
        static int join(PathScale left,PathScale right) {
            return std::max(left.path+right.peak,right.path+left.peak);
        }
        static PathScale project(const Site<States>& row,int inside) {
            double peak=0.;
            for(const auto& category:row.values)
                for(double x:category) peak=std::max(peak,x);
            int power=0;
            std::frexp(peak,&power);
            power+=row.exponent;
            return {power,std::max(power,inside)};
        }
    };
    panel_storage::vector<PathScale> scales;
    std::vector<unsigned char> protected_edges;
    // The source subtree peak and the worst path inside it depend only
    // on this immutable generation. Fused edges still need a fresh walk.
    std::unique_ptr<PathScale[]> source_scales;
    bool scales_ready=false;
    bool safe_projection(const EdgeMatrices<States>& pair,unsigned identities=0) const {
        // Retain the original one-sided test on isolated-zero scans.
        const double minimum_sum=has_zero_edge?0.:.999999;
        for(const auto* matrix:{&pair.full,&pair.half}) for(unsigned k=0;k<4;++k) {
            const auto& m=(*matrix)[k];
            if(identities & (1u<<k)) {
                for(unsigned i=0;i<States;++i) for(unsigned j=0;j<States;++j)
                    if(m[j*States+i]!=(i==j?1.:0.)) return false;
                continue;
            }
            for(unsigned i=0;i<States;++i) {
                double sum=0.;
                for(unsigned j=0;j<States;++j) {
                    const double x=m[j*States+i];
                    if(!(x>=(i==j?1.e-5:1.e-12))) return false;
                    sum+=x;
                }
                if(!(sum>=minimum_sum && sum<=1.000001)) return false;
            }
        }
        return true;
    }
    bool enable_medium_screen() override {
        if(patterns.taxa.size()<400 || patterns.taxa.size()>=1000 || !prepare_path_guard()) return false;
        medium_screen=true;
        return true;
    }
    bool enable_transfer_lg_screen(bool incumbent_only) override {
        const auto n=patterns.masks.size();
        if(!large_broad_protein || !parallel_broad || activity || lg_certificates || saved || cached_sites ||
           order.size()!=tree.nodes.size() ||
           patterns.taxa.size()<8192 || patterns.taxa.size()>10000 || n<128 || n>8192 ||
           n>(128ull<<20)/padded_nodes(order.size())) return false;
        unsigned identities=0;
        for(unsigned k=0;k<4;++k) if(model.rates[k]==0.) identities|=1u<<k;
        if(!prepare_path_guard(identities)) return false;
        if(incumbent_only && has_zero_edge &&
           std::ranges::all_of(model.rates,[](double r){return r>0. && std::isfinite(r);})) {
            // Record one tip reachable *below* each node by zero edges
            // and the top of its entire component. Publish both together.
            try {
                panel_storage::vector<Component> index(order.size());
                std::size_t visited=0;
                for(auto id:order) {
                    if(visited++%256==0 && CpuBudget::expired()) return false;
                    auto& tip=index[id].tip;
                    tip=tree.nodes[id].leaf()?id:tree.root; // root is never a tip
                    for(auto c:tree.nodes[id].children)
                        if(tree.nodes[c].length==0. && index[c].tip!=tree.root) tip=index[c].tip;
                }
                for(auto it=order.rbegin();it!=order.rend();++it) {
                    const auto id=*it;
                    if(visited++%256==0 && CpuBudget::expired()) return false;
                    index[id].top=id==tree.root || tree.nodes[id].length!=0. ?
                        id:index[*tree.nodes[id].parent].top;
                }
                if(CpuBudget::expired()) return false;
                components=std::move(index);
            } catch(const std::bad_alloc&) {} // Keep ordinary identity scoring.
        }
        // Guard identities per placement. The clade endpoint mask would
        // keep entire cuts open on trees with many adjacent zero edges.
        zero_classes=identities;
        transfer_lg=lg_certificates=true;
        return true;
    }
    bool prepare_path_guard(unsigned identities=0) {
        if(radius || (requested_workers!=8 && !(wide_panel && large_broad_protein)) ||
           !model.free_rate || MemoryBudget::current() || CpuBudget::cpu_limited() ||
           std::fegetround()!=FE_TONEAREST ||
           (States==20 && !std::ranges::equal(model.empirical_exchangeabilities,lg_exchangeabilities)))
            return false;
        volatile double tiny=std::numeric_limits<double>::denorm_min();
        const auto probability=[](double x){return x>=1.e-5 && x<=1.;};
        if(!(tiny+tiny>tiny) || !std::ranges::all_of(model.weights,probability) ||
           !std::ranges::all_of(model.frequencies,probability)) return false;
        for(auto id:order) {
            if(id%256==0 && CpuBudget::expired()) return false;
            if(id!=tree.root && tree.nodes[id].length!=0. && !safe_projection(edge[id],identities)) return false;
        }
        try {scales.resize(full.size());}
        catch(const std::bad_alloc&) {return false;}
        return true;
    }
    bool enable_high_rate_guard(const Tree& source,const Substitution& substitution) override {
        if(States!=4 || radius || has_zero_edge || &source!=&tree || &substitution!=&model) return false;
        // Normalized R4 and positive weights also bound effective distances
        // on the as-yet unconstructed fused edges. Never repair a mixture.
        const auto unit=[](double x){return std::abs(x-1.)<=1.e-10;};
        if(!unit(std::accumulate(model.frequencies.begin(),model.frequencies.end(),0.)) ||
           !unit(std::accumulate(model.weights.begin(),model.weights.end(),0.)) ||
           !unit(std::inner_product(model.weights.begin(),model.weights.end(),model.rates.begin(),0.)))
            return false;
        for(NodeId id=0;id<edge.size();++id) {
            if(id%256==0 && CpuBudget::expired()) return false;
            if(id!=tree.root && !safe_projection(edge[id])) return false;
        }
        // Every site must pass the path-scale test before even the
        // first block can prune, including when using target penalties.
        scales.resize(tree.nodes.size()*block);
        return true;
    }
    // The independent lossless ranker can restore the same nested
    // source subtrees as the clade scan, including their path scales.
    std::optional<bool> unambiguous_lg;
    bool stream_lg=false;
    // Sparse panels can restore nested regions and stop accumulating
    // conditional penalties once a target is ruled out.
    bool sparse_lg() const {
        return large_broad_protein && lg_certificates && (activity || transfer_lg || stream_lg);
    }

    // Save subtree roots on the first complete measuring pass.
    // Rows and scale bounds belong to this immutable source generation.
    struct Region {std::size_t first,last;};
    std::vector<Region> regions;
    // The dense worker partition must remain disjoint. A sparse walk can
    // also restore a larger enclosing subtree if none of its edges is live.
    std::vector<Region> nested_regions;
    const auto& saved_regions() const {
        return nested_regions.empty()?regions:nested_regions;
    }
    std::unique_ptr<Site<States>[]> saved;
    std::unique_ptr<PathScale[]> saved_scale;
    bool saved_ready=false;

    void prepare_regions() {
        const auto n=patterns.masks.size();
        if(!n) return;
        const auto cap=((local_reuse?64ull:256ull)<<20)/(sizeof(Site<States>)+sizeof(PathScale))/n;
        std::vector<std::size_t> size(order.size(),1);
        for(auto id:order) if(id!=tree.root) size[*tree.nodes[id].parent]+=size[id];
        const auto collect=[&](auto& bank,std::size_t low,std::size_t high) {
            for(auto end=order.size();end && bank.size()<cap;) {
                const auto length=size[order[end-1]];
                if(length>=low && length<=high) {
                    bank.push_back({end-length,end});
                    end-=length;
                } else --end;
            }
        };
        // Allow up to 40 tips per dense region on sparse LG scans to
        // leave room for coarser roots under the same 256 MiB cap.
        if(local_reuse) collect(regions,63,255);
        else collect(regions,15,sparse_lg()?79:63);
        std::reverse(regions.begin(),regions.end());
        if(regions.empty()) return;
        std::vector<Region> nested;
        if(sparse_lg() && regions.size()<cap) {
            nested=regions;
            collect(nested,80,511);
            collect(nested,512,4095);
            // Postorder intervals are disjoint or nested. Visit an outer
            // interval before any inner interval sharing its left endpoint.
            std::sort(nested.begin(),nested.end(),[](Region a,Region b) {
                return a.first==b.first?a.last>b.last:a.first<b.first;
            });
        }
        const auto rows=(nested.empty()?regions:nested).size()*n;
        if(!scales.empty() && !source_scales) saved_scale=std::make_unique<PathScale[]>(rows);
        saved=std::make_unique_for_overwrite<Site<States>[]>(rows);
        nested_regions=std::move(nested);
    }

    void prepare_scales(std::size_t first,std::size_t last,std::span<const NodeId> visit,PathScale* dest,
                        const SourceView& source) {
        for(auto id:visit) if(id!=tree.root) {
            const auto& c=tree.nodes[id].children;
            const auto* above=source_full(id,source);
            for(auto i=first;i<last;++i) {
                const int path=c.empty()?0:PathScale::join(dest[c[0]*block+i],dest[c[1]*block+i]);
                dest[id*block+i]=PathScale::project(above[i],path);
            }
        }
    }
    // For the stored matrices, bound the cost of reversing each path edge
    // and replacing the last edge by a join at its midpoint. Nonnegative
    // sums preserve a componentwise bound, including the mixture sum.
    MatrixSlack edge_slack(const EdgeMatrices<States>& pair) const {
        double rev=1.,mid=1.;
        const auto& pi=model.frequencies;
        for(unsigned k=0;k<4;++k) {
            const auto& p=pair.full[k];
            const auto& h=pair.half[k];
            for(unsigned i=0;i<States;++i) for(unsigned j=i;j<States;++j) {
                const double forward=pi[i]*p[j*States+i],reverse=pi[j]*p[i*States+j];
                const double low=std::min(forward,reverse);
                // A rounded zero is not a certificate for a short branch.
                if(!(low>1.e-200)) {
                    if(forward==0. && reverse==0. && model.rates[k]==0.) continue;
                    if(forward==0. && reverse==0. && i!=j) {
                        bool overlap=false;
                        for(unsigned t=0;t<States;++t)
                            overlap|=h[i*States+t]>0. && h[j*States+t]>0.;
                        if(!overlap) continue;
                    }
                    return {INFINITY,INFINITY};
                }
                rev=std::max(rev,std::max(forward,reverse)/low);
                double split=0;
                for(unsigned t=0;t<States;++t)
                    split+=pi[t]*h[i*States+t]*h[j*States+t];
                mid=std::max(mid,split/low);
            }
        }
        // Pad the rounded matrix dot products, including conversion to log.
        constexpr double pad=256*States*std::numeric_limits<double>::epsilon();
        return {std::log(rev)+pad,std::log(mid)+pad};
    }
    bool conflicting_tips(NodeId u,NodeId v) const {
        // Only the descendants of u move. Distinct components ensure the
        // target witness stays behind. Suppression preserves zero paths
        // among remaining tips. Never split the fused sibling here.
        if(components[u].top==components[v].top) return false;
        const auto x=components[u].tip,y=components[components[v].top].tip;
        if(x==tree.root || y==tree.root) return false;
        // Identities force one state in every class. A missed or ambiguous
        // conflict in this bounded prefix leaves the placement open.
        for(std::size_t i=0;i<std::min<std::size_t>(64,patterns.masks.size());++i)
            if(patterns.weights[i]>0. && !(patterns.masks[i][taxon[x]]&patterns.masks[i][taxon[y]]))
                return true;
        return false;
    }
    bool protect_floors(Cut& cut) {
        if(matrix_slack.empty()) {
            matrix_slack.resize(tree.nodes.size());
            site_mass=std::accumulate(patterns.weights.begin(),patterns.weights.end(),0.);
        }
        const auto p=*tree.nodes[cut.node].parent;
        const bool positive_stem=tree.nodes[cut.node].length!=0.;
        const auto& pair=tree.nodes[p].children;
        const auto sibling=pair[pair[0]==cut.node];
        const bool guarded=medium_screen || transfer_lg;
        const bool identity=guarded && tree.nodes[p].length==0. && tree.nodes[sibling].length==0.;
        const bool safe=scales.empty() || ((protected_edges.empty() || !protected_edges[cut.node]) &&
            (identity || ((positive_stem || guarded) && safe_projection(cut.sibling_edge,zero_classes))));
        std::vector<double> path(tree.nodes.size());
        // The traversal is parent-first. The suppressed parent contributes
        // a new sibling edge, which must not use its original matrix.
        const double sum_pad=512.*std::numeric_limits<double>::epsilon()*
            static_cast<double>(States*tree.nodes.size()+patterns.masks.size());
        const bool check_identities=!components.empty() && !positive_stem &&
            !MemoryBudget::current() && !CpuBudget::cpu_limited();
        std::size_t visited=0;
        for(const auto& step:cut.neighborhood) {
            if(check_identities && visited++%256==0 && CpuBudget::expired()) return false;
            const auto id=step.node;
            const auto parent=*tree.nodes[id].parent;
            const bool fused=parent==p;
            if(!fused && !matrix_slack[id]) matrix_slack[id]=edge_slack(edge[id]);
            const auto error=fused?edge_slack(cut.sibling_edge):*matrix_slack[id];
            const double above=path[fused?*tree.nodes[p].parent:parent];
            path[id]=above+error.reversal;
            auto& floor=cut.minimum[id];
            // A positive stem supplies every state, even on an identity
            // target. For a zero stem and positive target, the midpoint
            // can take the peak stem state via two entries >= 1e-12 and
            // a frequency >= 1e-5.
            bool supported=tree.nodes[id].length!=0. || (guarded && positive_stem);
            if(!scales.empty() && std::isfinite(floor)) {
                const bool guarded_path=safe && (protected_edges.empty() || !protected_edges[id]) &&
                    above+error.split<.5;
                if(!supported && guarded_path && !fused && check_identities) {
                    if(components[cut.node].tip==tree.root) {
                        // Tentative until every site proves stem support.
                        cut.check_stem=true;
                        supported=true;
                    } else if(conflicting_tips(cut.node,id)) {
                        try {cut.conflicts.push_back(id);}
                        catch(const std::bad_alloc&) {} // Score this placement.
                    } else if(tree.nodes[cut.node].leaf() && !tree.nodes[id].leaf()) {
                        // After suppression these four positive projections
                        // (unit outside at the root) retain any tip state.
                        // A fusion can only lengthen a positive neighbor.
                        // The tip's unit peak reduces the join error. The
                        // ordinary 190-bit scale test still applies.
                        const auto& c=tree.nodes[id].children;
                        supported=tree.nodes[c[0]].length!=0. && tree.nodes[c[1]].length!=0. &&
                                  tree.nodes[step.other].length!=0. &&
                                  (parent==tree.root || tree.nodes[parent].length!=0.);
                    }
                }
                if(!guarded_path || !supported) floor=-INFINITY;
            }
            if(std::isfinite(floor)) floor-=site_mass*(above+error.split+sum_pad);
        }
        return true;
    }

    Cut prepare_selected_cut(std::span<const SprMove> moves,bool localize) const {
        auto cut=prepare_cut(moves.front().pruned);
        const auto parent=*tree.nodes[cut.node].parent;
        const auto grandparent=*tree.nodes[parent].parent;
        // Anchor below the root only if the entire outside context
        // above it survives suppression of the cut's parent unchanged.
        if(localize) {
            auto first=order.size(),last=std::size_t{0};
            for(const auto move:moves) {
                first=std::min(first,position[move.target]);
                last=std::max(last,position[move.target]);
            }
            cut.anchor=grandparent;
            while(cut.anchor!=tree.root &&
                  (subtree_begin[cut.anchor]>first || position[cut.anchor]<=last))
                cut.anchor=*tree.nodes[cut.anchor].parent;
        }
        select_edges(cut,moves);
        return cut;
    }
    void select_edges(Cut& cut,std::span<const SprMove> moves) const {
        const auto parent=*tree.nodes[cut.node].parent;
        const auto grandparent=*tree.nodes[parent].parent;
        const auto& pair=tree.nodes[parent].children;
        const auto sibling=pair[pair.front()==cut.node];
        std::vector<bool> needed(tree.nodes.size());
        for(const auto move:moves) {
            auto node=move.target;
            while(node!=cut.anchor && !needed[node]) {
                needed[node]=true;
                node=*tree.nodes[node].parent;
                if(node==parent) node=grandparent;
            }
        }
        std::vector<NodeId> pending{cut.anchor};
        while(!pending.empty()) {
            const auto node=pending.back();pending.pop_back();
            const auto& kids=tree.nodes[node].children;
            const std::array<NodeId,2> c{kids[0]==parent?sibling:kids[0],kids[1]==parent?sibling:kids[1]};
            for(unsigned side=0;side<2;++side) {
                const auto child=c[side];
                if(!needed[child]) continue;
                cut.neighborhood.push_back({child,c[1-side],outside_offset[node],outside_offset[child]});
                if(!tree.nodes[child].leaf()) pending.push_back(child);
            }
        }
    }

    // Carry the conditional probability of a likely midpoint state
    // through the two unchanged sister clades. Minimize over every
    // rate and outside state, so no outside message is assumed.
    static constexpr unsigned chain_depth=2;
    struct Link {NodeId parent,sister;};
    using Chain=std::array<Link,chain_depth>;
    unsigned char target_code(const Matrix<States>& edge_half,const Site<States>& midpoint,
                              const Chain& chain,std::size_t site,unsigned focus=4) const {
        const auto* a=midpoint.values[focus%4];
        const auto state=static_cast<unsigned>(std::max_element(a,a+States)-a);
        double c=1.;
        for(unsigned k=0;k<4;++k) {
            if(focus<4 && k!=focus) continue;
            const auto* v=midpoint.values[k];
            if(!(v[state]>1.e-240)) return 0;
            std::array<double,States> p{},nums{},dens{};
            for(unsigned j=0;j<States;++j) p[j]=model.frequencies[j]*v[j];
            const auto& sister=active_full[chain[0].sister*block+site];
            // Rows indexed by child state span all parent states.
            for(unsigned t=0;t<States;++t) {
                const auto* m=edge_half[k].data()+t*States;
                nums[t]=sister.values[k][t]*p[state]*m[state];
                dens[t]=sister.values[k][t]*std::inner_product(m,m+States,p.begin(),0.);
            }
            for(unsigned level=1;level<chain_depth;++level) {
                const auto& side=active_full[chain[level].sister*block+site];
                const auto& transition=full_matrix(chain[level-1].parent);
                std::array<double,States> x{},y{};
                for(unsigned i=0;i<States;++i) {
                    const auto* m=transition[k].data()+i*States;
                    x[i]=std::inner_product(m,m+States,nums.begin(),0.)*side.values[k][i];
                    y[i]=std::inner_product(m,m+States,dens.begin(),0.)*side.values[k][i];
                }
                nums=x;
                dens=y;
            }
            const auto& stem=full_matrix(chain.back().parent);
            for(unsigned i=0;i<States;++i) {
                const auto* m=stem[k].data()+i*States;
                const double num=std::inner_product(m,m+States,nums.begin(),0.);
                if(!(num>1.e-245) || !std::isfinite(num)) return 0;
                const double den=std::inner_product(m,m+States,dens.begin(),0.);
                if(!(den>1.e-245) || !std::isfinite(den)) return 0;
                c=std::min(c,num/den);
                if(c<levels[0]) return 0;
            }
        }
        unsigned level=0;
        while(level<std::size(levels) && levels[level]+1.e-7<c) ++level;
        return level?static_cast<unsigned char>(1+state+States*(level-1)):0;
    }
    // The bound assigns the stem peak to every midpoint state.
    // A known minimum mass on a weaker state reduces that ceiling.
    // Round the reduction down, including the saturation at 65535.
    void make_penalty(Penalty& p,std::size_t index,const Site<States>& left,
                      const Site<States>& right,const Site<States>& stem,const Site<States>& peak,
                      unsigned focus=4) const {
        std::array<double,4> weight{};
        double total=0.;
        for(unsigned k=0;k<4;++k) {
            if(zero_classes & (1u<<k)) {
                // Exact constant mass dilutes a loss in the variable part.
                // Leave its own penalty weight zero.
                double fixed=0.;
                for(unsigned j=0;j<States;++j)
                    fixed+=model.frequencies[j]*left.values[k][j]*right.values[k][j]*stem.values[k][j];
                total+=model.weights[k]*fixed;
                continue;
            }
            for(unsigned j=0;j<States;++j)
                weight[k]+=model.frequencies[j]*left.values[k][j]*right.values[k][j];
            weight[k]*=model.weights[k];
            total+=weight[k]*peak.values[k][0];
        }
        if(!(total>1.e-250) || !std::isfinite(total)) return;
        for(unsigned j=0;j<States;++j) {
            double loss=0.;
            for(unsigned k=0;k<4;++k) if(focus==4 || k==focus)
                loss+=weight[k]*(peak.values[k][0]-stem.values[k][j]);
            const double fraction=loss/total;
            if(!(fraction>0. && fraction<=1.)) continue;
            for(unsigned h=0;h<std::size(levels);++h) {
                const double reduced=1.-levels[h]*fraction;
                const double amount=-patterns.weights[index]*std::log(reduced);
                if(amount>1.e-8) {
                    constexpr double limit=std::numeric_limits<PenaltyValue>::max();
                    p[1+j+h*States]=static_cast<PenaltyValue>(std::min(limit,(amount-1.e-8)*penalty_scale));
                }
            }
        }
    }
    // Guarded DNA panels and streaming LG tables use one rate per
    // pattern. Every other rate retains its unrestricted peak. The source
    // root selects a rate for tightness only. Each cut recomputes all
    // four residual weights before applying a reduction.
    std::vector<unsigned> focus_rate;
    std::vector<unsigned char> single_hint,group_hint;
    double interval_slack=0.;
    bool intervals_ready=false;

    void prepare_scale_cache() {
        const auto slabs=(patterns.masks.size()+block-1)/block;
        if(!source_scales && slabs<=(256ull<<20)/sizeof(PathScale)/full.size()) {
            try {source_scales=panel_storage::make_unique_for_overwrite<PathScale[]>(slabs*full.size());}
            catch(const std::bad_alloc&) {} // Keep the ordinary block buffer.
        }
    }

    void prepare_intervals() {
        if(intervals_ready) return;
        const auto n=patterns.masks.size();
        focus_rate.resize(n);
        prepare_scale_cache();
        single_hint.resize(order.size()*n);
        group_hint.resize(order.size()*n);
        subtree_begin=position;
        double reversal=0.,split=0.;
        for(auto v:order) {
            const auto& c=tree.nodes[v].children;
            if(!c.empty()) subtree_begin[v]=subtree_begin[c.front()];
            if(v==tree.root) continue;
            const auto slack=edge_slack(edge[v]);
            reversal+=slack.reversal;
            split=std::max(split,slack.split);
        }
        // A path uses a subset of these nonnegative reversal allowances.
        // Add the changed edge separately and leave room for summation.
        interval_slack=reversal+split+1.e-10;
        site_mass=std::accumulate(patterns.weights.begin(),patterns.weights.end(),0.);
    }

    void choose_rate(std::size_t begin,std::size_t first,std::size_t last) {
        const auto inside_at=source_inside(tree.root,begin);
        for(auto i=first;i<last;++i) {
            const auto root=inside_at(i);
            double best=0.;
            for(unsigned k=0;k<4;++k) {
                if(zero_classes & (1u<<k)) continue;
                const double weight=model.weights[k]*std::inner_product(model.frequencies.begin(),
                    model.frequencies.end(),root.values[k],0.);
                if(weight>best) {best=weight;focus_rate[begin+i]=k;}
            }
        }
    }
    void interval_codes(std::size_t begin,std::size_t first,std::size_t last) {
        const auto n=patterns.masks.size();
        choose_rate(begin,first,last);
        for(auto v:order) {
            if(v==tree.root) continue;
            Chain chain{};
            auto top=v;
            for(auto& link:chain) {
                const auto parent=*tree.nodes[top].parent;
                if(parent==tree.root) {top=parent;break;}
                const auto& pair=tree.nodes[parent].children;
                link={parent,pair[pair.front()==top]};
                top=parent;
            }
            if(top==tree.root) continue;
            const auto& kids=tree.nodes[v].children;
            for(auto i=first;i<last;++i) {
                const auto j=begin+i;
                auto code=target_code(half_matrix(v),active_half[v*block+i],chain,i,focus_rate[j]);
                single_hint[v*n+j]=code;
                // The same state must be certified throughout the subtree.
                // The minimum level then applies to every target in it.
                for(auto kid:kids) {
                    const auto child=group_hint[kid*n+j];
                    code=(child%States==code%States)?std::min(code,child):0;
                }
                group_hint[v*n+j]=code;
            }
        }
    }

    void open_intervals(Cut& cut,const Scratch& scratch) const {
        const auto n=patterns.masks.size();
        const auto p=*tree.nodes[cut.node].parent;
        const auto extra=edge_slack(cut.sibling_edge);
        const double error=interval_slack+extra.reversal+extra.split;
        const double pad=512.*std::numeric_limits<double>::epsilon()*
            static_cast<double>(States*tree.nodes.size()+n);
        const auto ceiling=std::accumulate(cut.upper.begin(),cut.upper.end(),0.);
        // An uncertain scale at any site makes the ceiling nonfinite.
        // Test this before removing even the first interval of this cut.
        const bool safe=error<.5 && safe_projection(cut.sibling_edge) && std::isfinite(ceiling);
        cut.minimum.assign(order.size(),INFINITY);
        std::vector<SprMove> live;
        for(const auto& run:cut.runs) {
            const double floor=safe?run.floor-site_mass*(error+pad):-INFINITY;
            const double margin=1.e-4+1.e-9*(std::abs(ceiling)+std::abs(floor));
            for(auto end=run.last;end>run.first;) {
                const auto v=order[end-1];
                const auto first=subtree_begin[v];
                const auto loses=[&](const auto& hints) {
                    // The two sisters and the path through the grandparent
                    // must be unchanged for every target, including the stem.
                    auto top=v;
                    for(unsigned i=0;i<chain_depth;++i) {
                        top=*tree.nodes[top].parent;
                        if(top==tree.root || top==p || scratch.changed_slot[top]!=Scratch::original_slot)
                            return false;
                    }
                    const auto* codes_at=hints.data()+v*n;
                    std::uint32_t loss=0;
                    // All reductions are nonnegative and rounded down.
                    // Even 8192 saturated 16-bit entries fit the accumulator.
                    for(std::size_t j=0;j<n;) {
                        const auto stop=std::min(j+128,n);
                        for(;j<stop;++j) loss+=cut.penalties[j][codes_at[j]];
                        if(ceiling-static_cast<double>(loss)/penalty_scale+margin<floor) return true;
                    }
                    return false;
                };
                if(std::isfinite(floor)) {
                    if(first>=run.first && end-first>=3 && loses(group_hint)) {
                        cut.early+=end-first;
                        cut.grouped+=end-first;
                        cut.largest=std::max(cut.largest,end-first);
                        end=first;
                        continue;
                    }
                    if(loses(single_hint)) {++cut.early;--end;continue;}
                }
                cut.minimum[v]=floor;
                live.push_back({cut.node,v});
                --end;
            }
        }
        select_edges(cut,live);
    }

    static std::size_t padded_nodes(std::size_t n) {
        return (n+target_width-1)/target_width*target_width;
    }
    std::size_t hint_position(std::size_t node,std::size_t pattern) const {
        return ((node/target_width)*patterns.weights.size()+pattern)*target_width+node%target_width;
    }
#if AIOI_ARM_PROTEIN_SPR
    void dense_penalties(Cut& cut) const {
        // Code zero maps to 255 after subtracting one. Out-of-range
        // table lanes return zero, including in both continuation tables.
        static_assert((States==4 && codes==33) || (States==20 && codes==161));
        constexpr std::size_t group=192;
        static_assert(group*255<=std::numeric_limits<std::uint16_t>::max());
        const auto n=patterns.masks.size();
        cut.remaining_penalty.resize(padded_nodes(tree.nodes.size()));
        for(std::size_t first=0;first<tree.nodes.size();first+=target_width) {
            auto* sums=cut.remaining_penalty.data()+first;
            const auto* hint=target_hint.data()+first*n;
            for(std::size_t i=0;i<n;) {
                const auto end=std::min(i+group,n);
                auto lower=vdupq_n_u16(0),upper=vdupq_n_u16(0);
                for(;i<end;++i) {
                    const auto* cost=cut.penalties[i].data()+1;
                    const auto id=vsubq_u8(vld1q_u8(hint+i*target_width),vdupq_n_u8(1));
                    uint8x16_t v;
                    if constexpr(States==4) v=vqtbl2q_u8(vld1q_u8_x2(cost),id);
                    else {
                        const auto a=vqtbl4q_u8(vld1q_u8_x4(cost),id);
                        const auto b=vqtbl4q_u8(vld1q_u8_x4(cost+64),vsubq_u8(id,vdupq_n_u8(64)));
                        const auto c=vqtbl2q_u8(vld1q_u8_x2(cost+128),vsubq_u8(id,vdupq_n_u8(128)));
                        v=vorrq_u8(vorrq_u8(a,b),c);
                    }
                    lower=vaddw_u8(lower,vget_low_u8(v));
                    upper=vaddw_high_u8(upper,v);
                }
                vst1q_u32(sums,vaddw_u16(vld1q_u32(sums),vget_low_u16(lower)));
                vst1q_u32(sums+4,vaddw_high_u16(vld1q_u32(sums+4),lower));
                vst1q_u32(sums+8,vaddw_u16(vld1q_u32(sums+8),vget_low_u16(upper)));
                vst1q_u32(sums+12,vaddw_high_u16(vld1q_u32(sums+12),upper));
            }
        }
    }
#endif
    void prune_targets(Cut& cut,const Scratch& scratch) const {
        const auto bound=std::accumulate(cut.upper.begin(),cut.upper.end(),0.);
        if(!std::isfinite(bound)) return;
#if AIOI_ARM_PROTEIN_SPR
        dense_penalties(cut);
#else
        const auto n=patterns.masks.size();
        cut.remaining_penalty.resize(tree.nodes.size());
#endif
        for(const auto& step:cut.neighborhood) {
            const auto id=step.node;
            auto& threshold=cut.minimum[id];
            auto& penalty=cut.remaining_penalty[id];
            const auto top=context_root[id];
            if(!std::isfinite(threshold) || scratch.changed_slot[id]!=Scratch::original_slot ||
               top==tree.root || top==*tree.nodes[cut.node].parent ||
               scratch.changed_slot[top]!=Scratch::original_slot) {
                penalty=0;
                continue;
            }
            const double pad=1.e-4+1.e-9*(std::abs(bound)+std::abs(threshold));
#if !AIOI_ARM_PROTEIN_SPR
            const auto* hint=target_hint.data()+id*n;
            const auto loses=[&] {return bound-static_cast<double>(penalty)/penalty_scale+pad<threshold;};
            std::size_t i=0;
            if(States==4 || sparse_lg()) {
                // Each contribution is nonnegative. A partial sum can
                // rule out a distant target before visiting every site.
                constexpr std::size_t batch=64;
                while(i+batch<=n && !loses()) {
                    std::uint32_t amount=0;
                    for(std::size_t j=0;j<batch;++j) amount+=cut.penalties[i+j][hint[i+j]];
                    penalty+=amount;
                    i+=batch;
                }
            }
            if(!loses()) for(;i<n;++i) penalty+=cut.penalties[i][hint[i]];
#endif
            if(bound-static_cast<double>(penalty)/penalty_scale+pad<threshold) {
                ++cut.early;
                threshold=INFINITY;
                penalty=0;
            }
        }
    }

    // A block has one writer per cut until compaction. Split the remaining
    // parent-first walk into contiguous ranges, keeping all dependencies
    // between ranges (and all reads of redirected path rows) on that writer.
    enum class Walk { ordinary, partition, range };
    struct CutRanges {
        static constexpr std::size_t grain=256;
        static constexpr std::size_t max_ranges=(max_panel_nodes+grain-1)/grain;
        static_assert(max_ranges<=std::numeric_limits<unsigned char>::max());
        std::vector<unsigned char> owner; // zero for the common prefix
    };
    template<Walk walk=Walk::ordinary>
    bool place(Cut& cut,std::size_t begin,std::size_t width,Scratch& scratch,
               std::atomic_bool& cancelled,bool owns_clock,const SourceView& source,
               CutRanges* ranges=nullptr,std::size_t range_begin=0) {
        // A removed edge cannot reenter the bounds on later blocks.
        // An empty filtered cut is complete, unlike a full-tree walk.
        if(!cut.minimum.empty() && cut.neighborhood.empty()) return true;
        auto& [outside,changed_full,changed_half,changed_slot,pending]=scratch;
        // Measurement visits every block before a reordered exact pass
        // can read it. A cancellation discards the cuts and their views.
        auto* path_full=cut.measured?cut.measured+begin*cut.path_rows:changed_full.data();
        const bool restore=cut.measured && !cut.measuring;
        const auto toward_parent=[&](NodeId id) {
            const auto slot=changed_slot[id];
            return slot==Scratch::original_slot ? source_full(id,source) : path_full+slot*block;
        };
        const auto toward_midpoint=[&](NodeId id) {
            const auto slot=changed_slot[id];
            return slot==Scratch::original_slot ? source_half(id,source) : changed_half.data()+slot*block;
        };
        auto stopped=[&]() {
            if(owns_clock&&CpuBudget::expired()) cancelled.store(true,std::memory_order_relaxed);
            return cancelled.load(std::memory_order_relaxed);
        };
        const auto u=cut.node,p=*tree.nodes[u].parent,g=*tree.nodes[p].parent;
        const auto* stem=source_full(u,source);
        const auto& children=tree.nodes[p].children;
        const auto sibling=children[children[0]==u?1:0];
        auto remaining_children=[&](NodeId id) {
            const auto& c=tree.nodes[id].children;
            return std::array<NodeId,2>{c[0]==p?sibling:c[0],c[1]==p?sibling:c[1]};
        };
        const auto restore_slots=[&] {
            for(auto id=sibling;id!=cut.anchor;id=(id==sibling?g:*tree.nodes[id].parent))
                changed_slot[id]=Scratch::original_slot;
        };
        std::size_t path_slot=0;
        if constexpr(walk!=Walk::range) {
            // Suppress the cut parent. Only the surviving sibling edge and the
            // path from its new parent to the root have different inside messages.
            const bool sparse_path=stream_lg || restore;
            changed_slot[sibling]=0;
            const bool half_sibling=!cut.measuring && (!sparse_path || cut.minimum[sibling]!=INFINITY);
            if(!restore || half_sibling) {
                const auto inside_at=source_inside(sibling,begin,source);
                for(std::size_t i=0;i<width;++i) {
                    const auto row=large_local || large_broad_protein || cached_sites ? inside_at(i) : inside[sibling*block+i];
                    if(!restore) path_full[i]=graft_project(cut.sibling_edge.full,row,cut.sibling_identity);
                    if(half_sibling)
                        changed_half[i]=graft_project(cut.sibling_edge.half,row,cut.sibling_identity);
                }
            }
            for(auto id=g;id!=cut.anchor;id=*tree.nodes[id].parent) {
                ++path_slot;
                const auto c=remaining_children(id);
                changed_slot[id]=path_slot;
                const bool need_half=!cut.measuring && (!sparse_path || cut.minimum[id]!=INFINITY);
                if(restore && !need_half) continue;
                const auto* left=toward_parent(c[0]);
                const auto* right=toward_parent(c[1]);
                auto* above=path_full+path_slot*block;
                auto* midpoint=changed_half.data()+path_slot*block;
                const auto identity=original_identity(id);
                for(std::size_t i=0;i<width;++i) {
                    const auto row=product(left[i],right[i]);
                    // The highest radius edge is only scored at its midpoint.
                    if(!restore && (!local_reuse || path_slot<radius)) above[i]=graft_project(full_matrix(id),row,identity);
                    if(need_half) midpoint[i]=graft_project(half_matrix(id),row,identity);
                }
            }
        }
        // A target's per-category contribution is bounded by the likelihood
        // of the residual tree times the largest stem conditional. Both
        // are independent of the target by stationarity and reversibility.
        if(walk==Walk::ordinary && cut.measuring) {
            const auto root_children=remaining_children(tree.root);
            const auto left=toward_parent(root_children[0]),right=toward_parent(root_children[1]);
            // Only suppression and its ancestors change the source scales.
            // Include the stem peak in the product. Require enough mass
            // above absolute underflow even at the three-way scaled join.
            const auto* source_scale=source_scales ?
                source_scales.get()+(begin/block)*full.size() : scales.data();
            const auto stem_bound=[&](std::size_t i) {
                const auto scale=source_scale[u*block+i];
                return zero_classes ? scale.guarded_peak(stem[i].exponent) : scale.peak;
            };
            const auto safe_site=[&](std::size_t i,double site) {
                auto side=PathScale::project(path_full[i],source_scale[sibling*block+i].path);
                auto child=sibling;
                for(auto id=g;;id=*tree.nodes[id].parent) {
                    const auto c=remaining_children(id);
                    const auto other=c[c[0]==child?1:0];
                    const int path=PathScale::join(side,source_scale[other*block+i]);
                    if(id==tree.root)
                        return PathScale::safe(site,path,stem_bound(i));
                    side=PathScale::project(toward_parent(id)[i],path);
                    child=id;
                }
            };
            // A single uncertain path need not disable the entire cut.
            // Apply the same scale inequality to each actual placement.
            // The parent-first walk uses only internal outside exponents
            // as scratch. The exact pass rebuilds those rows from the root.
            const auto protect_paths=[&](std::size_t i,double site) {
                const int stem_peak=stem_bound(i);
                const auto peak=[&](NodeId id) {
                    if(changed_slot[id]==Scratch::original_slot) return source_scale[id*block+i].peak;
                    return PathScale::project(toward_parent(id)[i],0).peak;
                };
                outside[outside_offset[tree.root]+i].exponent=0;
                std::size_t count=0;
                for(const auto& step:cut.neighborhood) {
                    if(count++%256==0 && stopped()) return false;
                    const int above=outside[step.parent_row+i].exponent+peak(step.other);
                    const auto id=step.node;
                    int inside_peak=0; // A tip starts with a mask.
                    if(!tree.nodes[id].leaf()) {
                        outside[step.node_row+i].exponent=above;
                        const auto c=remaining_children(id);
                        inside_peak=peak(c[0])+peak(c[1]);
                    }
                    auto& floor=cut.minimum[id];
                    const int path=above+std::max(peak(id),inside_peak);
                    if(std::isfinite(floor) && !PathScale::safe(site,path,stem_peak))
                        floor=-INFINITY;
                }
                return true;
            };
            double bound=0.,info=0.;
            for(std::size_t i=0;i<width;++i) {
                auto peak=stem[i],typical=stem[i];
                for(unsigned k=0;k<4;++k) {
                    // Identity transitions preserve the intersection of tip masks.
                    // Joining the actual stem with the two residual rows gives
                    // exactly that support at every target, even when empty.
                    if(zero_classes & (1u<<k)) continue;
                    const auto max=*std::max_element(peak.values[k],peak.values[k]+States);
                    if(cut.check_stem) {
                        // Retain at least 2^-90 of the stored class peak at
                        // every state. Scale up to avoid underflow. One weak
                        // site vetoes all identity targets before pruning.
                        // This worker owns the cut until the block barrier.
                        const auto low=*std::min_element(peak.values[k],peak.values[k]+States);
                        if(!(low*1.e27>=max)) {
                            cut.check_stem=false;
                            std::size_t visited=0;
                            for(const auto& step:cut.neighborhood) {
                                if(visited++%256==0 && stopped()) {restore_slots();return false;}
                                auto& floor=cut.minimum[step.node];
                                if(tree.nodes[step.node].length==0. && std::isfinite(floor)) floor=-INFINITY;
                            }
                        }
                    }
                    std::fill_n(peak.values[k],States,max);
                    if(!profile.empty()) {
                        const double mean=std::inner_product(typical.values[k],typical.values[k]+States,profile[begin+i].begin(),0.);
                        std::fill_n(typical.values[k],States,mean);
                    }
                }
                if(!cut.penalties.empty())
                    make_penalty(cut.penalties[begin+i],begin+i,left[i],right[i],stem[i],peak,
                                 focus_rate.empty()?4:focus_rate[begin+i]);
                const auto site=join_log_likelihood(model,left[i],right[i],peak);
                if(!std::isfinite(site) || site < -1.e7) {bound=INFINITY;continue;}
                if(!scales.empty() && !safe_site(i,site)) {
                    // Restored roots alone cannot certify interior placements.
                    if(!zero_classes || (saved_ready && !source_scales)) {bound=INFINITY;continue;}
                    if(!protect_paths(i,site)) {restore_slots();return false;}
                }
                bound+=patterns.weights[begin+i]*site;
                if(!profile.empty()) {
                    const double diff=site-join_log_likelihood(model,left[i],right[i],typical);
                    if(std::isfinite(diff)) info+=patterns.weights[begin+i]*diff;
                }
            }
            cut.upper.push_back(bound);
            if(!cut.penalties.empty() && begin+width==patterns.masks.size()) {
                if(cut.runs.empty()) prune_targets(cut,scratch);
                else open_intervals(cut,scratch);
            }
            cut.discrimination.push_back(info);
            restore_slots();
            return true;
        }
#ifdef AIOI_TEST_SPR_PANEL_PROBE
        if(walk!=Walk::range && restore) cut.restored_sites+=(path_slot+1)*width;
#endif
        // By reversibility the tree can be scored at the graft midpoint.
        // A downward pass supplies the opposite side of every target edge.
        auto score_edge=[&](NodeId w,NodeId other,std::size_t parent_row,std::size_t node_row,double& score) {
            const bool internal=node_row!=Scratch::original_slot && !tree.nodes[w].leaf();
            if((local_reuse || !shared_path.empty()) && w!=sibling && changed_slot[w]!=Scratch::original_slot) {
                // The parent and sister outside the pruned path are identical
                // to those in the source tree, including their scale factors.
                const auto* above=local_reuse ? source_outside.data()+outside_offset[w] :
                    shared_outside.data()+opposite_row[w];
                std::copy_n(above,width,outside.data()+node_row);
                if(!cut.minimum.empty() && cut.minimum[w]==INFINITY) return;
                const auto* midpoint=toward_midpoint(w);
                const auto* opposite=opposite_half.data()+opposite_row[w];
                double sum=0.;
                for(std::size_t i=0;i<width;++i)
                    sum+=patterns.weights[begin+i]*join_log_likelihood(model,midpoint[i],opposite[i],stem[i]);
                score+=sum;
                return;
            }
            const auto* sister_rows=toward_parent(other);
            // Ancestors kept only to reach a descendant need the
            // full outside projection, never a midpoint likelihood.
            if(!cut.minimum.empty() && cut.minimum[w]==INFINITY) {
                const auto& matrix=w==sibling?cut.sibling_edge.full:full_matrix(w);
                const bool identity=w==sibling?cut.sibling_identity:original_identity(w);
                std::size_t i=0;
#if AIOI_GNU_X86_ORDERED_PROTEIN_SPR
                if constexpr(States==20) if(fused_protein_projection && !identity && __builtin_cpu_supports("avx512f")) {
                    constexpr std::size_t count=2;
                    Site<20> group[count];
                    for(;width-i>=count;i+=count) {
                        for(std::size_t j=0;j<count;++j)
                            group[j]=product(outside[parent_row+i+j],sister_rows[i+j]);
                        project_protein_block(matrix,group,outside.data()+node_row+i);
                    }
                }
#endif
#if AIOI_ARM_PROTEIN_SPR
                if constexpr(States==20) if(!identity && arm_projection!=ArmProteinSpr::off) {
                    for(;i+1<width;i+=2) {
                        const auto a=product(outside[parent_row+i],sister_rows[i]);
                        const auto b=product(outside[parent_row+i+1],sister_rows[i+1]);
                        project_protein_arm_site_pair(matrix,a,b,outside[node_row+i],outside[node_row+i+1]);
                        if(arm_projection==ArmProteinSpr::audit) {
                            audit_arm_projection(outside[node_row+i],graft_project(matrix,a,identity));
                            audit_arm_projection(outside[node_row+i+1],graft_project(matrix,b,identity));
                        }
                    }
                }
#endif
                for(;i<width;++i)
                    outside[node_row+i]=graft_project(matrix,product(outside[parent_row+i],sister_rows[i]),identity);
                return;
            }
            const auto* midpoint_rows=toward_midpoint(w);
            // Sparse cuts name very few targets. Retain only the full
            // rows and project a requested original edge on demand.
            if(cache_full_only && changed_slot[w]==Scratch::original_slot) {
                // The parent and cut occupy two levels below the first
                // changed ancestor, leaving a spare slot in this worker.
                auto* projected=changed_half.data()+(path_slot+1)*block;
                const auto& half_edge=half_matrix(w);
                const bool identity=original_identity(w);
                const auto inside_at=source_inside(w,begin);
                for(std::size_t j=0;j<width;++j)
                    projected[j]=graft_project(half_edge,inside_at(j),identity);
                midpoint_rows=projected;
            }
            const auto* cut_rows=stem;
#if AIOI_NATIVE_AVX20_ENABLED
            if constexpr(States==4) {
                if(avx_grafts_available()) {
                    const auto& matrix=w==sibling?cut.sibling_edge:edge[w];
                    score+=dna_edge_sites(model,matrix,outside.data()+parent_row,sister_rows,
                        midpoint_rows,cut_rows,internal?outside.data()+node_row:nullptr,
                        patterns.weights.data()+begin,width);
                    return;
                }
            }
#endif
            const auto& full_edge=w==sibling?cut.sibling_edge.full:full_matrix(w);
            const auto& half_edge=w==sibling?cut.sibling_edge.half:half_matrix(w);
            const auto identity=w==sibling?cut.sibling_identity:original_identity(w);
#if AIOI_GNU_X86_ORDERED_PROTEIN_SPR
            if constexpr(States==20) {
                if(fused_protein_projection && !identity) {
                    score+=lg_edge_sites(model,full_edge,half_edge,outside.data()+parent_row,sister_rows,
                        midpoint_rows,cut_rows,internal?outside.data()+node_row:nullptr,
                        patterns.weights.data()+begin,width);
                    return;
                }
            }
#endif
            double sum=0.;
            std::size_t i=0;
#if AIOI_ARM_PROTEIN_SPR
            if constexpr(States==20) {
                if(!identity && arm_projection!=ArmProteinSpr::off) {
                    for(;i+1<width;i+=2) {
                        const auto first=product(outside[parent_row+i],sister_rows[i]);
                        const auto second=product(outside[parent_row+i+1],sister_rows[i+1]);
                        Site<20> opposite_first,opposite_second;
                        if(internal) project_protein_arm_site_pair(full_edge,first,second,outside[node_row+i],outside[node_row+i+1]);
                        project_protein_arm_site_pair(half_edge,first,second,opposite_first,opposite_second);
                        if(arm_projection==ArmProteinSpr::audit) {
                            audit_arm_projection(opposite_first,graft_project(half_edge,first,identity));
                            audit_arm_projection(opposite_second,graft_project(half_edge,second,identity));
                            if(internal) {
                                audit_arm_projection(outside[node_row+i],graft_project(full_edge,first,identity));
                                audit_arm_projection(outside[node_row+i+1],graft_project(full_edge,second,identity));
                            }
                        }
                        sum+=patterns.weights[begin+i]*join_log_likelihood(model,midpoint_rows[i],opposite_first,cut_rows[i]);
                        sum+=patterns.weights[begin+i+1]*join_log_likelihood(model,midpoint_rows[i+1],opposite_second,cut_rows[i+1]);
                    }
                }
            }
#endif
            for(;i<width;++i) {
                const auto adjacent=product(outside[parent_row+i],sister_rows[i]);
                Site<States> opposite;
#if AIOI_ARM_PROTEIN_SPR
                if constexpr(States==20) {
                    if(!identity && arm_projection!=ArmProteinSpr::off) {
                        if(internal) project_protein_arm<true>(full_edge,half_edge,adjacent,outside[node_row+i],opposite);
                        else project_protein_arm<false>(half_edge,half_edge,adjacent,opposite,opposite);
                        if(arm_projection==ArmProteinSpr::audit) {
                            if(internal) audit_arm_projection(outside[node_row+i],graft_project(full_edge,adjacent,identity));
                            audit_arm_projection(opposite,graft_project(half_edge,adjacent,identity));
                        }
                    } else {
                        if(internal) outside[node_row+i]=graft_project(full_edge,adjacent,identity);
                        opposite=graft_project(half_edge,adjacent,identity);
                    }
                } else
#endif
                {
                    if(internal) outside[node_row+i]=graft_project(full_edge,adjacent,identity);
                    opposite=graft_project(half_edge,adjacent,identity);
                }
                sum+=patterns.weights[begin+i]*join_log_likelihood(model,midpoint_rows[i],opposite,cut_rows[i]);
            }
            score+=sum;
        };
        const auto score_step=[&](std::size_t i) {
            const auto& step=cut.neighborhood[i];
            auto& total=cut.scores[radius?i:step.node];
            if(cut.ordered.empty() || cut.minimum[step.node]==INFINITY) score_edge(step.node,step.other,step.parent_row,step.node_row,total);
            else {
                auto& part=cut.ordered[(begin/block)*cut.stride+cut.column[step.node]];
                score_edge(step.node,step.other,step.parent_row,step.node_row,part);
                total+=part;
            }
        };
        if constexpr(walk==Walk::range) {
            const auto last=std::min(range_begin+CutRanges::grain,cut.neighborhood.size());
            for(auto i=range_begin;i<last;++i)
                if(ranges->owner[cut.neighborhood[i].node]) score_step(i);
            return true;
        }
        bool complete=true;
        if(radius || !cut.neighborhood.empty()) {
            if(radius) std::copy_n(source_outside.data()+outside_offset[cut.anchor],width,outside.data());
            else if(cut.anchor!=tree.root) {
                const auto offset=outside_offset[cut.anchor];
                std::copy_n(cached_outside.get()+(begin/block)*internal_nodes*block+offset,width,outside.data()+offset);
            }
            std::vector<unsigned char> needed;
            if (!cut.minimum.empty()) {
                if constexpr(walk==Walk::partition) {
                    needed.swap(ranges->owner);
                    needed.clear();
                }
                needed.resize(tree.nodes.size());
                const double ceiling=cut.upper[begin/block];
                for(auto it=cut.neighborhood.rbegin();it!=cut.neighborhood.rend();++it) {
                    const auto id=it->node;
                    const double value=cut.scores[id];
                    double tail=ceiling;
                    if(!cut.remaining_penalty.empty() && cut.remaining_penalty[id]!=0) {
                        auto& remaining_loss=cut.remaining_penalty[id];
                        tail-=static_cast<double>(remaining_loss)/penalty_scale;
                        const auto* hint=target_hint.data()+hint_position(id,0);
                        for(std::size_t i=begin;i<begin+width;++i)
                            remaining_loss-=cut.penalties[i][hint[target_width*i]];
                    }
                    auto& floor=cut.minimum[id];
                    // +infinity marks a removed target, including edges
                    // needed only to reach descendants. A nonfinite score
                    // itself must reach the ordinary full-score recheck.
                    if(std::isfinite(floor) && std::isfinite(value) && std::isfinite(tail)) {
                        const double pad=1.e-4+1.e-9*(std::abs(value)+std::abs(tail)+std::abs(floor));
                        if(value+tail+pad<floor) floor=INFINITY;
                    }
                    if(floor!=INFINITY) needed[id]=1;
                    if(needed[id]) {
                        const auto parent=*tree.nodes[id].parent;
                        needed[parent==p?g:parent]=1;
                    }
                }
            }
            std::size_t kept=0;
            for(std::size_t i=0;i<cut.neighborhood.size();++i) {
                const auto& step=cut.neighborhood[i];
                if(!needed.empty() && !needed[step.node]) continue;
                if constexpr(walk==Walk::ordinary) score_step(i);
                if constexpr(walk==Walk::partition) {
                    // Every step occurs once. Repurpose its liveness byte
                    // for the range number, reserving zero for path reads.
                    needed[step.node]=changed_slot[step.node]!=Scratch::original_slot ||
                        changed_slot[step.other]!=Scratch::original_slot ? 0 :
                        static_cast<unsigned char>(1+kept/CutRanges::grain);
                }
                // Preserve parent-first order and every path leading to
                // a surviving edge. The score table stays indexed by node.
                if(kept!=i) cut.neighborhood[kept]=step;
                ++kept;
            }
            cut.neighborhood.resize(kept);
            if constexpr(walk==Walk::partition) {
                // A parent used by a different range must be ready before
                // the barrier. Propagate this up through the fused edge.
                auto& owner=ranges->owner;
                owner.swap(needed);
                for(auto it=cut.neighborhood.rbegin();it!=cut.neighborhood.rend();++it) {
                    const auto parent=*tree.nodes[it->node].parent;
                    auto& above=owner[parent==p?g:parent];
                    if(above!=owner[it->node]) above=0;
                }
                // All subsequent reads use original projections. The
                // ordinary slot restoration below is safe before fan-out.
                for(std::size_t i=0;i<kept;++i)
                    if(!owner[cut.neighborhood[i].node]) score_step(i);
            }
            complete=!stopped();
        } else {
            pending.clear();pending.push_back(tree.root);
            while(!pending.empty()) {
                if(stopped()) {complete=false;break;}
                const auto parent=pending.back();pending.pop_back();
                const auto c=remaining_children(parent);
                for(unsigned side=0;side<2;++side) {
                    const auto w=c[side];
                    if(!tree.nodes[w].leaf()) pending.push_back(w);
                    score_edge(w,c[1-side],outside_offset[parent],outside_offset[w],cut.scores[w]);
                }
            }
        }
        restore_slots();
        return complete;
    }

    struct RangePlan {
        struct Job {std::size_t slot,first;};
        panel_storage::vector<CutRanges> ranges;
        std::vector<Job> jobs;
        std::size_t panel_lanes;
        // Borrow the whole-cut permutation only when cuts outnumber slots.
        std::span<std::size_t> schedule;

        RangePlan(const std::vector<Cut>& panel,std::size_t lanes,std::span<std::size_t> indices):
            ranges(std::min(panel.size(),lanes)),panel_lanes(lanes),schedule(indices) {
            // The walk only shrinks. Reserve every descriptor before
            // changing scores so no work queue allocation can strand a cut.
            std::size_t count=0;
            for(const auto& cut:panel)
                count+=(cut.neighborhood.size()+CutRanges::grain-1)/CutRanges::grain;
            jobs.reserve(std::min(count,ranges.size()*CutRanges::max_ranges));
        }
        bool plan_block(const std::vector<Cut>& panel,bool first) {
            if(panel_lanes>panel.size()) {
                std::size_t steps=0;
                for(const auto& cut:panel) steps+=cut.neighborhood.size();
                return steps>panel.size()*CutRanges::grain;
            }
            // At eight workers a panel usually spans eight cuts plus a
            // partial cut. After screening, one walk can dwarf the rest.
            // Before the first compaction, stride excludes targets already
            // rejected by measurement when ordered block sums are available.
            const auto work=[&](const Cut& cut) {
                return first && !cut.column.empty()?cut.stride:cut.neighborhood.size();
            };
            std::size_t largest=0,steps=0;
            for(const auto& cut:panel) {
                const auto n=work(cut);
                largest=std::max(largest,n);
                steps+=n;
            }
            // Pay for the second barrier only when a walk spans at least
            // four ranges and carries at least twice the mean lane load.
            if(largest<4*CutRanges::grain || largest*panel_lanes<2*steps) return false;
            std::sort(schedule.begin(),schedule.end(),[&](auto a,auto b) {
                const auto left=work(panel[a]),right=work(panel[b]);
                return left==right?a<b:left>right;
            });
            return true;
        }
    };

    void note_width(std::size_t lanes) {
        workers_used=std::max(workers_used,static_cast<unsigned>(lanes));
        if(auto* session=TimingSession::current()) session->note_concurrency(workers_used);
    }

    bool score_ranges(SiteBlockWorkers& pool,RangePlan& plan,std::size_t begin,std::size_t width,
                      const SourceView& source) {
        auto& [ranges,jobs,panel_lanes,schedule]=plan;
        const auto slots=ranges.size();
        const auto assigned=[&](std::size_t i)->Cut& {
            return cuts[schedule.empty()?i:schedule[i]];
        };
        std::atomic_bool cancelled=false;
        // Pair the largest excess cut with the shortest reserved walk.
        // Finish excess cuts before pinning one scratch per remaining cut
        // across the barrier. Only the dispatch order changes.
        auto partition=[&](std::size_t j) {
            for(auto i=slots+(slots-1-j);i<cuts.size();i+=slots)
                if(!place(assigned(i),begin,width,workers[j],cancelled,j==0,source)) return;
            place<Walk::partition>(assigned(j),begin,width,workers[j],cancelled,j==0,source,&ranges[j]);
        };
        pool.dispatch(slots,std::ref(partition));
        note_width(slots);
        if(cancelled.load(std::memory_order_relaxed) || CpuBudget::expired()) return false;
        jobs.clear();
        for(std::size_t j=0;j<slots;++j)
            for(std::size_t i=0;i<assigned(j).neighborhood.size();i+=CutRanges::grain)
                jobs.push_back({j,i});
        if(jobs.empty()) return true;
        const auto lanes=std::min(panel_lanes,jobs.size());
        std::atomic_size_t next=lanes;
#ifdef AIOI_TEST_SPR_PANEL_PROBE
        auto* probe=panel_test::Probe::active;
#endif
        auto run=[&](std::size_t i) {
            while(i<jobs.size()) {
#ifdef AIOI_TEST_SPR_PANEL_PROBE
                if(probe && probe->fault==panel_test::Probe::range && i==1) throw std::bad_alloc();
#endif
                const auto [j,start]=jobs[i];
                place<Walk::range>(assigned(j),begin,width,workers[j],cancelled,false,source,&ranges[j],start);
                i=next.fetch_add(1,std::memory_order_relaxed);
            }
        };
        pool.dispatch(lanes,std::ref(run));
        note_width(lanes);
#ifdef AIOI_TEST_SPR_PANEL_PROBE
        if(probe) probe->range_lanes=std::max(probe->range_lanes,lanes);
#endif
        return !CpuBudget::expired();
    }

    void allocate_site_cache(std::size_t budget=2ull*1024*1024*1024,bool full_only=false) {
        const auto levels=(patterns.masks.size()+block-1)/block;
        const bool protein_midpoints=States==20 && cache_sparse_outside && full_only &&
            levels<=budget/sizeof(Site<States>)/(2*full.size()+internal_nodes*block);
        const auto rows=(full_only && !protein_midpoints ? 1 : 2)*full.size();
        const auto spans=std::min(levels,budget/(rows*sizeof(Site<States>)));
        if(!spans) return;
        try {
            std::vector<bool> ready(spans);
            cached_sites=std::make_unique_for_overwrite<Site<States>[]>(spans*rows);
            sites_ready=std::move(ready);
            cache_full_only=full_only && !protein_midpoints;
            // Keep both sets of projections within the site-cache
            // allowance. Publish the outside storage only after its
            // interval index is complete.
            if(cache_sparse_outside && full_only && spans==(patterns.masks.size()+block-1)/block &&
               rows+internal_nodes*block<=budget/sizeof(Site<States>)/spans) {
                index_subtrees();
                cached_outside=std::make_unique_for_overwrite<Site<States>[]>(spans*internal_nodes*block);
            }
        } catch(const std::bad_alloc&) {
            // Either optional allocation can fail. Use only complete caches.
        }
    }

    bool fill(NodeId first,std::size_t remaining,std::span<const SprMove> selected={},
              std::span<const double> floors={},SprIntervals* panel=nullptr) {
        TimingScope timing(TimingPhase::spr_midpoint_scoring);
        // On zero-edge scans the scale guard must be active before
        // saving subtree rows or certifying a target penalty.
        bool lg_panel=States==20 && large_broad_protein && parallel_broad &&
            (activity || lg_certificates) && (!has_zero_edge || !scales.empty()) &&
            (requested_workers==8 || (wide_panel && transfer_lg)) &&
            !floors.empty() && (saved || selected.size()>=120'000) && !cached_sites &&
            !MemoryBudget::current() && !CpuBudget::cpu_limited() && patterns.taxa.size()>=8192 &&
            model.free_rate && std::ranges::equal(model.empirical_exchangeabilities,lg_exchangeabilities);
        shared_path.clear();
        stream_lg=lg_panel && allow_lg_paths && !transfer_lg && order.size()==tree.nodes.size() &&
            patterns.masks.size()<=8192 && patterns.masks.size()<=(128ull<<20)/padded_nodes(order.size());
        if(stream_lg) {
            if(!unambiguous_lg) {
                bool clear=true;
                for(std::size_t i=0;i<patterns.masks.size() && clear;++i) {
                    if(i%64==0 && CpuBudget::expired()) return false;
                    clear=std::ranges::all_of(patterns.masks[i],[](auto mask){return std::has_single_bit(mask);});
                }
                unambiguous_lg=clear;
            }
            stream_lg=*unambiguous_lg;
        }
        const bool filtering=panel || !floors.empty();
        // Keep the seed projections only for a funded, guarded scan.
        // The bank is local to this tree, branch and model generation.
        const bool guarded_dna=States==4 && dna_panel_reuse && !scales.empty() &&
            !has_zero_edge && parallel_broad && (requested_workers==8 || wide_panel) &&
            !MemoryBudget::current() && !CpuBudget::cpu_limited();
        if(guarded_dna && !cached_sites && !seen_large_panel &&
           (patterns.masks.size()+block-1)/block<=(8ull<<30)/sizeof(Site<States>)/2/full.size()) {
            try_cache_sites=false;
            allocate_site_cache(8ull<<30);
        }
        // Short tails have little time to amortize filling the immutable
        // site rows. Keep the existing block workspace on those passes.
        // Sparse multi-cut panels revisit the same source rows on each
        // call. After the first such panel, retain full projections and
        // construct only the selected midpoints. Keep the ordinary
        // workspace on single-panel or explicitly budgeted scans.
        if(!cached_sites && parallel_broad && !radius && !selected.empty() &&
           selected.size()<=65'536 && selected.front().pruned!=selected.back().pruned &&
           floors.empty() && patterns.taxa.size()>=8192 && !MemoryBudget::current()) {
            if(seen_sparse_panel) {
                try_cache_sites=false;
                allocate_site_cache(8ull*1024*1024*1024,true);
            }
            seen_sparse_panel=true;
        }
        // A filtered panel needs two site passes. Retain ordinary projections
        // for later cuts on the same tree, but only for complete slabs.
        // Only repeated large filtered panels can amortize this larger
        // projection cache. One-panel probes retain the normal workspace.
        // Prefer the smaller subtree cache on eligible LG panels.
        if(lg_panel && regions.empty()) {
            // Per-target checks with a zero rate can descend into restored
            // regions. The ordinary transfer guard also reads the same
            // source path scales on every panel, even with positive rates.
            // Keep a complete, bounded table or use the block fallback.
            if(zero_classes || (transfer_lg && requested_workers==8)) prepare_scale_cache();
            try {prepare_regions();}
            catch(const std::bad_alloc&) {
                regions.clear();
                saved_scale.reset();
                stream_lg=lg_panel=false;
            }
        }
        if(!saved && !cached_sites && parallel_broad && !radius && (panel?panel->size:selected.size())>=120000 &&
           patterns.taxa.size()>=8192 && !MemoryBudget::current()) {
            if(seen_large_panel && filtering) {
                try_cache_sites=false;
                allocate_site_cache(8ull*1024*1024*1024);
            }
            seen_large_panel=true;
        }
        // Wide medium panels amortize source preparation without adding
        // the optional 1 GiB bank to a formerly unfiltered search.
        if(!medium_screen && !cached_sites && !floors.empty() && selected.size()>=4096 &&
           patterns.taxa.size()<1000 && !MemoryBudget::current() && !radius)
            allocate_site_cache(1024ull*1024*1024);
        if(try_cache_sites && selected.empty() && remaining>=1'000'000 &&
           remaining/order.size()>=3*cuts_per_batch) {
            try_cache_sites=false;
            allocate_site_cache();
        }
        identity_projection=default_matrix_policy && !MemoryBudget::current() && default_projection_policy();
#if AIOI_GNU_X86_ORDERED_PROTEIN_SPR
        if constexpr(States==20)
            fused_protein_projection=large_broad_protein && parallel_broad && patterns.taxa.size()>=8192 &&
                patterns.masks.size()>=384 && model.free_rate && !MemoryBudget::current() &&
                avx_grafts_available() && default_projection_policy() &&
                std::ranges::equal(model.empirical_exchangeabilities,lg_exchangeabilities);
#endif
#if AIOI_ARM_PROTEIN_SPR
        if constexpr(States==20) {
            const bool medium=model.free_rate && patterns.taxa.size()>=400 && patterns.taxa.size()<1000 &&
                (radius==0 || radius==4) && requested_workers>=4;
            if((large_broad_protein || large_local || medium) && !MemoryBudget::current() &&
               std::ranges::equal(model.empirical_exchangeabilities,lg_exchangeabilities))
                arm_projection=arm_protein_spr_mode();
        }
#endif
        // Keep the original site grouping, cut capacity and deadline polls.
        // Only the ordered large LG+R4 radius-four kernels share path rows.
        local_reuse=pooled_half && requested_workers==8 && order.size()==tree.nodes.size() &&
            !MemoryBudget::current() && !CpuBudget::cpu_limited();
#if AIOI_GNU_X86_ORDERED_PROTEIN_SPR
        local_reuse=local_reuse && identity_projection && avx_grafts_available();
#elif AIOI_ARM_PROTEIN_SPR
        local_reuse=local_reuse && arm_projection==ArmProteinSpr::on;
#else
        local_reuse=false;
#endif
        cuts.clear();
        // Every prior prepare/scoring worker has joined. Their address
        // tables stay valid; the next site pass rewrites any row read.
        half.discard_pages();
        // A full radius-r ball on a binary tree contains at most
        // 1 + 3*(2^r - 1) nodes. A short evaluation tail needs fewer cuts.
        std::size_t targets_per_cut=order.size();
        if(radius>0&&radius<=4) targets_per_cut=std::min(targets_per_cut,1+3*((std::size_t{1}<<radius)-1));
        const std::size_t local_capacity=wide_local_protein?8192:(large_local?2048:256);
        const auto capacity=std::min(radius?local_capacity:cuts_per_batch,
            std::max<std::size_t>(1,remaining/targets_per_cut));
        const auto requested=selected;
        if(panel) {
            prepare_intervals();
            auto runs=std::span(panel->runs);
            while(!runs.empty()) {
                const auto cut=runs.front().cut;
                std::size_t count=1;
                while(count<runs.size() && runs[count].cut==cut) ++count;
                cuts.push_back(prepare_cut(cut));
                cuts.back().runs=runs.first(count);
                runs=runs.subspan(count);
            }
        } else if(selected.empty()) {
            cuts.reserve(capacity);
            for(auto i=position[first];i<order.size()&&cuts.size()<capacity;++i) {
                const auto id=order[i];
                if(id!=tree.root&&tree.nodes[id].parent!=tree.root)
                    cuts.push_back(prepare_cut(id));
            }
        } else {
            while(!selected.empty()) {
                const auto cut=selected.front().pruned;
                const auto end=std::find_if(selected.begin(),selected.end(),[cut](SprMove move){return move.pruned!=cut;});
                const auto count=static_cast<std::size_t>(end-selected.begin());
                cuts.push_back(prepare_selected_cut(selected.first(count),cached_outside && floors.empty()));
                selected=selected.subspan(count);
            }
        }
        if(!floors.empty()) {
            std::size_t next=0;
            for(auto& cut:cuts) {
                cut.minimum.assign(tree.nodes.size(),INFINITY);
                while(next<requested.size() && requested[next].pruned==cut.node) {
                    const auto id=requested[next].target;
                    const double floor=floors[next];
                    cut.minimum[id]=std::isfinite(floor)?std::min(cut.minimum[id],floor):-INFINITY;
                    ++next;
                }
                if(!protect_floors(cut)) return false;
            }
        }
        if(large_local) {
            // Only named attachment edges use the original half-edge
            // projections. Outside messages are needed through the anchors.
            half_needed.assign(tree.nodes.size(),false);
            outside_needed.assign(tree.nodes.size(),false);
            for(const auto& cut:cuts) {
                for(const auto& step:cut.neighborhood) half_needed[step.node]=true;
                for(auto id=std::optional<NodeId>{cut.anchor};id&&!outside_needed[*id];id=tree.nodes[*id].parent)
                    outside_needed[*id]=true;
            }
            if(local_reuse) {
                try {prepare_local_paths();}
                catch(const std::bad_alloc&) {local_reuse=false;}
            }
            // A late batch can use a few stored subtree roots in place of
            // most of the source tree. The bank is optional and independent
            // of the paths above. Never publish a partial site pass.
            if(local_reuse && !saved && cuts.size()>=1024 && cuts.size()<order.size()/2) {
                try {prepare_regions();}
                catch(const std::bad_alloc&) {regions.clear();}
            }
#if AIOI_GNU_X86_ORDERED_PROTEIN_SPR
            if(local_reuse) fused_protein_projection=true;
#endif
        }
        if constexpr(States==20) if(pooled_half) prepare_half_matrices();
        // Only independent, filtered panels can lend idle cut lanes to the
        // same cut. In particular a full-only cache projects into a worker's
        // spare half row, which cannot be shared by concurrent ranges.
        const bool wide=wide_panel && !floors.empty() && requested.size()>=120'000 &&
            (States==4 || (lg_panel && transfer_lg)) && !cache_full_only && !cached_outside &&
            !MemoryBudget::current() && !CpuBudget::cpu_limited();
        auto team_size=std::min<std::size_t>(requested_workers,cuts.size());
        const auto scratch_rows=radius?std::min(internal_nodes,1+targets_per_cut):internal_nodes;
        try {
            while(workers.size()<team_size)
                workers.emplace_back(tree.nodes.size(),scratch_rows,maximum_depth,block);
        } catch(const std::bad_alloc&) {
            if(!wide || workers.empty()) throw;
            team_size=workers.size();
        }
        // A medium FreeRate scan can visit dozens of blocks per batch.
        // Keep the existing cut lanes and divide preparation by site.
        const bool medium_team=team_size>1 && model.free_rate && (States==4 || patterns.taxa.size()>=250) &&
            patterns.taxa.size()<1000 && patterns.masks.size()>block &&
            !MemoryBudget::current() && !CpuBudget::cpu_limited();
        std::optional<SiteBlockWorkers> wide_team;
        const bool sharing=parallel_broad && activity && activity->sequence_limit && !panel && requested.empty();
        const bool wide_local=large_local && team_size==8 && requested_workers==8;
        std::size_t panel_lanes=0;
        if(wide) {
            wide_team.emplace();
            panel_lanes=wide_team->grow(requested_workers);
            team_size=std::min(team_size,panel_lanes);
        } else if(team_size>8 || wide_local || (parallel_broad && team_size>1) || medium_team) {
            wide_team.emplace();
            if(!sharing) wide_team->start(team_size);
        }
        std::vector<std::size_t> order_blocks((patterns.masks.size()+block-1)/block);
        std::iota(order_blocks.begin(),order_blocks.end(),0);
        // The first dense pass of a large LG panel can build the byte
        // table before releasing its projected rows. Later sparse passes
        // may read that table but cannot rebuild it from partial rows.
        // Guarded medium panels always prepare dense source rows.
        const bool medium_lg=medium_screen && States==20 && requested.size()>=8192 &&
            patterns.masks.size()>=128 && medium_team && team_size==8 &&
            cuts.size()<=(64ull<<20)/sizeof(Penalty)/patterns.masks.size();
        const bool focus_lg=medium_lg || (lg_panel && lg_certificates && (!saved_ready || target_ready) &&
            (!transfer_lg || cuts.size()<=(64ull<<20)/sizeof(Penalty)/patterns.masks.size()));
        // Reuse the interval bound on selected DNA panels. The source
        // picks a class for tightness. All four terms still enter each
        // cut's residual and every actual score.
        const bool focus_dna=guarded_dna && !floors.empty() && sites_ready.size()==order_blocks.size();
        if(focus_dna) prepare_scale_cache();
        const bool focus=focus_lg || focus_dna;
        const bool reuse_scales=scales_ready && (!panel || intervals_ready);
        // The ordinary path requires both projections for every block. A 128 MiB
        // byte table on a binary tree this large permits at most 8,192
        // patterns, so accumulated reductions fit in 32 bits.
        bool hints=!floors.empty() && !cache_full_only && !MemoryBudget::current() &&
            (medium_lg || (parallel_broad && patterns.taxa.size()>=8192)) &&
            (focus ||
             (scales.empty() && sites_ready.size()==order_blocks.size())) &&
            patterns.masks.size()<=8192 && patterns.masks.size()<=(128ull<<20)/padded_nodes(order.size()) &&
            std::ranges::any_of(floors,[](double x){return std::isfinite(x);});
        std::vector<std::size_t> schedule;
        std::vector<double> costs;
        std::vector<unsigned char> live;
        std::vector<NodeId> sparse,upper_order;
        bool reuse=(lg_panel || local_reuse) && saved;
        try {
            if(lg_panel && team_size>1 && cuts.size()>team_size) {
                schedule.resize(cuts.size());
                std::iota(schedule.begin(),schedule.end(),0);
                costs.resize(cuts.size());
            }
            if(reuse) {
                live.resize(order.size());
                sparse.reserve(order.size());
            }
            // In dense passes partition independent subtrees across the
            // team. Each matrix serves all eight adjacent sites on one lane.
            if(reuse && wide_team) {
                std::size_t cursor=0;
                for(auto [lo,hi]:regions) {
                    upper_order.insert(upper_order.end(),order.data()+cursor,order.data()+lo);
                    cursor=hi;
                }
                upper_order.insert(upper_order.end(),order.data()+cursor,order.data()+order.size());
            }
        } catch(const std::bad_alloc&) {
            if(protected_edges.empty() && !transfer_lg && !stream_lg) throw;
            // Independent LG has no boundary fallback. Discard
            // partial partitions and measure the full source in postorder.
            schedule.clear();
            upper_order.clear();
            reuse=false;
            saved.reset();
            saved_scale.reset();
            saved_ready=false;
            regions.clear();
            nested_regions.clear();
        }
        // During the first dense DNA pass give each lane all 16 sites
        // of a contiguous range of nodes. A subtree that crosses a lane
        // boundary is completed in postorder after the barrier. Reuse
        // this partition for a single-cut LG ranking seed. Only selected
        // paths can read a half projection on that unfiltered pass.
        std::vector<std::vector<NodeId>> parts;
        std::vector<NodeId> deferred_order;
        const bool lg_seed=sparse_lg() && activity && parallel_broad && requested_workers==8 &&
            team_size==1 && !filtering && !requested.empty() && !cached_sites && !saved &&
            patterns.taxa.size()>=8192 && !MemoryBudget::current() && !CpuBudget::cpu_limited();
        const bool partition_dna=wide && States==4 && (!cached_sites || sites_ready.size()<order_blocks.size() ||
            std::ranges::find(sites_ready,false)!=sites_ready.end());
        if(lg_seed || partition_dna || (guarded_dna && cached_sites && !cache_full_only && !sharing &&
           std::ranges::find(sites_ready,false)!=sites_ready.end())) {
            if(!wide_team) wide_team.emplace();
            const auto lanes=wide?panel_lanes:wide_team->grow(requested_workers);
            try {
                if(lg_seed) {
                    live.assign(order.size(),0);
                    for(const auto& step:cuts.front().neighborhood) live[step.node]=1;
                }
                std::vector<unsigned char> deferred(order.size());
                parts.resize(lanes);
                for(std::size_t i=0;i<lanes;++i) {
                    const auto lane_begin=order.size()*i/lanes;
                    for(auto j=lane_begin;j<order.size()*(i+1)/lanes;++j) {
                        const auto id=order[j];
                        const auto& c=tree.nodes[id].children;
                        if(id==tree.root || (!c.empty() &&
                           (position[c.front()]<lane_begin || deferred[c[0]] || deferred[c[1]]))) {
                            deferred[id]=1;
                            deferred_order.push_back(id);
                        } else parts[i].push_back(id);
                    }
                }
            } catch(const std::bad_alloc&) {parts.clear();}
        }
        std::optional<RangePlan> split;
        // Reuse the existing team, including a short final panel. A
        // missing optional cut schedule leaves excess cuts unsplit.
        const bool skewed_lg=lg_panel && transfer_lg && reuse && requested_workers==8 && team_size>1 &&
            order.size()<=max_panel_nodes && !cache_full_only && !cached_outside &&
            (team_size==cuts.size() || !schedule.empty());
        if(skewed_lg || (panel_lanes>team_size && team_size==cuts.size())) {
            try {split.emplace(cuts,skewed_lg?team_size:panel_lanes,schedule);}
            catch(const std::bad_alloc&) {} // Ordinary, independent whole cuts.
        }
        bool sparse_midpoints=stream_lg,reuse_source=false;
        auto score_pass=[&]() {
            for(auto bid:order_blocks) {
                const auto begin=bid*block;
                if(CpuBudget::expired()) return false;
                // Preserve cut capacity, projection policy and summation order.
                // Only the number of workers serving this block can change.
                auto count=team_size;
                if(sharing && wide_team)
                    count=wide_team->grow(std::clamp<std::size_t>(activity->sequence_limit(),1,team_size));
                const auto source_lanes=wide?panel_lanes:count;
                const auto width=std::min(block,patterns.masks.size()-begin);
                const auto slab=begin/block;
                const bool cached=slab<sites_ready.size();
                const bool grid=reuse_source && !source_bank.slabs.empty();
                const bool ready=grid ? source_bank.slabs[slab] : cached && sites_ready[slab];
                // The upper bound uses only residual-tree and stem rows.
                // Filtered panels keep both projections. Sparse panels
                // reconstruct a target midpoint from its children on demand.
                const bool omit_half=!grid && (cache_full_only ||
                    (!cached && filtering && (!panel || intervals_ready) && (!hints || target_ready) && cuts.front().measuring && parallel_broad));
                if(grid) {
                    active_full=source_bank.rows.get()+2*slab*full.size();
                    active_half=active_full+full.size();
                } else if(cached_sites) {
                    active_full=cached?cached_sites.get()+(cache_full_only?1:2)*slab*full.size():full.data();
                    active_half=cached && !cache_full_only ? active_full+full.size():half.data();
                } else if(!source_bank.slabs.empty()) {
                    active_full=full.data();
                    active_half=half.data();
                }
                std::span<const NodeId> visit=order;
                std::span<const unsigned char> midpoints;
                const auto base=begin*saved_regions().size();
                if(grid) {
                    if(!cuts.front().measuring && std::ranges::none_of(cuts,[](const auto& cut) {
                        return !cut.neighborhood.empty();
                    })) continue;
                } else if(reuse && saved_ready) {
                    const bool measuring=cuts.front().measuring;
                    std::size_t steps=0;
                    if(!measuring) for(const auto& cut:cuts) steps+=cut.neighborhood.size();
                    if(!measuring && !steps) continue;
                    // Before the first exact block the walk still contains
                    // every target rejected in measurement. The ordinary
                    // scorer compacts it after the first block.
                    const bool sparse_targets=focus_lg && sparse_lg() && !measuring;
                    if(sparse_targets && !sparse_midpoints && bid==order_blocks.front())
                        for(const auto& cut:cuts) steps-=cut.early;
                    // Many cuts can share a small set of survivors.
                    // Even when every region is active, only those
                    // original edges need half projections.
                    if(local_reuse || sparse_midpoints || steps<order.size()/2) {
                        // A skipped subtree may supply only its full root
                        // row. Preserve the cut pair and all live targets.
                        if(local_reuse) std::copy(outside_needed.begin(),outside_needed.end(),live.begin());
                        else std::ranges::fill(live,0);
                        // A shared outside row still reads the original
                        // sister, even if this particular cut finished.
                        for(const auto& cut:cuts) if(!cut.neighborhood.empty() || !shared_path.empty()) {
                            // The changed path contains the cut. Suppression
                            // also reads the sibling's unprojected children.
                            const auto& pair=tree.nodes[*tree.nodes[cut.node].parent].children;
                            live[pair[0]]=live[pair[1]]=1;
                            // A propagation-only ancestor has a live target
                            // below it, so no containing subtree can be
                            // skipped. It never reads its own midpoint.
                            if(!measuring) for(const auto& step:cut.neighborhood)
                                if(!sparse_targets || cut.minimum[step.node]!=INFINITY) live[step.node]=1;
                        }
                        sparse.clear();
                        std::size_t cursor=0,offset=base;
                        for(auto [lo,hi]:saved_regions()) {
                            // Nested roots below a restored row are unused.
                            if(lo>=cursor && std::none_of(order.data()+lo,order.data()+hi,
                                                         [&](auto id){return live[id];})) {
                                sparse.insert(sparse.end(),order.data()+cursor,order.data()+lo);
                                const auto row=order[hi-1]*block;
                                std::copy_n(saved.get()+offset,width,active_full+row);
                                if(measuring && saved_scale)
                                    std::copy_n(saved_scale.get()+offset,width,scales.data()+row);
                                cursor=hi;
                            }
                            offset+=width;
                        }
                        sparse.insert(sparse.end(),order.data()+cursor,order.data()+order.size());
                        // A fresh scale pass still reads every visited row.
                        if constexpr(States==20)
                            if(reuse_source && (!measuring || reuse_scales)) trim_source_walk(bid,sparse,live);
                        visit=sparse;
                        midpoints=live;
                    }
                }
                auto* ancestors=radius ? source_outside.data() :
                    cached_outside ? cached_outside.get()+slab*internal_nodes*block : nullptr;
                const auto prep_workers=count>8 || wide_local || parallel_broad || medium_team || local_reuse
                    ? std::max<std::size_t>(1,std::min(count,width/2)) : count;
                const auto scale_visit=visit;
                // Only a repeat transfer pass with completed hints and saved
                // roots can borrow rows. Shared and cached outside passes,
                // hint construction and the dense seed keep their flat layout.
                const auto source=reuse_source && !grid?plan_source_block(bid,visit,omit_half,midpoints):SourceView{};
                // On the sparse pass a lane owns the entire postorder
                // for its sites. Compute scales before the same barrier.
                const bool measure_scales=stream_lg && !scales.empty() && cuts.front().measuring &&
                    !reuse_scales && prep_workers>1 && visit.size()<order.size();
                if(!(grid && ready) && !upper_order.empty() && visit.size()==order.size()) {
                    const auto lanes=wide?std::min(source_lanes,regions.size()):count;
                    wide_team->dispatch(lanes,[&](std::size_t lane) {
                        for(auto j=lane;j<regions.size();j+=lanes) {
                            const auto [lo,hi]=regions[j];
                            prepare_inside(begin,0,width,omit_half,visit.subspan(lo,hi-lo),midpoints,source);
                        }
                    });
                    if(wide) note_width(lanes);
                    visit=upper_order;
                }
                if(!ready && (cached || lg_seed || partition_dna) && !parts.empty()) {
                    wide_team->dispatch(parts.size(),[&](std::size_t lane) {
                        if(!parts[lane].empty()) prepare_inside(begin,0,width,omit_half,parts[lane],live);
                    });
                    prepare_inside(begin,0,width,omit_half,deferred_order,live);
                    note_width(parts.size());
                } else if(!ready && (large_local || parallel_broad || medium_team) && prep_workers>1 && width>=2*prep_workers) {
                    // Each worker fills its site range in both passes. Graft
                    // scoring starts after the preparation workers have joined.
                    auto prepare=[&](std::size_t worker) {
                        const auto first=worker*width/prep_workers;
                        const auto last=(worker+1)*width/prep_workers;
                        prepare_inside(begin,first,last,omit_half,visit,midpoints,source);
                        if(ancestors) prepare_original_outside(first,last,ancestors);
                        if(measure_scales) prepare_scales(first,last,visit,scales.data(),source);
                        if(!shared_path.empty()) prepare_shared_path(first,last);
                    };
                    if(wide_team) wide_team->dispatch(prep_workers,prepare);
                    else {
                        std::vector<std::jthread> pool;
                        pool.reserve(prep_workers-1);
                        for(std::size_t worker=1;worker<prep_workers;++worker) pool.emplace_back(prepare,worker);
                        prepare(0);
                    }
                } else if(!ready) {
                    prepare_inside(begin,0,width,omit_half,visit,midpoints,source);
                    if(ancestors) prepare_original_outside(0,width,ancestors);
                    if(!shared_path.empty()) prepare_shared_path(0,width);
                }
                if(source.slots) source_bank.ready=source_bank.next;
                if(ready) for(auto& worker:workers) set_outside_root(worker.outside.data(),outside_offset[tree.root],0,width);
                // Publish both projections together only after the full
                // postorder has joined. An interrupted pass may retry a block.
                if(grid) {
                    source_bank.slabs[slab]=1;
#ifdef AIOI_TEST_SPR_PANEL_PROBE
                    if(auto* probe=panel_test::Probe::active)
                        ++(ready?probe->dense_hits:probe->dense_builds);
#endif
                }
                if(cached) sites_ready[slab]=true;
                if(!measure_scales && !scales.empty() && cuts.front().measuring && !reuse_scales) {
                    auto* dest=source_scales ? source_scales.get()+slab*full.size() : scales.data();
                    const auto prepare=[&](std::size_t worker) {
                        prepare_scales(worker*width/prep_workers,(worker+1)*width/prep_workers,scale_visit,dest,source);
                        if(panel && !intervals_ready)
                            interval_codes(begin,worker*width/prep_workers,(worker+1)*width/prep_workers);
                    };
                    if(wide_team) wide_team->dispatch(prep_workers,prepare);
                    else prepare(0);
                }
                if(reuse && !saved_ready) {
                    auto offset=base;
                    for(auto region:saved_regions()) {
                        const auto row=order[region.last-1]*block;
                        std::copy_n(active_full+row,width,saved.get()+offset);
                        if(saved_scale) std::copy_n(scales.data()+row,width,saved_scale.get()+offset);
                        offset+=width;
                    }
                }
                if(hints && !target_ready && cuts.front().measuring) {
                    if(focus) choose_rate(begin,0,width);
                    auto prepare_target=[&](std::size_t worker) {
                        for(auto j=order.size()*worker/source_lanes;j<order.size()*(worker+1)/source_lanes;++j) {
                            const auto id=order[j];
                            if(id==tree.root) continue;
                            Chain chain{};
                            NodeId child=id;
                            for(auto& link:chain) {
                                const auto parent=*tree.nodes[child].parent;
                                if(parent==tree.root) {child=parent;break;}
                                const auto& pair=tree.nodes[parent].children;
                                link={parent,pair[pair.front()==child]};
                                child=parent;
                            }
                            if(!begin) context_root[id]=child;
                            if(child==tree.root) continue;
                            const auto& matrix=half_matrix(id);
                            auto* hint=target_hint.data()+hint_position(id,begin);
                            for(std::size_t i=0;i<width;++i)
                                hint[i*target_width]=target_code(matrix,active_half[id*block+i],chain,i,
                                    focus_rate.empty()?4:focus_rate[begin+i]);
                        }
                    };
                    if(wide_team) wide_team->dispatch(source_lanes,prepare_target);
                    else for(std::size_t i=0;i<count;++i) prepare_target(i);
                    if(wide) note_width(source_lanes);
#ifdef AIOI_TEST_SPR_PANEL_PROBE
                    if(auto* probe=panel_test::Probe::active) probe->source_lanes=source_lanes;
#endif
                }

                std::atomic_bool cancelled=false;
#ifdef AIOI_TEST_SPR_PANEL_PROBE
                if(auto* probe=panel_test::Probe::active) probe->cut_lanes=count;
#endif
                if(split && !cuts.front().measuring && split->plan_block(cuts,bid==order_blocks.front())) {
                    if(!score_ranges(*wide_team,*split,begin,width,source)) return false;
                    continue;
                }
                if(count==1) {
                    SprScoringActivity::Scope scoring(activity);
                    for(auto& cut:cuts) if(!place(cut,begin,width,workers.front(),cancelled,true,source)) return false;
                    continue;
                }
                // A worker exclusively owns its cuts and scratch. Each candidate's
                // sites are accumulated in the same order for every worker count.
                std::array<std::exception_ptr,64> errors{};
                // Previous block cost per surviving path step predicts the
                // next barrier's long cuts. Never reorder the cuts themselves.
                const bool balance=!schedule.empty() && !cuts.front().measuring;
                if(balance) {
                    const auto estimate=[&](std::size_t i) {
                        return (costs[i]>0.?costs[i]:1.)*static_cast<double>(cuts[i].neighborhood.size());
                    };
                    std::sort(schedule.begin(),schedule.end(),[&](auto i,auto j){return estimate(i)>estimate(j);});
                }
                std::atomic_size_t next_cut=count;
                auto run=[&](std::size_t worker) {
                    SprScoringActivity::Scope scoring(activity);
                    try {
                        std::size_t i=worker;
                        while(i<cuts.size()) {
                            const auto j=balance?schedule[i]:i;
                            const auto steps=cuts[j].neighborhood.size();
                            const auto start=balance?monotonic_seconds():0.;
                            if(!place(cuts[j],begin,width,workers[worker],cancelled,worker==0,source)) break;
                            if(balance) costs[j]=(monotonic_seconds()-start)/
                                static_cast<double>(1+steps);
                            // Broad scans have uneven cut costs. Give each worker its first
                            // cut, then let the next available worker take another.
                            i=count>4?next_cut.fetch_add(1,std::memory_order_relaxed):i+count;
                        }
                    } catch(...) {
                        errors[worker]=std::current_exception();
                        cancelled.store(true,std::memory_order_relaxed);
                    }
                };
                note_width(count);
                if(wide_team) wide_team->dispatch(count,run);
                else {
                    std::vector<std::jthread> pool;
                    for(std::size_t i=1;i<count;++i) pool.emplace_back(run,i);
                    run(0);
                }
                for(const auto& error:errors) if(error) std::rethrow_exception(error);
                if(cancelled.load(std::memory_order_relaxed)||CpuBudget::expired()) return false;
            }
            return true;
        };
        if(filtering) {
            const bool reorder=!MemoryBudget::current() &&
                ((parallel_broad && patterns.taxa.size()>=8192) || (medium_cuts && medium_team && !radius && team_size==8)) &&
                order_blocks.size()>=4 &&
                cuts.size()<=((384ull<<20)/sizeof(double))/tree.nodes.size()/order_blocks.size() &&
                (panel || std::ranges::any_of(floors,[](double v){return std::isfinite(v);}));
            // Estimate which blocks separate a typical join from its
            // upper bound most quickly. Sample unambiguous tips only for
            // scheduling. Neither the scores nor the bound use this mean.
            if(reorder && profile.empty()) {
                profile.resize(patterns.masks.size());
                for(std::size_t i=0;i<profile.size();++i) {
                    auto& freq=profile[i];
                    double total=1.;
                    std::copy_n(model.frequencies.begin(),States,freq.begin());
                    for(std::size_t j=0;j<patterns.taxa.size();j+=1+patterns.taxa.size()/512) {
                        const auto mask=patterns.masks[i][j];
                        if(std::has_single_bit(mask) && mask<(1u<<States)) {
                            ++total;
                            ++freq[static_cast<std::size_t>(std::countr_zero(mask))];
                        }
                    }
                    for(auto& v:freq) v/=total;
                }
            }
            if(hints || panel) {
                try {
                    if(hints && !target_ready) {
                        if(focus) focus_rate.resize(patterns.masks.size());
                        target_hint.resize(padded_nodes(order.size())*patterns.masks.size());
                        context_root.assign(order.size(),tree.root);
                    }
                    for(auto& cut:cuts) {
                        cut.penalties.resize(patterns.masks.size());
                        if(focus) cut.remaining_penalty.reserve(padded_nodes(order.size()));
                    }
                } catch(const std::bad_alloc&) {
                    if(!focus) throw;
                    // Keep the ordinary ceiling and all required targets.
                    hints=false;
                    for(auto& cut:cuts) {
                        std::vector<Penalty>().swap(cut.penalties);
                        std::vector<std::uint32_t>().swap(cut.remaining_penalty);
                    }
                }
            }
            for(auto& cut:cuts) cut.measuring=true;
            // On repeat transfer panels reuse the cut's own full
            // projections. Both passes use the same masks, suppressed
            // edge and child order, including zero edges and rate classes.
            // Keep the transfer scale checks and outside walk independent
            // of the singleton-only stream optimization.
            const bool warm_transfer=transfer_lg && saved_ready && hints && target_ready;
            if(reuse && (team_size==8 || (wide && team_size>8)) && (stream_lg || warm_transfer)) {
                if(CpuBudget::expired()) return false;
                try {
                    if(plan_measured_paths(order_blocks.size())) sparse_midpoints=true;
                } catch(const std::bad_alloc&) {} // Rebuild in ordinary worker scratch.
            }
            // Admit only an already guarded repeat panel, after the hints,
            // nested roots, cut paths and range schedule had first priority.
            if constexpr(States==20)
                reuse_source=reuse && warm_transfer && requested_workers==8 && requested.size()>=120'000 &&
                    prepare_source_bank(order_blocks.size());
            if(!score_pass()) return false;
            // A single uncertain site protects the whole cut, including
            // targets that would otherwise disappear before that block.
            if(!scales.empty()) for(auto& cut:cuts) {
                if(std::ranges::any_of(cut.upper,[](double b){return !std::isfinite(b);})) {
                    for(auto& floor:cut.minimum) if(std::isfinite(floor)) floor=-INFINITY;
                } else {
                    // Commit exact conflicts only after the whole cut passes.
                    for(std::size_t i=0;i<cut.conflicts.size();++i) {
                        if(i%256==0 && CpuBudget::expired()) return false;
                        cut.minimum[cut.conflicts[i]]=INFINITY;
                    }
                }
            }
            if(hints && focus_lg) for(const auto& cut:cuts)
                timing_count(TimingCounter::spr_lg_early_targets,cut.early);
            if(reuse_scales)
                timing_count(TimingCounter::spr_reused_scale_blocks,order_blocks.size());
            if(source_scales) scales_ready=true;
            if(hints) target_ready=true;
            if(panel) intervals_ready=true;
            if(reuse) saved_ready=true;
            if(reorder) {
                for(auto& cut:cuts) {
                    // A rejected target cannot re-enter. Store block
                    // sums only for targets active after the first pass.
                    // The dense storage limit above also bounds the node
                    // count well below the 32-bit column limit.
                    cut.column.resize(tree.nodes.size());
                    for(std::size_t i=0;i<tree.nodes.size();++i)
                        if(cut.minimum[i]!=INFINITY) cut.column[i]=static_cast<std::uint32_t>(cut.stride++);
                    cut.ordered.assign(cut.stride*order_blocks.size(),0.);
                }
                std::vector<double> key(order_blocks.size(),0.);
                for(const auto& cut:cuts) for(auto j:order_blocks)
                    key[j]+=cut.discrimination[j]/static_cast<double>(std::min(block,patterns.masks.size()-j*block));
                std::stable_sort(order_blocks.begin(),order_blocks.end(),[&](auto i,auto j){return key[i]>key[j];});
            }
            for(auto& cut:cuts) {
                cut.measuring=false;
                double sum=0.;
                for(auto it=order_blocks.rbegin();it!=order_blocks.rend();++it) cut.upper[*it]=sum+=cut.upper[*it];
            }
        }
        if(stream_lg && reuse && team_size==8) {
            if(CpuBudget::expired()) return false;
            try {plan_shared_path();}
            catch(const std::bad_alloc&) {shared_path.clear();}
        }
        if(!score_pass()) return false;
#ifdef AIOI_TEST_SPR_PANEL_PROBE
        if(auto* probe=panel_test::Probe::active)
            for(const auto& cut:cuts) probe->restored_sites+=cut.restored_sites;
#endif
        if(local_reuse && reuse) saved_ready=true;
        // Reassemble surviving scores in the original summation order.
        for(auto& cut:cuts) if(!cut.ordered.empty()) {
            for(auto& step:cut.neighborhood) {
                const auto id=step.node;
                if(cut.minimum[id]==INFINITY) continue;
                double total=0.;
                for(std::size_t i=cut.column[id];i<cut.ordered.size();i+=cut.stride) total+=cut.ordered[i];
                cut.scores[id]=total;
            }
        }
        return true;
    }
    std::optional<std::vector<double>> score_selected(std::span<const SprMove> selected,
            std::span<const double> floors,std::span<unsigned char> dropped) override {
        if(radius) invalid("Selected SPR scoring requires unrestricted placements");
        if(selected.empty()) return std::vector<double>{};
        // The boundary caller masks identities before grouping. The
        // independent lossless ranker supplies individual floors instead.
        // Guard the same endpoints here, including the fused sibling.
        const bool ranked_lg=!activity && !transfer_lg && lg_certificates && requested_workers==8 &&
            large_broad_protein && parallel_broad && !CpuBudget::cpu_limited() && !MemoryBudget::current();
        if(!floors.empty() && has_zero_edge && (activity || ranked_lg) &&
           patterns.taxa.size()>=8192 && scales.empty()) {
            // Check the actual matrices, including the half edges. Exact
            // zeros use identity transitions in all four categories.
            for(std::size_t i=0;i<order.size();++i) {
                if(ranked_lg && i%256==0 && CpuBudget::expired()) return std::nullopt;
                const auto id=order[i];
                if(id!=tree.root && tree.nodes[id].length!=0. && !safe_projection(edge[id])) {
                    floors={};
                    break;
                }
            }
            if(!floors.empty()) {
                try {
                    if(ranked_lg) protected_edges=ZeroLengthSpr::protected_edges(tree);
                    scales.resize(tree.nodes.size()*block);
                } catch(const std::bad_alloc&) {
                    if(!ranked_lg) throw;
                    floors={}; // No independent rejection without both guards.
                }
            }
        }
        try {
            if(!fill(selected.front().pruned,0,selected,floors)) {cuts.clear();return std::nullopt;}
        } catch(...) {
            cuts.clear();
            workers.clear();
            if(source_bank.next!=source_bank.ready) source_bank={};
            throw;
        }
        std::vector<double> scores;
        scores.reserve(selected.size());
        std::size_t cut=0;
        for(const auto move:selected) {
            if(cuts[cut].node!=move.pruned) ++cut;
            if(!floors.empty())
                dropped[scores.size()]=cuts[cut].minimum[move.target]==INFINITY;
            scores.push_back(cuts[cut].scores[move.target]);
        }
        cuts.clear();
        return scores;
    }

    bool filter_intervals(SprIntervals& panel) override {
        if(States!=4 || radius || scales.empty() || has_zero_edge || panel.runs.empty() ||
           cache_full_only || std::fegetround()!=FE_TONEAREST || MemoryBudget::current() ||
           CpuBudget::cpu_limited() || patterns.masks.size()>8192 ||
           patterns.masks.size()>(64ull<<20)/order.size()) return false;
        panel.hits.clear();
        panel.early=panel.grouped=panel.largest=0;
        if(!fill(panel.runs.front().cut,0,{},{},&panel)) return false;
        for(const auto& cut:cuts) {
            panel.early+=cut.early;
            panel.grouped+=cut.grouped;
            panel.largest=std::max(panel.largest,cut.largest);
            for(const auto& step:cut.neighborhood) {
                const auto v=step.node;
                if(cut.minimum[v]==INFINITY) continue;
                const auto i=position[v];
                const auto it=std::lower_bound(cut.runs.begin(),cut.runs.end(),i,
                    [](const auto& run,std::size_t index){return run.last<=index;});
                if(it==cut.runs.end() || i<it->first || !std::isfinite(cut.scores[v])) return false;
                panel.hits.push_back({it->offset+i-it->first,cut.node,v,cut.scores[v]});
            }
        }
        cuts.clear();
        std::ranges::sort(panel.hits,{},&SprIntervals::Hit::offset);
        return true;
    }

    double score_at(const Cut& cut,NodeId target) const {
        if(!radius) return cut.scores[target];
        const auto at=std::find_if(cut.neighborhood.begin(),cut.neighborhood.end(),
                                  [target](const auto& step) {return step.node==target;});
        if(at==cut.neighborhood.end()) throw std::logic_error("SPR target missing from neighborhood");
        return cut.scores[std::size_t(at-cut.neighborhood.begin())];
    }

    std::optional<double> score(NodeId cut,NodeId target,std::size_t remaining) override {
        if(!cuts.empty()&&cuts[current_cut].node==cut) return score_at(cuts[current_cut],target);
        auto where=std::find_if(cuts.begin(),cuts.end(),[cut](const auto& c){return c.node==cut;});
        if(where==cuts.end()) {
            try {
                if(!fill(cut,remaining)) {cuts.clear();return std::nullopt;}
            } catch(...) {
                // An interrupted placement may have redirected worker pointers
                // or left cuts with only part of their site sum.
                cuts.clear();
                workers.clear();
                if constexpr(States==20) if(pooled_half) {
                    std::fill(original_half.begin(),original_half.end(),nullptr);
                    free_half.clear();
                    live_half.clear();
                    half_chunks.clear();
                }
                throw;
            }
            where=cuts.begin();
        }
        current_cut=static_cast<std::size_t>(where-cuts.begin());
        return score_at(*where,target);
    }
};

SprSequenceLikelihood::SprSequenceLikelihood(const Tree& t,const Patterns& p,const Substitution& s,std::size_t radius,unsigned workers,SprScoringActivity* activity) {
    if(s.states==4) impl_=std::make_unique<Workspace<4>>(t,p,s,radius,workers,activity);
    else if(s.states==20) impl_=std::make_unique<Workspace<20>>(t,p,s,radius,workers,activity);
    else invalid("SPR midpoint scoring requires DNA or protein states");
}
SprSequenceLikelihood::~SprSequenceLikelihood()=default;
bool SprSequenceLikelihood::enable_transfer_lg_screen() {return enable_transfer_lg_screen(false);}
bool SprSequenceLikelihood::enable_transfer_lg_screen(bool incumbent_only) {
    return impl_->enable_transfer_lg_screen(incumbent_only);
}
bool SprSequenceLikelihood::enable_medium_screen() {return impl_->enable_medium_screen();}
bool SprSequenceLikelihood::enable_high_rate_guard(const Tree& tree,const Substitution& model) {
    return impl_->enable_high_rate_guard(tree,model);
}
bool SprSequenceLikelihood::filter_intervals(SprIntervals& panel) {
    return impl_->filter_intervals(panel);
}
void SprSequenceLikelihood::enable_lg_certificates(bool full_scan) {
    impl_->lg_certificates=true;
    impl_->allow_lg_paths=full_scan;
}
void SprSequenceLikelihood::enable_dna_panel_reuse() {impl_->dna_panel_reuse=true;}
void SprSequenceLikelihood::enable_sparse_outside() {impl_->cache_sparse_outside=true;}
std::optional<SprSequenceLikelihood::Filtered> SprSequenceLikelihood::filter(
        std::span<const SprMove> moves,std::span<const double> floors) {
    if(moves.size()!=floors.size()) invalid("Missing SPR comparison threshold");
    if(std::fegetround()!=FE_TONEAREST || std::ranges::none_of(floors,[](double v){return std::isfinite(v);}))
        floors={};
    std::vector<unsigned char> dropped(moves.size());
    const auto values=impl_->score_selected(moves,floors,dropped);
    if(!values) return {};
    Filtered result(moves.size());
    for(std::size_t i=0;i<moves.size();++i)
        if(!dropped[i]) result[i]=(*values)[i];
    return result;
}
std::optional<SprSequenceLikelihood::Filtered> SprSequenceLikelihood::filter_zero_edges(
        std::span<const SprMove> moves,std::vector<double> floors,ZeroLengthSpr& screen,double inherited) {
    if(moves.size()!=floors.size()) invalid("Missing SPR comparison threshold");
    std::vector<SprMove> pending;
    pending.reserve(moves.size());
    Filtered result(moves.size());
    for(std::size_t i=0;i<moves.size();++i) {
        const auto move=moves[i];
        if(screen.impossible(move)) result[i]=-std::numeric_limits<double>::infinity();
        else if(!impl_->medium_screen && screen.same_component(move)) result[i]=inherited;
        else {
            floors[pending.size()]=floors[i];
            pending.push_back(move);
        }
    }
    if(!pending.empty()) {
        floors.resize(pending.size());
        const auto values=filter(pending,floors);
        if(!values) return {};
        std::size_t j=0;
        for(auto& score:result)
            if(!score) score=(*values)[j++];
    }
    return result;
}
bool SprSequenceLikelihood::supports_large_local(std::size_t states) noexcept {
#if AIOI_ARM_PROTEIN_SPR
    if(states==20) return arm_protein_spr_mode()!=ArmProteinSpr::off;
#elif AIOI_NATIVE_AVX20_ENABLED
    if(states==20) return avx_grafts_available();
#endif
    return states==4;
}
unsigned SprSequenceLikelihood::workers_used() const noexcept {return impl_->workers_used;}
std::optional<double> SprSequenceLikelihood::score(NodeId cut,NodeId target,std::size_t remaining) {return impl_->score(cut,target,remaining);}
std::optional<std::vector<double>> SprSequenceLikelihood::score_selected(std::span<const SprMove> moves) {
    return impl_->score_selected(moves);
}
}
