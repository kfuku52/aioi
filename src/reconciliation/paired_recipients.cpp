#include "aioi/detail/paired_recipients.hpp"
#include "aioi/error.hpp"
#include "aioi/timing.hpp"

namespace aioi::detail {
PairedRecipients::PairedRecipients(const std::vector<RecipientFork>& forks,const std::vector<std::size_t>& counts,NodeId root):forks_(forks),counts_(counts),root_(root) {
    if(counts.empty()||root>=counts.size()) invalid("Paired recipient layout shape mismatch");
    const auto n=counts.size();std::vector<unsigned> parents(n,0);std::vector<bool> internal(n,false),ready(n,true);
    for(const auto& f:forks) {
        if(f.id>=n||f.left>=n||f.right>=n||internal[f.id]||f.id==f.left||f.id==f.right||f.left==f.right) invalid("Paired recipient fork outside binary layout");
        internal[f.id]=true;ready[f.id]=false;++parents[f.left];++parents[f.right];
    }
    std::vector<std::size_t> subtree(n,1),incomparable(n,0);
    for(const auto& f:forks) {
        if(!ready[f.left]||!ready[f.right]) invalid("Paired recipient forks must be postordered");
        subtree[f.id]+=subtree[f.left];subtree[f.id]+=subtree[f.right];ready[f.id]=true;
    }
    for(auto it=forks.rbegin();it!=forks.rend();++it) {
        incomparable[it->left]=incomparable[it->id]+subtree[it->right];incomparable[it->right]=incomparable[it->id]+subtree[it->left];
    }
    for(std::size_t i=0;i<n;++i) if(parents[i]!=(i==root?0U:1U)||counts[i]!=incomparable[i]) invalid("Paired recipient counts or connectivity differ from layout");
}
PairedRecipientStatistics PairedRecipients::means(const std::vector<double>& u,const std::vector<double>& v,std::vector<double>& um,std::vector<double>& vm) const {
    const auto n=counts_.size();
    if(u.size()!=n||v.size()!=n||&um==&vm||&u==&um||&u==&vm||&v==&um||&v==&vm) throw Error(ExitCode::numerical,"Paired recipient input/output shape or alias mismatch");
    subtree_.resize(n);ancestors_.resize(n);um.resize(n);vm.resize(n);ancestors_[root_]={0,0};
    for(std::size_t i=0;i<n;++i) subtree_[i]={u[i],v[i]};
    for(const auto& f:forks_) for(unsigned lane=0;lane<2;++lane) {
        subtree_[f.id][lane]+=subtree_[f.left][lane];subtree_[f.id][lane]+=subtree_[f.right][lane];
    }
    for(auto it=forks_.rbegin();it!=forks_.rend();++it) {
        const Pair value{ancestors_[it->id][0]+u[it->id],ancestors_[it->id][1]+v[it->id]};
        ancestors_[it->left]=value;ancestors_[it->right]=value;
    }
    const auto total=subtree_[root_];for(auto& rows:exceptions_) rows.clear();
    for(std::size_t i=0;i<n;++i) for(unsigned lane=0;lane<2;++lane) {
        auto& mean=lane?vm[i]:um[i];
        if(!counts_[i]) {mean=0;continue;}
        const auto sum=total[lane]-subtree_[i][lane]-ancestors_[i][lane];
        if(sum<1e-10L*total[lane]) exceptions_[lane].push_back(i);
        else mean=static_cast<double>(sum/static_cast<long double>(counts_[i]));
    }
    PairedRecipientStatistics statistics;
    if(!exceptions_[0].empty()||!exceptions_[1].empty()) {
        TimingScope phase(TimingPhase::optimized_recipient_positive);
        incomparable_.resize(n);incomparable_[root_]={0,0};
        for(auto it=forks_.rbegin();it!=forks_.rend();++it) for(unsigned lane=0;lane<2;++lane) {
            incomparable_[it->left][lane]=incomparable_[it->id][lane]+subtree_[it->right][lane];
            incomparable_[it->right][lane]=incomparable_[it->id][lane]+subtree_[it->left][lane];
        }
        for(unsigned lane=0;lane<2;++lane) {
            statistics.positive_calls+=!exceptions_[lane].empty();statistics.positive_rows+=exceptions_[lane].size();
            for(auto i:exceptions_[lane]) (lane?vm[i]:um[i])=static_cast<double>(incomparable_[i][lane]/static_cast<long double>(counts_[i]));
        }
    }
    return statistics;
}
std::size_t PairedRecipients::working_memory_bytes() const {
    return sizeof(*this)+(subtree_.capacity()+ancestors_.capacity()+incomparable_.capacity())*sizeof(Pair)
        +(exceptions_[0].capacity()+exceptions_[1].capacity())*sizeof(NodeId);
}
}
