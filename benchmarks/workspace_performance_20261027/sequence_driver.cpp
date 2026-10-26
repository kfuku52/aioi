#include "aioi/search.hpp"
#include "aioi/timing.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <array>
#include <bit>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <limits>
#include <new>
#include <random>
#include <stdexcept>
#include <sys/resource.h>

namespace {bool tracking=false;std::uint64_t allocations=0;}
void* operator new(std::size_t size) {if(tracking)++allocations;if(auto* p=std::malloc(size?size:1))return p;throw std::bad_alloc();}
void* operator new[](std::size_t size) {return ::operator new(size);}
void operator delete(void* p) noexcept {std::free(p);}
void operator delete[](void* p) noexcept {std::free(p);}
void operator delete(void* p,std::size_t) noexcept {std::free(p);}
void operator delete[](void* p,std::size_t) noexcept {std::free(p);}

using namespace aioi;
namespace {
std::uint64_t digest=1469598103934665603ULL;std::size_t checks=0;
void word(double x){digest^=std::bit_cast<std::uint64_t>(x);digest*=1099511628211ULL;}
void text(const std::string& x){for(unsigned char c:x){digest^=c;digest*=1099511628211ULL;}}
void vector(const std::vector<double>& x){word(x.size());for(double v:x)word(v);}
void require(bool ok,const char* reason){++checks;if(!ok)throw std::runtime_error(reason);}
void close(double a,double b){require(a==b||(std::isfinite(a)&&std::isfinite(b)&&std::abs(a-b)<1e-8),"independent native/reference mismatch");}
void profile(const EdgeLikelihood& x){vector(x.coefficients);vector(x.log_scales);vector(x.inside);vector(x.outside);vector(x.mixture_centers);vector(x.category_scales);for(double length:{0.,-0.,1e-12,.1,10.}){word(x.evaluate(length));for(double v:x.derivatives(length))word(v);}}
template<class F>void error(F&& call){try{call();throw std::runtime_error("expected Error");}catch(const Error& e){word(static_cast<int>(e.code()));text(e.what());++checks;}}

// The frozen public implementation is an exact arithmetic oracle. It is not
// used by the timed path and does not share the candidate fill helper.
std::vector<double> frozen_transition(const Substitution& s,double length){
    const auto states=s.states;const auto& eigenvalues=s.eigenvalues;const auto& eigenvectors=s.eigenvectors;const auto& frequencies=s.frequencies;
    if(!(length>=0&&std::isfinite(length))) invalid("Substitution branch length must be nonnegative and finite");
    std::vector<double> result(states*states,0);
    if(length==0) {for(std::size_t i=0;i<states;++i) result[i*states+i]=1;return result;}
    std::array<double,4> small_decay;std::vector<double> large_decay;
    double* decay=small_decay.data();
    if(states>small_decay.size()) {large_decay.resize(states);decay=large_decay.data();}
    for(std::size_t k=0;k<states;++k) decay[k]=std::exp(eigenvalues[k]*length);
    for(std::size_t i=0;i<states;++i) for(std::size_t j=0;j<states;++j) {
        double value=0;
        for(std::size_t k=0;k<states;++k) value+=eigenvectors[i*states+k]*decay[k]*eigenvectors[j*states+k];
        value*=std::sqrt(frequencies[j]/frequencies[i]);
        if(value < -1e-12) throw Error(ExitCode::numerical,"Negative transition probability");
        result[i*states+j]=std::max(0.0,value);
    }
    return result;
}
Tree tree(unsigned leaves){Tree t;auto visit=[&](auto&& self,unsigned lo,unsigned hi,std::optional<NodeId> parent)->NodeId{const auto id=t.nodes.size();t.nodes.emplace_back();t.nodes[id].parent=parent;t.nodes[id].length=.03+.002*(id%11);if(hi-lo==1)t.nodes[id].label="g"+std::to_string(lo);else{auto mid=(lo+hi)/2;auto a=self(self,lo,mid,id),b=self(self,mid,hi,id);t.nodes[id].children={a,b};}return id;};t.root=visit(visit,0,leaves,{});return t;}
Alignment alignment(unsigned taxa,unsigned sites,bool aa,bool ambiguous){Alignment a;a.datatype=aa?Datatype::aa:Datatype::dna;a.sites=a.columns=sites;std::mt19937_64 rng(2026102304);for(unsigned i=0;i<taxa;++i){auto& row=a.masks["g"+std::to_string(i)];for(unsigned j=0;j<sites;++j){auto mask=std::uint64_t{1}<<(rng()%(aa?20:4));if(ambiguous&&j%11==0)mask=(std::uint64_t{1}<<(aa?20:4))-1;if(ambiguous&&j%13==0)mask|=std::uint64_t{1}<<(rng()%(aa?20:4));row.push_back(mask);}}return a;}
Substitution substitution(bool aa,bool mixture){SubstitutionParameters p;p.gamma_shape=.45;p.invariant_fraction=.2;if(!aa)p.frequencies={.17,.23,.29,.31};return make_substitution(parse_model(aa?(mixture?"LG+G4+I":"WAG"):(mixture?"GTR+G4+I":"JC"),aa?Datatype::aa:Datatype::dna),aa?Datatype::aa:Datatype::dna,p);}
void verify(){
    std::mt19937 rng(2026102304);
    for(bool aa:{false,true})for(bool mix:{false,true})for(unsigned kind:{0U,1U,2U}){
        auto a=alignment(8,24,aa,true);unsigned tip=0;for(auto& [label,row]:a.masks){(void)label;if(kind==0||(kind==1&&tip%2==0))for(auto& mask:row)mask=std::uint64_t{1}<<std::countr_zero(mask);++tip;}auto t=tree(8);auto sub=substitution(aa,mix);auto patterns=compress_patterns(a);
        for(unsigned change=0;change<3;++change){auto changed=sub;if(change==1)for(double& v:changed.eigenvalues)v*=1.125;if(change==2)std::reverse(changed.frequencies.begin(),changed.frequencies.end());
            for(double length:{0.,-0.,1e-300,1e-12,.1,10.,1e4}){auto actual=changed.transition(length),expected=frozen_transition(changed,length);require(actual.size()==expected.size(),"transition size mismatch");for(unsigned i=0;i<actual.size();++i)require(std::bit_cast<std::uint64_t>(actual[i])==std::bit_cast<std::uint64_t>(expected[i]),"transition bit mismatch");vector(actual);}}
        for(double length:{-1.,std::numeric_limits<double>::infinity(),std::numeric_limits<double>::quiet_NaN()}){
            error([&]{sub.transition(length);});auto invalid_tree=t;invalid_tree.nodes[postorder(t)[0]].length=length;
            SequenceLikelihood invalid(a,sub);error([&]{invalid.evaluate(invalid_tree);});error([&]{invalid.edge_likelihood(invalid_tree,postorder(t)[0]);});}
        auto negative=sub;negative.eigenvectors.assign(sub.states*sub.states,0);for(unsigned i=0;i<sub.states;++i)negative.eigenvectors[i*sub.states+i]=1;negative.eigenvectors[sub.states]=-10;
        error([&]{negative.transition(.1);});{SequenceLikelihood invalid(a,negative);error([&]{invalid.evaluate(t);});error([&]{invalid.edge_likelihood(t,postorder(t)[0]);});}
        SequenceLikelihood cached(a,sub),fresh(a,sub,false);
        for(unsigned round=0;round<8;++round){auto original=t;if(round%3==0){auto roots=root_candidates(t);t=roots[rng()%roots.size()];}else{auto nni=nni_neighbors(t);t=nni[rng()%nni.size()];}
            if(round%4==0){auto order=postorder(t);std::swap(t.nodes[order[0]].label,t.nodes[order[1]].label);}
            if(round%5==0)for(auto id:postorder(t))if(id!=t.root)t.nodes[id].length=round?10.:0.;
            if(round%6==0){auto changed=sub;changed.rates.back()=round?.2:0.;if(mix)changed.weights.back()=0.;cached.set_substitution(changed);fresh.set_substitution(changed);sub=changed;}
            for(const auto& current:{t,original,t}){const auto score=cached.evaluate(current);word(score);word(fresh.evaluate(current));close(score,reference_sequence_log_likelihood(current,patterns,sub));
                for(auto edge:postorder(current))if(edge!=current.root&&edge%3==0){auto x=cached.edge_likelihood(current,edge),y=fresh.edge_likelihood(current,edge);profile(x);profile(y);close(x.evaluate(current.nodes[edge].length.value_or(.1)),score);
                    for(double length:{0.,1e-12,.1,10.}){auto changed=current;changed.nodes[edge].length=length;close(x.evaluate(length),reference_sequence_log_likelihood(changed,patterns,sub));close(x.evaluate(length),y.evaluate(length));}
                    // Recompute public mixture metadata after a public model mutation.
                    for(double& rate:x.substitution.rates)rate*=.9;for(double& value:x.substitution.eigenvalues)value*=1.1;x.prepare_mixture();profile(x);}}
            if(round%4==0){cached.release_workspace();fresh.release_workspace();}}
        a.masks.begin()->second.assign(a.sites,0);SequenceLikelihood zero(a,sub);auto x=zero.edge_likelihood(tree(8),postorder(tree(8))[0]);profile(x);require(x.evaluate(.1)==-std::numeric_limits<double>::infinity(),"empty masks should have zero probability");
    }
    std::cout<<"{\"checks\":"<<checks<<",\"digest\":"<<digest<<"}\n";
}
double cpu(){rusage usage{};getrusage(RUSAGE_SELF,&usage);return usage.ru_utime.tv_sec+usage.ru_utime.tv_usec*1e-6+usage.ru_stime.tv_sec+usage.ru_stime.tv_usec*1e-6;}
}
int main(int argc,char** argv){try{
    if(argc==2&&std::string(argv[1])=="verify"){verify();return 0;}
    if(argc!=8)throw std::runtime_error("usage: mode datatype taxa sites iterations edits label");
    const bool native=std::string(argv[1])=="native",aa=std::string(argv[2])=="aa",all=std::string(argv[6])=="all";
    const unsigned taxa=std::stoul(argv[3]),sites=std::stoul(argv[4]),iterations=std::stoul(argv[5]);
    auto t=tree(taxa);auto a=alignment(taxa,sites,aa,false);auto sub=substitution(aa,true);auto order=postorder(t);order.pop_back();
    SequenceLikelihood likelihood(a,sub);EdgeLikelihood x;
    auto warmup=[&]{for(unsigned warm=0;warm<3;++warm){for(auto id:order)t.nodes[id].length=.04+.001*warm;if(native)likelihood.prepare_edge_likelihood(t,order[0],x);else likelihood.evaluate(t);}};
    auto execute=[&]{for(unsigned i=0;i<iterations;++i){if(all){for(auto id:order)t.nodes[id].length=.03+.001*((i+id)%31);}else t.nodes[order[i%order.size()]].length=.03+.001*(i%31);
        if(native){likelihood.prepare_edge_likelihood(t,order[0],x);word(x.coefficients[(i*13)%x.coefficients.size()]);}
        else word(likelihood.evaluate(t));}};
    warmup();tracking=true;execute();tracking=false;
    const auto allocation_probe_digest=digest;warmup();digest=1469598103934665603ULL;
    const double cpu_start=cpu();TimingSession timing(true);const auto began=std::chrono::steady_clock::now();execute();
    const auto wall=std::chrono::duration<double>(std::chrono::steady_clock::now()-began).count();rusage usage{};getrusage(RUSAGE_SELF,&usage);
    require(digest==allocation_probe_digest,"allocation probe and timed work differ");
    std::cout<<std::setprecision(17)<<"{\"label\":"<<json_string(argv[7])<<",\"native_prepare_seconds\":"<<timing.phases()[static_cast<std::size_t>(TimingPhase::native_prepare)].inclusive_ns*1e-9<<",\"sequence_evaluate_seconds\":"<<timing.phases()[static_cast<std::size_t>(TimingPhase::sequence_evaluate)].inclusive_ns*1e-9<<",\"public_call_seconds\":"<<wall<<",\"cpu_seconds\":"<<cpu()-cpu_start<<",\"peak_rss_bytes\":"<<usage.ru_maxrss<<",\"cpp_allocations\":"<<allocations<<",\"matrix_updates\":"<<timing.counters()[static_cast<std::size_t>(native?TimingCounter::native_matrices:TimingCounter::sequence_matrices)]<<",\"digest\":"<<digest<<"}\n";
}catch(const std::exception& e){tracking=false;std::cerr<<e.what()<<'\n';return 1;}}
