#include "aioi/detail/tree_transfer_solve.hpp"
#include "aioi/error.hpp"
#include <cfloat>
#include <cstdint>
#include <cstring>
#include <algorithm>
#include <array>
#include <bit>
#include <span>
#include <cmath>
#include <limits>

#if defined(__linux__) && defined(__GNUC__) && !defined(__clang__) && defined(__x86_64__) && \
    defined(__SSE2_MATH__) && FLT_EVAL_METHOD == 0 && FLT_RADIX == 2 && \
    DBL_MANT_DIG == 53 && DBL_MAX_EXP == 1024 && LDBL_MANT_DIG == 64 && \
    LDBL_MAX_EXP == 16384 && __SIZEOF_LONG_DOUBLE__ == 16 && \
    defined(NDEBUG) && defined(__OPTIMIZE__) && !defined(__FAST_MATH__)
#define AIOI_X86_NOMINAL_RESIDUAL 1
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
#if AIOI_X86_NOMINAL_RESIDUAL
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
double residual_up(double value) noexcept {
    return std::nextafter(value,std::numeric_limits<double>::infinity());
}
double upper_add(double a,double b) noexcept { return residual_up(a+b); }
double upper_mul(double a,double b) noexcept { return residual_up(a*b); }
}
bool TreeTransferSolve::nominal_residual_certified(const std::vector<double>& x,double maximum,
                                                   double rhs_max,double threshold) const {
    if(!(threshold>0. && std::isfinite(threshold)) || size_>(std::uint64_t{1}<<48)-8)
        return false;
    const auto [diagonal,left,right,recipient]=residual_coefficients_;
    const double n=static_cast<double>(size_);
    const double additions=2*n+16.;
    const double incoming=upper_mul(n,maximum);
    const double remote=upper_mul(recipient,incoming);
    const double local=upper_mul(upper_add(upper_add(diagonal,left),right),maximum);
    // Limit every nominal intermediate well below binary64 overflow.
    if(!(upper_add(upper_add(local,remote),rhs_max)<std::numeric_limits<double>::max()/4.) ||
       !(incoming<std::numeric_limits<double>::max()/4.))
        return false;

    // Each incomparable species contributes once. Its addition path has
    // at most 2N terms, and only the recipient product inherits that error.
    // The short row terms, including subtracting b, have at most 16 steps.
    // With k*u<=1/16, products of rounding factors deviate by <=2*k*u.
    // Charge both binary64 and binary80 replays and both subnormal errors.
    const double local_with_rhs=upper_add(local,rhs_max);
    const double relative=upper_mul(0x1p-50,upper_add(upper_mul(16.,local_with_rhs),
                                                        upper_mul(additions,remote)));
    const double subnormal=upper_mul(upper_mul(32.*std::numeric_limits<double>::min(),additions),
                                     upper_add(1.,recipient));
    const double allowance=upper_add(relative,subnormal);
    if(!(allowance<=threshold)) return false;

    // The x87 fallback and the next solve overwrite these slots before any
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
        residual=std::max(residual,std::abs(value-original_rhs_[id]));
    };
    for(auto it=forks_.rbegin();it!=forks_.rend();++it) {
        const auto id=it->id,l=it->left,r=it->right;
        const double in=load(id);
        const double left_in=in+subtotal(r,it->right_leaf);
        const double right_in=in+subtotal(l,it->left_leaf);
        double value=diagonal_[id]*x[id]-recipient_[id]*in;
        value-=left_[id]*x[l];value-=right_[id]*x[r];
        residual=std::max(residual,std::abs(value-original_rhs_[id]));
        if(it->left_leaf) check_leaf(l,left_in);
        else store(l,left_in);
        if(it->right_leaf) check_leaf(r,right_in);
        else store(r,right_in);
    }
    return upper_add(residual,allowance)<=threshold;
}
#endif
void TreeTransferSolve::solve_inplace(std::vector<double>& result,double tolerance) const {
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
        for(const auto& fork:forks_) {
            const auto id=fork.id,l=fork.left,r=fork.right;
            bool reuse=false;
#if AIOI_X86_NOMINAL_RESIDUAL
            if constexpr(paired_leaves) {
                // Every leaf has one parent and is needed first by that parent.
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
                } else {
                    if(fork.left_leaf) replay_leaf(l);
                    if(fork.right_leaf) replay_leaf(r);
                }
            }
#endif
            valid&=std::isfinite(source[id]);norm=std::max(norm,std::abs(source[id]));
            left_source_[id]=(total_source[l]+total_gain_[l]*total_source[r])/denominator_[id];
            right_source_[id]=reuse?left_source_[id]:
                (total_source[r]+total_gain_[r]*total_source[l])/denominator_[id];
            node_source_[id]=(source[id]+left_[id]*(node_gain_[l]*right_source_[id]+node_source_[l])+
                right_[id]*(node_gain_[r]*left_source_[id]+node_source_[r]))/diagonal_[id];
            total_source[id]=node_source_[id]+left_source_[id]+right_source_[id];
            valid&=std::isfinite(total_source[id]);
        }
    };
