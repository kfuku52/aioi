#include "aioi/detail/clade_rec_bound.hpp"
#include "../numerics/ordered_avx.hpp"
#include "aioi/detail/root_eta_plan.hpp"
#include "aioi/detail/spr_dtl_neighborhood.hpp"
#include "aioi/detail/spr_equivalence.hpp"
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/detail/transfer_handoff.hpp"
#include <exception>
#include <new>
#include <atomic>
#include <chrono>
#include <condition_variable>
#include <future>
#include <mutex>
#include <thread>
#include "aioi/detail/verification_workers.hpp"
#include "aioi/reconciliation.hpp"
#include "aioi/detail/x1_profile.hpp"
#include "aioi/detail/x1_hierarchy.hpp"
#include "aioi/timing.hpp"
#include "aioi/likelihood.hpp"
#include "aioi/error.hpp"
#include "aioi/memory.hpp"
#include "aioi/search.hpp"
#include "aioi/tree_update.hpp"
#include "aioi/detail/positive_recipients.hpp"
#include "aioi/detail/paired_recipients.hpp"
#include "aioi/detail/recipient_ranges.hpp"
#include "aioi/detail/tree_transfer_solve.hpp"
#include "aioi/detail/dtl_graft.hpp"
#include "aioi/detail/dense_lu.hpp"
#include <algorithm>
#include <array>
#include <bit>
#include <cmath>
#include <functional>
#include <deque>
#include <list>
#include <tuple>
#include <unordered_map>
#include <limits>
#include <numeric>
#include <span>
#include <cfloat>
#include <cfenv>
#include <cstdlib>
#include <cstring>
#include <string_view>

#if defined(__linux__) && defined(__aarch64__) && defined(__GNUC__) && !defined(__clang__) && \
    __GNUC__ == 13 && FLT_EVAL_METHOD == 0 && FLT_RADIX == 2 && LDBL_MANT_DIG == 113 && DBL_MANT_DIG == 53 && \
    __BYTE_ORDER__ == __ORDER_LITTLE_ENDIAN__ && defined(NDEBUG) && defined(__OPTIMIZE__) && !defined(__FAST_MATH__)
#define AIOI_ARM_OUTSIDE_SOURCE 1
#endif

namespace aioi {
namespace {
constexpr double negative_infinity=-std::numeric_limits<double>::infinity();
using Lu=detail::DenseLu;
#if AIOI_ARM_OUTSIDE_SOURCE
using OutsideWide=std::array<double,2>;
OutsideWide outside_normalize(double high,double low) {
    const double sum=high+low;
    return {sum,low+(high-sum)};
}
OutsideWide outside_sum(OutsideWide u,OutsideWide v) {
    const double high=u[0]+v[0];
    const double part=high-u[0];
    const double error=(u[0]-(high-part))+(v[0]-part);
    return outside_normalize(high,error+(u[1]+v[1]));
}
OutsideWide outside_weight(double a,double b,double c,double count) {
    const double ab=a*b;
    const double ab_error=std::fma(a,b,-ab);
    const double numerator=ab*c;
    const auto precise=outside_normalize(numerator,std::fma(ab,c,-numerator)+ab_error*c);
    const double quotient=precise[0]/count;
    const double remaining=std::fma(-quotient,count,precise[0])+precise[1];
    return outside_normalize(quotient,remaining/count);
}
bool normal_outside_fp() {
    std::uint64_t control=0;
    __asm__ volatile("mrs %0, fpcr" : "=r"(control));
    constexpr std::uint64_t special=(3ULL<<22)|(1ULL<<24)|(0x1fULL<<8)|(1ULL<<15)|3ULL;
    return (control&special)==0;
}
bool certified_outside_recipients(std::vector<double>& rhs,const std::vector<double>& parent,
        const std::vector<double>& transfer,const std::vector<double>& sibling,
        const std::vector<std::size_t>& counts,const std::vector<detail::RecipientFork>& forks,NodeId root) {
    const auto size=rhs.size();
    std::vector<OutsideWide> sums(size);
    // With these exponents, all nonzero products and their compensation
    // terms are within the binary64 normal range for the supported trees.
    const auto bounded=[](double value) {
        return value==0. ? !std::signbit(value) : value>=0x1p-200 && value<=0x1p200;
    };
    for(std::size_t i=0;i<size;++i) if(counts[i]) {
        if(!bounded(parent[i]) || !bounded(transfer[i]) || !bounded(sibling[i])) return false;
        sums[i]=outside_weight(parent[i],transfer[i],sibling[i],static_cast<double>(counts[i]));
    }
    for(const auto& f:forks)
        sums[f.id]=outside_sum(sums[f.id],outside_sum(sums[f.left],sums[f.right]));
    sums[root]={};
    for(auto it=forks.rbegin();it!=forks.rend();++it) {
        const auto incoming=sums[it->id];
        const auto left=outside_sum(incoming,sums[it->right]);
        sums[it->right]=outside_sum(incoming,sums[it->left]);
        sums[it->left]=left;
    }
    // The two passes sum disjoint nonnegative terms. Charge the product,
    // division and all visited forks in both the two-word and binary128
    // replays before testing the final binary64 rounding interval.
    const auto relative=0x1p-88*(16.*static_cast<double>(size)+64.);
    for(std::size_t i=0;i<size;++i) {
        const auto [high,low]=sums[i];
        if(high==0.) {rhs[i]=0.;continue;}
        if(!(high>=0x1p-620 && high<=0x1p620) || !std::isfinite(low)) return false;
        const auto bits=std::bit_cast<std::uint64_t>(high);
        const auto exponent=bits>>52;
        const auto up=std::bit_cast<double>((exponent-53)<<52);
        const auto down=(bits&0x000fffffffffffffULL)==0?.5*up:up;
        const auto error=high*relative;
        if(!(up-low>error && down+low>error)) return false;
        rhs[i]=high;
    }
    return true;
}
#endif
std::vector<double> identity_minus(std::vector<double> matrix,std::size_t n) {
    for(double& x:matrix) x=-x;for(std::size_t i=0;i<n;++i) matrix[i*n+i]+=1;return matrix;
}
void normalize(Inside& inside) {
    // Independent maxima shorten the dependency chain on wide rows.
    // Test the original values before clipping negative roundoff.
    std::array<double,4> peaks{};
    const auto n=inside.values.size();
    std::size_t i=0;
    bool negative=false;
    for(;n-i>=peaks.size();i+=peaks.size()) {
        for(std::size_t k=0;k<peaks.size();++k) {
            auto& x=inside.values[i+k];
            negative|=x < -1e-11;
            x=std::max(0.,x);
            peaks[k]=std::max(peaks[k],x);
        }
    }
    double maximum=*std::max_element(peaks.begin(),peaks.end());
    for(;i<n;++i) {
        auto& x=inside.values[i];
        negative|=x < -1e-11;
        x=std::max(0.,x);
        maximum=std::max(maximum,x);
    }
    if(negative) throw Error(ExitCode::numerical,"Negative reconciliation inside value");
    if(maximum==0) {inside.log_scale=negative_infinity;return;}
    for(double& x:inside.values) x/=maximum;inside.log_scale+=std::log(maximum);
}
Inside add_terms(const std::vector<std::pair<double,Inside>>& terms) {
    Inside sum=terms.front().second;sum.values.assign(sum.values.size(),0);sum.log_scale=negative_infinity;
    for(const auto& [weight,term]:terms) if(weight>0) sum.log_scale=std::max(sum.log_scale,std::log(weight)+term.log_scale);
    if(sum.log_scale==negative_infinity) return sum;
    for(const auto& [weight,term]:terms) if(weight>0&&term.log_scale!=negative_infinity) {
        const double scale=std::exp(std::log(weight)+term.log_scale-sum.log_scale);
        for(std::size_t i=0;i<sum.values.size();++i) sum.values[i]+=scale*term.values[i];
    }
    normalize(sum);return sum;
}
Inside add_term_views(std::span<const std::pair<double,const Inside*>> terms) {
    // Identical normalization and accumulation order; borrow immutable terms
    // whose owners remain alive even when the bounded caches are cleared.
    Inside sum;sum.counts=terms.front().second->counts;
    sum.values.assign(terms.front().second->values.size(),0);sum.log_scale=negative_infinity;
    for(const auto& [weight,term]:terms) if(weight>0) sum.log_scale=std::max(sum.log_scale,std::log(weight)+term->log_scale);
    if(sum.log_scale==negative_infinity) return sum;
    for(const auto& [weight,term]:terms) if(weight>0&&term->log_scale!=negative_infinity) {
        const double scale=std::exp(std::log(weight)+term->log_scale-sum.log_scale);
        for(std::size_t i=0;i<sum.values.size();++i) sum.values[i]+=scale*term->values[i];
    }
    normalize(sum);return sum;
}
}
Inside detail::x1_sum(const std::vector<std::pair<double,Inside>>& terms) {
    return add_terms(terms);
}

struct UndatedDtl::Impl {
    struct Context {
        Tree species;std::map<std::string,std::string> mapping;
        std::map<std::string,std::size_t> leaf_index;
        std::vector<double> rho,q,log_factorial;detail::RecipientRanges recipients;
        std::vector<std::vector<NodeId>> small_recipients;
        template<class Function> void for_recipients(std::size_t donor,Function&& function) const {
            if(!small_recipients.empty()) {for(auto target:small_recipients[donor]) function(target);}
            else {for(auto target:recipients[donor]) function(target);}
        }
        std::vector<NodeId> order;
        // Immutable layout shared by rate generations. Internal forks retain
        // postorder and the original child order; no floating-point operands
        // are reordered. Native inference accepts binary species trees.
        using Fork=detail::RecipientFork;
        std::vector<Fork> forks;
        std::vector<NodeId> left_child,right_child,leaf_nodes;
        std::vector<std::size_t> depth, subtree_begin, subtree_end;
        std::vector<std::size_t> recipient_count;
        std::vector<double> branch_weights;
        bool complete_detection=true,unique_postorder=true;
        NodeId lca(NodeId a,NodeId b) const {
            while(depth[a]>depth[b]) a=*species.nodes[a].parent;
            while(depth[b]>depth[a]) b=*species.nodes[b].parent;
            while(a!=b) {
                a=*species.nodes[a].parent;
                b=*species.nodes[b].parent;
            }
            return a;
        }
        Context(const Tree& s,const QualityResult& quality,const std::map<std::string,std::string>& m,const std::string& origin,std::vector<double> weights={}):
            species(s),mapping(m),rho(s.nodes.size(),0),q(s.nodes.size(),origin=="uniform"?1.0/static_cast<double>(s.nodes.size()):0),recipients(s),order(postorder(s)) {
            branch_weights=std::move(weights);
            if(branch_weights.empty()) branch_weights.assign(s.nodes.size(),1);
            if(branch_weights.size()!=s.nodes.size()) invalid("Branch weight count differs from species tree");
            for(double w:branch_weights) if(!(w>=0&&std::isfinite(w))) invalid("Undated branch weights must be finite and nonnegative");
            TimingScope timing(TimingPhase::dtl_context);
            left_child.assign(s.nodes.size(),s.nodes.size());right_child=left_child;
            // Public Tree objects can have repeated or unreachable nodes. Use
            // the as-yet unfilled counts to check for a permutation once.
            recipient_count.resize(s.nodes.size());
            unique_postorder=order.size()==s.nodes.size();
            for(auto id:order) {
                if(++recipient_count[id]!=1) unique_postorder=false;
                if(s.nodes[id].leaf()) continue;
                if(s.nodes[id].children.size()!=2) unsupported("Undated DTL requires binary species tree");
                left_child[id]=s.nodes[id].children[0];right_child[id]=s.nodes[id].children[1];
                forks.push_back({id,left_child[id],right_child[id]});
            }
            if(s.nodes.size()>=511) {
                depth.resize(s.nodes.size());
                subtree_begin.resize(s.nodes.size());
                subtree_end.resize(s.nodes.size());
                for(std::size_t i=0;i<order.size();++i) {
                    const auto id=order[i];
                    subtree_end[id]=i;
                    subtree_begin[id]=left_child[id]==s.nodes.size() ? i :
                        std::min(subtree_begin[left_child[id]],subtree_begin[right_child[id]]);
                }
                for(auto it=order.rbegin();it!=order.rend();++it)
                    if(*it!=s.root) depth[*it]=depth[*s.nodes[*it].parent]+1;
            }
            if(origin=="crown") q[s.root]=1;else if(origin!="uniform") unsupported("Undefined origin prior");
            log_factorial.resize(m.size()+1);
            for(std::size_t i=0;i<log_factorial.size();++i) log_factorial[i]=std::lgamma(static_cast<double>(i)+1);
            // Recipient membership is an immutable ordered view. Its interval
            // metadata is shared by rate trials, without quadratic row lists.
            // Below512 nodes, retain bounded direct rows to avoid repeated
            // membership tests in small explicit-reference/fallback solves.
            // Large contexts always use linear storage. Both enumerate the
            // exact same ascending NodeIds, with unchanged addition order.
            if(s.nodes.size()<512) {
                small_recipients.resize(s.nodes.size());
                for(NodeId i=0;i<s.nodes.size();++i) {
                    auto& row=small_recipients[i];row.reserve(recipients[i].size());
                    for(auto j:recipients[i]) row.push_back(j);
                }
            }
            for(std::size_t i=0;i<s.nodes.size();++i) {
                if(s.nodes[i].leaf()) {
                    leaf_index[s.nodes[i].label]=leaf_index.size();
                    if(!depth.empty()) leaf_nodes.push_back(i);
                    rho[i]=quality.species.at(s.nodes[i].label).detection;
                    if(rho[i]!=1.0) complete_detection=false;
                }
                recipient_count[i]=recipients[i].size();
            }
        }
    };
    DtlParameters parameters;
    std::shared_ptr<const Context> context;
    const Tree& species;const std::map<std::string,std::string>& mapping;
    const std::map<std::string,std::size_t>& leaf_index;
    const std::vector<double>& rho;const std::vector<double>& q;
    const detail::RecipientRanges& recipients;
    std::vector<double> ps,pd,pt,pl,e,e_ext;
    mutable std::unique_ptr<Lu> solver;mutable std::vector<double> dense_system;std::vector<double> certificate;double hidden_bound=1;double z=1,residual=0,finite_bound=0;bool ascertainment;
    std::unique_ptr<detail::TreeTransferSolve> tree_solver;
    OptimizedSolve optimized_solve;
    std::size_t n;bool optimized,triangular;
    const std::vector<NodeId>& order;
    std::vector<double> diagonal,left,right;
    // Unique tokens distinguish channel-applied F from raw B, even if the
    // associated values or observed clades happen to be equal. No X is applied
    // by a raw-cache lookup. Tokens never restart after eviction.
    struct CachedInside {
        Inside inside;
        std::uint64_t token=0;
        // In the compact ancestor cache, values are indexed by depth
        // along the path from the species root to this node. In a dense
        // observed-tip row it can hold the mapped species index plus one.
        NodeId support=0;
    };
    mutable std::map<std::string,CachedInside> cache;
    mutable std::map<std::pair<std::uint64_t,std::uint64_t>,CachedInside> raw_cache;
    using Value=std::shared_ptr<const CachedInside>;
    mutable std::weak_ptr<const detail::CandidateEpoch> prepared_owner;
    mutable std::uint64_t prepared_revision=0;
    // The producer reuses its undo array on advance. Own just the IDs for
    // prepared_revision, never a view or a span into the producer.
    struct SprGap {
        static constexpr std::size_t max_edits=6;
        std::array<NodeId,max_edits> previous{};
        std::size_t count=0;
        std::vector<NodeId> frontier,pending;
        std::vector<std::uint64_t> marks;
        std::uint64_t generation=0;
    };
    mutable std::optional<SprGap> spr_gap;
    bool lossless_spr=false;
    mutable std::weak_ptr<const detail::CandidateEpoch> quick_spr_owner;
    mutable std::uint64_t quick_spr_revision=0;
    mutable std::vector<NodeId> quick_spr_states;
    mutable double quick_spr_eta=0.;

    bool incompatible_without_loss(const Tree& tree,const std::weak_ptr<const detail::CandidateEpoch>& owner,
                                   std::uint64_t revision,std::span<const NodeId> changed,double eta) const {
        // With complete detection, no transfer and no loss, every nonzero
        // term must be at the LCA of all mapped descendants. A rotation
        // changes the grouping but cannot change that LCA. One successful
        // term suffices to keep the move for the full numerical calculation.
        const auto meet=[&](NodeId a,NodeId b) -> NodeId {
            if(a==n || b==n) return n;
            if(a==b) return pd[a]>0. ? a : n;
            const auto parent=species.nodes[a].parent;
            return parent && parent==species.nodes[b].parent ? *parent : n;
        };
        const auto set=[&](NodeId id) {
            const auto& children=tree.nodes[id].children;
            if(children.empty()) {
                const auto mapped=leaf_index.at(mapping.at(tree.nodes[id].label));
                quick_spr_states[id]=context->leaf_nodes[mapped];
                return;
            }
            const auto a=quick_spr_states[children[0]],b=quick_spr_states[children[1]];
            const bool direct=eta<1. || (tree.nodes[children[0]].leaf() && tree.nodes[children[1]].leaf());
            auto target=direct ? meet(a,b) : n;
            if(eta>0. && target==n) {
                // Rotating through a child bypasses that child's own entry.
                // Even a zero child may have two usable grandchildren.
                for(unsigned side=0;side<2 && target==n;++side) {
                    const auto other=side ? a : b;
                    const auto& pair=tree.nodes[children[side]].children;
                    if(other==n || pair.empty()) continue;
                    const auto l=quick_spr_states[pair[0]],r=quick_spr_states[pair[1]];
                    target=meet(meet(l,other),r);
                    if(target==n) target=meet(meet(r,other),l);
                }
            }
            quick_spr_states[id]=target;
        };
        const bool same_producer=!quick_spr_owner.owner_before(owner) && !owner.owner_before(quick_spr_owner);
        const bool consecutive=same_producer && eta==quick_spr_eta && (revision==quick_spr_revision || revision==quick_spr_revision+1);
        if(!consecutive) {
            quick_spr_owner.reset();
            quick_spr_states.resize(tree.nodes.size());
            for(auto id:postorder(tree)) set(id);
            quick_spr_owner=owner;
        } else if(revision!=quick_spr_revision) {
            // The same SPR producer only edits edges. Its tips retain
            // their labels and their complete-detection species states.
            for(auto id:changed) if(!tree.nodes[id].leaf()) set(id);
        }
        quick_spr_revision=revision;
        quick_spr_eta=eta;
        const auto root=quick_spr_states[tree.root];
        return root==n || q[root]==0.;
    }
    mutable std::vector<Value> evaluation_values;
    mutable std::vector<NodeId> evaluation_touched;
    struct Shape {
        std::uint64_t token;std::size_t text_bytes;
        std::shared_ptr<const Shape> left,right;
        NodeId species_lca;
    };
    // Height is needed only after a large proposal has evicted its complete
    // inside cache. Stop at eight and leave ordinary clade records untouched.
    static unsigned bounded_height(const Shape& shape,unsigned limit) noexcept {
        if(!shape.left || limit==0) return 0;
        const auto left=1+bounded_height(*shape.left,limit-1);
        if(left==limit) return limit;
        return std::max(left,1+bounded_height(*shape.right,limit-1));
    }
    using ShapePtr=std::shared_ptr<const Shape>;
    ShapePtr make_shape(const ShapePtr& a,const ShapePtr& b) const {
        if(next_shape==std::numeric_limits<std::uint64_t>::max())
            throw Error(ExitCode::numerical,"Inside shape token space exhausted");
        const auto lca=triangular && !context->depth.empty() ?
            context->lca(a->species_lca,b->species_lca) : n;
        return std::make_shared<Shape>(Shape{next_shape++,a->text_bytes+b->text_bytes+3,a,b,lca});
    }
    struct TokenHash {
        using Key=std::pair<std::uint64_t,std::uint64_t>;
        std::size_t operator()(const Key& key) const noexcept {
            const auto a=key.first*0x9e3779b97f4a7c15ULL;
            const auto b=key.second*0xbf58476d1ce4e5b9ULL;
            return static_cast<std::size_t>(std::rotl(a,23)^b);
        }
    };
    using Pair=TokenHash::Key;
    // This worker lives only for the shortlist of one fixed rate generation.
    std::unique_ptr<RootWindow> proposal_window;
    struct Age {Pair key;std::size_t bytes;bool raw;};
    using Position=std::list<Age>::iterator;
    struct CompactEntry {ShapePtr shape;Value value;Position position;};
    struct RawEntry {std::shared_ptr<CachedInside> value;Position position;};
    mutable std::unordered_map<Pair,CompactEntry,TokenHash> compact_cache;
    mutable std::unordered_map<Pair,RawEntry,TokenHash> compact_raw;
    mutable std::list<Age> cache_lru;
    bool small_profile_worker=false;
    mutable bool use_lru=false;
    mutable bool compact_ancestors=false;
    mutable bool retain_large_clades=false;
#if AIOI_ARM_OUTSIDE_SOURCE
    bool large_positive_nni_worker=false;
#endif
    mutable std::vector<Inside> leaf_observations;
    void discard_leaf_observations_if_limited() const noexcept {
        if(!leaf_observations.empty() && MemoryBudget::current())
            std::vector<Inside>().swap(leaf_observations);
    }
    void touch_cache(Position position) const {
        if(use_lru) cache_lru.splice(cache_lru.end(),cache_lru,position);
    }
    void remember_cache(bool raw,const Pair& key,std::size_t bytes,Position& position) const {
        if(!use_lru) return;
        try {
            position=cache_lru.insert(cache_lru.end(),Age{key,bytes,raw});
        } catch(...) {
            if(raw) compact_raw.erase(key);else compact_cache.erase(key);
            cache_stats.bytes-=bytes;
            throw;
        }
    }
    // Weak interning does not retain dead candidate trees. Parent shapes own
    // child shapes, so a live cached clade cannot lose its structural identity.
    mutable std::unordered_map<std::pair<std::uint64_t,std::uint64_t>,std::weak_ptr<const Shape>,TokenHash> shapes;
    std::vector<ShapePtr> leaf_shapes;
    mutable std::uint64_t next_shape=1;
    struct Dependency {
        // Internal nodes use left; tips borrow an immutable Context map key.
        // The union keeps the existing metadata size and accounting intact.
        union {NodeId left=0;const std::string* label;};
        NodeId right=0;std::size_t species=0;bool leaf=false;
    };
    mutable std::vector<Dependency> dependencies;
    mutable std::vector<ShapePtr> plan;
    mutable std::vector<NodeId> plan_order;
    mutable NodeId plan_root=0;
    bool reuse_inside;
    mutable std::uint64_t next_token=1;
    mutable ReconciliationCacheStatistics cache_stats;
    using DirectionKey=std::tuple<std::uint64_t,NodeId,NodeId>;
    struct DirectionEntry {ShapePtr shape;Value value;std::size_t bytes;};
    mutable std::map<DirectionKey,DirectionEntry> directions;
    mutable std::deque<DirectionKey> direction_fifo;
    mutable std::vector<std::vector<NodeId>> root_layout;
    mutable std::vector<std::size_t> root_species;
    mutable std::size_t direction_bytes=0;
    mutable bool root_reuse=false;
    mutable bool active_root_eta_profile=false;
    void clear_root_means() const noexcept {
        if(!root_means_active) return;
        std::vector<MeanSlot>().swap(recent_means);
        root_means_active=false;
    }
    struct RootMeansScope {
        explicit RootMeansScope(const Impl& model) noexcept:owner(model),active(model.fixed_root_eta!=0),
            exceptions(active?std::uncaught_exceptions():0) {
            if(active && MemoryBudget::current()) owner.clear_root_means();
        }
        ~RootMeansScope() {
            if(active && std::uncaught_exceptions()>exceptions) owner.clear_root_means();
        }
        const Impl& owner;
        const bool active;
        const int exceptions;
    };
    void clear_directions() const {
        directions.clear();direction_fifo.clear();direction_bytes=0;
        clear_root_means();fixed_root_eta=0;
        active_root_eta_profile=false;
    }
    bool root_graph(const Tree& tree,std::vector<std::vector<NodeId>>& graph,std::vector<std::size_t>& tips) const {
        graph.assign(tree.nodes.size(),{});tips.assign(tree.nodes.size(),leaf_index.size());
        for(auto id:postorder(tree)) {
            const auto& node=tree.nodes[id];if(node.leaf()) tips[id]=leaf_index.at(mapping.at(node.label));
            for(auto c:node.children) {graph[id].push_back(c);graph[c].push_back(id);}
        }
        const auto& children=tree.nodes[tree.root].children;
        if(children.size()!=2) return false;
        const auto a=children[0],b=children[1];
        for(auto id:{a,b}) {auto& edges=graph[id];edges.erase(std::find(edges.begin(),edges.end(),tree.root));}
        graph[tree.root].clear();graph[a].push_back(b);graph[b].push_back(a);
        for(auto& edges:graph) std::sort(edges.begin(),edges.end());
        return true;
    }
    bool same_root_graph(const Tree& tree) const {
        // Compare the same suppressed-root adjacency directly. Each node has
        // at most three neighbors; no temporary graph or repeated mapping
        // lookup is needed after prepare_inside validated the tip identities.
        if(tree.nodes.size()!=root_layout.size()||root_species.size()!=tree.nodes.size()||
            tree.root>=tree.nodes.size()||!root_layout[tree.root].empty()) return false;
        const auto& children=tree.nodes[tree.root].children;
        if(children.size()!=2||root_species[tree.root]!=leaf_index.size()) return false;
        const auto a=children[0],b=children[1];
        for(NodeId id=0;id<tree.nodes.size();++id) {
            if(id==tree.root) continue;
            const auto& node=tree.nodes[id];
            if(node.children.size()>2||!node.parent) return false;
            const auto species=node.leaf()?dependencies[id].species:leaf_index.size();
            if(species!=root_species[id]) return false;
            std::array<NodeId,3> adjacent{};std::size_t count=0;
            for(auto child:node.children) adjacent[count++]=child;
            auto parent=*node.parent;
            if(parent==tree.root) {
                if(id==a) parent=b;else if(id==b) parent=a;else return false;
            }
            adjacent[count++]=parent;std::sort(adjacent.begin(),adjacent.begin()+count);
            if(root_layout[id].size()!=count||!std::equal(adjacent.begin(),adjacent.begin()+count,root_layout[id].begin())) return false;
        }
        return true;
    }
    void store_direction(const DirectionKey& key,const ShapePtr& shape,const Value& value,RootCacheLimits limits) const {
        const auto bytes=inside_bytes(value->inside)+sizeof(DirectionEntry)+sizeof(DirectionKey)+128;
        if(!limits.entries||bytes>limits.bytes) return;
        while(!directions.empty()&&(direction_bytes>limits.bytes||bytes>limits.bytes-direction_bytes||directions.size()>=limits.entries)) {
            auto it=directions.find(direction_fifo.front());direction_fifo.pop_front();direction_bytes-=it->second.bytes;directions.erase(it);
            ++cache_stats.directional_evictions;timing_count(TimingCounter::dtl_directional_evictions);
        }
        // Both indices must own the direction before charging its bytes.
        direction_fifo.push_back(key);
        try {
            directions.emplace(key,DirectionEntry{shape,value,bytes});
        } catch(...) {
            direction_fifo.pop_back();
            throw;
        }
        direction_bytes+=bytes;
        ++cache_stats.directional_stores;cache_stats.directional_peak_bytes=std::max(cache_stats.directional_peak_bytes,direction_bytes);
    }
    template<bool UseProjections,bool Planned=false>
    static void join_into(const Impl&,Inside&,const Inside&,const Inside&,bool,CopyCountStorage,
                          std::uint64_t,std::uint64_t,RecipientProjection,RecipientProjection,double factor=0.);

    // Only the next eviction qualifies. Each worker owns its cache exclusively,
    // so a second owner here means a live operand or term, never scratch.
    Value recycle_raw(const Pair& key,const Inside& u,const Inside& v,InsideCacheLimits limits) const {
        if(cache_lru.empty() || cache_lru.size()!=limits.entries ||
           !cache_lru.front().raw || cache_stats.bytes>limits.bytes) return {};
        const auto age=cache_lru.begin();
        const auto victim=compact_raw.find(age->key);
        if(victim==compact_raw.end() || victim->second.value.use_count()!=1) return {};
        // Dense counts retain their capacity, so the row's byte charge is unchanged.
        const auto& old=victim->second.value->inside;
        if(old.values.size()!=n || old.counts.size()!=u.counts.size()) return {};

        auto node=compact_raw.extract(victim);
        ++cache_stats.lru_evictions;
        try {
            auto& row=*node.mapped().value;
            join_into<false>(*this,row.inside,u,v,false,CopyCountStorage::dense,key.first,key.second,{},{});
            row.token=next_token++;
            row.support=0;
            node.key()=key;
            auto inserted=compact_raw.insert(std::move(node));
            if(!inserted.inserted) throw std::logic_error("Duplicate raw join key");
            age->key=key;
            touch_cache(age);
            return inserted.position->second.value;
        } catch(...) {
            // The extracted row may be partially overwritten. Finish its eviction.
            cache_stats.bytes-=age->bytes;
            cache_lru.erase(age);
            throw;
        }
    }
    void reserve_cache(std::size_t bytes,InsideCacheLimits limits) const {
        const auto byte_limit=limits.bytes,entry_limit=limits.entries;
        if(use_lru) {
            while(!cache_lru.empty()&&(compact_cache.size()+compact_raw.size()>=entry_limit||cache_stats.bytes>byte_limit||bytes>byte_limit-cache_stats.bytes)) {
                const auto& age=cache_lru.front();
                if(age.raw) compact_raw.erase(age.key);else compact_cache.erase(age.key);
                cache_stats.bytes-=age.bytes;cache_lru.pop_front();
                ++cache_stats.lru_evictions;
            }
            return;
        }
        if(cache.size()+raw_cache.size()+compact_cache.size()+compact_raw.size()>=entry_limit||cache_stats.bytes>byte_limit||bytes>byte_limit-cache_stats.bytes) {
            cache.clear();raw_cache.clear();compact_cache.clear();compact_raw.clear();cache_stats.bytes=0;++cache_stats.clears;timing_count(TimingCounter::dtl_cache_clears);
        }
    }
    void constrain_cache(InsideCacheLimits limits) const {
        if(cache_stats.bytes>limits.bytes||cache.size()+raw_cache.size()+compact_cache.size()+compact_raw.size()>limits.entries)
            reserve_cache(0,limits);
    }
    static bool expanded_inside_budget() {
        const auto limits=InsideCacheBudget::current();
        const auto defaults=InsideCacheLimits{};
        return limits.bytes>defaults.bytes||limits.entries>defaults.entries;
    }
    bool update_inside_plan(const Tree& tree,std::span<const NodeId> order_now,bool certified=false) const {
        if((!certified&&!expanded_inside_budget())||plan.size()!=tree.nodes.size()||
            dependencies.size()!=plan.size()||plan_order.size()!=plan.size()||(!certified&&order_now.size()!=plan.size())||
            plan_root>=plan.size()||tree.nodes[tree.root].parent||
            (!certified&&std::any_of(plan.begin(),plan.end(),[](const auto& p){return !p;}))) return false;
        // Keep permissive handling of malformed public Tree objects on the
        // original path. Native candidates have reciprocal binary edges.
        for(auto id:order_now) {
            const auto& c=tree.nodes[id].children;
            if(!c.empty()&&(c.size()!=2||c[0]==c[1]||tree.nodes[c[0]].parent!=id||tree.nodes[c[1]].parent!=id)) return false;
        }
        struct Change {NodeId id;ShapePtr shape;Dependency dependency;};
        std::vector<Change> changes;
        // The old root transitively owns every old shape. Together with the
        // updated nodes this keeps exactly the old/new interning lifetimes of
        // the two-vector build, without copying all shared_ptrs. Roll back on
        // input/allocation failures before exposing a partially updated plan.
        auto previous_root=plan[plan_root];
        try {
            for(auto id:order_now) {
                const auto& node=tree.nodes[id];Dependency d;d.leaf=node.leaf();
                ShapePtr created;const ShapePtr* replacement=nullptr;
                if(d.leaf) {
                    if(dependencies[id].leaf&&*dependencies[id].label==node.label) {
                        d.species=dependencies[id].species;d.label=dependencies[id].label;
                    } else {
                        const auto found=mapping.find(node.label);
                        d.species=leaf_index.at(mapping.at(node.label));d.label=&found->first;
                    }
                    replacement=&leaf_shapes[d.species];
                } else {
                    d.left=node.children[0];d.right=node.children[1];
                    const auto* a=&plan[d.left];const auto* b=&plan[d.right];
                    if((*a)->token>(*b)->token) std::swap(a,b);
                    if(plan[id]->left==*a&&plan[id]->right==*b) replacement=&plan[id];
                    else {
                        const auto key=std::make_pair((*a)->token,(*b)->token);auto& weak=shapes[key];created=weak.lock();
                        if(!created) {created=make_shape(*a,*b);weak=created;}
                        replacement=&created;
                    }
                }
                const auto& old=dependencies[id];
                const bool same_dependency=d.leaf==old.leaf&&d.right==old.right&&d.species==old.species&&
                    (d.leaf?d.label==old.label:d.left==old.left);
                if(plan[id]!=*replacement||!same_dependency) {
                    changes.push_back({id,plan[id],old});
                    if(plan[id]!=*replacement) plan[id]=*replacement;
                    dependencies[id]=d;
                }
            }
        } catch(...) {
            for(auto it=changes.rbegin();it!=changes.rend();++it) {plan[it->id]=std::move(it->shape);dependencies[it->id]=it->dependency;}
            throw;
        }
        return true;
    }
    static std::size_t inside_bytes(const Inside& value) {
        return sizeof(CachedInside)+value.values.size()*sizeof(double)+value.counts.capacity()*sizeof(unsigned)+64;
    }
    void finish_inside_build() const {
        ++cache_stats.topology_builds;timing_count(TimingCounter::dtl_inside_plan_builds);
        // Compact rows retain more live clades for the same byte limit.
        // Batch removal of expired weak entries as in the expanded cache.
        const bool periodic=expanded_inside_budget()||(compact_ancestors&&!MemoryBudget::current());
        const bool collect=!periodic||cache_stats.topology_builds%64==0;
        if(shapes.size()>8192&&collect) for(auto it=shapes.begin();it!=shapes.end();) {if(it->second.expired()) it=shapes.erase(it);else ++it;}
    }
    bool prepare_frontier(const Tree& tree,std::span<const NodeId> changed,
                          std::span<const NodeId> spr_edits={}) const {
        TimingScope timing(TimingPhase::dtl_inside_prepare);
        if(plan.size()!=tree.nodes.size()||dependencies.size()!=plan.size()||plan_root!=tree.root) return false;
        if(!spr_edits.empty()) {
            if(plan_order.size()!=plan.size() || tree.nodes[tree.root].parent) return false;
            // Both SPRs were applied to the same immutable source. Outside
            // their two undo sets all child lists and tip identities agree.
            // Follow current ancestors in full postorder so the existing
            // transaction interns and releases shapes in the usual order.
            auto& gap=*spr_gap;
            std::array<NodeId,2*SprGap::max_edits> edits;
            const auto next=std::copy_n(gap.previous.begin(),gap.count,edits.begin());
            std::copy(spr_edits.begin(),spr_edits.end(),next);
            const auto seeds=std::span(edits).first(gap.count+spr_edits.size());
            try {
                detail::candidate_postorder(tree,seeds,gap.frontier,gap.pending,gap.marks,gap.generation);
            } catch(const std::bad_alloc&) {
                return false; // No dependency or shape has been touched.
            }
            // A malformed source can have parent links that skip ancestors.
            // Every seed was marked with a nonzero generation. Clear only
            // those actually reached through the root's child lists.
            for(auto id:gap.frontier) gap.marks[id]=0;
            for(auto id:seeds) if(id>=gap.marks.size() || gap.marks[id]) return false;
            changed=gap.frontier;
        }
        bool same=true;
        for(auto id:changed) {
            const auto& node=tree.nodes[id];const auto& old=dependencies[id];
            if(node.leaf()!=old.leaf||(!node.leaf()&&(node.children.size()!=2||node.children[0]!=old.left||node.children[1]!=old.right))) {same=false;break;}
        }
        if(same) {++cache_stats.topology_reuses;timing_count(TimingCounter::dtl_inside_plan_reuses);return true;}
        if(!update_inside_plan(tree,changed,true)) return false;
        // Only the large lazy evaluator uses frontiers. Its traversal starts
        // at the root and requests descendants on demand, not plan_order.
        finish_inside_build();return true;
    }
    void prepare_inside(const Tree& tree) const {
        TimingScope timing(TimingPhase::dtl_inside_prepare);
        bool same=plan.size()==tree.nodes.size()&&plan_root==tree.root;
        if(same) for(std::size_t id=0;id<tree.nodes.size();++id) {
            const auto& node=tree.nodes[id];auto& d=dependencies[id];
            if(node.leaf()!=d.leaf) {same=false;break;}
            if(node.leaf()) {
                if(*d.label!=node.label) {
                    const auto found=mapping.find(node.label);
                    const auto species=leaf_index.at(mapping.at(node.label));
                    if(species!=d.species) {same=false;break;}
                    d.label=&found->first;
                }
            }
            else if(node.children.size()!=2||node.children[0]!=d.left||node.children[1]!=d.right) {same=false;break;}
        }
        if(same) {++cache_stats.topology_reuses;timing_count(TimingCounter::dtl_inside_plan_reuses);return;}
        auto order_now=postorder(tree);
        if(!update_inside_plan(tree,order_now)) {
            std::vector<ShapePtr> next_plan(tree.nodes.size());std::vector<Dependency> next_dependencies(tree.nodes.size());
            for(auto id:order_now) {
                const auto& node=tree.nodes[id];auto& d=next_dependencies[id];d.leaf=node.leaf();
                if(node.leaf()) {
                    if(id<dependencies.size()&&dependencies[id].leaf&&*dependencies[id].label==node.label) {
                        d.species=dependencies[id].species;d.label=dependencies[id].label;
                    } else {
                        const auto found=mapping.find(node.label);
                        d.species=leaf_index.at(mapping.at(node.label));d.label=&found->first;
                    }
                    next_plan[id]=leaf_shapes[d.species];continue;
                }
                if(node.children.size()!=2) unsupported("Undated DTLX requires binary gene tree");
                d.left=node.children[0];d.right=node.children[1];
                auto a=next_plan[d.left],b=next_plan[d.right];
                // Identity is unordered like the legacy canonical string key;
                // numerical joins still use the original ordered children.
                if(a->token>b->token) std::swap(a,b);
                // The old plan keeps this exact interned shape alive. Avoid a
                // map search when both ordered-by-token children are unchanged;
                // token creation order and weak interning lifetimes stay intact.
                if(id<plan.size()&&plan[id]&&plan[id]->left==a&&plan[id]->right==b) {next_plan[id]=plan[id];continue;}
                const auto key=std::make_pair(a->token,b->token);auto& weak=shapes[key];auto shape=weak.lock();
                if(!shape) {shape=make_shape(a,b);weak=shape;}
                next_plan[id]=std::move(shape);
            }
            dependencies=std::move(next_dependencies);plan=std::move(next_plan);
        }
        plan_order=std::move(order_now);plan_root=tree.root;
        // A large numeric cache keeps most shape owners live. Scanning every
        // weak entry after each SPR edit can dominate scoring. Amortize only
        // the explicit larger-budget mode; default accounting stays identical.
        // Expired weak entries never keep numeric values/shapes alive: lock()
        // still fails, so token creation and operand provenance are unchanged.
        finish_inside_build();
    }
    mutable LinearSolverStatistics statistics;
    // Per-backend scratch. No shared globals or warm starts; every invocation
    // overwrites it in the original order, including zeroing ancestor sums.
    mutable std::vector<long double> subtree,ancestors;
    mutable std::vector<long double> incomparable;
    mutable std::vector<std::size_t> exception_rows;
    mutable std::vector<double> solve_next,solve_means,join_means_left,join_means_right;
    // Values may outlive their original clade-cache entries. A token is unique
    // within this parameter generation, even after its inside value is evicted.
    struct MeanSlot {
        std::uint64_t token=0;
        std::vector<double> means;
    };
    static constexpr std::size_t mean_slots=256;
    mutable std::vector<MeanSlot> recent_means;
    struct CandidateMeans {
        explicit CandidateMeans(std::size_t states)
            : rows(std::make_unique_for_overwrite<double[]>(mean_slots*states)) {}
        std::array<std::uint64_t,mean_slots> tokens{};
        std::unique_ptr<double[]> rows;
        struct Slot {
            double* data=nullptr;
            std::uint64_t* tag=nullptr;
        };
        Slot lookup(std::uint64_t token,RecipientProjection& projection,std::size_t states) {
            if(!projection.output || projection.held) return {};
            const auto index=token%mean_slots;
            auto* data=rows.get()+index*states;
            auto& tag=tokens[index];
            if(tag!=token) return {data,&tag};
            projection.output->resize(states);
            std::copy_n(data,states,projection.output->data());
            projection.held=true;
            return {};
        }
        static bool collides(std::uint64_t u,std::uint64_t v,RecipientProjection left,RecipientProjection right) {
            return left.output && right.output && !left.held && !right.held && u%mean_slots==v%mean_slots;
        }
        static void publish(Slot slot,std::uint64_t token,const RecipientProjection& projection,std::size_t states) {
            if(!slot.tag) return;
            std::copy_n(projection.output->data(),states,slot.data);
            *slot.tag=token;
        }
        static std::size_t bytes(std::size_t states) noexcept {
            return sizeof(CandidateMeans)+states*mean_slots*sizeof(double);
        }
    };
    mutable std::unique_ptr<CandidateMeans> candidate_means;
    struct CandidateUnwind {
        const Impl& model;
        int exceptions=std::uncaught_exceptions();
        ~CandidateUnwind() {
            if(std::uncaught_exceptions()>exceptions) {
                model.candidate_means.reset();
                model.spr_gap.reset();
            }
        }
    };
    mutable std::uint64_t fixed_root_eta=0;
    mutable bool root_means_active=false;
    static constexpr std::size_t root_mean_limit=4*1024*1024;
    // This table is additive to the original LRU limits and owns only means.
    bool root_means_fit() const noexcept {
        constexpr auto overhead=sizeof(MeanSlot)+64;
        return n<=(root_mean_limit/mean_slots-overhead)/sizeof(double);
    }

