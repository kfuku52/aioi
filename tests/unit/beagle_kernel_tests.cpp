// Frozen-order regression for the pinned MIT BEAGLE PP kernel.
// Reference arithmetic follows pinned BEAGLE's even/odd scalar accumulation.
#include <libhmsbeagle/beagle.h>
#include <array>
#include <bit>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <limits>
#include <vector>
#include <stdexcept>
#include <string>
#include <algorithm>
#include <cstring>
std::uint64_t rng=0x613846932714ac89ULL;
double random_value(){rng^=rng<<13;rng^=rng>>7;rng^=rng<<17;return static_cast<double>(rng%1000001)/1000000.;}
void check(int code){if(code<0)throw std::runtime_error("BEAGLE error "+std::to_string(code));}
void reference(double* out,const double* p1,const double* m1,const double* p2,const double* m2,int patterns,int cats,int start,int end){
 for(int c=0;c<cats;++c)for(int s=start;s<end;++s)for(int i=0;i<20;++i){
  const auto v=(c*patterns+s)*20;double a1=0,a2=0,b1=0,b2=0;
  for(int j=0;j<20;j+=4){a1+=m1[c*400+i*20+j]*p1[v+j];a2+=m2[c*400+i*20+j]*p2[v+j];b1+=m1[c*400+i*20+j+1]*p1[v+j+1];b2+=m2[c*400+i*20+j+1]*p2[v+j+1];a1+=m1[c*400+i*20+j+2]*p1[v+j+2];a2+=m2[c*400+i*20+j+2]*p2[v+j+2];b1+=m1[c*400+i*20+j+3]*p1[v+j+3];b2+=m2[c*400+i*20+j+3]*p2[v+j+3];}
  out[v+i]=(a1+b1)*(a2+b2);
 }
}
void reference_log_scaling(double* partials,double* scales,double* sums,int states,int cats,
                           int padded,int start,int end) {
    const int stride=padded*states;
    for(int site=start;site<end;++site) {
        double maximum=0;
        for(int category=0;category<cats;++category) for(int state=0;state<states;++state)
            maximum=std::max(maximum,partials[category*stride+site*states+state]);
        if(maximum==0) maximum=1;
        const bool divide=maximum<=1./std::numeric_limits<double>::max();
        const double inverse=divide ? 0. : 1./maximum;
        for(int category=0;category<cats;++category) for(int state=0;state<states;++state)
            if(auto& value=partials[category*stride+site*states+state]; divide) value/=maximum;
            else value*=inverse;
        scales[site]=std::log(maximum);
        if(sums) sums[site]+=scales[site];
    }
}
#if AIOI_TEST_AVX20_ENABLED && defined(__x86_64__)
#include "beagle_x86_partials.hpp"
static void check_dna_avx() {
    constexpr int patterns=17,padded=19,cats=4;
    const std::size_t count=padded*4*cats;
    std::vector<double> a(count),b(count),left(20*cats),right(20*cats),got(count,-3.),want(got);
    std::vector<int> states(patterns);
    for(std::size_t i=0;i<count;++i) {a[i]=((i*17)%91)/113.;b[i]=((i*7+1)%89)/97.;}
    for(std::size_t i=0;i<left.size();++i){left[i]=((i*3+11)%41)/43.;right[i]=((i*13+2)%47)/59.;}
    for(int i=0;i<patterns;++i) states[i]=i%5;
    const auto check_order=[&](bool compact) {
        const auto ok=compact?aioi_beagle::dna_states(got.data(),states.data(),left.data(),b.data(),right.data(),padded,cats,2,patterns):
            aioi_beagle::dna_partials(got.data(),a.data(),left.data(),b.data(),right.data(),padded,cats,2,patterns);
        if(!ok) throw std::runtime_error("DNA AVX rejected distinct partials");
        for(int k=0;k<cats;++k) for(int i=2;i<patterns;++i) for(int state=0;state<4;++state) {
            const auto pos=(k*padded+i)*4;
            const auto m=k*20+state*5;
            double x=left[m]*a[pos],y=right[m]*b[pos];
            for(int j=1;j<4;++j) {x+=left[m+j]*a[pos+j];y+=right[m+j]*b[pos+j];}
            want[pos+state]=(compact?left[m+states[i]]:x)*y;
        }
        if(std::memcmp(got.data(),want.data(),count*sizeof(double))) throw std::runtime_error("DNA AVX ordered partials mismatch");
    };
    for(bool compact:{false,true}) check_order(compact);
    // One identity on either side, both identities and an almost
    // identical matrix. Keep the padding columns nontrivial.
    for(int k=0;k<cats;++k) for(int i=0;i<4;++i) for(int j=0;j<4;++j) {
        const int p=k*20+i*5+j;
        if(k!=1) left[p]=i==j?1.:0.;
        if(k!=0) right[p]=i==j?1.:0.;
    }
    left[3*20+18]=1.-0x1p-40;
    a[2*4]=std::numeric_limits<double>::denorm_min();
    a[(2*padded+patterns-2)*4+1]=-0.;
    b[(padded+patterns-3)*4+2]=-0.;
    check_order(false);
    if(aioi_beagle::dna_partials(a.data(),a.data(),left.data(),b.data(),right.data(),padded,cats,0,patterns)||
       aioi_beagle::dna_states(b.data(),states.data(),left.data(),b.data(),right.data(),padded,cats,0,patterns))
        throw std::runtime_error("DNA AVX must delegate overlapping buffers to the scalar kernel");

    // FTZ without DAZ drops a subnormal projection even when the final
    // product alone would be normal. The original AVX loop must still run.
    std::fill(left.begin(),left.end(),4.);
    std::fill(right.begin(),right.end(),0.);
    for(int i=0;i<4;++i) right[i*5+i]=1.;
    std::fill(b.begin(),b.end(),0x1p-1023);
    std::fill(a.begin(),a.end(),1.);
    const auto csr=_mm_getcsr();
    _mm_setcsr((csr|_MM_FLUSH_ZERO_MASK)&~_MM_DENORMALS_ZERO_MASK);
    const bool ok=aioi_beagle::dna_states(got.data(),states.data(),left.data(),b.data(),right.data(),
                                           padded,1,0,patterns);
    const bool pair_ok=aioi_beagle::dna_partials(want.data(),a.data(),left.data(),b.data(),right.data(),
                                                padded,1,0,patterns);
    _mm_setcsr(csr);
    if(!pair_ok || !std::all_of(want.begin(),want.begin()+4*patterns,[](double x){return std::bit_cast<std::uint64_t>(x)==0;}))
        throw std::runtime_error("DNA AVX skipped pair projection under flush-to-zero");
    if(!ok || !std::all_of(got.begin(),got.begin()+4*patterns,[](double x){return std::bit_cast<std::uint64_t>(x)==0;}))
        throw std::runtime_error("DNA AVX skipped projection under flush-to-zero");
}
#elif defined(__aarch64__) && defined(__ARM_NEON)
#include "beagle_arm64_partials.hpp"
#endif
#if (AIOI_TEST_AVX20_ENABLED && defined(__x86_64__)) || (defined(__aarch64__) && defined(__ARM_NEON))
void check_dna_identity_range() {
    // An odd active range, distinct padding in every row, and a category
    // stride longer than the pattern count. Inactive input is deliberately NaN.
    constexpr int patterns=23,padded=27,cats=4,begin=5,end=22;
    constexpr int stride=padded*4;
    std::array<int,patterns> states{};
    std::array<double,20*cats> tip{},identity{};
    std::vector<double> src(stride*cats+2,std::numeric_limits<double>::quiet_NaN());
    std::vector<double> actual(src.size(),-8.),expected=actual;
    for(int c=0;c<cats;++c) {
        for(int row=0;row<4;++row) {
            const int m=c*20+row*5;
            identity[m+row]=1.;
            identity[m+4]=std::numeric_limits<double>::quiet_NaN();
            for(int j=0;j<5;++j) tip[m+j]=((m+j)%31+1)/33.;
        }
        for(int s=begin;s<end;++s) {
            states[s]=(s*3)%5;
            for(int i=0;i<4;++i) {
                const int v=1+c*stride+s*4+i;
                src[v]=(v%13)/17.;
                if(s==end-1) src[v]=std::ldexp(i+1.,-1030);
                expected[v]=tip[20*c+5*i+states[s]]*src[v];
            }
        }
    }
    const auto run=[&](double* dest) {
#if AIOI_TEST_AVX20_ENABLED && defined(__x86_64__)
        return aioi_beagle::dna_states(dest,states.data(),tip.data(),src.data()+1,identity.data(),
                                       padded,cats,begin,end);
#else
        for(int c=0;c<cats;++c) {
            const auto offset=c*stride+begin*4;
            if(!aioi_beagle::dna_identity_states(dest+offset,states.data()+begin,tip.data()+20*c,
                    src.data()+1+offset,identity.data()+20*c,end-begin)) return false;
        }
        return true;
#endif
    };
    if(!run(actual.data()+1) || std::memcmp(actual.data(),expected.data(),expected.size()*sizeof(double)))
        throw std::runtime_error("CPU4 identity projection changed a padded range");
    const auto original=src;
    for(int shift:{0,1,2})
        if(run(src.data()+shift) || std::memcmp(src.data(),original.data(),src.size()*sizeof(double)))
            throw std::runtime_error("CPU4 identity accepted overlapping partial buffers");
}

