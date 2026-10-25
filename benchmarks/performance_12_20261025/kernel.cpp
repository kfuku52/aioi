// Development-only common kernel. Compile this identical file against each core.
// CLI: mode size balanced|ladder variant loops
// spr: 0|1|5 (all) or prefix0|prefix1|prefix5 (first 32)
// root: all|prefix (first 32)
// newick: lengths|no-lengths|long-lengths|long-no-lengths
// optimizer: finite|analytic (size is dimension, e.g. 3/8/24)
// Full ordered-output/callback hashing and allocation counting are separate
// untimed passes. Each timed pass runs the same workload without hashing.
// AIOI_DISABLE_ALLOCATION_COUNT removes the allocation-counter dispatch entirely
// for an optional timing-only build; use the ordinary build for count evidence.
#include "aioi/search.hpp"
#include "aioi/optimize.hpp"
#include <algorithm>
#include <bit>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <functional>
#include <iomanip>
#include <iostream>
#include <limits>
#include <new>
#include <stdexcept>
#include <string>
#include <sys/resource.h>
#include <vector>

namespace {
bool counting=false;
std::size_t allocation_count=0,allocation_bytes=0;
}
#ifndef AIOI_DISABLE_ALLOCATION_COUNT
void* operator new(std::size_t size) {
    if(counting) {++allocation_count;allocation_bytes+=size;}
    if(void* value=std::malloc(size?size:1)) return value;
    throw std::bad_alloc();
}
void* operator new[](std::size_t size) {return ::operator new(size);}
void operator delete(void* value) noexcept {std::free(value);}
void operator delete[](void* value) noexcept {std::free(value);}
void operator delete(void* value,std::size_t) noexcept {std::free(value);}
void operator delete[](void* value,std::size_t) noexcept {std::free(value);}
#endif

namespace {
struct Fingerprint {
    std::uint64_t value=1469598103934665603ULL;
    void word(std::uint64_t v) {value^=v;value*=1099511628211ULL;}
    void number(double v) {word(std::bit_cast<std::uint64_t>(v));}
    void text(const std::string& v) {word(v.size());for(unsigned char c:v) word(c);}
    void point(const std::vector<double>& v) {word(v.size());for(double x:v) number(x);}
    void tree(const aioi::Tree& t) {
        word(t.root);word(t.unrooted);word(t.nodes.size());
        for(const auto& n:t.nodes) {
            text(n.label);word(n.parent.has_value());if(n.parent) word(*n.parent);
            word(n.length.has_value());if(n.length) number(*n.length);
            word(n.children.size());for(auto child:n.children) word(child);
        }
    }
};

aioi::Tree make_tree(std::size_t leaves,bool ladder,bool long_labels) {
    aioi::Tree tree;tree.nodes.reserve(2*leaves-1);
    auto build=[&](auto&& self,std::size_t a,std::size_t b,std::optional<aioi::NodeId> parent)->aioi::NodeId {
        const auto id=tree.nodes.size();tree.nodes.emplace_back();tree.nodes[id].parent=parent;
        if(id%3) tree.nodes[id].length=id%11?0.001*static_cast<double>(id+1):0.0;
        if(b-a==1) {
            tree.nodes[id].label=long_labels?
              "gene 'quoted', (taxon): [sample] ; "+std::to_string(a)+std::string(80,'x'):
              "g"+std::to_string(a);
        } else {
            const auto mid=ladder?b-1:(a+b)/2;
            const auto l=self(self,a,mid,id),r=self(self,mid,b,id);
            tree.nodes[id].children={l,r};
        }
        return id;
    };
    tree.root=build(build,0,leaves,{});return tree;
}

struct Work {
    std::size_t operations=0,callbacks=0,output_bytes=0;
    double result=0;
};

struct Objective {
    std::vector<double> center,weight,initial,lower,upper;
    explicit Objective(std::size_t n):center(n),weight(n),initial(n),lower(n,-2),upper(n,2) {
        for(std::size_t i=0;i<n;++i) {
            center[i]=0.25*std::sin(static_cast<double>(i+1));
            weight[i]=0.2+0.25*static_cast<double>(i%7);
            initial[i]=i%2?1.35:-1.45;
        }
    }
    double evaluate(const std::vector<double>& x,std::vector<double>* gradient=nullptr) const {
        if(gradient) gradient->resize(x.size());
        double value=0;
        for(std::size_t i=0;i<x.size();++i) {
            const double d=x[i]-center[i];value-=weight[i]*d*d;
            if(gradient) (*gradient)[i]=-2*weight[i]*d;
        }
        for(std::size_t i=1;i<x.size();++i) {
            const double d=x[i]-x[i-1];value-=0.05*d*d;
            if(gradient) {(*gradient)[i]-=0.1*d;(*gradient)[i-1]+=0.1*d;}
        }
        return value;
    }
};

bool equal_work(const Work& a,const Work& b) {
    return a.operations==b.operations&&a.callbacks==b.callbacks&&a.output_bytes==b.output_bytes
       &&std::bit_cast<std::uint64_t>(a.result)==std::bit_cast<std::uint64_t>(b.result);
}
double cpu_time(const rusage& r) {
    return static_cast<double>(r.ru_utime.tv_sec+r.ru_stime.tv_sec)
      +1e-6*static_cast<double>(r.ru_utime.tv_usec+r.ru_stime.tv_usec);
}
}