    const std::vector<double>& projected_means(const std::vector<double>& values,std::uint64_t token) const {
        if(recent_means.empty()) recent_means.resize(mean_slots);
        auto& slot=recent_means[token%mean_slots];
        if(slot.token!=token) {
            slot.token=0;
            recipient_means(values,slot.means);
            slot.token=token;
        }
        return slot.means;
    }
    bool prepare_paired_means_cache() const {
        if(!recent_means.empty()) return true;
        try {
            std::vector<MeanSlot> slots(mean_slots);
            for(auto& slot:slots) slot.means.reserve(n);
            // A hit on just one operand uses the ordinary single-row
            // recipient pass. Admit its scratch before enabling the table.
            subtree.reserve(n);ancestors.reserve(n);incomparable.reserve(n);
            exception_rows.reserve(n);join_means_left.reserve(n);join_means_right.reserve(n);
            recent_means.swap(slots);
            return true;
        } catch(const std::bad_alloc&) {
            return false;
        }
    }

    auto projected_pair_means(const std::vector<double>& u,const std::vector<double>& v,
                              std::uint64_t left_token,std::uint64_t right_token) const
        -> std::pair<std::span<const double>,std::span<const double>> {
        if(left_token==right_token) {
            const auto& means=projected_means(u,left_token);
            return {means,means};
        }
        auto& a=recent_means[left_token%mean_slots];
        auto& b=recent_means[right_token%mean_slots];
        const bool left_hit=a.token==left_token, right_hit=b.token==right_token;
        if(&a==&b) {
            // Keep the existing hit when both operands select one slot.
            if(right_hit) {
                recipient_means(u,join_means_left);
                return {join_means_left,b.means};
            }
            if(left_hit) {
                recipient_means(v,join_means_right);
                return {a.means,join_means_right};
            }
            a.token=0;
            recipient_pair_means(u,v,a.means,join_means_right);
            a.token=left_token;
            return {a.means,join_means_right};
        }
        if(!left_hit) a.token=0;
        if(!right_hit) b.token=0;
        if(!left_hit && !right_hit) recipient_pair_means(u,v,a.means,b.means);
        else if(!left_hit) recipient_means(u,a.means);
        else if(!right_hit) recipient_means(v,b.means);
        a.token=left_token;
        b.token=right_token;
        return {a.means,b.means};
    }
    bool prepare_root_means() const {
        if(root_means_active) return true;
        try {
            std::vector<MeanSlot> slots(mean_slots);
            for(auto& slot:slots) slot.means.reserve(n);
            // These backend scratch vectors are also used by the scalar
            // recipient path. Reserve them before selecting token lookup so
            // a later slot miss or collision needs no optional allocation.
            subtree.reserve(n);ancestors.reserve(n);incomparable.reserve(n);
            exception_rows.reserve(n);join_means_right.reserve(n);
            recent_means.swap(slots);
        } catch(const std::bad_alloc&) {
            // No slot has been published. Preserve the ordinary cursor and
            // decline further projection attempts in this root scope.
            fixed_root_eta=0;
            return false;
        }
        root_means_active=true;
        return true;
    }
    RecipientAggregation reference_aggregation;
    ReferenceSolve reference_solve;
    OptimizedRecipients optimized_recipients;
    std::unique_ptr<detail::PositiveRecipients> positive_recipients;
    mutable std::unique_ptr<detail::PairedRecipients> paired_recipients;
    bool reference_ready=false;
    void recipient_means(const std::vector<double>& values,std::vector<double>& means) const {
        TimingScope timing(TimingPhase::dtl_recipient_aggregation);
        timing_count(TimingCounter::dtl_recipient_calls);
        if(!optimized) {
            means.assign(n,0);
            if(positive_recipients&&reference_ready) {TimingScope phase(TimingPhase::reference_recipient_positive);positive_recipients->means(values,means);return;}
            TimingScope phase(TimingPhase::reference_recipient_explicit);
            for(std::size_t i=0;i<n;++i) {context->for_recipients(i,[&](auto j) {means[i]+=values[j];});if(!recipients[i].empty()) means[i]/=static_cast<double>(recipients[i].size());}return;
        }
#if AIOI_ARM_OUTSIDE_SOURCE
        static const std::string_view single_mode=[] {
            const auto* value=std::getenv("AIOI_TEST_ARM_SINGLE_RECIPIENTS");
            return value?std::string_view(value):std::string_view{};
        }();
        std::vector<double> audit;
        detail::PairedRecipientStatistics audit_statistics;
        if(n>=47 && n<=8191 && single_mode!="off" && reference_ready &&
           optimized_recipients==OptimizedRecipients::positive_exceptions && !MemoryBudget::current()) {
            if(!paired_recipients)
                paired_recipients=std::make_unique<detail::PairedRecipients>(context->forks,context->recipient_count,species.root);
            detail::PairedRecipientStatistics certified;
            if(paired_recipients->try_certified_single_projection(values,means,certified)) {
                if(single_mode!="audit") {
                    if(n<63) {
                        timing_count(TimingCounter::dtl_recipient_explicit_rows,certified.positive_rows);
                        timing_count(TimingCounter::dtl_recipient_explicit_terms,certified.explicit_terms);
                    } else {
                        timing_count(TimingCounter::dtl_recipient_positive_calls,certified.positive_calls);
                        timing_count(TimingCounter::dtl_recipient_positive_rows,certified.positive_rows);
                    }
                    return;
                }
                audit=means;
                audit_statistics=certified;
            }
        }
#endif
        means.resize(n);
        subtree.assign(values.begin(),values.end());ancestors.resize(n);ancestors[species.root]=0;
        for(const auto& fork:context->forks) {subtree[fork.id]+=subtree[fork.left];subtree[fork.id]+=subtree[fork.right];}
        for(auto it=context->forks.rbegin();it!=context->forks.rend();++it) {
            const auto value=ancestors[it->id]+values[it->id];ancestors[it->left]=value;ancestors[it->right]=value;
        }
        const auto total=subtree[species.root];
        std::size_t explicit_rows=0,explicit_terms=0;
        // Preserve initialization and small-species arithmetic exactly. Large
        // exceptional rows use positive disjoint sibling sums, not subtraction.
        const bool positive=reference_ready&&n>=63&&optimized_recipients==OptimizedRecipients::positive_exceptions;
        exception_rows.clear();
        for(std::size_t i=0;i<n;++i) if(context->recipient_count[i]) {
            auto sum=total-subtree[i]-ancestors[i];
            // Subtracting nearly all mass can lose relative precision. Keep a
            // positive explicit sum on this exceptional path, including zeros.
            if(sum<1e-10L*total) {
                if(positive) {exception_rows.push_back(i);continue;}
                sum=0;context->for_recipients(i,[&](auto j) {sum+=values[j];});++explicit_rows;explicit_terms+=context->recipient_count[i];
            }
            means[i]=static_cast<double>(sum/static_cast<long double>(context->recipient_count[i]));
        } else means[i]=0;
        if(!exception_rows.empty()) {
            TimingScope phase(TimingPhase::optimized_recipient_positive);
            incomparable.resize(n);incomparable[species.root]=0;
            for(auto it=context->forks.rbegin();it!=context->forks.rend();++it) {
                incomparable[it->left]=incomparable[it->id]+subtree[it->right];
                incomparable[it->right]=incomparable[it->id]+subtree[it->left];
            }
            for(auto i:exception_rows) means[i]=static_cast<double>(incomparable[i]/static_cast<long double>(context->recipient_count[i]));
            timing_count(TimingCounter::dtl_recipient_positive_calls);
            timing_count(TimingCounter::dtl_recipient_positive_rows,exception_rows.size());
        }
        timing_count(TimingCounter::dtl_recipient_explicit_rows,explicit_rows);
        timing_count(TimingCounter::dtl_recipient_explicit_terms,explicit_terms);
#if AIOI_ARM_OUTSIDE_SOURCE
        if(!audit.empty()) {
            const bool same_counts=n<63
                ? audit_statistics.positive_rows==explicit_rows && audit_statistics.explicit_terms==explicit_terms
                : audit_statistics.positive_calls==static_cast<std::size_t>(!exception_rows.empty()) &&
                  audit_statistics.positive_rows==exception_rows.size();
            if(!same_counts || std::memcmp(audit.data(),means.data(),n*sizeof(double)))
                throw Error(ExitCode::numerical,"Certified single recipient projection differs from binary128");
        }
#endif
    }
    std::vector<double> recipient_means(const std::vector<double>& values) const {std::vector<double> means;recipient_means(values,means);return means;}
    void recipient_pair_means(const std::vector<double>& u,const std::vector<double>& v,std::vector<double>& um,std::vector<double>& vm) const {
        if(!optimized||!reference_ready||n<63||optimized_recipients!=OptimizedRecipients::positive_exceptions) {
            recipient_means(u,um);recipient_means(v,vm);return;
        }
        TimingScope phase(TimingPhase::dtl_recipient_aggregation);timing_count(TimingCounter::dtl_recipient_calls,2);
        timing_count(TimingCounter::dtl_recipient_paired_calls);
        if(!paired_recipients) paired_recipients=std::make_unique<detail::PairedRecipients>(context->forks,context->recipient_count,species.root);
        const auto stats=paired_recipients->means(u,v,um,vm);
        timing_count(TimingCounter::dtl_recipient_positive_calls,stats.positive_calls);
        timing_count(TimingCounter::dtl_recipient_positive_rows,stats.positive_rows);
    }
    void prepare_dense_system() const {
        if(!dense_system.empty()) return;
        TimingScope timing(TimingPhase::dtl_dense_setup);
        std::vector<double> hidden(n*n,0);
        for(std::size_t i=0;i<n;++i) {
            hidden[i*n+i]=1-diagonal[i];
            context->for_recipients(i,[&](auto j) {hidden[i*n+j]+=pt[i]*e[i]/static_cast<double>(recipients[i].size());});
            const auto& c=species.nodes[i].children;
            if(!c.empty()) {hidden[i*n+c[0]]+=left[i];hidden[i*n+c[1]]+=right[i];}
        }
        dense_system=identity_minus(std::move(hidden),n);timing_count(TimingCounter::dtl_dense_systems);
    }
    std::vector<double> solve(std::vector<double> source) const {
        TimingScope timing(TimingPhase::dtl_linear_solve);
        if(!triangular) {
            if(tree_solver) {
                try {
                    TimingScope phase(TimingPhase::dtl_tree_solve);
                    tree_solver->solve_inplace(source,1e-12);
                    ++statistics.structured;timing_count(TimingCounter::dtl_tree_solves);return source;
                } catch(const Error& error) {
                    if(error.code()!=ExitCode::numerical) throw;
                    timing_count(TimingCounter::dtl_tree_fallbacks);
                    // Same equation, original Neumann/LU residual checks; never
                    // change the biological model after an elimination failure.
                }
            }
            if(optimized&&n>=31&&hidden_bound<.95) {
                TimingScope iterative_timing(TimingPhase::dtl_iterative_solve);
                double norm=0;for(double v:source) norm=std::max(norm,std::abs(v));
                if(norm==0) return source;
                // Keep ownership of the returned vector local. Swap with a
                // backend-owned next iterate, overwritten fully before use.
                // No warm start or numeric state crosses parameter generations.
                auto x=source;auto& next=solve_next;auto& means=solve_means;next.resize(n);
                for(unsigned iteration=0;iteration<128;++iteration) {
                    timing_count(TimingCounter::dtl_iterative_iterations);
                    recipient_means(x,means);double delta=0;
                    for(std::size_t i=0;i<n;++i) {
                        next[i]=source[i]+(1-diagonal[i])*x[i]+pt[i]*e[i]*means[i];
                        if(context->left_child[i]!=n) next[i]+=left[i]*x[context->left_child[i]]+right[i]*x[context->right_child[i]];
                        delta=std::max(delta,std::abs(next[i]-x[i])/certificate[i]);
                    }
                    x.swap(next);
                    // H is nonnegative and H*h <= c*h. Its Neumann tail is
                    // bounded in the weighted infinity norm by c/(1-c).
                    const double tail=delta*hidden_bound/(1-hidden_bound);bool relative=true;
                    for(std::size_t i=0;i<n;++i) if(tail*certificate[i]>1e-12*std::abs(x[i])) {relative=false;break;}
                    if(relative) {
                        TimingScope residual_timing(TimingPhase::dtl_solve_residual);
                        recipient_means(x,means);double residual_x=0;
                        for(std::size_t i=0;i<n;++i) {double value=diagonal[i]*x[i]-pt[i]*e[i]*means[i];if(context->left_child[i]!=n) value-=left[i]*x[context->left_child[i]]+right[i]*x[context->right_child[i]];residual_x=std::max(residual_x,std::abs(value-source[i]));}
                        if(residual_x<=1e-12*norm) {++statistics.iterative;statistics.max_iterations=std::max(statistics.max_iterations,std::size_t(iteration+1));timing_count(TimingCounter::dtl_iterative_solves);timing_max(TimingCounter::dtl_max_iterations,iteration+1);return x;}
                        timing_count(TimingCounter::dtl_residual_rejections);break;
                    }
                }
                timing_count(TimingCounter::dtl_iterative_fallbacks);
            }
            // Same exact model/equation, numerical fallback only. The dense
            // factorization is created lazily and then reused for this model.
            if(!solver) {prepare_dense_system();TimingScope factorization_timing(TimingPhase::dtl_hidden_factorization);solver=std::make_unique<Lu>(std::move(dense_system),!optimized);}
            ++statistics.dense;timing_count(TimingCounter::dtl_dense_solves);return solver->solve(std::move(source));
        }
        ++statistics.triangular;
        timing_count(TimingCounter::dtl_triangular_solves);
        // The RHS belongs to this solve. In a tree each slot is read once
        // before its solution is needed by its parent. Keep distinct storage
        // for non-tree layouts, where a slot may be revisited or never set.
        std::vector<double> separate;
        if(!context->unique_postorder) separate.resize(n);
        auto& result=context->unique_postorder?source:separate;
        double solve_residual=0,norm=0;
        for(auto i:order) {
            // Both children already have their final values in postorder,
            // so the solve and its residual can share the same traversal.
            double children=0;
            const bool fork=context->left_child[i]!=n;
            if(fork)
                children=left[i]*result[context->left_child[i]]+
                         right[i]*result[context->right_child[i]];
            const double rhs=source[i];
            double numerator=rhs;
            if(fork) numerator+=children;
            result[i]=numerator/diagonal[i];
            double reconstructed=diagonal[i]*result[i];
            if(fork) reconstructed-=children;
            solve_residual=std::max(solve_residual,std::abs(reconstructed-rhs));
            norm=std::max(norm,std::abs(rhs));
        }
        if(solve_residual>1e-10*std::max(norm,1e-100)) throw Error(ExitCode::numerical,"Triangular reconciliation solve residual exceeds tolerance");
        if(!context->unique_postorder) return separate;
        return source;
    }
    double combine_counts(Inside& result,const Inside& u,const Inside& v) const {
        result.counts.resize(u.counts.size());
        double label_scale=0;
        for(std::size_t i=0;i<u.counts.size();++i) {
            result.counts[i]=u.counts[i]+v.counts[i];
            if(optimized) {
                // For disjoint species counts this coefficient is exactly log(1).
                // Store libm's same values, rather than an approximate log-factorial
                // recurrence. Public join() may exceed the observed mapping count.
                if(u.counts[i]&&v.counts[i]) {
                    auto lg=[&](unsigned count) {return count<context->log_factorial.size()?context->log_factorial[count]:std::lgamma(count+1.0);};
                    label_scale+=lg(u.counts[i])+lg(v.counts[i])-lg(result.counts[i]);
                }
            } else label_scale+=std::lgamma(u.counts[i]+1.0)+std::lgamma(v.counts[i]+1.0)-std::lgamma(result.counts[i]+1.0);
        }
        return u.log_scale+v.log_scale+label_scale;
    }
    struct AncestorRow {const Inside& inside;NodeId support;};
    double ancestor_value(AncestorRow row,NodeId id) const {
        const auto end=context->subtree_end[row.support];
        if(end<context->subtree_begin[id] || end>context->subtree_end[id]) return 0.;
        return row.inside.values[context->depth[id]];
    }
    double ancestor_log_probability(AncestorRow row) const {
        double mass=0;
        if(row.support==species.root) mass=q[species.root]*row.inside.values.front();
        else {
            // Match dense accumulation when all copies lie in a proper subtree.
            std::vector<NodeId> path;
            for(auto id=row.support;;id=*species.nodes[id].parent) {
                path.push_back(id);
                if(id==species.root) break;
            }
            std::sort(path.begin(),path.end());
            for(auto id:path) mass+=q[id]*row.inside.values[context->depth[id]];
        }
        return mass>0 ? std::log(mass)+row.inside.log_scale : negative_infinity;
    }
    Inside add_ancestor_terms(std::span<const std::pair<double,const Inside*>> terms) const {
        Inside sum;
        const auto& first=*terms.front().second;
        sum.counts=first.counts;
        mix_ancestors(sum,terms);
        return sum;
    }
    static void mix_ancestors(Inside& sum,std::span<const std::pair<double,const Inside*>> terms) {
        sum.values.assign(terms.front().second->values.size(),0.);
        sum.log_scale=negative_infinity;
        for(const auto& [weight,term]:terms)
            if(weight>0) sum.log_scale=std::max(sum.log_scale,std::log(weight)+term->log_scale);
        if(sum.log_scale==negative_infinity) return;
        for(const auto& [weight,term]:terms) if(weight>0 && term->log_scale!=negative_infinity) {
            const double scale=std::exp(std::log(weight)+term->log_scale-sum.log_scale);
            for(std::size_t i=0;i<sum.values.size();++i) sum.values[i]+=scale*term->values[i];
        }
        normalize(sum);
    }
    double combine_compact_counts(Inside& result, const Inside& u, const Inside& v) const {
        const auto species_count=leaf_index.size();
        const bool dense_u=u.counts.size()==species_count;
        const bool dense_v=v.counts.size()==species_count;
        if(dense_u && dense_v) return combine_counts(result,u,v);
        const auto& factorial=context->log_factorial;
        double scale=0;
        auto lg=[&](unsigned count) {
            return count<factorial.size()?factorial[count]:std::lgamma(count+1.);
        };
        auto add=[&](unsigned a,unsigned b) {
            const auto total=a+b;
            if(a && b) scale+=lg(a)+lg(b)-lg(total);
            return total;
        };
        // Short rows store pairs of species ordinal and nonzero copy count.
        // Merge in ordinal order so the factorial correction is unchanged.
        if(!dense_u && !dense_v && u.counts.size()+v.counts.size()<species_count) {
            result.counts.reserve(u.counts.size()+v.counts.size());
            std::size_t a=0,b=0;
            while(a<u.counts.size() || b<v.counts.size()) {
                if(b==v.counts.size() || (a<u.counts.size() && u.counts[a]<v.counts[b])) {
                    result.counts.insert(result.counts.end(),{u.counts[a],u.counts[a+1]});
                    a+=2;
                } else if(a==u.counts.size() || v.counts[b]<u.counts[a]) {
                    result.counts.insert(result.counts.end(),{v.counts[b],v.counts[b+1]});
                    b+=2;
                } else {
                    result.counts.insert(result.counts.end(),{u.counts[a],add(u.counts[a+1],v.counts[b+1])});
                    a+=2;
                    b+=2;
                }
            }
        } else {
            const auto& first=dense_v?v.counts:u.counts;
            const auto& second=dense_v?u.counts:v.counts;
            if(dense_u || dense_v) result.counts=first;
            else {
                result.counts.resize(species_count);
                for(std::size_t i=0;i<first.size();i+=2)
                    result.counts[first[i]]=first[i+1];
            }
            for(std::size_t i=0;i<second.size();i+=2) {
                auto& count=result.counts[second[i]];
                count=dense_v?add(second[i+1],count):add(count,second[i+1]);
            }
        }
        return u.log_scale+v.log_scale+scale;
    }
    Inside ancestor_leaf(NodeId tip,unsigned species_index) const {
        Inside row;
        row.counts={species_index,1};
        solve_ancestors(row,tip,[&](NodeId id) {return id==tip?ps[id]*rho[id]:0.;});
        return row;
    }
    Inside join_ancestors(AncestorRow u,AncestorRow v,NodeId lca) const {
        Inside result;
        result.log_scale=combine_compact_counts(result,u.inside,v.inside);
        solve_ancestors(result,lca,[&](NodeId id) {
            double source=2*pd[id]*ancestor_value(u,id)*ancestor_value(v,id);
            const auto lc=context->left_child[id],rc=context->right_child[id];
            if(lc!=n) source+=ps[id]*(ancestor_value(u,lc)*ancestor_value(v,rc)+
                                    ancestor_value(v,lc)*ancestor_value(u,rc));
            return source;
        });
        return result;
    }
    template<class Source>
    void solve_ancestors(Inside& result,NodeId lca,Source source_at) const {
        TimingScope timing(TimingPhase::dtl_linear_solve);
        ++statistics.triangular;
        timing_count(TimingCounter::dtl_triangular_solves);
        result.values.resize(context->depth[lca]+1);
        double solve_residual=0,norm=0,previous_value=0;
        NodeId previous=n;
        // The compact row is indexed by species depth from root to LCA.
        // Each fork uses the same operands and operations as the dense solve.
        for(auto i=lca;;i=*species.nodes[i].parent) {
            const double source=source_at(i);
            double children=0;
            const auto lc=context->left_child[i],rc=context->right_child[i];
            const bool fork=lc!=n;
            if(fork) {
                children=left[i]*(previous==lc?previous_value:0.)+
                         right[i]*(previous==rc?previous_value:0.);
            }
            double numerator=source;
            if(fork) numerator+=children;
            previous_value=numerator/diagonal[i];
            result.values[context->depth[i]]=previous_value;
            previous=i;
            double residual=diagonal[i]*previous_value;
            if(fork) residual-=children;
            solve_residual=std::max(solve_residual,std::abs(residual-source));
            norm=std::max(norm,std::abs(source));
            if(i==species.root) break;
        }
        if(solve_residual>1e-10*std::max(norm,1e-100))
            throw Error(ExitCode::numerical,"Triangular reconciliation solve residual exceeds tolerance");
        timing.finish();
        normalize(result);
    }
    Impl(std::shared_ptr<const Context> shared,DtlParameters p,bool condition,bool optimize,bool reuse,RecipientAggregation aggregation,ReferenceSolve solve_policy,OptimizedRecipients recipient_policy,OptimizedSolve linear_policy):parameters(p),context(std::move(shared)),species(context->species),mapping(context->mapping),leaf_index(context->leaf_index),rho(context->rho),q(context->q),recipients(context->recipients),ascertainment(condition),optimized_solve(linear_policy),n(species.nodes.size()),optimized(optimize),triangular(optimize&&p.transfer==0),order(context->order),reuse_inside(reuse&&optimize),reference_aggregation(aggregation),reference_solve(solve_policy),optimized_recipients(recipient_policy) {
        if(solve_policy==ReferenceSolve::batched&&optimize) unsupported("Batched LU is an independent dense reference path");
        TimingScope timing(TimingPhase::dtl_backend);
        const auto& s=species;
        if(aggregation==RecipientAggregation::positive_subtrees) {
            if(optimize) unsupported("Positive recipient policy is an independent dense reference path");
            positive_recipients=std::make_unique<detail::PositiveRecipients>(species);
            for(std::size_t i=0;i<n;++i) {
                // Keep an explicit membership enumeration independent of the
                // sibling-subtree counts used by the positive reference.
                std::size_t count=0;for(auto j:recipients[i]) {static_cast<void>(j);++count;}
                if(count!=recipients[i].size()||positive_recipients->counts()[i]!=count)
                    throw Error(ExitCode::numerical,"Independent recipient membership counts disagree");
            }
        }
        for(double x:{p.duplication,p.transfer,p.loss}) if(!(x>=0&&std::isfinite(x))) invalid("Undated DTL propensities must be finite and nonnegative");
        ps.resize(n);pd.resize(n);pt.resize(n);pl.resize(n);
        for(std::size_t i=0;i<n;++i) {
            const double w=context->branch_weights[i];
            const double transfer=recipients[i].empty()?0:p.transfer*w;
            const double denominator=1+p.duplication*w+transfer+p.loss*w;
            if(!std::isfinite(denominator)) invalid("Undated branch-weighted event denominator is nonfinite");
            ps[i]=1/denominator;pd[i]=p.duplication*w/denominator;pt[i]=transfer/denominator;pl[i]=p.loss*w/denominator;
        }
        // A positive h with M h < h certifies spectral radius(M)<1 even when
        // row sums exceed one (e.g. deterministic finite species speciations).
        {TimingScope certificate_timing(TimingPhase::dtl_certificate);
        if(p.transfer==0) {
            // With zero transfer M is triangular in species postorder.
            // A unit-RHS witness at radius one can have a weighted row
            // bound close to one even when every eigenvalue is far from it.
            constexpr double limit=1-1e-12;
            const double spectral_radius=2 * *std::max_element(pd.begin(),pd.end());
            if(!(spectral_radius<limit)) invalid("Undated DTL process is supercritical or critical");
            const double target=std::max(1-2e-12,std::midpoint(spectral_radius,limit));
            const auto upper=[](double x) {return std::nextafter(x,std::numeric_limits<double>::infinity());};
            certificate.assign(n,0);
            for(auto i:order) {
                double value=1;
                for(auto c:s.nodes[i].children) value+=ps[i]*certificate[c];
                certificate[i]=value/(target-2*pd[i]);
                if(!(certificate[i]>0&&std::isfinite(certificate[i])))
                    throw Error(ExitCode::numerical,"Nonfinite zero-transfer contraction witness");
                double mh=upper(2*pd[i]*certificate[i]);
                for(auto c:s.nodes[i].children) mh=upper(mh+upper(ps[i]*certificate[c]));
                finite_bound=std::max(finite_bound,upper(mh/certificate[i]));
            }
        } else {
            const auto tree_factor=[&] {
                std::vector<double> a(n),l(n,0),r(n,0),c(n,0);
                for(std::size_t i=0;i<n;++i) {
                    a[i]=1-(2*pd[i]+pt[i]);
                    if(context->recipient_count[i]) c[i]=pt[i]/static_cast<double>(context->recipient_count[i]);
                    if(!s.nodes[i].leaf()) l[i]=r[i]=ps[i];
                }
                return detail::TreeTransferSolve(s,std::move(a),std::move(l),std::move(r),std::move(c),true);
            };
            bool solved=false;
            if(optimized&&n>=63&&optimized_solve==OptimizedSolve::tree_elimination) {
                try {
                    TimingScope phase(TimingPhase::dtl_tree_factorization);
                    const auto factor=tree_factor();
                    try {
                        certificate=factor.solve(std::vector<double>(n,1));
                    } catch(const Error& error) {
                        if(error.code()!=ExitCode::numerical) throw;
                        // A unit-RHS residual can be large for a near-critical
                        // system even when the vector certifies the margin.
                        certificate=factor.positive_witness(1e-12);
                    }
                    solved=true;
                    timing_count(TimingCounter::dtl_tree_certificates);
                } catch(const Error& error) {
                    if(error.code()!=ExitCode::numerical) throw;
                    timing_count(TimingCounter::dtl_tree_fallbacks);
                }
            }
            if(!solved) {
                std::vector<double> mean(n*n,0);
                for(std::size_t i=0;i<n;++i) {
                    mean[i*n+i]=2*pd[i]+pt[i];
                    context->for_recipients(i,[&](auto j) {mean[i*n+j]+=pt[i]/static_cast<double>(recipients[i].size());});
                    for(auto j:s.nodes[i].children) mean[i*n+j]+=ps[i];
                }
                try {
                    const Lu dense(identity_minus(std::move(mean),n),!optimized);
                    try {
                        certificate=dense.positive_witness(1e-12);
                    } catch(const Error& error) {
                        if(optimized||n<63||error.code()!=ExitCode::numerical) throw;
                        // Certify a different candidate against the independent
                        // dense matrix when the dense solve is inconclusive.
                        auto witness=tree_factor().positive_witness(1e-12);
                        dense.certify_positive_witness(witness,1e-12);
                        certificate=std::move(witness);
                    }
                } catch(const Error& error) {
                    if(error.code()!=ExitCode::numerical) throw;
                    invalid(std::string("Undated DTL process is not certified subcritical: ")+error.what());
                }
            }
            const auto recipient_certificate=recipient_means(certificate);
            for(std::size_t i=0;i<n;++i) {
                if(!(certificate[i]>0&&std::isfinite(certificate[i]))) invalid("Undated DTL process is supercritical or critical");
                double mh=(2*pd[i]+pt[i])*certificate[i]+pt[i]*recipient_certificate[i];
                for(auto c:s.nodes[i].children) mh+=ps[i]*certificate[c];
                finite_bound=std::max(finite_bound,mh/certificate[i]);
            }
        }
        if(!(finite_bound<1-1e-12)) invalid("Undated DTL process cannot be certified subcritical within numerical precision");
        }
        auto solve_extinction=[&](bool biological) {
            TimingScope extinction_timing(biological?TimingPhase::extinction_biological:TimingPhase::extinction_observed);
            std::vector<double> current(n,0),next(n,0),means(n,0);bool converged=false;
            for(std::size_t iteration=0;iteration<100000;++iteration) {
                timing_count(TimingCounter::dtl_extinction_iterations);
                double difference=0;if(!triangular) recipient_means(current,means);
                for(std::size_t i=0;i<n;++i) {
                    const double w=means[i];
                    const auto& children=s.nodes[i].children;
                    const double terminal=biological?0:1-rho[i];
                    const double speciation=children.empty()?terminal:current[children[0]]*current[children[1]];
                    next[i]=pl[i]+pd[i]*current[i]*current[i]+pt[i]*current[i]*w+ps[i]*speciation;
                    if(next[i]<current[i]-1e-14||next[i]>1+1e-12) throw Error(ExitCode::numerical,"Invalid extinction iteration");
                    difference=std::max(difference,std::abs(next[i]-current[i]));
                }
                current.swap(next);
                if(difference<1e-14) {converged=true;break;}
            }
            if(!converged) throw Error(ExitCode::numerical,"Extinction minimal fixed point did not converge");
            // Report the residual of the returned iterate, rather than its
            // last update. Observed and biological extinction are both checked.
            if(!triangular) recipient_means(current,means);
            for(std::size_t i=0;i<n;++i) {
                const double w=means[i];
                const auto& children=s.nodes[i].children;
                const double terminal=biological?0:1-rho[i];
                const double speciation=children.empty()?terminal:current[children[0]]*current[children[1]];
                const double rhs=pl[i]+pd[i]*current[i]*current[i]+pt[i]*current[i]*w+ps[i]*speciation;
                residual=std::max(residual,std::abs(rhs-current[i]));
            }
            return current;
        };
        e=solve_extinction(false);
        // With zero observed extinction, the triangular solve introduces no
        // new support. The two children can meet in one species by duplication
        // or at their common immediate parent by speciation.
        lossless_spr=triangular && reuse_inside && n>=511 && parameters.loss==0. &&
            context->complete_detection && std::ranges::all_of(e,[](double value) {return value==0.;});
        // At full tip detection the biological and observed fixed points have
        // identical boundary terms, iterates and residuals.
        e_ext=optimized && context->complete_detection ? e : solve_extinction(true);
        if(reuse_inside) {
            leaf_shapes.resize(leaf_index.size());
            for(const auto& [label,index]:leaf_index) {
                const auto node=triangular && !context->leaf_nodes.empty() ? context->leaf_nodes[index] : n;
                leaf_shapes[index]=std::make_shared<Shape>(Shape{next_shape++,json_string(label).size(),{},{},node});
            }
        }
        TimingScope hidden_timing(TimingPhase::dtl_hidden_setup);
        diagonal.resize(n);left.assign(n,0);right.assign(n,0);const auto means=triangular?std::vector<double>(n,0):recipient_means(e);
        for(std::size_t i=0;i<n;++i) {
            const double w=means[i];diagonal[i]=1-2*pd[i]*e[i]-pt[i]*w;
            const auto& children=s.nodes[i].children;
            if(!children.empty()) {left[i]=ps[i]*e[children[1]];right[i]=ps[i]*e[children[0]];}
            if(triangular) {if(!(diagonal[i]>1e-14)) throw Error(ExitCode::numerical,"Singular triangular reconciliation system");continue;}
        }
        if(!triangular) {
            hidden_bound=0;const auto means_h=recipient_means(certificate);
            for(std::size_t i=0;i<n;++i) {double value=(1-diagonal[i])*certificate[i]+pt[i]*e[i]*means_h[i];const auto& c=species.nodes[i].children;if(!c.empty()) value+=left[i]*certificate[c[0]]+right[i]*certificate[c[1]];hidden_bound=std::max(hidden_bound,value/certificate[i]);}
            if(optimized&&n>=31&&optimized_solve==OptimizedSolve::tree_elimination) {
                try {
                    TimingScope phase(TimingPhase::dtl_tree_factorization);
                    std::vector<double> c(n,0);
                    for(std::size_t i=0;i<n;++i) if(context->recipient_count[i]) c[i]=pt[i]*e[i]/static_cast<double>(context->recipient_count[i]);
                    tree_solver=std::make_unique<detail::TreeTransferSolve>(s,diagonal,left,right,std::move(c));
                } catch(const Error& error) {
                    if(error.code()!=ExitCode::numerical) throw;
                    timing_count(TimingCounter::dtl_tree_fallbacks);
                }
            }
            if(!tree_solver&&(!optimized||n<31||hidden_bound>=.95)) prepare_dense_system();
            // DenseLu owns both the original coefficients and their factorization.
            // Transfer this assembly buffer rather than retaining a third matrix.
            if(!optimized) solver=std::make_unique<Lu>(std::move(dense_system),true);
        }
        if(ascertainment&&std::all_of(rho.begin(),rho.end(),[](auto value){return value==0;}))invalid("At-least-one ascertainment has zero detection probability");
        z=0;for(std::size_t i=0;i<n;++i) z+=q[i]*(1-e[i]);
        if(ascertainment&&z<1e-4) {
            const bool pure_observation=std::all_of(pd.begin(),pd.end(),[](auto x){return x==0;})&&std::all_of(pt.begin(),pt.end(),[](auto x){return x==0;})&&std::all_of(pl.begin(),pl.end(),[](auto x){return x==0;});
            if(pure_observation) {
                // Stable Bernoulli union, without subtracting a rounded E from 1.
                std::vector<double> observed(n);for(auto i:detail::derivation_postorder(s)){const auto& c=s.nodes[i].children;observed[i]=c.empty()?rho[i]:observed[c[0]]+observed[c[1]]*(1-observed[c[0]]);}
                z=0;for(std::size_t i=0;i<n;++i)z+=q[i]*observed[i];
            } else if(z<1e-10) {
                // Refuse catastrophically unresolved tiny normalizers. Ordinary
                // rare-detection cases retain the established solver contract.
                double error_norm=0,weighted_witness=0;const auto observed_means=triangular?std::vector<double>(n,0):recipient_means(e);
                for(std::size_t i=0;i<n;++i){const auto& c=s.nodes[i].children;double terminal=c.empty()?1-rho[i]:e[c[0]]*e[c[1]];double rhs=pl[i]+pd[i]*e[i]*e[i]+pt[i]*e[i]*observed_means[i]+ps[i]*terminal;
                    double roundoff=(static_cast<double>(n)+8)*std::numeric_limits<double>::epsilon()*std::abs(rhs);error_norm=std::max(error_norm,(std::abs(rhs-e[i])+roundoff)/certificate[i]);weighted_witness+=q[i]*certificate[i];}
                const double error_bound=error_norm*weighted_witness/(1-finite_bound);
                if(!(error_bound<=1e-8*z))throw Error(ExitCode::numerical,"At-least-one normalization cannot be verified at extinction precision");
            }
        }
        if(ascertainment&&!(z>0)) invalid("At-least-one ascertainment has zero probability");
        // Independent reference initialization and dense coefficients stay unchanged.
        // Optimized large systems may use tree elimination for the same certificate
        // and hidden equations; extinction iteration and acceptance tolerances stay fixed.
        reference_ready=true;
        timing_count(TimingCounter::dtl_backends_completed);
    }
};
thread_local InsideCacheBudget* InsideCacheBudget::current_=nullptr;
InsideCacheBudget::InsideCacheBudget(InsideCacheLimits limits) noexcept:limits_(limits),previous_(current_) {current_=this;}
InsideCacheBudget::~InsideCacheBudget() {
    auto** link=&current_;while(*link&&*link!=this) link=&(*link)->previous_;
    if(*link) *link=previous_;
}
InsideCacheLimits InsideCacheBudget::current() noexcept {
    auto limits=current_?current_->limits_:InsideCacheLimits{};
    if(const auto* budget=MemoryBudget::current()) {
        limits.bytes=current_?std::min(limits.bytes,budget->plan().inside_cache):budget->plan().inside_cache;
        limits.entries=current_?std::min(limits.entries,budget->plan().inside_entries):budget->plan().inside_entries;
    }
    return limits;
}
thread_local RootCacheBudget* RootCacheBudget::current_=nullptr;
RootCacheBudget::RootCacheBudget(const ReconciliationBackend* model,RootCacheLimits limits) noexcept:
    model_(dynamic_cast<const UndatedDtl*>(model)),limits_(limits),previous_(current_) {current_=this;}
RootCacheBudget::~RootCacheBudget() {
    // Also unlink safely if a caller destroys independent budget scopes out
    // of order. The single-threaded backend itself remains non-thread-safe.
    auto** link=&current_;
    while(*link&&*link!=this) link=&(*link)->previous_;
    if(*link) *link=previous_;
}
RootCacheLimits RootCacheBudget::current_for(const UndatedDtl* model) noexcept {
    RootCacheLimits limits;bool scoped=false;
    for(auto* scope=current_;scope;scope=scope->previous_) if(scope->model_==model) {limits=scope->limits_;scoped=true;break;}
    if(const auto* budget=MemoryBudget::current()) {
        limits.bytes=scoped?std::min(limits.bytes,budget->plan().root_cache):budget->plan().root_cache;
        limits.entries=scoped?std::min(limits.entries,budget->plan().root_entries):budget->plan().root_entries;
    }
    return limits;
}
ReconciliationScore ReconciliationBackend::evaluate(const CandidateTreeView& view,double eta) const {return evaluate(view.tree(),eta);}
ReconciliationGradient ReconciliationBackend::evaluate_gradient(const Tree&,double,bool) const {unsupported("Analytic gradients are unavailable for this reconciliation backend");}
UndatedDtl::UndatedDtl(const Tree& s,const QualityResult& q,const std::map<std::string,std::string>& m,DtlParameters p,std::string o,bool c,bool opt,bool reuse,RecipientAggregation a,ReferenceSolve solve,OptimizedRecipients recipient,std::vector<double> weights):
    UndatedDtl(s,q,m,p,std::move(o),c,opt,reuse,a,solve,recipient,OptimizedSolve::tree_elimination,std::move(weights)) {}
UndatedDtl::UndatedDtl(const Tree& s,const QualityResult& q,const std::map<std::string,std::string>& m,DtlParameters p,std::string origin,bool condition,bool optimize,bool reuse,RecipientAggregation aggregation,ReferenceSolve solve_policy,OptimizedRecipients recipient_policy,OptimizedSolve linear_policy,std::vector<double> weights):impl_(std::make_unique<Impl>(std::make_shared<Impl::Context>(s,q,m,origin,std::move(weights)),p,condition,optimize,reuse,aggregation,solve_policy,recipient_policy,linear_policy)) {}
DlDerivation UndatedDtl::traceback_dl(const Tree& tree,std::size_t max_cells) const {
    const auto& p=*impl_;
    if(std::any_of(p.pt.begin(),p.pt.end(),[](double value){return value!=0;})) unsupported("A1 traceback implements zero-transfer undated DL only");
    return detail::traceback_dl(p.species,p.mapping,tree,
        {p.ps,p.pd,p.e,p.rho,p.q,p.certificate,p.finite_bound,p.z,p.ascertainment},max_cells);
}
UndatedDtl::UndatedDtl(std::unique_ptr<Impl> impl):impl_(std::move(impl)) {}
UndatedDtl::~UndatedDtl()=default;
void UndatedDtl::begin_root_reuse(const Tree& tree) const {
    auto& p=*impl_;
    p.candidate_means.reset();
    p.prepared_owner.reset();if(!p.optimized||!p.reuse_inside||tree.unrooted) return;
    if(p.root_reuse) invalid("Nested directional inside root scans are unsupported");
    p.clear_directions();p.root_reuse=p.root_graph(tree,p.root_layout,p.root_species);
}
void UndatedDtl::set_fixed_root_eta(double eta) const noexcept {
    if(impl_->root_reuse && eta>0 && eta<=1)
        impl_->fixed_root_eta=std::bit_cast<std::uint64_t>(eta);
}
RootInsideReuse::RootInsideReuse(const ReconciliationBackend* model,const Tree& tree,double fixed_eta):
    RootInsideReuse(model,tree,fixed_eta,EtaProfile::inactive) {}
RootInsideReuse::RootInsideReuse(const ReconciliationBackend* model,const Tree& tree,double fixed_eta,EtaProfile profile):
    RootInsideReuse(model,tree) {
    if(const auto* native=dynamic_cast<const UndatedDtl*>(model)) {
        native->set_fixed_root_eta(fixed_eta);
        native->impl_->active_root_eta_profile=native->impl_->root_reuse && fixed_eta==0. &&
            profile==EtaProfile::active_incumbent;
    }
}
void UndatedDtl::end_root_reuse() const {impl_->prepared_owner.reset();impl_->clear_directions();impl_->root_layout.clear();impl_->root_species.clear();impl_->root_reuse=false;}
bool detail::DtlGraftLikelihood::supports_zero_transfer_screen(const UndatedDtl& backend) {
    const auto& p=*backend.impl_;
    return p.optimized && p.reuse_inside && p.triangular && p.n<=small_max_states &&
           p.optimized_solve==OptimizedSolve::tree_elimination && p.parameters.loss>0.;
}
std::optional<std::size_t> detail::DtlGraftLikelihood::minimum_placements(const UndatedDtl& backend,
                                                                       std::size_t gene_nodes) {
    const auto& p=*backend.impl_;
    if(!p.optimized || !p.reuse_inside || !p.n) return {};
    if(p.n<=small_max_states) return 0;
    if(p.triangular) return {};
    if(p.n<=dense_max_states) return 2048;
    if(!p.tree_solver || gene_nodes>std::numeric_limits<std::size_t>::max()/2) return {};
    // The linear factored workspace prepares two passes over the gene tree.
    // Require enough comparisons to amortize that setup as the tree grows.
    return std::max<std::size_t>(2048,2*gene_nodes);
}
std::unique_ptr<detail::DtlGraftLikelihood> detail::DtlGraftLikelihood::make(
        const UndatedDtl& backend,const Tree& tree,unsigned workers,std::size_t radius,std::size_t workspace_bytes,double eta) {
    if(eta!=0) {
        if(!(eta>0 && eta<=1) || MemoryBudget::current()) return {};
        if(radius && (radius!=4 || backend.impl_->n<=dense_max_states)) return {};
        if(backend.impl_->n>dense_max_states) {
            if(!backend.supports_positive_nni_workers()) return {};
        } else if(tree.nodes.size()>1997) return {};
    }
    if(radius>4 || !minimum_placements(backend,tree.nodes.size())) return {};
    const auto& p=*backend.impl_;
    detail::DtlGraftModel model;
    model.eta=eta;
    model.factor=p.n>dense_max_states ? p.tree_solver.get() : nullptr;
    if(const auto* budget=MemoryBudget::current())
        workspace_bytes=budget->optional_workspace_bytes(workspace_bytes);
    if(!workspace_fits(tree,p.n,workers,radius,workspace_bytes,model)) return {};
    model.speciation=p.ps;model.duplication=p.pd;model.transfer=p.pt;model.origin=p.q;
    model.detection=p.rho;model.species_root=p.species.root;model.species_order=p.order;
    model.recipients=p.context->recipient_count;
    model.species_left.resize(p.n);model.species_right.resize(p.n);
    std::map<std::string,NodeId> tips;
    for(std::size_t i=0;i<p.n;++i) {
        const auto& node=p.species.nodes[i];
        model.species_left[i]=node.leaf()?i:node.children[0];
        model.species_right[i]=node.leaf()?i:node.children[1];
        if(node.leaf()) tips.emplace(node.label,i);
    }
    model.gene_species.resize(tree.nodes.size());
    for(std::size_t i=0;i<tree.nodes.size();++i)
        if(tree.nodes[i].leaf()) model.gene_species[i]=tips.at(p.mapping.at(tree.nodes[i].label));
    model.ascertainment=p.ascertainment?-std::log(p.z):0;
    if(model.factor) {
        try {return build(tree,std::move(model),workers,radius);}
        catch(const Error& error) {
            if(error.code()!=ExitCode::numerical) throw;
            return {};
        }
    }
    // A nonnegative inverse keeps both inside and transposed products additive.
    // Use the ordinary scorer when the inverse has large absolute column sums.
    constexpr double max_inverse_column_sum=1e3;
    model.inverse.reserve(p.n*p.n);
    for(std::size_t i=0;i<p.n;++i) {
        std::vector<double> unit(p.n);unit[i]=1.;
        std::vector<double> column;
        try {column=p.solve(std::move(unit));}
        catch(const Error& error) {
            if(error.code()!=ExitCode::numerical) throw;
            return {}; // The ordinary solver still verifies the actual event sources.
        }
        double column_sum=0;
        for(double x:column) {
            if(!(x>=0) || !std::isfinite(x)) return {};
            column_sum+=x;
        }
        if(column_sum>max_inverse_column_sum) return {};
        model.inverse.insert(model.inverse.end(),column.begin(),column.end());
    }
    return build(tree,std::move(model),workers,radius);
}
std::unique_ptr<UndatedDtl> UndatedDtl::clone_for_parallel_spr() const {
    if(impl_->n>=63) return root_profile_worker();
    if(!impl_->optimized || !impl_->reuse_inside || impl_->n<31 ||
       impl_->optimized_solve!=OptimizedSolve::tree_elimination) return {};
    return with_parameters(impl_->parameters);
}
bool UndatedDtl::supports_positive_nni_workers() const {
    const auto& p=*impl_;
    return p.optimized && p.reuse_inside && p.n>=511 && p.n<=2047 &&
           p.hidden_bound<.95 && !p.triangular &&
           p.optimized_solve==OptimizedSolve::tree_elimination &&
           !MemoryBudget::current();
}
bool UndatedDtl::supports_zero_transfer_root_workers() const {
    const auto& p=*impl_;
    return p.triangular && p.reuse_inside && p.n>=511 && p.n<=2047 &&
           p.reference_solve==ReferenceSolve::scalar &&
           p.optimized_solve==OptimizedSolve::tree_elimination && !MemoryBudget::current();
}
std::unique_ptr<detail::CladeRecBound> detail::CladeRecBound::make(const Tree& tree,const UndatedDtl& model) {
    const auto& p=*model.impl_;
    // The sparse recurrence uses unit exposures, a uniform origin (including
    // the stem), complete observation and one ascertainment correction.
    if(!model.supports_zero_transfer_root_workers() || !p.ascertainment ||
       !(p.parameters.duplication>0 && p.parameters.loss>0) || !p.context->complete_detection ||
       !std::ranges::all_of(p.context->branch_weights,[](double w){return w==1.;}) ||
       !std::ranges::all_of(p.q,[q=1./static_cast<double>(p.n)](double w){return w==q;})) return {};
    auto bound=std::unique_ptr<CladeRecBound>(
        new CladeRecBound(tree,p.species,p.mapping,p.parameters,&model,nullptr));
    if(!bound->ready_) return {};
    return bound;
}
std::unique_ptr<UndatedDtl> UndatedDtl::positive_nni_worker() const {
    auto worker=with_parameters(impl_->parameters);
#if AIOI_ARM_OUTSIDE_SOURCE
    worker->impl_->large_positive_nni_worker=impl_->n>=1023;
#endif
    return worker;
}
std::unique_ptr<UndatedDtl> UndatedDtl::root_eta_worker() const {
    if(impl_->n>=63) return {};
    return clone_for_parallel_spr();
}
std::unique_ptr<UndatedDtl> UndatedDtl::root_profile_worker() const {
    if(!impl_->optimized || !impl_->reuse_inside || impl_->n<31 || impl_->n>511 ||
       (impl_->n<63 && impl_->triangular) || impl_->reference_solve!=ReferenceSolve::scalar ||
       impl_->optimized_solve!=OptimizedSolve::tree_elimination) return {};
    auto worker=with_parameters(impl_->parameters);
    worker->impl_->small_profile_worker=impl_->n<63;
    return worker;
}
std::unique_ptr<UndatedDtl> UndatedDtl::with_parameters(DtlParameters p) const {
    return std::unique_ptr<UndatedDtl>(new UndatedDtl(std::make_unique<Impl>(impl_->context,p,impl_->ascertainment,impl_->optimized,impl_->reuse_inside,impl_->reference_aggregation,impl_->reference_solve,impl_->optimized_recipients,impl_->optimized_solve)));
}
ReconciliationCacheStatistics UndatedDtl::cache_statistics() const {auto s=impl_->cache_stats;s.entries=impl_->cache.size()+impl_->raw_cache.size()+impl_->compact_cache.size()+impl_->compact_raw.size();s.metadata_entries=impl_->shapes.size()+impl_->leaf_shapes.size();return s;}
struct detail::SprDtlNeighborhood::Workspace {
    static constexpr unsigned max_lanes = 8;
    static constexpr std::size_t block_size = 8192;
    static constexpr std::size_t wide_block_size = 8 * block_size;
    bool wide_blocks() const { return lanes == 8 && states >= 511 && sequence.size() >= 8191; }
    struct Row {
        Inside inside;
        std::vector<double> means;
    };
    struct Visit {
        NodeId id;
        Inside adjoint;
        // Replayed visits carry only the path scale. Resolve values by ID
        // after popping, so moving the stack never invalidates a view.
        bool reused = false;
    };
    const Tree &tree;
    const UndatedDtl &model;
    const UndatedDtl::Impl &config;
    const std::size_t states;

