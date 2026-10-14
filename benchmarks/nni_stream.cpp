// Development-only NNI generation, with a common native core and checksum.
#include "aioi/search.hpp"
#include "aioi/timing.hpp"
#include <bit>
#include <chrono>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <sys/resource.h>

namespace {
aioi::Tree make_tree(std::size_t leaves,bool ladder) {
    aioi::Tree t;t.nodes.reserve(2*leaves-1);
    auto build=[&](auto&& self,std::size_t a,std::size_t b,std::optional<aioi::NodeId> parent)->aioi::NodeId {
        const auto id=t.nodes.size();t.nodes.emplace_back();t.nodes[id].parent=parent;t.nodes[id].length=.05;
        if(b-a==1) t.nodes[id].label="g"+std::to_string(a);
        else {const auto m=ladder?b-1:(a+b)/2;const auto x=self(self,a,m,id),y=self(self,m,b,id);t.nodes[id].children={x,y};}
        return id;
    };
    t.root=build(build,0,leaves,{});return t;
}
void hash_tree(const aioi::Tree& t,std::uint64_t& h) {
    auto word=[&](std::uint64_t x) {h^=x;h*=1099511628211ULL;};
    word(t.root);word(t.unrooted);word(t.nodes.size());
    for(const auto& n:t.nodes) {
        for(unsigned char c:n.label) word(c);word(0);word(n.parent.value_or(t.nodes.size()));
        word(n.length.has_value());if(n.length) word(std::bit_cast<std::uint64_t>(*n.length));
        word(n.children.size());for(auto c:n.children) word(c);
    }
}
}
int main(int argc,char** argv) {try {
    if(argc!=6) throw std::runtime_error("legacy|stream genes balanced|ladder prefix|all repeats");
    const std::string method=argv[1],shape=argv[3],mode=argv[4];const auto genes=std::stoull(argv[2]),repeats=std::stoull(argv[5]);
    if((method!="legacy"&&method!="stream")||(shape!="balanced"&&shape!="ladder")||(mode!="prefix"&&mode!="all")||genes<2||!repeats) throw std::runtime_error("Invalid workload");
    const auto input=make_tree(genes,shape=="ladder");const auto limit=mode=="prefix"?1ULL:2*genes-4;
    std::uint64_t checksum=0;std::size_t visited=0;std::vector<double> samples;
    for(std::size_t rep=0;rep<=repeats;++rep) {
        const auto began=std::chrono::steady_clock::now();std::uint64_t h=1469598103934665603ULL;std::size_t count=0;
        if(method=="legacy") {
            const auto roots=aioi::nni_neighbors(input);
            for(const auto& t:roots) {if(count>=limit) break;hash_tree(t,h);++count;}
        } else {
            aioi::NniCandidates candidates(input);while(count<limit&&candidates.next()) {hash_tree(candidates.tree(),h);++count;}
        }
        const double elapsed=std::chrono::duration<double>(std::chrono::steady_clock::now()-began).count();
        if(rep&&(checksum!=h||visited!=count)) throw std::runtime_error("Unstable workload");
        checksum=h;visited=count;if(rep) samples.push_back(elapsed);
    }
    rusage usage{};getrusage(RUSAGE_SELF,&usage);
    std::cout<<std::setprecision(17)<<"{\"kind\":\"nni_generation_not_inference\",\"method\":"<<aioi::json_string(method)<<",\"genes\":"<<genes<<",\"shape\":"<<aioi::json_string(shape)<<",\"mode\":"<<aioi::json_string(mode)<<",\"warmups\":1,\"repeats\":"<<repeats<<",\"visited\":"<<visited<<",\"checksum\":"<<checksum<<",\"process_peak_rss_bytes\":"<<usage.ru_maxrss<<",\"samples_seconds\":[";
    for(std::size_t i=0;i<samples.size();++i) {if(i) std::cout<<',';std::cout<<samples[i];}std::cout<<"]}\n";
}catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