int main(int argc,char** argv) {try {
    if(argc!=6) throw std::runtime_error("mode size balanced|ladder variant loops");
    const std::string mode=argv[1],shape=argv[3],variant=argv[4];
    const auto size=std::stoull(argv[2]),loops=std::stoull(argv[5]);
    if(!size||!loops||(shape!="balanced"&&shape!="ladder")) throw std::runtime_error("invalid size, loops or shape");
    if(mode!="spr"&&mode!="root"&&mode!="newick"&&mode!="optimizer") throw std::runtime_error("invalid mode");
    if(mode!="optimizer"&&size<3) throw std::runtime_error("tree requires at least three tips");
    const bool prefix=variant.starts_with("prefix");
    const auto limit=prefix?std::size_t{32}:std::numeric_limits<std::size_t>::max();
    std::size_t radius=0;
    bool lengths=false,analytic=false;
    if(mode=="spr") {
        const auto name=prefix?variant.substr(6):variant;
        if(name!="0"&&name!="1"&&name!="5") throw std::runtime_error("invalid SPR variant");
        radius=std::stoull(name);
    } else if(mode=="root") {
        if(variant!="all"&&variant!="prefix") throw std::runtime_error("invalid root variant");
    } else if(mode=="newick") {
        if(variant!="lengths"&&variant!="no-lengths"&&variant!="long-lengths"&&variant!="long-no-lengths") throw std::runtime_error("invalid Newick variant");
        lengths=variant=="lengths"||variant=="long-lengths";
    } else {
        if(variant!="finite"&&variant!="analytic") throw std::runtime_error("invalid optimizer variant");
        analytic=variant=="analytic";
    }
    const auto tree=mode=="optimizer"?aioi::Tree{}:make_tree(size,shape=="ladder",variant.starts_with("long-"));
    const Objective objective(mode=="optimizer"?size:1);
    const double initial_value=objective.evaluate(objective.initial);
    auto workload=[&](Fingerprint* hash)->Work {
        Work work;
        if(hash) {hash->text(mode);hash->text(shape);hash->text(variant);hash->word(size);}
        if(mode=="spr") {
            aioi::SprCandidates candidates(tree,radius);
            while(work.operations<limit&&candidates.next()) {
                if(hash) {const auto move=candidates.move();hash->word(move.pruned);hash->word(move.target);hash->tree(candidates.tree());}
                ++work.operations;
            }
        } else if(mode=="root") {
            aioi::RootCandidates candidates(tree);
            while(work.operations<limit&&candidates.next()) {
                if(hash) hash->tree(candidates.tree());
                ++work.operations;
            }
        } else if(mode=="newick") {
            const auto output=aioi::canonical_newick(tree,lengths);
            if(hash) hash->text(output);
            work.operations=1;work.output_bytes=output.size();
        } else {
            if(hash) {hash->point(objective.initial);hash->number(initial_value);}
            auto evaluate=[&](const std::vector<double>& x,double& value) {
                value=objective.evaluate(x);++work.callbacks;
                if(hash) {hash->word(1);hash->point(x);hash->number(value);}
                return true;
            };
            std::function<bool(const std::vector<double>&,double&,std::vector<double>&)> gradient;
            if(analytic) gradient=[&](const std::vector<double>& x,double& value,std::vector<double>& g) {
                value=objective.evaluate(x,&g);++work.callbacks;
                if(hash) {hash->word(2);hash->point(x);hash->number(value);hash->point(g);}
                return true;
            };
            const auto best=aioi::maximize_quasi_newton(objective.initial,initial_value,
              objective.lower,objective.upper,evaluate,100,gradient);
            if(!best.complete||!std::isfinite(best.value)) throw std::runtime_error("incomplete optimizer workload");
            if(hash) {hash->word(best.complete);hash->point(best.x);hash->number(best.value);}
            work.operations=1;work.result=best.value;
        }
        if(hash) {hash->word(work.operations);hash->word(work.callbacks);hash->word(work.output_bytes);hash->number(work.result);}
        return work;
    };
    // Full output and full callback sequence verification is outside timing.
    Fingerprint correctness;const auto expected=workload(&correctness);
    allocation_count=allocation_bytes=0;counting=true;
    const auto counted=workload(nullptr);
    counting=false;
    const auto count=allocation_count,bytes=allocation_bytes;
    if(!equal_work(expected,counted)) throw std::runtime_error("allocation pass changed work");
    const auto warmup=workload(nullptr);
    if(!equal_work(expected,warmup)) throw std::runtime_error("warmup changed work");
    rusage before{},after{};getrusage(RUSAGE_SELF,&before);
    const auto began=std::chrono::steady_clock::now();
    std::size_t operations=0,callbacks=0,output_bytes=0;
    for(std::size_t loop=0;loop<loops;++loop) {
        const auto actual=workload(nullptr);
        if(!equal_work(expected,actual)) throw std::runtime_error("timed pass changed work");
        operations+=actual.operations;callbacks+=actual.callbacks;output_bytes+=actual.output_bytes;
    }
    const auto seconds=std::chrono::duration<double>(std::chrono::steady_clock::now()-began).count();
    getrusage(RUSAGE_SELF,&after);
    std::cout<<std::setprecision(17)<<"{\"mode\":\""<<mode<<"\",\"size\":"<<size<<",\"shape\":\""<<shape<<"\",\"variant\":\""<<variant
      <<"\",\"loops\":"<<loops<<",\"warmups\":1,\"correctness_fingerprint\":"<<correctness.value<<",\"operations_per_loop\":"<<expected.operations
      <<",\"callbacks_per_loop\":"<<expected.callbacks<<",\"operations\":"<<operations<<",\"callbacks\":"<<callbacks<<",\"output_bytes\":"<<output_bytes
      <<",\"result\":"<<expected.result<<",\"allocation_count\":";
#ifdef AIOI_DISABLE_ALLOCATION_COUNT
    std::cout<<"null,\"allocation_bytes\":null";
#else
    std::cout<<count<<",\"allocation_bytes\":"<<bytes;
#endif
    std::cout<<",\"inner_seconds\":"<<seconds<<",\"cpu_seconds\":"<<cpu_time(after)-cpu_time(before)
      <<",\"peak_rss_bytes\":"<<after.ru_maxrss
#ifndef __APPLE__
        *1024ULL
#endif
      <<"}\n";
}catch(const std::exception& error) {counting=false;std::cerr<<error.what()<<'\n';return 1;}}