    const unsigned lanes;
    std::vector<NodeId> order, rank, sequence;
    std::vector<std::size_t> ids, depth;
    std::vector<Row> rows;
    std::map<std::pair<std::size_t, std::size_t>, std::size_t> shapes;
    std::vector<std::unique_ptr<TreeTransferSolve>> factors;
    std::vector<std::unique_ptr<UndatedDtl>> models;
    double ascertainment = 0., correction = 0.;
    std::atomic_bool cancelled = false;

    Workspace(const Tree &source_tree, const UndatedDtl &source_model, unsigned requested)
        : tree(source_tree), model(source_model), config(*model.impl_), states(config.n),
          lanes(std::clamp(requested, 1u, max_lanes)), order(postorder(tree)), rank(tree.nodes.size()),
          ids(tree.nodes.size()), depth(tree.nodes.size()) {}
    bool stop(unsigned lane) {
        if (lane == 0 && CpuBudget::expired())
            cancelled.store(true, std::memory_order_relaxed);
        return cancelled.load(std::memory_order_relaxed);
    }
    Row finish(Inside value, const UndatedDtl &lane) const {
        value.counts.clear();
        Row row{std::move(value), {}};
        lane.impl_->recipient_means(row.inside.values, row.means);
        return row;
    }
    void fill_source(const Row &a, const Row &b, std::vector<double> &rhs) const {
        const auto &x = a.inside.values;
        const auto &y = b.inside.values;
        // The destination is independent of both rows. Overwrite every
        // state before accumulating the speciation terms, even on reuse.
        rhs.resize(states);
        for (std::size_t i = 0; i < states; ++i) {
            rhs[i] = 2 * config.pd[i] * x[i] * y[i];
            rhs[i] += config.pt[i] * (x[i] * b.means[i] + y[i] * a.means[i]);
        }
        for (const auto &f : config.context->forks)
            rhs[f.id] += config.ps[f.id] * (x[f.left] * y[f.right] + y[f.left] * x[f.right]);
    }
    std::vector<double> source(const Row &a, const Row &b) const {
        std::vector<double> rhs;
        fill_source(a, b, rhs);
        return rhs;
    }
    Row join(const Row &a, const Row &b, const UndatedDtl &lane) const {
        Inside result;
        result.values = lane.impl_->solve(source(a, b));
        result.log_scale = a.inside.log_scale + b.inside.log_scale;
        normalize(result);
        return finish(std::move(result), lane);
    }
    std::vector<double> outside_source(const std::vector<double> &parent, const Row &sibling) const {
        std::vector<double> rhs(states, 0.);
#if AIOI_ARM_OUTSIDE_SOURCE
        static const auto mode=[] {
            const auto* value=std::getenv("AIOI_TEST_ARM_OUTSIDE_SOURCE");
            return value?std::string_view(value):std::string_view{};
        }();
        bool certified=false;
        std::vector<double> audited;
        if(states>=1023 && states<=8191 && mode!="off" && !MemoryBudget::current() && normal_outside_fp()) {
            timing_count(TimingCounter::arm_outside_source_checks);
            certified=certified_outside_recipients(rhs,parent,config.pt,sibling.inside.values,
                                                  config.context->recipient_count,config.context->forks,config.species.root);
            if(certified) {
                timing_count(TimingCounter::arm_outside_source_certified);
                if(mode=="audit") {audited=rhs;certified=false;}
            }
        }
        if(!certified)
#endif
        {
            std::vector<long double> sums(states);
            for (std::size_t i = 0; i < states; ++i)
                if (config.context->recipient_count[i])
                    sums[i] = static_cast<long double>(parent[i]) * config.pt[i] * sibling.inside.values[i] /
                              static_cast<long double>(config.context->recipient_count[i]);
            for (const auto &f : config.context->forks)
                sums[f.id] += sums[f.left] + sums[f.right];
            sums[config.species.root] = 0.;
            for (auto it = config.context->forks.rbegin(); it != config.context->forks.rend(); ++it) {
                const auto left = sums[it->id] + sums[it->right], right = sums[it->id] + sums[it->left];
                sums[it->left] = left;
                sums[it->right] = right;
            }
            for (std::size_t i = 0; i < states; ++i)
                rhs[i] = static_cast<double>(sums[i]);
        }
#if AIOI_ARM_OUTSIDE_SOURCE
        if(!audited.empty() && std::memcmp(audited.data(),rhs.data(),states*sizeof(double)))
            throw Error(ExitCode::numerical,"Certified outside recipients differ from binary128");
#endif
        for (std::size_t i = 0; i < states; ++i) {
            const auto part = 2 * config.pd[i] * sibling.inside.values[i] + config.pt[i] * sibling.means[i];
            rhs[i] += parent[i] * part;
        }
        for (const auto &f : config.context->forks) {
            const auto weight = parent[f.id] * config.ps[f.id];
            rhs[f.left] += weight * sibling.inside.values[f.right];
            rhs[f.right] += weight * sibling.inside.values[f.left];
        }
        return rhs;
    }
    Inside outside_step(const std::vector<double> &parent, const Row &sibling, const TreeTransferSolve &factor,
                        double initial_scale) const {
        Inside result;
        result.values = factor.solve_graft_transposed(outside_source(parent, sibling));
        result.log_scale = initial_scale;
        normalize(result);
        return result;
    }
    Inside outside_child(const Inside &parent, const Row &sibling, const TreeTransferSolve &factor) const {
        return outside_step(parent.values, sibling, factor, parent.log_scale + sibling.inside.log_scale);
    }
    // The normalized outside vector is independent of the accumulated log
    // scale. A pruned traversal can rejoin the original traversal once the
    // vectors coincide bit for bit. Keep the edge's own normalization term
    // so the cut-specific scale can still be accumulated in its usual order.
    struct Outside {
        Inside row;
        std::optional<NodeId> base;
        std::vector<std::pair<std::size_t, double>> changes;
        bool ready() const { return !row.values.empty() || base.has_value(); }
    };
    std::vector<Outside> outside;
    static constexpr std::size_t row_budget = 384u * 1024 * 1024;

    // For fixed target y and outside p the graft source S is linear in
    // the cut x. p.S(x,y) = x.outside_source(p,y), before the transposed
    // solve. Only a replayed outside row AND an unchanged inside row can
    // use that target's coefficients. Keep the original scale additions.
    struct CutMeans {
        std::array<std::pair<std::size_t, double>, 48> corrections;
        std::size_t count = 0;
        bool eligible = true;
    };
    struct GraftWeights {
        std::unique_ptr<double[]> values;
        std::vector<CutMeans> cuts;
        // The stack visits the right child first. Adjacent visits should
        // stream the coefficient rows even after many topology changes.
        double *row(std::size_t rank, std::size_t width) const {
            return values.get() + rank * width;
        }
    };
    std::unique_ptr<GraftWeights> graft_weights;

    // The only nonlocal term moved across the dot is the cut's recipient
    // mean. A subtraction in its original evaluation can lose precision.
    // Compare against positive disjoint sums over the sibling subtrees
    // and retain the difference at exceptional donors. Use the original
    // evaluation when the correction would be dense or poorly conditioned.
    void prepare_cut_means(const Row &cut, CutMeans &means, std::vector<long double> &sum) const {
        sum.assign(cut.inside.values.begin(), cut.inside.values.end());
        for (const auto &f : config.context->forks)
            sum[f.id] += sum[f.left] + sum[f.right];
        sum[config.species.root] = 0.;
        for (auto it = config.context->forks.rbegin(); it != config.context->forks.rend(); ++it) {
            const auto left = sum[it->id] + sum[it->right], right = sum[it->id] + sum[it->left];
            sum[it->left] = left;
            sum[it->right] = right;
        }
        for (std::size_t i = 0; i < states; ++i) {
            const auto count = config.context->recipient_count[i];
            const auto mean = count ? sum[i] / static_cast<long double>(count) : 0.L;
            const auto delta = cut.means[i] - mean;
            if (std::abs(delta) <= 1.e-11L * mean)
                continue;
            if (means.count == means.corrections.size() || !std::isfinite(delta)) {
                means.eligible = false;
                return;
            }
            means.corrections[means.count++] = {i, static_cast<double>(delta)};
        }
    }

    // The coefficient array already reserves a slot for every target,
    // including the ones beyond the outside frontier. Put the unused
    // part of its allowance toward extending that frontier. Reserve the
    // complete array and all corrections before sharing any bytes.
    std::optional<std::size_t> spare_weight_bytes() const {
        constexpr std::size_t budget = 384u * 1024 * 1024;
        if (!wide_blocks() || states > 4095 || MemoryBudget::current() ||
            !RefillWorkers::default_controls() || rows.size() >= budget / sizeof(CutMeans) ||
            sequence.size() > (budget - rows.size() * sizeof(CutMeans)) / sizeof(double) / states)
            return {};
        return budget - rows.size() * sizeof(CutMeans) - sequence.size() * states * sizeof(double);
    }

    void prepare_graft_weights() {
        if (outside.empty() || !outside[tree.root].ready())
            return;
        try {
            auto table = std::make_unique<GraftWeights>();
            table->values = std::make_unique_for_overwrite<double[]>(sequence.size() * states);
            table->cuts.resize(rows.size());
            std::vector<long double> sum;
            for (std::size_t i = 0; i < rows.size(); ++i) {
                if (i % 64 == 0 && stop(0))
                    return;
                prepare_cut_means(rows[i], table->cuts[i], sum);
            }
            std::vector<double> decoded;
            for (auto id : sequence) {
                if (rank[id] % 64 == 0 && stop(0))
                    return;
                if (!outside[id].ready())
                    continue;
                const auto rhs = outside_source(outside_values(outside[id], decoded), rows[ids[id]]);
                std::copy(rhs.begin(), rhs.end(), table->row(rank[id], states));
            }
            graft_weights = std::move(table);
        } catch (const std::bad_alloc &) {
            // Keep the complete outside and dot caches.
        }
    }

    double weighted_dot(const double *g, const double *x) const {
#if AIOI_NATIVE_AVX20_ENABLED
        if (dense_avx::available_512())
            return dense_avx::dot_512(g, x, states);
#endif
        std::array<double, 8> sums{};
        std::size_t i = 0;
        for (; i + sums.size() <= states; i += sums.size())
            for (std::size_t j = 0; j < sums.size(); ++j)
                sums[j] += g[i + j] * x[i + j];
        auto dot = std::accumulate(sums.begin(), sums.end(), 0.);
        for (; i < states; ++i)
            dot += g[i] * x[i];
        return dot;
    }

    double weighted_target(NodeId target, const Row &cut, const CutMeans &means) const {
        const auto *g = graft_weights->row(rank[target], states);
        const auto dot = weighted_dot(g, cut.inside.values.data());
        if (!means.count)
            return dot;
        // The correction for donor j is p[j] * T[j] * y[j] * delta[j].
        // Look up only the affected components of a compressed outside row.
        const auto &entry = outside[target];
        const auto &base = entry.base ? outside[*entry.base].row.values : entry.row.values;
        const auto &y = rows[ids[target]].inside.values;
        double adjustment = 0., magnitude = 0.;
        auto it = entry.changes.begin();
        for (std::size_t j = 0; j < means.count; ++j) {
            const auto [id, delta] = means.corrections[j];
            while (it != entry.changes.end() && it->first < id)
                ++it;
            const auto p = it != entry.changes.end() && it->first == id ? it->second : base[id];
            const auto term = p * config.pt[id] * y[id] * delta;
            adjustment += term;
            magnitude += std::abs(term);
        }
        return magnitude <= 1.e-3 * dot ? dot + adjustment : 0.;
    }

    // A delta refers directly to a full row. Copy the base only when
    // there are exact replacements to apply.
    const std::vector<double> &outside_values(const Outside &entry, std::vector<double> &decoded) const {
        if (!entry.base)
            return entry.row.values;
        const auto &base = outside[*entry.base].row.values;
        if (entry.changes.empty())
            return base;
        decoded = base;
        for (const auto &[i, value] : entry.changes)
            decoded[i] = value;
        return decoded;
    }

    void prepare_outside(std::size_t extra) {
        if (MemoryBudget::current())
            return;
        const auto budget = row_budget + extra;
        std::size_t used = rows.capacity() * sizeof(Row);
        for (const auto &row : rows) {
            used += (row.inside.values.capacity() + row.means.capacity()) * sizeof(double);
            used += row.inside.counts.capacity() * sizeof(unsigned);
        }
        if (used >= budget || sequence.size() > (budget - used) / sizeof(Outside))
            return;
        outside.resize(sequence.size());
        used += outside.capacity() * sizeof(Outside);
        std::unordered_map<std::uint64_t, NodeId> last;
        std::vector<double> decoded;
        // Fill by depth, keeping shared paths even when the table fills.
        std::vector<NodeId> queue{tree.root};
        std::size_t j = 0;
        for (; j < queue.size(); ++j) {
            const auto id = queue[j];
            if (stop(0)) {
                decltype(outside)().swap(outside);
                return;
            }
            Outside entry;
            if (id == tree.root) {
                entry.row.values = factors.front()->solve_graft_transposed(config.q);
                normalize(entry.row);
            } else {
                const auto parent = *tree.nodes[id].parent;
                const auto &pair = tree.nodes[parent].children;
                const auto sibling = pair[pair.front() == id];
                entry.row = outside_step(outside_values(outside[parent], decoded), rows[ids[sibling]],
                                         *factors.front(), 0.);
            }
            // The last word only selects a possible base. Store every
            // differing word or retain the full vector. No delta chains.
            auto &values = entry.row.values;
            const auto key = std::bit_cast<std::uint64_t>(values.back());
            if (const auto it = last.find(key); it != last.end()) {
                constexpr std::size_t limit = 32;
                const auto &base = outside[it->second].row.values;
                for (std::size_t i = 0; i < states; ++i) {
                    if (std::bit_cast<std::uint64_t>(values[i]) != std::bit_cast<std::uint64_t>(base[i])) {
                        entry.changes.emplace_back(i, values[i]);
                        if (entry.changes.size() == limit)
                            break;
                    }
                }
                if (entry.changes.size() < limit) {
                    entry.base = it->second;
                    std::vector<double>().swap(values);
                } else {
                    decltype(entry.changes)().swap(entry.changes);
                }
            }
            used += values.capacity() * sizeof(double) + entry.changes.capacity() * sizeof(entry.changes[0]);
            if (used > budget)
                break;
            if (!values.empty())
                last[key] = id;
            outside[id] = std::move(entry);
            for (auto c : tree.nodes[id].children)
                queue.push_back(c);
        }
        timing_count(TimingCounter::spr_dtl_outside_rows, j);
    }

    bool matches_outside(NodeId id, const Inside &current) const {
        if (outside.empty())
            return false;
        // Fast exact check, also used when target weights are disabled.
        const auto &values = outside[id].row.values;
        return !values.empty() && !std::memcmp(values.data(), current.values.data(), states * sizeof(double));
    }

    // Only below an unchanged subtree. Every remaining outside step
    // and graft is a nonnegative linear map of the incoming weights.
    // A componentwise relative bound therefore applies to the whole
    // product, without a new allowance per edge. Zero must match zero.
    // Keep the current scale and the current target's ordinary score.
    bool close_outside(NodeId id, const Inside &current) const {
        const auto &entry = outside[id];
        if (!entry.ready())
            return false;
        const auto &base = entry.base ? outside[*entry.base].row.values : entry.row.values;
        auto it = entry.changes.begin();
        for (std::size_t i = 0; i < states; ++i) {
            const auto old = it != entry.changes.end() && it->first == i ? (it++)->second : base[i];
            if (!(std::abs(current.values[i] - old) <= 1.e-10 * old))
                return false;
        }
        return true;
    }

    bool initialize(bool keep_nni_shapes) {
        // Gene subtrees with identical ordered child rows share the same inside likelihood.
        std::map<std::string, std::size_t> tips;
        decltype(shapes) initial_shapes;
        std::vector<unsigned> copies(config.leaf_index.size());
        rows.reserve(tree.nodes.size());
        for (const auto id : order) {
            if (stop(0))
                return false;
            const auto &node = tree.nodes[id];
            if (node.leaf()) {
                const auto &species = config.mapping.at(node.label);
                ++copies[config.leaf_index.at(species)];
                auto [it, added] = tips.try_emplace(species, rows.size());
                if (added)
                    rows.push_back(finish(model.leaf(node.label), model));
                ids[id] = it->second;
            } else {
                if (node.children.size() != 2)
                    return false;
                const auto left = node.children[0], right = node.children[1];
                auto [it, added] = initial_shapes.try_emplace(std::pair{ids[left], ids[right]}, rows.size());
                if (added)
                    rows.push_back(join(rows[ids[left]], rows[ids[right]], model));
                ids[id] = it->second;
            }
        }
        if (keep_nni_shapes)
            shapes = std::move(initial_shapes);
        else if (!MemoryBudget::current())
            prepare_twins();
        correction = config.ascertainment ? -std::log(config.z) : 0.;
        ascertainment = correction;
        for (const auto count : copies)
            correction -= std::lgamma(count + 1.);
        std::vector<double> recipient(states);
        for (std::size_t i = 0; i < states; ++i)
            if (config.context->recipient_count[i])
                recipient[i] = config.pt[i] * config.e[i] / double(config.context->recipient_count[i]);
        for (unsigned k = 0; k < lanes; ++k) {
            if (stop(0))
                return false;
            factors.push_back(std::make_unique<TreeTransferSolve>(config.species, config.diagonal, config.left,
                                                                  config.right, recipient));
            if (k)
                models.push_back(model.with_parameters(config.parameters));
        }
        std::vector<NodeId> pending{tree.root};
        while (!pending.empty()) {
            const auto id = pending.back();
            pending.pop_back();
            rank[id] = sequence.size();
            sequence.push_back(id);
            for (const auto child : tree.nodes[id].children) {
                depth[child] = depth[id] + 1;
                pending.push_back(child);
            }
        }
        return true;
    }
    SprDtlNeighborhood::NniScores score_nni() {
        std::vector<std::size_t> sizes(tree.nodes.size());
        for (const auto id : order) {
            const auto &children = tree.nodes[id].children;
            if (!children.empty())
                sizes[id] = 1 + sizes[children[0]] + sizes[children[1]];
        }
        const auto native = model.log_probability(rows[ids[tree.root]].inside) + correction;
        std::vector<std::array<double, 2>> scores(tree.nodes.size());
        auto visit = [&](const Visit &parent, std::vector<Visit> &pending, unsigned lane) {
            const auto &local = lane ? *models[lane - 1] : model;
            const auto &children = tree.nodes[parent.id].children;
            for (std::size_t side = 0; side < children.size(); ++side) {
                const auto child = children[side], sister = children[1 - side];
                const auto &subtrees = tree.nodes[child].children;
                if (subtrees.empty())
                    continue;
                for (unsigned which = 0; which < 2; ++which) {
                    const auto exchanged = subtrees[which];
                    if (ids[exchanged] == ids[sister]) {
                        scores[child][which] = native;
                        continue;
                    }
                    const auto left = ids[which == 0 ? sister : subtrees[0]];
                    const auto right = ids[which == 0 ? subtrees[1] : sister];
                    const auto known = shapes.find({left, right});
                    Row changed;
                    const Row *value;
                    if (known != shapes.end())
                        value = &rows[known->second];
                    else {
                        changed = join(rows[left], rows[right], local);
                        value = &changed;
                    }
                    const auto &other = rows[ids[exchanged]];
                    const auto rhs = side == 0 ? source(*value, other) : source(other, *value);
                    const auto dot = std::inner_product(parent.adjoint.values.begin(), parent.adjoint.values.end(),
                                                        rhs.begin(), 0.);
                    auto &score = scores[child][which];
                    score = negative_infinity;
                    if (std::isfinite(dot) && dot > std::numeric_limits<double>::min() * static_cast<double>(states))
                        score = std::log(dot) + parent.adjoint.log_scale + value->inside.log_scale +
                                other.inside.log_scale + correction;
                }
                if (sizes[child] > 1)
                    pending.push_back({child, outside_child(parent.adjoint, rows[ids[sister]], *factors[lane])});
            }
        };
        Inside top;
        top.values = factors.front()->solve_graft_transposed(config.q);
        normalize(top);
        std::vector<Visit> tasks;
        tasks.push_back({tree.root, std::move(top)});
        // Split the largest unsettled subtrees before handing out independent traversals.
        while (!tasks.empty() && tasks.size() < 3 * lanes && lanes > 1) {
            if (stop(0))
                return {};
            const auto largest = std::max_element(tasks.begin(), tasks.end(),
                [&](const auto &a, const auto &b) { return sizes[a.id] < sizes[b.id]; });
            auto parent = std::move(*largest);
            tasks.erase(largest);
            visit(parent, tasks, 0);
        }
        std::atomic_size_t next = 0;
        auto traverse = [&](unsigned lane) {
            std::vector<Visit> pending;
            for (auto i = next.fetch_add(1); i < tasks.size(); i = next.fetch_add(1)) {
                pending.push_back(std::move(tasks[i]));
                while (!pending.empty()) {
                    if (stop(lane))
                        return;
                    auto parent = std::move(pending.back());
                    pending.pop_back();
                    visit(parent, pending, lane);
                }
            }
        };
        const auto workers = std::min(lanes, static_cast<unsigned>(tasks.size()));
        std::vector<std::future<void>> pool;
        for (unsigned lane = 1; lane < workers; ++lane)
            pool.push_back(std::async(std::launch::async, traverse, lane));
        traverse(0);
        for (auto &worker : pool) {
            while (worker.wait_for(std::chrono::milliseconds(2)) != std::future_status::ready)
                stop(0);
            worker.get();
        }
        if (stop(0))
            return {};
        return {std::move(scores), ascertainment};
    }

