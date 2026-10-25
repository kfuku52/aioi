// Development-only P11 exact-content/exception/ownership verifier.
// UNBUILT and UNEXECUTED by the reviewing subagent.
// Baseline canonical_newick is embedded in a separate namespace, extracted
// verbatim from published 2814e623f442e142275b6ba9ccd88cc2b7c87614.
// Adapted from the preserved round2 canonical verifier; no timed workload.
// baseline likelihood.cpp SHA256: b09f55892c000557fe55b922d92578caeddd2276fed6f1227e3bb13c9e878796
// historical driver.cpp SHA256: 7a1f0d5cf3b11314a7cbc2b603a55005441575f782b73b765af6bfc7bc51f6c4
#include "aioi/search.hpp"
#include <algorithm>
#include <bit>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <ctime>
#include <iomanip>
#include <iostream>
#include <limits>
#include <locale>
#include <new>
#include <random>
#include <stdexcept>
#include <sstream>
#include <sys/resource.h>
#include <typeinfo>

namespace {
thread_local bool track=false;
thread_local std::size_t allocations=0,fail_at=std::numeric_limits<std::size_t>::max();
void* allocate(std::size_t size) {
    if(track&&allocations++==fail_at) throw std::bad_alloc();
    if(auto* p=std::malloc(size?size:1)) return p;
    throw std::bad_alloc();
}
}
void* operator new(std::size_t n) {return allocate(n);}
void* operator new[](std::size_t n) {return allocate(n);}
void operator delete(void* p) noexcept {std::free(p);}
void operator delete[](void* p) noexcept {std::free(p);}
void operator delete(void* p,std::size_t) noexcept {std::free(p);}
void operator delete[](void* p,std::size_t) noexcept {std::free(p);}

