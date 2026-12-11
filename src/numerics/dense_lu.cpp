#include "aioi/detail/verification_workers.hpp"
#include <thread>
#include <exception>
#include "aioi/detail/dense_lu.hpp"
#include "ordered_avx.hpp"
#include "aioi/error.hpp"
#include "aioi/timing.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <limits>
#include <cfenv>
#include "aioi/memory.hpp"

#if defined(__linux__) && defined(__aarch64__) && defined(__GNUC__) && !defined(__clang__) && \
    __GNUC__ == 13 && defined(AIOI_ARM_ORDERED_RELEASE) && defined(__OPTIMIZE__) && defined(NDEBUG) && !defined(__FAST_MATH__)
#include <arm_neon.h>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <string_view>
#define AIOI_ARM_LU_INTRINSICS 1
#endif

namespace aioi::detail {
#if AIOI_ARM_LU_INTRINSICS
namespace {
struct EightLanes {
    float64x2_t a,b,c,d;
    explicit EightLanes(const double* x)
        :a(vld1q_f64(x)),b(vld1q_f64(x+2)),c(vld1q_f64(x+4)),d(vld1q_f64(x+6)) {}
    void subtract(double multiplier,const EightLanes& rhs) {
        a=vfmsq_n_f64(a,rhs.a,multiplier);
        b=vfmsq_n_f64(b,rhs.b,multiplier);
        c=vfmsq_n_f64(c,rhs.c,multiplier);
        d=vfmsq_n_f64(d,rhs.d,multiplier);
    }
    void store(double* x) const {
        vst1q_f64(x,a);vst1q_f64(x+2,b);vst1q_f64(x+4,c);vst1q_f64(x+6,d);
    }
    void divide(double diagonal) {
        const auto denominator=vdupq_n_f64(diagonal);
        a=vdivq_f64(a,denominator);b=vdivq_f64(b,denominator);
        c=vdivq_f64(c,denominator);d=vdivq_f64(d,denominator);
    }
};
void forward_arm(const double* matrix,std::size_t size,double* tile) {
    std::size_t i=0;
    for(;size-i>=4;i+=4) {
        const auto* a=matrix+i*size;
        const auto* b=a+size;
        const auto* c=b+size;
        const auto* d=c+size;
        EightLanes x(tile+8*i),y(tile+8*(i+1)),z(tile+8*(i+2)),w(tile+8*(i+3));
        for(std::size_t j=0;j<i;++j) {
            const EightLanes rhs(tile+8*j);
            x.subtract(a[j],rhs);y.subtract(b[j],rhs);
            z.subtract(c[j],rhs);w.subtract(d[j],rhs);
        }
        y.subtract(b[i],x);
        z.subtract(c[i],x);z.subtract(c[i+1],y);
        w.subtract(d[i],x);w.subtract(d[i+1],y);w.subtract(d[i+2],z);
        x.store(tile+8*i);y.store(tile+8*(i+1));z.store(tile+8*(i+2));w.store(tile+8*(i+3));
    }
    for(;i<size;++i) {
        const auto* a=matrix+i*size;
        EightLanes x(tile+8*i);
        for(std::size_t j=0;j<i;++j) x.subtract(a[j],EightLanes(tile+8*j));
        x.store(tile+8*i);
    }
}
void backward_arm(const double* matrix,std::size_t size,double* tile) {
    for(std::size_t i=size;i-->0;) {
        const auto* row=matrix+i*size;
        EightLanes result(tile+8*i);
        for(std::size_t j=i+1;j<size;++j) result.subtract(row[j],EightLanes(tile+8*j));
        result.divide(row[i]);
        result.store(tile+8*i);
    }
}
enum class ArmLuMode { off, on, audit };
ArmLuMode arm_lu_mode(std::size_t size) {
    if(size<1024 || MemoryBudget::current()) return ArmLuMode::off;
    // The compiler's ordered fused reductions were verified under the
    // default AArch64 rounding, subnormal and exception modes.
    std::uint64_t control=0;
    __asm__ volatile("mrs %0, fpcr" : "=r"(control));
    constexpr std::uint64_t special=(3ULL<<22)|(1ULL<<24)|(0x1fULL<<8)|(1ULL<<15)|3ULL;
    if(control&special) return ArmLuMode::off;
    static const auto mode=[] {
        const auto* value=std::getenv("AIOI_TEST_ARM_DENSE_LU");
        const auto option=value?std::string_view(value):std::string_view{};
        return option=="off"?ArmLuMode::off:option=="audit"?ArmLuMode::audit:ArmLuMode::on;
    }();
    return mode;
}
}
#endif
bool reference_lu_prefers_paired_backward() {
#if AIOI_NATIVE_AVX20_ENABLED
    return dense_avx::use_paired_backward();
#else
    return false;
#endif
}
bool reference_lu_supports_four_workers() {
#if AIOI_NATIVE_AVX20_ENABLED
    return dense_avx::available_512() && __builtin_cpu_is("intel");
#else
    return false;
#endif
}
bool reference_lu_supports_eight_workers() {
#if AIOI_NATIVE_AVX20_ENABLED
    return dense_avx::available_512();
#elif defined(__linux__) && defined(__aarch64__) && defined(__GNUC__) && !defined(__clang__) && __GNUC__ == 13
    return true;
#else
    return false;
#endif
}
DenseLu::DenseLu(std::vector<double> matrix,bool reference):n_(static_cast<std::size_t>(std::sqrt(matrix.size()))),original_(matrix),a_(std::move(matrix)),pivots_(n_),reference_(reference) {
    TimingScope timing(reference_?TimingPhase::reference_lu_factorization:TimingPhase::dtl_lu_factorization);
    if(!n_||n_*n_!=a_.size()) throw Error(ExitCode::numerical,"Dense LU requires a nonempty square matrix");
    prepare_residual_patterns();
#if AIOI_ARM_LU_INTRINSICS
    const bool sparse_reference=reference_ && arm_lu_mode(n_)!=ArmLuMode::off &&
        residual_patterns_.size()==n_ && residual_differences_.size()<=16*n_ &&
        std::all_of(residual_patterns_.begin(),residual_patterns_.end(),
            [](const RowPattern& row) {return row.usable && row.common==0.;});
#endif
    const std::size_t panel_width=!reference_ && n_>=511 ? 32 : n_;
#if AIOI_NATIVE_AVX20_ENABLED
    const bool vector_panels=panel_width<n_ && dense_avx::available_512();
#endif
    const auto update=[](double* row,const double* pivot,double multiplier,std::size_t first,std::size_t last) {
        for(std::size_t j=first;j<last;++j) row[j]-=multiplier*pivot[j];
    };
    for(std::size_t begin=0;begin<n_;begin+=panel_width) {
        const auto end=std::min(begin+panel_width,n_);
        for(std::size_t k=begin;k<end;++k) {
            std::size_t pivot=k;
            for(std::size_t i=k+1;i<n_;++i) if(std::abs(a_[i*n_+k])>std::abs(a_[pivot*n_+k])) pivot=i;
            if(std::abs(a_[pivot*n_+k])<1e-14) throw Error(ExitCode::numerical,"Singular branching-process linear system");
            pivots_[k]=pivot;
            auto* pivot_row=a_.data()+k*n_;
            if(pivot!=k) std::swap_ranges(pivot_row,pivot_row+n_,a_.data()+pivot*n_);
            // The pivot search sees the updated panel. Replay its deferred
            // columns on the selected row in the original elimination order.
            if(end<n_) for(std::size_t p=begin;p<k;++p)
                update(pivot_row,a_.data()+p*n_,pivot_row[p],end,n_);
#if AIOI_ARM_LU_INTRINSICS
            // A negative zero multiplied by any of these coefficients
            // is positive zero. Subtracting it leaves even signed zeros unchanged.
            const bool negative_zero_is_identity=sparse_reference &&
                std::all_of(pivot_row+k+1,pivot_row+end,[](double value) {
                    return std::isfinite(value) && std::signbit(value);
                });
#endif
            for(std::size_t i=k+1;i<n_;++i) {
                auto* row=a_.data()+i*n_;
                const double multiplier=row[k]/=pivot_row[k];
#if AIOI_ARM_LU_INTRINSICS
                if(negative_zero_is_identity && multiplier==0. && std::signbit(multiplier)) continue;
#endif
                update(row,pivot_row,multiplier,k+1,end);
            }
        }
        // Finalize the trailing rows while each row is resident in cache.
        // Their multipliers follow any row swaps within the panel.
        if(end<n_) for(std::size_t i=end;i<n_;++i) {
            auto* row=a_.data()+i*n_;
#if AIOI_NATIVE_AVX20_ENABLED
            if(vector_panels) {
                dense_avx::update_lu_panel(row,a_.data(),n_,begin,end);
                continue;
            }
#endif
            for(std::size_t p=begin;p<end;++p) update(row,a_.data()+p*n_,row[p],end,n_);
        }
    }
    index_sparse_factors();
}

void DenseLu::index_sparse_factors() {
    if(!reference_ || n_<511 || MemoryBudget::current()) return;
    // Dense pivoting still builds the reference factors. Use a bounded index
    // only when little fill occurred. The ordered residual check uses A.
    const auto max_entries=16*n_;
    std::vector<Factor> factors;
    std::vector<FactorRow> rows;
    rows.reserve(n_+1);
    for(std::size_t i=0;i<n_;++i) {
        FactorRow row{factors.size(),0};
        for(std::size_t j=0;j<n_;++j) {
            const double coefficient=a_[i*n_+j];
            if(!std::isfinite(coefficient)) return;
            if(i==j) row.diagonal=factors.size();
            else if(coefficient!=0.) {
                if(factors.size()==max_entries) return;
                factors.push_back({j,coefficient});
            }
        }
        rows.push_back(row);
    }
    rows.push_back({factors.size(),factors.size()});
    nonzero_factors_=std::move(factors);
    factor_rows_=std::move(rows);
}

void DenseLu::substitute_sparse(std::vector<double>& tile,bool backward) const {
    for(std::size_t offset=0;offset<n_;++offset) {
        const auto i=backward?n_-1-offset:offset;
        const auto& row=factor_rows_[i];
        const auto first=backward?row.diagonal:row.begin;
        const auto last=backward?factor_rows_[i+1].begin:row.diagonal;
        auto* rhs=tile.data()+i*tile_width;
        for(std::size_t k=first;k<last;++k) {
            const auto [j,coefficient]=nonzero_factors_[k];
            const auto* solved=tile.data()+j*tile_width;
            for(std::size_t r=0;r<tile_width;++r) rhs[r]-=coefficient*solved[r];
        }
        if(backward) for(std::size_t r=0;r<tile_width;++r) rhs[r]/=a_[i*n_+i];
    }
    // Omitting products by zero assumes finite operands.
    if(!std::all_of(tile.begin(),tile.end(),[](double value) {return std::isfinite(value);}))
        throw Error(ExitCode::numerical,"Nonfinite independent batched LU substitution");
}

void DenseLu::prepare_residual_patterns() {
    // These bounds are part of the error estimate in screen_residual.
    if (!reference_ || n_ < 256 || n_ > 8192 || MemoryBudget::current() ||
        !std::numeric_limits<double>::is_iec559 || std::fegetround() != FE_TONEAREST)
        return;
#if defined(__FAST_MATH__) || defined(_M_FP_FAST)
    return;
#endif
    std::vector<RowPattern> patterns(n_);
    constexpr std::size_t budget = 8u << 20;
    const std::size_t max_differences = (budget - patterns.size() * sizeof(RowPattern)) / sizeof(Difference);
    std::size_t total = 0, usable = 0;
    for (std::size_t i = 0; i < n_; ++i) {
        const double* row = original_.data() + i * n_;
        auto& pattern = patterns[i];
        // Majority vote leaves the repeated coefficient when it occurs in at least 7/8 of the row.
        std::size_t votes = 0;
        for (std::size_t j = 0; j < n_; ++j) {
            const double coefficient = row[j];
            if (!std::isfinite(coefficient) || std::abs(coefficient) > 4.)
                return;
            if (!votes)
                pattern.common = coefficient;
            if (coefficient == pattern.common)
                ++votes;
            else
                --votes;
        }
        const auto same = static_cast<std::size_t>(std::count(row, row + n_, pattern.common));
        pattern.count = n_ - same;
        if (pattern.count > n_ / 8)
            continue;
        if (pattern.count > max_differences - total)
            return;
        pattern.first = total;
        pattern.usable = true;
        total += pattern.count;
        ++usable;
    }
    if (usable < n_ - n_ / 4)
        return;

    std::vector<Difference> differences;
    differences.reserve(total);
    for (std::size_t i = 0; i < n_; ++i) {
        const auto& pattern = patterns[i];
        if (!pattern.usable)
            continue;
        for (std::size_t j = 0; j < n_; ++j) {
            const double coefficient = original_[i * n_ + j];
            if (coefficient != pattern.common)
                differences.push_back({j, coefficient - pattern.common,
                                        std::abs(coefficient) + std::abs(pattern.common)});
        }
    }
    exact_sparse_residual_=std::all_of(patterns.begin(),patterns.end(),[](const RowPattern& row) {
        return row.usable && row.common==0.;
    });
    residual_patterns_ = std::move(patterns);
    residual_differences_ = std::move(differences);
}

bool DenseLu::screen_residual(const std::vector<double> &tile, const std::vector<double> &source,
                              const std::array<double, tile_width> &norm, std::size_t width,
                              std::vector<std::size_t> &pending) const {
    if (residual_patterns_.empty() || std::fegetround() != FE_TONEAREST)
        return false;
    std::array<double, tile_width> sums{}, magnitudes{};
    for (std::size_t j = 0; j < n_; ++j)
        for (std::size_t r = 0; r < width; ++r) {
            const auto x = tile[j * tile_width + r], b = source[j * tile_width + r];
            if (!std::isfinite(x) || !std::isfinite(b) || std::abs(x) > 1e50 || std::abs(b) > 1e50)
                return false;
            sums[r] += x;
            magnitudes[r] += std::abs(x);
        }
    // Each grouped product and its mass have at most 2*n+4 rounding steps per term.
    // The slack covers both grouped and ordered products. The absolute allowance
    // covers subnormal flushing within the guarded coefficient and RHS ranges.
    const double slack = 32. * static_cast<double>(n_ + 2) * std::numeric_limits<double>::epsilon();
    for (std::size_t i = 0; i < n_; ++i) {
        const auto &row = residual_patterns_[i];
        if (!row.usable) {
            pending.push_back(i);
            continue;
        }
        std::array<double, tile_width> product{}, mass{};
        for (std::size_t r = 0; r < width; ++r) {
            product[r] = row.common * sums[r];
            mass[r] = std::abs(row.common) * magnitudes[r];
        }
        for (std::size_t k = row.first; k < row.first + row.count; ++k) {
            const auto &change = residual_differences_[k];
            for (std::size_t r = 0; r < width; ++r) {
                const double x = tile[change.column * tile_width + r];
                product[r] += change.delta * x;
                mass[r] += change.magnitude * std::abs(x);
            }
        }
        for (std::size_t r = 0; r < width; ++r) {
            const auto threshold = 1e-10 * std::max(norm[r], 1e-100);
            // Bound rounding in both products, including the reduction with
            // predominating coefficient factored out. Keep an extra factor
            // of two between the enclosure and the dense test's acceptance.
            const auto radius = slack * mass[r] + 1e-200;
            if (!(std::abs(product[r] - source[i * tile_width + r]) + radius < .5 * threshold)) {
                pending.push_back(i);
                break;
            }
        }
    }
    return pending.size() <= n_ / 2;
}

std::vector<double> DenseLu::substitute(std::vector<double> b) const {
    if(b.size()!=n_) throw Error(ExitCode::numerical,"Dense LU right-hand-side size mismatch");
    {TimingScope phase(reference_?TimingPhase::reference_lu_pivots:TimingPhase::dtl_lu_pivots);
    for(std::size_t k=0;k<n_;++k) if(pivots_[k]!=k) std::swap(b[k],b[pivots_[k]]);}
    {TimingScope phase(reference_?TimingPhase::reference_lu_forward:TimingPhase::dtl_lu_forward);
    for(std::size_t i=0;i<n_;++i) for(std::size_t j=0;j<i;++j) b[i]-=a_[i*n_+j]*b[j];}
    {TimingScope phase(reference_?TimingPhase::reference_lu_backward:TimingPhase::dtl_lu_backward);
    for(std::size_t i=n_;i-->0;) {for(std::size_t j=i+1;j<n_;++j) b[i]-=a_[i*n_+j]*b[j];b[i]/=a_[i*n_+i];}}
    return b;
}
std::vector<double> DenseLu::solve(std::vector<double> b) const {
    TimingScope timing(TimingPhase::dtl_dense_solve);
    const auto source=b;
    b=substitute(std::move(b));
    double norm=0,solve_residual=0;
    {TimingScope phase(reference_?TimingPhase::reference_lu_residual:TimingPhase::dtl_lu_residual);
    for(std::size_t i=0;i<n_;++i) {double value=0;for(std::size_t j=0;j<n_;++j) value+=original_[i*n_+j]*b[j];solve_residual=std::max(solve_residual,std::abs(value-source[i]));norm=std::max(norm,std::abs(source[i]));}
    if(solve_residual>1e-10*std::max(norm,1e-100)) throw Error(ExitCode::numerical,"Branching-process linear solve residual exceeds tolerance");}
    return b;
}
std::vector<double> DenseLu::positive_witness(double margin) const {
    TimingScope timing(TimingPhase::dtl_dense_solve);
    if(!(margin>0&&margin<1&&std::isfinite(margin)))
        throw Error(ExitCode::numerical,"Invalid mean-progeny certificate margin");
    auto h=substitute(std::vector<double>(n_,1));
    certify_positive_witness(h,margin);
    return h;
}
void DenseLu::certify_positive_witness(const std::vector<double>& h,double margin) const {
    if(h.size()!=n_||!(margin>0&&margin<1&&std::isfinite(margin)))
        throw Error(ExitCode::numerical,"Invalid mean-progeny witness size or margin");
    for(double value:h) if(!(value>0&&std::isfinite(value)))
        throw Error(ExitCode::numerical,"Mean-progeny solve has no finite positive witness");
    TimingScope residual(reference_?TimingPhase::reference_lu_residual:TimingPhase::dtl_lu_residual);
    const auto upper=[](double value) {return std::nextafter(value,std::numeric_limits<double>::infinity());};
    const double limit=std::nextafter(1-margin,-std::numeric_limits<double>::infinity());
    for(std::size_t i=0;i<n_;++i) {
        const double diagonal=original_[i*n_+i];
        if(!(diagonal>0&&diagonal<=1))
            throw Error(ExitCode::numerical,"Mean-progeny certificate requires A=I-M with M nonnegative");
        // Recover an upper enclosure of M_ii from the rounded A_ii=1-M_ii.
        // The absolute epsilon covers that stored subtraction's rounding;
        // directed bounds also cover each subsequent positive operation.
        const double diagonal_term=upper(upper(upper(1-diagonal)+std::numeric_limits<double>::epsilon())*h[i]);
        double mh=diagonal_term;
        for(std::size_t j=0;j<n_;++j) if(j!=i) {
            const double coefficient=-original_[i*n_+j];
            if(!(coefficient>=0&&std::isfinite(coefficient)))
                throw Error(ExitCode::numerical,"Mean-progeny certificate requires nonnegative couplings");
            if(coefficient>0) mh=upper(mh+upper(coefficient*h[j]));
        }
        // Collatz's positive-vector criterion suffices for rho(M)<1.
        // A large valid h need not satisfy a unit-RHS absolute residual:
        // cancellation there was falsely rejecting subcritical final fits.
        if(upper(mh/h[i])<limit) continue;
        // Near the margin, use extended precision when available and bound
        // short blocks. A balanced sum has logarithmic rounding depth.
        const auto wide_upper=[](long double value) {
            return std::nextafter(value,std::numeric_limits<long double>::infinity());
        };
        const auto enclosed_sum=[&](const auto& sum,std::size_t first,std::size_t last)->long double {
            if(last-first>8) {
                const auto middle=first+(last-first)/2;
                return wide_upper(sum(sum,first,middle)+sum(sum,middle,last));
            }
            long double subtotal=0;
            for(std::size_t j=first;j<last;++j) if(j!=i) {
                const long double coefficient=-original_[i*n_+j];
                if(coefficient>0) subtotal=wide_upper(subtotal+wide_upper(coefficient*h[j]));
            }
            return subtotal;
        };
        const auto self=wide_upper(wide_upper(1.L-diagonal)+std::numeric_limits<double>::epsilon());
        const auto tight=wide_upper(wide_upper(self*h[i])+enclosed_sum(enclosed_sum,0,n_));
        if(!(wide_upper(tight/h[i])<limit))
            throw Error(ExitCode::numerical,"Mean-progeny positive witness cannot certify the subcritical margin");
    }
}
DenseLu::Columns DenseLu::solve_many(const Columns& rhs,std::span<const std::size_t> segment_ends) const {
    return solve_columns<false>(rhs,nullptr,segment_ends);
}
DenseLu::Columns DenseLu::solve_leaf_columns(const Columns& rhs,Columns& products) const {
    if(rhs.size()<2 || rhs.size()%tile_width==1) throw Error(ExitCode::numerical,"Expected only batched leaf columns");
    Columns captured(rhs.size(),std::vector<double>(n_));
    auto solved=solve_columns<true>(rhs,&captured);
    products=std::move(captured);
    return solved;
}
void DenseLu::check_leaf_residual(const std::vector<double>& source,const std::vector<double>& product) {
    if(source.empty() || source.size()!=product.size()) throw Error(ExitCode::numerical,"Invalid independent leaf RHS");
    double norm=0,residual=0;
    for(std::size_t i=0;i<source.size();++i) {
        if(!std::isfinite(source[i]) || !std::isfinite(product[i])) throw Error(ExitCode::numerical,"Nonfinite independent leaf residual");
        norm=std::max(norm,std::abs(source[i]));
        residual=std::max(residual,std::abs(product[i]-source[i]));
    }
    if(residual>1e-10*std::max(norm,1e-100)) throw Error(ExitCode::numerical,"Branching-process linear solve residual exceeds tolerance");
}
template<bool capture>
DenseLu::Columns DenseLu::solve_columns(const Columns& rhs,Columns* products,
                                       std::span<const std::size_t> segment_ends) const {
    if(!reference_) unsupported("Batched LU is an independent reference-only policy");
    std::vector<std::vector<double>> results(rhs.size());
    for(const auto& row:rhs) if(row.size()!=n_) throw Error(ExitCode::numerical,"Dense LU right-hand-side size mismatch");
    using Norm = std::array<double, tile_width>;
#if AIOI_ARM_LU_INTRINSICS
    const auto arm=arm_lu_mode(n_);
#endif
    auto prepare = [&](std::size_t start,std::size_t width,std::vector<double>& tile,
                       std::vector<double>& source,Norm& norm) {
        timing_count(TimingCounter::reference_lu_batches);timing_count(TimingCounter::reference_lu_batched_rhs,width);
        timing_max(TimingCounter::reference_lu_max_batch_width,width);
        {TimingScope phase(TimingPhase::reference_lu_batch_pack);
        tile.assign(n_*tile_width,0);source.assign(n_*tile_width,0);
        for(std::size_t i=0;i<n_;++i) for(std::size_t r=0;r<width;++r) {
            source[i*tile_width+r]=tile[i*tile_width+r]=rhs[start+r][i];norm[r]=std::max(norm[r],std::abs(rhs[start+r][i]));
        }}
        {TimingScope phase(TimingPhase::reference_lu_pivots);
        for(std::size_t k=0;k<n_;++k) if(pivots_[k]!=k) for(std::size_t r=0;r<tile_width;++r) std::swap(tile[k*tile_width+r],tile[pivots_[k]*tile_width+r]);}
        {TimingScope phase(TimingPhase::reference_lu_forward);
        if(!factor_rows_.empty()) {
            substitute_sparse(tile,false);
            return;
        }
        // Independent rows share completed RHS loads over their common prefix.
        // Within each row j still increases exactly as in scalar substitution.
        // Finish the intra-block dependencies before publishing each row.
        constexpr std::size_t forward_rows=4;
#if AIOI_ARM_LU_INTRINSICS
        static_assert(tile_width==8);
        std::vector<double> certified;
        if(arm!=ArmLuMode::off) {
            if(arm==ArmLuMode::on) {
                forward_arm(a_.data(),n_,tile.data());
                return;
            }
            certified=tile;
            forward_arm(a_.data(),n_,certified.data());
        }
#endif
#if AIOI_NATIVE_AVX20_ENABLED
        // Eight independent RHS lanes fill one AVX-512 vector on larger species matrices.
        if (n_ >= 1024 && dense_avx::available_512())
            dense_avx::forward_512(a_.data(), n_, tile.data());
        else if (dense_avx::available())
            dense_avx::forward(a_.data(), n_, tile.data());
        else
#endif
        for(std::size_t begin=0;begin<n_;begin+=forward_rows) {
            const auto count=std::min(forward_rows,n_-begin);
            std::array<std::array<double,tile_width>,forward_rows> rows;
            for(std::size_t row=0;row<count;++row) std::copy_n(tile.data()+(begin+row)*tile_width,tile_width,rows[row].begin());
            for(std::size_t j=0;j<begin;++j) for(std::size_t row=0;row<count;++row) {
                const auto coefficient=a_[(begin+row)*n_+j];
                for(std::size_t r=0;r<tile_width;++r) rows[row][r]-=coefficient*tile[j*tile_width+r];
            }
            for(std::size_t row=0;row<count;++row) {
                const auto i=begin+row;
                for(std::size_t j=begin;j<i;++j) {
                    const auto coefficient=a_[i*n_+j];
                    for(std::size_t r=0;r<tile_width;++r) rows[row][r]-=coefficient*tile[j*tile_width+r];
                }
                std::copy(rows[row].begin(),rows[row].end(),tile.data()+i*tile_width);
            }
        }
#if AIOI_ARM_LU_INTRINSICS
        if(!certified.empty() && std::memcmp(certified.data(),tile.data(),tile.size()*sizeof(double)))
            throw Error(ExitCode::numerical,"Arm dense LU forward differs from scalar arithmetic");
#endif
        }
    };
    auto backward = [&](std::vector<double>& tile) {
        {TimingScope phase(TimingPhase::reference_lu_backward);
        if(!factor_rows_.empty()) {
            substitute_sparse(tile,true);
            return;
        }
#if AIOI_ARM_LU_INTRINSICS
        std::vector<double> certified;
        if(arm!=ArmLuMode::off) {
            if(arm==ArmLuMode::on) {
                backward_arm(a_.data(),n_,tile.data());
                return;
            }
            certified=tile;
            backward_arm(a_.data(),n_,certified.data());
        }
#endif
#if AIOI_NATIVE_AVX20_ENABLED
        if(dense_avx::available()) dense_avx::backward(a_.data(),n_,tile.data());
        else
#endif
        for(std::size_t i=n_;i-->0;) {
            std::array<double,tile_width> row;
            std::copy_n(tile.data()+i*tile_width,tile_width,row.begin());
            for(std::size_t j=i+1;j<n_;++j) {
                const auto coefficient=a_[i*n_+j];
                for(std::size_t r=0;r<tile_width;++r) row[r]-=coefficient*tile[j*tile_width+r];
            }
            for(std::size_t r=0;r<tile_width;++r) row[r]/=a_[i*n_+i];
            std::copy(row.begin(),row.end(),tile.data()+i*tile_width);
        }
#if AIOI_ARM_LU_INTRINSICS
        if(!certified.empty() && std::memcmp(certified.data(),tile.data(),tile.size()*sizeof(double)))
            throw Error(ExitCode::numerical,"Arm dense LU backward differs from scalar arithmetic");
#endif
        }
    };
    auto finish = [&](std::size_t start,std::size_t width,std::vector<double>& tile,
                      std::vector<double>& source,const Norm& norm) {
        Norm residual{};
        {TimingScope phase(TimingPhase::reference_lu_residual);
#if AIOI_ARM_LU_INTRINSICS
        if(exact_sparse_residual_ && !factor_rows_.empty() && arm!=ArmLuMode::off) {
            // The sparse substitution has checked that all solved values are
            // finite. Reduce the nonzero original coefficients in column order.
            // An omitted zero product affects at most the sign of a zero sum.
            for(std::size_t i=0;i<n_;++i) {
                const auto& row=residual_patterns_[i];
                Norm value{};
                for(std::size_t k=row.first;k<row.first+row.count;++k) {
                    const auto& entry=residual_differences_[k];
                    for(std::size_t r=0;r<tile_width;++r)
                        value[r]+=entry.delta*tile[entry.column*tile_width+r];
                }
                if(arm==ArmLuMode::audit) {
                    Norm dense{};
                    for(std::size_t j=0;j<n_;++j) for(std::size_t r=0;r<tile_width;++r)
                        dense[r]+=original_[i*n_+j]*tile[j*tile_width+r];
                    if(dense!=value) throw Error(ExitCode::numerical,"Sparse original residual product differs from dense order");
                }
                for(std::size_t r=0;r<width;++r) {
                    const auto observed=source[i*tile_width+r];
                    if(!std::isfinite(value[r]) || !std::isfinite(observed))
                        throw Error(ExitCode::numerical,"Nonfinite independent sparse residual");
                    if constexpr(capture) (*products)[start+r][i]=value[r];
                    residual[r]=std::max(residual[r],std::abs(value[r]-observed));
                }
            }
        } else
#endif
        {
        // Retain the j order of each dot product; adjacent rows share RHS
        // loads, while their independent accumulators remain in local storage.
        bool screened=false;
        if constexpr(!capture) {
            std::vector<std::size_t> pending;
            screened=screen_residual(tile,source,norm,width,pending);
            if(screened) for(const auto i:pending) {
                std::array<double,tile_width> value{};
                for(std::size_t j=0;j<n_;++j) {
                    const auto coefficient=original_[i*n_+j];
                    for(std::size_t r=0;r<tile_width;++r) value[r]+=coefficient*tile[j*tile_width+r];
                }
                for(std::size_t r=0;r<width;++r) residual[r]=std::max(residual[r],std::abs(value[r]-source[i*tile_width+r]));
            }
        }
#if AIOI_NATIVE_AVX20_ENABLED
        constexpr std::size_t residual_rows=6;
#else
        constexpr std::size_t residual_rows=4;
#endif
        if(!screened) for(std::size_t begin=0;begin<n_;begin+=residual_rows) {
            const auto count=std::min(residual_rows,n_-begin);
            std::array<std::array<double,tile_width>,residual_rows> value{};
#if AIOI_NATIVE_AVX20_ENABLED
            static_assert(tile_width==8);
            if(count==residual_rows && dense_avx::available())
                dense_avx::products<residual_rows>(original_.data()+begin*n_,n_,tile.data(),value);
            else
#endif
            for(std::size_t j=0;j<n_;++j) {
                for(std::size_t row=0;row<count;++row) {
                    const auto coefficient=original_[(begin+row)*n_+j];
                    for(std::size_t r=0;r<tile_width;++r) value[row][r]+=coefficient*tile[j*tile_width+r];
                }
            }
            for(std::size_t row=0;row<count;++row) for(std::size_t r=0;r<width;++r) {
                const auto observed=source[(begin+row)*tile_width+r];
                if constexpr(capture) {
                    if(!std::isfinite(value[row][r]) || !std::isfinite(observed))
                        throw Error(ExitCode::numerical,"Nonfinite independent leaf residual");
                    (*products)[start+r][begin+row]=value[row][r];
                }
                residual[r]=std::max(residual[r],std::abs(value[row][r]-observed));
            }
        }
        }
        // Never replace per-column relative residuals with a pooled/global norm.
        for(std::size_t r=0;r<width;++r) if(residual[r]>1e-10*std::max(norm[r],1e-100)) throw Error(ExitCode::numerical,"Branching-process linear solve residual exceeds tolerance");}
        {TimingScope phase(TimingPhase::reference_lu_batch_pack);
        for(std::size_t r=0;r<width;++r) {std::vector<double> column(n_);for(std::size_t i=0;i<n_;++i) column[i]=tile[i*tile_width+r];results[start+r]=std::move(column);}}
    };
    struct Tile {std::size_t start,width;};
    std::vector<Tile> grouped;
    if(!segment_ends.empty()) {
        std::size_t start=0;
        for(auto end:segment_ends) {
            if(end<=start || end>rhs.size())
                throw Error(ExitCode::numerical,"Invalid grouped dense solve boundaries");
            for(;start<end;) {
                const auto width=std::min(tile_width,end-start);
                grouped.push_back({start,width});
                start+=width;
            }
        }
        if(start!=rhs.size()) throw Error(ExitCode::numerical,"Incomplete grouped dense solve boundaries");
    }
    auto tile_solve = [&](std::size_t index,std::vector<double>& tile,std::vector<double>& source) {
        const auto [start,width]=grouped.empty()?
            Tile{index*tile_width,std::min(tile_width,rhs.size()-index*tile_width)}:grouped[index];
        if(width==1) {results[start]=solve(rhs[start]);return;}
        TimingScope solve_timing(TimingPhase::dtl_dense_solve);
        Norm norm{};
        prepare(start,width,tile,source,norm);
        backward(tile);
        finish(start,width,tile,source,norm);
    };
    const auto count=grouped.empty()?(rhs.size()+tile_width-1)/tile_width:grouped.size();
    const auto lanes=std::min<std::size_t>(count,verification_workers);
    if(lanes<=1) {
        std::size_t i=0;
#if AIOI_NATIVE_AVX20_ENABLED
        if (grouped.empty() && factor_rows_.empty() && n_ >= 1024 && rhs.size() >= 2*tile_width &&
            !MemoryBudget::current() && dense_avx::use_paired_backward()) {
            std::vector<double> peer,peer_source;
            for (;(i+2)*tile_width <= rhs.size();i+=2) {
                TimingScope solve_timing(TimingPhase::dtl_dense_solve);
                Norm first{}, second{};
                prepare(i*tile_width,tile_width,tile_,source_,first);
                prepare((i+1)*tile_width,tile_width,peer,peer_source,second);
                {
                    TimingScope phase(TimingPhase::reference_lu_backward);
                    dense_avx::backward_pair(a_.data(),n_,tile_.data(),peer.data());
                }
                finish(i*tile_width,tile_width,tile_,source_,first);
                finish((i+1)*tile_width,tile_width,peer,peer_source,second);
            }
        }
#endif
        for(;i<count;++i) tile_solve(i,tile_,source_);
        return results;
    }
    // Final verification alone enables this scope. Each matrix is immutable.
    // Finish all writes and propagate the first failing original-order tile.
    auto* session=TimingSession::current();
    std::vector<TimingSession::WorkerMetrics> metrics(lanes-1);
    std::vector<std::exception_ptr> failures(count);
    auto run=[&](std::size_t lane,std::vector<double>& tile,std::vector<double>& source) {
        for(std::size_t i=lane;i<count;i+=lanes) {
            try { tile_solve(i,tile,source); }
            catch(...) { failures[i]=std::current_exception(); }
        }
    };
    std::vector<std::jthread> pool;
    for(std::size_t lane=1;lane<lanes;++lane) {
        pool.emplace_back([&,lane] {
            TimingSession local(session!=nullptr);
            std::vector<double> tile,source;
            run(lane,tile,source);
            if(session) metrics[lane-1]=local.worker_metrics();
        });
    }
    run(0,tile_,source_);
    pool.clear();
    if(session) for(const auto& metric:metrics) session->merge_worker(metric,static_cast<unsigned>(lanes));
    for(const auto& failure:failures) if(failure) std::rethrow_exception(failure);
    return results;
}
std::size_t DenseLu::working_memory_bytes() const {
    return sizeof(*this) + factor_rows_.capacity() * sizeof(FactorRow) +
           nonzero_factors_.capacity() * sizeof(Factor) + residual_patterns_.capacity() * sizeof(RowPattern) +
           residual_differences_.capacity() * sizeof(Difference) + pivots_.capacity() * sizeof(std::size_t) +
           (original_.capacity() + a_.capacity() + tile_.capacity() + source_.capacity()) * sizeof(double);
}
}
