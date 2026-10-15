#include "aioi/search.hpp"
#include "aioi/error.hpp"
#include "aioi/timing.hpp"
#include <algorithm>
#include <array>
#include <unordered_map>

namespace aioi {
namespace {
// The same edit order and optional-length arithmetic as spr_neighbors().
void edit(Tree& t,SprMove move) {
    const auto u=move.pruned,w=move.target,p=*t.nodes[u].parent,g=*t.nodes[p].parent;
    const auto v=t.nodes[p].children[t.nodes[p].children[0]==u?1:0];
    for(auto& c:t.nodes[g].children) if(c==p) c=v;
    t.nodes[v].parent=g;t.nodes[v].length=t.nodes[v].length.value_or(.1)+t.nodes[p].length.value_or(.1);
    const auto parent=*t.nodes[w].parent;
    for(auto& c:t.nodes[parent].children) if(c==w) c=p;
    const double length=t.nodes[w].length.value_or(.1);
    t.nodes[p].parent=parent;t.nodes[p].length=length*.5;t.nodes[p].children={u,w};
    t.nodes[u].parent=p;t.nodes[w].parent=p;t.nodes[w].length=length*.5;
}
using Clade=std::array<std::size_t,4>; // Up to two half-open DFS leaf intervals.
Clade unite(std::size_t a,std::size_t b,std::size_t c,std::size_t d) {
    if(a>c) {std::swap(a,c);std::swap(b,d);}
    if(c<=b) return {a,std::max(b,d),0,0};
    return {a,b,c,d};
}
Clade subtract(std::size_t a,std::size_t b,std::size_t c,std::size_t d) {
    if(a==c) return {d,b,0,0};
    if(b==d) return {a,c,0,0};
    return {a,c,d,b};
}
std::uint64_t hash_clade(const Clade& clade) {
    std::uint64_t hash=1469598103934665603ULL;
    for(auto x:clade) {hash^=static_cast<std::uint64_t>(x);hash*=1099511628211ULL;}
    return hash;
}
}
void apply_spr(Tree& tree,SprMove move) {
    if(move.pruned>=tree.nodes.size()||move.target>=tree.nodes.size()||move.pruned==tree.root||move.target==tree.root) invalid("Invalid SPR move");
    const auto& node=tree.nodes[move.pruned];
    if(!node.parent||*node.parent==tree.root||move.target==*node.parent) invalid("Invalid SPR prune/target edge");
    if(tree.nodes[*node.parent].children.size()!=2) unsupported("SPR requires binary non-root nodes");
    for(auto id=move.target;;) {if(id==move.pruned) invalid("SPR target lies inside pruned subtree");if(!tree.nodes[id].parent) break;id=*tree.nodes[id].parent;}
    edit(tree,move);
}
struct SprCandidates::Impl {
    Tree candidate;
    std::vector<NodeId> order,parent,sibling,targets;
    std::vector<std::size_t> position,depth,low,high,marks;
    std::vector<std::pair<NodeId,std::size_t>> pending;
    std::size_t radius,index=0,target_index=0;
    std::uint64_t mask;
    bool prepared=false,duplicate_labels=false;
    SprMove move;
    std::set<std::string> canonical_keys;
    std::unordered_multimap<std::uint64_t,SprMove> seen;
    struct Undo {NodeId id;std::optional<NodeId> parent;std::optional<double> length;std::array<NodeId,3> children{};std::size_t size=0;};
    std::array<Undo,6> undo;
    std::size_t undo_size=0;
    Impl(const Tree& tree,std::size_t r,std::uint64_t m):candidate(tree),order(postorder(tree)),parent(tree.nodes.size()),sibling(tree.nodes.size()),position(tree.nodes.size()),depth(tree.nodes.size()),low(tree.nodes.size()),high(tree.nodes.size()),marks(tree.nodes.size(),0),radius(r),mask(m) {
        std::set<std::string> labels;std::size_t leaves=0;
        for(std::size_t i=0;i<order.size();++i) {
            const auto id=order[i];const auto& node=tree.nodes[id];position[id]=i;parent[id]=node.parent.value_or(tree.nodes.size());
            if(node.leaf()) {low[id]=leaves++;high[id]=leaves;if(!labels.insert(node.label).second) duplicate_labels=true;}
            else {
                if(node.children.size()!=2&&!(id==tree.root&&node.children.size()==3)) unsupported("SPR requires binary non-root nodes");
                low[id]=low[node.children.front()];high[id]=high[node.children.back()];
                if(node.children.size()==2) {sibling[node.children[0]]=node.children[1];sibling[node.children[1]]=node.children[0];}
            }
        }
        for(auto it=order.rbegin();it!=order.rend();++it) for(auto c:tree.nodes[*it].children) depth[c]=depth[*it]+1;
        if(duplicate_labels) canonical_keys.insert(canonical_newick(tree,false));
        else seen.emplace(0,SprMove{tree.root,tree.root});
        if(!radius) targets=order;
    }
    bool inside(NodeId u,NodeId w) const {return low[u]<=low[w]&&high[w]<=high[u];}
    void rollback() {
        while(undo_size) {
            const auto& saved=undo[--undo_size];auto& node=candidate.nodes[saved.id];
            node.parent=saved.parent;node.length=saved.length;node.children.assign(saved.children.begin(),saved.children.begin()+static_cast<std::ptrdiff_t>(saved.size));
        }
    }
    void apply(SprMove next) {
        const auto u=next.pruned,w=next.target,p=parent[u],g=parent[p],v=sibling[u],q=w==v?g:parent[w];
        for(auto id:{g,v,p,u,w,q}) {
            bool saved=false;for(std::size_t i=0;i<undo_size;++i) if(undo[i].id==id) saved=true;
            if(saved) continue;
            const auto& node=candidate.nodes[id];auto& state=undo[undo_size++];state.id=id;state.parent=node.parent;state.length=node.length;state.size=node.children.size();std::copy(node.children.begin(),node.children.end(),state.children.begin());
        }
        edit(candidate,next);
    }
    void prepare(NodeId u) {
        target_index=0;prepared=true;if(!radius) return;
        targets.clear();pending.clear();const auto p=parent[u],stamp=index+1;
        marks[p]=stamp;pending.emplace_back(p,0);
        auto enqueue=[&](NodeId id,std::size_t d) {if(marks[id]!=stamp) {marks[id]=stamp;pending.emplace_back(id,d);}};
        for(std::size_t i=0;i<pending.size();++i) {
            const auto [id,d]=pending[i];
            if(id!=candidate.root&&id!=p&&!inside(u,id)) targets.push_back(id);
            if(d==radius) continue;
            for(auto c:candidate.nodes[id].children) enqueue(c,d+1);
            if(parent[id]!=candidate.nodes.size()) enqueue(parent[id],d+1);
        }
        std::sort(targets.begin(),targets.end(),[&](auto a,auto b) {return position[a]<position[b];});
    }
    // Relative to the fixed source tree, an SPR changes only p and the two
    // ancestor paths from the cut/graft parents to their LCA. Every changed
    // clade is C\U or C union U, each at most two DFS leaf intervals. Shared
    // ancestors cancel; no per-candidate tree traversal or leaf bitset is used.
    template<class Emit> void changes(SprMove next,Emit emit) const {
        const auto u=next.pruned,w=next.target,p=parent[u],g=parent[p],q=w==sibling[u]?g:parent[w];
        auto changed=[&](NodeId id,const Clade& value) {const Clade old{low[id],high[id],0,0};if(value!=old) emit(old,value);};
        changed(p,unite(low[u],high[u],low[w],high[w]));
        auto a=g,b=q;
        while(a!=b) {
            if(depth[a]>=depth[b]) {changed(a,subtract(low[a],high[a],low[u],high[u]));a=parent[a];}
            else {if(b!=p) changed(b,unite(low[b],high[b],low[u],high[u]));b=parent[b];}
        }
    }
    using Signature=std::vector<std::pair<Clade,int>>;
    Signature signature(SprMove next) const {
        Signature result;if(next.pruned==candidate.root) return result;
        changes(next,[&](const auto& before,const auto& after) {result.emplace_back(before,-1);result.emplace_back(after,1);});
        std::sort(result.begin(),result.end());
        std::size_t out=0;
        for(std::size_t i=0;i<result.size();) {
            const auto clade=result[i].first;int delta=0;
            do {delta+=result[i++].second;} while(i<result.size()&&result[i].first==clade);
            if(delta) result[out++]={clade,delta};
        }
        result.resize(out);return result;
    }
    bool fresh(SprMove next) {
        std::uint64_t hash=0;changes(next,[&](const auto& before,const auto& after) {hash^=hash_clade(before);hash^=hash_clade(after);});hash&=mask;
        const auto [first,last]=seen.equal_range(hash);
        if(first!=last) {const auto value=signature(next);for(auto it=first;it!=last;++it) if(signature(it->second)==value) return false;}
        seen.emplace(hash,next);return true;
    }
    bool next() {
        rollback();
        while(index<order.size()) {
            const auto u=order[index];
            if(u==candidate.root||parent[u]==candidate.root) {++index;continue;}
            if(!prepared) prepare(u);
            while(target_index<targets.size()) {
                const auto w=targets[target_index++];if(w==candidate.root||w==parent[u]||inside(u,w)) continue;
                const SprMove proposal{u,w};
                if(!duplicate_labels&&!fresh(proposal)) continue;
                apply(proposal);
                if(duplicate_labels&&!canonical_keys.insert(canonical_newick(candidate,false)).second) {rollback();continue;}
                move=proposal;timing_count(TimingCounter::spr_candidates);return true;
            }
            ++index;prepared=false;
        }
        return false;
    }
};
SprCandidates::SprCandidates(const Tree& tree,std::size_t radius,std::uint64_t mask) {TimingScope timing(TimingPhase::spr_generation);impl_=std::make_unique<Impl>(tree,radius,mask);}
SprCandidates::~SprCandidates()=default;
SprCandidates::SprCandidates(const SprCandidates& other):impl_(other.impl_?std::make_unique<Impl>(*other.impl_):nullptr) {}
SprCandidates& SprCandidates::operator=(const SprCandidates& other) {if(this!=&other) impl_=other.impl_?std::make_unique<Impl>(*other.impl_):nullptr;return *this;}
SprCandidates::SprCandidates(SprCandidates&&) noexcept=default;
SprCandidates& SprCandidates::operator=(SprCandidates&&) noexcept=default;
bool SprCandidates::next() {TimingScope timing(TimingPhase::spr_generation);return impl_&&impl_->next();}
const Tree& SprCandidates::tree() const {return impl_->candidate;}
SprMove SprCandidates::move() const {return impl_->move;}
}