template<int States,int patterns=11>
void check_log_scaling() {
    constexpr int padded=patterns+2;
    const int stride=padded*States;
    std::vector<double> input(4*stride,-4);
    for(int category=0;category<4;++category) for(int site=0;site<patterns;++site) {
        for(int state=0;state<States;++state) {
            const int exponent=(37*site+19*category+state)%220-170;
            double value=std::ldexp(1.+(state+site)/64.,exponent);
            if(site==0) value=0;
            if(site==1) value=1;
            if(site==2) value=state%2?0.:-0.;
            if(site==3) value=state%2 ? 0. : std::ldexp(1.+state/64.,-1030);
            if(site==4) value=std::ldexp(1.+state/64.,-1023);
            // One complete four-site group needs no normalization.
            if(site>=12 && site<16) value=site%2?1.:0.;
            input[category*stride+site*States+state]=value;
        }
    }
    for(bool cumulative:{false,true}) {
        auto expected=input,actual=input;
        std::vector<double> scales(padded,-9),sums(padded,1.25),want_scales=scales,want_sums=sums;
        reference_log_scaling(expected.data(),want_scales.data(),cumulative?want_sums.data():nullptr,
                              States,4,padded,0,patterns);
        aioi_beagle::scale_four_categories<States>(actual.data(),scales.data(),
            cumulative?sums.data():nullptr,patterns,padded);
        auto same=[](const auto& a,const auto& b){return std::memcmp(a.data(),b.data(),a.size()*sizeof(double))==0;};
        if(!same(actual,expected)||!same(scales,want_scales)||!same(sums,want_sums))
            throw std::runtime_error("Four-category log scaling differs from the ordered scalar reference");
    }
}
#endif
void check_partition_log_scaling(int states,int cats,long vector_flag=BEAGLE_FLAG_VECTOR_NONE) {
    // The gap in the ordered partition IDs makes BEAGLE compute all boundaries
    // (including both empty ranges) without reordering any actual sites.
    constexpr std::array bounds{0,3,3,12,13,17,17};
    constexpr int patterns=bounds.back(), partitions=bounds.size()-1;
    const long flags=BEAGLE_FLAG_PROCESSOR_CPU|BEAGLE_FLAG_PRECISION_DOUBLE|vector_flag|
        BEAGLE_FLAG_THREADING_NONE|BEAGLE_FLAG_SCALING_MANUAL|BEAGLE_FLAG_SCALERS_LOG;
    BeagleInstanceDetails details{};
    const int instance=beagleCreateInstance(2,3,0,states,patterns,1,1,cats,3,nullptr,0,flags,flags,&details);
    check(instance);
    const int width=patterns*states*cats;
    std::vector<double> input(width,0.5),ones(width,1.),identity(cats*states*states,0.);
    std::vector<double> weights(cats,0.),frequencies(states,0.),pattern_weights(patterns,1.);
    weights[0]=frequencies[0]=1.;
    for(int c=0;c<cats;++c) for(int i=0;i<states;++i) identity[(c*states+i)*states+i]=1.;
    check(beagleSetPartials(instance,0,input.data()));
    check(beagleSetPartials(instance,1,ones.data()));
    check(beagleSetTransitionMatrix(instance,0,identity.data(),1.));
    check(beagleSetCategoryWeights(instance,0,weights.data()));
    check(beagleSetStateFrequencies(instance,0,frequencies.data()));
    check(beagleSetPatternWeights(instance,pattern_weights.data()));
    std::vector<int> ids(patterns);
    for(int p=0;p<partitions;++p) std::fill(ids.begin()+bounds[p],ids.begin()+bounds[p+1],p);
    check(beagleSetPatternPartitions(instance,partitions,ids.data()));

    // Seed both scale buffers with a nonzero log factor. Identity transitions
    // and a unit second child leave the first child's values exact before scaling.
    const BeagleOperation seed{2,2,BEAGLE_OP_NONE,0,0,1,0};
    check(beagleUpdatePartials(instance,&seed,1,BEAGLE_OP_NONE));
    constexpr std::array maxima{0.,1.,0x1p-1030,0x1p-1024,0x1.8p-1023,0.7,3.25};
    for(int c=0;c<cats;++c) for(int site=0;site<patterns;++site) for(int i=0;i<states;++i) {
        const double fraction=c==site%cats && i==site*7%states ? 1. : (c*11+site+i)%32/32.;
        input[(c*patterns+site)*states+i]=maxima[site%maxima.size()]*fraction;
    }
    check(beagleSetPartials(instance,0,input.data()));
    for(int p=0;p<partitions;++p) for(bool cumulative:{false,true}) {
        const int start=bounds[p],end=bounds[p+1];
        std::vector<double> expected(width,2.),local(patterns,std::log(0.5)),sums=local;
        check(beagleSetPartials(instance,2,expected.data()));
        check(beagleCopyScaleFactors(instance,0,2));
        check(beagleCopyScaleFactors(instance,1,2));
        BeagleOperationByPartition op{2,0,BEAGLE_OP_NONE,0,0,1,0,p,cumulative?1:BEAGLE_OP_NONE};
        check(beagleUpdatePartialsByPartition(instance,&op,1));
        for(int c=0;c<cats;++c) {
            const int offset=(c*patterns+start)*states;
            std::copy_n(input.begin()+offset,(end-start)*states,expected.begin()+offset);
        }
        reference_log_scaling(expected.data(),local.data(),cumulative?sums.data():nullptr,
                              states,cats,patterns,start,end);
        auto verify=[&](const char* name,const auto& actual,const auto& want) {
            for(std::size_t i=0;i<want.size();++i)
                if(std::bit_cast<std::uint64_t>(actual[i])!=std::bit_cast<std::uint64_t>(want[i]))
                    throw std::runtime_error(std::string(details.implName)+" "+name+" mismatch at "+
                        std::to_string(i)+" cats="+std::to_string(cats)+" partition="+std::to_string(p)+
                        " cumulative="+std::to_string(cumulative));
        };
        std::vector<double> actual(width);
        check(beagleGetPartials(instance,2,BEAGLE_OP_NONE,actual.data()));
        verify("partials",actual,expected);
        // The pinned CPU getScaleFactors is a no-op. The all-ones child has
        // log likelihood zero at every site, exposing each scale word directly.
        const int root=1,zero=0;
        for(int scale:{0,1}) {
            double total=0.;
            check(beagleCalculateRootLogLikelihoods(instance,&root,&zero,&zero,&scale,1,&total));
            std::vector<double> sites(patterns);
            check(beagleGetSiteLogLikelihoods(instance,sites.data()));
            verify(scale?"cumulative":"local",sites,scale?sums:local);
        }
        // Buffer 2 still contains the uniform seed. Read repeated sources,
        // partial groups and the running sum itself after a complete group.
        const int target=1;
        constexpr std::array sources{0,2,0,0,2,0,2,2,0,2,0,2,0,0,2};
        for(int count:{1,2,3,4,6,7,8,15}) for(bool alias:{false,true}) {
            auto ids=sources;
            if(alias) ids[std::min(5,count-1)]=target;
            check(beagleCopyScaleFactors(instance,target,2));
            std::vector<double> expected_sum(patterns,std::log(0.5)),actual_sum(patterns);
            for(int k=0;k<count;++k) for(int site=0;site<patterns;++site)
                expected_sum[site]+=ids[k]==0 ? local[site] :
                    ids[k]==target ? expected_sum[site] : std::log(0.5);
            check(beagleAccumulateScaleFactors(instance,ids.data(),count,target));
            double total=0.;
            check(beagleCalculateRootLogLikelihoods(instance,&root,&zero,&zero,&target,1,&total));
            check(beagleGetSiteLogLikelihoods(instance,actual_sum.data()));
            verify("ordered log accumulation",actual_sum,expected_sum);
        }
    }
    check(beagleFinalizeInstance(instance));
}
void check_subnormal_root_likelihood() {
    for(int states:{4,20}) for(int cats:{1,4}) {
        const long flags=BEAGLE_FLAG_PROCESSOR_CPU|BEAGLE_FLAG_PRECISION_DOUBLE|
            BEAGLE_FLAG_THREADING_NONE|BEAGLE_FLAG_SCALING_MANUAL|BEAGLE_FLAG_SCALERS_LOG|
            BEAGLE_FLAG_VECTOR_NONE;
        BeagleInstanceDetails details{};
        const int instance=beagleCreateInstance(2,3,0,states,1,1,2,cats,1,nullptr,0,flags,flags,&details);
        check(instance);
        std::vector<double> tip(states,0.);
        tip.front()=std::ldexp(1.,-530);
        std::vector<double> matrix(cats*states*states,0.),frequency(states,1./states),weights(cats,1./cats);
        for(int cat=0;cat<cats;++cat) for(int i=0;i<states;++i) matrix[(cat*states+i)*states+i]=1.;
        check(beagleSetTipPartials(instance,0,tip.data()));
        check(beagleSetTipPartials(instance,1,tip.data()));
        check(beagleSetTransitionMatrix(instance,0,matrix.data(),1.));
        check(beagleSetTransitionMatrix(instance,1,matrix.data(),1.));
        check(beagleSetStateFrequencies(instance,0,frequency.data()));
        check(beagleSetCategoryWeights(instance,0,weights.data()));
        const double pattern_weight=1.;
        check(beagleSetPatternWeights(instance,&pattern_weight));
        const BeagleOperation op{2,0,BEAGLE_OP_NONE,0,0,1,1};
        check(beagleUpdatePartials(instance,&op,1,BEAGLE_OP_NONE));
        const int root=2,zero=0;
        double actual=0.;
        const int result=beagleCalculateRootLogLikelihoods(instance,&root,&zero,&zero,&zero,1,&actual);
        check(beagleFinalizeInstance(instance));
        check(result);
        const double expected=2*std::log(tip.front())+std::log(frequency.front());
        if(!(std::abs(actual-expected)<1e-12))
            throw std::runtime_error("BEAGLE root likelihood changed after scaling subnormal partials");
    }
}
// A full range can bypass identity projections or use dense NEON.
// Five-site partitions use the original CPU4 pair loop on Arm.
static void check_dna_pair_partitions(bool dense) {
    constexpr int patterns=35,cats=4,width=patterns*4*cats;
    const long flags=BEAGLE_FLAG_PROCESSOR_CPU|BEAGLE_FLAG_PRECISION_DOUBLE|BEAGLE_FLAG_VECTOR_NONE|
        BEAGLE_FLAG_THREADING_NONE|BEAGLE_FLAG_SCALING_MANUAL|BEAGLE_FLAG_SCALERS_LOG;
    BeagleInstanceDetails info{};
    const int h=beagleCreateInstance(2,3,0,4,patterns,1,2,cats,1,nullptr,0,flags,flags,&info);
    check(h);
    std::vector<double> p(width),q(width),full(width),pieces(width),tips(4*patterns,1.),weights(patterns,1.);
    std::vector<int> ids(patterns);
    for(int i=0;i<patterns;++i) ids[i]=i/5;
    for(int i=0;i<width;++i) {
        p[i]=((i*7+1)%101)/103.;
        q[i]=((i*19+3)%107)/109.;
    }
    p[5]=std::numeric_limits<double>::denorm_min();
    q[2*patterns*4-2]=-0.;
    check(beagleSetTipPartials(h,0,tips.data()));
    check(beagleSetTipPartials(h,1,tips.data()));
    check(beagleSetPatternWeights(h,weights.data()));
    check(beagleSetPartials(h,0,p.data()));
    check(beagleSetPartials(h,1,q.data()));
    for(int side=0;side<2;++side) {
        std::vector<double> m(16*cats);
        for(int k=0;k<cats;++k) for(int i=0;i<4;++i) for(int j=0;j<4;++j)
            m[k*16+4*i+j]=dense ? double((k*11+side*5+i*41+j*19+7)%113)/119. :
                (k==side || k>=2)?double(i==j):double((i*41+j*19+7)%113)/119.;
        if(side==0) m.back()=1.-0x1p-41;
        check(beagleSetTransitionMatrix(h,side,m.data(),1.));
    }
    BeagleOperation whole{2,BEAGLE_OP_NONE,BEAGLE_OP_NONE,0,0,1,1};
    check(beagleUpdatePartials(h,&whole,1,BEAGLE_OP_NONE));
    check(beagleGetPartials(h,2,BEAGLE_OP_NONE,full.data()));
    check(beagleSetPatternPartitions(h,7,ids.data()));
    check(beagleSetPartials(h,2,pieces.data()));
    for(int i=0;i<7;++i) {
        BeagleOperationByPartition part{2,BEAGLE_OP_NONE,BEAGLE_OP_NONE,0,0,1,1,i,BEAGLE_OP_NONE};
        check(beagleUpdatePartialsByPartition(h,&part,1));
    }
    check(beagleGetPartials(h,2,BEAGLE_OP_NONE,pieces.data()));
    check(beagleFinalizeInstance(h));
    for(int i=0;i<width;++i)
        if(std::bit_cast<std::uint64_t>(full[i])!=std::bit_cast<std::uint64_t>(pieces[i]))
            throw std::runtime_error("CPU4 partial pair changed with partition width");
}
int main(int argc,char** argv){
 std::uint64_t checks=0,mismatches=0;bool vector_seen=false;bool require_vector=argc>1&&std::string(argv[1])=="--require-vector";
#if AIOI_TEST_AVX20_ENABLED && (defined(__x86_64__) || defined(_M_X64)) && (defined(__GNUC__) || defined(__clang__))
 __builtin_cpu_init();require_vector|=__builtin_cpu_supports("avx");
#endif
 try{
    check_subnormal_root_likelihood();
    check_dna_pair_partitions(false);
    check_dna_pair_partitions(true);
    for(int states:{4,20}) for(int cats:{1,4,5}) check_partition_log_scaling(states,cats);
    check_partition_log_scaling(5,4); // Generic CPU with an ineligible state count.
#if AIOI_TEST_AVX20_ENABLED && defined(__x86_64__)
    if(__builtin_cpu_supports("avx")) {
        check_partition_log_scaling(20,4,BEAGLE_FLAG_VECTOR_AVX);
        check_log_scaling<4>();check_log_scaling<20>();check_log_scaling<4,19>();check_dna_avx();check_dna_identity_range();
    }
#elif defined(__aarch64__) && defined(__ARM_NEON)
    check_log_scaling<4>();check_log_scaling<20>();check_dna_identity_range();
    {
        std::array<double,34> a{},b{};
        a.fill(0.5);
        b.fill(0.75);
        const auto original=a;
        for(int shift:{0,1,2})
            if(aioi_beagle::dna_dense_pair(a.data()+shift,a.data(),b.data(),b.data(),b.data(),8) ||
               aioi_beagle::dna_dense_pair(a.data()+shift,b.data(),b.data(),a.data(),b.data(),8) ||
               a!=original) throw std::runtime_error("Dense CPU4 accepted overlapping partials");
    }
#endif
for(bool vector:{false,true})for(int patterns:{1,4,6,11,17,119,256})for(int cats:{1,5,9}){
  const long flags=BEAGLE_FLAG_PROCESSOR_CPU|BEAGLE_FLAG_PRECISION_DOUBLE|BEAGLE_FLAG_THREADING_NONE|BEAGLE_FLAG_SCALING_MANUAL|BEAGLE_FLAG_SCALERS_LOG|(vector?BEAGLE_FLAG_VECTOR_AVX:BEAGLE_FLAG_VECTOR_NONE);
  BeagleInstanceDetails details{};int instance=beagleCreateInstance(2,3,0,20,patterns,1,2,cats,1,nullptr,0,flags,flags,&details);
  if(instance<0&&vector){if(require_vector)throw std::runtime_error("Required vector resource unavailable");continue;}check(instance);
  vector_seen|=vector;if(patterns==1&&cats==1)std::cout<<"Backend "<<details.implName<<'\n';
  const auto width=static_cast<std::size_t>(patterns)*cats*20;std::vector<double> p1(width),p2(width),m1(cats*400),m2(cats*400),out(width),expected(width),weights(patterns,1),tips(patterns*20,1);
  check(beagleSetTipPartials(instance,0,tips.data()));check(beagleSetTipPartials(instance,1,tips.data()));check(beagleSetPatternWeights(instance,weights.data()));
  const int cut=patterns/3;std::vector<int> partitions(patterns,0);if(cut>0)for(int s=cut;s<patterns;++s)partitions[s]=1;check(beagleSetPatternPartitions(instance,cut>0?2:1,partitions.data()));
  // Reconfiguration must release the preceding scratch allocation, including
  // switching down and back up without losing partition boundaries.
  std::vector<int> single_partition(patterns,0);check(beagleSetPatternPartitions(instance,1,single_partition.data()));
  check(beagleSetPatternPartitions(instance,cut>0?2:1,partitions.data()));
  for(int trial=0;trial<20;++trial){
   for(std::size_t k=0;k<width;++k){p1[k]=trial%4==3?std::ldexp(random_value(),-int(k%510)):random_value();p2[k]=trial%4==3?std::ldexp(random_value(),-int(k%510)):random_value();if(k%17==0)p1[k]=0;if(k%23==0)p2[k]=0;if(k%29==0)p2[k]=-0.0;}
   for(int c=0;c<cats;++c)for(int i=0;i<20;++i){double sum1=0,sum2=0;for(int j=0;j<20;++j){m1[c*400+i*20+j]=random_value();sum1+=m1[c*400+i*20+j];m2[c*400+i*20+j]=random_value();sum2+=m2[c*400+i*20+j];}for(int j=0;j<20;++j){m1[c*400+i*20+j]/=sum1;m2[c*400+i*20+j]/=sum2;}}
   if(trial<16 && trial%4<3)for(int c=0;c<cats;++c)if(c==0||trial%4==2)for(int i=0;i<20;++i)for(int j=0;j<20;++j){m1[c*400+i*20+j]=i==j?1:0;if(trial%4!=1)m2[c*400+i*20+j]=i==j?1:0;}
   // A single zero edge can occur on either side. Include tails,
   // partition offsets, subnormals and a late out-of-range operand.
   if(trial>=16) {
    auto& fixed=trial%2 ? p2 : p1;
    auto& matrix=trial%2 ? m2 : m1;
    for(auto& x:fixed) if(x==0.) x=0.;
    fixed[1]=std::numeric_limits<double>::denorm_min();
    if(trial>=18) fixed.back()=3.;
    for(int c=0;c<cats;++c) for(int i=0;i<20;++i) for(int j=0;j<20;++j)
     matrix[c*400+i*20+j]=i==j?1.:0.;
   }
   // A nearly identity matrix must retain its small off-diagonal contribution.
   if(trial==14)for(int c=0;c<cats;++c){for(int i=0;i<20;++i)for(int j=0;j<20;++j)m1[c*400+i*20+j]=m2[c*400+i*20+j]=i==j?1:0;m1[c*400+1]=1e-18;}
   check(beagleSetTransitionMatrix(instance,0,m1.data(),1));check(beagleSetTransitionMatrix(instance,1,m2.data(),1));
   for(int mode=0;mode<5;++mode){
    check(beagleSetPartials(instance,0,p1.data()));check(beagleSetPartials(instance,1,p2.data()));std::fill(expected.begin(),expected.end(),1.125);check(beagleSetPartials(instance,2,expected.data()));
    int dest=mode==3?0:mode==4?1:2;
    if(mode==3){expected=p1;reference(expected.data(),expected.data(),m1.data(),p2.data(),m2.data(),patterns,cats,0,patterns);}
    else if(mode==4){expected=p2;reference(expected.data(),p1.data(),m1.data(),expected.data(),m2.data(),patterns,cats,0,patterns);}
    else reference(expected.data(),p1.data(),m1.data(),p2.data(),m2.data(),patterns,cats,mode==2&&cut>0?cut:0,mode==1&&cut>0?cut:patterns);
    if((mode==1||mode==2)&&cut>0){BeagleOperationByPartition op{dest,BEAGLE_OP_NONE,BEAGLE_OP_NONE,0,0,1,1,mode==1?0:1,BEAGLE_OP_NONE};check(beagleUpdatePartialsByPartition(instance,&op,1));}
    else{BeagleOperation op{dest,BEAGLE_OP_NONE,BEAGLE_OP_NONE,0,0,1,1};check(beagleUpdatePartials(instance,&op,1,BEAGLE_OP_NONE));}
    check(beagleGetPartials(instance,dest,BEAGLE_OP_NONE,out.data()));for(std::size_t k=0;k<width;++k){++checks;if(std::bit_cast<std::uint64_t>(expected[k])!=std::bit_cast<std::uint64_t>(out[k])){if(++mismatches<5)std::cerr<<"Mismatch vector="<<vector<<" patterns="<<patterns<<" cats="<<cats<<" trial="<<trial<<" mode="<<mode<<" index="<<k<<'\n';}}
   }
  }
  check(beagleFinalizeInstance(instance));
 }
 if(require_vector&&!vector_seen)throw std::runtime_error("Vector tests did not run");std::cout<<"Bit comparisons="<<checks<<" mismatches="<<mismatches<<" vector="<<vector_seen<<'\n';return mismatches?1:0;
 }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
}