    // A pair of leaves mapped to one species has identical inside rows.
    // Pruning either leaves the same sibling at the same position. As
    // targets, they have the same parent and the same opposite row. This
    // symmetry is specific to reconciliation, not the sequence alignment.
    //
    // make_workspace admits at most row_budget / sizeof(Row) internal
    // nodes. The cut and a block index together fit in one 64-bit word.
    static_assert(2 * (row_budget / sizeof(Row)) + 1 <= std::numeric_limits<std::uint32_t>::max());
    struct Saved {
        std::uint32_t cut;
        std::uint32_t pending = wide_block_size;
        double value;
        Saved(NodeId id, double score) : cut(static_cast<std::uint32_t>(id)), value(score) {}
    };
    std::vector<NodeId> representative;
    std::vector<Saved> saved;
    CutEquivalence equivalent;

    void prepare_twins() {
        for (auto id : order) {
            const auto &children = tree.nodes[id].children;
            if (children.empty())
                continue;
            const auto left = children[0], right = children[1];
            if (!tree.nodes[left].leaf() || ids[left] != ids[right])
                continue;
            if (representative.empty()) {
                representative.resize(tree.nodes.size());
                std::iota(representative.begin(), representative.end(), NodeId{});
                // Leaf identifiers are interned indices into rows, all below
                // the node count. Reserve that count for the internal marker.
                equivalent.prepare(tree, order, ids, tree.nodes.size());
                saved.assign(tree.nodes.size() * CutEquivalence::limit, {tree.root, 0.});
            }
            representative[right] = left;
        }
    }

    // Only an unrestricted stream keeps helpers between blocks. They own
    // no scoring scratch and borrow the dispatcher's stack until pending
    // reaches zero. Each lane always uses its original model and factor.
    class RefillWorkers {
    public:
        // Fresh threads do not inherit all FP controls on every platform.
        // Only keep lanes under the default controls. Ignore sticky flags.
        static bool default_controls() noexcept {
#if defined(__aarch64__) && (defined(__GNUC__) || defined(__clang__))
            std::uint64_t control;
            __asm__ volatile("mrs %0, fpcr" : "=r"(control));
            return control == 0;
#elif defined(__x86_64__) && (defined(__GNUC__) || defined(__clang__))
            unsigned csr;
            unsigned short control;
            __asm__ volatile("stmxcsr %0" : "=m"(csr));
            __asm__ volatile("fnstcw %0" : "=m"(control));
            return (csr & 0xffc0u) == 0x1f80u && control == 0x037fu;
#else
            return false;
#endif
        }

        ~RefillWorkers() {
            {
                std::lock_guard lock(mutex_);
                stopping_ = true;
            }
            ready_.notify_all();
        }

        template <class Run>
        std::size_t dispatch(Workspace &owner, unsigned width, Run &run) {
            // Grow while idle. A partial start owns no job and can resume
            // here on retry, or join normally if the stream is discarded.
            for (unsigned lane = 1; lane < width; ++lane)
                if (!threads_[lane - 1].joinable())
                    threads_[lane - 1] = std::jthread([this, lane] { work(lane); });

            std::array<std::size_t, max_lanes> hits{};
            std::array<std::exception_ptr, max_lanes> errors;
            auto execute = [&](unsigned lane) noexcept {
                try {
                    hits[lane] = run(lane);
                } catch (...) {
                    errors[lane] = std::current_exception();
                }
            };
            std::unique_lock lock(mutex_);
            task_ = std::ref(execute);
            pending_ = width - 1;
            std::fill_n(assigned_.begin() + 1, pending_, true);
            lock.unlock();
            ready_.notify_all();

            const auto idle = [&] { return pending_ == 0; };
            try {
                hits[0] = run(0);
                lock.lock();
                while (!done_.wait_for(lock, std::chrono::milliseconds(2), idle)) {
                    lock.unlock();
                    owner.stop(0);
                    lock.lock();
                }
            } catch (...) {
                // The owner's budget clock can throw during a timed wait.
                errors[0] = std::current_exception();
                owner.cancelled.store(true, std::memory_order_relaxed);
                if (!lock.owns_lock())
                    lock.lock();
                done_.wait(lock, idle);
            }
            task_ = nullptr;
            // Preserve the owner-first, then lane-order future.get() policy.
            for (unsigned lane = 0; lane < width; ++lane)
                if (errors[lane])
                    std::rethrow_exception(errors[lane]);
            return std::accumulate(hits.begin(), hits.begin() + width, std::size_t{});
        }

    private:
        void work(unsigned lane) {
            std::unique_lock lock(mutex_);
            for (;;) {
                ready_.wait(lock, [&] { return stopping_ || assigned_[lane]; });
                if (stopping_)
                    return;
                assigned_[lane] = false;
                lock.unlock();
                task_(lane);
                lock.lock();
                if (--pending_ == 0)
                    done_.notify_one();
            }
        }
        std::mutex mutex_;
        std::condition_variable ready_, done_;
        bool stopping_ = false;
        std::array<bool, max_lanes> assigned_{};
        unsigned pending_ = 0;
        std::function<void(unsigned)> task_;
        // Join before destroying the synchronization state.
        std::array<std::jthread, max_lanes - 1> threads_;
    };

    // Only the buffers persist across groups. A lane invalidates all tags
    // before scoring a new group, even on a retry of the same cut.
    struct SourceLane {
        static constexpr std::size_t slots = 8;
        std::array<std::size_t, slots> tags;
        std::array<std::vector<double>, slots> values;
        std::size_t hits = 0;
    };
    using Sources = std::array<SourceLane, max_lanes>;

    // Only a stream with a prepared outside table can reuse a graft dot.
    // Both the ordered inside IDs and the target IDs belong to this one
    // tree and parameter generation. Zero denotes an unpopulated entry.
    struct DotCache {
        struct Entry {
            std::size_t cuts = 0;
            std::unique_ptr<double[]> values;
        };
        std::vector<Entry> by_id;
        // At most 384 MiB of doubles and one block of hits.
        std::uint32_t remaining_rows = 0, hits = 0;
        std::unique_ptr<Sources> sources;
        std::unique_ptr<double[]> pending;
    };
    std::unique_ptr<DotCache> dots;
    bool repeated_stream = false;
    std::unique_ptr<RefillWorkers> team;

    void prepare_dots() {
        // The positive-transfer stream already requires 32 tree-sized
        // blocks for outside replay. Also require 256 tips and 32 species.
        // Budget the index and block scratch separately from the original
        // inside/outside rows. Divide before multiplying by either dimension.
        constexpr std::size_t limit = 384u * 1024 * 1024 - sizeof(DotCache);
        static_assert(limit / sizeof(double) <= UINT32_MAX && wide_block_size < limit / sizeof(double));
        const auto capacity = wide_blocks() ? wide_block_size : block_size;
        const auto budget = limit - capacity * sizeof(double);
        const auto max_entries = budget / sizeof(DotCache::Entry);
        if (outside.empty() || !outside[tree.root].ready() || MemoryBudget::current() ||
            sequence.size() < 511 || states < 63 || rows.size() == sequence.size() ||
            rows.size() > max_entries)
            return;
        try {
            std::vector<DotCache::Entry> entries(rows.size());
            if (entries.capacity() > max_entries)
                return;
            const auto bytes = budget - entries.capacity() * sizeof(DotCache::Entry);
            const auto room = bytes / sizeof(double) / sequence.size();
            if (!room)
                return;
            std::size_t repeated = 0;
            for (const auto cut : order) {
                const auto parent = tree.nodes[cut].parent;
                if (!parent || *parent == tree.root ||
                    (!representative.empty() && equivalent.representative(cut) != cut))
                    continue;
                if (++entries[ids[cut]].cuts == 2)
                    ++repeated;
            }
            if (repeated) {
                auto pending = std::make_unique_for_overwrite<double[]>(capacity);
                dots = std::make_unique<DotCache>();
                dots->pending = std::move(pending);
                dots->by_id = std::move(entries);
                dots->remaining_rows = static_cast<std::uint32_t>(room);
                // Keep the original dot capacity. Allocate each lane's
                // optional rows once, only with enough repeated IDs.
                constexpr auto max_states =
                    (256u * 1024 - sizeof(Sources)) / sizeof(double) / SourceLane::slots;
                if (repeated >= SourceLane::slots && states >= 127 && states <= max_states) {
                    auto sources = std::make_unique<Sources>();
                    for (unsigned lane = 0; lane < lanes; ++lane)
                        for (auto &row : (*sources)[lane].values)
                            row.resize(states);
                    dots->sources = std::move(sources);
                }
            }
        } catch (const std::bad_alloc &) {
            // Keep the outside table and any fully prepared dot index.
        }
    }

    // Workers read immutable rows and stage misses in disjoint move slots.
    // Different actual cuts can share one ID, even in the same block.
    void publish_dots(std::span<const SprMove> moves, unsigned workers) {
        if (dots->hits)
            timing_count(TimingCounter::spr_dtl_dot_hits, dots->hits);
        if (dots->sources) {
            std::size_t hits = 0;
            for (unsigned lane = 0; lane < workers; ++lane)
                hits += (*dots->sources)[lane].hits;
            if (hits)
                timing_count(TimingCounter::spr_dtl_source_hits, hits);
        }
        try {
            for (std::size_t j = 0; j < moves.size(); ++j) {
                const double dot = dots->pending[j];
                if (!(dot > 0.) || !std::isfinite(dot))
                    continue;
                auto &values = dots->by_id[ids[moves[j].pruned]].values;
                if (!values) {
                    if (!dots->remaining_rows)
                        continue;
                    values = std::make_unique<double[]>(sequence.size());
                    --dots->remaining_rows;
                }
                values[moves[j].target] = dot;
            }
        } catch (const std::bad_alloc &) {
            dots.reset();
        }
    }

    SprDtlNeighborhood::Block score(std::span<const SprMove> moves) {
        if (representative.empty() || moves.empty()) {
            auto result = score_distinct(moves);
            if (dots && !result.values.empty())
                publish_dots(moves, result.workers);
            return result;
        }
        if (CpuBudget::expired())
            return {};
        // A slot is shared by cuts whose postorder positions differ
        // by a multiple of the window size. Compare the cut ID as well
        // so collisions can evict a value but cannot create a hit.
        const auto none = moves.size();
        const auto route = [&](SprMove m) {
            const auto id = equivalent.representative(m.pruned);
            const auto target = representative[equivalent.target(m.pruned, m.target)];
            return std::pair{id, equivalent.slot(id) * tree.nodes.size() + target};
        };
        // Keep the original map for oversized direct calls and plans
        // installed after prepare_twins. Normal blocks need no table.
        std::optional<std::unordered_map<std::size_t, std::pair<NodeId, std::size_t>>> seen;
        if (moves.size() > (repeated_stream ? wide_block_size : block_size) || MemoryBudget::current())
            seen.emplace().reserve(moves.size());
        std::vector<std::size_t> indices(moves.size(), none);
        std::vector<SprMove> unique;
        unique.reserve(moves.size());
        std::vector<double> scores(moves.size());
        for (std::size_t i = 0; i < moves.size(); ++i) {
            const auto key = route(moves[i]);
            const auto [cut, target] = key;
            auto &entry = saved[target];
            if (entry.cut == cut) {
                scores[i] = entry.value;
                continue;
            }
            if (seen) {
                auto [it, inserted] = seen->try_emplace(target, cut, unique.size());
                if (inserted || it->second.first != cut) {
                    it->second = {cut, unique.size()};
                    unique.push_back(moves[i]);
                }
                indices[i] = it->second.second;
                continue;
            }
            // A failed block can leave a pending index. Trust it only
            // when it points back to this exact route in the current
            // prefix. A different cut in the same slot replaces it.
            if (entry.pending >= unique.size() || route(unique[entry.pending]) != key) {
                entry.pending = static_cast<std::uint32_t>(unique.size());
                unique.push_back(moves[i]);
            }
            indices[i] = entry.pending;
        }
        auto result = score_distinct(unique);
        if (result.values.size() != unique.size() || CpuBudget::expired())
            return {};
        for (std::size_t i = 0; i < moves.size(); ++i)
            if (indices[i] != none)
                scores[i] = result.values[indices[i]];
        // Cache publication follows a successful block so an allocation
        // failure or cancelled traversal can retry its original input.
        for (std::size_t i = 0; i < unique.size(); ++i) {
            const auto [cut, target] = route(unique[i]);
            saved[target] = {cut, result.values[i]};
        }
        if (dots && !unique.empty())
            publish_dots(unique, result.workers);
        timing_count(TimingCounter::spr_sister_reuses, moves.size() - unique.size());
        return {std::move(scores), ascertainment, result.workers};
    }

    SprDtlNeighborhood::Block score_distinct(std::span<const SprMove> moves) {
        if (moves.empty())
            return {};
        // Mutable per-lane scratch is overwritten before every solve. A new block may retry the same cursor after
        // an allocation failure.
        cancelled.store(false, std::memory_order_relaxed);
        // A plan is thread-local. Decide which rows may outlive a solve
        // on the calling thread, before dispatching the block.
        const bool reuse_rhs = !MemoryBudget::current();
        const bool weighted = graft_weights && reuse_rhs && RefillWorkers::default_controls();
        struct PrunedPath {
            std::once_flag once;
            std::vector<Row> rows;
        };
        struct Group {
            NodeId cut, anchor;
            std::size_t begin, end;
            PrunedPath *path = nullptr;
            bool near_cut = false;
        };
        auto lca = [&](NodeId a, NodeId b) {
            while (depth[a] > depth[b])
                a = *tree.nodes[a].parent;
            while (depth[b] > depth[a])
                b = *tree.nodes[b].parent;
            while (a != b) {
                a = *tree.nodes[a].parent;
                b = *tree.nodes[b].parent;
            }
            return a;
        };
        // Consecutive targets of one cut share a pruned tree. Their common ancestor
        // bounds both the changed inside path and the outside traversal.
        std::vector<Group> groups;
        std::vector<bool> anchor_needed(tree.nodes.size()), path_needed(tree.nodes.size());
        const auto targets_per_worker = std::max<std::size_t>(1024, (moves.size() + lanes - 1) / lanes);
        // Near the cut, changed siblings force fresh outside solves.
        // Give those targets smaller groups. Share the inside path to
        // avoid paying for those extra groups at every ancestor.
        constexpr std::size_t min_cut = 4096, reach = 768, near_width = 384;
        std::unique_ptr<PrunedPath[]> paths;
        std::size_t path_count = 0, path_reuses = 0, rows_left = 0;
        if (weighted && repeated_stream && moves.size() >= 32768) {
            try {
                paths = std::make_unique<PrunedPath[]>(moves.size() / min_cut);
                rows_left = (16u * 1024 * 1024) / (sizeof(Row) + 2 * states * sizeof(double));
            } catch (const std::bad_alloc &) {
                // Ordinary groups need no shared storage.
            }
        }
        for (std::size_t begin = 0; begin < moves.size();) {
            const auto cut = moves[begin].pruned;
            const auto parent = *tree.nodes[cut].parent;
            const auto grandparent = *tree.nodes[parent].parent;
            auto lowest = rank[grandparent], highest = rank[grandparent];
            auto end = begin;
            while (end < moves.size() && moves[end].pruned == cut) {
                const auto order_index = rank[moves[end].target];
                lowest = std::min(lowest, order_index);
                highest = std::max(highest, order_index);
                ++end;
            }
            const auto anchor = lca(sequence[lowest], sequence[highest]);
            // An unrestricted block can hold thousands of targets for one cut.
            // Split the work while retaining the same anchor and score order.
            const auto path_length = depth[grandparent] - depth[anchor] + 1;
            if (paths && end - begin >= min_cut && path_length <= rows_left) {
                auto *shared = &paths[path_count++];
                rows_left -= path_length;
                const auto initial = groups.size();
                const auto near = [&](std::size_t j) {
                    const auto x = rank[cut], y = rank[moves[j].target];
                    return std::max(x, y) - std::min(x, y) < reach;
                };
                for (auto first = begin; first < end;) {
                    const bool close = near(first);
                    auto last = first + 1;
                    while (last < end && near(last) == close)
                        ++last;
                    const auto limit = close ? near_width : block_size;
                    const auto count = (last - first + limit - 1) / limit;
                    const auto width = (last - first + count - 1) / count;
                    while (first < last) {
                        const auto until = first + std::min(width, last - first);
                        groups.push_back({cut, anchor, first, until, shared, close});
                        first = until;
                    }
                }
                path_reuses += groups.size() - initial - 1;
            } else {
                for (auto first = begin; first < end;) {
                    const auto last = first + std::min(targets_per_worker, end - first);
                    groups.push_back({cut, anchor, first, last});
                    first = last;
                }
            }
            anchor_needed[anchor] = true;
            for (auto p = std::optional<NodeId>{anchor}; p && !path_needed[*p]; p = tree.nodes[*p].parent)
                path_needed[*p] = true;
            begin = end;
        }
        if (path_reuses)
            std::sort(groups.begin(), groups.end(), [](const Group &a, const Group &b) {
                if (a.near_cut != b.near_cut)
                    return a.near_cut;
                return a.end - a.begin > b.end - b.begin;
            });
        // Transpose the root likelihood through the unchanged part of the tree once.
        Inside top;
        top.values = factors[0]->solve_graft_transposed(config.q);
        normalize(top);
        std::vector<Inside> anchor_weights(tree.nodes.size());
        std::vector<Visit> branches;
        branches.push_back({tree.root, std::move(top)});
        while (!branches.empty()) {
            if (stop(0))
                return {};
            auto current = std::move(branches.back());
            branches.pop_back();
            const auto &children = tree.nodes[current.id].children;
            for (std::size_t i = 0; i < children.size(); ++i)
                if (path_needed[children[i]])
                    branches.push_back(
                        {children[i], outside_child(current.adjoint, rows[ids[children[1 - i]]], *factors[0])});
            if (anchor_needed[current.id])
                anchor_weights[current.id] = std::move(current.adjoint);
        }
        std::vector<double> scores(moves.size(), negative_infinity);
        std::atomic_size_t next = 0;
        std::array<std::size_t, max_lanes> weighted_counts{}, rejoin_counts{};
        if (dots)
            std::fill_n(dots->pending.get(), moves.size(), 0.);
        auto run = [&](unsigned lane) -> std::size_t {
            std::size_t hits = 0, source_hits = 0, weighted_hits = 0, rejoins = 0;
            auto *sources = reuse_rhs && dots && dots->sources ? &(*dots->sources)[lane] : nullptr;
            const auto &local = lane ? *models[lane - 1] : model;
            std::vector<const Row *> down(tree.nodes.size());
            for (auto id : order)
                down[id] = &rows[ids[id]];
            std::vector<std::size_t> mark(tree.nodes.size(), groups.size()),
                target(tree.nodes.size(), moves.size());
            std::vector<Visit> stack;
            // No pending visit references these buffers. Keep the dot
            // contiguous even for deltas, since splitting it can change
            // which multiply-adds the compiler contracts at loop tails.
            std::vector<double> decoded, target_rhs;
            for (auto g = next.fetch_add(1); g < groups.size(); g = next.fetch_add(1)) {
                if (stop(lane))
                    return 0;
                const auto &group = groups[g];
                const auto cut = group.cut, anchor = group.anchor;
                const auto *means = weighted ? &graft_weights->cuts[ids[cut]] : nullptr;
                if (sources)
                    sources->tags.fill(rows.size());
                const auto *entry = dots ? &dots->by_id[ids[cut]] : nullptr;
                const auto *cached = entry ? entry->values.get() : nullptr;
                auto *pending = entry && entry->cuts > 1 && (cached || dots->remaining_rows)
                                    ? dots->pending.get() : nullptr;
                const auto parent = *tree.nodes[cut].parent, grandparent = *tree.nodes[parent].parent;
                const auto &children = tree.nodes[parent].children;
                const auto sibling = children[children[0] == cut ? 1 : 0];
                auto child = [&](NodeId v) { return v == parent ? sibling : v; };
                // Recompute only the inside rows between the suppressed parent and the anchor.
                std::vector<Row> path;
                const auto build_path = [&] {
                    path.reserve(depth[grandparent] - depth[anchor] + 1);
                    for (auto v = grandparent;; v = *tree.nodes[v].parent) {
                        const auto &c = tree.nodes[v].children;
                        path.push_back(join(*down[child(c[0])], *down[child(c[1])], local));
                        down[v] = &path.back();
                        if (v == anchor)
                            break;
                    }
                };
                if (group.path) {
                    // Publish only the complete path. If joining a row
                    // throws, a retry starts with its own empty vector.
                    std::call_once(group.path->once, [&] {
                        build_path();
                        group.path->rows.swap(path);
                    });
                    auto v = grandparent;
                    for (const auto &row : group.path->rows) {
                        down[v] = &row;
                        if (v != anchor)
                            v = *tree.nodes[v].parent;
                    }
                } else
                    build_path();
                for (auto j = group.begin; j < group.end; ++j) {
                    auto id = moves[j].target;
                    target[id] = j;
                    while (mark[id] != g) {
                        mark[id] = g;
                        if (id == anchor)
                            break;
                        id = (id == sibling) ? grandparent : *tree.nodes[id].parent;
                    }
                }
                stack.push_back({anchor, anchor_weights[anchor]});
                while (!stack.empty()) {
                    if (stop(lane))
                        return 0;
                    auto visit = std::move(stack.back());
                    stack.pop_back();
                    const auto v = visit.id;
                    // An exact hit may still need weights for a fresh child
                    // solve. Decode at most once, within this visit's lifetime.
                    const auto *weights = visit.reused ? nullptr : &visit.adjoint.values;
                    const auto get_weights = [&]() -> const std::vector<double> & {
                        if (!weights)
                            weights = &outside_values(outside[v], decoded);
                        return *weights;
                    };
                    if (target[v] != moves.size()) {
                        // Applying the anchor adjoint to the graft RHS replaces a full root solve.
                        const bool unchanged = down[v] == &rows[ids[v]];
                        const bool eligible = visit.reused && pending && unchanged;
                        std::vector<double> temporary;
                        double dot = 0.;
                        if (eligible && cached && cached[v] > 0.) {
                            dot = cached[v];
                            ++hits;
                        } else if (means && means->eligible && visit.reused && unchanged) {
                            dot = weighted_target(v, rows[ids[cut]], *means);
                            // Nonnegative terms have no cancellation. Leave
                            // ample headroom for underflow in either order.
                            if (dot > 1.e-200 && std::isfinite(dot)) {
                                ++weighted_hits;
                                if (eligible)
                                    pending[target[v]] = dot;
                            } else
                                dot = 0.;
                        }
                        if (dot == 0.) {
                            const auto &values = get_weights();
                            auto *rhs = reuse_rhs ? &target_rhs : &temporary;
                            // The source depends only on the fixed cut and
                            // unchanged inside row, never the visit weights.
                            bool hit = false;
                            if (sources && unchanged && dots->by_id[ids[v]].cuts > 1) {
                                const auto slot = ids[v] % SourceLane::slots;
                                rhs = &sources->values[slot];
                                hit = sources->tags[slot] == ids[v];
                                sources->tags[slot] = ids[v];
                            }
                            if (hit)
                                ++source_hits;
                            else
                                fill_source(rows[ids[cut]], *down[v], *rhs);
                            dot = std::inner_product(values.begin(), values.end(), rhs->begin(), 0.);
                            if (eligible)
                                pending[target[v]] = dot;
                        }
                        if (std::isfinite(dot) &&
                            dot > std::numeric_limits<double>::min() * static_cast<double>(states))
                            scores[target[v]] = std::log(dot) + visit.adjoint.log_scale +
                                                rows[ids[cut]].inside.log_scale + down[v]->inside.log_scale +
                                                correction;
                        target[v] = moves.size();
                    }
                    const auto &c = tree.nodes[v].children;
                    bool same = !c.empty() && (visit.reused || matches_outside(v, visit.adjoint));
                    if (!same && !c.empty() && weighted && down[v] == &rows[ids[v]] &&
                        close_outside(v, visit.adjoint)) {
                        same = true;
                        ++rejoins;
                    }
                    for (std::size_t side = 0; side < c.size(); ++side) {
                        const auto v2 = child(c[side]);
                        if (mark[v2] != g)
                            continue;
                        const auto other = c[1 - side];
                        const auto *opposite = down[child(other)];
                        // Suppression changes an edge. Rebuilt inside rows on
                        // the path to the anchor also invalidate the step.
                        if (same && v2 == c[side] && other != parent && opposite == &rows[ids[other]] &&
                            outside[v2].ready()) {
                            Inside next_row;
                            const auto increment = outside[v2].row.log_scale;
                            next_row.log_scale = increment == negative_infinity
                                ? negative_infinity
                                : (visit.adjoint.log_scale + opposite->inside.log_scale) + increment;
                            stack.push_back({v2, std::move(next_row), true});
                        } else {
                            const auto scale = visit.adjoint.log_scale + opposite->inside.log_scale;
                            stack.push_back({v2, outside_step(get_weights(), *opposite, *factors[lane], scale)});
                        }
                    }
                }
                for (auto v = grandparent;; v = *tree.nodes[v].parent) {
                    down[v] = &rows[ids[v]];
                    if (v == anchor)
                        break;
                }
            }
            if (sources)
                sources->hits = source_hits;
            weighted_counts[lane] = weighted_hits;
            rejoin_counts[lane] = rejoins;
            return hits;
        };
        const auto worker_count = static_cast<unsigned>(std::min<std::size_t>(lanes, groups.size()));
        std::size_t hits;
        if (worker_count == 1) {
            hits = run(0);
        } else if (repeated_stream && !MemoryBudget::current() && RefillWorkers::default_controls()) {
            if (!team)
                team = std::make_unique<RefillWorkers>();
            hits = team->dispatch(*this, worker_count, run);
        } else {
            team.reset();
            std::vector<std::future<std::size_t>> futures;
            futures.reserve(worker_count - 1);
            for (unsigned lane = 1; lane < worker_count; ++lane)
                futures.push_back(std::async(std::launch::async, run, lane));
            hits = run(0);
            for (auto &task : futures) {
                while (task.wait_for(std::chrono::milliseconds(2)) != std::future_status::ready)
                    stop(0);
                hits += task.get();
            }
        }
        if (stop(0))
            return {};
        if (dots)
            dots->hits = static_cast<std::uint32_t>(hits);
        if (weighted) {
            timing_count(TimingCounter::spr_dtl_weighted_targets,
                         std::accumulate(weighted_counts.begin(), weighted_counts.end(), std::size_t{}));
            timing_count(TimingCounter::spr_dtl_outside_rejoins,
                         std::accumulate(rejoin_counts.begin(), rejoin_counts.end(), std::size_t{}));
            timing_count(TimingCounter::spr_dtl_path_reuses, path_reuses);
        }
        return {std::move(scores), ascertainment, worker_count};
    }
};

bool detail::SprDtlNeighborhood::supports(const UndatedDtl &model) {
    const auto &config = *model.impl_;
    return config.optimized && config.reuse_inside && !config.triangular &&
           config.optimized_solve == OptimizedSolve::tree_elimination;
}
detail::SprDtlNeighborhood::SprDtlNeighborhood(std::unique_ptr<Workspace> value) : workspace_(std::move(value)) {}
detail::SprDtlNeighborhood::~SprDtlNeighborhood() = default;
std::unique_ptr<detail::SprDtlNeighborhood>
detail::SprDtlNeighborhood::make(const Tree &tree, const UndatedDtl &model, unsigned workers) {
    return make_workspace(tree, model, workers, false);
}
std::unique_ptr<detail::SprDtlNeighborhood>
detail::SprDtlNeighborhood::make_workspace(const Tree &tree, const UndatedDtl &model, unsigned workers,
                                            bool keep_nni_shapes) {
    if (tree.unrooted || !supports(model))
        return {};
    const auto &config = *model.impl_;
    // One inside row and one recipient projection per distinct ordered subtree.
    const auto max_rows = tree.nodes.size() / 2 + config.leaf_index.size();
    if (max_rows > Workspace::row_budget / (2 * sizeof(double) * config.n + sizeof(Workspace::Row)))
        return {};
    auto workspace = std::make_unique<Workspace>(tree, model, workers);
    if (!workspace->initialize(keep_nni_shapes))
        return {};
    return std::unique_ptr<SprDtlNeighborhood>(new SprDtlNeighborhood(std::move(workspace)));
}
detail::SprDtlNeighborhood::NniScores detail::SprDtlNeighborhood::score_nni(
    const Tree &tree, const UndatedDtl &model, unsigned workers) {
    TimingScope phase(TimingPhase::dtl_nni_scoring);
    auto neighborhood = make_workspace(tree, model, workers, true);
    return neighborhood ? neighborhood->workspace_->score_nni() : NniScores{};
}
detail::SprDtlNeighborhood::Block detail::SprDtlNeighborhood::score(std::span<const SprMove> moves) {
    try {
        return workspace_->score(moves);
    } catch (const std::bad_alloc &) {
        // Free optional storage before the caller retries this same cursor.
        decltype(workspace_->outside)().swap(workspace_->outside);
        workspace_->graft_weights.reset();
        throw;
    }
}
void detail::SprDtlNeighborhood::prepare_outside(bool allow_weights) {
    try {
        const auto extra = allow_weights ? workspace_->spare_weight_bytes() : std::nullopt;
        workspace_->prepare_outside(extra.value_or(0));
        workspace_->prepare_dots();
        if (extra)
            workspace_->prepare_graft_weights();
        return;
    } catch (const Error &error) {
        if (error.code() != ExitCode::numerical)
            throw;
    } catch (const std::bad_alloc &) {
        // The original traversal needs no reference table.
    }
    decltype(workspace_->outside)().swap(workspace_->outside);
}
std::optional<ReconciliationScore> detail::SprNeighborhoodStream::next(SprMove move, std::size_t remaining) try {
    if (disabled_ || !remaining || CpuBudget::expired())
        return {};
    // A plan can be installed even while reading an already scored block.
    if (workspace_ && MemoryBudget::current()) {
        workspace_->workspace_->team.reset();
        workspace_->workspace_->graft_weights.reset();
        if (workspace_->workspace_->dots)
            workspace_->workspace_->dots->sources.reset();
        if (index_ == moves_.size())
            workspace_->workspace_->dots.reset();
    }
    if (index_ == moves_.size()) {
        const auto disable = [&]() -> std::optional<ReconciliationScore> {
            disabled_ = true;
            workspace_.reset();
            return {};
        };
        if (remaining < 1024)
            return disable();
        std::vector<SprMove> moves;
        // After one complete block on a large (4096+ tip) unrestricted
        // stream, the endpoints suffice to undo a failed refill. Keep
        // the independent trial for cold, planned and scalar paths.
        std::optional<SprCandidates> copy;
        std::optional<SprCandidates::DeferredRollback> rollback;
        if (!moves_.empty() && !MemoryBudget::current() && producer_.prune_scan_size() >= 8191 &&
            producer_.unrestricted_binary())
            rollback.emplace(producer_, moves);
        else
            copy.emplace(producer_);
        auto &trial = copy ? *copy : producer_;
        // Larger refills amortize the anchor solve, changed paths and
        // per-lane tables. Keep the cold block and short allowances small.
        // Rollback is available only on a warm, unrestricted, unplanned scan.
        using Work = SprDtlNeighborhood::Workspace;
        const bool wide = rollback && workspace_ && workspace_->workspace_->repeated_stream &&
                          workspace_->workspace_->wide_blocks() && remaining >= Work::wide_block_size;
        const auto limit = wide ? Work::wide_block_size : std::min(Work::block_size, remaining);
        moves.reserve(limit);
        // Poll after charging moves 1, 257, ... just as in the eager scan.
        for (std::size_t poll = 1; moves.size() < limit; poll += 256) {
            const auto end = std::min(poll, limit);
            const auto begin = moves.size();
            try {
                trial.append_deferred(end - begin, {}, moves);
            } catch (...) {
                // Bulk accounting happens on return. Clade insertion can
                // throw after a prefix has already been generated.
                timing_count(TimingCounter::spr_candidates, moves.size() - begin);
                throw;
            }
            // An unfiltered unrestricted bulk run is short only at EOF.
            // Never enter scalar rollback/materialization during a transaction.
            while (moves.size() < end && copy && trial.next_deferred())
                moves.push_back(trial.move());
            if (moves.size() < poll)
                break;
            if (CpuBudget::expired())
                return {};
        }
        if (moves.size() < 1024)
            return disable();
        // A short wide read can only occur at EOF. Leave the same final
        // sub-1024 placements to the scalar scorer as ordinary refills do.
        // Keep the undo log intact until the score transaction commits.
        const auto tail = wide ? moves.size() % Work::block_size : 0;
        const auto count = moves.size() - (tail < 1024 ? tail : 0);
        SprDtlNeighborhood::Block block;
        try {
            if (!workspace_) {
                workspace_ = SprDtlNeighborhood::make(tree_, model_, requested_);
                // Reserve setup for an unrestricted stream with a budget
                // for at least 32 tree-sized blocks of placements.
                if (workspace_ && remaining / tree_.nodes.size() >= 32 && trial.unrestricted_size())
                    workspace_->prepare_outside(remaining / tree_.nodes.size() >= 128);
            }
            if (workspace_) {
                auto &state = *workspace_->workspace_;
                // Require an allowance for at least two full blocks. Later
                // narrower refills can still use a subset of the team.
                if (!state.repeated_stream && remaining >= 2 * state.block_size && moves.size() == state.block_size &&
                    trial.unrestricted_binary())
                    state.repeated_stream = true;
                block = workspace_->score(std::span(moves).first(count));
            }
        } catch (const Error &error) {
            if (error.code() != ExitCode::numerical)
                throw;
            return disable();
        }
        if (block.values.empty()) {
            if (CpuBudget::expired())
                return {};
            return disable();
        }
        if (block.values.size() != count)
            throw std::logic_error("Incomplete SPR score block");
        if (copy)
            producer_ = std::move(*copy);
        else
            rollback->commit();
        moves.resize(count);
        workers_ = std::max(workers_, block.workers);
        moves_ = std::move(moves);
        block_ = std::move(block);
        index_ = 0;
    }
    const auto expected = moves_[index_];
    if (move.pruned != expected.pruned || move.target != expected.target)
        throw std::logic_error("SPR score and search cursors differ");
    const double value = block_.values[index_++];
    if (!std::isfinite(value))
        return {};
    return ReconciliationScore{value - block_.ascertainment, block_.ascertainment, value, 0};
} catch (const std::bad_alloc &) {
    // A warm refill can also fail while copying the cursor, before score().
    if (workspace_)
        workspace_->workspace_->dots.reset();
    throw;
}

// Only the combinatorics of these joins are invariant in eta. Keep a
// distinct row for each ordered raw pair, and a different row for F.
// The factor for the virtual clade in a rotation need not equal the
// factor for either observed child.
struct detail::RootEtaPlan::Workspace {
    using Model=UndatedDtl::Impl;
    using Id=std::uint32_t;
    struct Row {
        Inside inside;
        NodeId lca;
        bool constant;
        bool keyed;
    };
    struct Step {
        Id out;
        Id left,right;
        double factor;
        bool direct;
    };
    struct Mixture {
        Id out,base;
        std::array<Id,4> terms{};
        std::array<unsigned,4> denominators{};
        unsigned size=0;
        std::size_t end=0;
    };
    const UndatedDtl& model;
    const Model& p;
    const CandidateTreeView view;
    std::vector<Row> rows;
    std::vector<Step> joins;
    std::vector<Mixture> mixtures;
    Id root=0;
    bool initialized=false;
    std::array<std::optional<ReconciliationScore>,2> endpoints;
    bool scalar_zero=false;
    struct Full {};

    Workspace(const UndatedDtl& backend,const RootCandidates& roots):
        model(backend),p(*backend.impl_),view(roots.view()) {}

