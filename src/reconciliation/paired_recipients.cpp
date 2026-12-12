#include "aioi/detail/paired_recipients.hpp"
#include "aioi/error.hpp"
#include "aioi/timing.hpp"
#include "aioi/memory.hpp"
#include <bit>
#include <cfloat>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <stdexcept>
#include <string_view>

#if defined(__linux__) && defined(__aarch64__) && defined(__GNUC__) && !defined(__clang__) && __GNUC__ == 13 && \
    FLT_EVAL_METHOD == 0 && FLT_RADIX == 2 && LDBL_MANT_DIG == 113 && DBL_MANT_DIG == 53 && \
    __BYTE_ORDER__ == __ORDER_LITTLE_ENDIAN__ && \
    defined(NDEBUG) && defined(__OPTIMIZE__) && !defined(__FAST_MATH__)
#define AIOI_ARM_PAIRED_CERTIFICATE 1
#endif

namespace aioi::detail {
PairedRecipients::PairedRecipients(const std::vector<RecipientFork>& forks,const std::vector<std::size_t>& counts,NodeId root):forks_(forks),counts_(counts),root_(root) {
    if(counts.empty()||root>=counts.size()) invalid("Paired recipient layout shape mismatch");
    const auto n=counts.size();std::vector<unsigned> parents(n,0);std::vector<bool> ready(n,true);
    internal_.resize(n);
    for(const auto& f:forks) {
        if(f.id>=n||f.left>=n||f.right>=n||internal_[f.id]||f.id==f.left||f.id==f.right||f.left==f.right) invalid("Paired recipient fork outside binary layout");
        internal_[f.id]=true;ready[f.id]=false;++parents[f.left];++parents[f.right];
    }
    std::vector<std::size_t> subtree(n,1),incomparable(n,0);
    for(const auto& f:forks) {
        if(!ready[f.left]||!ready[f.right]) invalid("Paired recipient forks must be postordered");
        subtree[f.id]+=subtree[f.left];subtree[f.id]+=subtree[f.right];ready[f.id]=true;
    }
    for(auto it=forks.rbegin();it!=forks.rend();++it) {
        incomparable[it->left]=incomparable[it->id]+subtree[it->right];incomparable[it->right]=incomparable[it->id]+subtree[it->left];
    }
    for(std::size_t i=0;i<n;++i) if(parents[i]!=(i==root?0U:1U)||counts[i]!=incomparable[i]) invalid("Paired recipient counts or connectivity differ from layout");
}
#if AIOI_ARM_PAIRED_CERTIFICATE
namespace {
using DoubleDouble=std::array<double,2>;
constexpr double minimum_magnitude=0x1p-500;
constexpr double maximum_input=0x1p500;
DoubleDouble normalized(double high,double correction) {
    const double sum=high+correction;
    return {sum,correction+(high-sum)};
}
DoubleDouble add(DoubleDouble lhs,DoubleDouble rhs) {
    const double high=lhs[0]+rhs[0];
    const double part=high-lhs[0];
    const double error=(lhs[0]-(high-part))+(rhs[0]-part);
    return normalized(high,error+(lhs[1]+rhs[1]));
}
DoubleDouble quotient(DoubleDouble numerator,double denominator) {
    const double high=numerator[0]/denominator;
    const double remaining=std::fma(-high,denominator,numerator[0])+numerator[1];
    return normalized(high,remaining/denominator);
}
bool rounds_to_high(DoubleDouble value,double error) {
    const auto [high,correction]=value;
    if(!(high>=0x1p-515 && high<=0x1p515) || !std::isfinite(correction)) return false;
    const auto bits=std::bit_cast<std::uint64_t>(high);
    const auto exponent=bits>>52;
    // At a power of two the lower rounding margin is half the upper one.
    // The error bound is narrower than either margin in the accepted range.
    const bool below_power=correction<0 && (bits&0x000fffffffffffffULL)==0;
    const double half_gap=std::bit_cast<double>((exponent-53-below_power)<<52);
    return half_gap-std::abs(correction)>error;
}
bool normal_fp() {
    std::uint64_t control=0;
    __asm__ volatile("mrs %0, fpcr" : "=r"(control));
    constexpr std::uint64_t special=(3ULL<<22)|(1ULL<<24)|(0x1fULL<<8)|(1ULL<<15)|3ULL;
    return (control&special)==0;
}
}
template<std::size_t Lanes>
bool PairedRecipients::certified_means(const std::array<const std::vector<double>*,Lanes>& inputs,
        const std::array<std::vector<double>*,Lanes>& outputs,PairedRecipientStatistics& statistics) const {
    using Row=std::array<DoubleDouble,Lanes>;
    static_assert(sizeof(Row)<=sizeof(Pair));
    const auto n=counts_.size();
    subtree_.resize(n);ancestors_.resize(n);
    for(auto* output:outputs) output->resize(n);
    // Reuse the byte storage of the two binary128 scratch rows. The legacy
    // pass initializes every row it reads if this certificate is inconclusive.
    const auto save=[](std::vector<Pair>& rows,NodeId id,const Row& value) {
        std::memcpy(rows.data()+id,&value,sizeof(value));
    };
    const auto load=[](const std::vector<Pair>& rows,NodeId id) {
        Row value;
        std::memcpy(&value,rows.data()+id,sizeof(value));
        return value;
    };
    const auto valid=[](double x) {
        return x==0. ? !std::signbit(x) : x>=minimum_magnitude && x<=maximum_input;
    };
    for(std::size_t i=0;i<n;++i) {
        Row row{};
        for(std::size_t lane=0;lane<Lanes;++lane) {
            const auto value=(*inputs[lane])[i];
            if(!valid(value)) return false;
            row[lane]={value,0.};
        }
        save(subtree_,i,row);
    }
    for(const auto& f:forks_) {
        auto sum=load(subtree_,f.id);
        const auto left=load(subtree_,f.left),right=load(subtree_,f.right);
        for(std::size_t lane=0;lane<Lanes;++lane) sum[lane]=add(add(sum[lane],left[lane]),right[lane]);
        save(subtree_,f.id,sum);
    }
    for(auto* output:outputs) (*output)[root_]=0.;
    save(ancestors_,root_,{});
    const auto total=load(subtree_,root_);
    const auto size=static_cast<double>(n);
    // The direct sum in the incoming pass adds nonnegative disjoint subtrees.
    // The relative bound charges both replays, including the final quotient.
    // Legacy total-minus-subtree-minus-ancestors incurs an extra absolute
    // binary128 error proportional to the full mass, even for a small row.
    const double relative=0x1p-88*(16.*size+64.);
    const double subtracted_error=0x1p-107*(16.*size+64.);
    std::array<std::size_t,Lanes> exceptional{};
    std::size_t explicit_terms=0;
    for(auto it=forks_.rbegin();it!=forks_.rend();++it) {
        const auto incoming=load(ancestors_,it->id);
        const std::array child{it->left,it->right};
        const std::array other{load(subtree_,it->right),load(subtree_,it->left)};
        for(unsigned side=0;side<2;++side) {
            const auto id=child[side];
            const double divisor=static_cast<double>(counts_[id]);
            Row sums{};
            for(std::size_t lane=0;lane<Lanes;++lane) {
                auto& output=(*outputs[lane])[id];
                sums[lane]=add(incoming[lane],other[side][lane]);
                if(total[lane][0]==0.) {output=0.;continue;}
                const auto entire=total[lane][0];
                const auto mass=sums[lane][0];
                const auto threshold=1e-10*entire;
                // At the cutoff, rounding the binary64 mass and threshold
                // costs less than the margin scaled by the entire lane mass.
                if(std::abs(mass-threshold)<=entire*relative) return false;
                const bool positive=mass<threshold;
                exceptional[lane]+=positive;
                if constexpr(Lanes==1) {
                    // On smaller trees the legacy exception sums its
                    // individual nonnegative recipient terms. The same
                    // outward bound covers that binary128 order as well.
                    if(n<63 && positive) explicit_terms+=counts_[id];
                }
                if(mass==0.) {output=0.;continue;}
                const auto divided=quotient(sums[lane],divisor);
                const double error=std::abs(divided[0])*relative+(positive?0.:entire*subtracted_error/divisor);
                if(!rounds_to_high(divided,error)) return false;
                output=divided[0];
            }
            if(internal_[id]) save(ancestors_,id,sums);
        }
    }
    statistics.explicit_terms+=explicit_terms;
    for(const auto count:exceptional) {
        statistics.positive_calls+=count!=0;
        statistics.positive_rows+=count;
    }
    return true;
}
#endif
bool PairedRecipients::try_certified_single_projection(const std::vector<double>& input,std::vector<double>& output,
                                          PairedRecipientStatistics& statistics) const {
#if AIOI_ARM_PAIRED_CERTIFICATE
    if(input.size()!=counts_.size() || &input==&output || !normal_fp()) return false;
    timing_count(TimingCounter::arm_recipient_single_checks);
    if(!certified_means<1>({&input},{&output},statistics)) return false;
    timing_count(TimingCounter::arm_recipient_single_certified);
    return true;
#else
    (void)input;(void)output;(void)statistics;
    return false;
#endif
}
PairedRecipientStatistics PairedRecipients::means(const std::vector<double>& u,const std::vector<double>& v,std::vector<double>& um,std::vector<double>& vm) const {
    const auto n=counts_.size();
    if(u.size()!=n||v.size()!=n||&um==&vm||&u==&um||&u==&vm||&v==&um||&v==&vm) throw Error(ExitCode::numerical,"Paired recipient input/output shape or alias mismatch");
#if AIOI_ARM_PAIRED_CERTIFICATE
    static const std::string_view mode=[] {
        const auto* value=std::getenv("AIOI_TEST_ARM_PAIRED_RECIPIENTS");
        return value?std::string_view(value):std::string_view{};
    }();
    PairedRecipientStatistics candidate;
    std::vector<double> audit_u,audit_v;
    if(n>=63 && n<=8191 && mode!="off" && !MemoryBudget::current() && normal_fp()) {
        timing_count(TimingCounter::arm_recipient_pair_checks);
        if(certified_means<2>({&u,&v},{&um,&vm},candidate)) {
            timing_count(TimingCounter::arm_recipient_pair_certified);
            if(mode!="audit") return candidate;
            audit_u=um;audit_v=vm;
        }
    }
#endif
    subtree_.resize(n);ancestors_.resize(n);um.resize(n);vm.resize(n);ancestors_[root_]={0,0};
    for(std::size_t i=0;i<n;++i) subtree_[i]={u[i],v[i]};
    for(const auto& f:forks_) for(unsigned lane=0;lane<2;++lane) {
        subtree_[f.id][lane]+=subtree_[f.left][lane];subtree_[f.id][lane]+=subtree_[f.right][lane];
    }
    um[root_]=vm[root_]=0;
    if(forks_.empty()) return {};
    const auto total=subtree_[root_];for(auto& rows:exceptions_) rows.clear();
    const Pair small{1e-10L*total[0],1e-10L*total[1]};
    // Only internal children need their ancestor sum again. Complete each
    // recipient row as soon as its parent publishes the sum.
    for(auto it=forks_.rbegin();it!=forks_.rend();++it) {
        const Pair above{ancestors_[it->id][0]+u[it->id],ancestors_[it->id][1]+v[it->id]};
        for(auto child:{it->left,it->right}) {
            if(internal_[child]) ancestors_[child]=above;
            const auto count=static_cast<long double>(counts_[child]);
            for(unsigned lane=0;lane<2;++lane) {
                const auto sum=total[lane]-subtree_[child][lane]-above[lane];
                if(sum<small[lane]) exceptions_[lane].push_back(child);
                else (lane?vm[child]:um[child])=static_cast<double>(sum/count);
            }
        }
    }
    PairedRecipientStatistics statistics;
    if(!exceptions_[0].empty()||!exceptions_[1].empty()) {
        TimingScope phase(TimingPhase::optimized_recipient_positive);
        incomparable_.resize(n);incomparable_[root_]={0,0};
        for(auto it=forks_.rbegin();it!=forks_.rend();++it) for(unsigned lane=0;lane<2;++lane) {
            incomparable_[it->left][lane]=incomparable_[it->id][lane]+subtree_[it->right][lane];
            incomparable_[it->right][lane]=incomparable_[it->id][lane]+subtree_[it->left][lane];
        }
        for(unsigned lane=0;lane<2;++lane) {
            statistics.positive_calls+=!exceptions_[lane].empty();statistics.positive_rows+=exceptions_[lane].size();
            for(auto i:exceptions_[lane]) (lane?vm[i]:um[i])=static_cast<double>(incomparable_[i][lane]/static_cast<long double>(counts_[i]));
        }
    }
#if AIOI_ARM_PAIRED_CERTIFICATE
    if(!audit_u.empty() && (std::memcmp(audit_u.data(),um.data(),n*sizeof(double)) ||
       std::memcmp(audit_v.data(),vm.data(),n*sizeof(double)) || candidate.positive_calls!=statistics.positive_calls ||
       candidate.positive_rows!=statistics.positive_rows))
        throw std::logic_error("Certified paired recipient projection differs from binary128");
#endif
    return statistics;
}
std::size_t PairedRecipients::working_memory_bytes() const {
    return sizeof(*this)+(internal_.capacity()+7)/8+(subtree_.capacity()+ancestors_.capacity()+incomparable_.capacity())*sizeof(Pair)
        +(exceptions_[0].capacity()+exceptions_[1].capacity())*sizeof(NodeId);
}
}
