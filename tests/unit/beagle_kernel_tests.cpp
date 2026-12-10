// Frozen-order regression for the pinned MIT BEAGLE PP kernel.
// Reference arithmetic follows pinned BEAGLE's even/odd scalar accumulation.
#include <libhmsbeagle/beagle.h>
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
    for(bool compact:{false,true}) {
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
    }
    if(aioi_beagle::dna_partials(a.data(),a.data(),left.data(),b.data(),right.data(),padded,cats,0,patterns)||
       aioi_beagle::dna_states(b.data(),states.data(),left.data(),b.data(),right.data(),padded,cats,0,patterns))
        throw std::runtime_error("DNA AVX must delegate overlapping buffers to the scalar kernel");
}
#elif defined(__aarch64__) && defined(__ARM_NEON)
#include "beagle_arm64_partials.hpp"
#endif
#if (AIOI_TEST_AVX20_ENABLED && defined(__x86_64__)) || (defined(__aarch64__) && defined(__ARM_NEON))
template<int States>
void check_log_scaling() {
    constexpr int patterns=11, padded=13;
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
            input[category*stride+site*States+state]=value;
        }
    }
    for(bool cumulative:{false,true}) {
        auto expected=input,actual=input;
        std::vector<double> scales(padded,-9),sums(padded,1.25),want_scales=scales,want_sums=sums;
        for(int site=0;site<patterns;++site) {
            double maximum=0;
            for(int category=0;category<4;++category) for(int state=0;state<States;++state)
                maximum=std::max(maximum,input[category*stride+site*States+state]);
            if(maximum==0) maximum=1;
            const bool divide=maximum<=1./std::numeric_limits<double>::max();
            const double inverse=divide ? 0. : 1./maximum;
            for(int category=0;category<4;++category) for(int state=0;state<States;++state)
                if(auto& value=expected[category*stride+site*States+state]; divide) value/=maximum;
                else value*=inverse;
            want_scales[site]=std::log(maximum);
            if(cumulative) want_sums[site]+=want_scales[site];
        }
        aioi_beagle::scale_four_categories<States>(actual.data(),scales.data(),
            cumulative?sums.data():nullptr,patterns,padded);
        auto same=[](const auto& a,const auto& b){return std::memcmp(a.data(),b.data(),a.size()*sizeof(double))==0;};
        if(!same(actual,expected)||!same(scales,want_scales)||!same(sums,want_sums))
            throw std::runtime_error("Four-category log scaling differs from the ordered scalar reference");
    }
}
#endif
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
int main(int argc,char** argv){
 std::uint64_t checks=0,mismatches=0;bool vector_seen=false;bool require_vector=argc>1&&std::string(argv[1])=="--require-vector";
#if AIOI_TEST_AVX20_ENABLED && (defined(__x86_64__) || defined(_M_X64)) && (defined(__GNUC__) || defined(__clang__))
 __builtin_cpu_init();require_vector|=__builtin_cpu_supports("avx");
#endif
 try{
    check_subnormal_root_likelihood();
#if AIOI_TEST_AVX20_ENABLED && defined(__x86_64__)
    if(__builtin_cpu_supports("avx")) {check_log_scaling<4>();check_log_scaling<20>();check_dna_avx();}
#elif defined(__aarch64__) && defined(__ARM_NEON)
    check_log_scaling<4>();check_log_scaling<20>();
#endif
for(bool vector:{false,true})for(int patterns:{1,17,119,256})for(int cats:{1,5,9}){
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
  for(int trial=0;trial<16;++trial){
   for(std::size_t k=0;k<width;++k){p1[k]=trial%4==3?std::ldexp(random_value(),-int(k%510)):random_value();p2[k]=trial%4==3?std::ldexp(random_value(),-int(k%510)):random_value();if(k%17==0)p1[k]=0;if(k%23==0)p2[k]=0;if(k%29==0)p2[k]=-0.0;}
   for(int c=0;c<cats;++c)for(int i=0;i<20;++i){double sum1=0,sum2=0;for(int j=0;j<20;++j){m1[c*400+i*20+j]=random_value();sum1+=m1[c*400+i*20+j];m2[c*400+i*20+j]=random_value();sum2+=m2[c*400+i*20+j];}for(int j=0;j<20;++j){m1[c*400+i*20+j]/=sum1;m2[c*400+i*20+j]/=sum2;}}
   if(trial%4<3)for(int c=0;c<cats;++c)if(c==0||trial%4==2)for(int i=0;i<20;++i)for(int j=0;j<20;++j){m1[c*400+i*20+j]=i==j?1:0;if(trial%4!=1)m2[c*400+i*20+j]=i==j?1:0;}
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
