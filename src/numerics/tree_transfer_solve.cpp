#include "aioi/detail/tree_transfer_solve.hpp"
#include "aioi/error.hpp"
#include <cfloat>
#include <cstdint>
#include <cstring>
#include <algorithm>
#include <array>
#include <cmath>
#include <limits>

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
            forks_.push_back({id,l,r,left_child_[l]==size_,left_child_[r]==size_});
            // These immutable multipliers are only used in the incoming pass
            // after factorization. Perform the same rounded addition once.
            left_gain_[id]=1+left_gain_[id];right_gain_[id]=1+right_gain_[id];
        }
    }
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
bool TreeTransferSolve::residual_enclosed(const std::vector<double>& x,const std::vector<long double>& rhs,double threshold) const {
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
    for(auto id:leaves_) if(!inside(diagonal_term(id),static_cast<double>(rhs[id]))) return false;
    for(const auto& f:forks_) {
        auto row=diagonal_term(f.id);
        row=ResidualBound::sub(row,ResidualBound::product(left_[f.id],{x[f.left],x[f.left]}));
        row=ResidualBound::sub(row,ResidualBound::product(right_[f.id],{x[f.right],x[f.right]}));
        if(!inside(row,static_cast<double>(rhs[f.id]))) return false;
    }
    return true;
}
#endif
void TreeTransferSolve::solve_inplace(std::vector<double>& result,double tolerance) const {
    const auto& source=result;
    if(source.size()!=size_||!(tolerance>0&&std::isfinite(tolerance)))
        throw Error(ExitCode::numerical,"Tree-transfer RHS size or tolerance mismatch");
    // Every source entry is written in postorder before it is read. Every
    // non-root internal incoming entry is written by its parent in preorder.
    // Retain capacity without clearing values that these passes overwrite;
    // only the root boundary is an input to the pass, never a warm start.
    node_source_.resize(size_);total_source_.resize(size_);
    left_source_.resize(size_);right_source_.resize(size_);incoming_.resize(size_);incoming_[root_]=0;
    double norm=0;bool valid=true;
    for(auto id:leaves_) {
        valid&=std::isfinite(source[id]);norm=std::max(norm,std::abs(source[id]));
        node_source_[id]=total_source_[id]=source[id]/static_cast<long double>(diagonal_[id]);
        valid&=std::isfinite(total_source_[id]);
    }
    for(const auto& fork:forks_) {
        const auto id=fork.id,l=fork.left,r=fork.right;
        valid&=std::isfinite(source[id]);norm=std::max(norm,std::abs(source[id]));
        left_source_[id]=(total_source_[l]+total_gain_[l]*total_source_[r])/denominator_[id];
        right_source_[id]=(total_source_[r]+total_gain_[r]*total_source_[l])/denominator_[id];
        node_source_[id]=(source[id]+left_[id]*(node_gain_[l]*right_source_[id]+node_source_[l])+
            right_[id]*(node_gain_[r]*left_source_[id]+node_source_[r]))/diagonal_[id];
        total_source_[id]=node_source_[id]+left_source_[id]+right_source_[id];
        valid&=std::isfinite(total_source_[id]);
    }
    if(!valid) throw Error(ExitCode::numerical,"Nonfinite tree-transfer RHS elimination value");
    // Total-source elimination values are dead after this postorder. Borrow
    // their existing storage for an exact contiguous snapshot of the RHS.
    // Keep the original scalar passes and returned-double residual independent.
    total_source_.assign(source.begin(),source.end());
    struct Restore {
        std::vector<double>& rhs;const std::vector<long double>& originals;bool committed=false;
        ~Restore() {if(!committed) std::copy(originals.begin(),originals.end(),rhs.begin());}
    } restore{result,total_source_};
    auto materialize=[&](NodeId id,long double incoming) {
        result[id]=static_cast<double>(node_gain_[id]*incoming+node_source_[id]);
        valid&=std::isfinite(result[id]);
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
#if defined(__linux__) && defined(__aarch64__) && defined(__GNUC__) && FLT_RADIX == 2 && LDBL_MANT_DIG == 113 && DBL_MANT_DIG == 53 && defined(NDEBUG) && defined(__OPTIMIZE__) && !defined(__FAST_MATH__)
    if(size_>=1023 && normal_arm_fp_environment() &&
       residual_enclosed(result,total_source_,tolerance*std::max(norm,1e-100))) {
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
        residual=std::max(residual,std::abs(value-total_source_[id]));
    };
    for(auto it=forks_.rbegin();it!=forks_.rend();++it) {
        const auto id=it->id,l=it->left,r=it->right;
        const auto incoming=sums[id];
        const long double left_incoming=incoming+subtotal(r,it->right_leaf);
        const long double right_incoming=incoming+subtotal(l,it->left_leaf);
        long double value=static_cast<long double>(diagonal_[id])*result[id]-recipient_[id]*incoming;
        value-=static_cast<long double>(left_[id])*result[l];value-=static_cast<long double>(right_[id])*result[r];
        valid&=std::isfinite(value);
        residual=std::max(residual,std::abs(value-total_source_[id]));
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
// Reverse accumulation through the linear factored solve. For y=A^-T b,
// the returned doubles must also satisfy the original transposed equations.
std::vector<double> TreeTransferSolve::solve_transposed(const std::vector<double>& rhs,double tolerance) const {
    if(rhs.size()!=size_ || !(tolerance>0 && std::isfinite(tolerance)))
        throw Error(ExitCode::numerical,"Invalid transposed tree-transfer RHS");
    auto& incoming_adjoint=incoming_;
    auto& total_adjoint=total_source_;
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
    for(const auto* vector:std::array<const std::vector<double>*,4>{&diagonal_,&left_,&right_,&recipient_}) bytes+=vector->capacity()*sizeof(double);
    for(const auto* vector:std::array<const std::vector<long double>*,10>{&total_gain_,&node_gain_,&left_gain_,&right_gain_,&denominator_,&node_source_,&total_source_,&left_source_,&right_source_,&incoming_}) bytes+=vector->capacity()*sizeof(long double);
    return bytes;
}
}