#if AIOI_X86_NOMINAL_RESIDUAL
    const bool normal_fp=size_>=1023 && normal_residual_fp_environment();
    if(normal_fp) replay_upward.template operator()<true>();
    else
#endif
        replay_upward.template operator()<false>();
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
    if(normal_fp && nominal_residual_certified(result,maximum,norm,tolerance*std::max(norm,1e-100))) {
        restore.committed=true;
        return;
    }
#endif
    // Recompute recipient sums from the returned doubles, independently of the
    // elimination's incoming values. No total-minus-path subtraction or clipping.
    // After the subtree sums are formed, the parent consumes both child
    // sums together. Their slots can then hold their incomparable sums.
    auto& sums=node_source_;
    auto subtotal=[&](NodeId id,bool leaf) {
        return leaf?static_cast<long double>(result[id]):sums[id];
    };
    for(const auto& fork:forks_)
        sums[fork.id]=static_cast<long double>(result[fork.id])+
            subtotal(fork.left,fork.left_leaf)+subtotal(fork.right,fork.right_leaf);
    sums[root_]=0;
    long double residual=0;
    auto check_leaf=[&](NodeId id,long double incoming) {
        const long double value=static_cast<long double>(diagonal_[id])*result[id]-recipient_[id]*incoming;
        valid&=std::isfinite(value);
        residual=std::max(residual,std::abs(value-static_cast<long double>(original_rhs_[id])));
    };
    for(auto it=forks_.rbegin();it!=forks_.rend();++it) {
        const auto id=it->id,l=it->left,r=it->right;
        const auto incoming=sums[id];
        const long double left_incoming=incoming+subtotal(r,it->right_leaf);
        const long double right_incoming=incoming+subtotal(l,it->left_leaf);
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
    if(residual>tolerance*std::max(norm,1e-100)) throw Error(ExitCode::numerical,"Tree-transfer linear solve residual exceeds tolerance");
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
    // A^T applies the donor-specific transfer coefficient before summing
    // across incomparable species. The directed child couplings originate
    // at the parent, including when the two sisters have different weights.
    auto& sums=node_adjoint;
    auto& parent_term=total_adjoint;
    for(auto id:leaves_) sums[id]=static_cast<long double>(recipient_[id])*result[id];
    for(const auto& f:forks_)
        sums[f.id]=static_cast<long double>(recipient_[f.id])*result[f.id]+sums[f.left]+sums[f.right];
    sums[root_]=0.;
    parent_term[root_]=0.;
    long double residual=0.;
    auto check=[&](NodeId id) {
        const auto v=static_cast<long double>(diagonal_[id])*result[id]-parent_term[id]-sums[id]-rhs[id];
        if(!std::isfinite(v)) throw Error(ExitCode::numerical,"Nonfinite transposed tree-transfer residual");
        residual=std::max(residual,std::abs(v));
    };
    for(auto it=forks_.rbegin();it!=forks_.rend();++it) {
        const auto id=it->id,l=it->left,r=it->right;
        check(id);
        const auto for_left=sums[id]+sums[r],for_right=sums[id]+sums[l];
        sums[l]=for_left;sums[r]=for_right;
        parent_term[l]=static_cast<long double>(left_[id])*result[id];
        parent_term[r]=static_cast<long double>(right_[id])*result[id];
    }
    for(auto id:leaves_) check(id);
    if(residual>tolerance*std::max(norm,1e-100))
        throw Error(ExitCode::numerical,"Transposed tree-transfer residual exceeds tolerance");
    return result;
}

std::size_t TreeTransferSolve::working_memory_bytes() const {
    std::size_t bytes=sizeof(*this)+leaves_.capacity()*sizeof(NodeId)+forks_.capacity()*sizeof(Fork);
    for(const auto* vector:std::array<const std::vector<double>*,5>{&diagonal_,&left_,&right_,&recipient_,&original_rhs_}) bytes+=vector->capacity()*sizeof(double);
    for(const auto* vector:std::array<const std::vector<long double>*,9>{&total_gain_,&node_gain_,&left_gain_,&right_gain_,&denominator_,&node_source_,&left_source_,&right_source_,&incoming_}) bytes+=vector->capacity()*sizeof(long double);
    return bytes;
}
}
