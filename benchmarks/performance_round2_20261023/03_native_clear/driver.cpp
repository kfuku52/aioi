#include "aioi/search.hpp"
#include "aioi/timing.hpp"
#include <algorithm>
#include <bit>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <limits>
#include <random>
#include <stdexcept>
#include <sys/resource.h>
using namespace aioi;
namespace {
std::uint64_t digest=1469598103934665603ULL;std::size_t checks=0;
void word(double x){digest^=std::bit_cast<std::uint64_t>(x);digest*=1099511628211ULL;}
void vector(const std::vector<double>& x){for(double v:x)word(v);}
void hash(const EdgeLikelihood& x){vector(x.coefficients);vector(x.log_scales);vector(x.inside);vector(x.outside);vector(x.mixture_centers);vector(x.category_scales);for(double length:{0.,-0.,1e-12,.1,10.}){word(x.evaluate(length));for(double v:x.derivatives(length))word(v);}}
void close(double a,double b){++checks;if(a==b)return;if(!(std::isfinite(a)&&std::isfinite(b)&&std::abs(a-b)<1e-8))throw std::runtime_error("independent sequence mismatch");}
Tree tree(unsigned leaves){Tree t;auto visit=[&](auto&& self,unsigned lo,unsigned hi,std::optional<NodeId> parent)->NodeId{const auto id=t.nodes.size();t.nodes.emplace_back();t.nodes[id].parent=parent;t.nodes[id].length=.03+.002*(id%11);if(hi-lo==1)t.nodes[id].label="g"+std::to_string(lo);else{auto mid=(lo+hi)/2;auto a=self(self,lo,mid,id),b=self(self,mid,hi,id);t.nodes[id].children={a,b};}return id;};t.root=visit(visit,0,leaves,{});return t;}
Alignment alignment(unsigned taxa,unsigned sites,bool aa,bool ambiguous){Alignment a;a.datatype=aa?Datatype::aa:Datatype::dna;a.sites=a.columns=sites;std::mt19937_64 rng(2026102303);for(unsigned i=0;i<taxa;++i){auto& row=a.masks["g"+std::to_string(i)];for(unsigned j=0;j<sites;++j){auto mask=std::uint64_t{1}<<(rng()%(aa?20:4));if(ambiguous&&j%11==0)mask=(std::uint64_t{1}<<(aa?20:4))-1;if(ambiguous&&j%13==0)mask|=std::uint64_t{1}<<(rng()%(aa?20:4));row.push_back(mask);}}return a;}
Substitution substitution(bool aa,bool mixture){SubstitutionParameters p;p.gamma_shape=.45;p.invariant_fraction=.2;if(!aa)p.frequencies={.17,.23,.29,.31};return make_substitution(parse_model(aa?(mixture?"LG+G4+I":"WAG"):(mixture?"GTR+G4+I":"JC"),aa?Datatype::aa:Datatype::dna),aa?Datatype::aa:Datatype::dna,p);}
void verify(){std::mt19937 rng(2026102303);for(bool aa:{false,true})for(bool mix:{false,true}){auto a=alignment(8,24,aa,true);auto t=tree(8);auto sub=substitution(aa,mix);auto p=compress_patterns(a);SequenceLikelihood cached(a,sub),full(a,sub,false);for(unsigned round=0;round<8;++round){auto original=t;if(round%3==0)t=root_candidates(t)[rng()%root_candidates(t).size()];else t=nni_neighbors(t)[rng()%nni_neighbors(t).size()];if(round%4==0){auto order=postorder(t);std::swap(t.nodes[order[0]].label,t.nodes[order[1]].label);}if(round%5==0){for(auto id:postorder(t))if(id!=t.root)t.nodes[id].length=round?10.:0.;}if(round%6==0){auto changed=sub;changed.rates.back()=round?.2:0.;if(mix)changed.weights.back()=0.;cached.set_substitution(changed);full.set_substitution(changed);sub=changed;}for(const auto& current:{t,original,t}){const auto beagle=cached.evaluate(current);word(beagle);close(beagle,reference_sequence_log_likelihood(current,p,sub));for(auto edge:postorder(current))if(edge!=current.root&&edge%3==0){auto profile=cached.edge_likelihood(current,edge),fresh=full.edge_likelihood(current,edge);hash(profile);hash(fresh);close(profile.evaluate(current.nodes[edge].length.value_or(.1)),beagle);for(double length:{0.,1e-12,.1,10.}){auto changed=current;changed.nodes[edge].length=length;close(profile.evaluate(length),reference_sequence_log_likelihood(changed,p,sub));close(profile.evaluate(length),fresh.evaluate(length));}}}if(round%4==0){cached.release_workspace();full.release_workspace();}}
// All-empty leaf masks force zero probabilities and nonfinite derivatives.
a.masks.begin()->second.assign(a.sites,0);SequenceLikelihood zero(a,sub);auto prof=zero.edge_likelihood(tree(8),postorder(tree(8))[0]);hash(prof);if(prof.evaluate(.1)!=-std::numeric_limits<double>::infinity())throw std::runtime_error("zero probability accepted");++checks;
}
std::cout<<"{\"checks\":"<<checks<<",\"digest\":"<<digest<<"}\n";}
}
int main(int argc,char** argv){try{if(argc==2&&std::string(argv[1])=="verify"){verify();return 0;}if(argc!=7)throw std::runtime_error("usage: datatype taxa sites repetitions incremental label");bool aa=std::string(argv[1])=="aa";unsigned taxa=std::stoul(argv[2]),sites=std::stoul(argv[3]),repetitions=std::stoul(argv[4]);bool incremental=std::stoul(argv[5]);auto t=tree(taxa);auto a=alignment(taxa,sites,aa,false);auto sub=substitution(aa,true);SequenceLikelihood likelihood(a,sub,incremental);EdgeLikelihood profile;auto order=postorder(t);likelihood.prepare_edge_likelihood(t,order[0],profile);TimingSession session(true);auto began=std::chrono::steady_clock::now();for(unsigned i=0;i<repetitions;++i){auto edge=order[i%(order.size()-1)];t.nodes[edge].length=.03+.001*(i%31);likelihood.prepare_edge_likelihood(t,edge,profile);word(profile.evaluate(.1));}const auto wall=std::chrono::duration<double>(std::chrono::steady_clock::now()-began).count();rusage usage{};getrusage(RUSAGE_SELF,&usage);std::cout<<std::setprecision(17)<<"{\"label\":"<<json_string(argv[6])<<",\"native_prepare_seconds\":"<<session.phases()[static_cast<std::size_t>(TimingPhase::native_prepare)].inclusive_ns*1e-9<<",\"public_edge_seconds\":"<<wall<<",\"digest\":"<<digest<<",\"native_rows\":"<<session.counters()[static_cast<std::size_t>(TimingCounter::native_partials)]<<",\"native_calls\":"<<session.phases()[static_cast<std::size_t>(TimingPhase::native_prepare)].calls<<",\"cpu_seconds\":"<<usage.ru_utime.tv_sec+usage.ru_utime.tv_usec*1e-6+usage.ru_stime.tv_sec+usage.ru_stime.tv_usec*1e-6<<",\"peak_rss_bytes\":"<<usage.ru_maxrss<<"}\n";}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
