// Development-only fixed-work kernels. Compile this same driver against both
// libraries; checksums include ordered outputs, not only candidate counts.
#include "aioi/search.hpp"
#include <bit>
#include <chrono>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <random>
#include <sstream>
#include <stdexcept>
#include <sys/resource.h>

namespace {
aioi::Tree make_tree(std::size_t leaves,bool ladder=false) {
    aioi::Tree t;t.nodes.reserve(2*leaves-1);
    auto visit=[&](auto&& self,std::size_t a,std::size_t b,std::optional<aioi::NodeId> parent)->aioi::NodeId {
        const auto id=t.nodes.size();t.nodes.emplace_back();t.nodes[id].parent=parent;t.nodes[id].length=.1;
        if(b-a==1) t.nodes[id].label="g"+std::to_string(a);
        else {const auto mid=ladder?b-1:(a+b)/2;const auto l=self(self,a,mid,id),r=self(self,mid,b,id);t.nodes[id].children={l,r};}
        return id;
    };
    t.root=visit(visit,0,leaves,{});return t;
}
void word(std::uint64_t& hash,std::uint64_t x) {hash^=x;hash*=1099511628211ULL;}
}
int main(int argc,char** argv) {try {
    if(argc!=5) throw std::runtime_error("mode taxa sites repeats");
    const std::string mode=argv[1];const auto taxa=std::stoull(argv[2]),sites=std::stoull(argv[3]),repeats=std::stoull(argv[4]);
    if(taxa<2||!sites||!repeats) throw std::runtime_error("Positive workload required");
    if(mode!="nni-balanced"&&mode!="nni-ladder"&&mode!="parse"&&mode!="patterns-repeat"&&mode!="patterns-unique"&&mode!="transition"&&mode!="sequence"&&mode!="edge") throw std::runtime_error("Unknown kernel");
    const auto tree=make_tree(taxa,mode=="nni-ladder");
    aioi::Alignment alignment;alignment.datatype=aioi::Datatype::dna;alignment.columns=alignment.sites=sites;
    std::mt19937_64 random(2026101501);std::ostringstream fasta;
    for(std::size_t i=0;i<taxa;++i) {
        auto& masks=alignment.masks["g"+std::to_string(i)];masks.resize(sites);std::vector<std::uint64_t> prefix(64);
        for(auto& mask:prefix) mask=1ULL<<(random()%4);
        fasta<<">g"<<i<<'\n';
        for(std::size_t j=0;j<sites;++j) {masks[j]=mode=="patterns-repeat"?prefix[j%64]:1ULL<<(random()%4);fasta<<"ACGT"[std::countr_zero(masks[j])];}fasta<<'\n';
    }
    const auto text=fasta.str();aioi::SubstitutionParameters parameters;parameters.frequencies={.17,.21,.33,.29};
    const auto substitution=aioi::make_substitution(aioi::parse_model("GTR+G4+I",aioi::Datatype::dna),aioi::Datatype::dna,parameters);
    std::unique_ptr<aioi::SequenceLikelihood> sequence;
    if(mode=="sequence"||mode=="edge") sequence=std::make_unique<aioi::SequenceLikelihood>(alignment,substitution);
    std::vector<double> samples;std::uint64_t checksum=0;std::size_t operations=0;
    for(std::size_t rep=0;rep<=repeats;++rep) {
        std::uint64_t hash=1469598103934665603ULL;std::size_t count=0;
        const auto began=std::chrono::steady_clock::now();
        if(mode.starts_with("nni-")) {
            aioi::NniCandidates candidates(tree);
            while(candidates.next()) {
                const auto move=candidates.move();const auto& t=candidates.tree();
                word(hash,move.child);word(hash,move.which);
                for(auto c:t.nodes[move.child].children) {word(hash,c);word(hash,t.nodes[c].parent.value());}
                ++count;
            }
        } else if(mode=="parse") {
            const auto a=aioi::parse_fasta(text,"dna");
            for(const auto& [label,masks]:a.masks) {for(unsigned char c:label) word(hash,c);for(auto mask:masks) word(hash,mask);}
            count=taxa*sites;
        } else if(mode.starts_with("patterns-")) {
            const auto p=aioi::compress_patterns(alignment);
            for(const auto& label:p.taxa) for(unsigned char c:label) word(hash,c);
            for(std::size_t j=0;j<p.masks.size();++j) {word(hash,std::bit_cast<std::uint64_t>(p.weights[j]));for(auto mask:p.masks[j]) word(hash,mask);}
            count=p.masks.size();
        } else if(mode=="transition") {
            for(unsigned i=0;i<20000;++i) {const auto matrix=substitution.transition(.0001*(i%1000));for(auto v:matrix) word(hash,std::bit_cast<std::uint64_t>(v));++count;}
        } else {
            auto t=tree;const auto order=aioi::postorder(t);
            for(unsigned i=0;i<40;++i) {
                const auto edge=order[i%(order.size()-1)];
                t.nodes[edge].length=.01+.003*i;
                const auto value=mode=="sequence"?sequence->evaluate(t):sequence->edge_likelihood(t,edge).evaluate(.05);
                word(hash,std::bit_cast<std::uint64_t>(value));++count;
            }
        }
        const double elapsed=std::chrono::duration<double>(std::chrono::steady_clock::now()-began).count();
        // Cache warmup may change costs, but never the scientific result.
        if(rep&&(checksum!=hash||operations!=count)) throw std::runtime_error("Unstable kernel output");
        checksum=hash;operations=count;if(rep) samples.push_back(elapsed);
    }
    rusage usage{};getrusage(RUSAGE_SELF,&usage);
    std::cout<<std::setprecision(17)<<"{\"kind\":\"fixed_work_kernel_not_full_inference\",\"mode\":"<<aioi::json_string(mode)<<",\"taxa\":"<<taxa<<",\"sites\":"<<sites<<",\"warmups\":1,\"operations\":"<<operations<<",\"checksum\":"<<checksum<<",\"peak_rss_bytes\":"<<usage.ru_maxrss<<",\"samples_seconds\":[";
    for(std::size_t i=0;i<samples.size();++i) {if(i) std::cout<<',';std::cout<<samples[i];}std::cout<<"]}\n";
}catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