    // A repeated F still borrows a direction. Its parent can also
    // demand grandchildren that the hit skipped. Replay those requests
    // in scalar order, keeping physical nodes separate from mapped rows.
    template<class Matches>
    bool certify_repeats(const Tree& tree,const std::vector<Id>& values,
                         const std::vector<std::size_t>& text,Matches matches) {
        const auto n=tree.nodes.size();
        const auto fifo=RootCacheLimits{}.entries;
        const auto zero=InsideCacheLimits{}.entries;
        // Preflight the zero LRU by charging even duplicate F entries.
        // A zero join retains the capacity of B, not the copied F counts.
        std::size_t bytes=0;
        for(NodeId i=0;i<n;++i) {
            const auto& row=rows[values[i]];
            bytes+=text[i]+Model::inside_bytes(row.inside)+160;
            if(!tree.nodes[i].leaf()) bytes+=p.leaf_index.size()*sizeof(unsigned);
        }
        if(bytes>InsideCacheLimits{}.bytes) return false;

        std::vector<std::size_t> suffix(n,n);
        for(bool positive:{true,false}) {
            // The entire positive column fits. At zero there are no raw
            // entries. Each access moves the mapped key to the LRU tail.
            std::vector<unsigned char> memo(n);
            std::vector<Id> directions;
            directions.reserve(n);
            // Intrusive list with a sentinel. Index zero is also the
            // "absent" link. Numeric row indices start at zero.
            struct Link {Id next=0,prev=0;};
            std::vector<Link> lru(rows.size()+2);
            constexpr Id end=1;
            lru[end]={end,end};
            std::size_t used=0;
            const auto unlink=[&](Id key) {
                const auto link=lru[key];
                lru[link.prev].next=link.next;
                lru[link.next].prev=link.prev;
                lru[key]={};
            };
            const auto visit=[&](auto&& self,NodeId id,unsigned depth)->bool {
                if(memo[id]) return true;
                if(depth>256) return false;
                memo[id]=1;
                const auto& c=tree.nodes[id].children;
                const Id key=values[id]+2;
                if(lru[key].next) unlink(key);
                else {
                    if(!c.empty()) {
                        if(!matches(id)) {
                            if(positive) return false;
                            scalar_zero=true;
                        }
                        for(auto child:c) if(!self(self,child,depth+1)) return false;
                        if(positive) for(auto child:c)
                            for(auto g:tree.nodes[child].children)
                                if(!self(self,g,depth+1)) return false;
                    }
                    if(!positive && used==zero) unlink(lru[end].next);
                    else ++used;
                }
                const auto tail=lru[end].prev;
                lru[key]={end,tail};
                lru[tail].next=lru[end].prev=key;
                if(id!=tree.root) directions.push_back(static_cast<Id>(id));
                return true;
            };
            if(!visit(visit,tree.root,0)) return false;

            // Fresh eta keys force every internal direction to be stored.
            // Leaves use key zero and might be resident. Bound their number
            // in any FIFO suffix, including one spanning a root change.
            constexpr std::size_t margin=16;
            const auto leaf_limit=fifo/2+margin;
            std::size_t leaves=0,internal=0;
            for(auto it=directions.rbegin();it!=directions.rend();++it) {
                if(tree.nodes[*it].leaf()) {
                    ++leaves;
                    if(positive) suffix[*it]=internal;
                } else ++internal;
                if(leaves>internal+2*margin) return false;
            }
            if(positive) {
                if(directions.size()<fifo+leaf_limit) return false;
                // After j requests, h old leaf hits leave at most
                // min(leaf_limit-h, fifo-j+h) possible later hits. Bound
                // that minimum by the average. A missing leaf direction
                // still has the same numerical value as a retained one.
                const auto total=fifo+leaf_limit;
                for(std::size_t j=0;j<directions.size();++j) {
                    const auto i=directions[j];
                    if(!tree.nodes[i].leaf()) continue;
                    const auto after=directions.size()-j-1;
                    const auto hits=std::min(leaf_limit,(total-std::min(j+1,total))/2);
                    suffix[i]=std::max(suffix[i],after-std::min(after,hits));
                }
            } else {
                // Zero may follow a positive endpoint immediately before
                // Brent requests it again. Count only guaranteed inserts.
                std::size_t stores=0;
                for(auto i:directions)
                    if(!tree.nodes[i].leaf() || stores+suffix[i]>=fifo) ++stores;
                if(stores<fifo) return false;
            }
        }
        return true;
    }

    bool build() {
        const auto& tree=view.tree();
        const auto n=tree.nodes.size();
        const auto limit=InsideCacheLimits{}.bytes;
        // One F per node and at most five raw joins per tip in total
        // (one direct per fork, four per internal child). Include both
        // temporary indices, their buckets and the construction traversal.
        const auto forks=n/2,max_joins=5*forks;
        const auto fixed=(n+max_joins)*(sizeof(Row)+112)+max_joins*sizeof(Step)+
            forks*sizeof(Mixture)+n*128;
        // Earlier scalar fallbacks may already own part of this allowance.
        if(fixed>=limit || p.cache_stats.bytes>=limit-fixed) return false;
        std::size_t spare=limit-fixed-p.cache_stats.bytes;
        rows.reserve(n+max_joins);
        joins.reserve(max_joins);
        mixtures.reserve(forks);
        struct Work {
            std::size_t entries=0,bytes=0;
            void include(Work other) {
                entries=std::max(entries,other.entries);
                bytes=std::max(bytes,other.bytes);
            }
        };
        struct Clade {
            Id out,first;
            std::size_t position;
            Work start;
            bool reordered=false;
        };
        std::unordered_map<Model::Pair,Clade,Model::TokenHash> shapes;
        std::unordered_map<Model::Pair,Id,Model::TokenHash> raw;
        shapes.reserve(forks);
        raw.reserve(max_joins);
        std::vector<Id> tips(p.leaf_index.size(),0),values(n);
        std::vector<std::pair<Id,double>> scales;
        // Even constant cherries have eta keys in the default scalar LRU.
        // Count those keys separately from numeric dependence on eta.
        std::size_t keyed=0,internal_edges=0,charge=0;
        std::vector<std::size_t> text(n);
        const auto append=[&](Inside inside,NodeId lca,bool constant,bool eta_key) {
            const auto id=static_cast<Id>(rows.size());
            inside.values.resize(p.context->depth[lca]+1);
            const auto bytes=inside.values.capacity()*sizeof(double)+inside.counts.capacity()*sizeof(unsigned)+32;
            if(bytes>spare) throw Full{};
            spare-=bytes;
            rows.push_back({std::move(inside),lca,constant,eta_key});
            // Key or decimal eta, plus the scalar LRU metadata charge.
            charge+=Model::inside_bytes(rows.back().inside)+160;
            if(eta_key) ++keyed;
            return id;
        };
        const auto join=[&](Id a,Id b,bool direct) {
            const auto [it,added]=raw.emplace(Model::Pair{a,b},static_cast<Id>(joins.size()));
            if(!added) {
                if(direct) joins[it->second].direct=true;
                return joins[it->second].out;
            }
            const auto& u=rows[a];
            const auto& v=rows[b];
            Inside joined;
            // All construction scales are zero, including observations.
            const auto factor=p.combine_compact_counts(joined,u.inside,v.inside);
            const auto id=append(std::move(joined),p.context->lca(u.lca,v.lca),
                                 u.constant && v.constant,u.keyed || v.keyed);
            joins.push_back({id,a,b,factor,direct});
            return id;
        };
        // A cache miss on a distant copy of an unordered mapped clade
        // can encounter the opposite child or rotation order. Check both
        // sizes of the scalar cache before folding such copies.
        const auto same_order=[&](NodeId a,NodeId b) {
            for(unsigned i=0;i<2;++i) {
                const auto x=tree.nodes[a].children[i],y=tree.nodes[b].children[i];
                if(values[x]!=values[y]) return false;
                if(!tree.nodes[x].leaf() &&
                   values[tree.nodes[x].children[0]]!=values[tree.nodes[y].children[0]]) return false;
            }
            return true;
        };
        // Bound LRU traffic between occurrences even when the entire
        // positive column would not fit. Charge every possible access.
        // A cached left child can postpone its grandchildren until after
        // the right subtree. Bound work shifted across the start by the
        // pending left subtrees on any one path. Extend the end only for
        // forks that could defer a reordered occurrence.
        struct Subtree {
            Work work,pending;
            std::size_t counts=0;
            bool repeat=false,reordered=false;
        };
        std::vector<Subtree> subtrees(n);
        const auto depth=*std::max_element(p.context->depth.begin(),p.context->depth.end());
        const auto row_bytes=512+(depth+1)*sizeof(double);
        Work total,between,delay;
        std::size_t position=0,span=0;
        for(auto id:postorder(tree)) {
            ++position;
            const auto& node=tree.nodes[id];
            if(node.leaf()) {
                const auto mapped=p.leaf_index.at(p.mapping.at(node.label));
                text[id]=p.leaf_shapes[mapped]->text_bytes;
                const auto bytes=text[id]+row_bytes+2*sizeof(unsigned);
                subtrees[id]={{1,bytes},{},2};
                ++total.entries;
                total.bytes+=bytes;
                auto& tip=tips[mapped];
                if(!tip) {
                    charge+=text[id];
                    const auto lca=p.context->leaf_nodes[mapped];
                    auto leaf=p.ancestor_leaf(lca,static_cast<unsigned>(mapped));
                    scales.emplace_back(static_cast<Id>(rows.size()),leaf.log_scale);
                    leaf.log_scale=0.;
                    tip=append(std::move(leaf),lca,true,false)+1;
                }
                values[id]=tip-1;
                continue;
            }
            text[id]=text[node.children[0]]+text[node.children[1]]+3;
            const auto& left=subtrees[node.children[0]];
            const auto& right=subtrees[node.children[1]];
            auto& subtree=subtrees[id];
            subtree.counts=std::min(left.counts+right.counts,p.leaf_index.size());
            // One F, one direct B and four B per internal child.
            const auto entries=2U+4U*(!tree.nodes[node.children[0]].leaf()+
                                      !tree.nodes[node.children[1]].leaf());
            const auto bytes=text[id]+entries*(row_bytes+subtree.counts*sizeof(unsigned));
            subtree.work={left.work.entries+right.work.entries+entries,
                          left.work.bytes+right.work.bytes+bytes};
            subtree.reordered=left.reordered || right.reordered;
            subtree.pending=right.pending;
            if(left.repeat) {
                subtree.pending.entries+=left.work.entries;
                subtree.pending.bytes+=left.work.bytes;
                if(left.reordered) delay.include(subtree.work);
            }
            subtree.pending.include(left.pending);
            total.entries+=entries;
            total.bytes+=bytes;
            const auto l=values[node.children[0]],r=values[node.children[1]];
            // As in prepare_inside, the clade key is unordered. Execute
            // the first occurrence in the actual child order.
            const auto [it,added]=shapes.try_emplace(Model::Pair{std::min(l,r),std::max(l,r)},
                Clade{0,static_cast<Id>(id),position,total});
            auto& clade=it->second;
            if(!added) {
                if(!same_order(clade.first,id)) clade.reordered=true;
                subtree.repeat=true;
                if(clade.reordered) {
                    subtree.reordered=true;
                    span=std::max(span,position-clade.position+1);
                    between.include({total.entries-clade.start.entries+1,
                                     total.bytes-clade.start.bytes+bytes});
                }
                values[id]=clade.out;
                continue;
            }
            charge+=text[id];
            Mixture mix;
            mix.base=join(l,r,true);
            for(unsigned side=0;side<2;++side) {
                const auto& children=tree.nodes[node.children[side]].children;
                if(children.empty()) continue;
                ++internal_edges;
                const auto other=values[node.children[1-side]];
                for(unsigned first=0;first<2;++first) {
                    const auto rest=children[1-first];
                    const auto pair=join(values[children[first]],other,false);
                    mix.terms[mix.size]=join(pair,values[rest],false);
                    mix.denominators[mix.size++]=tree.nodes[rest].leaf()?2:4;
                }
            }
            Inside f;
            f.counts=rows[mix.base].inside.counts;
            mix.out=append(std::move(f),rows[mix.base].lca,!mix.size,true);
            mix.end=joins.size();
            mixtures.push_back(mix);
            values[id]=clade.out=mix.out;
        }
        // On repeated shapes with different operand order require enough
        // distinct work for a fresh trial to turn over the direction FIFO
        // and the zero LRU, and two fresh trials to fill the positive LRU.
        // Every internal child of a distinct F needs its own direction.
        if(span) {
            if(shapes.size()<InsideCacheLimits{}.entries || keyed<n) return false;
            if(internal_edges<RootCacheLimits{}.entries) {
                // The inexpensive bound counted only the internal children
                // of distinct mapped forks. Certify the actual traversal
                // before admitting a less diverse column.
                if(rows.size()>2*n || charge>limit || spare<n*64+rows.size()*2*sizeof(Id)) return false;
                const auto matches=[&](NodeId id) {
                    const auto& c=tree.nodes[id].children;
                    const auto a=values[c[0]],b=values[c[1]];
                    return same_order(shapes.at({std::min(a,b),std::max(a,b)}).first,id);
                };
                if(!certify_repeats(tree,values,text,matches)) return false;
            }
            const auto pending=subtrees[tree.root].pending;
            const bool local=between.entries+pending.entries+delay.entries<=2*n &&
                             between.bytes+pending.bytes+delay.bytes<=limit;
            if(!local && (rows.size()>2*n || charge>limit)) return false;
            // The zero endpoint has a much smaller entry limit. Preserve
            // scalar eviction order when the span may exhaust it.
            if(span>InsideCacheLimits{}.entries || span>limit/(text[tree.root]+row_bytes+p.leaf_index.size()*sizeof(unsigned)))
                scalar_zero=true;
        }
        for(const auto& [id,scale]:scales) rows[id].inside.log_scale=scale;
        root=values[tree.root];
        return true;
    }

    ReconciliationScore score(double eta) {
        (void)view.tree(); // Reject reuse after any cursor edit.
        // Brent asks for both endpoints again. The optimizer still
        // polls, charges and applies its own prior on every trial.
        const bool endpoint=eta==0. || eta==1.;
        const unsigned index=eta==1.;
        if(endpoint && endpoints[index]) {
            TimingScope timing(TimingPhase::reconciliation_evaluate);
            auto cached=*endpoints[index];
            cached.bilinear_operations=0;
            return cached;
        }
        if(eta==0. && scalar_zero) {
            auto worker=model.with_parameters(p.parameters);
            auto result=worker->evaluate(view,eta);
            endpoints[index]=result;
            return result;
        }
        TimingScope timing(TimingPhase::reconciliation_evaluate);
        TimingScope recur(TimingPhase::dtl_inside_recur);
        std::size_t next=0,operations=0;
        for(const auto& mix:mixtures) {
            while(next<mix.end) {
                const auto& step=joins[next++];
                auto& out=rows[step.out];
                if((eta==0. && !step.direct) || (initialized && out.constant)) continue;
                const auto& u=rows[step.left];
                const auto& v=rows[step.right];
                out.inside.log_scale=u.inside.log_scale+v.inside.log_scale+step.factor;
                // Both operands have every ancestor of their LCA. Above
                // that LCA they occupy the same child, so both split
                // products are zero. Keep the original solve and residual.
                p.solve_ancestors(out.inside,out.lca,[&](NodeId id) {
                    const auto depth=p.context->depth[id];
                    double source=2*p.pd[id]*u.inside.values[depth]*v.inside.values[depth];
                    if(id==out.lca) {
                        const auto lc=p.context->left_child[id],rc=p.context->right_child[id];
                        if(lc!=p.n) {
                            const Model::AncestorRow a{u.inside,u.lca},b{v.inside,v.lca};
                            source+=p.ps[id]*(p.ancestor_value(a,lc)*p.ancestor_value(b,rc)+
                                              p.ancestor_value(b,lc)*p.ancestor_value(a,rc));
                        }
                    }
                    return source;
                });
                ++operations;
            }
            auto& out=rows[mix.out];
            if(initialized && out.constant) continue;
            const auto& base=rows[mix.base].inside;
            if(eta==0.) {
                out.inside.values=base.values;
                out.inside.log_scale=base.log_scale;
            } else {
                std::array<std::pair<double,const Inside*>,5> terms;
                terms[0]={mix.size?1-eta:1,&base};
                for(unsigned j=0;j<mix.size;++j)
                    terms[1+j]={eta/mix.denominators[j],&rows[mix.terms[j]].inside};
                Model::mix_ancestors(out.inside,std::span(terms).first(mix.size+1));
            }
        }
        if(eta>0.) initialized=true;
        timing_count(TimingCounter::dtl_joins,operations);
        p.cache_stats.joins+=operations;
        const auto& f=rows[root];
        const double value=p.ancestor_log_probability({f.inside,f.lca});
        const double correction=p.ascertainment?-std::log(p.z):0.;
        ReconciliationScore result{value,correction,value+correction,operations};
        if(endpoint) endpoints[index]=result;
        return result;
    }
};

detail::RootEtaPlan::RootEtaPlan(const UndatedDtl& model,const RootCandidates& roots):
    workspace_(std::make_unique<Workspace>(model,roots)) {}
detail::RootEtaPlan::~RootEtaPlan()=default;

std::unique_ptr<detail::RootEtaPlan> detail::RootEtaPlan::make(
    const UndatedDtl& model,const RootCandidates& roots) {
    const auto& p=*model.impl_;
    const auto n=roots.tree().nodes.size();
    const auto inside=InsideCacheBudget::current();
    const auto cache=RootCacheBudget::current_for(&model);
    if(!model.supports_zero_transfer_root_workers() || !(p.parameters.loss>0.) ||
       !p.root_reuse || !p.active_root_eta_profile || n<16383 || n>32767 ||
       inside.bytes!=InsideCacheLimits{}.bytes || inside.entries!=InsideCacheLimits{}.entries ||
       cache.bytes!=RootCacheLimits{}.bytes || cache.entries!=RootCacheLimits{}.entries ||
       detail::CpuBudget::cpu_limited() || std::fegetround()!=FE_TONEAREST) return {};
    try {
        TimingScope timing(TimingPhase::dtl_inside_prepare);
        auto plan=std::unique_ptr<RootEtaPlan>(new RootEtaPlan(model,roots));
        if(plan->workspace_->build()) return plan;
    } catch(const Workspace::Full&) {
        return {};
    } catch(const std::bad_alloc&) {
        // The original profile and its bounded caches are still available.
    }
    return {};
}

ReconciliationScore detail::RootEtaPlan::score(double eta) {
    if(!(eta>=0. && eta<=1.)) invalid("X1 eta must be in [0,1]");
    return workspace_->score(eta);
}

struct UndatedDtl::RootWindow {
    struct Row {std::size_t id; Inside value;};
    std::unordered_map<Impl::Pair,Row,Impl::TokenHash> rows;
    double eta=0.;
    std::size_t begin=0,end=0;
    std::vector<Inside> observations;
    // Species and interned rows use the same one-based tokens as the joins.
    std::vector<std::vector<double>> means;
    std::vector<std::unique_ptr<UndatedDtl>> lanes;
};
std::size_t UndatedDtl::working_memory_bytes() const {
    const auto& p=*impl_;std::size_t bytes=sizeof(Impl)+p.cache_stats.bytes+p.direction_bytes;
    if(p.proposal_window) {
        const auto& window=*p.proposal_window;
        bytes+=sizeof(window)+window.observations.capacity()*sizeof(Inside)+
            window.rows.bucket_count()*sizeof(void*)+window.lanes.capacity()*sizeof(std::unique_ptr<UndatedDtl>);
        const auto storage=[](const Inside& row) {
            return row.values.capacity()*sizeof(double)+row.counts.capacity()*sizeof(unsigned);
        };
        for(const auto& row:window.observations) bytes+=storage(row);
        bytes+=window.means.capacity()*sizeof(std::vector<double>);
        for(const auto& row:window.means) bytes+=row.capacity()*sizeof(double);
        for(const auto& entry:window.rows) bytes+=sizeof(entry)+32+storage(entry.second.value);
        for(const auto& lane:window.lanes) bytes+=lane->working_memory_bytes();
    }
    bytes+=p.quick_spr_states.capacity()*sizeof(NodeId);
    if(p.spr_gap) bytes+=(p.spr_gap->frontier.capacity()+p.spr_gap->pending.capacity())*sizeof(NodeId)
                        +p.spr_gap->marks.capacity()*sizeof(std::uint64_t);
    bytes+=p.root_species.capacity()*sizeof(std::size_t)+p.root_layout.capacity()*sizeof(std::vector<NodeId>);
    for(const auto& edges:p.root_layout) bytes+=edges.capacity()*sizeof(NodeId);
    for(const auto* v:std::array<const std::vector<double>*,15>{&p.ps,&p.pd,&p.pt,&p.pl,&p.e,&p.e_ext,&p.certificate,&p.dense_system,&p.diagonal,&p.left,&p.right,&p.solve_next,&p.solve_means,&p.join_means_left,&p.join_means_right}) bytes+=v->capacity()*sizeof(double);
    bytes+=(p.subtree.capacity()+p.ancestors.capacity()+p.incomparable.capacity())*sizeof(long double)+p.exception_rows.capacity()*sizeof(std::size_t);
    bytes+=(p.shapes.bucket_count()+p.compact_cache.bucket_count()+p.compact_raw.bucket_count())*sizeof(void*);
    if(p.positive_recipients) bytes+=p.positive_recipients->working_memory_bytes();
    bytes+=p.recent_means.capacity()*sizeof(Impl::MeanSlot);
    for(const auto& slot:p.recent_means) bytes+=slot.means.capacity()*sizeof(double);
    if(p.candidate_means) bytes+=Impl::CandidateMeans::bytes(p.n);
    bytes+=p.leaf_observations.capacity()*sizeof(Inside);
    for(const auto& row:p.leaf_observations)
        bytes+=row.values.capacity()*sizeof(double)+row.counts.capacity()*sizeof(unsigned);
    if(p.paired_recipients) bytes+=p.paired_recipients->working_memory_bytes();
    if(p.solver) bytes+=p.solver->working_memory_bytes();
    if(p.tree_solver) bytes+=p.tree_solver->working_memory_bytes();
    bytes+=p.evaluation_values.capacity()*sizeof(Impl::Value)+p.evaluation_touched.capacity()*sizeof(NodeId);
    bytes+=p.dependencies.capacity()*sizeof(Impl::Dependency)+p.plan.capacity()*sizeof(Impl::ShapePtr)+p.plan_order.capacity()*sizeof(NodeId)+p.leaf_shapes.capacity()*sizeof(Impl::ShapePtr);
    bytes+=p.leaf_shapes.size()*(sizeof(Impl::Shape)+32)+p.shapes.size()*(sizeof(Impl::Shape)+128);
    return bytes;
}
const std::vector<double>& UndatedDtl::extinction() const {return impl_->e;}
const std::vector<double>& UndatedDtl::biological_extinction() const {return impl_->e_ext;}
double UndatedDtl::ascertainment_probability() const {return impl_->z;}
double UndatedDtl::extinction_residual() const {return impl_->residual;}
double UndatedDtl::finite_process_bound() const {return impl_->finite_bound;}
LinearSolverStatistics UndatedDtl::linear_solver_statistics() const {auto s=impl_->statistics;s.contraction_bound=impl_->hidden_bound;return s;}
Inside UndatedDtl::leaf(const std::string& gene) const {
    return leaf_impl(gene,CopyCountStorage::dense);
}
Inside UndatedDtl::leaf_impl(const std::string& gene,CopyCountStorage counts) const {
    const auto& p=*impl_;
    Inside result;
    const auto& species=p.mapping.at(gene);
    const auto index=p.leaf_index.at(species);
    if(counts==CopyCountStorage::compact) result.counts={static_cast<unsigned>(index),1};
    else {
        result.counts.assign(p.leaf_index.size(),0);
        result.counts[index]=1;
    }
    std::vector<double> source(p.n,0);for(std::size_t i=0;i<p.n;++i) if(p.species.nodes[i].leaf()&&p.species.nodes[i].label==species) source[i]=p.ps[i]*p.rho[i];
    result.values=p.solve(std::move(source));normalize(result);return result;
}
Inside UndatedDtl::join(const Inside& u,const Inside& v) const {
    return join_impl(u,v,false);
}
template<bool UseProjections>
Inside UndatedDtl::join_impl(const Inside& u,const Inside& v,bool skip_recipient_means,CopyCountStorage counts,
                             std::uint64_t left_token,std::uint64_t right_token,
                             RecipientProjection left,RecipientProjection right) const {
    Inside result;
    Impl::join_into<UseProjections>(*impl_,result,u,v,skip_recipient_means,counts,left_token,right_token,left,right);
    return result;
}
template<bool UseProjections,bool Planned>
void UndatedDtl::Impl::join_into(const Impl& p,Inside& result,const Inside& u,const Inside& v,
                                 bool skip_recipient_means,CopyCountStorage counts,
                                 std::uint64_t left_token,std::uint64_t right_token,
                                 RecipientProjection left,RecipientProjection right,double factor) {
    if constexpr (Planned) result.log_scale=u.log_scale+v.log_scale+factor;
    else result.log_scale=counts==CopyCountStorage::compact
        ? p.combine_compact_counts(result,u,v) : p.combine_counts(result,u,v);
    // Both loops assign every RHS entry before accumulating speciation terms.
    auto source=std::move(result.values);
    source.resize(p.n);
    std::vector<double> um_storage,vm_storage;
    auto& um=p.optimized?p.join_means_left:um_storage;auto& vm=p.optimized?p.join_means_right:vm_storage;
    // Only normalized internal operands take the zero-transfer shortcut.
    // The independent reference, public join and transfer derivative keep the full operator.
    std::span<const double> left_means,right_means;
    if(!skip_recipient_means) {
        if(left_token && right_token && p.n>=63 && p.n<511) {
            std::tie(left_means,right_means)=p.projected_pair_means(u.values,v.values,left_token,right_token);
        } else if(left_token && right_token) {
            left_means=p.projected_means(u.values,left_token);
            if(left_token!=right_token && left_token%Impl::mean_slots==right_token%Impl::mean_slots) {
                // Preserve the left operand when the two tokens select one slot.
                p.recipient_means(v.values,vm);
                right_means=vm;
            } else right_means=p.projected_means(v.values,right_token);
        } else if constexpr (UseProjections) {
            auto& left_output=left.output?*left.output:um;
            // Both lanes can refer to one F token. The fused API requires
            // distinct output vectors even when its inputs are identical.
            auto& right_output=right.output&&(right.output!=left.output||right.held)?*right.output:vm;
            if(!left.held&&!right.held) p.recipient_pair_means(u.values,v.values,left_output,right_output);
            else {
                if(!left.held) p.recipient_means(u.values,left_output);
                if(!right.held) p.recipient_means(v.values,right_output);
            }
            left_means=left_output;
            right_means=right_output;
        } else {
            p.recipient_pair_means(u.values,v.values,um,vm);
            left_means=um;
            right_means=vm;
        }
    }
    if(skip_recipient_means || (p.optimized && p.context->unique_postorder)) {
        // Compute independent row products in a contiguous pass. Add the
        // speciation term last, once per fork in the checked layout.
        if(skip_recipient_means) {
            for(std::size_t i=0;i<p.n;++i) source[i]=2*p.pd[i]*u.values[i]*v.values[i];
        } else {
            for(std::size_t i=0;i<p.n;++i)
                source[i]=2*p.pd[i]*u.values[i]*v.values[i]+p.pt[i]*(u.values[i]*right_means[i]+v.values[i]*left_means[i]);
        }
        for(const auto& f:p.context->forks)
            source[f.id]+=p.ps[f.id]*(u.values[f.left]*v.values[f.right]+v.values[f.left]*u.values[f.right]);
    } else {
        for(std::size_t i=0;i<p.n;++i) {
            source[i]=2*p.pd[i]*u.values[i]*v.values[i]+p.pt[i]*(u.values[i]*right_means[i]+v.values[i]*left_means[i]);
            const auto& c=p.species.nodes[i].children;
            if(!c.empty()) source[i]+=p.ps[i]*(u.values[c[0]]*v.values[c[1]]+v.values[c[0]]*u.values[c[1]]);
        }
    }
    result.values=p.solve(std::move(source));normalize(result);
}
// Fixed-tree positive-transfer profile. The numerical graph is ordered,
// even though the scalar LRU indexes F by unordered mapped shape. Replay
// its visits on a private copy before scheduling independent operations.
struct detail::TransferHandoff::Workspace {
    using Model=UndatedDtl::Impl;
    using Id=std::size_t;
    static constexpr Id none=std::numeric_limits<Id>::max();
    static constexpr unsigned width=8;
    struct Full {};
    struct Storage {
        Inside inside;
        std::vector<double> means;
    };
    struct Row {
        Inside labels;
        Storage* storage=nullptr;
        bool project=false,constant=false,ready=false,scheduled=false;
        Id level=0,last=0;
        // A raw join has two arguments. A mixture owns one direct raw
        // join and up to four rotations in scalar accumulation order.
        Id left=none,right=none;
        double factor=0;
        std::array<Id,5> terms{};
        std::array<unsigned,4> divisor{};
        unsigned size=0;
        NodeId leaf=none;
    };
    const Tree& tree;
    const UndatedDtl& model;
    const Model& p;
    std::array<std::unique_ptr<UndatedDtl>,width> lanes;
    std::vector<Row> rows;
    std::deque<Storage> retained,scratch;
    std::vector<Id> leaves;
    std::unordered_map<Model::Pair,Id,Model::TokenHash> raw;
    std::map<std::array<Id,5>,Id> mixtures;
    std::vector<std::vector<Id>> levels;
    std::size_t bytes=0;

    Id rate_root=none;
    Workspace(const Tree& input,const UndatedDtl& backend,bool cold=false):
        tree(input),model(backend),p(*backend.impl_),leaves(p.leaf_index.size(),none) {
        if(!cold) for(auto& lane:lanes) lane=model.with_parameters(p.parameters);
    }

    void charge(std::size_t amount) {
        // Bound even profiles with little repetition. This allowance is
        // separate from the scalar cache and disabled under a memory cap.
        constexpr std::size_t limit=896ULL*1024*1024;
        if(amount>limit-bytes) throw Full{};
        bytes+=amount;
    }
    Id append() {
        charge(2*sizeof(Row)+256);
        rows.emplace_back();
        return rows.size()-1;
    }
    Id schedule(Id id) {
        auto& row=rows[id];
        if(!row.scheduled) {
            if(levels.size()<=row.level) levels.resize(row.level+1);
            levels[row.level].push_back(id);
            row.scheduled=true;
        }
        return id;
    }
    Id observation(NodeId node,Id index) {
        auto& id=leaves[index];
        if(id==none) {
            id=append();
            auto& r=rows[id];
            r.constant=true;
            r.leaf=node;
            r.labels.counts={static_cast<unsigned>(index),1};
        }
        return schedule(id);
    }
    Id join(Id a,Id b) {
        auto& id=raw[{a,b}];
        // The first row is always a leaf, so zero denotes a new join.
        if(!id) {
            id=append();
            auto& out=rows[id];
            out.left=a;
            out.right=b;
            out.constant=rows[a].constant && rows[b].constant;
            out.level=1+std::max(rows[a].level,rows[b].level);
            // Label-only rows always have log scale zero. Virtual clades
            // get their own factorial correction, just like direct joins.
            out.factor=p.combine_compact_counts(out.labels,rows[a].labels,rows[b].labels);
            charge(out.labels.counts.capacity()*sizeof(unsigned));
            rows[a].project=rows[b].project=true;
        }
        return schedule(id);
    }
    Id mix(NodeId node,const std::vector<Id>& f) {
        const auto& c=tree.nodes[node].children;
        std::array<Id,5> terms{};
        std::array<unsigned,4> divisor{};
        terms[0]=join(f[c[0]],f[c[1]]);
        unsigned size=1;
        for(unsigned side=0;side<2;++side) {
            const auto& children=tree.nodes[c[side]].children;
            if(children.empty()) continue;
            for(unsigned first=0;first<2;++first) {
                const auto rest=children[1-first];
                const auto pair=join(f[children[first]],f[c[1-side]]);
                divisor[size-1]=tree.nodes[rest].leaf()?2:4;
                terms[size++]=join(pair,f[rest]);
            }
        }
        // Each outer raw key includes the remaining F operand, so its
        // leaf status (and thus the denominator) is fixed by the key.
        auto& id=mixtures[terms];
        if(!id) {
            id=append();
            auto& out=rows[id];
            out.terms=terms;
            out.size=size;
            out.divisor=divisor;
            out.constant=size==1;
            out.labels.counts=rows[terms[0]].labels.counts;
            charge(out.labels.counts.capacity()*sizeof(unsigned));
            for(unsigned i=0;i<size;++i) out.level=std::max(out.level,rows[terms[i]].level+1);
        }
        return schedule(id);
    }

    // The caller has just scored zero and pinned the physical plan. Only
    // deep F entries are inserted at positive eta. Old leaf hits still
    // touch the LRU. A repeated F can skip its children, but a rotation
    // through that hit may request them later in a different order.
    Id prepare(Model& shadow,std::uint64_t bits,std::unordered_map<std::uint64_t,Id>& owners) {
        shadow.use_lru=true;
        shadow.compact_cache=p.compact_cache;
        shadow.cache_lru=p.cache_lru;
        shadow.cache_stats=p.cache_stats;
        for(auto it=shadow.cache_lru.begin();it!=shadow.cache_lru.end();++it)
            shadow.compact_cache.at(it->key).position=it;
        for(auto& level:levels) level.clear();
        for(auto& row:rows) row.scheduled=false;
        const auto suffix=std::to_string(bits).size()+1;
        std::vector<Id> f(tree.nodes.size(),none);
        const auto visit=[&](auto&& self,NodeId id,unsigned depth)->void {
            if(f[id]!=none) return;
            if(depth>256) throw Full{};
            const auto& node=tree.nodes[id];
            const auto& shape=p.plan[id];
            const Model::Pair key{node.leaf()?0:bits,shape->token};
            const auto hit=shadow.compact_cache.find(key);
            if(hit!=shadow.compact_cache.end()) {
                shadow.touch_cache(hit->second.position);
                f[id]=node.leaf()?observation(id,p.dependencies[id].species):owners.at(shape->token);
                ++shadow.cache_stats.subtree_hits;
                return;
            }
            if(node.leaf()) {
                f[id]=observation(id,p.dependencies[id].species);
                return;
            }
            for(auto child:node.children) self(self,child,depth+1);
            for(auto child:node.children)
                for(auto g:tree.nodes[child].children) self(self,g,depth+1);
            f[id]=mix(id,f);
            if(Model::bounded_height(*shape,4)<4) return;
            // Charge the scalar dense representation, even though this
            // graph uses compact ordered counts for its label factors.
            const auto cost=sizeof(Model::CachedInside)+64+leaves.size()*sizeof(unsigned)+
                p.n*sizeof(double)+shape->text_bytes+suffix+128;
            shadow.reserve_cache(cost,{});
            if(cost>InsideCacheLimits{}.bytes) return;
            owners[shape->token]=f[id];
            auto& entry=shadow.compact_cache[key];
            entry.shape=shape;
            shadow.cache_stats.bytes+=cost;
            shadow.remember_cache(false,key,cost,entry.position);
        };
        visit(visit,tree.root,0);
        return f[tree.root];
    }

    // Retain constants and F rows for the next trial or the scalar LRU.
    // A variable raw B is dead after the last level that consumes it.
    // Allocate slots before launching workers and reuse only between levels.
    void allocate() {
        std::vector<std::vector<Storage*>> release(levels.size());
        for(const auto& level:levels) for(auto i:level) {
            const auto& r=rows[i];
            if(r.size) {
                for(unsigned j=0;j<r.size;++j) rows[r.terms[j]].last=r.level;
            } else if(r.left!=none) rows[r.left].last=rows[r.right].last=r.level;
        }
        std::vector<Storage*> available;
        for(auto& slot:scratch) available.push_back(&slot);
        for(Id level=0;level<levels.size();++level) {
            for(auto i:levels[level]) {
                auto& row=rows[i];
                if(row.constant || row.size) {
                    if(!row.storage) {
                        charge(sizeof(Storage)+2*p.n*sizeof(double));
                        row.storage=&retained.emplace_back();
                    }
                } else {
                    if(available.empty()) {
                        charge(sizeof(Storage)+2*p.n*sizeof(double));
                        available.push_back(&scratch.emplace_back());
                    }
                    row.storage=available.back();
                    available.pop_back();
                    release[row.last].push_back(row.storage);
                }
            }
            available.insert(available.end(),release[level].begin(),release[level].end());
        }
    }
    void evaluate(UndatedDtl& lane,Id id,double eta) {
        auto& r=rows[id];
        auto& out=*r.storage;
        if(!r.ready) {
            if(r.leaf!=none) {
                out.inside=lane.leaf_impl(tree.nodes[r.leaf].label,UndatedDtl::CopyCountStorage::compact);
                out.inside.counts.clear();
            } else if(r.size) {
                std::array<std::pair<double,const Inside*>,5> terms;
                terms[0]={r.size==1?1:1-eta,&rows[r.terms[0]].storage->inside};
                for(unsigned i=1;i<r.size;++i)
                    terms[i]={eta/r.divisor[i-1],&rows[r.terms[i]].storage->inside};
                out.inside=add_term_views(std::span(terms).first(r.size));
            } else {
                auto& a=*rows[r.left].storage;
                auto& b=*rows[r.right].storage;
                Model::join_into<true,true>(*lane.impl_,out.inside,a.inside,b.inside,false,
                    UndatedDtl::CopyCountStorage::dense,0,0,{&a.means,true},{&b.means,true},r.factor);
            }
            r.ready=r.constant;
        }
        if(r.project && (!r.constant || out.means.empty()))
            lane.impl_->recipient_means(out.inside.values,out.means);
    }

