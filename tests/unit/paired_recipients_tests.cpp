#include "aioi/detail/paired_recipients.hpp"
#include "aioi/detail/positive_recipients.hpp"
#include "aioi/likelihood.hpp"
#include "aioi/timing.hpp"
#include <algorithm>
#include <bit>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <random>
#include <stdexcept>

namespace {
std::size_t checks=0;
void expect(bool ok,const char* text) {++checks;if(!ok) throw std::runtime_error(text);}
std::string text(unsigned a,unsigned b,bool ladder) {if(b-a==1) return "s"+std::to_string(a);const auto m=ladder?b-1:(a+b)/2;return "("+text(a,m,ladder)+","+text(m,b,ladder)+")";}
bool exact(const std::vector<double>& a,const std::vector<double>& b) {if(a.size()!=b.size()) return false;for(std::size_t i=0;i<a.size();++i) if(std::bit_cast<std::uint64_t>(a[i])!=std::bit_cast<std::uint64_t>(b[i])) return false;return true;}
// Frozen scalar positive-exception equations from 7d2b66e, with no shared
// workspace or paired traversal. Preserve every lane's addition/order exactly.
std::vector<double> scalar(const std::vector<double>& values,const std::vector<aioi::detail::RecipientFork>& forks,const std::vector<std::size_t>& counts,aioi::NodeId root,aioi::detail::PairedRecipientStatistics& stats) {
    const auto n=values.size();std::vector<double> means(n,0);std::vector<long double> subtree(values.begin(),values.end()),ancestors(n,0),incomparable;std::vector<std::size_t> exceptions;
    for(const auto& f:forks) {subtree[f.id]+=subtree[f.left];subtree[f.id]+=subtree[f.right];}
    for(auto it=forks.rbegin();it!=forks.rend();++it) {const auto value=ancestors[it->id]+values[it->id];ancestors[it->left]=value;ancestors[it->right]=value;}
    const auto total=subtree[root];
    for(std::size_t i=0;i<n;++i) if(counts[i]) {const auto sum=total-subtree[i]-ancestors[i];if(sum<1e-10L*total) {exceptions.push_back(i);continue;}means[i]=static_cast<double>(sum/static_cast<long double>(counts[i]));}
    if(!exceptions.empty()) {
        incomparable.assign(n,0);for(auto it=forks.rbegin();it!=forks.rend();++it) {incomparable[it->left]=incomparable[it->id]+subtree[it->right];incomparable[it->right]=incomparable[it->id]+subtree[it->left];}
        for(auto i:exceptions) means[i]=static_cast<double>(incomparable[i]/static_cast<long double>(counts[i]));
        ++stats.positive_calls;stats.positive_rows+=exceptions.size();
    }
    return means;
}
}
int main() {try {
    aioi::TimingSession timing(true);
    std::mt19937_64 rng(2026101608);std::uniform_real_distribution<double> uniform(0,1);
    for(unsigned leaves:{1U,2U,4U,32U,64U,128U,1000U}) for(bool ladder:{false,true}) {
        if(ladder&&leaves>128) continue;
        const auto tree=aioi::parse_newick(text(0,leaves,ladder)+";",true);const auto n=tree.nodes.size();
        std::vector<aioi::detail::RecipientFork> forks;for(auto id:aioi::postorder(tree)) if(!tree.nodes[id].leaf()) forks.push_back({id,tree.nodes[id].children[0],tree.nodes[id].children[1]});
        auto ancestor=[&](std::size_t a,std::size_t b) {while(true) {if(a==b) return true;if(!tree.nodes[b].parent) return false;b=*tree.nodes[b].parent;}};
        std::vector<std::size_t> counts(n,0);for(std::size_t i=0;i<n;++i) for(std::size_t j=0;j<n;++j) if(!ancestor(i,j)&&!ancestor(j,i)) ++counts[i];
        aioi::detail::PairedRecipients pair(forks,counts,tree.root);aioi::detail::PositiveRecipients positive(tree);
        expect(positive.counts()==counts,"Independent recipient counts differ");
        std::vector<double> u(n),v(n),um,vm;
        for(unsigned rep=0;rep<24;++rep) {
            for(std::size_t i=0;i<n;++i) {u[i]=rep==0?0:rep==1?-0.:uniform(rng)*(rep%3==0?1e-300:rep%3==1?1e-14:1);v[i]=rep<2?0:uniform(rng)*(rep%4==0?1e-250:1);}
            if(rep%3==1) u[n/2]=1;
            if(rep%4==1) {std::fill(v.begin(),v.end(),0);v[n-1]=1;}
            aioi::detail::PairedRecipientStatistics expected;const auto a=scalar(u,forks,counts,tree.root,expected),b=scalar(v,forks,counts,tree.root,expected);
            const auto actual=pair.means(u,v,um,vm);expect(exact(a,um)&&exact(b,vm),"Paired means changed scalar result bits");
            expect(actual.positive_calls==expected.positive_calls&&actual.positive_rows==expected.positive_rows,"Paired means changed cancellation provenance");
            std::vector<double> oracle;positive.means(u,oracle);for(std::size_t i=0;i<n;++i) expect(std::abs(um[i]-oracle[i])<1e-12,"Paired means differ from independent positive sums");
            expected={};const auto same=scalar(u,forks,counts,tree.root,expected);const auto twice=pair.means(u,u,um,vm);expect(exact(um,same)&&exact(vm,same)&&twice.positive_calls==2*expected.positive_calls&&twice.positive_rows==2*expected.positive_rows,"Identical input lanes changed results/counters");
        }
        // Three arrays of two long doubles, plus two exception vectors whose
        // geometric capacity can reach twice the node count. long double is
        // 8 bytes on macOS arm64 and 16 on Linux x86-64; retain the linear bound.
        constexpr auto bytes_per_node = 6*sizeof(long double)+4*sizeof(aioi::NodeId);
        expect(pair.working_memory_bytes()<n*bytes_per_node+4096,"Paired workspace is not linear");
    }
    const auto counters=timing.counters();
    const auto attempts=counters[static_cast<std::size_t>(aioi::TimingCounter::arm_recipient_pair_checks)];
    const auto certified=counters[static_cast<std::size_t>(aioi::TimingCounter::arm_recipient_pair_certified)];
    if(attempts) expect(certified>0 && certified<attempts,"Paired recipient regression must exercise certification and fallback");
    std::cout<<"Paired recipient checks="<<checks<<"; archived scalar bits/counters, independent positive oracle, cancellation, identical input lanes and repeated scratch verified\n";
}catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 1;}}