namespace p11_baseline {
using aioi::Tree;
using aioi::NodeId;
std::string canonical_newick(const Tree& tree,bool lengths) {
    auto visit=[&](auto&& self,NodeId id)->std::string {
        const auto& node=tree.nodes.at(id); std::string result;
        if(node.leaf()) {
            result="'"; for(char c:node.label) {result+=c;if(c=='\'') result+='\'';} result+="'";
        } else if(node.children.size()==2) {
            auto left=self(self,node.children[0]),right=self(self,node.children[1]);
            if(right<left) std::swap(left,right);
            result="(";result+=left;result+=",";result+=right;result+=")";
        } else {
            std::vector<std::string> children; for(auto c:node.children) children.push_back(self(self,c));
            std::sort(children.begin(),children.end()); result="(";
            for(std::size_t k=0;k<children.size();++k) {if(k) result+=",";result+=children[k];} result+=")";
        }
        if(lengths&&id!=tree.root) {std::ostringstream out;out<<std::setprecision(17)<<node.length.value_or(.1);result+=":"+out.str();}
        return result;
    };
    return visit(visit,tree.root)+";";
}
}
namespace {
std::size_t checks=0;
void expect(bool value,const char* message) {++checks;if(!value) throw std::runtime_error(message);}
std::uint64_t hash=14695981039346656037ULL,bytes=0,visited=0;
void consume(const std::string& text) {
    bytes+=text.size();for(unsigned char c:text) {hash^=c;hash*=1099511628211ULL;}
}
bool same_tree(const aioi::Tree& a,const aioi::Tree& b) {
    if(a.root!=b.root||a.unrooted!=b.unrooted||a.nodes.size()!=b.nodes.size()) return false;
    for(std::size_t i=0;i<a.nodes.size();++i) {
        const auto& x=a.nodes[i];const auto& y=b.nodes[i];
        if(x.label!=y.label||x.children!=y.children||x.parent!=y.parent||bool(x.length)!=bool(y.length)) return false;
        if(x.length&&std::bit_cast<std::uint64_t>(*x.length)!=std::bit_cast<std::uint64_t>(*y.length)) return false;
    }
    return true;
}
aioi::Tree make_tree(const std::string& shape,std::size_t n,bool duplicate=false) {
    aioi::Tree tree;
    auto leaf=[&](std::size_t i) {
        aioi::Node node;node.label="gene_"+std::to_string(duplicate?i%4:i);
        node.length=i%7==0?std::optional<double>{}:std::optional<double>{.123+static_cast<double>(i%5)*.01};
        const auto id=tree.nodes.size();tree.nodes.push_back(std::move(node));return id;
    };
    auto join=[&](aioi::NodeId left,aioi::NodeId right) {
        aioi::Node node;node.children={left,right};node.label="ignored_internal";node.length=.1;
        const auto id=tree.nodes.size();tree.nodes.push_back(std::move(node));tree.nodes[left].parent=id;tree.nodes[right].parent=id;return id;
    };
    if(shape=="balanced") {
        auto build=[&](auto&& self,std::size_t a,std::size_t b)->aioi::NodeId {
            if(b-a==1) return leaf(a);
            auto m=(a+b)/2;const auto left=self(self,a,m),right=self(self,m,b);return join(left,right);
        };
        tree.root=build(build,0,n);
    } else {
        tree.root=leaf(0);for(std::size_t i=1;i<n;++i) {const auto next=leaf(i);tree.root=join(tree.root,next);}
    }
    return tree;
}
void compare(const aioi::Tree& tree) {
    const auto copy=tree;
    for(bool lengths:{false,true}) {
        const auto expected=p11_baseline::canonical_newick(tree,lengths);
        const auto actual=aioi::canonical_newick(tree,lengths);
        expect(expected==actual,"Canonical public strings differ");consume(actual);
    }
    expect(same_tree(tree,copy),"Canonical serialization modified a public tree");
}
struct CustomPunctuation:std::numpunct<char> {
    char do_decimal_point() const override {return ',';}
    char do_thousands_sep() const override {return '_';}
    std::string do_grouping() const override {return "\3";}
};
std::string exception(const aioi::Tree& tree,bool reference) {
    try {(void)(reference?p11_baseline::canonical_newick(tree,true):aioi::canonical_newick(tree,true));return "none";}
    catch(const std::exception& e) {return std::string(typeid(e).name())+":"+e.what();}
}
void fault_sweep(const aioi::Tree& tree) {
    const auto saved=tree;const auto expected=p11_baseline::canonical_newick(tree,false);
    for(auto fn:{p11_baseline::canonical_newick,aioi::canonical_newick}) {
        track=true;allocations=0;fail_at=std::numeric_limits<std::size_t>::max();
        auto initial=fn(tree,false);track=false;const auto total=allocations;
        expect(initial==expected,"Fault sweep initial string differs");
        for(std::size_t fail=0;fail<total;++fail) {
            bool threw=false;track=true;allocations=0;fail_at=fail;
            try {auto text=fn(tree,false);track=false;expect(text==expected,"Allocation failure returned a damaged string");}
            catch(const std::bad_alloc&) {track=false;threw=true;}
            catch(...) {track=false;throw;}
            fail_at=std::numeric_limits<std::size_t>::max();
            expect(threw,"Expected an allocation failure on a visited allocation");
            expect(same_tree(tree,saved),"Allocation failure changed the source tree");
            expect(fn(tree,false)==expected,"Serialization did not recover after allocation failure");
        }
    }
}
template<class Producer>
void compare_stream(const aioi::Tree& tree) {
    const auto source=tree;Producer stream(tree);std::size_t count=0;
    while(stream.next()) {compare(stream.tree());expect(same_tree(stream.view().tree(),stream.tree()),"Published candidate view differs");++count;}
    expect(count>0,"Candidate stream unexpectedly empty");expect(!stream.next(),"Exhausted candidate stream restarted");
    expect(same_tree(tree,source),"Candidate stream modified its source");
}
int verify() {
    for(std::size_t n:{1U,2U,3U,10U,100U}) for(const auto& shape:{"balanced","comb"}) compare(make_tree(shape,n));
    // Exercise libc++ SSO boundaries and much longer quoted leaf payloads.
    for(std::size_t label_size:{0U,1U,20U,21U,22U,23U,24U,43U,300U,4096U}) {
        auto boundary=make_tree("balanced",4);
        for(auto& node:boundary.nodes) if(node.leaf()) node.label=std::string(label_size,'x')+"'";
        compare(boundary);
        if(label_size<50) fault_sweep(boundary);
    }
    auto tree=make_tree("balanced",8);std::vector<std::string> labels={"","'","quote''x","a,b():; []","日本語é","long_"+std::string(300,'q'),"duplicate","duplicate"};
    std::vector<double> lengths={0.,-0.,1e-300,std::numeric_limits<double>::denorm_min(),1e300,std::numeric_limits<double>::max(),std::numeric_limits<double>::infinity(),std::numeric_limits<double>::quiet_NaN(),-std::numeric_limits<double>::infinity(),-1.};
    for(std::size_t i=0;i<8;++i) {tree.nodes[i].label=labels[i];tree.nodes[i].length=lengths[i];}
    // Use every physical node, independent of the builder's leaf/internal layout.
    for(std::size_t i=0;i<tree.nodes.size();++i) {tree.nodes[i].label=labels[i%labels.size()];tree.nodes[i].length=lengths[i%lengths.size()];}
    compare(tree);tree.unrooted=true;compare(tree);
    const auto original=tree;
    std::mt19937 rng(2026102308);
    for(unsigned i=0;i<1000;++i) {
        for(auto& node:tree.nodes) std::shuffle(node.children.begin(),node.children.end(),rng);
        if(i%5==0) tree.nodes[rng()%tree.nodes.size()].length.reset();
        if(i%7==0) tree.nodes[rng()%tree.nodes.size()].label+="'";
        compare(tree);
    }
    tree=original;compare(tree);tree.root=tree.nodes[tree.root].children[0];compare(tree);tree=original;compare(tree);
    tree=make_tree("comb",17);compare(tree);tree=original;compare(tree);
    for(unsigned arity:{1U,2U,3U,4U,17U}) {
        aioi::Tree arbitrary;arbitrary.nodes.resize(arity+1);arbitrary.root=arity;
        for(unsigned i=0;i<arity;++i) {arbitrary.nodes[i].label=labels[i%labels.size()];arbitrary.nodes[i].length=lengths[i%lengths.size()];arbitrary.nodes[arity].children.push_back(i);arbitrary.nodes[i].parent=arity;}
        if(arity<=4) {do {compare(arbitrary);} while(std::next_permutation(arbitrary.nodes[arity].children.begin(),arbitrary.nodes[arity].children.end()));}
        else for(unsigned permutation=0;permutation<50;++permutation) {std::shuffle(arbitrary.nodes[arity].children.begin(),arbitrary.nodes[arity].children.end(),rng);compare(arbitrary);}
        if(arity<5) fault_sweep(arbitrary);
    }
    {const auto locale=std::locale();std::locale::global(std::locale(locale,new CustomPunctuation));
        try {compare(original);compare(make_tree("comb",30));} catch(...) {std::locale::global(locale);throw;}
        std::locale::global(locale);
    }
    for(unsigned bad:{0U,1U,2U}) {
        auto broken=make_tree("balanced",4);
        if(bad==0) broken.nodes.clear();else if(bad==1) broken.root=broken.nodes.size();else broken.nodes[broken.root].children.push_back(broken.nodes.size());
        expect(exception(broken,false)==exception(broken,true),"Out-of-range exception differs");
        expect(exception(broken,false)!="none","Invalid tree unexpectedly serialized");
    }
    fault_sweep(make_tree("balanced",8));
    for(bool duplicate:{false,true}) {
        compare_stream<aioi::NniCandidates>(make_tree("balanced",10,duplicate));
        compare_stream<aioi::RootCandidates>(make_tree("comb",10,duplicate));
        auto edited=make_tree("balanced",10,duplicate);const auto saved=edited;
        aioi::NniCandidates moves(edited);expect(moves.next(),"No mutable NNI move");
        aioi::apply_nni(edited,moves.move());compare(edited);aioi::apply_nni(edited,moves.move());
        expect(same_tree(edited,saved),"NNI rollback differs");compare(edited);
    }
    std::cout<<"{\"status\":\"passed\",\"checks\":"<<checks<<",\"hash\":"<<hash<<",\"bytes\":"<<bytes<<"}\n";
    return 0;
}
}
int main() {try {return verify();}
catch(const std::exception& e) {track=false;std::cerr<<e.what()<<'\n';return 1;}}
