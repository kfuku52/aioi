#include "aioi/detail/tree_transfer_solve.hpp"
#include "aioi/error.hpp"
#include <cfloat>
#include <cstdint>
#include <cstring>
#include <cstdlib>
#include <string_view>
#include "aioi/timing.hpp"
#include "aioi/memory.hpp"
#include <algorithm>
#include <array>
#include <bit>
#include <span>
#include <cmath>
#include <limits>
#include <new>

#if defined(__linux__) && defined(__GNUC__) && !defined(__clang__) && defined(__x86_64__) && \
    defined(__SSE2_MATH__) && FLT_EVAL_METHOD == 0 && FLT_RADIX == 2 && \
    DBL_MANT_DIG == 53 && DBL_MAX_EXP == 1024 && LDBL_MANT_DIG == 64 && \
    LDBL_MAX_EXP == 16384 && __SIZEOF_LONG_DOUBLE__ == 16 && \
    defined(NDEBUG) && defined(__OPTIMIZE__) && !defined(__FAST_MATH__)
#define AIOI_X86_NOMINAL_RESIDUAL 1
#endif

#if defined(__linux__) && defined(__aarch64__) && defined(__GNUC__) && !defined(__clang__) && __GNUC__ == 13 && \
    FLT_EVAL_METHOD == 0 && FLT_RADIX == 2 && LDBL_MANT_DIG == 113 && DBL_MANT_DIG == 53 && \
    __BYTE_ORDER__ == __ORDER_LITTLE_ENDIAN__ && \
    defined(NDEBUG) && defined(__OPTIMIZE__) && !defined(__FAST_MATH__)
#include <arm_neon.h>
#define AIOI_ARM_DD_TRANSFER 1
#endif

