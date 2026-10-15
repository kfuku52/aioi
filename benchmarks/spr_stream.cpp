// Development-only: unchanged materialized reference versus streamed SPR.
// Both modes checksum every ordered node, optional length and label.
#include "aioi/search.hpp"
#include <bit>
#include <chrono>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <sys/resource.h>

namespace {
aioi::Tree make_tree(std::size_t leaves,bool ladder) {
    aioi::Tree t;t.nodes.reserve(2*leaves-1);
    auto build=[&](auto&& self,std::size_t a,std::size_t b,std::optional<aioi::NodeId> parent)->aioi::NodeId {
        const auto id=t.nodes.size();t.nodes.emplace_back();t.nodes[id].parent=parent;t.nodes[id].length=(id%3)?std::optional<double>(.001*(id+1)):std::nullopt;
        if(b-a==1) t.nodes[id].label="g"+std::to_string(a);
        else {const auto mid=ladder?b-1:(a+b)/2;const auto l=self(self,a,mid,id),r=self(self,mid,b,id);t.nodes[id].children={l,r};}
        return id;
    };
    t.root=build(build,0,leaves,{});return t;
}
void checksum(const aioi::Tree& tree,std::uint64_t& hash) {
    auto word=[&](std::uint64_t value) {hash^=value;hash*=1099511628211ULL;};
    word(tree.root);word(tree.unrooted);word(tree.nodes.size());
    for(const auto& n:tree.nodes) {
        word(n.label.size());for(unsigned char c:n.label) word(c);word(n.parent.value_or(tree.nodes.size()));
        word(n.length.has_value());if(n.length) word(std::bit_cast<std::uint64_t>(*n.length));word(n.children.size());for(auto c:n.children) word(c);
    }
}
}
int main(int argc,char** argv) {try {
    if(argc!=7) throw std::runtime_error("legacy|stream genes balanced|ladder radius prefix|all repeats");
    const std::string method=argv[1],shape=argv[3],mode=argv[5];const auto genes=std::stoull(argv[2]),radius=std::stoull(argv[4]),repeats=std::stoull(argv[6]);
    if((method!="legacy"&&method!="stream")||(shape!="balanced"&&shape!="ladder")||(mode!="prefix"&&mode!="all")||genes<3||!repeats) throw std::runtime_error("Invalid SPR workload");
    const auto source=make_tree(genes,shape=="ladder");std::uint64_t hash=0;std::size_t visited=0;std::vector<double> samples;
    for(std::size_t rep=0;rep<=repeats;++rep) {
        const auto began=std::chrono::steady_clock::now();std::uint64_t current=1469598103934665603ULL;std::size_t count=0;
        if(method=="legacy") {
            const auto trees=aioi::spr_neighbors(source,radius);
            for(const auto& t:trees) {checksum(t,current);++count;if(mode=="prefix") break;}
        } else {
            aioi::SprCandidates next(source,radius);
            while(next.next()) {checksum(next.tree(),current);++count;if(mode=="prefix") break;}
        }
        const double elapsed=std::chrono::duration<double>(std::chrono::steady_clock::now()-began).count();
        if(rep&&(hash!=current||visited!=count)) throw std::runtime_error("Unstable SPR workload");
        hash=current;visited=count;if(rep) samples.push_back(elapsed);
    }
    rusage usage{};getrusage(RUSAGE_SELF,&usage);
    std::cout<<std::setprecision(17)<<"{\"kind\":\"SPR_generation_and_full_ordered_node_checksum_not_inference\",\"method\":"<<aioi::json_string(method)<<",\"genes\":"<<genes<<",\"shape\":"<<aioi::json_string(shape)<<",\"radius\":"<<radius<<",\"mode\":"<<aioi::json_string(mode)<<",\"warmups\":1,\"visited\":"<<visited<<",\"checksum\":"<<hash<<",\"peak_rss_bytes\":"<<usage.ru_maxrss<<",\"samples_seconds\":[";
    for(std::size_t i=0;i<samples.size();++i) {if(i) std::cout<<',';std::cout<<samples[i];}std::cout<<"]}\n";
}catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
