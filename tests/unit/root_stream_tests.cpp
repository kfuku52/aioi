#include "aioi/search.hpp"
#include "aioi/timing.hpp"
#include <iostream>
#include <random>
#include <stdexcept>

namespace {
std::size_t checks=0,roots=0;
void expect(bool value,const char* message) {++checks;if(!value) throw std::runtime_error(message);}
void identical(const aioi::Tree& a,const aioi::Tree& b) {
    expect(a.root==b.root&&a.unrooted==b.unrooted&&a.nodes.size()==b.nodes.size(),"Root layout differs");
    for(std::size_t i=0;i<a.nodes.size();++i) {
        const auto& x=a.nodes[i];const auto& y=b.nodes[i];
        expect(x.label==y.label&&x.parent==y.parent&&x.children==y.children&&x.length==y.length,"Root ordered nodes/length bits differ");
    }
}
void compare(const aioi::Tree& input) {
    const auto before=input;const auto legacy=aioi::root_candidates(input);
    const auto key=aioi::RootCandidates::topology_key(input);
    aioi::RootCandidates stream(input);std::size_t i=0;const aioi::Tree* address=nullptr;
    const auto size=stream.size();
    expect(!size||*size==legacy.size(),"Root scan work total disagrees with the enumerated roots");
    while(stream.next()) {
        expect(i<legacy.size(),"Extra stream root");identical(stream.tree(),legacy[i++]);++roots;
        if(input.nodes.size()<=12) expect(aioi::RootCandidates::topology_key(stream.tree())==key,
            "Rerooting changed the unrooted topology key");
        expect(!address||address==&stream.tree(),"Stream did not reuse its candidate object");address=&stream.tree();
    }
    expect(i==legacy.size(),"Missing stream root");expect(!stream.next(),"Exhausted stream restarted");identical(input,before);
    expect(stream.size()==size,"Root scan work total changed after exhaustion");
    // A producer owns a snapshot even if the caller replaces its source.
    auto changing=input;aioi::RootCandidates captured(changing);changing=aioi::parse_newick("(x,y);",false);
    i=0;while(captured.next()) identical(captured.tree(),legacy[i++]);
}
aioi::Tree balanced(std::size_t n) {
    aioi::Tree t;
    auto build=[&](auto&& self,std::size_t a,std::size_t b,std::optional<aioi::NodeId> parent)->aioi::NodeId {
        const auto id=t.nodes.size();t.nodes.emplace_back();t.nodes[id].parent=parent;t.nodes[id].length=.123;
        if(b-a==1) t.nodes[id].label="g"+std::to_string(a);
        else {const auto m=(a+b)/2;const auto x=self(self,a,m,id),y=self(self,m,b,id);t.nodes[id].children={x,y};}
        return id;
    };
    t.root=build(build,0,n,{});return t;
}
}
int main() {try {
    for(const auto& text:{"a;","(a,b);","((a:0,b:0.123)tag,(c,d:10)):9;","[&U](a:0,(b,c):1,d:2);","(('a,b','quote''x'),(c,d));"}) compare(aioi::parse_newick(text,false));
    const auto key=[](auto text){return aioi::RootCandidates::topology_key(aioi::parse_newick(text,false));};
    expect(key("(('a''q':2,b:3)inside,(c,d));")==key("(d:1,c:4,(b:2,'a''q':8));"),
           "Root, child order, numbering, internal names or lengths changed the key");
    expect(key("((a,b),(c,d));")!=key("((a,c),(b,d));"),"Different quartet splits share a key");
    std::mt19937 rng(2026101601);auto t=aioi::parse_newick("(((a,b),c),(d,(e,f)));",false);
    for(unsigned i=0;i<2000;++i) {
        compare(t);const auto moves=i%3==0?aioi::root_candidates(t):i%3==1?aioi::nni_neighbors(t):aioi::spr_neighbors(t,3);
        t=moves[rng()%moves.size()];
        if(i%11==0) t=aioi::parse_newick(aioi::canonical_newick(t),false);
        for(std::size_t j=0;j<t.nodes.size();++j) {
            if((j+i)%3==0) t.nodes[j].length.reset();else t.nodes[j].length=double(j+i)/123;
        }
    }
    // Duplicate native labels require the exact old canonical dedup policy.
    t=aioi::parse_newick("((a,b),(c,d));",false);
    for(auto& n:t.nodes) if(n.leaf()) n.label="duplicate";
    compare(t);for(auto& n:t.nodes) if(n.leaf()) n.label=n.parent==t.nodes[1].parent?"x":"y";compare(t);
    compare(balanced(100));compare(balanced(128));
    {aioi::TimingSession session(true);aioi::TimingScope run(aioi::TimingPhase::run);
        const auto big=balanced(1000);aioi::RootCandidates stream(big);
        for(unsigned i=0;i<5;++i) expect(stream.next(),"Large prefix missing");
        expect(session.counters()[static_cast<std::size_t>(aioi::TimingCounter::root_candidates)]==5,"Early termination generated unvisited roots");
    }
    std::cout<<"Root stream checks="<<checks<<", ordered roots="<<roots<<", 2000 NNI/SPR/root/reparse sequences; exact legacy layout/lengths/dedup and bounded prefix generation verified\n";
}catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
