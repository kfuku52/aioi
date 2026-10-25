// Development-only fixed-work candidate generation benchmark, not inference.
#include "aioi/search.hpp"
#include <bit>
#include <chrono>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <sys/resource.h>

namespace {
aioi::Tree make_tree(std::size_t leaves,bool ladder) {
    aioi::Tree tree;tree.nodes.reserve(2*leaves-1);
    auto build=[&](auto&& self,std::size_t a,std::size_t b,std::optional<aioi::NodeId> parent)->aioi::NodeId {
        const auto id=tree.nodes.size();tree.nodes.emplace_back();tree.nodes[id].parent=parent;
        tree.nodes[id].length=id%3?std::optional<double>(.001*(id+1)):std::nullopt;
        if(b-a==1) tree.nodes[id].label="g"+std::to_string(a);
        else {const auto mid=ladder?b-1:(a+b)/2;const auto left=self(self,a,mid,id),right=self(self,mid,b,id);tree.nodes[id].children={left,right};}
        return id;
    };
    tree.root=build(build,0,leaves,{});return tree;
}
}
int main(int argc,char** argv) {try {
    if(argc!=8) throw std::runtime_error("spr|nni|root genes balanced|ladder radius limit loops full|local");
    const std::string kind=argv[1],shape=argv[3],digest=argv[7];
    const auto genes=std::stoull(argv[2]),radius=std::stoull(argv[4]),limit=std::stoull(argv[5]),loops=std::stoull(argv[6]);
    if(genes<3||!limit||!loops||(shape!="balanced"&&shape!="ladder")||(digest!="full"&&digest!="local")) throw std::runtime_error("Invalid workload");
    const auto source=make_tree(genes,shape=="ladder");
    std::uint64_t hash=1469598103934665603ULL;std::size_t visited=0;
    auto word=[&](std::uint64_t value) {hash^=value;hash*=1099511628211ULL;};
    auto node=[&](const aioi::Tree& t,aioi::NodeId id) {
        word(id);const auto& n=t.nodes[id];word(n.parent.value_or(t.nodes.size()));word(n.children.size());
        for(auto child:n.children) word(child);
        word(n.length.has_value());if(n.length) word(std::bit_cast<std::uint64_t>(*n.length));
        for(unsigned char c:n.label) word(c);word(0);
    };
    auto consume=[&](const aioi::Tree& t,aioi::NodeId first,aioi::NodeId second) {
        word(t.root);word(t.unrooted);word(first);word(second);
        if(digest=="full") for(aioi::NodeId id=0;id<t.nodes.size();++id) node(t,id);
        else {node(t,t.root);node(t,first);node(t,second);}
        ++visited;
    };
    const auto began=std::chrono::steady_clock::now();
    for(std::size_t loop=0;loop<loops;++loop) {
        std::size_t count=0;
        if(kind=="spr") {aioi::SprCandidates c(source,radius);while(count<limit&&c.next()) {const auto m=c.move();consume(c.tree(),m.pruned,m.target);++count;}}
        else if(kind=="nni") {aioi::NniCandidates c(source);while(count<limit&&c.next()) {const auto m=c.move();consume(c.tree(),m.child,m.which);++count;}}
        else if(kind=="root") {aioi::RootCandidates c(source);while(count<limit&&c.next()) {const auto& t=c.tree();consume(t,t.nodes[t.root].children[0],t.nodes[t.root].children[1]);++count;}}
        else throw std::runtime_error("Invalid candidate kind");
    }
    const double elapsed=std::chrono::duration<double>(std::chrono::steady_clock::now()-began).count();
    rusage usage{};getrusage(RUSAGE_SELF,&usage);
    std::cout<<std::setprecision(17)<<"{\"seconds\":"<<elapsed<<",\"peak_rss_bytes\":"<<usage.ru_maxrss<<",\"visited\":"<<visited<<",\"checksum\":"<<hash<<"}\n";
}catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
