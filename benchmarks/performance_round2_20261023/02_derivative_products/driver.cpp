#include "aioi/likelihood.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <array>
#include <bit>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <iomanip>
#include <fstream>
#include <iostream>
#include <limits>
#include <new>
#include <stdexcept>
#include <string>
#include <sys/resource.h>
namespace aioi {
std::array<double,3> baseline_derivatives(const EdgeLikelihood&,double);
std::array<double,3> candidate_derivatives(const EdgeLikelihood&,double);
}
namespace allocation { bool tracking=false; long count=0,fail=-1; }
void* operator new(std::size_t size) {if(allocation::tracking) {++allocation::count;if(allocation::fail==0)throw std::bad_alloc();if(allocation::fail>0)--allocation::fail;}if(void* p=std::malloc(size?size:1))return p;throw std::bad_alloc();}
void* operator new[](std::size_t n){return ::operator new(n);}
void operator delete(void* p) noexcept {std::free(p);}
void operator delete[](void* p) noexcept {std::free(p);}
void operator delete(void* p,std::size_t) noexcept {std::free(p);}
void operator delete[](void* p,std::size_t) noexcept {std::free(p);}
using namespace aioi;
namespace {
std::string current_case,current_comparison;double current_length=0;std::ofstream transcript;
std::size_t checks=0;std::uint64_t digest=1469598103934665603ull;
void mix(double x) {digest^=std::bit_cast<std::uint64_t>(x);digest*=1099511628211ull;}
void exact(double x,double y) {++checks;if(std::bit_cast<std::uint64_t>(x)!=std::bit_cast<std::uint64_t>(y))throw std::runtime_error("derivative bit mismatch check="+std::to_string(checks)+" case="+current_case+" length="+std::to_string(current_length)+" comparison="+current_comparison+" actual="+std::to_string(std::bit_cast<std::uint64_t>(x))+" expected="+std::to_string(std::bit_cast<std::uint64_t>(y)));mix(x);}
std::array<double,3> actual_derivatives(const EdgeLikelihood& e,double x) {return e.derivatives(x);}
void compare(const EdgeLikelihood& e,double x) {
 current_length=x;const auto a=e.derivatives(x);
 transcript<<"{\"case\":\""<<current_case<<"\",\"length_bits\":"<<std::bit_cast<std::uint64_t>(x)<<",\"values\":[";
 for(unsigned k=0;k<3;++k){if(k)transcript<<',';transcript<<std::bit_cast<std::uint64_t>(a[k]);mix(a[k]);++checks;}
 transcript<<"]}\n";
}

Tree tree() {return parse_newick("(((a:0.1,b:0.2):0.1,(c:0.3,d:0.4):0.05):0.07,((e:0.1,f:0.2):0.3,(g:0.4,h:0.1):0.2):0.1);",false);}
EdgeLikelihood profile(const std::string& name,unsigned sites,bool cache=true,bool incremental=true,double fraction=.27) {
 bool aa=name.starts_with("LG")||name.starts_with("WAG");const auto data=aa?Datatype::aa:Datatype::dna;
 Alignment a;a.sites=a.columns=sites;std::uint64_t state=0x02D371A;const unsigned n=aa?20:4;
 for(unsigned taxon=0;taxon<8;++taxon) {auto& row=a.masks[std::string(1,static_cast<char>('a'+taxon))];for(unsigned site=0;site<sites;++site) {state^=state<<13;state^=state>>7;state^=state<<17;row.push_back(site%17==0?((std::uint64_t{1}<<n)-1):(std::uint64_t{1}<<(state%n)));}}
 SubstitutionParameters p;p.gamma_shape=.45;p.invariant_fraction=fraction;p.frequencies={.17,.23,.29,.31};
 SequenceLikelihood seq(a,make_substitution(parse_model(name,data),data,p),incremental);auto t=tree();auto edge=seq.edge_likelihood(t,postorder(t).front());if(!cache){edge.mixture_centers.clear();edge.category_scales.clear();}return edge;
}
void verify(const std::string& path) {
 transcript.open(path);if(!transcript)throw std::runtime_error("cannot open transcript");
 for(const std::string model:{"JC","JC+I","GTR+G4+I","HKY+G8+I","LG","LG+G4+I","WAG+G8+I","LG+G16+I"})
 for(bool cache:{false,true}) for(bool incremental:{false,true}) for(double fraction:{0.,.27,.999}) {
  current_case=model+" cache="+std::to_string(cache)+" incremental="+std::to_string(incremental)+" fraction="+std::to_string(fraction);auto e=profile(model,64,cache,incremental,fraction);
  for(double x:{0.,std::numeric_limits<double>::denorm_min(),1e-12,.01,.17,10.})compare(e,x);
  for(auto& value:e.substitution.eigenvalues)value*=1.3;
  for(auto& value:e.substitution.rates)value*=.7;
  compare(e,.13);compare(e,0.);e.substitution.weights[0]=0;compare(e,.13);
 }
 auto e=profile("GTR+G4+I",32);
 for(double x:{-1.,std::numeric_limits<double>::infinity(),std::numeric_limits<double>::quiet_NaN()}) {
  bool caught=false;try{e.derivatives(x);}catch(const Error& error){caught=true;if(error.code()!=ExitCode::input||std::string(error.what())!="Edge length must be finite and nonnegative")throw std::runtime_error("exception contract changed");transcript<<"{\"invalid_length_bits\":"<<std::bit_cast<std::uint64_t>(x)<<",\"code\":"<<static_cast<int>(error.code())<<",\"message\":\""<<error.what()<<"\"}\n";}
 if(!caught)throw std::runtime_error("invalid length accepted");++checks;
 }
 current_case="zero-probability";auto zero=e;std::fill(zero.coefficients.begin(),zero.coefficients.end(),0);std::fill(zero.inside.begin(),zero.inside.end(),0);compare(zero,0.);compare(zero,.1);
 std::fill(zero.log_scales.begin(),zero.log_scales.end(),-std::numeric_limits<double>::infinity());zero.prepare_mixture();compare(zero,.1);
 current_case="wide-24-states-33-categories";EdgeLikelihood wide;auto& s=wide.substitution;s.states=24;s.rates.assign(33,.7);s.weights.assign(33,1./33);s.frequencies.assign(24,1./24);s.eigenvalues.assign(24,-.5);s.eigenvectors.assign(24*24,0);s.q.assign(24*24,0);for(unsigned i=0;i<24;++i){s.eigenvectors[i*24+i]=1;s.q[i*24+i]=-.5;}
 wide.pattern_weights.assign(7,1);wide.coefficients.assign(7*33*24,.01);wide.log_scales.assign(7*33,0);wide.inside.assign(7*33*24,.5);wide.outside.assign(7*33*24,.5);wide.prepare_mixture();compare(wide,.2);compare(wide,0.);
 current_case="allocation-failure-recovery";long baseline_alloc=0,candidate_alloc=0;
 for(auto fn:{&baseline_derivatives,&candidate_derivatives,&actual_derivatives}){allocation::count=0;allocation::tracking=true;fn(e,.17);allocation::tracking=false;if(fn==&baseline_derivatives)baseline_alloc=allocation::count;else {candidate_alloc=allocation::count;if(candidate_alloc!=baseline_alloc)throw std::runtime_error("actual allocation count changed");}}
 if(baseline_alloc!=candidate_alloc)throw std::runtime_error("allocation count changed");
 for(long point=0;point<candidate_alloc;++point){allocation::fail=point;allocation::tracking=true;bool caught=false;try{actual_derivatives(e,.17);}catch(const std::bad_alloc&){caught=true;}allocation::tracking=false;allocation::fail=-1;if(!caught)throw std::runtime_error("failure injection missed");compare(e,.17);}
 transcript.close();std::cout<<"{\"status\":\"passed\",\"exact_checks\":"<<checks<<",\"hash\":"<<digest<<",\"baseline_allocations\":"<<baseline_alloc<<",\"candidate_allocations\":"<<candidate_alloc<<"}\n";
}
void timed(const std::string& mode,const std::string& cell) {
 const auto begin=std::chrono::steady_clock::now();std::string model="GTR+G4+I";unsigned sites=512,calls=3000;bool cache=true;double length=.17;
 if(cell=="dna_tiny"){model="JC";sites=4;calls=200000;}else if(cell=="aa_many"){model="LG+G4+I";calls=1000;}else if(cell=="dna_uncached"){cache=false;calls=1500;}else if(cell=="dna_zero"){length=0;calls=1000;}else if(cell=="aa_zero"){model="LG+G4+I";sites=128;length=0;calls=250;}else if(cell!="dna_many")throw std::runtime_error("unknown cell");
 const auto e=profile(model,sites,cache);const auto ready=std::chrono::steady_clock::now();const auto fn=&actual_derivatives;
 for(unsigned i=0;i<calls;++i){const auto r=fn(e,length);for(auto v:r)mix(v);}const auto end=std::chrono::steady_clock::now();struct rusage usage{};getrusage(RUSAGE_SELF,&usage);
 const double cpu=static_cast<double>(usage.ru_utime.tv_sec)+static_cast<double>(usage.ru_utime.tv_usec)/1e6+static_cast<double>(usage.ru_stime.tv_sec)+static_cast<double>(usage.ru_stime.tv_usec)/1e6;
 std::cout<<std::setprecision(17)<<"{\"cell\":\""<<cell<<"\",\"mode\":\""<<mode<<"\",\"calls\":"<<calls<<",\"patterns\":"<<e.pattern_weights.size()<<",\"setup_seconds\":"<<std::chrono::duration<double>(ready-begin).count()<<",\"kernel_seconds\":"<<std::chrono::duration<double>(end-ready).count()<<",\"cpu_seconds\":"<<cpu<<",\"peak_rss_bytes\":"<<usage.ru_maxrss<<",\"hash\":"<<digest<<"}\n";
}
}
int main(int argc,char** argv){try{if(argc==3&&std::string(argv[1])=="verify")verify(argv[2]);else if(argc==3)timed(argv[1],argv[2]);else return 2;return 0;}catch(const std::exception& e){allocation::tracking=false;std::cerr<<e.what()<<'\n';return 1;}}