    void execute(double eta,unsigned& used) {
        auto* session=TimingSession::current();
        // One team per charged value. The last arrival acquires every
        // lane's row writes and publishes them and the reset cursor together.
        std::atomic<Id> next=0,generation=0;
        std::atomic<unsigned> arrived=0;
        std::array<std::exception_ptr,width> errors{};
        const auto finish_level=[&](Id phase) {
            if(arrived.fetch_add(1,std::memory_order_acq_rel)+1==width) {
                next.store(0,std::memory_order_relaxed);
                arrived.store(0,std::memory_order_relaxed);
                generation.store(phase+1,std::memory_order_release);
                generation.notify_all();
                return true;
            }
            generation.wait(phase,std::memory_order_acquire);
            return generation.load(std::memory_order_acquire)!=none;
        };
        // A failed or unlaunched lane never arrives, so no last arrival
        // can overwrite cancellation. Wake both current and late waiters.
        const auto cancel=[&]() noexcept {
            generation.store(none,std::memory_order_release);
            generation.notify_all();
        };
        const auto run=[&](unsigned lane) {
            try {
                TimingSession local(lane!=0 && session);
                Id phase=0;
                for(const auto& level:levels) {
                    if(level.empty()) continue;
                    for(;;) {
                        const auto begin=next.fetch_add(4,std::memory_order_relaxed);
                        if(begin>=level.size()) break;
                        for(auto i=begin;i<std::min(begin+4,level.size());++i)
                            evaluate(*lanes[lane],level[i],eta);
                    }
                    if(!finish_level(phase++)) break;
                }
                return local.worker_metrics();
            } catch(...) {
                errors[lane]=std::current_exception();
                cancel();
                return TimingSession::WorkerMetrics{};
            }
        };
        std::array<std::future<TimingSession::WorkerMetrics>,width-1> tasks;
        unsigned started=1;
        try {
            for(;started<width;++started)
                tasks[started-1]=std::async(std::launch::async,run,started);
        } catch(...) {
            cancel();
            for(auto& task:tasks) if(task.valid()) task.wait();
            throw;
        }
        used=std::max(used,width);
        run(0);
        for(auto& task:tasks) {
            const auto metrics=task.get();
            if(session) session->merge_worker(metrics,width);
        }
        for(const auto& error:errors) if(error) std::rethrow_exception(error);
    }

    ReconciliationScore rate_score(DtlParameters rates,double eta,unsigned& used) {
        TimingScope timing(TimingPhase::reconciliation_evaluate);
        TimingScope setup(TimingPhase::dtl_inside_prepare);
        // Expand the complete ordered X1 graph once. Cold trials cannot
        // borrow a scalar F hit or publish anything into the incumbent.
        if(rate_root==none) {
            std::vector<Id> f(tree.nodes.size(),none);
            for(auto id:postorder(tree)) {
                const auto& node=tree.nodes[id];
                f[id]=node.leaf()?observation(id,p.leaf_index.at(p.mapping.at(node.label))):mix(id,f);
            }
            rate_root=f[tree.root];
            allocate();
        }
        // Even leaf observations and recipient means depend on D/T/L.
        // A constant in the eta sweep is not constant across these trials.
        lanes.front()=model.with_parameters(rates);
        if(!lanes.front()->supports_positive_nni_workers() || !lanes.front()->impl_->tree_solver)
            throw Full{};
        for(unsigned i=1;i<width;++i) lanes[i]=model.with_parameters(rates);
        for(auto& row:rows) {
            row.ready=false;
            if(row.constant) row.storage->means.clear();
        }
        setup.finish();
        TimingScope recur(TimingPhase::dtl_inside_recur);
        execute(eta,used);
        const auto& trial=*lanes.front();
        const double value=trial.log_probability(rows[rate_root].storage->inside);
        const double correction=p.ascertainment?-std::log(trial.impl_->z):0.;
        timing_count(TimingCounter::dtl_joins,raw.size());
        return {value,correction,value+correction,raw.size()};
    }

