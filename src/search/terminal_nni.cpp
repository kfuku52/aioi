#include "aioi/detail/cpu_budget.hpp"
#include "aioi/detail/terminal_nni.hpp"
#include "aioi/detail/nonreversible_roots.hpp"
#include "aioi/error.hpp"
#include "aioi/progress.hpp"
#include "aioi/search.hpp"
#include <algorithm>
#include <cmath>
#include <limits>
#include <map>

namespace aioi::detail {
namespace {
using Edge=std::pair<NodeId,NodeId>;
constexpr double tolerance=1e-8;

struct Graph {
    Tree skeleton;
    std::vector<std::map<NodeId,double>> adj;
    explicit Graph(const Tree& tree): adj(tree.nodes.size()) {
        // Preorder identifies edges independently of the ordinary search's
        // temporary node numbering. It also reproduces saved-tree tie order.
        std::vector<NodeId> order{tree.root}, index(tree.nodes.size());
        while (!order.empty()) {
            const auto i=order.back(); order.pop_back();
            const auto& n=tree.nodes.at(i);
            index[i]=skeleton.nodes.size();
            skeleton.nodes.push_back(n);
            for (auto it=n.children.rbegin();it!=n.children.rend();++it) order.push_back(*it);
        }
        skeleton.root=0;
        for (NodeId i=0;i<tree.nodes.size();++i) {
            const auto& n=tree.nodes[i];
            if (n.parent && *n.parent!=tree.root) connect(index[i],index[*n.parent],n.length.value());
        }
        const auto& ends=tree.nodes.at(tree.root).children;
        connect(index[ends.at(0)],index[ends.at(1)],*tree.nodes[ends[0]].length+*tree.nodes[ends[1]].length);
    }
    void connect(NodeId a,NodeId b,double length) { adj[a][b]=adj[b][a]=length; }
    void disconnect(NodeId a,NodeId b) { adj[a].erase(b); adj[b].erase(a); }
    std::vector<Edge> internal() const {
        std::vector<Edge> out;
        for (NodeId a=0;a<adj.size();++a) if (adj[a].size()==3)
            for (const auto& [b,d]:adj[a]) if (a<b && adj[b].size()==3) out.emplace_back(a,b);
        return out;
    }
    std::vector<NodeId> others(NodeId a,NodeId b) const {
        std::vector<NodeId> out;
        for (const auto& [i,length]:adj[a]) if (i!=b) out.push_back(i);
        return out;
    }
    Graph neighbor(NodeId a,NodeId b,int alternative) const {
        auto g=*this;
        const auto x=others(a,b).at(0), y=others(b,a).at(alternative);
        g.disconnect(a,x); g.disconnect(b,y);
        g.connect(b,x,adj[a].at(x)); g.connect(a,y,adj[b].at(y));
        return g;
    }
    Tree rooted(Edge edge) const {
        Tree tree=skeleton;
        tree.nodes[tree.root].parent.reset(); tree.nodes[tree.root].length.reset();
        const auto [a,b]=edge;
        const auto orient=[&](auto&& self,NodeId n,NodeId excluded,NodeId parent,double length)->void {
            auto& node=tree.nodes[n];
            node.parent=parent; node.length=length; node.children.clear();
            for (const auto& [child,d]:adj[n]) if (child!=excluded) {
                node.children.push_back(child); self(self,child,n,n,d);
            }
        };
        tree.nodes[tree.root].children={a,b};
        const double half=adj[a].at(b)/2;
        orient(orient,a,b,tree.root,half); orient(orient,b,a,tree.root,half);
        return tree;
    }
    Edge first_edge() const {
        for (NodeId i=0;i<adj.size();++i) if (!adj[i].empty()) return {i,adj[i].begin()->first};
        throw std::logic_error("no edges");
    }
};

struct Fit {
    double objective=-std::numeric_limits<double>::infinity(), seq=0, rec=0;
    Edge root{};
};
struct Scorer {
    SequenceLikelihood& verifier;
    const Substitution& model;
    const ReconciliationBackend& dtl;
    double eta;
    TerminalNniResult& result;
    std::size_t budget;
    bool charge(std::size_t n) {
        if (n>budget-result.evaluations || CpuBudget::expired()) {result.exhausted=true;return false;}
        result.evaluations+=n;
        progress_poll();
        return true;
    }
    using Scores=std::map<Edge,double>;
    Scores reconciliation(const Graph& g) {
        if (g.adj.size()-2>budget-result.evaluations) {result.exhausted=true;return {};}
        const auto tree=g.rooted(g.first_edge());
        RootInsideReuse reuse(&dtl,tree);
        RootCandidates roots(tree);
        Scores out;
        while (roots.next()) {
            if (!charge(1)) return {};
            const auto& t=roots.tree();
            const auto& ends=t.nodes[t.root].children;
            out.emplace(std::minmax(ends[0],ends[1]),dtl.evaluate(t,eta).log_likelihood);
        }
        if (out.size()+2!=tree.nodes.size()) throw std::logic_error("root inventory");
        return out;
    }
    Fit evaluate(const Graph& g,const Scores& rec) {
        if (rec.empty() || !charge(1)) return {};
        bool possible=false;
        for (const auto& [edge,ll]:rec) {
            if (std::isnan(ll) || ll==std::numeric_limits<double>::infinity())
                throw Error(ExitCode::numerical,"Invalid terminal NNI reconciliation likelihood");
            possible = possible || std::isfinite(ll);
        }
        if (!possible) return {};
        const auto tree=g.rooted(g.first_edge());
        const double rev=verifier.evaluate(tree);
        const auto marginal=detail::circulation_roots(tree,verifier.compressed_patterns(),model,rev);
        Fit best;
        for (const auto& [edge,ll]:rec) {
            const double seq=marginal.at(edge);
            if (std::isnan(seq) || seq==std::numeric_limits<double>::infinity())
                throw Error(ExitCode::numerical,"Invalid terminal NNI sequence likelihood");
            if (seq+ll>best.objective+tolerance) best={seq+ll,seq,ll,edge};
        }
        return best;
    }
};

}

TerminalNniResult terminal_nni(const Tree& tree,SequenceLikelihood& sequence,const Substitution& model,
                               const ReconciliationBackend& dtl,double eta,bool optimize_branches,
                               std::size_t budget) {
    TerminalNniResult result;
    // A complete initial pass needs one reconciliation per physical edge and
    // one all-edge sequence score. Keep the ordinary estimate if it cannot fit.
    if (tree.nodes.size()<3 || tree.nodes[tree.root].children.size()!=2)
        invalid("Terminal NNI requires a rooted binary tree with at least two leaves");
    if (budget<tree.nodes.size()-1) {result.exhausted=true;return result;}
    Graph graph(tree);
    Scorer score{sequence,model,dtl,eta,result,budget};
    auto rec=score.reconciliation(graph);
    auto fit=score.evaluate(graph,rec);
    if (result.exhausted) return result;
    if (!std::isfinite(fit.objective)) throw Error(ExitCode::numerical,"No feasible terminal NNI starting root");
    result.initial_joint=fit.objective;
    for (int sweep=0;sweep<2;++sweep) {
        Fit incumbent=fit,alternate;
        Graph keep=graph,change=graph;
        const auto edges=graph.internal();
        if (edges.empty()) break;
        ++result.sweeps;
        for (const auto& [a,b]:edges) {
            const double length=graph.adj[a].at(b);
            for (int topology=-1;topology<2;++topology) {
                auto test=topology<0?graph:graph.neighbor(a,b,topology);
                const auto new_rec=topology<0?Scorer::Scores{}:score.reconciliation(test);
                const auto& rooted_rec=topology<0?rec:new_rec;
                if (result.exhausted) break;
                if (topology>=0) ++result.neighbors;
                for (double factor:{1.,.5,2.}) {
                    if (!optimize_branches && factor!=1.) break;
                    const double d=factor==1.?length:std::clamp(factor*length,0.,10.);
                    if (d==length && (factor!=1. || topology<0)) continue;
                    test.connect(a,b,d);
                    const Fit candidate=score.evaluate(test,rooted_rec);
                    if (result.exhausted) break;
                    auto& best=topology<0?incumbent:alternate;
                    if (candidate.objective>best.objective+tolerance) {
                        best=candidate;
                        (topology<0?keep:change)=test;
                    }
                }
                if (result.exhausted) break;
            }
            if (result.exhausted) break;
        }
        if (alternate.objective<=incumbent.objective+tolerance) {graph=std::move(keep);fit=incumbent;break;}
        graph=std::move(change);fit=alternate;++result.moves;
        if (result.exhausted || sweep==1) break;
        rec=score.reconciliation(graph);
        if (result.exhausted) break;
    }
    result.tree=graph.rooted(fit.root);
    result.joint=fit.objective; result.log_sequence=fit.seq; result.log_reconciliation=fit.rec;
    return result;
}
}