namespace aioi::detail {
namespace {
void finite(long double value) {
    if(!std::isfinite(value)) throw Error(ExitCode::numerical,"Nonfinite tree-transfer elimination value");
}
}
TreeTransferSolve::TreeTransferSolve(const Tree& tree,std::vector<double> diagonal,
    std::vector<double> left,std::vector<double> right,std::vector<double> recipient,bool process_certificate):
    size_(tree.nodes.size()),root_(tree.root),
    diagonal_(std::move(diagonal)),left_(std::move(left)),right_(std::move(right)),recipient_(std::move(recipient)),
    total_gain_(size_),node_gain_(size_),left_gain_(size_),right_gain_(size_),denominator_(size_,1) {
    if(!size_||root_>=size_||diagonal_.size()!=size_||left_.size()!=size_||right_.size()!=size_||recipient_.size()!=size_)
        throw Error(ExitCode::numerical,"Tree-transfer system shape mismatch");
    // Validation/certification need the checked node layout only during setup.
    // Retain compact branch-free leaf/fork sweeps for repeated RHS solves.
    std::vector<NodeId> order_,left_child_(size_,size_),right_child_(size_,size_);
    std::vector<NodeId> stack{root_};std::vector<bool> seen(size_,false);
    while(!stack.empty()) {
        const auto id=stack.back();stack.pop_back();
        if(id>=size_||seen[id]) throw Error(ExitCode::numerical,"Tree-transfer system requires a connected tree");
        seen[id]=true;order_.push_back(id);const auto& children=tree.nodes[id].children;
        if(!children.empty()) {
            if(children.size()!=2) unsupported("Tree-transfer elimination requires a binary species tree");
            left_child_[id]=children[0];right_child_[id]=children[1];
            stack.push_back(children[1]);stack.push_back(children[0]);
        }
    }
    if(order_.size()!=size_) throw Error(ExitCode::numerical,"Tree-transfer system contains unreachable nodes");
    std::reverse(order_.begin(),order_.end());
    for(auto id:order_) {
        const auto a=static_cast<long double>(diagonal_[id]);
        if(process_certificate&&a<=0) invalid("Undated DTL mean-progeny system is not subcritical (nonpositive diagonal)");
        if(!(a>1e-14)) throw Error(ExitCode::numerical,"Nonpositive tree-transfer elimination diagonal");
        for(auto value:{a,static_cast<long double>(left_[id]),static_cast<long double>(right_[id]),static_cast<long double>(recipient_[id])}) finite(value);
        if(left_[id]<0||right_[id]<0||recipient_[id]<0) throw Error(ExitCode::numerical,"Tree-transfer elimination requires nonnegative couplings");
        if(left_child_[id]==size_) node_gain_[id]=total_gain_[id]=recipient_[id]/a;
        else {
            const auto l=left_child_[id],r=right_child_[id];
            const auto denominator=1-total_gain_[l]*total_gain_[r];
            if(process_certificate&&denominator<=-1e-12&&provably_non_m_matrix(order_,left_child_,right_child_)) invalid("Undated DTL mean-progeny system is not subcritical (interval-certified negative sibling pivot)");
            if(!(denominator>1e-14)) throw Error(ExitCode::numerical,"Nonpositive tree-transfer sibling pivot");
            denominator_[id]=denominator;
            left_gain_[id]=total_gain_[l]*(1+total_gain_[r])/denominator;
            right_gain_[id]=total_gain_[r]*(1+total_gain_[l])/denominator;
            node_gain_[id]=(recipient_[id]+left_[id]*node_gain_[l]*(1+right_gain_[id])+
                right_[id]*node_gain_[r]*(1+left_gain_[id]))/a;
            total_gain_[id]=node_gain_[id]+left_gain_[id]+right_gain_[id];
        }
        finite(total_gain_[id]);finite(node_gain_[id]);
    }
    leaves_.reserve((size_+1)/2);forks_.reserve(size_/2);
    for(auto id:order_) {
        if(left_child_[id]==size_) leaves_.push_back(id);
        else {
            const auto l=left_child_[id],r=right_child_[id];
            const bool left_leaf=left_child_[l]==size_,right_leaf=left_child_[r]==size_;
            bool symmetric_cherry=false;
#if AIOI_X86_NOMINAL_RESIDUAL
            static_assert(sizeof(Fork)==4*sizeof(NodeId));
            symmetric_cherry=left_leaf && right_leaf &&
                std::bit_cast<std::uint64_t>(diagonal_[l])==std::bit_cast<std::uint64_t>(diagonal_[r]) &&
                std::bit_cast<std::uint64_t>(recipient_[l])==std::bit_cast<std::uint64_t>(recipient_[r]);
#endif
            forks_.push_back({id,l,r,left_leaf,right_leaf,symmetric_cherry});
            // These immutable multipliers are only used in the incoming pass
            // after factorization. Perform the same rounded addition once.
            left_gain_[id]=1+left_gain_[id];right_gain_[id]=1+right_gain_[id];
        }
    }
#if AIOI_X86_NOMINAL_RESIDUAL || AIOI_ARM_DD_TRANSFER
    const std::array columns{&diagonal_,&left_,&right_,&recipient_};
    for(std::size_t col=0;col<columns.size();++col) {
        // Use magnitude bits so factor setup under a different FP policy
        // cannot omit a coefficient from a later nearest-mode proof.
        std::uint64_t maximum=0;
        for(const auto value:*columns[col])
            maximum=std::max(maximum,std::bit_cast<std::uint64_t>(value)&std::uint64_t{0x7fffffffffffffffULL});
        residual_coefficients_[col]=std::bit_cast<double>(maximum);
    }
#endif
}
bool TreeTransferSolve::provably_non_m_matrix(const std::vector<NodeId>& order_,const std::vector<NodeId>& left_child_,const std::vector<NodeId>& right_child_) const {
    // Outward-rounded positive interval elimination. A certified nonpositive
    // sibling Schur pivot disproves the nonsingular M-matrix property. Borderline
    // or overflowing intervals remain inconclusive and use the dense oracle.
    struct Interval {long double lo,hi;};
    const auto down=[](long double x){return std::nextafter(x,-std::numeric_limits<long double>::infinity());};
    const auto up=[](long double x){return std::nextafter(x,std::numeric_limits<long double>::infinity());};
    const auto add=[&](Interval x,Interval y){return Interval{std::max(0.L,down(x.lo+y.lo)),up(x.hi+y.hi)};};
    const auto mul=[&](Interval x,Interval y){return Interval{std::max(0.L,down(x.lo*y.lo)),up(x.hi*y.hi)};};
    const auto div=[&](Interval x,Interval y){return Interval{std::max(0.L,down(x.lo/y.hi)),up(x.hi/y.lo)};};
    std::vector<Interval> total(size_),node(size_);const Interval one{1,1};
    for(auto id:order_) {
        if(!(diagonal_[id]>0)||left_[id]<0||right_[id]<0||recipient_[id]<0) return false;
        const Interval a{diagonal_[id],diagonal_[id]},c{recipient_[id],recipient_[id]};
        if(left_child_[id]==size_) node[id]=total[id]=div(c,a);
        else {
            const auto l=left_child_[id],r=right_child_[id];const auto product=mul(total[l],total[r]);
            const Interval denominator{down(1-product.hi),up(1-product.lo)};
            if(denominator.hi<=0) return true;
            if(!(denominator.lo>0)) return false;
            const auto lg=div(mul(total[l],add(one,total[r])),denominator),rg=div(mul(total[r],add(one,total[l])),denominator);
            const Interval left{left_[id],left_[id]},right{right_[id],right_[id]};
            node[id]=div(add(add(c,mul(mul(left,node[l]),add(one,rg))),mul(mul(right,node[r]),add(one,lg))),a);
            total[id]=add(add(node[id],lg),rg);
        }
        if(!std::isfinite(total[id].hi)) return false;
    }
    return false;
}
std::vector<double> TreeTransferSolve::solve(const std::vector<double>& source,double tolerance) const {
    if(source.size()!=size_||!(tolerance>0&&std::isfinite(tolerance)))
        throw Error(ExitCode::numerical,"Tree-transfer RHS size or tolerance mismatch");
    auto result=source;solve_inplace(result,tolerance);return result;
}
#if defined(__linux__) && defined(__aarch64__) && defined(__GNUC__) && FLT_RADIX == 2 && LDBL_MANT_DIG == 113 && DBL_MANT_DIG == 53 && defined(NDEBUG) && defined(__OPTIMIZE__) && !defined(__FAST_MATH__)
namespace {
// Bound the residual recomputed from the returned doubles. The binary64
// endpoints also enclose every possible rounded result of the ordinary
// binary128 verifier under the same rounding mode. Overlapping the tolerance
// boundary sends the entire RHS through that verifier.
bool normal_arm_fp_environment() noexcept {
    std::uint64_t fpcr=0;
    __asm__ volatile("mrs %0, fpcr" : "=r"(fpcr));
    // Disable the shortcut for directed rounding, traps, flushed inputs or
    // results, and alternative floating-point behavior.
    constexpr std::uint64_t special=(3ULL<<22)|(1ULL<<24)|(0x1fULL<<8)|(1ULL<<15)|3ULL;
    return (fpcr & special)==0;
}
struct ResidualRange { double lo,hi; };
struct ResidualBound {
    // For normal binary64 values this padding exceeds one ULP. The minimum
    // normal term also encloses rounding in the subnormal range.
    static double down(double x) noexcept {
        return x-(std::abs(x)*0x1p-51+std::numeric_limits<double>::min());
    }
    static double up(double x) noexcept {
        return x+(std::abs(x)*0x1p-51+std::numeric_limits<double>::min());
    }
    static ResidualRange add(ResidualRange a,ResidualRange b) noexcept {
        return {down(a.lo+b.lo),up(a.hi+b.hi)};
    }
    static ResidualRange sub(ResidualRange a,ResidualRange b) noexcept {
        return {down(a.lo-b.hi),up(a.hi-b.lo)};
    }
    static ResidualRange product(double c,ResidualRange b) noexcept {
        return {down(c*b.lo),up(c*b.hi)};
    }
};
}
bool TreeTransferSolve::residual_enclosed(const std::vector<double>& x,const std::vector<double>& rhs,double threshold) const {
    if(!(threshold>0 && std::isfinite(threshold))) return false;
    // Nonfinite bounds return to the established numerical check. A special zero
    // coefficient must not turn an infinite intermediate into a certified zero.
    // Elimination has finished with node_source_. The fallback residual and
    // the next RHS overwrite each element before using it. Store both
    // binary64 bounds in one dead binary128 slot using byte copies only.
    static_assert(sizeof(long double)==sizeof(ResidualRange));
    auto store=[&](NodeId id,ResidualRange value) {
        std::memcpy(&node_source_[id],&value,sizeof(value));
    };
    auto load=[&](NodeId id) {
        ResidualRange value;
        std::memcpy(&value,&node_source_[id],sizeof(value));
        return value;
    };
    for(auto id:leaves_) store(id,{x[id],x[id]});
    for(const auto& f:forks_) {
        auto subtotal=ResidualBound::add({x[f.id],x[f.id]},load(f.left));
        store(f.id,ResidualBound::add(subtotal,load(f.right)));
    }
    store(root_,{0,0});
    for(auto it=forks_.rbegin();it!=forks_.rend();++it) {
        const auto in=load(it->id);
        const auto left=ResidualBound::add(in,load(it->right));
        const auto right=ResidualBound::add(in,load(it->left));
        store(it->left,left);
        store(it->right,right);
    }
    auto diagonal_term=[&](NodeId id) {
        return ResidualBound::sub(ResidualBound::product(diagonal_[id],{x[id],x[id]}),
                                  ResidualBound::product(recipient_[id],load(id)));
    };
    const auto inside=[&](ResidualRange range,double original) {
        range=ResidualBound::sub(range,{original,original});
        return range.lo>=-threshold && range.hi<=threshold && range.lo<=range.hi;
    };
    for(auto id:leaves_) if(!inside(diagonal_term(id),rhs[id])) return false;
    for(const auto& f:forks_) {
        auto row=diagonal_term(f.id);
        row=ResidualBound::sub(row,ResidualBound::product(left_[f.id],{x[f.left],x[f.left]}));
        row=ResidualBound::sub(row,ResidualBound::product(right_[f.id],{x[f.right],x[f.right]}));
        if(!inside(row,rhs[f.id])) return false;
    }
    return true;
}
bool TreeTransferSolve::transposed_residual_enclosed(const std::vector<double>& x,
        const std::vector<double>& rhs,double threshold) const {
    if(!(threshold>0 && std::isfinite(threshold))) return false;
    // A^T weights each incomparable donor before summing. Elimination is
    // finished, so the same work arrays can hold the interval endpoints.
    const auto store=[](std::vector<long double>& values,NodeId id,ResidualRange value) {
        std::memcpy(&values[id],&value,sizeof(value));
    };
    const auto load=[](const std::vector<long double>& values,NodeId id) {
        ResidualRange value;
        std::memcpy(&value,&values[id],sizeof(value));
        return value;
    };
    auto& sums=node_source_;
    auto& parent_term=left_source_;
    const auto weighted=[&](NodeId id) {return ResidualBound::product(recipient_[id],{x[id],x[id]});};
    for(auto id:leaves_) store(sums,id,weighted(id));
    for(const auto& f:forks_) {
        const auto subtotal=ResidualBound::add(weighted(f.id),load(sums,f.left));
        store(sums,f.id,ResidualBound::add(subtotal,load(sums,f.right)));
    }
    store(sums,root_,{0.,0.});
    store(parent_term,root_,{0.,0.});
    const auto inside=[&](NodeId id) {
        auto row=ResidualBound::product(diagonal_[id],{x[id],x[id]});
        row=ResidualBound::sub(row,load(parent_term,id));
        row=ResidualBound::sub(row,load(sums,id));
        row=ResidualBound::sub(row,{rhs[id],rhs[id]});
        return row.lo>=-threshold && row.hi<=threshold && row.lo<=row.hi;
    };
    for(auto it=forks_.rbegin();it!=forks_.rend();++it) {
        const auto id=it->id,l=it->left,r=it->right;
        if(!inside(id)) return false;
        const auto incoming=load(sums,id);
        const auto for_left=ResidualBound::add(incoming,load(sums,r));
        const auto for_right=ResidualBound::add(incoming,load(sums,l));
        store(sums,l,for_left);
        store(sums,r,for_right);
        store(parent_term,l,ResidualBound::product(left_[id],{x[id],x[id]}));
        store(parent_term,r,ResidualBound::product(right_[id],{x[id],x[id]}));
    }
    return std::ranges::all_of(leaves_,inside);
}
#endif
#if AIOI_X86_NOMINAL_RESIDUAL
namespace {
bool normal_residual_fp_environment() noexcept {
    std::uint16_t control = 0;
    std::uint32_t mxcsr = 0;
    __asm__ volatile("fnstcw %0" : "=m"(control));
    __asm__ volatile("stmxcsr %0" : "=m"(mxcsr));
    return (control & 0x0f3fU) == 0x033fU && (mxcsr & 0xffc0U) == 0x1f80U;
}
}
#endif
#if AIOI_X86_NOMINAL_RESIDUAL || AIOI_ARM_DD_TRANSFER
namespace {
// Both ABIs have room for two binary64 values in each dead extended
// scratch slot. Access their representations only through byte copies.
using DoubleDouble = std::array<double,2>;
struct DoubleDoubleScratch {
    std::vector<long double>& storage;
    void put(NodeId id,DoubleDouble value) const {
        std::memcpy(storage.data()+id,&value,sizeof(value));
    }
    DoubleDouble get(NodeId id) const {
        DoubleDouble value;
        std::memcpy(&value,storage.data()+id,sizeof(value));
        return value;
    }
};
static_assert(sizeof(DoubleDouble)==sizeof(long double));

double residual_up(double value) noexcept {
#if AIOI_ARM_DD_TRANSFER
    return ResidualBound::up(value);
#else
    return std::nextafter(value,std::numeric_limits<double>::infinity());
#endif
}
double upper_add(double a,double b) noexcept { return residual_up(a+b); }
double upper_mul(double a,double b) noexcept { return residual_up(a*b); }
}
template<bool graft>
bool TreeTransferSolve::nominal_residual_certified(const std::vector<double>& x,const std::vector<double>& rhs,
                                                   double maximum,double rhs_max,double threshold) const {
    if(!(threshold>0. && std::isfinite(threshold)) || size_>(std::uint64_t{1}<<48)-8)
        return false;
    const auto [diagonal,left,right,recipient]=residual_coefficients_;
    const double n=static_cast<double>(size_);
    const double additions=2*n+16.;
    const double incoming=upper_mul(n,maximum);
    double remote;
    if constexpr(graft) {
        const auto& work=*precision_work_;
        const double mass=upper_mul(std::abs(recipient_[work.graft_row]),work.graft_count);
        remote=upper_mul(mass,maximum);
    } else remote=upper_mul(recipient,incoming);
    const double local=upper_mul(upper_add(upper_add(diagonal,left),right),maximum);
    // Limit every nominal intermediate well below binary64 overflow.
    if(!(upper_add(upper_add(local,remote),rhs_max)<std::numeric_limits<double>::max()/4.) ||
       !(incoming<std::numeric_limits<double>::max()/4.))
        return false;

    // Each incomparable species contributes once. Its addition path has
    // at most 2N terms, and only the recipient product inherits that error.
    // The short row terms, including subtracting b, have at most 16 steps.
    // With k*u<=1/16, products of rounding factors deviate by <=2*k*u.
    // Charge both binary64 and extended-precision replays and their subnormal errors.
    const double local_with_rhs=upper_add(local,rhs_max);
    const double relative=upper_mul(0x1p-50,upper_add(upper_mul(16.,local_with_rhs),
                                                        upper_mul(additions,remote)));
    const double subnormal=upper_mul(upper_mul(32.*std::numeric_limits<double>::min(),additions),
                                     upper_add(1.,recipient));
    const double allowance=upper_add(relative,subnormal);
    if(!(allowance<=threshold)) return false;

    // The extended-precision fallback and the next solve overwrite these slots before any
    // extended-precision read. Pack the nominal sums via byte copies.
    auto storage=std::as_writable_bytes(std::span(node_source_));
    const auto load=[&](NodeId id) {
        double value;
        std::memcpy(&value,storage.data()+id*sizeof(value),sizeof(value));
        return value;
    };
    const auto store=[&](NodeId id,double value) {
        std::memcpy(storage.data()+id*sizeof(value),&value,sizeof(value));
    };
    const auto subtotal=[&](NodeId id,bool leaf) {return leaf?x[id]:load(id);};
    for(const auto& fork:forks_)
        store(fork.id,x[fork.id]+subtotal(fork.left,fork.left_leaf)+subtotal(fork.right,fork.right_leaf));
    store(root_,0.);
    double residual=0.;
    const auto check_leaf=[&](NodeId id,double in) {
        const double value=diagonal_[id]*x[id]-recipient_[id]*in;
        residual=std::max(residual,std::abs(value-rhs[id]));
    };
    for(auto it=forks_.rbegin();it!=forks_.rend();++it) {
        const auto id=it->id,l=it->left,r=it->right;
        const double in=load(id);
        const double left_in=in+subtotal(r,it->right_leaf);
        const double right_in=in+subtotal(l,it->left_leaf);
        double value=diagonal_[id]*x[id]-recipient_[id]*in;
        value-=left_[id]*x[l];value-=right_[id]*x[r];
        residual=std::max(residual,std::abs(value-rhs[id]));
        if(it->left_leaf) check_leaf(l,left_in);
        else store(l,left_in);
        if(it->right_leaf) check_leaf(r,right_in);
        else store(r,right_in);
    }
    return upper_add(residual,allowance)<=threshold;
}
#endif
#if AIOI_ARM_DD_TRANSFER
namespace {
// Two binary64 numbers store the high part and its correction. Propagate
// only nonnegative quantities, as in the ordinary upward/downward replay.
constexpr double minimum_dd_magnitude=0x1p-500;
constexpr double maximum_dd_magnitude=0x1p500;

DoubleDouble dd_normalize(double high,double correction) {
    const double sum=high+correction;
    return {sum,correction+(high-sum)};
}
DoubleDouble dd_sum(DoubleDouble a,DoubleDouble b) {
    const double sum=a[0]+b[0];
    const double part=sum-a[0];
    const double error=(a[0]-(sum-part))+(b[0]-part);
    return dd_normalize(sum,error+(a[1]+b[1]));
}
DoubleDouble dd_multiply(DoubleDouble a,DoubleDouble b,bool& eligible) {
    if(a[0]==0. || b[0]==0.) return {};
    const double product=a[0]*b[0];
    if(!(product>=minimum_dd_magnitude && product<=maximum_dd_magnitude)) {
        eligible=false;
        return {};
    }
    const double error=std::fma(a[0],b[0],-product);
    return dd_normalize(product,error+(a[0]*b[1]+a[1]*b[0]));
}
DoubleDouble dd_coefficient(long double value,bool& eligible) {
    // Split the IEEE binary128 significand at its binary64 rounding point.
    // For the supported exponents the correction is always representable as
    // an ordinary binary64 product, including the lowest possible nonzero bit.
    const auto [low,high]=std::bit_cast<std::array<std::uint64_t,2>>(value);
    constexpr auto fraction_mask=(std::uint64_t{1}<<48)-1;
    constexpr auto remainder_mask=(std::uint64_t{1}<<60)-1;
    constexpr auto halfway=std::uint64_t{1}<<59;
    const auto fraction=high&fraction_mask;
    const auto exponent=static_cast<int>((high>>48)&0x7fff)-16383;
    if(exponent==-16383 && fraction==0 && low==0) return {};
    if((high>>63) || exponent < -500 || exponent > 500) {
        eligible=false;
        return {};
    }
    const auto sig=(fraction<<4)|(low>>60);
    const auto rem=low&remainder_mask;
    const bool round_up=rem>halfway || (rem==halfway && (sig&1));
    const auto nominal=(std::uint64_t(exponent+1023)<<52)+sig;
    const auto correction=static_cast<std::int64_t>(rem)-
        (static_cast<std::int64_t>(round_up)<<60);
    const auto scale=std::bit_cast<double>(std::uint64_t(exponent+1023-112)<<52);
    return {std::bit_cast<double>(nominal+round_up),static_cast<double>(correction)*scale};
}
bool dd_rounding_bin(DoubleDouble value,double relative_error) {
    const auto [high,low]=value;
    if(high==0.) return low==0.;
    if(!(high>=minimum_dd_magnitude && high<=maximum_dd_magnitude) || !std::isfinite(low)) return false;
    const auto bits=std::bit_cast<std::uint64_t>(high);
    const auto exponent=bits>>52;
    const bool smaller_gap=low<0. && (bits&0x000fffffffffffffULL)==0;
    // Half the distance to the next representable double in low's direction.
    const double midpoint_distance=std::bit_cast<double>((exponent-53-smaller_gap)<<52);
    return midpoint_distance-std::abs(low)>high*relative_error;
}
}
TreeTransferSolve::PrecisionWork& TreeTransferSolve::arm_work() const {
    if(!precision_work_ || !precision_work_.unique()) {
        PrecisionWork work;
        work.inverse_diagonal.reserve(size_);
        for(double diagonal:diagonal_)
            work.inverse_diagonal.push_back(dd_coefficient(1.L/diagonal,work.eligible));
        work.inverse_fork_pivot.reserve(forks_.size());
        for(const auto& fork:forks_)
            work.inverse_fork_pivot.push_back(dd_coefficient(1.L/denominator_[fork.id],work.eligible));
        if(work.eligible) work.solution.resize(size_);
        precision_work_=std::make_shared<PrecisionWork>(std::move(work));
    }
    return *precision_work_;
}
bool TreeTransferSolve::arm_round_certified(std::vector<double>& result,double tolerance,bool audit) const {
    timing_count(TimingCounter::arm_dd_attempts);
    auto& work=arm_work();
    if(!work.eligible) return false;
    bool eligible=true;
    double norm=0.;
    for(const double value:result) {
        if(!(value>=0. && value<=maximum_dd_magnitude) || (value==0. ? std::signbit(value) : value<minimum_dd_magnitude)) return false;
        norm=std::max(norm,value);
    }
    // Reuse the existing extended workspace without accessing alternate
    // representations through a typed pointer.
    node_source_.resize(size_);left_source_.resize(size_);right_source_.resize(size_);incoming_.resize(size_);
    const DoubleDoubleScratch node{node_source_},left{left_source_},right{right_source_},total{incoming_};
    const auto mul=[&](DoubleDouble a,DoubleDouble b) {return dd_multiply(a,b,eligible);};
    const auto coefficient=[&](long double value) {return dd_coefficient(value,eligible);};
    for(auto id:leaves_) {
        const auto value=mul({result[id],0.},work.inverse_diagonal[id]);
        node.put(id,value);total.put(id,value);
    }
    for(std::size_t k=0;k<forks_.size();++k) {
        const auto& fork=forks_[k];
        const auto id=fork.id,l=fork.left,r=fork.right;
        const auto ul=mul(dd_sum(total.get(l),mul(coefficient(total_gain_[l]),total.get(r))),work.inverse_fork_pivot[k]);
        const auto ur=mul(dd_sum(total.get(r),mul(coefficient(total_gain_[r]),total.get(l))),work.inverse_fork_pivot[k]);
        const auto pl=mul({left_[id],0.},dd_sum(mul(coefficient(node_gain_[l]),ur),node.get(l)));
        const auto pr=mul({right_[id],0.},dd_sum(mul(coefficient(node_gain_[r]),ul),node.get(r)));
        const auto here=mul(dd_sum(dd_sum({result[id],0.},pl),pr),work.inverse_diagonal[id]);
        left.put(id,ul);right.put(id,ur);node.put(id,here);
        total.put(id,dd_sum(dd_sum(here,ul),ur));
    }
    if(!eligible) return false;
    total.put(root_,{});
    // In the eligible magnitude interval, the error-free leading sum and
    // FMA product leave only second-order rounding terms in the corrections.
    // The coefficient split and binary128 reciprocal contribute at most one
    // such error each. Budget 2^-90 per local operation for both replays.
    // Nonnegative sums inherit the largest input relative error. Products
    // have one varying argument and one stored coefficient, so the error
    // grows at most with the longest path (< 16N+64 local operations).
    // The remaining factor covers accumulation and the bin comparison.
    const double relative_error=0x1p-89*(32.*static_cast<double>(size_)+128.);
    double largest=0.;
    const auto materialize=[&](NodeId id,DoubleDouble incoming) {
        const auto value=dd_sum(mul(coefficient(node_gain_[id]),incoming),node.get(id));
        eligible&=dd_rounding_bin(value,relative_error);
        work.solution[id]=value[0];
        largest=std::max(largest,value[0]);
    };
    for(auto it=forks_.rbegin();it!=forks_.rend();++it) {
        const auto id=it->id;
        const auto incoming=total.get(id);
        materialize(id,incoming);
        const auto to_left=dd_sum(mul(coefficient(right_gain_[id]),incoming),right.get(id));
        const auto to_right=dd_sum(mul(coefficient(left_gain_[id]),incoming),left.get(id));
        if(it->left_leaf) materialize(it->left,to_left);
        else total.put(it->left,to_left);
        if(it->right_leaf) materialize(it->right,to_right);
        else total.put(it->right,to_right);
    }
    if(forks_.empty()) materialize(root_,total.get(root_));
    if(!eligible) return false;
    const auto threshold=tolerance*std::max(norm,1e-100);
    const bool nominal=nominal_residual_certified(work.solution,result,largest,norm,threshold);
    if(nominal) timing_count(TimingCounter::arm_dd_nominal_residual);
    if(!nominal && !residual_enclosed(work.solution,result,threshold)) return false;
    if(audit) {
        solve_impl(result,tolerance,true);
        if(std::memcmp(result.data(),work.solution.data(),size_*sizeof(double)))
            throw Error(ExitCode::numerical,"Certified Arm tree-transfer solve disagrees with binary128");
    } else std::copy(work.solution.begin(),work.solution.end(),result.begin());
    timing_count(TimingCounter::arm_dd_certified);
    return true;
}
#endif
void TreeTransferSolve::solve_inplace(std::vector<double>& result,double tolerance) const {
#if AIOI_ARM_DD_TRANSFER
    static const std::string_view trial=[] {
        const auto* v=std::getenv("AIOI_TEST_ARM_DD_SOLVE");
        return v?std::string_view(v):std::string_view();
    }();
    if(size_>=31 && result.size()==size_ && tolerance>0 && std::isfinite(tolerance) &&
       trial!="off" && !MemoryBudget::current() && normal_arm_fp_environment() &&
       arm_round_certified(result,tolerance,trial=="audit")) return;
#endif
    solve_impl(result,tolerance,true);
}
void TreeTransferSolve::solve_impl(std::vector<double>& result,double tolerance,bool verify_residual) const {
    const auto& source=result;
    if(source.size()!=size_||!(tolerance>0&&std::isfinite(tolerance)))
        throw Error(ExitCode::numerical,"Tree-transfer RHS size or tolerance mismatch");
    // Upward totals are written in postorder and are dead before the
    // downward pass reads incoming values. Reuse the same extended storage.
    node_source_.resize(size_);incoming_.resize(size_);
    left_source_.resize(size_);right_source_.resize(size_);
    auto& total_source=incoming_;
    double norm=0;bool valid=true;
    const auto replay_leaf=[&](NodeId id) {
        valid&=std::isfinite(source[id]);norm=std::max(norm,std::abs(source[id]));
        node_source_[id]=total_source[id]=source[id]/static_cast<long double>(diagonal_[id]);
        valid&=std::isfinite(total_source[id]);
    };
    const auto replay_upward=[&]<bool paired_leaves>() {
        if constexpr(!paired_leaves)
            for(auto id:leaves_) replay_leaf(id);
        else if(forks_.empty()) replay_leaf(root_);
        for(const auto& fork:forks_) {
            const auto id=fork.id,l=fork.left,r=fork.right;
            bool reuse=false;
            if constexpr(paired_leaves) {
                // Every leaf has one parent and is needed first by that parent.
#if AIOI_X86_NOMINAL_RESIDUAL
                if(fork.symmetric_cherry) {
                    const auto bits=std::bit_cast<std::uint64_t>(source[l]);
                    constexpr auto exponent=std::uint64_t{0x7ff0000000000000ULL};
                    reuse=(bits&exponent)!=exponent && bits==std::bit_cast<std::uint64_t>(source[r]);
                }
                if(reuse) {
                    // The finite leaf RHS and both coefficients have identical bits,
                    // including zero signs. Each repeated operation rounds the same way.
                    norm=std::max(norm,std::abs(source[l]));
                    const auto quotient=source[l]/static_cast<long double>(diagonal_[l]);
                    node_source_[l]=total_source[l]=node_source_[r]=total_source[r]=quotient;
                }
#endif
                if(!reuse) {
                    if(fork.left_leaf) replay_leaf(l);
                    if(fork.right_leaf) replay_leaf(r);
                }
            }
            valid&=std::isfinite(source[id]);norm=std::max(norm,std::abs(source[id]));
            // Finish the fork in registers before publishing its three
            // sources. Neither child depends on a store to the parent.
            const long double left=(total_source[l]+total_gain_[l]*total_source[r])/denominator_[id];
            const long double right=reuse?left:
                (total_source[r]+total_gain_[r]*total_source[l])/denominator_[id];
            const long double node=(source[id]+left_[id]*(node_gain_[l]*right+node_source_[l])+
                right_[id]*(node_gain_[r]*left+node_source_[r]))/diagonal_[id];
            left_source_[id]=left;
            right_source_[id]=right;
            node_source_[id]=node;
            total_source[id]=node+left+right;
            valid&=std::isfinite(total_source[id]);
        }
    };
#if defined(__APPLE__) && defined(__aarch64__)
    // Feed each leaf quotient directly to its fork. Keep the individual
    // divisions on Apple arm64, including for equal sibling inputs.
    replay_upward.template operator()<true>();
#else
#if AIOI_X86_NOMINAL_RESIDUAL
    const bool normal_fp=size_>=47 && normal_residual_fp_environment();
    if(normal_fp) replay_upward.template operator()<true>();
    else
#endif
        replay_upward.template operator()<false>();
#endif
    if(!valid) throw Error(ExitCode::numerical,"Nonfinite tree-transfer RHS elimination value");
    original_rhs_.resize(size_);
    const auto rhs_bytes=size_*sizeof(double);
    std::memcpy(original_rhs_.data(),source.data(),rhs_bytes);
    struct Restore {
        double* rhs;const double* originals;std::size_t bytes;bool committed=false;
        ~Restore() {if(!committed) std::memcpy(rhs,originals,bytes);}
    } restore{result.data(),original_rhs_.data(),rhs_bytes};
    incoming_[root_]=0;
#if AIOI_X86_NOMINAL_RESIDUAL
    double maximum=0.;
#endif
    auto materialize=[&](NodeId id,long double incoming) {
        result[id]=static_cast<double>(node_gain_[id]*incoming+node_source_[id]);
        valid&=std::isfinite(result[id]);
#if AIOI_X86_NOMINAL_RESIDUAL
        maximum=std::max(maximum,std::abs(result[id]));
#endif
    };
    for(auto it=forks_.rbegin();it!=forks_.rend();++it) {
        const auto id=it->id;
        const auto incoming=incoming_[id];
        materialize(id,incoming);
        const long double left_incoming=right_gain_[id]*incoming+right_source_[id];
        const long double right_incoming=left_gain_[id]*incoming+left_source_[id];
        if(it->left_leaf) materialize(it->left,left_incoming);
        else incoming_[it->left]=left_incoming;
        if(it->right_leaf) materialize(it->right,right_incoming);
        else incoming_[it->right]=right_incoming;
    }
    if(forks_.empty()) materialize(root_,incoming_[root_]);
    if(!valid) throw Error(ExitCode::numerical,"Nonfinite tree-transfer solution value");
    if(!verify_residual) {
        restore.committed=true;
        return;
    }
#if defined(__linux__) && defined(__aarch64__) && defined(__GNUC__) && FLT_RADIX == 2 && LDBL_MANT_DIG == 113 && DBL_MANT_DIG == 53 && defined(NDEBUG) && defined(__OPTIMIZE__) && !defined(__FAST_MATH__)
    if(size_>=1023 && normal_arm_fp_environment() &&
       residual_enclosed(result,original_rhs_,tolerance*std::max(norm,1e-100))) {
        restore.committed=true;
        return;
    }
#endif
#if AIOI_X86_NOMINAL_RESIDUAL
    if(normal_fp && nominal_residual_certified(result,original_rhs_,maximum,norm,tolerance*std::max(norm,1e-100))) {
        restore.committed=true;
        return;
    }
#endif
    // Recompute recipient sums from the returned doubles, independently of the
    // elimination's incoming values. No total-minus-path subtraction or clipping.
    // After the subtree sums are formed, the parent consumes both child
    // sums together. Their slots can then hold their incomparable sums.
    auto& sums=node_source_;
    for(auto id:leaves_) sums[id]=result[id];
    for(const auto& fork:forks_)
        sums[fork.id]=static_cast<long double>(result[fork.id])+sums[fork.left]+sums[fork.right];
    sums[root_]=0;
    // The leaf and internal equations are independent. Accumulate their
    // nonnegative residual maxima separately until the final check.
    long double residual=0,leaf_residual=0;
    auto check_leaf=[&](NodeId id,long double incoming) {
        const long double value=static_cast<long double>(diagonal_[id])*result[id]-recipient_[id]*incoming;
        valid&=std::isfinite(value);
        leaf_residual=std::max(leaf_residual,std::abs(value-static_cast<long double>(original_rhs_[id])));
    };
    for(auto it=forks_.rbegin();it!=forks_.rend();++it) {
        const auto id=it->id,l=it->left,r=it->right;
        const auto incoming=sums[id];
        const long double left_incoming=incoming+sums[r];
        const long double right_incoming=incoming+sums[l];
        long double value=static_cast<long double>(diagonal_[id])*result[id]-recipient_[id]*incoming;
        value-=static_cast<long double>(left_[id])*result[l];value-=static_cast<long double>(right_[id])*result[r];
        valid&=std::isfinite(value);
        residual=std::max(residual,std::abs(value-static_cast<long double>(original_rhs_[id])));
        if(it->left_leaf) check_leaf(l,left_incoming);
        else sums[l]=left_incoming;
        if(it->right_leaf) check_leaf(r,right_incoming);
        else sums[r]=right_incoming;
    }
    if(forks_.empty()) check_leaf(root_,0.);
    if(!valid) throw Error(ExitCode::numerical,"Nonfinite tree-transfer residual value");
    if(std::max(residual,leaf_residual)>tolerance*std::max(norm,1e-100)) throw Error(ExitCode::numerical,"Tree-transfer linear solve residual exceeds tolerance");
    restore.committed=true;
}
std::vector<double> TreeTransferSolve::positive_witness(double margin) const {
    if(!(margin>0 && margin<1)) throw Error(ExitCode::numerical,"Invalid tree-transfer certificate margin");
    std::vector<double> h(size_,1.);
    solve_impl(h,1e-10,false);
    if(!std::all_of(h.begin(),h.end(),[](double x){return x>0 && std::isfinite(x);}))
        throw Error(ExitCode::numerical,"Tree-transfer solve has no finite positive witness");
    const auto upper=[](long double x) {return std::nextafter(x,std::numeric_limits<long double>::infinity());};
    const auto limit=std::nextafter(1.-margin,-std::numeric_limits<double>::infinity());
    auto& sums=node_source_;
    for(auto id:leaves_) sums[id]=h[id];
    for(const auto& f:forks_) sums[f.id]=upper(upper(h[f.id]+sums[f.left])+sums[f.right]);
    sums[root_]=0.;
    const auto check=[&](NodeId id,long double children) {
        if(!(diagonal_[id]<=1.)) throw Error(ExitCode::numerical,"Tree-transfer certificate requires A=I-M");
        // Enclose the diagonal recovered from its stored subtraction and
        // the per-recipient coefficient before the rounded division.
        const auto self=upper(upper(1.L-diagonal_[id])+std::numeric_limits<double>::epsilon());
        const auto scale=std::nextafter(recipient_[id],std::numeric_limits<double>::infinity());
        const auto remote=upper(static_cast<long double>(scale)*sums[id]);
        const auto mh=upper(upper(upper(self*h[id])+remote)+children);
        if(!(upper(mh/h[id])<limit))
            throw Error(ExitCode::numerical,"Tree-transfer positive witness cannot certify the subcritical margin");
    };
    for(auto it=forks_.rbegin();it!=forks_.rend();++it) {
        const auto& f=*it;
        const auto for_left=upper(sums[f.id]+sums[f.right]);
        const auto for_right=upper(sums[f.id]+sums[f.left]);
        check(f.id,upper(upper(static_cast<long double>(left_[f.id])*h[f.left])+
                         upper(static_cast<long double>(right_[f.id])*h[f.right])));
        sums[f.left]=for_left;
        sums[f.right]=for_right;
    }
    for(auto id:leaves_) check(id,0.);
    return h;
}
#if AIOI_ARM_DD_TRANSFER || AIOI_X86_NOMINAL_RESIDUAL
TreeTransferSolve::PrecisionWork& TreeTransferSolve::graft_work() const {
#if AIOI_ARM_DD_TRANSFER
    auto& work=arm_work();
#else
    // Copies can share a factorization but must not write each other's
    // scratch. Publish the reciprocal tables only after all allocations.
    if(!precision_work_ || !precision_work_.unique()) {
        auto fresh=std::make_shared<PrecisionWork>();
        fresh->inverse_diagonal.reserve(size_);
        for(double d:diagonal_) fresh->inverse_diagonal.push_back({1./d,0.});
        fresh->inverse_fork_pivot.reserve(forks_.size());
        for(const auto& f:forks_)
            fresh->inverse_fork_pivot.push_back({1./static_cast<double>(denominator_[f.id]),0.});
        fresh->solution.resize(size_);
        precision_work_=std::move(fresh);
    }
    auto& work=*precision_work_;
#endif
    auto& gain=work.compact;
    if(gain.empty() && work.eligible) {
        gain.reserve(size_);
        for(std::size_t i=0;i<size_;++i) {
            if(std::max({node_gain_[i],total_gain_[i],left_gain_[i],right_gain_[i]})>
               std::numeric_limits<double>::max()) {
                work.eligible=false;
                break;
            }
            gain.push_back({static_cast<double>(node_gain_[i]),static_cast<double>(total_gain_[i]),
                            static_cast<double>(left_gain_[i]),static_cast<double>(right_gain_[i])});
        }
    }
    return work;
}
namespace {
#if AIOI_ARM_DD_TRANSFER
// Graft vectors are nonnegative. Min/max propagate NaNs. Invalid
// vectors request the usual checked solve, including on the scalar tail.
double graft_maximum(const std::vector<double>& row) {
    auto lo=vdupq_n_f64(0.),hi=lo,lo2=lo,hi2=hi;
    std::size_t i=0;
    for(;i+4<=row.size();i+=4) {
        const auto a=vld1q_f64(row.data()+i),b=vld1q_f64(row.data()+i+2);
        lo=vminq_f64(lo,a);
        hi=vmaxq_f64(hi,a);
        lo2=vminq_f64(lo2,b);
        hi2=vmaxq_f64(hi2,b);
    }
    double peak=vmaxvq_f64(vmaxq_f64(hi,hi2));
    if(!(vminvq_f64(vminq_f64(lo,lo2))>=0.) || !std::isfinite(peak)) return -1.;
    for(;i<row.size();++i) {
        if(!(row[i]>=0.) || !std::isfinite(row[i])) return -1.;
        peak=std::max(peak,row[i]);
    }
    return peak;
}
#else
// Nonnegative finite binary64 values have the same unsigned order.
// Any sign bit (including -0), infinity or NaN sorts above them all.
struct GraftMaximum {
    std::uint64_t peak=0;
    void add(double x) {peak=std::max(peak,std::bit_cast<std::uint64_t>(x));}
    double value() const {
        return peak>=0x7ff0000000000000ULL ? -1. : std::bit_cast<double>(peak);
    }
};
double graft_maximum(const std::vector<double>& row) {
    GraftMaximum maximum;
    for(double x:row) maximum.add(x);
    return maximum.value();
}
#endif
}
bool TreeTransferSolve::graft_proposal(std::vector<double>& rhs) const {
    auto& work=graft_work();
    if(!work.eligible) return false;
    auto& node=work.solution;
    const auto& gain=work.compact;
    const double norm=graft_maximum(rhs);
    if(norm<1.e-100) return false;
    auto& total=original_rhs_;
    total.resize(size_);
    node_source_.resize(size_);
    const DoubleDoubleScratch pairs{node_source_};
#if AIOI_X86_NOMINAL_RESIDUAL
    if(!work.graft_count) {
        // The largest |c_i| may multiply just one recipient. Count the
        // incomparable nodes in each row once, exactly at these sizes.
        // Rounding the largest product upward bounds every |c_i|*count_i.
        for(auto id:leaves_) total[id]=1.;
        for(const auto& f:forks_) total[f.id]=1.+total[f.left]+total[f.right];
        total[root_]=0.;
        for(auto it=forks_.rbegin();it!=forks_.rend();++it) {
            const double left=total[it->id]+total[it->right];
            total[it->right]=total[it->id]+total[it->left];
            total[it->left]=left;
        }
        auto row=leaves_.front(); // Positive count even when all coefficients vanish.
        double mass=0.;
        for(std::size_t i=0;i<size_;++i) {
            const double value=total[i]*std::abs(recipient_[i]);
            if(value>mass) {mass=value;row=i;}
        }
        // The x86 proposal is limited to 4095 states.
        work.graft_row=static_cast<std::uint16_t>(row);
        work.graft_count=static_cast<std::uint16_t>(total[row]);
    }
#endif
    for(auto id:leaves_)
        node[id]=total[id]=rhs[id]*work.inverse_diagonal[id][0];
    for(std::size_t k=0;k<forks_.size();++k) {
        const auto& f=forks_[k];
        const auto id=f.id,l=f.left,r=f.right;
        const double p=work.inverse_fork_pivot[k][0];
        const double ul=(total[l]+gain[l].total*total[r])*p;
        const double ur=(total[r]+gain[r].total*total[l])*p;
        pairs.put(id,{ul,ur});
        node[id]=(rhs[id]+left_[id]*(gain[l].node*ur+node[l])+
                          right_[id]*(gain[r].node*ul+node[r]))*work.inverse_diagonal[id][0];
        total[id]=node[id]+ul+ur;
    }
    total[root_]=0.;
#if AIOI_ARM_DD_TRANSFER
    for(auto it=forks_.rbegin();it!=forks_.rend();++it) {
        const auto id=it->id;
        const auto incoming=total[id];
        const auto [ul,ur]=pairs.get(id);
        total[it->left]=gain[id].right*incoming+ur;
        total[it->right]=gain[id].left*incoming+ul;
    }
    for(std::size_t i=0;i<size_;++i) node[i]+=gain[i].node*total[i];
    const double largest=graft_maximum(node);
#else
    // As in solve_impl, finish leaves at their parent. Collect the
    // solution norm here so neither total nor node needs another pass.
    GraftMaximum maximum;
    const auto materialize=[&](NodeId id,double incoming) {
        node[id]+=gain[id].node*incoming;
        maximum.add(node[id]);
    };
    for(auto it=forks_.rbegin();it!=forks_.rend();++it) {
        const auto id=it->id;
        const auto incoming=total[id];
        const auto [ul,ur]=pairs.get(id);
        materialize(id,incoming);
        const double l=gain[id].right*incoming+ur;
        const double r=gain[id].left*incoming+ul;
        if(it->left_leaf) materialize(it->left,l);
        else total[it->left]=l;
        if(it->right_leaf) materialize(it->right,r);
        else total[it->right]=r;
    }
    const double largest=maximum.value();
#endif
    if(largest<0.) return false;
    // The RHS stays unmodified until the result passes an independent
    // residual check at the same tolerance as the full-precision solver.
#if AIOI_ARM_DD_TRANSFER
    if(!nominal_residual_certified(node,rhs,largest,norm,1.e-12*norm) &&
       !residual_enclosed(node,rhs,1.e-12*norm)) return false;
#else
    if(!nominal_residual_certified<true>(node,rhs,largest,norm,1.e-12*norm)) return false;
#endif
    std::copy(node.begin(),node.end(),rhs.begin());
    return true;
}
#endif
void TreeTransferSolve::solve_graft_inplace(std::vector<double>& rhs) const {
#if AIOI_ARM_DD_TRANSFER
    static const bool enabled=std::getenv("AIOI_TEST_ARM_DD_SOLVE")==nullptr;
    if(enabled && size_>=1023 && rhs.size()==size_ && !MemoryBudget::current() &&
       normal_arm_fp_environment() && graft_proposal(rhs)) return;
#elif AIOI_X86_NOMINAL_RESIDUAL
    if(size_>=1023 && size_<=4095 && rhs.size()==size_ && !MemoryBudget::current() &&
       normal_residual_fp_environment()) {
        // Reuse the adjoint's per-lane compact tables and solution, plus
        // existing solve scratch. No additional rows need to be retained.
        try { if(graft_proposal(rhs)) return; }
        catch(const std::bad_alloc&) {
            // Release any partial tables before retrying the intact RHS.
            precision_work_.reset();
        }
    }
#endif
    solve_inplace(rhs,1.e-12);
}

std::vector<double> TreeTransferSolve::solve_graft_transposed(const std::vector<double>& rhs) const {
#if AIOI_ARM_DD_TRANSFER || AIOI_X86_NOMINAL_RESIDUAL
#if AIOI_ARM_DD_TRANSFER
    static const bool enabled=std::getenv("AIOI_TEST_ARM_TRANSPOSE_RESIDUAL")==nullptr;
    const bool use_compact=enabled && size_>=1023 && normal_arm_fp_environment();
#else
    const bool use_compact=size_>=1023 && size_<=4095 && normal_residual_fp_environment();
#endif
    if(use_compact && rhs.size()==size_ && !MemoryBudget::current()) {
        PrecisionWork* scratch;
        try { scratch=&graft_work(); }
        catch(const std::bad_alloc&) { return solve_transposed(rhs); }
        auto& work=*scratch;
        if(!work.eligible) return solve_transposed(rhs);
        const auto& gain=work.compact;
        auto& incoming=original_rhs_;
        incoming.resize(size_);
#if AIOI_ARM_DD_TRANSFER
        const double norm=graft_maximum(rhs);
        if(norm<1.e-100) return solve_transposed(rhs);
        for(std::size_t i=0;i<size_;++i) incoming[i]=gain[i].node*rhs[i];
#else
        double norm=0.;
        for(std::size_t i=0;i<size_;++i) {
            if(!(rhs[i]>=0.) || !std::isfinite(rhs[i])) return solve_transposed(rhs);
            norm=std::max(norm,rhs[i]);
            incoming[i]=gain[i].node*rhs[i];
        }
        if(norm<1.e-100) return solve_transposed(rhs);
#endif
        for(const auto& f:forks_)
            incoming[f.id]+=gain[f.id].right*incoming[f.left]+gain[f.id].left*incoming[f.right];
        std::vector<double> result(size_);
        auto& total=work.solution;
        total[root_]=0.;
        for(std::size_t k=forks_.size();k--;) {
            const auto& f=forks_[k];
            const auto id=f.id,l=f.left,r=f.right;
            const auto source=(rhs[id]+result[id]+total[id])*work.inverse_diagonal[id][0];
            result[id]=source;
            result[l]=left_[id]*source;
            result[r]=right_[id]*source;
            const auto ls=incoming[r]+total[id]+gain[r].node*result[r];
            const auto rs=incoming[l]+total[id]+gain[l].node*result[l];
            total[l]=(ls+gain[r].total*rs)*work.inverse_fork_pivot[k][0];
            total[r]=(rs+gain[l].total*ls)*work.inverse_fork_pivot[k][0];
        }
        for(auto id:leaves_)
            result[id]=(rhs[id]+result[id]+total[id])*work.inverse_diagonal[id][0];
        node_source_.resize(size_);
#if AIOI_ARM_DD_TRANSFER
        left_source_.resize(size_);
        timing_count(TimingCounter::arm_transpose_checks);
        if(transposed_residual_enclosed(result,rhs,1.e-12*norm)) {
            timing_count(TimingCounter::arm_transpose_certified);
            return result;
        }
#else
        // Reapply the original A^T in extended precision with tenfold
        // headroom. Only a graft proposal may use this rounded solution.
        timing_count(TimingCounter::spr_x86_adjoint_checks);
        if(transposed_violation(result,rhs,1.e-13*norm)==0.) {
            timing_count(TimingCounter::spr_x86_adjoint_certified);
            return result;
        }
#endif
    }
#endif
    return solve_transposed(rhs);
}

// Reverse accumulation through the linear factored solve. For y=A^-T b,
// the returned doubles must also satisfy the original transposed equations.
std::vector<double> TreeTransferSolve::solve_transposed(const std::vector<double>& rhs,double tolerance) const {
    if(rhs.size()!=size_ || !(tolerance>0 && std::isfinite(tolerance)))
        throw Error(ExitCode::numerical,"Invalid transposed tree-transfer RHS");
    auto& incoming_adjoint=incoming_;
    // The following forward solve overwrites left_source_ before using it.
    auto& total_adjoint=left_source_;
    auto& node_adjoint=node_source_;
    incoming_adjoint.resize(size_);
    total_adjoint.resize(size_);
    node_adjoint.resize(size_);
    double norm=0.;
    for(std::size_t i=0;i<size_;++i) {
        if(!std::isfinite(rhs[i])) throw Error(ExitCode::numerical,"Nonfinite transposed RHS");
        norm=std::max(norm,std::abs(rhs[i]));
        incoming_adjoint[i]=node_gain_[i]*rhs[i];
    }
    for(const auto& f:forks_)
        incoming_adjoint[f.id]+=right_gain_[f.id]*incoming_adjoint[f.left]+left_gain_[f.id]*incoming_adjoint[f.right];
    node_adjoint[root_]=0.;
    total_adjoint[root_]=0.;
    std::vector<double> result(size_);
    for(auto it=forks_.rbegin();it!=forks_.rend();++it) {
        const auto id=it->id,l=it->left,r=it->right;
        const auto source=(rhs[id]+node_adjoint[id]+total_adjoint[id])/diagonal_[id];
        result[id]=static_cast<double>(source);
        node_adjoint[l]=left_[id]*source;
        node_adjoint[r]=right_[id]*source;
        const auto left_sum=incoming_adjoint[r]+total_adjoint[id]+node_gain_[r]*node_adjoint[r];
        const auto right_sum=incoming_adjoint[l]+total_adjoint[id]+node_gain_[l]*node_adjoint[l];
        total_adjoint[l]=(left_sum+total_gain_[r]*right_sum)/denominator_[id];
        total_adjoint[r]=(right_sum+total_gain_[l]*left_sum)/denominator_[id];
    }
    for(auto id:leaves_)
        result[id]=static_cast<double>((rhs[id]+node_adjoint[id]+total_adjoint[id])/diagonal_[id]);
#if defined(__linux__) && defined(__aarch64__) && defined(__GNUC__) && FLT_RADIX == 2 && LDBL_MANT_DIG == 113 && DBL_MANT_DIG == 53 && defined(NDEBUG) && defined(__OPTIMIZE__) && !defined(__FAST_MATH__)
    static const std::string_view trial=[] {
        const auto* v=std::getenv("AIOI_TEST_ARM_TRANSPOSE_RESIDUAL");
        return v?std::string_view(v):std::string_view();
    }();
    if(size_>=1023 && trial!="off" && normal_arm_fp_environment()) {
        timing_count(TimingCounter::arm_transpose_checks);
        if(transposed_residual_enclosed(result,rhs,tolerance*std::max(norm,1e-100))) {
            timing_count(TimingCounter::arm_transpose_certified);
            if(trial!="audit") return result;
        }
    }
#endif
    const auto limit=tolerance*std::max(norm,1e-100);
    const auto failed=transposed_violation(result,rhs,limit);
    if(!std::isfinite(failed)) throw Error(ExitCode::numerical,"Nonfinite transposed tree-transfer residual");
    if(failed!=0.) throw Error(ExitCode::numerical,"Transposed tree-transfer residual exceeds tolerance");
    return result;
}

// Return zero on success or the first failed row's magnitude. Both
// child equations are available while their parent's incoming sum
// is still live. Keep the original extended precision and term order.
long double TreeTransferSolve::transposed_violation(const std::vector<double>& result,
                                                   const std::vector<double>& rhs,double limit) const {
    const long double threshold=limit==std::numeric_limits<double>::infinity()?
        std::numeric_limits<long double>::max():limit;
    auto& sums=node_source_;
    for(auto id:leaves_) sums[id]=static_cast<long double>(recipient_[id])*result[id];
    for(const auto& f:forks_)
        sums[f.id]=static_cast<long double>(recipient_[f.id])*result[f.id]+sums[f.left]+sums[f.right];
    const auto row=[&](NodeId id,long double parent_term,long double incoming) {
        return std::abs(static_cast<long double>(diagonal_[id])*result[id]-parent_term-incoming-rhs[id]);
    };
    sums[root_]=0.;
    if(const auto root=row(root_,0.,0.); !(root<=threshold)) return root;
    for(auto it=forks_.rbegin();it!=forks_.rend();++it) {
        const auto id=it->id,l=it->left,r=it->right;
        const auto for_left=sums[id]+sums[r],for_right=sums[id]+sums[l];
        const auto left=row(l,static_cast<long double>(left_[id])*result[id],for_left);
        if(!(left<=threshold)) return left;
        const auto right=row(r,static_cast<long double>(right_[id])*result[id],for_right);
        if(!(right<=threshold)) return right;
        sums[l]=for_left;
        sums[r]=for_right;
    }
    return 0.;
}

std::size_t TreeTransferSolve::working_memory_bytes() const {
    std::size_t bytes=sizeof(*this)+leaves_.capacity()*sizeof(NodeId)+forks_.capacity()*sizeof(Fork);
    for(const auto* vector:std::array<const std::vector<double>*,5>{&diagonal_,&left_,&right_,&recipient_,&original_rhs_}) bytes+=vector->capacity()*sizeof(double);
    for(const auto* vector:std::array<const std::vector<long double>*,9>{&total_gain_,&node_gain_,&left_gain_,&right_gain_,&denominator_,&node_source_,&left_source_,&right_source_,&incoming_}) bytes+=vector->capacity()*sizeof(long double);
    if(precision_work_) {
        const auto& work=*precision_work_;
        bytes+=work.compact.capacity()*sizeof(PrecisionWork::Gain);
        bytes+=sizeof(PrecisionWork)+work.solution.capacity()*sizeof(double);
        bytes+=(work.inverse_diagonal.capacity()+work.inverse_fork_pivot.capacity())*sizeof(PrecisionWork::DD);
    }
    return bytes;
}
}
