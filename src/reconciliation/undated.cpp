#include "aioi/reconciliation.hpp"
#include "aioi/timing.hpp"
#include "aioi/likelihood.hpp"
#include "aioi/error.hpp"
#include "aioi/detail/positive_recipients.hpp"
#include "aioi/detail/tree_transfer_solve.hpp"
#include "aioi/detail/dense_lu.hpp"
#include <algorithm>
#include <bit>
#include <cmath>
#include <functional>
#include <deque>
#include <tuple>
#include <limits>
#include <numeric>

namespace aioi {
namespace {
constexpr double negative_infinity=-std::numeric_limits<double>::infinity();
using Lu=detail::DenseLu;
std::vector<double> identity_minus(std::vector<double> matrix,std::size_t n) {
    for(double& x:matrix) x=-x;for(std::size_t i=0;i<n;++i) matrix[i*n+i]+=1;return matrix;
}
void normalize(Inside& inside) {
    double maximum=0;
    for(double& x:inside.values) {if(x < -1e-11) throw Error(ExitCode::numerical,"Negative reconciliation inside value");x=std::max(0.0,x);maximum=std::max(maximum,x);}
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
Inside add_term_views(const std::vector<std::pair<double,const Inside*>>& terms) {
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
struct UndatedDtl::Impl {
    struct Context {
        Tree species;std::map<std::string,std::string> mapping;
        std::map<std::string,std::size_t> leaf_index;
        std::vector<double> rho,q,log_factorial;std::vector<std::vector<std::size_t>> recipients;
        std::vector<NodeId> order;
        // Immutable layout shared by rate generations. Internal forks retain
        // postorder and the original child order; no floating-point operands
        // are reordered. Native inference accepts binary species trees.
        struct Fork {NodeId id,left,right;};
        std::vector<Fork> forks;
        std::vector<NodeId> left_child,right_child;
        std::vector<std::size_t> recipient_count;
        Context(const Tree& s,const QualityResult& quality,const std::map<std::string,std::string>& m,const std::string& origin):
            species(s),mapping(m),rho(s.nodes.size(),0),q(s.nodes.size(),origin=="uniform"?1.0/static_cast<double>(s.nodes.size()):0),recipients(s.nodes.size()),order(postorder(s)) {
            TimingScope timing(TimingPhase::dtl_context);
            left_child.assign(s.nodes.size(),s.nodes.size());right_child=left_child;
            recipient_count.resize(s.nodes.size());
            for(auto id:order) if(!s.nodes[id].leaf()) {
                if(s.nodes[id].children.size()!=2) unsupported("Undated DTL requires binary species tree");
                left_child[id]=s.nodes[id].children[0];right_child[id]=s.nodes[id].children[1];
                forks.push_back({id,left_child[id],right_child[id]});
            }
            if(origin=="crown") q[s.root]=1;else if(origin!="uniform") unsupported("Undefined origin prior");
            log_factorial.resize(m.size()+1);
            for(std::size_t i=0;i<log_factorial.size();++i) log_factorial[i]=std::lgamma(static_cast<double>(i)+1);
            // DFS intervals replace repeated walks up parent chains. This
            // configuration is fixed throughout all per-family rate trials.
            std::vector<std::size_t> begin(s.nodes.size()),end(s.nodes.size());std::size_t tick=0;
            std::function<void(NodeId)> visit=[&](NodeId id) {begin[id]=tick++;for(auto c:s.nodes[id].children) visit(c);end[id]=tick;};visit(s.root);
            auto ancestor=[&](std::size_t a,std::size_t b) {return begin[a]<=begin[b]&&begin[b]<end[a];};
            for(std::size_t i=0;i<s.nodes.size();++i) {
                if(s.nodes[i].leaf()) {leaf_index[s.nodes[i].label]=leaf_index.size();rho[i]=quality.species.at(s.nodes[i].label).detection;}
                for(std::size_t j=0;j<s.nodes.size();++j) if(i!=j&&!ancestor(i,j)&&!ancestor(j,i)) recipients[i].push_back(j);
                recipient_count[i]=recipients[i].size();
            }
        }
    };
    std::shared_ptr<const Context> context;
    const Tree& species;const std::map<std::string,std::string>& mapping;
    const std::map<std::string,std::size_t>& leaf_index;
    const std::vector<double>& rho;const std::vector<double>& q;
    const std::vector<std::vector<std::size_t>>& recipients;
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
    struct CachedInside {Inside inside;std::uint64_t token=0;};
    mutable std::map<std::string,CachedInside> cache;
    mutable std::map<std::pair<std::uint64_t,std::uint64_t>,CachedInside> raw_cache;
    using Value=std::shared_ptr<const CachedInside>;
    struct Shape {
        std::uint64_t token;std::size_t text_bytes;
        std::shared_ptr<const Shape> left,right;
    };
    using ShapePtr=std::shared_ptr<const Shape>;
    struct CompactEntry {ShapePtr shape;Value value;};
    mutable std::map<std::pair<std::uint64_t,std::uint64_t>,CompactEntry> compact_cache;
    mutable std::map<std::pair<std::uint64_t,std::uint64_t>,Value> compact_raw;
    // Weak interning does not retain dead candidate trees. Parent shapes own
    // child shapes, so a live cached clade cannot lose its structural identity.
    mutable std::map<std::pair<std::uint64_t,std::uint64_t>,std::weak_ptr<const Shape>> shapes;
    std::vector<ShapePtr> leaf_shapes;
    mutable std::uint64_t next_shape=1;
    struct Dependency {NodeId left=0,right=0;std::size_t species=0;bool leaf=false;};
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
    static constexpr std::size_t direction_limit=128*1024*1024,direction_entries=8192;
    void clear_directions() const {directions.clear();direction_fifo.clear();direction_bytes=0;}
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
    void store_direction(const DirectionKey& key,const ShapePtr& shape,const Value& value) const {
        const auto bytes=inside_bytes(value->inside)+sizeof(DirectionEntry)+sizeof(DirectionKey)+128;
        if(bytes>direction_limit) return;
        while(!directions.empty()&&(direction_bytes+bytes>direction_limit||directions.size()>=direction_entries)) {
            auto it=directions.find(direction_fifo.front());direction_fifo.pop_front();direction_bytes-=it->second.bytes;directions.erase(it);
            ++cache_stats.directional_evictions;timing_count(TimingCounter::dtl_directional_evictions);
        }
        directions.emplace(key,DirectionEntry{shape,value,bytes});direction_fifo.push_back(key);direction_bytes+=bytes;
        ++cache_stats.directional_stores;cache_stats.directional_peak_bytes=std::max(cache_stats.directional_peak_bytes,direction_bytes);
    }
    void reserve_cache(std::size_t bytes) const {
        constexpr std::size_t byte_limit=64*1024*1024,entry_limit=4096;
        if(cache.size()+raw_cache.size()+compact_cache.size()+compact_raw.size()>=entry_limit||cache_stats.bytes+bytes>byte_limit) {
            cache.clear();raw_cache.clear();compact_cache.clear();compact_raw.clear();cache_stats.bytes=0;++cache_stats.clears;timing_count(TimingCounter::dtl_cache_clears);
        }
    }
    static std::size_t inside_bytes(const Inside& value) {
        return sizeof(CachedInside)+value.values.size()*sizeof(double)+value.counts.size()*sizeof(unsigned)+64;
    }
    void prepare_inside(const Tree& tree) const {
        TimingScope timing(TimingPhase::dtl_inside_prepare);
        bool same=plan.size()==tree.nodes.size()&&plan_root==tree.root;
        if(same) for(std::size_t id=0;id<tree.nodes.size();++id) {
            const auto& node=tree.nodes[id];const auto& d=dependencies[id];
            if(node.leaf()!=d.leaf) {same=false;break;}
            if(node.leaf()) {if(leaf_index.at(mapping.at(node.label))!=d.species) {same=false;break;}}
            else if(node.children.size()!=2||node.children[0]!=d.left||node.children[1]!=d.right) {same=false;break;}
        }
        if(same) {++cache_stats.topology_reuses;timing_count(TimingCounter::dtl_inside_plan_reuses);return;}
        auto order_now=postorder(tree);std::vector<ShapePtr> next_plan(tree.nodes.size());std::vector<Dependency> next_dependencies(tree.nodes.size());
        for(auto id:order_now) {
            const auto& node=tree.nodes[id];auto& d=next_dependencies[id];d.leaf=node.leaf();
            if(node.leaf()) {d.species=leaf_index.at(mapping.at(node.label));next_plan[id]=leaf_shapes[d.species];continue;}
            if(node.children.size()!=2) unsupported("Undated DTLX requires binary gene tree");
            d.left=node.children[0];d.right=node.children[1];
            auto a=next_plan[d.left],b=next_plan[d.right];
            // Identity is unordered like the legacy canonical string key;
            // numerical joins still use the original ordered children.
            if(a->token>b->token) std::swap(a,b);
            const auto key=std::make_pair(a->token,b->token);auto& weak=shapes[key];auto shape=weak.lock();
            if(!shape) {if(next_shape==std::numeric_limits<std::uint64_t>::max()) throw Error(ExitCode::numerical,"Inside shape token space exhausted");shape=std::make_shared<Shape>(Shape{next_shape++,a->text_bytes+b->text_bytes+3,a,b});weak=shape;}
            next_plan[id]=std::move(shape);
        }
        dependencies=std::move(next_dependencies);plan=std::move(next_plan);plan_order=std::move(order_now);plan_root=tree.root;
        ++cache_stats.topology_builds;timing_count(TimingCounter::dtl_inside_plan_builds);
        if(shapes.size()>8192) for(auto it=shapes.begin();it!=shapes.end();) {if(it->second.expired()) it=shapes.erase(it);else ++it;}
    }
    mutable LinearSolverStatistics statistics;
    // Per-backend scratch. No shared globals or warm starts; every invocation
    // overwrites it in the original order, including zeroing ancestor sums.
    mutable std::vector<long double> subtree,ancestors;
    mutable std::vector<long double> incomparable;
    mutable std::vector<std::size_t> exception_rows;
    mutable std::vector<double> solve_next,solve_means,join_means_left,join_means_right;
    RecipientAggregation reference_aggregation;
    ReferenceSolve reference_solve;
    OptimizedRecipients optimized_recipients;
    std::unique_ptr<detail::PositiveRecipients> positive_recipients;
    bool reference_ready=false;
    void recipient_means(const std::vector<double>& values,std::vector<double>& means) const {
        TimingScope timing(TimingPhase::dtl_recipient_aggregation);
        timing_count(TimingCounter::dtl_recipient_calls);
        means.assign(n,0);
        if(!optimized) {
            if(positive_recipients&&reference_ready) {TimingScope phase(TimingPhase::reference_recipient_positive);positive_recipients->means(values,means);return;}
            TimingScope phase(TimingPhase::reference_recipient_explicit);
            for(std::size_t i=0;i<n;++i) {for(auto j:recipients[i]) means[i]+=values[j];if(!recipients[i].empty()) means[i]/=static_cast<double>(recipients[i].size());}return;
        }
        subtree.assign(values.begin(),values.end());ancestors.assign(n,0);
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
                sum=0;for(auto j:recipients[i]) sum+=values[j];++explicit_rows;explicit_terms+=context->recipient_count[i];
            }
            means[i]=static_cast<double>(sum/static_cast<long double>(context->recipient_count[i]));
        }
        if(!exception_rows.empty()) {
            TimingScope phase(TimingPhase::optimized_recipient_positive);
            incomparable.assign(n,0);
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
    }
    std::vector<double> recipient_means(const std::vector<double>& values) const {std::vector<double> means;recipient_means(values,means);return means;}
    void prepare_dense_system() const {
        if(!dense_system.empty()) return;
        TimingScope timing(TimingPhase::dtl_dense_setup);
        std::vector<double> hidden(n*n,0);
        for(std::size_t i=0;i<n;++i) {
            hidden[i*n+i]=1-diagonal[i];
            for(auto j:recipients[i]) hidden[i*n+j]+=pt[i]*e[i]/static_cast<double>(recipients[i].size());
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
                    auto value=tree_solver->solve(source,1e-12);
                    ++statistics.structured;timing_count(TimingCounter::dtl_tree_solves);return value;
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
            if(!solver) {prepare_dense_system();TimingScope factorization_timing(TimingPhase::dtl_hidden_factorization);solver=std::make_unique<Lu>(dense_system,!optimized);}
            ++statistics.dense;timing_count(TimingCounter::dtl_dense_solves);return solver->solve(std::move(source));
        }
        ++statistics.triangular;timing_count(TimingCounter::dtl_triangular_solves);auto result=source;
        for(auto i:order) {
            const auto& children=species.nodes[i].children;
            if(!children.empty()) result[i]+=left[i]*result[children[0]]+right[i]*result[children[1]];
            result[i]/=diagonal[i];
        }
        double solve_residual=0,norm=0;
        for(auto i:order) {double value=diagonal[i]*result[i];const auto& c=species.nodes[i].children;if(!c.empty()) value-=left[i]*result[c[0]]+right[i]*result[c[1]];solve_residual=std::max(solve_residual,std::abs(value-source[i]));norm=std::max(norm,std::abs(source[i]));}
        if(solve_residual>1e-10*std::max(norm,1e-100)) throw Error(ExitCode::numerical,"Triangular reconciliation solve residual exceeds tolerance");
        return result;
    }
    Impl(std::shared_ptr<const Context> shared,DtlParameters p,bool condition,bool optimize,bool reuse,RecipientAggregation aggregation,ReferenceSolve solve_policy,OptimizedRecipients recipient_policy,OptimizedSolve linear_policy):context(std::move(shared)),species(context->species),mapping(context->mapping),leaf_index(context->leaf_index),rho(context->rho),q(context->q),recipients(context->recipients),ascertainment(condition),optimized_solve(linear_policy),n(species.nodes.size()),optimized(optimize),triangular(optimize&&p.transfer==0),order(context->order),reuse_inside(reuse&&optimize),reference_aggregation(aggregation),reference_solve(solve_policy),optimized_recipients(recipient_policy) {
        if(solve_policy==ReferenceSolve::batched&&optimize) unsupported("Batched LU is an independent dense reference path");
        TimingScope timing(TimingPhase::dtl_backend);
        const auto& s=species;
        if(aggregation==RecipientAggregation::positive_subtrees) {
            if(optimize) unsupported("Positive recipient policy is an independent dense reference path");
            positive_recipients=std::make_unique<detail::PositiveRecipients>(species);
            for(std::size_t i=0;i<n;++i) if(positive_recipients->counts()[i]!=recipients[i].size()) throw Error(ExitCode::numerical,"Independent recipient membership counts disagree");
        }
        for(double x:{p.duplication,p.transfer,p.loss}) if(!(x>=0&&std::isfinite(x))) invalid("Undated DTL propensities must be finite and nonnegative");
        ps.resize(n);pd.resize(n);pt.resize(n);pl.resize(n);
        for(std::size_t i=0;i<n;++i) {
            const double transfer=recipients[i].empty()?0:p.transfer;
            const double denominator=1+p.duplication+transfer+p.loss;
            ps[i]=1/denominator;pd[i]=p.duplication/denominator;pt[i]=transfer/denominator;pl[i]=p.loss/denominator;
        }
        // A positive h with M h < h certifies spectral radius(M)<1 even when
        // row sums exceed one (e.g. deterministic finite species speciations).
        {TimingScope certificate_timing(TimingPhase::dtl_certificate);
        if(triangular) {
            certificate.assign(n,0);
            for(auto i:order) {double value=1;for(auto c:s.nodes[i].children) value+=ps[i]*certificate[c];certificate[i]=value/(1-2*pd[i]);}
        } else {
            bool solved=false;
            if(optimized&&n>=63&&optimized_solve==OptimizedSolve::tree_elimination) {
                try {
                    TimingScope phase(TimingPhase::dtl_tree_factorization);
                    std::vector<double> a(n),l(n,0),r(n,0),c(n,0);
                    for(std::size_t i=0;i<n;++i) {
                        a[i]=1-(2*pd[i]+pt[i]);
                        if(context->recipient_count[i]) c[i]=pt[i]/static_cast<double>(context->recipient_count[i]);
                        if(!s.nodes[i].leaf()) l[i]=r[i]=ps[i];
                    }
                    detail::TreeTransferSolve factor(s,std::move(a),std::move(l),std::move(r),std::move(c),true);
                    certificate=factor.solve(std::vector<double>(n,1));solved=true;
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
                for(auto j:recipients[i]) mean[i*n+j]+=pt[i]/static_cast<double>(recipients[i].size());
                for(auto j:s.nodes[i].children) mean[i*n+j]+=ps[i];
            }
            try {certificate=Lu(identity_minus(std::move(mean),n),!optimized).solve(std::vector<double>(n,1));}
            catch(const Error&) {invalid("Undated DTL process is not certified subcritical (singular mean-progeny system)");}
            }
        }
        const auto recipient_certificate=recipient_means(certificate);
        for(std::size_t i=0;i<n;++i) {
            if(!(certificate[i]>0&&std::isfinite(certificate[i]))) invalid("Undated DTL process is supercritical or critical");
            double mh=(2*pd[i]+pt[i])*certificate[i]+pt[i]*recipient_certificate[i];
            for(auto c:s.nodes[i].children) mh+=ps[i]*certificate[c];
            finite_bound=std::max(finite_bound,mh/certificate[i]);
        }
        if(!(finite_bound<1-1e-12)) invalid("Undated DTL process cannot be certified subcritical within numerical precision");
        }
        auto solve_extinction=[&](bool biological) {
            TimingScope extinction_timing(biological?TimingPhase::extinction_biological:TimingPhase::extinction_observed);
            std::vector<double> current(n,0),next(n,0),means;bool converged=false;
            for(std::size_t iteration=0;iteration<100000;++iteration) {
                timing_count(TimingCounter::dtl_extinction_iterations);
                double difference=0;recipient_means(current,means);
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
            recipient_means(current,means);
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
        e=solve_extinction(false);e_ext=solve_extinction(true);
        if(reuse_inside) {
            leaf_shapes.resize(leaf_index.size());
            for(const auto& [label,index]:leaf_index) leaf_shapes[index]=std::make_shared<Shape>(Shape{next_shape++,json_string(label).size(),{}, {}});
        }
        TimingScope hidden_timing(TimingPhase::dtl_hidden_setup);
        diagonal.resize(n);left.assign(n,0);right.assign(n,0);const auto means=recipient_means(e);
        for(std::size_t i=0;i<n;++i) {
            const double w=means[i];diagonal[i]=1-2*pd[i]*e[i]-pt[i]*w;
            const auto& children=s.nodes[i].children;
            if(!children.empty()) {left[i]=ps[i]*e[children[1]];right[i]=ps[i]*e[children[0]];}
            if(triangular) {if(!(diagonal[i]>1e-14)) throw Error(ExitCode::numerical,"Singular triangular reconciliation system");continue;}
        }
        if(!triangular) {
            hidden_bound=0;const auto means_h=recipient_means(certificate);
            for(std::size_t i=0;i<n;++i) {double value=(1-diagonal[i])*certificate[i]+pt[i]*e[i]*means_h[i];const auto& c=species.nodes[i].children;if(!c.empty()) value+=left[i]*certificate[c[0]]+right[i]*certificate[c[1]];hidden_bound=std::max(hidden_bound,value/certificate[i]);}
            if(optimized&&n>=63&&optimized_solve==OptimizedSolve::tree_elimination) {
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
            if(!optimized) solver=std::make_unique<Lu>(dense_system,true);
        }
        z=0;for(std::size_t i=0;i<n;++i) z+=q[i]*(1-e[i]);
        if(ascertainment&&!(z>0)) invalid("At-least-one ascertainment has zero probability");
        // Independent reference initialization and dense coefficients stay unchanged.
        // Optimized large systems may use tree elimination for the same certificate
        // and hidden equations; extinction iteration and acceptance tolerances stay fixed.
        reference_ready=true;
        timing_count(TimingCounter::dtl_backends_completed);
    }
};
UndatedDtl::UndatedDtl(const Tree& s,const QualityResult& q,const std::map<std::string,std::string>& m,DtlParameters p,std::string origin,bool condition,bool optimize,bool reuse,RecipientAggregation aggregation,ReferenceSolve solve_policy,OptimizedRecipients recipient_policy,OptimizedSolve linear_policy):impl_(std::make_unique<Impl>(std::make_shared<Impl::Context>(s,q,m,origin),p,condition,optimize,reuse,aggregation,solve_policy,recipient_policy,linear_policy)) {}
UndatedDtl::UndatedDtl(std::unique_ptr<Impl> impl):impl_(std::move(impl)) {}
UndatedDtl::~UndatedDtl()=default;
void UndatedDtl::begin_root_reuse(const Tree& tree) const {
    auto& p=*impl_;if(!p.optimized||!p.reuse_inside||tree.unrooted) return;
    if(p.root_reuse) invalid("Nested directional inside root scans are unsupported");
    p.clear_directions();p.root_reuse=p.root_graph(tree,p.root_layout,p.root_species);
}
void UndatedDtl::end_root_reuse() const {impl_->clear_directions();impl_->root_layout.clear();impl_->root_species.clear();impl_->root_reuse=false;}
std::unique_ptr<UndatedDtl> UndatedDtl::with_parameters(DtlParameters p) const {
    return std::unique_ptr<UndatedDtl>(new UndatedDtl(std::make_unique<Impl>(impl_->context,p,impl_->ascertainment,impl_->optimized,impl_->reuse_inside,impl_->reference_aggregation,impl_->reference_solve,impl_->optimized_recipients,impl_->optimized_solve)));
}
ReconciliationCacheStatistics UndatedDtl::cache_statistics() const {auto s=impl_->cache_stats;s.entries=impl_->cache.size()+impl_->raw_cache.size()+impl_->compact_cache.size()+impl_->compact_raw.size();s.metadata_entries=impl_->shapes.size()+impl_->leaf_shapes.size();return s;}
std::size_t UndatedDtl::working_memory_bytes() const {
    const auto& p=*impl_;std::size_t bytes=sizeof(Impl)+p.cache_stats.bytes+p.direction_bytes;
    bytes+=p.root_species.capacity()*sizeof(std::size_t)+p.root_layout.capacity()*sizeof(std::vector<NodeId>);
    for(const auto& edges:p.root_layout) bytes+=edges.capacity()*sizeof(NodeId);
    for(const auto* v:std::array<const std::vector<double>*,15>{&p.ps,&p.pd,&p.pt,&p.pl,&p.e,&p.e_ext,&p.certificate,&p.dense_system,&p.diagonal,&p.left,&p.right,&p.solve_next,&p.solve_means,&p.join_means_left,&p.join_means_right}) bytes+=v->capacity()*sizeof(double);
    bytes+=(p.subtree.capacity()+p.ancestors.capacity()+p.incomparable.capacity())*sizeof(long double)+p.exception_rows.capacity()*sizeof(std::size_t);
    if(p.positive_recipients) bytes+=p.positive_recipients->working_memory_bytes();
    if(p.solver) bytes+=p.solver->working_memory_bytes();
    if(p.tree_solver) bytes+=p.tree_solver->working_memory_bytes();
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
    const auto& p=*impl_;Inside result;result.counts.assign(p.leaf_index.size(),0);
    const auto& species=p.mapping.at(gene);result.counts[p.leaf_index.at(species)]=1;
    std::vector<double> source(p.n,0);for(std::size_t i=0;i<p.n;++i) if(p.species.nodes[i].leaf()&&p.species.nodes[i].label==species) source[i]=p.ps[i]*p.rho[i];
    result.values=p.solve(source);normalize(result);return result;
}
Inside UndatedDtl::join(const Inside& u,const Inside& v) const {
    const auto& p=*impl_;Inside result;result.counts.resize(u.counts.size());double label_scale=0;
    for(std::size_t i=0;i<u.counts.size();++i) {
        result.counts[i]=u.counts[i]+v.counts[i];
        if(p.optimized) {
            // For disjoint species counts this coefficient is exactly log(1).
            // Store libm's same values, rather than an approximate log-factorial
            // recurrence. Public join() may exceed the observed mapping count.
            if(u.counts[i]&&v.counts[i]) {
                auto lg=[&](unsigned count) {return count<p.context->log_factorial.size()?p.context->log_factorial[count]:std::lgamma(count+1.0);};
                label_scale+=lg(u.counts[i])+lg(v.counts[i])-lg(result.counts[i]);
            }
        } else label_scale+=std::lgamma(u.counts[i]+1.0)+std::lgamma(v.counts[i]+1.0)-std::lgamma(result.counts[i]+1.0);
    }
    result.log_scale=u.log_scale+v.log_scale+label_scale;
    std::vector<double> source(p.n,0),um_storage,vm_storage;
    auto& um=p.optimized?p.join_means_left:um_storage;auto& vm=p.optimized?p.join_means_right:vm_storage;
    p.recipient_means(u.values,um);p.recipient_means(v.values,vm);
    for(std::size_t i=0;i<p.n;++i) {
        const double wu=um[i],wv=vm[i];
        source[i]=2*p.pd[i]*u.values[i]*v.values[i]+p.pt[i]*(u.values[i]*wv+v.values[i]*wu);
        const auto& c=p.species.nodes[i].children;
        if(!c.empty()) source[i]+=p.ps[i]*(u.values[c[0]]*v.values[c[1]]+v.values[c[0]]*u.values[c[1]]);
    }
    result.values=p.solve(source);normalize(result);return result;
}
double UndatedDtl::log_probability(const Inside& inside) const {
    double result=0;for(std::size_t i=0;i<inside.values.size();++i) result+=impl_->q[i]*inside.values[i];
    return result>0?std::log(result)+inside.log_scale:negative_infinity;
}
std::vector<Inside> UndatedDtl::join_batched(const std::vector<std::pair<const Inside*,const Inside*>>& operands) const {
    const auto& p=*impl_;std::vector<Inside> results(operands.size());std::vector<std::vector<double>> sources;
    sources.reserve(operands.size());
    for(std::size_t k=0;k<operands.size();++k) {
        const auto& [up,vp]=operands[k];const auto& u=*up;const auto& v=*vp;auto& result=results[k];
        result.counts.resize(u.counts.size());double label_scale=0;
        for(std::size_t i=0;i<u.counts.size();++i) {
            result.counts[i]=u.counts[i]+v.counts[i];
            label_scale+=std::lgamma(u.counts[i]+1.0)+std::lgamma(v.counts[i]+1.0)-std::lgamma(result.counts[i]+1.0);
        }
        result.log_scale=u.log_scale+v.log_scale+label_scale;
        auto um=p.recipient_means(u.values),vm=p.recipient_means(v.values);std::vector<double> source(p.n,0);
        for(std::size_t i=0;i<p.n;++i) {
            const double wu=um[i],wv=vm[i];
            source[i]=2*p.pd[i]*u.values[i]*v.values[i]+p.pt[i]*(u.values[i]*wv+v.values[i]*wu);
            const auto& c=p.species.nodes[i].children;
            if(!c.empty()) source[i]+=p.ps[i]*(u.values[c[0]]*v.values[c[1]]+v.values[c[0]]*u.values[c[1]]);
        }
        sources.push_back(std::move(source));
    }
    TimingScope timing(TimingPhase::dtl_linear_solve);
    auto solved=p.solver->solve_many(sources);p.statistics.dense+=sources.size();timing_count(TimingCounter::dtl_dense_solves,sources.size());
    timing.finish();
    for(std::size_t k=0;k<results.size();++k) {results[k].values=std::move(solved[k]);normalize(results[k]);}
    return results;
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
    constexpr std::size_t nodes_per_chunk=8;
    for(std::size_t start=0;start<levels[0].size();start+=nodes_per_chunk) {
        const auto end=std::min(start+nodes_per_chunk,levels[0].size());std::vector<std::vector<double>> sources;
        for(std::size_t k=start;k<end;++k) {
            const auto id=levels[0][k];const auto& species=p.mapping.at(tree.nodes[id].label);
            f[id].counts.assign(p.leaf_index.size(),0);f[id].counts[p.leaf_index.at(species)]=1;
            std::vector<double> source(p.n,0);
            for(std::size_t i=0;i<p.n;++i) if(p.species.nodes[i].leaf()&&p.species.nodes[i].label==species) source[i]=p.ps[i]*p.rho[i];
            sources.push_back(std::move(source));
        }
        TimingScope phase(TimingPhase::dtl_linear_solve);auto solved=p.solver->solve_many(sources);
        p.statistics.dense+=sources.size();timing_count(TimingCounter::dtl_dense_solves,sources.size());phase.finish();
        for(std::size_t k=start;k<end;++k) {auto& value=f[levels[0][k]];value.values=std::move(solved[k-start]);normalize(value);}
    }
    struct Reverse {std::size_t inner,outer;NodeId other;double weight;};
    struct Work {NodeId id;std::size_t base;double weight;std::vector<Reverse> reverse;};
    for(std::size_t level=1;level<levels.size();++level) for(std::size_t start=0;start<levels[level].size();start+=nodes_per_chunk) {
        const auto end=std::min(start+nodes_per_chunk,levels[level].size());std::vector<Work> work;
        std::vector<std::pair<const Inside*,const Inside*>> first;
        for(std::size_t k=start;k<end;++k) {
            const auto id=levels[level][k];const auto& node=tree.nodes[id];const auto l=node.children[0],r=node.children[1];
            const unsigned internal=static_cast<unsigned>(!tree.nodes[l].leaf())+static_cast<unsigned>(!tree.nodes[r].leaf());
            Work current{id,first.size(),internal?1-eta:1,{}};first.emplace_back(&f[l],&f[r]);
            if(eta>0) for(unsigned side=0;side<2;++side) {
                const auto child=node.children[side],c=node.children[1-side];if(tree.nodes[child].leaf()) continue;
                const auto a=tree.nodes[child].children[0],d=tree.nodes[child].children[1];
                current.reverse.push_back({first.size(),0,d,eta/(2*(1+static_cast<unsigned>(!tree.nodes[d].leaf())))});first.emplace_back(&f[a],&f[c]);
                current.reverse.push_back({first.size(),0,a,eta/(2*(1+static_cast<unsigned>(!tree.nodes[a].leaf())))});first.emplace_back(&f[d],&f[c]);
            }
            work.push_back(std::move(current));
        }
        auto raw=join_batched(first);score.bilinear_operations+=first.size();p.cache_stats.joins+=first.size();timing_count(TimingCounter::dtl_joins,first.size());
        std::vector<std::pair<const Inside*,const Inside*>> second;
        for(auto& current:work) for(auto& rev:current.reverse) {rev.outer=second.size();second.emplace_back(&raw[rev.inner],&f[rev.other]);}
        auto outer=join_batched(second);score.bilinear_operations+=second.size();p.cache_stats.joins+=second.size();timing_count(TimingCounter::dtl_joins,second.size());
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
    if(impl_->reference_solve==ReferenceSolve::batched) return evaluate_batched(tree,eta);
    if(!impl_->reuse_inside) return evaluate_legacy(tree,eta);
    TimingScope timing(TimingPhase::reconciliation_evaluate);
    if(!(eta>=0&&eta<=1&&std::isfinite(eta))) invalid("X1 eta must be in [0,1]");
    if(tree.unrooted) unsupported("Undated reconciliation currently requires an explicitly rooted binary gene tree");
    impl_->prepare_inside(tree);TimingScope recur(TimingPhase::dtl_inside_recur);
    if(impl_->root_reuse) {
        std::vector<std::vector<NodeId>> graph;std::vector<std::size_t> tips;
        if(!impl_->root_graph(tree,graph,tips)||graph!=impl_->root_layout||tips!=impl_->root_species) {
            // A topology or mapped-tip edit is not another root of this layout.
            // Continue normal scoring, with every borrowed direction discarded.
            impl_->clear_directions();impl_->root_reuse=false;
        }
    }
    ReconciliationScore score;std::vector<Impl::Value> f(tree.nodes.size());
    const auto bits=std::bit_cast<std::uint64_t>(eta);
    const auto eta_text_bytes=std::to_string(bits).size()+1;
    auto b=[&](const Impl::Value& u,const Impl::Value& v)->Impl::Value {
        const auto key=std::make_pair(u->token,v->token);
        if(eta>0) {const auto found=impl_->compact_raw.find(key);if(found!=impl_->compact_raw.end()) {++impl_->cache_stats.raw_join_hits;timing_count(TimingCounter::dtl_raw_hits);return found->second;}}
        ++score.bilinear_operations;++impl_->cache_stats.joins;timing_count(TimingCounter::dtl_joins);
        auto value=std::make_shared<Impl::CachedInside>(Impl::CachedInside{join(u->inside,v->inside),impl_->next_token++});
        if(eta>0) {
            const auto bytes=Impl::inside_bytes(value->inside)+sizeof(key);impl_->reserve_cache(bytes);
            if(bytes<=64*1024*1024) {impl_->compact_raw.emplace(key,value);impl_->cache_stats.bytes+=bytes;}
        }
        return value;
    };
    // Large-species elimination can reuse a complete cached F without visiting
    // its descendants. X1 explicitly requests its grandchildren when needed;
    // raw B and channel-applied F retain separate identities. Small models keep
    // the historical traversal/cache provenance for the regression cohort.
    const bool lazy=impl_->optimized_solve==OptimizedSolve::tree_elimination&&impl_->n>=63&&tree.nodes.size()>=127;
    auto value=[&](auto&& self,NodeId id)->void {
        if(f[id]) return;
        const auto& node=tree.nodes[id];const auto shape=impl_->plan[id];
        const auto key=std::make_pair(node.leaf()?std::uint64_t{0}:bits,shape->token);
        NodeId excluded=tree.root;
        if(id!=tree.root) {excluded=*node.parent;if(excluded==tree.root) {const auto& c=tree.nodes[tree.root].children;excluded=c[c[0]==id?1:0];}}
        const auto direction_key=Impl::DirectionKey{node.leaf()?std::uint64_t{0}:bits,id,excluded};
        const bool directional=impl_->root_reuse&&id!=tree.root;
        const auto direction=directional?impl_->directions.find(direction_key):impl_->directions.end();
        const auto found=impl_->compact_cache.find(key);
        // Prefer the existing canonical cache to preserve its numerical
        // provenance. Retained directions survive its whole-cache eviction.
        if(found!=impl_->compact_cache.end()) {
            f[id]=found->second.value;++impl_->cache_stats.subtree_hits;timing_count(TimingCounter::dtl_subtree_hits);
            if(directional&&direction==impl_->directions.end()) impl_->store_direction(direction_key,shape,f[id]);
            return;
        }
        if(direction!=impl_->directions.end()&&direction->second.shape==shape) {
            f[id]=direction->second.value;++impl_->cache_stats.directional_hits;timing_count(TimingCounter::dtl_directional_hits);return;
        }
        if(node.leaf()) f[id]=std::make_shared<Impl::CachedInside>(Impl::CachedInside{leaf(node.label),impl_->next_token++});
        else {
            const auto l=node.children[0],r=node.children[1];
            if(lazy) {
                self(self,l);self(self,r);
                if(eta>0) for(auto child:node.children) if(!tree.nodes[child].leaf())
                    for(auto grandchild:tree.nodes[child].children) self(self,grandchild);
            }
            const unsigned internal=static_cast<unsigned>(!tree.nodes[l].leaf())+static_cast<unsigned>(!tree.nodes[r].leaf());
            std::vector<Impl::Value> owners;owners.reserve(5);
            std::vector<std::pair<double,const Inside*>> terms;terms.reserve(5);
            auto term=[&](double weight,Impl::Value value) {terms.emplace_back(weight,&value->inside);owners.push_back(std::move(value));};
            term(internal?1-eta:1,b(f[l],f[r]));
            if(eta>0) for(unsigned side=0;side<2;++side) {
                const auto child=node.children[side],c=node.children[1-side];
                if(tree.nodes[child].leaf()) continue;
                const auto a=tree.nodes[child].children[0],d=tree.nodes[child].children[1];
                term(eta/(2*(1+static_cast<unsigned>(!tree.nodes[d].leaf()))),b(b(f[a],f[c]),f[d]));
                term(eta/(2*(1+static_cast<unsigned>(!tree.nodes[a].leaf()))),b(b(f[d],f[c]),f[a]));
            }
            f[id]=std::make_shared<Impl::CachedInside>(Impl::CachedInside{add_term_views(terms),impl_->next_token++});
        }
        // Charge the legacy canonical key's byte length to keep numerical
        // eviction cadence and cached operand provenance exactly comparable.
        const auto bytes=Impl::inside_bytes(f[id]->inside)+shape->text_bytes+(node.leaf()?0:eta_text_bytes);
        impl_->reserve_cache(bytes);
        if(bytes<=64*1024*1024) {impl_->compact_cache.emplace(key,Impl::CompactEntry{shape,f[id]});impl_->cache_stats.bytes+=bytes;}
        if(directional&&direction==impl_->directions.end()) impl_->store_direction(direction_key,shape,f[id]);
    };
    if(lazy) value(value,tree.root);else for(auto id:impl_->plan_order) value(value,id);
    score.log_unconditional=log_probability(f[tree.root]->inside);
    score.log_ascertainment_correction=impl_->ascertainment?-std::log(impl_->z):0;
    score.log_likelihood=score.log_unconditional+score.log_ascertainment_correction;
    return score;
}
ReconciliationScore UndatedDtl::evaluate_legacy(const Tree& tree,double eta) const {
    TimingScope timing(TimingPhase::reconciliation_evaluate);
    if(!(eta>=0&&eta<=1&&std::isfinite(eta))) invalid("X1 eta must be in [0,1]");
    if(tree.unrooted) unsupported("Undated reconciliation currently requires an explicitly rooted binary gene tree");
    ReconciliationScore score;std::vector<Impl::CachedInside> f(tree.nodes.size());std::vector<std::string> keys(tree.nodes.size());
    const auto eta_key=std::to_string(std::bit_cast<std::uint64_t>(eta))+":";
    auto b=[&](const Impl::CachedInside& u,const Impl::CachedInside& v) {
        // Ordered operands preserve the original floating-point evaluation
        // order. Sharing symmetric but reversed calls could perturb optimizers.
        const auto key=std::make_pair(u.token,v.token);
        if(impl_->optimized&&eta>0) {const auto found=impl_->raw_cache.find(key);if(found!=impl_->raw_cache.end()) {++impl_->cache_stats.raw_join_hits;timing_count(TimingCounter::dtl_raw_hits);return found->second;}}
        ++score.bilinear_operations;++impl_->cache_stats.joins;timing_count(TimingCounter::dtl_joins);
        Impl::CachedInside value{join(u.inside,v.inside),impl_->next_token++};
        // At eta=0 there are no virtual joins: the F cache already stores the
        // one raw join per clade. Avoid a redundant map allocation/lookup.
        if(impl_->optimized&&eta>0) {
            const auto bytes=Impl::inside_bytes(value.inside)+sizeof(key);impl_->reserve_cache(bytes);
            if(bytes<=64*1024*1024) {impl_->raw_cache.emplace(key,value);impl_->cache_stats.bytes+=bytes;}
        }
        return value;
    };
    for(auto id:postorder(tree)) {
        const auto& node=tree.nodes[id];
        if(node.leaf()) keys[id]=json_string(impl_->mapping.at(node.label));
        else {auto a=keys[node.children[0]],other=keys[node.children[1]];if(a>other) std::swap(a,other);keys[id]="("+a+","+other+")";}
        // Leaves do not depend on eta; their cached tokens can also serve raw
        // joins across successive eta profiles within this rate generation.
        const auto cache_key=(node.leaf()?std::string{}:eta_key)+keys[id];
        auto store=[&]() {if(impl_->optimized) {const auto bytes=Impl::inside_bytes(f[id].inside)+cache_key.size();impl_->reserve_cache(bytes);if(bytes<=64*1024*1024) {impl_->cache.emplace(cache_key,f[id]);impl_->cache_stats.bytes+=bytes;}}};
        if(impl_->optimized) {auto found=impl_->cache.find(cache_key);if(found!=impl_->cache.end()) {f[id]=found->second;++impl_->cache_stats.subtree_hits;timing_count(TimingCounter::dtl_subtree_hits);continue;}}
        if(node.leaf()) {f[id]={leaf(node.label),impl_->next_token++};store();continue;}
        if(node.children.size()!=2) unsupported("Undated DTLX requires binary gene tree");
        const auto l=node.children[0],r=node.children[1];
        const unsigned internal=static_cast<unsigned>(!tree.nodes[l].leaf())+static_cast<unsigned>(!tree.nodes[r].leaf());
        std::vector<std::pair<double,Inside>> terms;
        terms.emplace_back(internal?1-eta:1,b(f[l],f[r]).inside);
        if(eta>0) for(unsigned side=0;side<2;++side) {
            const auto child=node.children[side],c=node.children[1-side];
            if(tree.nodes[child].leaf()) continue;
            const auto a=tree.nodes[child].children[0],d=tree.nodes[child].children[1];
            terms.emplace_back(eta/(2*(1+static_cast<unsigned>(!tree.nodes[d].leaf()))),b(b(f[a],f[c]),f[d]).inside);
            terms.emplace_back(eta/(2*(1+static_cast<unsigned>(!tree.nodes[a].leaf()))),b(b(f[d],f[c]),f[a]).inside);
        }
        f[id]={add_terms(terms),impl_->next_token++};store();
    }
    score.log_unconditional=log_probability(f[tree.root].inside);
    score.log_ascertainment_correction=impl_->ascertainment?-std::log(impl_->z):0;
    score.log_likelihood=score.log_unconditional+score.log_ascertainment_correction;
    return score;
}
}
