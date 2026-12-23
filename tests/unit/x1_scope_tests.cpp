#include "aioi/detail/x1_profile.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <bit>
#include <cmath>
#include <iostream>
#include <limits>
#include <map>
#include <set>
#include <stdexcept>
#include <string>

namespace {
using namespace aioi;
using Distribution=std::map<std::string,double>;

void check(bool ok,const char* msg) { if(!ok) throw std::runtime_error(msg); }

std::string pair(const std::string& a,const std::string& b) {
    return a<b ? "("+a+","+b+")" : "("+b+","+a+")";
}

std::vector<std::string> shapes(unsigned mask) {
    if(std::has_single_bit(mask))
        return {std::string(1,static_cast<char>('a'+std::countr_zero(mask)))};
    std::vector<std::string> result;
    for(unsigned a=(mask-1)&mask;a;a=(a-1)&mask) {
        const auto b=mask^a;
        if(a>b) continue;
        for(const auto& x:shapes(a)) for(const auto& y:shapes(b)) result.push_back(pair(x,y));
    }
    return result;
}

// Forward enumeration on H, independent of the inverse inside recurrence.
Distribution forward(const Tree& h,NodeId u,const std::map<std::string,std::string>& mapping,
                     double within,double mixed) {
    const auto& node=h.nodes[u];
    if(node.leaf()) return {{node.label,1}};
    auto apply=[&](NodeId id){return forward(h,id,mapping,within,mixed);};
    const auto& c=node.children;
    unsigned eligible=0;
    for(auto child:c) if(!h.nodes[child].leaf()) ++eligible;
    std::set<std::string> species;
    std::vector<NodeId> stack{u};
    while(!stack.empty()) {
        const auto& n=h.nodes[stack.back()];
        stack.pop_back();
        if(n.leaf()) species.insert(mapping.at(n.label));
        else stack.insert(stack.end(),n.children.begin(),n.children.end());
    }
    const double eta=!eligible ? 0 : species.size()==1 ? within : mixed;
    Distribution out;
    for(const auto& [a,p]:apply(c[0])) for(const auto& [b,q]:apply(c[1]))
        out[pair(a,b)]+=(1-eta)*p*q;
    for(unsigned side=0;side<2;++side) {
        const auto& child=h.nodes[c[side]];
        if(child.leaf()) continue;
        for(const auto& [a,p]:apply(child.children[0]))
            for(const auto& [b,q]:apply(child.children[1]))
                for(const auto& [d,r]:apply(c[1-side])) {
                    const auto mass=eta*p*q*r/(2*eligible);
                    out[pair(pair(a,d),b)]+=mass;
                    out[pair(pair(b,d),a)]+=mass;
                }
    }
    double sum=0;
    for(const auto& item:out) sum+=item.second;
    check(std::abs(sum-1)<1e-12,"Unnormalized X1 row");
    return out;
}
}

int main() try {
    using namespace aioi;
    const auto species=parse_newick("((A,B),C);",true);
    QualityResult q;
    for(const auto& name:species.leaf_labels()) q.species[name].detection=name=="B"?.7:1.;
    const std::map<std::string,std::string> mapping{
        {"a","A"},{"b","A"},{"c","A"},{"d","A"},{"e","B"},{"f","C"}};
    UndatedDtl dtl(species,q,mapping,{.2,.03,.25});
    std::map<std::string,Tree> trees;
    for(const auto& shape:shapes(63)) trees.emplace(shape,parse_newick(shape+";",false));
    check(trees.size()==945,"Incomplete six-leaf enumeration");
    for(auto [w,m]:{std::pair{-0.1,0.},{0.,1.1},{std::numeric_limits<double>::quiet_NaN(),0.}}) {
        bool rejected=false;
        try { dtl.evaluate_x1_scopes(trees.begin()->second,w,m); }
        catch(const Error& e) { rejected=e.code()==ExitCode::input; }
        check(rejected,"Invalid scope rate was accepted");
    }
    for(auto [w,m]:{std::pair{0.,0.},{1.,0.},{0.,1.},{1.,1.},{.3,.7},{.7,.3},{.4,.4}}) {
        Distribution expected;
        for(const auto& [label,h]:trees) {
            const auto base=std::exp(dtl.evaluate(h,0).log_likelihood);
            for(const auto& [g,p]:forward(h,h.root,mapping,w,m)) expected[g]+=base*p;
        }
        for(const auto& [label,g]:trees) {
            const auto score=dtl.evaluate_x1_scopes(g,w,m).log_likelihood;
            check(std::abs(score-std::log(expected.at(label)))<1e-9,"Forward and inverse scores differ");
            if(w==m) check(std::abs(score-dtl.evaluate(g,w).log_likelihood)<1e-9,"Diagonal mismatch");
        }
    }
    // Complete detection and no loss restrict the origin to the terminal A branch.
    auto full=q;
    full.species["B"].detection=1;
    UndatedDtl pure(species,full,mapping,{.1,0,0});
    for(auto [text,ratio]:{std::pair{"((a,b),c);",1.},{"((a,b),(c,d));",2.},{"(((a,b),c),d);",.75}}) {
        auto g=parse_newick(text,false);
        const double base=dtl.evaluate(g,0).log_likelihood;
        const auto x=dtl.evaluate_x1_scopes(g,1,0).log_likelihood;
        // A pure terminal duplication model gives exact four-copy shape ratios.
        check(std::abs(std::exp(pure.evaluate_x1_scopes(g,1.,0.).log_likelihood-
              pure.evaluate(g,0).log_likelihood)-ratio)<1e-10,"Copy shape effect changed");
        auto report=detail::profile_x1_scopes(dtl,g,0,base);
        check(report.at("eta_mixed").null(),"Absent mixed eta reported");
        if(ratio==1.) check(report.at("eta_within").null() && std::abs(base-x)<1e-10,"Flat triplet fit");
    }
    std::cout<<"Verified 945 trees at seven X1 rate pairs\n";
} catch(const std::exception& e) { std::cerr<<e.what()<<'\n';return 1; }