    ReconciliationScore score(double eta,unsigned& used) {
        TimingScope timing(TimingPhase::reconciliation_evaluate);
        auto& shadow=*lanes.front()->impl_;
        std::unordered_map<std::uint64_t,Id> owners;
        TimingScope setup(TimingPhase::dtl_inside_prepare);
        const auto root=prepare(shadow,std::bit_cast<std::uint64_t>(eta),owners);
        allocate();
        setup.finish();
        TimingScope recur(TimingPhase::dtl_inside_recur);
        std::size_t joins=0;
        for(auto& level:levels) {
            std::erase_if(level,[&](Id i) {
                const auto& row=rows[i];
                if(!row.ready && row.left!=none) ++joins;
                return row.ready && (!row.project || !row.storage->means.empty());
            });
        }

        execute(eta,used);
        // Publish only complete scalar-cache rows. An allocation or thread
        // failure before the swap leaves the original generation intact.
        auto token=p.next_token;
        for(auto& [key,entry]:shadow.compact_cache) if(!entry.value) {
            const auto& row=rows[owners.at(key.second)];
            Inside copy=row.storage->inside;
            const auto& counts=row.labels.counts;
            if(counts.size()==leaves.size()) copy.counts=counts;
            else {
                copy.counts.resize(leaves.size());
                for(Id i=0;i<counts.size();i+=2) copy.counts[counts[i]]=counts[i+1];
            }
            entry.value=std::make_shared<Model::CachedInside>(Model::CachedInside{std::move(copy),token++,0});
        }
        const auto value=model.log_probability(rows[root].storage->inside);
        const double correction=p.ascertainment?-std::log(p.z):0.;
        timing_count(TimingCounter::dtl_joins,joins);
        timing_count(TimingCounter::dtl_subtree_hits,shadow.cache_stats.subtree_hits-p.cache_stats.subtree_hits);
        p.compact_cache.swap(shadow.compact_cache);
        p.cache_lru.swap(shadow.cache_lru);
        p.next_token=token;
        p.cache_stats=shadow.cache_stats;
        p.cache_stats.joins+=joins;
        return {value,correction,value+correction,joins};
    }
};

detail::TransferHandoff::TransferHandoff(const Tree& tree,const ReconciliationBackend& backend,
    unsigned workers,unsigned& used):tree_(tree),model_(backend),used_(used),eligible_(false) {
    const auto* native=dynamic_cast<const UndatedDtl*>(&backend);
    if(!native || workers<Workspace::width || tree.unrooted || tree.nodes.size()<8191 ||
       tree.nodes.size()>32767 || !native->supports_positive_nni_workers() ||
       detail::CpuBudget::cpu_limited() || std::fegetround()!=FE_TONEAREST) return;
    const auto& p=*native->impl_;
    const auto limits=InsideCacheBudget::current();
    const auto roots=RootCacheBudget::current_for(native);
    eligible_=roots.entries==RootCacheLimits{}.entries && roots.bytes==RootCacheLimits{}.bytes &&
        p.parameters.transfer>0. && p.n>511 && p.tree_solver && !p.root_reuse &&
        p.reference_ready && p.reference_solve==ReferenceSolve::scalar &&
        p.optimized_recipients==OptimizedRecipients::positive_exceptions &&
        limits.entries==InsideCacheLimits{}.entries && limits.bytes==InsideCacheLimits{}.bytes;
}
detail::TransferHandoff::~TransferHandoff()=default;

std::optional<ReconciliationScore> detail::TransferHandoff::RateTrials::score(DtlParameters rates,double eta) {
    if(!enabled()) return std::nullopt;
    try {
        if(!plan_.workspace_) plan_.workspace_=std::make_unique<Workspace>(plan_.tree_,
            static_cast<const UndatedDtl&>(plan_.model_),true);
        return plan_.workspace_->rate_score(rates,eta,plan_.used_);
    } catch(const Workspace::Full&) {
    } catch(const std::bad_alloc&) {
    } catch(const std::system_error& error) {
        if(error.code()!=std::errc::resource_unavailable_try_again &&
           error.code()!=std::errc::not_enough_memory) throw;
    }
    plan_.workspace_.reset();
    plan_.eligible_=false;
    return std::nullopt;
}

ReconciliationScore detail::TransferHandoff::score(double eta) {
    // Preserve the ordinary eta-zero path, including its warm incumbent
    // hit, and defer all setup until a positive trial has been charged.
    if(eligible_ && primed_ && eta>0. && eta<=1.) {
        const auto& native=static_cast<const UndatedDtl&>(model_);
        const auto& p=*native.impl_;
        const auto bits=std::bit_cast<std::uint64_t>(eta);
        if(p.use_lru && p.plan.size()==tree_.nodes.size() && p.compact_raw.empty() &&
           !std::ranges::any_of(p.cache_lru,[&](const auto& age){return age.key.first==bits;})) {
            try {
                if(!workspace_) workspace_=std::make_unique<Workspace>(tree_,native);
                return workspace_->score(eta,used_);
            } catch(const Workspace::Full&) {
            } catch(const std::bad_alloc&) {
            } catch(const std::system_error&) {
            }
            workspace_.reset();
            eligible_=false;
        }
    }
    auto result=model_.evaluate(tree_,eta);
    primed_=true;
    return result;
}

double UndatedDtl::log_probability(const Inside& inside) const {
    double result=0;for(std::size_t i=0;i<inside.values.size();++i) result+=impl_->q[i]*inside.values[i];
    return result>0?std::log(result)+inside.log_scale:negative_infinity;
}
std::vector<Inside> UndatedDtl::join_batched(const std::vector<std::pair<const Inside*,const Inside*>>& operands,
                                           std::span<const std::size_t> segment_ends) const {
    const auto& p=*impl_;std::vector<Inside> results(operands.size());std::vector<std::vector<double>> sources;
    sources.reserve(operands.size());
    constexpr std::size_t max_recipient_cache_bytes=16*1024*1024;
    const bool zero_transfer=p.parameters.transfer==0. && !std::signbit(p.parameters.transfer);
    const bool reuse_means=p.parameters.transfer>0 && operands.size()>=32 && p.n>=1024 &&
        !MemoryBudget::current() &&
        operands.size()<=max_recipient_cache_bytes/(2*sizeof(double))/p.n;
    // Operands are immutable for the lifetime of this batch.
    std::unordered_map<const Inside*,std::vector<double>> means;
    if(reuse_means) means.reserve(2*operands.size());
    // The transfer coefficient is positive zero and the normalized states
    // are finite and nonnegative. Keep the original source and dense solve.
    if(zero_transfer) {
        p.join_means_left.assign(p.n,0.);
        p.join_means_right.assign(p.n,0.);
    }
    const auto cached_means=[&](const Inside* observation) -> const std::vector<double>& {
        const auto [entry,added]=means.try_emplace(observation);
        if(added) p.recipient_means(observation->values,entry->second);
        return entry->second;
    };
    for(std::size_t k=0;k<operands.size();++k) {
        const auto& [up,vp]=operands[k];const auto& u=*up;const auto& v=*vp;auto& result=results[k];
        result.counts.resize(u.counts.size());double label_scale=0;
        for(std::size_t i=0;i<u.counts.size();++i) {
            result.counts[i]=u.counts[i]+v.counts[i];
            // With either multiplicity zero, log(0!) plus the two equal log factorials cancel exactly.
            if (u.counts[i] && v.counts[i])
                label_scale+=std::lgamma(u.counts[i]+1.0)+std::lgamma(v.counts[i]+1.0)-std::lgamma(result.counts[i]+1.0);
        }
        result.log_scale=u.log_scale+v.log_scale+label_scale;
        // Owned by this independent reference backend. Reuse its recipient
        // scratch; no optimized numerical state or term ordering is shared.
        if(!zero_transfer && !reuse_means) {
            p.recipient_means(u.values,p.join_means_left);
            p.recipient_means(v.values,p.join_means_right);
        }
        const auto& um=reuse_means?cached_means(up):p.join_means_left;
        const auto& vm=reuse_means?cached_means(vp):p.join_means_right;
        std::vector<double> source(p.n,0);
        for(std::size_t i=0;i<p.n;++i) {
            const double wu=um[i],wv=vm[i];
            source[i]=2*p.pd[i]*u.values[i]*v.values[i]+p.pt[i]*(u.values[i]*wv+v.values[i]*wu);
            const auto& c=p.species.nodes[i].children;
            if(!c.empty()) source[i]+=p.ps[i]*(u.values[c[0]]*v.values[c[1]]+v.values[c[0]]*u.values[c[1]]);
        }
        sources.push_back(std::move(source));
    }
    TimingScope timing(TimingPhase::dtl_linear_solve);
    auto solved=p.solver->solve_many(sources,segment_ends);
    p.statistics.dense+=sources.size();timing_count(TimingCounter::dtl_dense_solves,sources.size());
    timing.finish();
    for(std::size_t k=0;k<results.size();++k) {results[k].values=std::move(solved[k]);normalize(results[k]);}
    return results;
}
std::optional<std::vector<double>> UndatedDtl::independent_root_likelihoods(
        const RootCandidates& roots,std::size_t max_workspace_bytes) const {
    const auto& p=*impl_;
    if(p.optimized || p.reference_solve!=ReferenceSolve::batched ||
       p.reference_aggregation!=RecipientAggregation::positive_subtrees) return std::nullopt;
    return directional_root_likelihoods(roots,max_workspace_bytes,false);
}
std::optional<std::vector<double>> UndatedDtl::independent_x1_root_likelihoods(
        const RootCandidates& roots,double eta,std::size_t max_workspace_bytes) const {
    if(!(eta>=0&&eta<=1&&std::isfinite(eta))) invalid("X1 eta must be in [0,1]");
    if(eta==0.) return independent_root_likelihoods(roots,max_workspace_bytes);
    const auto& p=*impl_;
    if(p.optimized || p.reference_solve!=ReferenceSolve::batched ||
       p.reference_aggregation!=RecipientAggregation::positive_subtrees) return std::nullopt;
    return directional_root_likelihoods(roots,max_workspace_bytes,false,1,eta);
}
std::optional<std::vector<double>> UndatedDtl::search_positive_root_likelihoods(
        const RootCandidates& roots,double eta,unsigned workers,unsigned* workers_used) const {
    return positive_root_likelihoods(roots,eta,workers,workers_used,{});
}
std::optional<std::vector<double>> UndatedDtl::positive_root_likelihoods(
        const RootCandidates& roots,double eta,unsigned workers,unsigned* workers_used,
        std::span<const unsigned char> selected) const {
    if(!supports_positive_nni_workers() || !(eta>0 && eta<=1.) ||
       detail::CpuBudget::expired()) return std::nullopt;
    try {
        const auto work=with_parameters(impl_->parameters);
        return work->directional_root_likelihoods(
            roots,1536ULL*1024*1024,true,workers,eta,{},nullptr,workers_used,selected);
    } catch(const std::bad_alloc&) {
        return std::nullopt;
    } catch(const std::system_error&) {
        return std::nullopt;
    } catch(const Error& error) {
        if(error.code()!=ExitCode::numerical && error.code()!=ExitCode::resource) throw;
        return std::nullopt;
    }
}

std::optional<std::vector<double>> UndatedDtl::root_eta_bound_samples(
        const RootCandidates& roots,double eta) const {
    const auto& p=*impl_;
    if(!p.optimized || !p.reuse_inside || p.n<31 || p.n>511 ||
       !(eta>0 && eta<1.) || p.hidden_bound>=.8 ||
       p.optimized_solve!=OptimizedSolve::tree_elimination || MemoryBudget::current() ||
       detail::CpuBudget::expired()) return std::nullopt;
    return directional_root_likelihoods(roots,128ULL*1024*1024,true,1,eta);
}

std::optional<std::vector<double>> UndatedDtl::search_root_likelihoods(const RootCandidates& roots) const {
    return search_root_likelihoods(roots,1);
}
std::optional<std::vector<double>> UndatedDtl::search_root_likelihoods(const RootCandidates& roots,unsigned workers) const {
    return search_root_likelihoods(roots,workers,std::nullopt);
}
std::optional<std::vector<double>> UndatedDtl::search_root_likelihoods(
        const RootCandidates& roots,unsigned workers,std::optional<std::size_t> prefix) const {
    return search_root_likelihoods(roots,workers,prefix,false);
}
std::optional<std::vector<double>> UndatedDtl::search_root_likelihoods(
        const RootCandidates& roots,unsigned workers,std::optional<std::size_t> prefix,
        bool allow_zero_transfer) const {
    const auto& p=*impl_;
    if(!p.optimized || !p.reuse_inside || p.n<511 || (p.triangular && !allow_zero_transfer) ||
       p.optimized_solve!=OptimizedSolve::tree_elimination || MemoryBudget::current()) return std::nullopt;
    try {
        return directional_root_likelihoods(roots,1024ULL*1024*1024,true,workers,0.,prefix);
    } catch(const std::bad_alloc&) {
        return std::nullopt;
    } catch(const std::system_error&) {
        return std::nullopt;
    } catch(const Error& error) {
        if(error.code()!=ExitCode::numerical) throw;
        return std::nullopt;
    }
}
std::optional<std::vector<double>> UndatedDtl::candidate_root_likelihoods(
        const RootCandidates& roots,double eta,unsigned workers,unsigned* workers_used) {
    if(!workers || !supports_positive_nni_workers() || !(eta>0. && eta<=1.) ||
       detail::CpuBudget::expired() || std::fegetround()!=FE_TONEAREST) return std::nullopt;
    auto& window=impl_->proposal_window;
    try {
        if(!window || window->eta!=eta || window->lanes.size()+1>workers) {
            auto fresh=std::make_unique<RootWindow>();
            fresh->observations.resize(impl_->leaf_index.size());
            fresh->eta=eta;
            window=std::move(fresh);
        }
        return directional_root_likelihoods(
            roots,1536ULL*1024*1024,true,workers,eta,{},window.get(),workers_used);
    } catch(const std::bad_alloc&) {
    } catch(const std::system_error&) {
    } catch(const Error& error) {
        if(error.code()!=ExitCode::numerical && error.code()!=ExitCode::resource) throw;
    }
    window.reset();
    return std::nullopt;
}
std::optional<std::vector<double>> UndatedDtl::refinement_root_likelihoods(
        const RootCandidates& roots,unsigned workers,unsigned* workers_used) {
    if(workers!=8 || !supports_positive_nni_workers() || detail::CpuBudget::cpu_limited() ||
       detail::CpuBudget::expired() || std::fegetround()!=FE_TONEAREST ||
       roots.size().value_or(0)<8191) return std::nullopt;
    auto& window=impl_->proposal_window;
    try {
        if(!window || window->eta!=0.) {
            auto fresh=std::make_unique<RootWindow>();
            fresh->observations.resize(impl_->leaf_index.size());
            fresh->means.resize(impl_->leaf_index.size());
            window=std::move(fresh);
        }
        auto scores=directional_root_likelihoods(
            roots,1024ULL*1024*1024,true,workers,0.,{},window.get(),workers_used);
        if(scores) return scores;
    } catch(const std::bad_alloc&) {
    } catch(const std::system_error&) {
    } catch(const Error& error) {
        if(error.code()!=ExitCode::numerical && error.code()!=ExitCode::resource) throw;
    }
    window.reset();
    return std::nullopt;
}
std::optional<std::vector<double>> UndatedDtl::search_root_likelihoods_windowed(
        const RootCandidates& roots,unsigned workers) const {
    constexpr std::size_t windows=12;
    const auto& p=*impl_;
    const auto count=roots.size();
    if(!count || *count<windows || !p.optimized || !p.reuse_inside || p.n<511 || p.triangular ||
       p.optimized_solve!=OptimizedSolve::tree_elimination || MemoryBudget::current()) return std::nullopt;
    try {
        RootWindow window;
        window.observations.resize(p.leaf_index.size());
        std::vector<double> scores;
        scores.reserve(*count);
        for(std::size_t i=1;i<=windows;++i) {
            if(detail::CpuBudget::expired()) return std::nullopt;
            window.end=(*count/windows)*i+(*count%windows)*i/windows;
            const auto partial=directional_root_likelihoods(roots,1024ULL*1024*1024,true,workers,0.,{},&window);
            if(!partial) return std::nullopt;
            scores.insert(scores.end(),partial->begin(),partial->end());
            window.begin=window.end;
        }
        return scores;
    } catch(const std::bad_alloc&) {
        return std::nullopt;
    } catch(const std::system_error&) {
        return std::nullopt;
    } catch(const Error& error) {
        if(error.code()!=ExitCode::numerical) throw;
        return std::nullopt;
    }
}
std::optional<std::vector<double>> UndatedDtl::directional_root_likelihoods(
        const RootCandidates& roots,std::size_t max_workspace_bytes,bool search,unsigned workers,double eta,
        std::optional<std::size_t> prefix,RootWindow* window,unsigned* workers_used,
        std::span<const unsigned char> selected) const {
    const auto& p=*impl_;
    const auto count=roots.size();
    if(!count || (prefix && *prefix>*count)) return std::nullopt;
    if(!selected.empty() && (!search || window || prefix || !(eta>0.) || selected.size()!=*count ||
       std::ranges::any_of(selected,[](auto bit){return bit>1;}))) return std::nullopt;
    if(prefix && *prefix==0) return std::vector<double>{};
    // A refinement window spans successive complete candidate topologies.
    // The incumbent's eta-zero windows still restrict the output edges.
    const bool projected=window && !window->means.empty();
    const bool memo=window && (eta>0. || projected);
    const auto output_begin=window && !memo?window->begin:0;
    const auto output_end=window && !memo?window->end:prefix.value_or(*count);
    const auto expected=selected.empty()?output_end-output_begin:
        static_cast<std::size_t>(std::ranges::count(selected,1));
    if(!selected.empty() && !expected) return std::nullopt;
    const bool restricted=expected!=*count;
    const auto is_output=[&](std::size_t edge) {
        return edge>=output_begin && edge<output_end && (selected.empty() || selected[edge]);
    };
    const auto& tree=roots.tree();
    const bool ancestors=search && eta==0 && p.triangular;
    const auto& adjacent=roots.adjacency();
    if(adjacent.empty()) return std::vector<double>{evaluate(tree,eta).log_likelihood};
    if(tree.nodes[tree.root].children.size()!=2) return std::nullopt;

    struct Direction {
        std::array<std::size_t,2> inputs{},consumers{};
        unsigned pending=0,consumer_count=0,remaining=0;
        bool terminal=false,published=false;
        NodeId support=0;
        Inside owned;
        const Inside* value=nullptr;
    };
    // Bound the extra directional workspace. Include tree/schedule metadata,
    // per-vector allocator overhead and live dense RHS tiles. With a memory limit,
    // charge the optional messages against remaining space outside the complete
    // plan and retain its safety reserve above the observed working set.
    const auto* budget = MemoryBudget::current();
    if (budget) max_workspace_bytes = budget->optional_workspace_bytes(max_workspace_bytes);
    const std::size_t block=projected ? 256 : 4*detail::DenseLu::tile_width;
    constexpr std::size_t metadata=sizeof(Direction)+12*sizeof(std::size_t)+64;
    if(p.n>max_workspace_bytes/(sizeof(double)+sizeof(unsigned))) return std::nullopt;
    const auto state_bytes=p.n*sizeof(double)+p.leaf_index.size()*sizeof(unsigned);
    if(state_bytes>max_workspace_bytes || metadata>max_workspace_bytes-state_bytes) return std::nullopt;
    const auto slots=max_workspace_bytes/(state_bytes+metadata);
    const auto row_bytes=state_bytes+sizeof(Inside)+128+(projected ? p.n*sizeof(double)+64 : 0);
    const auto row_limit=memo ? (384ULL*1024*1024)/row_bytes : 0;
    const auto working_slots=(eta>0 ? 40 : 8)*block;
    if(slots<=working_slots || *count>(slots-working_slots)/2) return std::nullopt;

    // Charge cached rows, live transient rows and their projections together.
    // Reserve the full schedule, one join batch and scratch for all lanes.
    const auto reserved=2*(*count)*(metadata+sizeof(std::vector<double>))+32ULL*1024*1024;
    if(projected && reserved>=max_workspace_bytes) return std::nullopt;
    const auto live_limit=projected ? (max_workspace_bytes-reserved)/row_bytes : 0;
    std::size_t live=projected ? window->means.size() : 0;
    std::vector<Direction> messages(2*(*count));
    // Species tokens are 1..S. Intern an ordered pair of tokens for
    // every saved join. Token zero prevents reuse above an uncached
    // child. Neither mutable node IDs nor branch lengths identify a row.
    std::vector<std::size_t> tokens(memo?messages.size():0);
    std::vector<std::vector<double>> transient(projected?messages.size():0);
    auto means=[&](std::size_t id) -> std::vector<double>& {
        return tokens[id] ? window->means[tokens[id]-1] : transient[id];
    };
    std::vector<std::array<std::size_t,3>> outward(adjacent.size());
    std::size_t edge_count=0;
    for(NodeId a=0;a<adjacent.size();++a) {
        const auto& neighbors=adjacent[a];
        if(!neighbors.empty() && neighbors.size()!=1 && neighbors.size()!=3) return std::nullopt;
        for(std::size_t j=0;j<neighbors.size();++j) {
            const auto b=neighbors[j].first;
            if(b<=a) continue;
            // Iterate in exactly the native RootCandidates edge and child order.
            const auto& other=adjacent[b];
            const auto reverse=std::find_if(other.begin(),other.end(),[&](const auto& item){return item.first==a;});
            if(reverse==other.end() || reverse-other.begin()>=3) invalid("Invalid conditional-root edge");
            outward[a][j]=2*edge_count;
            outward[b][static_cast<std::size_t>(reverse-other.begin())]=2*edge_count+1;
            ++edge_count;
        }
    }
    if(edge_count!=*count) invalid("Invalid conditional-root edge count");
    std::vector<std::size_t> ready;
    ready.reserve(messages.size());
    std::vector<const Inside*> observations(p.leaf_index.size());
    for(NodeId from=0;from<adjacent.size();++from) {
        const auto degree=adjacent[from].size();
        for(std::size_t j=0;j<degree;++j) {
            const auto output=outward[from][j];
            auto& target=messages[output];
            if(degree==1) {
                target.terminal=true;
                const auto& label=tree.nodes[from].label;
                const auto species=p.leaf_index.at(p.mapping.at(label));
                if(ancestors) target.support=p.context->leaf_nodes[species];
                if(window) {
                    if(memo) tokens[output]=species+1;
                    auto& saved=window->observations[species];
                    if(saved.values.empty()) {
                        saved=leaf(label);
                        if(projected) p.recipient_means(saved.values,window->means[species]);
                    }
                    target.value=&saved;
                } else {
                    auto& saved=observations[species];
                    if(!saved) {
                        target.owned=ancestors ? p.ancestor_leaf(target.support,static_cast<unsigned>(species))
                            : search && eta>0 && p.n<511 ? leaf_impl(label,CopyCountStorage::compact) : leaf(label);
                        saved=&target.owned;
                    }
                    target.value=saved;
                }
                ready.push_back(output);
            }
            for(std::size_t k=0;k<degree;++k) if(k!=j) {
                const auto input=outward[from][k]^1;
                target.inputs[target.pending++]=input;
                auto& source=messages[input];
                source.consumers[source.consumer_count++]=output;
            }
        }
    }
    // Count only direct uses of a live direction. Each X1 use also reads
    // both children for rotations, even at a selected final root. Add these
    // references independently of the order in which we visit directions.
    const auto count_uses=[&](std::size_t id) {
        auto& message=messages[id];
        const auto uses=message.consumer_count+static_cast<unsigned>(is_output(id/2));
        message.remaining+=uses;
        if(eta>0 && !message.terminal)
            for(auto child:message.inputs) messages[child].remaining+=uses;
    };
    std::size_t direction_count=messages.size();
    if(restricted) {
        // Mark only the dependencies of the selected roots in native cursor
        // order. Each direction still uses its ordered child operands.
        std::vector<unsigned char> needed(messages.size(),0);
        std::vector<std::size_t> closure;
        closure.reserve(messages.size());
        for(std::size_t id=2*output_begin;id<2*output_end;++id) {
            if(!is_output(id/2)) continue;
            needed[id]=1;
            closure.push_back(id);
        }
        for(std::size_t i=0;i<closure.size();++i) {
            const auto& message=messages[closure[i]];
            for(unsigned j=0;j<message.pending;++j) {
                const auto input=message.inputs[j];
                if(needed[input]) continue;
                needed[input]=1;
                closure.push_back(input);
            }
        }
        direction_count=closure.size();
        for(auto id:closure) {
            auto& message=messages[id];
            const auto end=std::remove_if(message.consumers.begin(),message.consumers.begin()+message.consumer_count,
                                          [&](std::size_t consumer) {return !needed[consumer];});
            message.consumer_count=static_cast<unsigned>(end-message.consumers.begin());
            count_uses(id);
        }
    }
    const double correction=p.ascertainment?-std::log(p.z):0.;
    std::vector<double> likelihoods;
    std::vector<std::size_t> ready_roots;
    std::vector<std::unique_ptr<UndatedDtl>> local_lanes;
    auto& lanes=window?window->lanes:local_lanes;
    if(search) {
        likelihoods.resize(output_end-output_begin,std::numeric_limits<double>::quiet_NaN());
        if(!restricted) for(std::size_t id=0;id<messages.size();++id) count_uses(id);
        if(!ancestors && edge_count>=8191 && lanes.empty()) {
            for(unsigned lane=1;lane<std::min(workers,projected?8u:4u);++lane) {
                if(detail::CpuBudget::expired()) return std::nullopt;
                lanes.push_back(with_parameters(p.parameters));
            }
        }
    }
    auto release=[&](std::size_t id) {
        auto& input=messages[id];
        if(--input.remaining || input.terminal) return;
        if(projected && !tokens[id]) {
            std::vector<double>().swap(transient[id]);
            --live;
        }
        input.owned={};
        input.value=nullptr;
    };
    auto release_operand=[&](std::size_t id) {
        if(eta>0 && !messages[id].terminal)
            for(auto child:messages[id].inputs) release(child);
        release(id);
    };
    auto publish=[&](std::size_t id) {
        auto& source=messages[id];
        source.published=true;
        for(unsigned j=0;j<source.consumer_count;++j) {
            const auto target=source.consumers[j];
            if(--messages[target].pending==0) ready.push_back(target);
        }
        if(!search || !is_output(id/2) || !messages[id^1].published) return;
        // Retain each direction until this root and all dependent directions
        // have consumed it.
        ready_roots.push_back(id/2);
    };
    const auto leaves=ready.size();
    for(std::size_t i=0;i<leaves;++i) publish(ready[i]);
    std::vector<std::pair<const Inside*,const Inside*>> operands;
    operands.reserve(block);
    std::vector<std::array<std::size_t,2>> pairs;
    if(eta>0 || ancestors || projected) pairs.reserve(block);
    std::vector<NodeId> supports;
    if(ancestors) supports.reserve(block);
    auto append_operands=[&](std::size_t a,std::size_t b) {
        operands.emplace_back(messages[a].value,messages[b].value);
        if(eta>0 || ancestors || projected) pairs.push_back({a,b});
        if(ancestors) supports.push_back(p.context->lca(messages[a].support,messages[b].support));
    };
    // A direction names one immutable F within a column. Adjacent
    // roots and X1 rotations can reuse its transfer-recipient means.
    // Charge one full row per slot against unused directional space.
    using Inputs=std::array<std::size_t,2>;
    const bool share=search && !window && eta>0 && edge_count>=8191 &&
        supports_positive_nni_workers() && !detail::CpuBudget::cpu_limited() &&
        slots-working_slots-messages.size()>=(lanes.size()+1)*Impl::mean_slots;
    std::array<std::vector<Impl::MeanSlot>,4> projections;
    if(share) for(std::size_t i=0;i<=lanes.size();++i) projections[i].resize(Impl::mean_slots);
    // Each direction feeds two other joins and one root. Publish its
    // projection with the normalized row. No worker modifies an operand.
    std::vector<std::size_t> outputs;
    const auto join_terms=[&](const auto& terms,std::size_t parallel_minimum,
                              std::span<const Inputs> ids={},bool inner=false) {
        if(!search) return join_batched(terms);
        std::vector<Inside> out(terms.size());
        const auto active=terms.size()<parallel_minimum ? 1u : static_cast<unsigned>(lanes.size()+1);
        auto run=[&](unsigned lane) {
            const auto& model=lane?*lanes[lane-1]:*this;
            const auto counts=eta>0 && p.n<511 ? CopyCountStorage::compact : CopyCountStorage::dense;
            if(projected) {
                const auto roots_in_batch=terms.size()-outputs.size();
                for(std::size_t i=lane;i<terms.size();i+=active) {
                    const auto [a,b]=pairs[i];
                    out[i]=model.join_impl<true>(*terms[i].first,*terms[i].second,false,counts,0,0,
                                                {&means(a),true},{&means(b),true});
                    if(i<roots_in_batch) continue;
                    if(out[i].log_scale==negative_infinity)
                        std::fill(out[i].values.begin(),out[i].values.end(),0.);
                    model.impl_->recipient_means(out[i].values,transient[outputs[i-roots_in_batch]]);
                }
                return;
            }
            if(!share) {
                for(std::size_t i=lane;i<terms.size();i+=active)
                    out[i]=model.join_impl(*terms[i].first,*terms[i].second,eta>0 && p.triangular,counts);
                return;
            }
            // Contiguous groups keep sibling projections on one lane.
            // Outer joins have a transient raw left input. Only their
            // right input names an immutable direction.
            auto& cache=projections[lane];
            for(auto i=terms.size()*lane/active;i<terms.size()*(lane+1)/active;++i) {
                const auto [a,b]=ids[i];
                auto& left=cache[a%cache.size()];
                auto& right=cache[b%cache.size()];
                RecipientProjection u{},v{&right.means,right.token==b+1};
                // On a slot collision, compute the left projection in scratch.
                if(inner && &left!=&right) u={&left.means,left.token==a+1};
                out[i]=model.join_impl<true>(*terms[i].first,*terms[i].second,false,counts,0,0,u,v);
                if(u.output) left.token=a+1;
                right.token=b+1;
            }
        };
        auto* session=TimingSession::current();
        std::array<std::future<TimingSession::WorkerMetrics>,7> pending;
        for(unsigned lane=1;lane<active;++lane)
            pending[lane-1]=std::async(std::launch::async,[&,lane] {
                TimingSession local(session!=nullptr);
                run(lane);
                return local.worker_metrics();
            });
        run(0);
        for(unsigned lane=1;lane<active;++lane) {
            const auto metrics=pending[lane-1].get();
            if(session) session->merge_worker(metrics,active);
        }
        if(workers_used) *workers_used=std::max(*workers_used,active);
        return out;
    };
    auto mixed_values=[&] {
        struct Reverse {std::size_t inner,outer,other;double weight;};
        struct Work {std::size_t base;double weight;std::array<Reverse,4> reverse;unsigned count;};
        std::vector<Work> work;
        work.reserve(pairs.size());
        std::vector<std::pair<const Inside*,const Inside*>> first;
        first.reserve(5*pairs.size());
        std::vector<Inputs> keys;
        if(share) keys.reserve(5*pairs.size());
        for(const auto& children:pairs) {
            const auto l=children[0],r=children[1];
            Work current{first.size(),messages[l].terminal && messages[r].terminal ? 1. : 1.-eta,{},0};
            first.emplace_back(messages[l].value,messages[r].value);
            if(share) keys.push_back(children);
            for(unsigned side=0;side<2;++side) {
                const auto& child=messages[children[side]];
                if(child.terminal) continue;
                const auto* c=messages[children[1-side]].value;
                for(unsigned k=0;k<2;++k) {
                    const auto other=child.inputs[1-k];
                    const double w=eta/(2*(1+static_cast<unsigned>(!messages[other].terminal)));
                    current.reverse[current.count++]={first.size(),0,other,w};
                    first.emplace_back(messages[child.inputs[k]].value,c);
                    if(share) keys.push_back({child.inputs[k],children[1-side]});
                }
            }
            work.push_back(current);
        }
        auto raw=join_terms(first,16,keys,true);
        std::vector<Inputs> outer_keys;
        if(share) outer_keys.reserve(4*pairs.size());
        std::vector<std::pair<const Inside*,const Inside*>> second;
        second.reserve(4*pairs.size());
        for(auto& current:work) for(unsigned k=0;k<current.count;++k) {
            auto& reverse=current.reverse[k];
            reverse.outer=second.size();
            second.emplace_back(&raw[reverse.inner],messages[reverse.other].value);
            if(share) outer_keys.push_back({0,reverse.other});
        }
        const auto outer=join_terms(second,16,outer_keys);
        std::vector<Inside> values;
        values.reserve(work.size());
        for(const auto& current:work) {
            std::array<std::pair<double,const Inside*>,5> terms;
            terms[0]={current.weight,&raw[current.base]};
            for(unsigned k=0;k<current.count;++k) {
                const auto& reverse=current.reverse[k];
                terms[k+1]={reverse.weight,&outer[reverse.outer]};
            }
            values.push_back(add_term_views(std::span(terms).first(1+current.count)));
        }
        const auto operations=first.size()+second.size();
        p.cache_stats.joins+=operations;
        timing_count(TimingCounter::dtl_joins,operations);
        return values;
    };
    auto join_operands=[&] {
        if (budget) budget->check();
        if(eta>0) return mixed_values();
        std::vector<Inside> values;
        if(ancestors) {
            values.reserve(operands.size());
            for(std::size_t i=0;i<operands.size();++i) {
                const auto& [left,right]=operands[i];
                const auto& [a,b]=pairs[i];
                values.push_back(p.join_ancestors({*left,messages[a].support},
                                                  {*right,messages[b].support},supports[i]));
            }
        } else values=join_terms(operands,8);
        p.cache_stats.joins+=values.size();
        timing_count(TimingCounter::dtl_joins,values.size());
        return values;
    };
    std::size_t scored_roots=0;
    for(std::size_t first=leaves;first<ready.size() || !ready_roots.empty();) {
        if(search && detail::CpuBudget::expired()) return std::nullopt;
        outputs.clear();
        const auto root_count=std::min(block,ready_roots.size());
        const auto end=std::min(first+block-root_count,ready.size());
        operands.clear();
        pairs.clear();
        supports.clear();
        for(std::size_t i=0;i<root_count;++i) {
            const auto edge=ready_roots[i];
            append_operands(2*edge,2*edge+1);
        }
        for(std::size_t i=first;i<end;++i) {
            auto& message=messages[ready[i]];
            const auto& inputs=message.inputs;
            if(memo) {
                const Impl::Pair key{tokens[inputs[0]],tokens[inputs[1]]};
                if(key.first && key.second) {
                    const auto found=window->rows.find(key);
                    if(found!=window->rows.end()) {
                        tokens[ready[i]]=found->second.id;
                        message.value=&found->second.value;
                        ++p.cache_stats.subtree_hits;
                        continue;
                    }
                }
            }
            append_operands(inputs[0],inputs[1]);
            if(projected) outputs.push_back(ready[i]);
        }
        if(projected) {
            if(live+operands.size()>live_limit) return std::nullopt;
            live+=outputs.size();
        }
        auto joined=join_operands();
        scored_roots+=root_count;
        for(std::size_t i=0;i<root_count;++i) {
            const auto edge=ready_roots[i];
            if(joined[i].log_scale==negative_infinity)
                std::fill(joined[i].values.begin(),joined[i].values.end(),0.);
            const auto unconditional=ancestors ? p.ancestor_log_probability({joined[i],supports[i]})
                                               : log_probability(joined[i]);
            likelihoods[edge-output_begin]=unconditional+correction;
            release_operand(2*edge);
            release_operand(2*edge+1);
        }
        ready_roots.erase(ready_roots.begin(),ready_roots.begin()+static_cast<std::ptrdiff_t>(root_count));
        auto next_join=root_count;
        for(std::size_t i=first;i<end;++i) {
            const auto id=ready[i];
            auto& message=messages[id];
            if(search) for(auto input:message.inputs) release_operand(input);
            if(message.value) {publish(id);continue;}
            const auto joined_index=next_join++;
            message.owned=std::move(joined[joined_index]);
            if(ancestors) message.support=supports[joined_index];
            // At eta zero, the independent mixture preserves a finite unit
            // conditional and zeros the inside vector for an impossible clade.
            if(message.owned.log_scale==negative_infinity)
                std::fill(message.owned.values.begin(),message.owned.values.end(),0.);
            message.value=&message.owned;
            if(memo && window->rows.size()<row_limit) {
                const Impl::Pair key{tokens[message.inputs[0]],tokens[message.inputs[1]]};
                if(key.first && key.second) {
                    const auto token=p.leaf_index.size()+window->rows.size()+1;
                    const auto [entry,added]=window->rows.try_emplace(key,token,std::move(message.owned));
                    if(projected) {
                        if(added) window->means.push_back(std::move(transient[id]));
                        else {
                            // An equal pair was published earlier in this batch.
                            message.owned={};
                            std::vector<double>().swap(transient[id]);
                            --live;
                        }
                    }
                    tokens[id]=entry->second.id;
                    message.value=&entry->second.value;
                }
            }
            publish(id);
        }
        first=end;
    }
    if(ready.size()!=direction_count || (search && scored_roots!=expected))
        invalid("Incomplete conditional-root schedule");
    if(prefix) {
        timing_count(TimingCounter::dtl_capped_root_scores,scored_roots);
        timing_count(TimingCounter::dtl_capped_root_directions,direction_count-leaves);
    }
    if(search) return likelihoods;
    likelihoods.reserve(edge_count);
    for(std::size_t first=0;first<edge_count;first+=block) {
        operands.clear();
        pairs.clear();
        supports.clear();
        for(std::size_t i=first;i<std::min(first+block,edge_count);++i)
            append_operands(2*i,2*i+1);
        for(const auto& root:join_operands())
            likelihoods.push_back(log_probability(root)+correction);
    }
    return likelihoods;
}
ReconciliationScore UndatedDtl::evaluate_batched(const Tree& tree,double eta) const {
    TimingScope timing(TimingPhase::reconciliation_evaluate);
    if(!(eta>=0&&eta<=1&&std::isfinite(eta))) invalid("X1 eta must be in [0,1]");
    if(tree.unrooted) unsupported("Undated reconciliation currently requires an explicitly rooted binary gene tree");
    const auto& p=*impl_;
    // A fresh dependency schedule per evaluation. No clade interning, numerical
    // cache, deduplication or optimized inside plan is consulted. All original
    // B calls are evaluated, including zero-weight no-block terms at eta=1.
    std::vector<std::size_t> heights(tree.nodes.size());std::vector<std::vector<NodeId>> levels(1);
    for(auto id:postorder(tree)) {
        const auto& node=tree.nodes[id];
        if(!node.leaf()) {
            if(node.children.size()!=2) unsupported("Undated DTLX requires binary gene tree");
            heights[id]=1+std::max(heights[node.children[0]],heights[node.children[1]]);
            if(levels.size()<=heights[id]) levels.resize(heights[id]+1);
        }
        levels[heights[id]].push_back(id);
    }
    std::vector<Inside> f(tree.nodes.size());ReconciliationScore score;
    // Positive eta expands a node into several B operations. Keep the
    // original eight-node segment boundaries within each group of RHS tiles.
    const std::size_t nodes_per_chunk=detail::DenseLu::tile_width*(eta>0?1:detail::verification_workers);
    const auto& leaves=levels.front();
    const bool share=!MemoryBudget::current() && leaves.size()>=1000 && p.n>=256 && p.leaf_index.size()<=leaves.size()/2;
    const auto logical_singleton=leaves.size()%detail::DenseLu::tile_width==1;
    const std::size_t batch_end=leaves.size()-(share && logical_singleton ? 1 : 0);
    std::vector<NodeId> representative_of,representatives;
    std::vector<std::vector<NodeId>> occurrences;
    auto species=[&](NodeId id)->const std::string& {return p.mapping.at(tree.nodes[id].label);};
    auto observation=[&](NodeId id) {
        const auto& label=species(id);
        std::vector<double> rhs(p.n,0);
        for(std::size_t i=0;i<p.n;++i) if(p.species.nodes[i].leaf() && p.species.nodes[i].label==label)
            rhs[i]=p.ps[i]*p.rho[i];
        return rhs;
    };
    auto store=[&](NodeId id,std::vector<double> solved) {
        auto& val=f[id];
        val.counts.assign(p.leaf_index.size(),0);
        val.counts[p.leaf_index.at(species(id))]=1;
        val.values=std::move(solved);
        normalize(val);
    };
    if(share) {
        representative_of.resize(tree.nodes.size());
        std::iota(representative_of.begin(),representative_of.end(),NodeId{0});
        occurrences.resize(p.leaf_index.size());
        for(std::size_t k=0;k<batch_end;++k) {
            const auto id=leaves[k];
            auto& mapped=occurrences[p.leaf_index.at(species(id))];
            if(mapped.empty()) representatives.push_back(id);
            else representative_of[id]=mapped.front();
            mapped.push_back(id);
        }
    }
    const auto& ids=share?representatives:leaves;
    for(std::size_t start=0;start<ids.size();start+=nodes_per_chunk) {
        const auto end=std::min(start+nodes_per_chunk,ids.size());
        detail::DenseLu::Columns sources;
        for(auto k=start;k<end;++k) sources.push_back(observation(ids[k]));
        // A singleton tail in the *original* leaf array used the scalar solver.
        // All other logical leaves must use the same batched arithmetic.
        if(share && sources.size()%detail::DenseLu::tile_width==1) sources.push_back(sources.back());
        detail::DenseLu::Columns products;
        TimingScope phase(TimingPhase::dtl_linear_solve);
        auto solved=share?p.solver->solve_leaf_columns(sources,products):p.solver->solve_many(sources);
        p.statistics.dense+=sources.size();
        timing_count(TimingCounter::dtl_dense_solves,sources.size());
        phase.finish();
        for(auto k=start;k<end;++k) {
            const auto id=ids[k];
            if(share) for(auto tip:occurrences[p.leaf_index.at(species(id))])
                detail::DenseLu::check_leaf_residual(observation(tip),products[k-start]);
            store(id,std::move(solved[k-start]));
        }
    }
    if(share && logical_singleton) {
        const auto id=leaves.back();
        TimingScope phase(TimingPhase::dtl_linear_solve);
        auto single=p.solver->solve_many({observation(id)});
        ++p.statistics.dense;
        timing_count(TimingCounter::dtl_dense_solves);
        phase.finish();
        store(id,std::move(single.front()));
    }
    auto value=[&](NodeId id)->const Inside& {return f[share?representative_of[id]:id];};
    struct Reverse {std::size_t inner,outer;NodeId other;double weight;};
    struct Work {NodeId id;std::size_t base;double weight;std::vector<Reverse> reverse;};
    const bool group=eta>0 && detail::verification_workers==detail::max_dense_verification_workers;
    constexpr std::size_t segments_per_group=4;
    const auto nodes_per_group=group?segments_per_group*nodes_per_chunk:nodes_per_chunk;
    for(std::size_t level=1;level<levels.size();++level) for(std::size_t start=0;start<levels[level].size();start+=nodes_per_group) {
        const auto end=std::min(start+nodes_per_group,levels[level].size());std::vector<Work> work;
        std::vector<std::pair<const Inside*,const Inside*>> first;
        std::array<std::size_t,segments_per_group> first_ends{},second_ends{};
        std::size_t first_segments=0,second_segments=0;
        const bool segmented=group && end-start>nodes_per_chunk;
        for(std::size_t k=start;k<end;++k) {
            const auto id=levels[level][k];const auto& node=tree.nodes[id];const auto l=node.children[0],r=node.children[1];
            const unsigned internal=static_cast<unsigned>(!tree.nodes[l].leaf())+static_cast<unsigned>(!tree.nodes[r].leaf());
            Work current{id,first.size(),internal?1-eta:1,{}};first.emplace_back(&value(l),&value(r));
            if(eta>0) for(unsigned side=0;side<2;++side) {
                const auto child=node.children[side],c=node.children[1-side];if(tree.nodes[child].leaf()) continue;
                const auto a=tree.nodes[child].children[0],d=tree.nodes[child].children[1];
                current.reverse.push_back({first.size(),0,d,eta/(2*(1+static_cast<unsigned>(!tree.nodes[d].leaf())))});first.emplace_back(&value(a),&value(c));
                current.reverse.push_back({first.size(),0,a,eta/(2*(1+static_cast<unsigned>(!tree.nodes[a].leaf())))});first.emplace_back(&value(d),&value(c));
            }
            work.push_back(std::move(current));
            if(segmented && ((k+1-start)%nodes_per_chunk==0 || k+1==end))
                first_ends[first_segments++]=first.size();
        }
        auto raw=join_batched(first,std::span(first_ends).first(first_segments));
        score.bilinear_operations+=first.size();p.cache_stats.joins+=first.size();timing_count(TimingCounter::dtl_joins,first.size());
        std::vector<std::pair<const Inside*,const Inside*>> second;
        for(std::size_t k=0;k<work.size();++k) {
            for(auto& rev:work[k].reverse) {rev.outer=second.size();second.emplace_back(&raw[rev.inner],&value(rev.other));}
            if(segmented && ((k+1)%nodes_per_chunk==0 || k+1==work.size()) &&
               !second.empty() && (!second_segments || second_ends[second_segments-1]!=second.size()))
                second_ends[second_segments++]=second.size();
        }
        auto outer=join_batched(second,std::span(second_ends).first(second_segments));
        score.bilinear_operations+=second.size();p.cache_stats.joins+=second.size();timing_count(TimingCounter::dtl_joins,second.size());
        for(const auto& current:work) {
            std::vector<std::pair<double,const Inside*>> terms{{current.weight,&raw[current.base]}};
            for(const auto& rev:current.reverse) terms.emplace_back(rev.weight,&outer[rev.outer]);
            f[current.id]=add_term_views(terms);
        }
    }
    score.log_unconditional=log_probability(f[tree.root]);
    score.log_ascertainment_correction=p.ascertainment?-std::log(p.z):0;
    score.log_likelihood=score.log_unconditional+score.log_ascertainment_correction;
    return score;
}
ReconciliationScore UndatedDtl::evaluate(const Tree& tree,double eta) const {
    impl_->candidate_means.reset();
    impl_->spr_gap.reset();
    const Impl::RootMeansScope root_means{*impl_};
    impl_->discard_leaf_observations_if_limited();
    MemoryBudget::poll();
    return evaluate_optimized(tree,eta,nullptr);
}
std::optional<ReconciliationScore> detail::LosslessSprScore::score(const CandidateTreeView& view) {
    const auto& tree=view.tree();
    const auto& p=*model_.impl_;
    if(!p.lossless_spr || MemoryBudget::current() || !(eta_>=0. && eta_<=1.)) return {};
    if(view.spr_edits_.empty()) {
        const auto epoch=view.owner_.lock();
        if(!epoch || (!epoch->nni_endpoints && !epoch->roots)) return {};
    }
    TimingScope timing(TimingPhase::reconciliation_evaluate);
    const Row zero{p.n,negative_infinity};
    // Extinction is exactly zero. Consequently every diagonal is one,
    // there are no hidden events and the origin and label factors enter
    // once at the root. Keep the order of the five possible X1 terms.
    const auto join=[&](Row a,Row b) {
        if(a.id==p.n || b.id==p.n) return zero;
        if(a.id==b.id) {
            const auto mass=2*p.pd[a.id];
            return mass>0. ? Row{a.id,a.scale+b.scale+std::log(mass)} : zero;
        }
        const auto parent=p.species.nodes[a.id].parent;
        if(!parent || parent!=p.species.nodes[b.id].parent || p.ps[*parent]==0.) return zero;
        return Row{*parent,a.scale+b.scale+std::log(p.ps[*parent])};
    };
    const auto update=[&](NodeId id) {
        const auto& c=tree.nodes[id].children;
        const auto direct=join(rows_[c[0]],rows_[c[1]]);
        if(eta_==0. || (tree.nodes[c[0]].leaf() && tree.nodes[c[1]].leaf())) {
            rows_[id]=direct;
            return;
        }
        std::array<double,5> terms;
        std::size_t count=0;
        auto out=zero;
        const auto add=[&](double weight,Row row) {
            if(weight<=0. || row.id==p.n) return;
            const auto term=std::log(weight)+row.scale;
            terms[count++]=term;
            out.id=row.id;
            out.scale=std::max(out.scale,term);
        };
        add(1-eta_,direct);
        for(unsigned i=0;i<2;++i) {
            const auto& children=tree.nodes[c[i]].children;
            if(children.empty()) continue;
            const auto other=rows_[c[1-i]];
            for(unsigned k=0;k<2;++k) {
                const auto a=children[k],b=children[1-k];
                add(eta_/(tree.nodes[b].leaf()?2.:4.),join(join(rows_[a],other),rows_[b]));
            }
        }
        if(count>1) {
            double sum=0.;
            for(std::size_t i=0;i<count;++i) sum+=std::exp(terms[i]-out.scale);
            out.scale+=std::log(sum);
        }
        rows_[id]=out;
    };
    const bool same=!owner_.owner_before(view.owner_) && !view.owner_.owner_before(owner_);
    if(!same || (view.revision_!=revision_ && view.revision_!=revision_+1)) {
        owner_.reset();
        rows_.resize(tree.nodes.size());
        std::vector<unsigned> copies(p.leaf_index.size());
        for(auto id:postorder(tree)) {
            const auto& node=tree.nodes[id];
            if(node.leaf()) {
                const auto k=p.leaf_index.at(p.mapping.at(node.label));
                const auto s=p.context->leaf_nodes[k];
                ++copies[k];
                rows_[id]={s,std::log(p.ps[s])};
            } else update(id);
        }
        correction_=0.;
        for(auto n:copies) correction_-=std::lgamma(n+1.);
        owner_=view.owner_;
    } else if(view.revision_!=revision_) {
        for(auto id:view.changed_) if(!tree.nodes[id].leaf()) update(id);
    }
    revision_=view.revision_;
    const auto root=rows_[tree.root];
    const double raw=root.id==p.n || p.q[root.id]==0. ? negative_infinity :
        std::log(p.q[root.id])+root.scale+correction_;
    const double asc=p.ascertainment ? -std::log(p.z) : 0.;
    return ReconciliationScore{raw,asc,raw+asc,0};
}

std::optional<bool> detail::LosslessSprScore::has_support(const CandidateTreeView& view) {
    if(!score(view)) return std::nullopt;
    const auto id=rows_[view.tree().root].id;
    const auto& p=*model_.impl_;
    return id!=p.n && p.q[id]>0.;
}

bool UndatedDtl::can_screen_lossless_spr(const Tree& tree,double eta) const noexcept {
    return eta>=0. && eta<=1. && impl_->lossless_spr && tree.nodes.size()>=8191 && !MemoryBudget::current();
}
std::vector<std::array<NodeId,3>> UndatedDtl::lossless_spr_ancestors(const Tree& tree) const {
    const auto& p=*impl_;
    const auto up=[&](NodeId id){return p.species.nodes[id].parent.value_or(id);};
    std::vector<std::array<NodeId,3>> states(tree.nodes.size());
    for(auto id:postorder(tree)) {
        const auto& node=tree.nodes[id];
        const auto species=node.leaf()
            ? p.context->leaf_nodes[p.leaf_index.at(p.mapping.at(node.label))]
            : p.context->lca(states[node.children[0]][0],states[node.children[1]][0]);
        states[id]={species,up(species),up(up(species))};
    }
    return states;
}
bool UndatedDtl::zero_lossless_spr(const CandidateTreeView& view,double eta) const {
    return impl_->incompatible_without_loss(view.tree(),view.owner_,view.revision_,view.changed_,eta);
}
ReconciliationScore UndatedDtl::evaluate(const CandidateTreeView& view,double eta) const {
    if(impl_->candidate_means && (!(eta>0) || MemoryBudget::current())) impl_->candidate_means.reset();
    const Impl::CandidateUnwind candidate_scope{*impl_};
    const Impl::RootMeansScope root_means{*impl_};
    impl_->discard_leaf_observations_if_limited();
    MemoryBudget::poll();
    const auto& tree=view.tree();
    if(can_screen_lossless_spr(tree,eta) && !view.spr_edits_.empty()) {
        auto& p=*impl_;
        TimingScope screen(TimingPhase::reconciliation_evaluate);
        timing_count(TimingCounter::dtl_lossless_spr_checks);
        if(zero_lossless_spr(view,eta)) {
            timing_count(TimingCounter::dtl_lossless_spr_zero);
            const double correction=p.ascertainment?-std::log(p.z):0.;
            return {negative_infinity,correction,negative_infinity,0};
        }
    }
    return evaluate_optimized(tree,eta,&view);
}
ReconciliationScore UndatedDtl::evaluate_optimized(const Tree& tree,double eta,const CandidateTreeView* view) const {
    if(impl_->reference_solve==ReferenceSolve::batched) return evaluate_batched(tree,eta);
    if(!impl_->reuse_inside) return evaluate_legacy(tree,eta);
    TimingScope timing(TimingPhase::reconciliation_evaluate);
    if(!(eta>=0&&eta<=1&&std::isfinite(eta))) invalid("X1 eta must be in [0,1]");
    if(tree.unrooted) unsupported("Undated reconciliation currently requires an explicitly rooted binary gene tree");
    const bool large_family=impl_->n>=31&&tree.nodes.size()>=127;
    if(!impl_->use_lru&&large_family) {
        // The first large-tree call has no retained entries. If this backend
        // previously evaluated a small tree, discard its untracked cache once.
        impl_->compact_cache.clear();impl_->compact_raw.clear();impl_->cache_stats.bytes=0;impl_->use_lru=true;
    }
    const bool lazy=impl_->optimized_solve==OptimizedSolve::tree_elimination&&large_family;
    const bool large_inside=lazy && impl_->n>=511 && tree.nodes.size()>=8191;
    const bool release_children=large_inside && eta==0;
    const bool ancestor_joins=large_inside && impl_->triangular;
    // Medium transfer problems can share the ordered copy-count representation
    // of ancestor rows. This choice depends only on the backend's species tree
    // and remains unchanged for the lifetime of its cached rows.
    const auto count_storage=impl_->optimized && !impl_->triangular && impl_->n>=63 && impl_->n<=511
        ? CopyCountStorage::compact : CopyCountStorage::dense;
    if(ancestor_joins!=impl_->compact_ancestors) {
        impl_->compact_cache.clear();
        impl_->compact_raw.clear();
        impl_->cache_lru.clear();
        impl_->clear_directions();
        impl_->cache_stats.bytes=0;
        impl_->compact_ancestors=ancestor_joins;
    }
    const bool release_grandchildren=lazy && eta>0 && impl_->n>=511 && tree.nodes.size()>=8191;
    const auto requested_limits=InsideCacheBudget::current();
    auto inside_limits=requested_limits;
    const InsideCacheLimits default_inside_limits;
    const bool default_large_x1 = release_grandchildren && impl_->optimized &&
        !MemoryBudget::current() && requested_limits.bytes == default_inside_limits.bytes &&
        requested_limits.entries == default_inside_limits.entries;
    if (default_large_x1 && impl_->triangular) {
        // Store compact rows for the clades and the raw joins of their X1
        // rotations. The byte limit still bounds both kinds of entry.
        constexpr std::size_t max_compact_entries = 65536;
        inside_limits.entries = std::max(inside_limits.entries,
            2 * std::min(tree.nodes.size(), max_compact_entries / 2));
    }
    const bool means_allowed=lazy && impl_->optimized && !impl_->triangular && eta>0 &&
        impl_->n<511 && !MemoryBudget::current() && inside_limits.entries>=1024;
    const bool small_cache=means_allowed && impl_->n<63 && inside_limits.bytes>=1024*1024;
    const bool medium_cache=means_allowed && impl_->n>=63 && inside_limits.bytes>=4*1024*1024 &&
        impl_->reference_ready &&
        impl_->optimized_recipients==OptimizedRecipients::positive_exceptions &&
        impl_->prepare_paired_means_cache();
    const bool cache_means=small_cache || medium_cache;
    if(cache_means) {
        // Reserve the recent projection table before admitting inside rows.
        if(small_cache) inside_limits.entries-=Impl::mean_slots;
        inside_limits.bytes-=Impl::mean_slots*(sizeof(Impl::MeanSlot)+impl_->n*sizeof(double));
    } else if(!impl_->root_means_active&&!impl_->recent_means.empty()) {
        std::vector<Impl::MeanSlot>().swap(impl_->recent_means);
    }
    // A dense row occupies far more of the cache. Keep completed clades
    // that save a substantial traversal before admitting transient joins.
    const auto owner=view?view->owner_.lock():std::shared_ptr<const detail::CandidateEpoch>{};
    // During a large eta scan every short-lived profile trial can evict
    // the entire directional cache. Reserve it for expensive clades so
    // repeated eta values can reach them on the next root.
    const auto root_limits=RootCacheBudget::current_for(this);
    const bool deep_profile=large_inside && impl_->active_root_eta_profile &&
        root_limits.bytes==RootCacheLimits{}.bytes && root_limits.entries==RootCacheLimits{}.entries &&
        tree.nodes.size()>=16383 && tree.nodes.size()<=32767 && impl_->root_reuse &&
        !impl_->fixed_root_eta && owner && owner->roots && supports_positive_nni_workers() &&
        requested_limits.bytes==default_inside_limits.bytes &&
        requested_limits.entries==default_inside_limits.entries;
    const bool retain_deep_clades = deep_profile ||
        (default_large_x1 && !impl_->triangular && !impl_->root_reuse);
    unsigned minimum_dense_height=4;
#if AIOI_ARM_OUTSIDE_SOURCE
    if (retain_deep_clades && !deep_profile && impl_->large_positive_nni_worker) {
        // A worker revisits adjacent placements. Keep the extra height-three
        // clades only with enough room for their dense species rows.
        inside_limits.bytes=128ULL*1024*1024;
        inside_limits.entries=8192;
        minimum_dense_height=3;
    }
#endif
    // The deep-clade cache omits leaves. Preserve each observed species'
    // exact row within this immutable rate generation. Fresh leaf tokens
    // keep the clade and rotation caches in their ordinary order.
    constexpr std::size_t leaf_storage_limit=32*1024*1024;
    const auto species_count=impl_->leaf_index.size();
    const auto leaf_row_bytes=sizeof(Inside)+impl_->n*sizeof(double)+
        (count_storage==CopyCountStorage::compact?2:species_count)*sizeof(unsigned);
    const bool reuse_observations=retain_deep_clades && !deep_profile &&
        species_count<=leaf_storage_limit/leaf_row_bytes && std::fegetround()==FE_TONEAREST;
    if(reuse_observations && impl_->leaf_observations.empty())
        impl_->leaf_observations.resize(species_count);
    impl_->cache_stats.effective_entry_limit = inside_limits.entries;
    impl_->constrain_cache(inside_limits);
    // A fixed-tree evaluation can revisit the same mapped pair at several
    // cherries and X1 rotations. Reuse only two identical observed rows
    // from this numerical generation, independent of eta and copy labels.
    std::vector<Impl::Value> observed_pairs(reuse_observations && !view ? species_count : 0);
    const bool same_producer=owner&&impl_->prepared_owner.lock()==owner;
    if(!same_producer) impl_->candidate_means.reset();
    const bool large_proposal=release_children && owner && !owner->roots && !impl_->root_reuse;
    if(!large_proposal || !same_producer) impl_->retain_large_clades=false;
    const auto previous_evictions=impl_->cache_stats.lru_evictions;
    const bool consecutive=same_producer&&(view->revision_==impl_->prepared_revision||view->revision_==impl_->prepared_revision+1);
    const bool spr=lazy && owner && !owner->roots && !view->spr_edits_.empty() &&
        view->spr_edits_.size()<=Impl::SprGap::max_edits && !MemoryBudget::current();
    if(!spr || !same_producer) impl_->spr_gap.reset();
    const bool gap=spr && same_producer && !consecutive && view->revision_>impl_->prepared_revision && impl_->spr_gap;
    impl_->prepared_owner.reset();
    bool prepared=false;
    if(gap) prepared=impl_->prepare_frontier(tree,{},view->spr_edits_);
    else if(lazy && consecutive)
        prepared=impl_->prepare_frontier(tree,view->revision_==impl_->prepared_revision?std::span<const NodeId>{}:view->changed_);
    if(!prepared) impl_->prepare_inside(tree);
    impl_->prepared_owner=owner;if(view) impl_->prepared_revision=view->revision_;
    TimingScope recur(TimingPhase::dtl_inside_recur);
    if(impl_->root_reuse) {
        if(!(prepared&&owner->roots)&&!impl_->same_root_graph(tree)) {
            // A topology or mapped-tip edit is not another root of this layout.
            // Continue normal scoring, with every borrowed direction discarded.
            impl_->clear_directions();impl_->root_reuse=false;
        }
    }
    ReconciliationScore score;
    // Reuse only empty memo slots. Every visited owner is released at return
    // or unwind, exactly within this evaluation; no new numeric retention.
    std::vector<Impl::Value> local_values;
    if(lazy) impl_->evaluation_values.resize(tree.nodes.size());else local_values.resize(tree.nodes.size());
    auto& f=lazy?impl_->evaluation_values:local_values;
    struct MemoReset {
        Impl* model;bool active;
        ~MemoReset() {if(active) {for(auto id:model->evaluation_touched) model->evaluation_values[id].reset();model->evaluation_touched.clear();}}
    } reset{impl_.get(),lazy};
    const auto bits=std::bit_cast<std::uint64_t>(eta);
    const bool root_means=impl_->fixed_root_eta && bits==impl_->fixed_root_eta &&
        impl_->root_reuse && owner && owner->roots && lazy && impl_->optimized && !impl_->triangular &&
        impl_->n>=511 && impl_->reference_ready &&
        impl_->optimized_recipients==OptimizedRecipients::positive_exceptions &&
        !MemoryBudget::current() && impl_->root_means_fit();
    if(!root_means || !same_producer) impl_->clear_root_means();
    const bool use_token_means=cache_means||(root_means&&impl_->prepare_root_means());
    const auto eta_text_bytes=std::to_string(bits).size()+1;
    const bool cache_constant_cherries=deep_profile || (eta>0&&requested_limits.bytes>64*1024*1024);
    const bool parent_projections_eligible=release_grandchildren && owner &&
        impl_->optimized && !impl_->triangular && impl_->reference_ready &&
        impl_->optimized_recipients==OptimizedRecipients::positive_exceptions &&
        !MemoryBudget::current() && requested_limits.entries==default_inside_limits.entries &&
        requested_limits.bytes==default_inside_limits.bytes;
    const bool reuse_parent_projections=parent_projections_eligible && !owner->roots && !impl_->root_reuse;
    constexpr std::size_t candidate_means_budget=4*1024*1024;
    const bool candidate_table_fits=
        impl_->n<=(candidate_means_budget-sizeof(Impl::CandidateMeans))/(Impl::mean_slots*sizeof(double));
    const bool reuse_candidate_means=reuse_parent_projections && candidate_table_fits;
    if(!reuse_candidate_means) impl_->candidate_means.reset();
    std::array<std::vector<double>,6> parent_projections;
    std::unique_ptr<Impl::CandidateMeans> profile_table;
    const RootCacheLimits default_root_limits;
    constexpr RootCacheLimits explicit_root_limits{256 * 1024 * 1024, 16'384};
    if(parent_projections_eligible && owner->roots && impl_->root_reuse && impl_->active_root_eta_profile &&
        !impl_->fixed_root_eta && !use_token_means && candidate_table_fits &&
        ((root_limits.entries==default_root_limits.entries && root_limits.bytes==default_root_limits.bytes) ||
         (root_limits.entries==explicit_root_limits.entries && root_limits.bytes==explicit_root_limits.bytes))) {
        // Profile trials can change eta or owner. Both the table and its zeroed
        // tags belong to this one evaluation. Admit all scratch before use.
        try {
            profile_table=std::make_unique<Impl::CandidateMeans>(impl_->n);
            for(auto& column:parent_projections) column.reserve(impl_->n);
        } catch(const std::bad_alloc&) {
            profile_table.reset();
            decltype(parent_projections){}.swap(parent_projections);
        }
    }
    const bool recycle=impl_->small_profile_worker && small_cache && tree.nodes.size()<=1997 &&
        owner && owner->roots && impl_->root_reuse && impl_->active_root_eta_profile && !impl_->fixed_root_eta &&
        requested_limits.entries==default_inside_limits.entries && requested_limits.bytes==default_inside_limits.bytes &&
        root_limits.entries==default_root_limits.entries && root_limits.bytes==default_root_limits.bytes;
    auto score_inside=[&]<bool UseProjections>() {
        auto* table=profile_table.get();
        if constexpr (UseProjections) {
            if(reuse_candidate_means) {
                try {
                    if(!impl_->candidate_means)
                        impl_->candidate_means=std::make_unique<Impl::CandidateMeans>(impl_->n);
                    for(auto& column:parent_projections) column.reserve(impl_->n);
                    table=impl_->candidate_means.get();
                    table->tokens.fill(0);
                } catch(const std::bad_alloc&) {
                    impl_->candidate_means.reset();
                }
            }
        }
        std::array<std::uint64_t,6> operands{};
        unsigned operand_count=0,projected=0;
        auto b=[&](const Impl::Value& u,const Impl::Value& v,std::optional<NodeId> species_lca={})->Impl::Value {
            const auto key=std::make_pair(u->token,v->token);
            if(eta>0 && !retain_deep_clades) {const auto found=impl_->compact_raw.find(key);if(found!=impl_->compact_raw.end()) {impl_->touch_cache(found->second.position);++impl_->cache_stats.raw_join_hits;timing_count(TimingCounter::dtl_raw_hits);return found->second.value;}}
            auto* observed_pair=u->support && u->support<=observed_pairs.size() && u->support==v->support
                ? &observed_pairs[u->support-1] : nullptr;
            if(observed_pair && *observed_pair) {
                ++impl_->cache_stats.raw_join_hits;
                timing_count(TimingCounter::dtl_raw_hits);
                return *observed_pair;
            }
            ++score.bilinear_operations;++impl_->cache_stats.joins;timing_count(TimingCounter::dtl_joins);
            Inside joined;
            if constexpr (UseProjections) {
                const auto select=[&](std::uint64_t token) {
                    for(unsigned i=0;i<operand_count;++i) if(operands[i]==token) {
                        const auto bit=1U<<i;
                        return std::pair{RecipientProjection{&parent_projections[i],(projected&bit)!=0},bit};
                    }
                    return std::pair{RecipientProjection{},0U};
                };
                auto [left,left_bit]=select(u->token);
                auto [right,right_bit]=select(v->token);
                if(table) {
                    const bool collision=table->collides(u->token,v->token,left,right);
                    const auto u_destination=table->lookup(u->token,left,impl_->n);
                    const auto v_destination=collision ? Impl::CandidateMeans::Slot{} :
                        table->lookup(v->token,right,impl_->n);
                    // A same-token hit filled the common parent projection.
                    // A same-token miss keeps the original two fused outputs.
                    if(collision && u->token==v->token) right.held=left.held;
                    joined=join_impl<true>(u->inside,v->inside,false,count_storage,0,0,left,right);
                    table->publish(u_destination,u->token,left,impl_->n);
                    table->publish(v_destination,v->token,right,impl_->n);
                } else joined=join_impl<true>(u->inside,v->inside,false,count_storage,0,0,left,right);
                projected|=left_bit|right_bit;
            } else if(species_lca) {
                joined=impl_->join_ancestors({u->inside,u->support},{v->inside,v->support},*species_lca);
            } else {
                if(recycle) {
                    auto reused=impl_->recycle_raw(key,u->inside,v->inside,inside_limits);
                    if(reused) return reused;
                }
                joined=join_impl(u->inside,v->inside,impl_->triangular,count_storage,
                                 use_token_means?u->token:0,use_token_means?v->token:0);
            }
            auto value=std::make_shared<Impl::CachedInside>(Impl::CachedInside{std::move(joined),impl_->next_token++,species_lca.value_or(0)});
            if(eta>0 && !retain_deep_clades) {
                const auto bytes=Impl::inside_bytes(value->inside)+sizeof(key)+(impl_->use_lru?128:0);impl_->reserve_cache(bytes,inside_limits);
                if(inside_limits.entries&&bytes<=inside_limits.bytes) {auto entry=impl_->compact_raw.emplace(key,Impl::RawEntry{value,{}}).first;impl_->cache_stats.bytes+=bytes;impl_->remember_cache(true,key,bytes,entry->second.position);}
            }
            if(observed_pair) *observed_pair=value;
            return value;
        };
        // Large-species elimination can reuse a complete cached F without visiting
        // its descendants. X1 explicitly requests its grandchildren when needed;
        // raw B and channel-applied F retain separate identities. Small models keep
        // the historical traversal/cache provenance for the regression cohort.
        auto value=[&](auto&& self,NodeId id)->void {
            if(f[id]) return;
            if(lazy) impl_->evaluation_touched.push_back(id);
            const auto& node=tree.nodes[id];const auto shape=impl_->plan[id];
            // A cherry has no eligible internal child, hence no X1 term. Keeping
            // its F token across eta trials also reuses raw joins of constant
            // cherries/tips. Preserve historical default-cache accounting.
            const bool constant_cherry=cache_constant_cherries&&node.children.size()==2&&
                tree.nodes[node.children[0]].leaf()&&tree.nodes[node.children[1]].leaf();
            const auto eta_bits=node.leaf()||constant_cherry?std::uint64_t{0}:bits;
            const auto key=std::make_pair(eta_bits,shape->token);
            NodeId excluded=tree.root;
            if(id!=tree.root) {excluded=*node.parent;if(excluded==tree.root) {const auto& c=tree.nodes[tree.root].children;excluded=c[c[0]==id?1:0];}}
            const auto direction_key=Impl::DirectionKey{eta_bits,id,excluded};
            const bool directional=impl_->root_reuse&&id!=tree.root &&
                (!deep_profile || (!node.leaf() && !constant_cherry));
            const auto direction=directional?impl_->directions.find(direction_key):impl_->directions.end();
            const bool direction_missing=direction==impl_->directions.end();
            const auto found=impl_->compact_cache.find(key);
            // Prefer the existing canonical cache to preserve its numerical
            // provenance. Retained directions survive its whole-cache eviction.
            if(found!=impl_->compact_cache.end()) {
                impl_->touch_cache(found->second.position);
                f[id]=found->second.value;++impl_->cache_stats.subtree_hits;timing_count(TimingCounter::dtl_subtree_hits);
                if(directional&&direction_missing) impl_->store_direction(direction_key,shape,f[id],root_limits);
                return;
            }
            if(direction!=impl_->directions.end()&&direction->second.shape==shape) {
                f[id]=direction->second.value;++impl_->cache_stats.directional_hits;timing_count(TimingCounter::dtl_directional_hits);return;
            }
            if(node.leaf()) {
                Inside row;
                const auto mapped=impl_->dependencies[id].species;
                if(ancestor_joins) row=impl_->ancestor_leaf(shape->species_lca,static_cast<unsigned>(mapped));
                else if(reuse_observations) {
                    auto& observation=impl_->leaf_observations[mapped];
                    if(observation.values.empty()) observation=leaf_impl(node.label,count_storage);
                    row=observation;
                } else row=leaf_impl(node.label,count_storage);
                f[id]=std::make_shared<Impl::CachedInside>(Impl::CachedInside{
                    std::move(row),impl_->next_token++,reuse_observations?mapped+1:shape->species_lca});
            }
            else {
                const auto l=node.children[0],r=node.children[1];
                if(lazy) {
                    self(self,l);self(self,r);
                    if(eta>0) for(auto child:node.children) if(!tree.nodes[child].leaf())
                        for(auto grandchild:tree.nodes[child].children) self(self,grandchild);
                }
                if constexpr (UseProjections) {
                    // All recursive work is complete. Only live F operands of
                    // this parent can contribute projections to its rotations.
                    operand_count=0;
                    projected=0;
                    for(auto child:node.children) {
                        operands[operand_count++]=f[child]->token;
                        for(auto grandchild:tree.nodes[child].children)
                            operands[operand_count++]=f[grandchild]->token;
                    }
                }
                const auto lca=ancestor_joins ? std::optional{shape->species_lca} : std::nullopt;
                if(eta==0 && impl_->triangular) {
                    // The normalized ordinary join is the sole term with
                    // weight one. Reuse it without a second dense row copy
                    // and normalization. Zero-mass rows are already zeroed.
                    f[id]=b(f[l],f[r],lca);
                } else {
                    const unsigned internal=static_cast<unsigned>(!tree.nodes[l].leaf())+static_cast<unsigned>(!tree.nodes[r].leaf());
                    // A binary node has the base term and at most two terms per
                    // internal child. Retain all five owners across cache eviction.
                    std::array<Impl::Value,5> owners;
                    std::array<std::pair<double,const Inside*>,5> terms;
                    std::size_t term_count=0;
                    auto term=[&](double weight,Impl::Value value) {
                        terms[term_count]={weight,&value->inside};owners[term_count++]=std::move(value);
                    };
                    term(internal?1-eta:1,b(f[l],f[r],lca));
                    if(eta>0) for(unsigned side=0;side<2;++side) {
                        const auto child=node.children[side],c=node.children[1-side];
                        if(tree.nodes[child].leaf()) continue;
                        const auto a=tree.nodes[child].children[0],d=tree.nodes[child].children[1];
                        // The intermediate pair may span a smaller species
                        // subtree. Each completed rotation covers the full clade.
                        auto inside_join=[&](NodeId first,NodeId second) {
                            const auto pair_lca=ancestor_joins ? std::optional{impl_->context->lca(
                                impl_->plan[first]->species_lca,impl_->plan[second]->species_lca)} : std::nullopt;
                            return b(f[first],f[second],pair_lca);
                        };
                        term(eta/(2*(1+static_cast<unsigned>(!tree.nodes[d].leaf()))),b(inside_join(a,c),f[d],lca));
                        term(eta/(2*(1+static_cast<unsigned>(!tree.nodes[a].leaf()))),b(inside_join(d,c),f[a],lca));
                    }
                    const auto active_terms=std::span(terms).first(term_count);
                    auto mixture=lca ? impl_->add_ancestor_terms(active_terms) : add_term_views(active_terms);
                    f[id]=std::make_shared<Impl::CachedInside>(Impl::CachedInside{std::move(mixture),impl_->next_token++,lca.value_or(0)});
                }
                // With no virtual joins, this parent was the final consumer of
                // both memo slots. The LRU keeps its own owners under its budget.
                if(release_children) {f[l].reset();f[r].reset();}
                // X1 last reads these memo slots in the completed rotations.
                // Immediate children stay live for their parent's rotations.
                if(release_grandchildren)
                    for(auto child:node.children)
                        for(auto grandchild:tree.nodes[child].children) f[grandchild].reset();
            }
            if(deep_profile) {
                // Leaves and pairs of leaves do not depend on eta. Share these by
                // canonical shape, and keep the expensive clades by direction.
                if(!node.leaf() && !constant_cherry) {
                    if(directional && direction_missing && Impl::bounded_height(*shape,11)>=11)
                        impl_->store_direction(direction_key,shape,f[id],root_limits);
                    return;
                }
            } else if (retain_deep_clades && Impl::bounded_height(*shape, minimum_dense_height) < minimum_dense_height)
                return;
            if(impl_->retain_large_clades) {
                // Preserve checkpoints at alternate shallow heights and retain
                // all deep clades whose descendants would be costly to rebuild.
                const auto height=Impl::bounded_height(*shape,8);
                if(height<2 || height%2) return;
            }
            // Retain the canonical key charge; the row charge follows its
            // actual dense or compact storage.
            const auto bytes=Impl::inside_bytes(f[id]->inside)+shape->text_bytes+(node.leaf()?0:constant_cherry?2:eta_text_bytes)+(impl_->use_lru?128:0);
            impl_->reserve_cache(bytes,inside_limits);
            if(inside_limits.entries&&bytes<=inside_limits.bytes) {auto entry=impl_->compact_cache.emplace(key,Impl::CompactEntry{shape,f[id],{}}).first;impl_->cache_stats.bytes+=bytes;impl_->remember_cache(false,key,bytes,entry->second.position);}
            if(directional&&direction_missing) impl_->store_direction(direction_key,shape,f[id],root_limits);
        };
        if(lazy) value(value,tree.root);else for(auto id:impl_->plan_order) value(value,id);
    };
    if(reuse_parent_projections || profile_table) score_inside.template operator()<true>();
    else score_inside.template operator()<false>();
    // Replacing more than the entire clade cache on one proposal is a
    // measured loss of locality. Other cursors retain their normal admission.
    if(large_proposal && impl_->cache_stats.lru_evictions-previous_evictions>impl_->compact_cache.size())
        impl_->retain_large_clades=true;
    const auto& root_inside=f[tree.root]->inside;
    score.log_unconditional=ancestor_joins
        ? impl_->ancestor_log_probability({root_inside,f[tree.root]->support})
        : log_probability(root_inside);
    score.log_ascertainment_correction=impl_->ascertainment?-std::log(impl_->z):0;
    score.log_likelihood=score.log_unconditional+score.log_ascertainment_correction;
    if(spr) {
        if(!impl_->spr_gap) impl_->spr_gap.emplace(Impl::SprGap{});
        auto& saved=*impl_->spr_gap;
        saved.count=view->spr_edits_.size();
        std::copy(view->spr_edits_.begin(),view->spr_edits_.end(),saved.previous.begin());
        if(gap && prepared) timing_count(TimingCounter::dtl_spr_gap_hits);
    }
    return score;
}
ReconciliationScore UndatedDtl::parallel_rate_score(const Tree& tree,double eta,unsigned lanes) const {
    const auto& model=*impl_;
    const auto raw_join=[](const UndatedDtl& lane,const Inside& first,const Inside& second) {
        timing_count(TimingCounter::dtl_joins);
        return lane.join(first,second);
    };
    TimingScope timing(TimingPhase::reconciliation_evaluate);
    std::vector<Inside> rows(tree.nodes.size());
    std::vector<const Inside*> inputs(tree.nodes.size());
    std::vector<Inside> observations(model.leaf_index.size());
    const bool split_subtrees=lanes>2;
    std::vector<std::size_t> height(split_subtrees ? 0 : tree.nodes.size());
    std::vector<std::vector<NodeId>> levels;
    const auto order=postorder(tree);
    for(auto id:order) {
        const auto& node=tree.nodes[id];
        if(node.leaf()) {
            const auto species=model.leaf_index.at(model.mapping.at(node.label));
            auto& row=observations[species];
            if(row.values.empty()) row=leaf(node.label);
            inputs[id]=&row;
            continue;
        }
        if(!split_subtrees) {
            const auto l=node.children[0],r=node.children[1];
            const auto slot=std::max(height[l],height[r]);
            height[id]=slot+1;
            if(levels.size()<=slot) levels.resize(slot+1);
            levels[slot].push_back(id);
        }
        inputs[id]=&rows[id];
    }
    // Keep only the repeated ordered pair of identical leaf observations.
    // Populate this bank before any worker reads it.
    std::vector<Inside> same_species_pairs(observations.size());
    std::vector<unsigned char> seen(observations.size(),0);
    const auto note_pair=[&](NodeId a,NodeId b) {
        if(!tree.nodes[a].leaf() || !tree.nodes[b].leaf() || inputs[a]!=inputs[b]) return;
        const auto index=static_cast<std::size_t>(inputs[a]-observations.data());
        if(seen[index]==2) return;
        if(++seen[index]==2) same_species_pairs[index]=raw_join(*this,*inputs[a],*inputs[b]);
    };
    for(auto id:order) {
        if(tree.nodes[id].leaf()) continue;
        const auto& children=tree.nodes[id].children;
        note_pair(children[0],children[1]);
        if(eta>0) for(unsigned side=0;side<2;++side) {
            const auto& child=tree.nodes[children[side]];
            for(auto grandchild:child.children) note_pair(grandchild,children[1-side]);
        }
    }
    const auto score=[&](const UndatedDtl& lane,NodeId id) {
        const auto& children=tree.nodes[id].children;
        const bool internal=!tree.nodes[children[0]].leaf() || !tree.nodes[children[1]].leaf();
        std::array<Inside,5> raw;
        std::array<std::pair<double,const Inside*>,5> terms;
        std::size_t size=0;
        const auto append=[&](double weight,Inside inside_row) {
            raw[size]=std::move(inside_row);
            terms[size]={weight,&raw[size]};
            ++size;
        };
        const auto b=[&](NodeId a,NodeId b) {
            if(tree.nodes[a].leaf() && tree.nodes[b].leaf() && inputs[a]==inputs[b]) {
                const auto& row=same_species_pairs[static_cast<std::size_t>(inputs[a]-observations.data())];
                if(!row.values.empty()) {
                    timing_count(TimingCounter::dtl_raw_hits);
                    return row;
                }
            }
            return raw_join(lane,*inputs[a],*inputs[b]);
        };
        append(internal?1-eta:1,b(children[0],children[1]));
        if(eta>0) for(unsigned direction=0;direction<2;++direction) {
            const auto child=children[direction],c=children[1-direction];
            if(tree.nodes[child].leaf()) continue;
            const auto a=tree.nodes[child].children[0],d=tree.nodes[child].children[1];
            append(eta/(2*(1+static_cast<unsigned>(!tree.nodes[d].leaf()))),raw_join(lane,b(a,c),*inputs[d]));
            append(eta/(2*(1+static_cast<unsigned>(!tree.nodes[a].leaf()))),raw_join(lane,b(d,c),*inputs[a]));
        }
        rows[id]=add_term_views(std::span(terms).first(size));
        // A node's grandparent is its last consumer under the X1 rule.
        // Leaf inputs borrow the observed-species bank and are never freed here.
        for(auto child:children)
            for(auto grandchild:tree.nodes[child].children)
                if(!tree.nodes[grandchild].leaf()) rows[grandchild]={};
    };
    auto* session=TimingSession::current();
    if(split_subtrees) {
        // Assign independent postorder intervals to workers with private
        // rate solvers. Join before the parent above each interval can
        // consume the rows retained for rotations through its children.
        struct Block {std::size_t first,last;};
        std::vector<Block> blocks;
        std::vector<NodeId> trunk;
        std::vector<std::size_t> sizes(tree.nodes.size(),1);
        for(auto id:order) for(auto c:tree.nodes[id].children) sizes[id]+=sizes[c];
        const auto limit=std::max<std::size_t>(64,order.size()/(lanes*4));
        for(std::size_t end=order.size();end;) {
            const auto id=order[end-1];
            if(sizes[id]>limit) {
                trunk.push_back(id);
                --end;
            } else {
                if(sizes[id]>1) blocks.push_back({end-sizes[id],end});
                end-=sizes[id];
            }
        }
        std::atomic<std::size_t> next=0;
        const auto run=[&](const UndatedDtl& owner) {
            for(;;) {
                const auto index=next.fetch_add(1,std::memory_order_relaxed);
                if(index>=blocks.size()) return;
                const auto block=blocks[index];
                for(auto i=block.first;i<block.last;++i)
                    if(!tree.nodes[order[i]].leaf()) score(owner,order[i]);
            }
        };
        std::vector<std::future<TimingSession::WorkerMetrics>> work;
        for(unsigned i=1;i<lanes && i<blocks.size();++i)
            work.push_back(std::async(std::launch::async,[&] {
                TimingSession local(session!=nullptr);
                const auto worker=with_parameters(model.parameters);
                run(*worker);
                return local.worker_metrics();
            }));
        run(*this);
        for(auto& task:work) {
            const auto metrics=task.get();
            if(session) session->merge_worker(metrics,static_cast<unsigned>(work.size()+1));
        }
        for(auto i=trunk.rbegin();i!=trunk.rend();++i) score(*this,*i);
    } else {
        const auto worker=with_parameters(model.parameters);
        for(const auto& level:levels) {
            if(level.size()>=16) {
                const auto middle=level.size()/2;
                auto pending=std::async(std::launch::async,[&] {
                    TimingSession local(session!=nullptr);
                    for(std::size_t i=middle;i<level.size();++i) score(*worker,level[i]);
                    return local.worker_metrics();
                });
                for(std::size_t i=0;i<middle;++i) score(*this,level[i]);
                const auto metrics=pending.get();
                if(session) session->merge_worker(metrics,2);
            } else {
                for(auto id:level) score(*this,id);
            }
        }
    }
    const double correction=model.ascertainment?-std::log(model.z):0;
    const double unconditioned=log_probability(*inputs[tree.root]);
    return {unconditioned,correction,unconditioned+correction,0};
}


// A marked inside message carries the sum of history weights and the sum
// weighted by X block count. Keep separate scales for very rare events.
// Child references point only to stable directed messages, never to raw joins.
template<class Leaf,class Join,class Project>
static Json marked_root_mixture(const Tree& gene,double correction,const std::string& score_key,
                                Leaf leaf,Join join,Project project) {
    struct Mark {
        Inside mass;
        std::optional<Inside> count;
        const Mark* child[2]{};
    };
    const auto order=postorder(gene);
    for(auto id:order) if(!gene.nodes[id].leaf() && gene.nodes[id].children.size()!=2)
        unsupported("Root averaging requires binary trees");
    auto raw=[&](const Mark& a,const Mark& b) {
        Mark r{join(a.mass,b.mass),{}};
        if(a.count) r.count=join(*a.count,b.mass);
        if(b.count) {
            auto other=join(a.mass,*b.count);
            r.count=r.count ? add_terms({{1,*r.count},{1,other}}) : std::move(other);
        }
        return r;
    };
    auto combine=[&](const Mark& a,const Mark& b,double eta) {
        auto out=raw(a,b);
        out.child[0]=&a;
        out.child[1]=&b;
        if(eta==0 || (!a.child[0] && !b.child[0])) return out;
        std::vector<std::pair<double,Inside>> mass,count;
        if(eta<1) {
            if(out.count) count.emplace_back(1-eta,std::move(*out.count));
            mass.emplace_back(1-eta,std::move(out.mass));
        }
        for(unsigned i=0;i<2;++i) {
            const auto& side=*out.child[i];
            if(!side.child[0]) continue;
            for(unsigned j=0;j<2;++j) {
                const auto& c=*side.child[1-j];
                const auto w=eta/(c.child[0]?4:2);
                auto term=raw(raw(*side.child[j],*out.child[1-i]),c);
                if(term.count) count.emplace_back(w,std::move(*term.count));
                count.emplace_back(w,term.mass); // One additional X at this parent.
                mass.emplace_back(w,std::move(term.mass));
            }
        }
        out.mass=add_terms(mass);
        out.count=add_terms(count);
        return out;
    };
    auto plus=[](double a,double b) {
        if(a<b) std::swap(a,b);
        return b==negative_infinity ? a : a+std::log1p(std::exp(b-a));
    };
    double total=negative_infinity,marked=negative_infinity;
    std::array<double,11> scores{};
    std::size_t roots=0;
    for(std::size_t k=0;k<scores.size();++k) {
        const double eta=double(k)/10;
        const double log_prior=std::log(k==0?.5:.05);
        roots=0;
        scores[k]=negative_infinity;
        auto add_root=[&](const Mark& m) {
            ++roots;
            scores[k]=plus(scores[k],project(m.mass));
            if(m.count) marked=plus(marked,log_prior+project(*m.count));
        };
        // Suppress the input degree-two root. Each remaining edge is
        // visited once, including the joined edge at the original root.
        std::vector<Mark> up(gene.nodes.size()),down(gene.nodes.size());
        for(auto id:order) {
            const auto& node=gene.nodes[id];
            if(node.leaf()) up[id].mass=leaf(node.label);
            else up[id]=combine(up[node.children[0]],up[node.children[1]],eta);
        }
        add_root(up[gene.root]);
        for(auto it=order.rbegin();it!=order.rend();++it) {
            const auto id=*it;
            if(id==gene.root || gene.nodes[id].leaf()) continue;
            const auto parent=*gene.nodes[id].parent;
            const auto& pc=gene.nodes[parent].children;
            const auto& outer=parent==gene.root ? up[pc[pc[0]==id?1:0]] : down[id];
            const auto& c=gene.nodes[id].children;
            for(unsigned j=0;j<2;++j) {
                down[c[j]]=combine(outer,up[c[1-j]],eta);
                add_root(combine(down[c[j]],up[c[j]],eta));
            }
        }
        total=plus(total,log_prior+scores[k]);
    }
    if(total==negative_infinity) return Json::Object{{"status",std::string("infeasible")}};
    const double expected=std::exp(marked-total);
    if(!std::isfinite(total) || !std::isfinite(expected))
        throw Error(ExitCode::numerical,"Invalid root-averaged X1 moment");
    double mean_eta=0;
    Json::Array weights;
    for(std::size_t k=0;k<scores.size();++k) {
        const double w=std::exp(scores[k]+std::log(k==0?.5:.05)-total);
        weights.emplace_back(w);
        mean_eta+=w*double(k)/10;
    }
    return Json::Object{{"status",std::string("ok")},{"affects_primary_fit",false},
        {"roots",double(roots)},{"eta_weights",weights},{"mean_eta",std::clamp(mean_eta,0.,1.)},
        {"mean_X",expected},{score_key,total+correction}};
}

Json detail::x1_root_mixture(const UndatedDtl& dtl,const Tree& gene) {
    return marked_root_mixture(gene,dtl.evaluate(gene,0).log_ascertainment_correction,
        "log_marginal_reconciliation",
        [&](const auto& label){return dtl.leaf(label);},
        [&](const Inside& a,const Inside& b){return dtl.join(a,b);},
        [&](const Inside& x){return dtl.log_probability(x);});
}

// A separate, count-conditioned model of a single-species copy tree.
// The split probability belongs to H, including each virtual raw join.
// For sizes i and n-i the probability of a particular unordered labelled
// partition is twice the ordered size probability divided by choose(n,i).
Json detail::x1_copy_background(const Tree& gene) {
    const auto n=gene.leaf_labels().size();
    std::vector<double> factorial(n+1),pda(n+1),harmonic(n+1);
    for(std::size_t i=1;i<=n;++i) {
        factorial[i]=factorial[i-1]+std::log(double(i));
        harmonic[i]=harmonic[i-1]+1./double(i);
        if(i>=2) pda[i]=pda[i-1]+std::log(double(2*i-3));
    }
    Json::Array rows;
    double peak=negative_infinity;
    for(const std::string name:{"uniform_labelled","harmonic_split","uniform_split"}) {
        auto join=[&](const Inside& a,const Inside& b) {
            const auto i=a.counts.front(),j=b.counts.front(),m=i+j;
            double split=pda[i]+pda[j]-pda[m];
            if(name!="uniform_labelled") {
                const double partition=factorial[i]+factorial[j]-factorial[m];
                const double twice=name=="uniform_split" ? 2./double(m-1) :
                    double(m)/(harmonic[m-1]*double(i)*double(j));
                split=partition+std::log(twice);
            }
            return Inside{{1.},{m},a.log_scale+b.log_scale+split};
        };
        auto result=marked_root_mixture(gene,0.,"log_shape_probability",
            [](const auto&){return Inside{{1.},{1},0.};},join,
            [](const Inside& v){return v.log_scale;});
        peak=std::max(peak,result.at("log_shape_probability").number());
        std::get<Json::Object>(result.value)["background"]=name;
        rows.push_back(std::move(result));
    }
    double total=0,marked=0,eta=0;
    for(const auto& row:rows) {
        const auto p=std::exp(row.at("log_shape_probability").number()-peak);
        total+=p;
        marked+=p*row.at("mean_X").number();
        eta+=p*row.at("mean_eta").number();
    }
    for(auto& row:rows)
        std::get<Json::Object>(row.value)["weight"]=std::exp(row.at("log_shape_probability").number()-peak)/total;
    return Json::Object{{"conditioning",std::string("single_species_given_copy_count")},
        {"affects_primary_fit",false},{"backgrounds",std::move(rows)},
        {"mean_X",marked/total},{"mean_eta",std::clamp(eta/total,0.,1.)},
        {"log_shape_probability",peak+std::log(total/3.)}};
}

ReconciliationScore UndatedDtl::evaluate_x1_scopes(const Tree& tree,double within,double mixed) const {
    if(!(within>=0 && within<=1)) invalid("Within-species X1 eta must be in [0,1]");
    return evaluate_legacy(tree,mixed,within);
}

ReconciliationScore UndatedDtl::evaluate_legacy(const Tree& tree,double eta,std::optional<double> within) const {
    TimingScope timing(TimingPhase::reconciliation_evaluate);
    if(!(eta>=0&&eta<=1&&std::isfinite(eta))) invalid("X1 eta must be in [0,1]");
    if(tree.unrooted) unsupported("Undated reconciliation currently requires an explicitly rooted binary gene tree");
    const auto inside_limits=InsideCacheBudget::current();impl_->constrain_cache(inside_limits);
    impl_->cache_stats.effective_entry_limit = inside_limits.entries;
    ReconciliationScore score;std::vector<Impl::CachedInside> f(tree.nodes.size());std::vector<std::string> keys(tree.nodes.size());
    auto eta_key=std::to_string(std::bit_cast<std::uint64_t>(eta))+":";
    if(within) eta_key="split:"+std::to_string(std::bit_cast<std::uint64_t>(*within))+":"+eta_key;
    const bool cache_constant_cherries=eta>0&&inside_limits.bytes>64*1024*1024;
    auto b=[&](const Impl::CachedInside& u,const Impl::CachedInside& v) {
        // Ordered operands preserve the original floating-point evaluation
        // order. Sharing symmetric but reversed calls could perturb optimizers.
        const auto key=std::make_pair(u.token,v.token);
        if(impl_->optimized&&eta>0) {const auto found=impl_->raw_cache.find(key);if(found!=impl_->raw_cache.end()) {++impl_->cache_stats.raw_join_hits;timing_count(TimingCounter::dtl_raw_hits);return found->second;}}
        ++score.bilinear_operations;++impl_->cache_stats.joins;timing_count(TimingCounter::dtl_joins);
        Impl::CachedInside value{join_impl(u.inside,v.inside,impl_->triangular),impl_->next_token++};
        // At eta=0 there are no virtual joins: the F cache already stores the
        // one raw join per clade. Avoid a redundant map allocation/lookup.
        if(impl_->optimized&&eta>0) {
            const auto bytes=Impl::inside_bytes(value.inside)+sizeof(key);impl_->reserve_cache(bytes,inside_limits);
            if(inside_limits.entries&&bytes<=inside_limits.bytes) {impl_->raw_cache.emplace(key,value);impl_->cache_stats.bytes+=bytes;}
        }
        return value;
    };
    for(auto id:postorder(tree)) {
        const auto& node=tree.nodes[id];
        if(impl_->optimized && node.leaf()) keys[id]=json_string(impl_->mapping.at(node.label));
        else if(impl_->optimized) {auto a=keys[node.children[0]],other=keys[node.children[1]];if(a>other) std::swap(a,other);keys[id]="("+a+","+other+")";}
        // Leaves do not depend on eta; their cached tokens can also serve raw
        // joins across successive eta profiles within this rate generation.
        const bool constant_cherry=cache_constant_cherries&&node.children.size()==2&&
            tree.nodes[node.children[0]].leaf()&&tree.nodes[node.children[1]].leaf();
        const auto cache_key=(node.leaf()?std::string{}:constant_cherry?"0:":eta_key)+keys[id];
        auto store=[&]() {if(impl_->optimized) {const auto bytes=Impl::inside_bytes(f[id].inside)+cache_key.size();impl_->reserve_cache(bytes,inside_limits);if(inside_limits.entries&&bytes<=inside_limits.bytes) {impl_->cache.emplace(cache_key,f[id]);impl_->cache_stats.bytes+=bytes;}}};
        if(impl_->optimized) {auto found=impl_->cache.find(cache_key);if(found!=impl_->cache.end()) {f[id]=found->second;++impl_->cache_stats.subtree_hits;timing_count(TimingCounter::dtl_subtree_hits);continue;}}
        if(node.leaf()) {f[id]={leaf(node.label),impl_->next_token++};store();continue;}
        if(node.children.size()!=2) unsupported("Undated DTLX requires binary gene tree");
        const auto l=node.children[0],r=node.children[1];
        const unsigned internal=static_cast<unsigned>(!tree.nodes[l].leaf())+static_cast<unsigned>(!tree.nodes[r].leaf());
        std::vector<std::pair<double,Inside>> terms;
        auto direct=b(f[l],f[r]).inside;
        // The dense copy counts are invariant across all inverse rotations.
        // Choose the rate at the parent, before choosing a latent internal child.
        const double local_eta=within && std::count_if(direct.counts.begin(),direct.counts.end(),
            [](unsigned count){return count!=0;})==1 ? *within : eta;
        terms.emplace_back(internal?1-local_eta:1,std::move(direct));
        if(local_eta>0) for(unsigned side=0;side<2;++side) {
            const auto child=node.children[side],c=node.children[1-side];
            if(tree.nodes[child].leaf()) continue;
            const auto a=tree.nodes[child].children[0],d=tree.nodes[child].children[1];
            terms.emplace_back(local_eta/(2*(1+static_cast<unsigned>(!tree.nodes[d].leaf()))),b(b(f[a],f[c]),f[d]).inside);
            terms.emplace_back(local_eta/(2*(1+static_cast<unsigned>(!tree.nodes[a].leaf()))),b(b(f[d],f[c]),f[a]).inside);
        }
        f[id]={add_terms(terms),impl_->next_token++};store();
    }
    score.log_unconditional=log_probability(f[tree.root].inside);
    score.log_ascertainment_correction=impl_->ascertainment?-std::log(impl_->z):0;
    score.log_likelihood=score.log_unconditional+score.log_ascertainment_correction;
    return score;
}
ReconciliationGradient UndatedDtl::evaluate_gradient(const Tree& tree,double eta,bool differentiate_eta) const {
    if(std::any_of(impl_->context->branch_weights.begin(),impl_->context->branch_weights.end(),[](double w){return w!=1;})) unsupported("Analytic gradients for branch-scaled reconciliation are not implemented");
    const auto& p=*impl_;const unsigned dimensions=differentiate_eta?4:3;
    if(!(eta>=0&&eta<=1&&std::isfinite(eta))) invalid("X1 eta must be in [0,1]");
    if(tree.unrooted) unsupported("Reconciliation gradient requires a rooted binary tree");
    using Derivatives=std::array<std::vector<double>,4>;
    struct Dual {Inside value;Derivatives derivative;};
    // Signed derivatives use disjoint sibling sums. Subtracting almost all
    // signed mass is particularly ill conditioned; recipient membership stays
    // identical to the likelihood's uniform-incomparable transfer equation.
    auto means=[&](const std::vector<double>& x) {
        std::vector<double> result(p.n,0);std::vector<long double> sub(x.begin(),x.end()),other(p.n,0);
        for(const auto& fork:p.context->forks) {sub[fork.id]+=sub[fork.left];sub[fork.id]+=sub[fork.right];}
        for(auto it=p.context->forks.rbegin();it!=p.context->forks.rend();++it) {
            other[it->left]=other[it->id]+sub[it->right];other[it->right]=other[it->id]+sub[it->left];
        }
        for(std::size_t i=0;i<p.n;++i) if(p.context->recipient_count[i]) result[i]=static_cast<double>(other[i]/p.context->recipient_count[i]);
        return result;
    };
    Derivatives dps,dpd,dpt,dpl,de,ddiag,dleft,dright,dtransfer;
    for(unsigned k=0;k<dimensions;++k) for(auto* a:{&dps,&dpd,&dpt,&dpl,&de,&ddiag,&dleft,&dright,&dtransfer}) (*a)[k].assign(p.n,0);
    for(unsigned k=0;k<3;++k) for(std::size_t i=0;i<p.n;++i) {
        const bool active=k!=1||p.context->recipient_count[i];if(!active) continue;
        dps[k][i]=-p.ps[i]*p.ps[i];dpd[k][i]=((k==0?1:0)-p.pd[i])*p.ps[i];
        dpt[k][i]=((k==1?1:0)-p.pt[i])*p.ps[i];dpl[k][i]=((k==2?1:0)-p.pl[i])*p.ps[i];
    }
    const auto me=means(p.e);
    for(unsigned k=0;k<3;++k) {
        std::vector<double> source(p.n);
        for(std::size_t i=0;i<p.n;++i) {
            const auto& c=p.species.nodes[i].children;
            const double spec=c.empty()?1-p.rho[i]:p.e[c[0]]*p.e[c[1]];
            source[i]=dpl[k][i]+dpd[k][i]*p.e[i]*p.e[i]+dpt[k][i]*p.e[i]*me[i]+dps[k][i]*spec;
        }
        de[k]=p.solve(std::move(source));const auto mde=means(de[k]);
        for(std::size_t i=0;i<p.n;++i) {
            ddiag[k][i]=-2*(dpd[k][i]*p.e[i]+p.pd[i]*de[k][i])-dpt[k][i]*me[i]-p.pt[i]*mde[i];
            dtransfer[k][i]=dpt[k][i]*p.e[i]+p.pt[i]*de[k][i];const auto& c=p.species.nodes[i].children;
            if(!c.empty()) {dleft[k][i]=dps[k][i]*p.e[c[1]]+p.ps[i]*de[k][c[1]];dright[k][i]=dps[k][i]*p.e[c[0]]+p.ps[i]*de[k][c[0]];}
        }
    }
    auto solve_dual=[&](Dual& d,std::vector<double> source,Derivatives rhs) {
        d.value.values=p.solve(std::move(source));const auto mx=means(d.value.values);
        for(unsigned k=0;k<dimensions;++k) {
            for(std::size_t i=0;i<p.n;++i) {
                rhs[k][i]+=-ddiag[k][i]*d.value.values[i]+dtransfer[k][i]*mx[i];const auto& c=p.species.nodes[i].children;
                if(!c.empty()) rhs[k][i]+=dleft[k][i]*d.value.values[c[0]]+dright[k][i]*d.value.values[c[1]];
            }
            d.derivative[k]=p.solve(std::move(rhs[k]));
        }
    };
    auto normalize_dual=[&](Dual& d) {
        double m=0;for(double x:d.value.values) {if(x< -1e-11) throw Error(ExitCode::numerical,"negative gradient likelihood");m=std::max(m,x);}
        // At a zero-probability boundary, first derivatives can be nonzero.
        // Keep them in a finite scale so the parent can acquire positive mass.
        if(m==0) for(const auto& dx:d.derivative) for(double x:dx) m=std::max(m,std::abs(x));
        if(m==0) {d.value.log_scale=negative_infinity;return;}
        for(double& x:d.value.values) x=std::max(0.,x)/m;
        for(auto& dx:d.derivative) for(double& x:dx) x/=m;
        // Scaling is a constant chosen at this evaluation point: derivatives
        // represent d(unscaled probability)/constant, not d(normalized value).
        d.value.log_scale+=std::log(m);
    };
    auto join_dual=[&](const Dual& u,const Dual& v) {
        Dual d;d.value.counts.resize(u.value.counts.size());double labels=0;
        for(std::size_t i=0;i<d.value.counts.size();++i) {d.value.counts[i]=u.value.counts[i]+v.value.counts[i];
            labels+=std::lgamma(u.value.counts[i]+1.)+std::lgamma(v.value.counts[i]+1.)-std::lgamma(d.value.counts[i]+1.);}
        d.value.log_scale=u.value.log_scale+v.value.log_scale+labels;
        std::vector<double> source(p.n);Derivatives rhs;for(auto& a:rhs) a.resize(p.n);
        const auto um=means(u.value.values),vm=means(v.value.values);
        std::array<std::vector<double>,4> dum,dvm;for(unsigned k=0;k<dimensions;++k) {dum[k]=means(u.derivative[k]);dvm[k]=means(v.derivative[k]);}
        for(std::size_t i=0;i<p.n;++i) {
            const double a=u.value.values[i],b=v.value.values[i],dup=2*a*b,transfer=a*vm[i]+b*um[i];
            const auto& c=p.species.nodes[i].children;double spec=0;
            if(!c.empty()) spec=u.value.values[c[0]]*v.value.values[c[1]]+v.value.values[c[0]]*u.value.values[c[1]];
            source[i]=p.pd[i]*dup+p.pt[i]*transfer+p.ps[i]*spec;
            for(unsigned k=0;k<dimensions;++k) {
                rhs[k][i]=dpd[k][i]*dup+dpt[k][i]*transfer+dps[k][i]*spec
                    +2*p.pd[i]*(u.derivative[k][i]*b+a*v.derivative[k][i])
                    +p.pt[i]*(u.derivative[k][i]*vm[i]+a*dvm[k][i]+v.derivative[k][i]*um[i]+b*dum[k][i]);
                if(!c.empty()) rhs[k][i]+=p.ps[i]*(u.derivative[k][c[0]]*v.value.values[c[1]]+u.value.values[c[0]]*v.derivative[k][c[1]]+v.derivative[k][c[0]]*u.value.values[c[1]]+v.value.values[c[0]]*u.derivative[k][c[1]]);
            }
        }
        solve_dual(d,std::move(source),std::move(rhs));normalize_dual(d);return d;
    };
    std::vector<Dual> f(tree.nodes.size());ReconciliationGradient result;
    for(auto id:postorder(tree)) {
        const auto& node=tree.nodes[id];
        if(node.leaf()) {
            auto& d=f[id];d.value.counts.assign(p.leaf_index.size(),0);const auto& species=p.mapping.at(node.label);d.value.counts[p.leaf_index.at(species)]=1;
            std::vector<double> source(p.n,0);Derivatives rhs;for(auto& a:rhs) a.assign(p.n,0);
            for(std::size_t i=0;i<p.n;++i) if(p.species.nodes[i].leaf()&&p.species.nodes[i].label==species) {source[i]=p.ps[i]*p.rho[i];for(unsigned k=0;k<3;++k) rhs[k][i]=dps[k][i]*p.rho[i];}
            solve_dual(d,std::move(source),std::move(rhs));normalize_dual(d);continue;
        }
        if(node.children.size()!=2) unsupported("Reconciliation gradient requires binary gene tree");
        const auto l=node.children[0],r=node.children[1];const bool internal=!tree.nodes[l].leaf()||!tree.nodes[r].leaf();
        struct Term {double weight,eta_derivative;Dual value;};
        std::vector<Term> terms;terms.push_back({internal?1-eta:1,internal?-1.:0.,join_dual(f[l],f[r])});
        // Include zero-weight terms at eta=0/1: dropping them loses the
        // one-sided derivative. Inner B remains channel-free, as in X1.
        if(eta>0||differentiate_eta) for(unsigned side=0;side<2;++side) {const auto child=node.children[side],c=node.children[1-side];if(tree.nodes[child].leaf()) continue;
            const auto a=tree.nodes[child].children[0],b=tree.nodes[child].children[1];
            const double wa=1./(2*(1+static_cast<unsigned>(!tree.nodes[b].leaf()))),wb=1./(2*(1+static_cast<unsigned>(!tree.nodes[a].leaf())));
            terms.push_back({eta*wa,wa,join_dual(join_dual(f[a],f[c]),f[b])});
            terms.push_back({eta*wb,wb,join_dual(join_dual(f[b],f[c]),f[a])});
        }
        // Terms own their numeric values. A stored inside is last consumed
        // by its parent without X1, or by its grandparent for X1 rotations.
        // Free only after all rotations have read children/grandchildren;
        // eta=0 still needs those terms when differentiating eta.
        if(eta>0||differentiate_eta) {
            for(auto child:node.children) for(auto grandchild:tree.nodes[child].children) f[grandchild]=Dual{};
            if(id==tree.root) for(auto child:node.children) f[child]=Dual{};
        } else for(auto child:node.children) f[child]=Dual{};
        auto& d=f[id];d.value.counts=terms.front().value.value.counts;d.value.values.assign(p.n,0);for(auto& a:d.derivative) a.assign(p.n,0);
        d.value.log_scale=negative_infinity;
        for(const auto& t:terms) d.value.log_scale=std::max(d.value.log_scale,t.value.value.log_scale);
        if(d.value.log_scale==negative_infinity) continue;
        for(const auto& t:terms) {const auto factor=std::exp(t.value.value.log_scale-d.value.log_scale);
            for(std::size_t i=0;i<p.n;++i) {d.value.values[i]+=factor*t.weight*t.value.value.values[i];
                for(unsigned k=0;k<dimensions;++k) d.derivative[k][i]+=factor*(t.weight*t.value.derivative[k][i]+(k==3?t.eta_derivative*t.value.value.values[i]:0));}
        }
        normalize_dual(d);
    }
    const auto& root=f[tree.root];double probability=0;for(std::size_t i=0;i<p.n;++i) probability+=p.q[i]*root.value.values[i];
    result.score.log_unconditional=probability>0?std::log(probability)+root.value.log_scale:negative_infinity;
    result.score.log_ascertainment_correction=p.ascertainment?-std::log(p.z):0;
    result.score.log_likelihood=result.score.log_unconditional+result.score.log_ascertainment_correction;
    for(unsigned k=0;k<dimensions;++k) {
        double derivative=0;for(std::size_t i=0;i<p.n;++i) derivative+=p.q[i]*root.derivative[k][i];
        result.gradient[k]=probability>0?derivative/probability:std::numeric_limits<double>::quiet_NaN();
        if(p.ascertainment&&k<3) {double dz=0;for(std::size_t i=0;i<p.n;++i) dz-=p.q[i]*de[k][i];result.gradient[k]-=dz/p.z;}
    }
    return result;
}
}
