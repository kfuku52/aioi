// Terminal, all-edge NNI experiment on the unmodified production core.
#include "aioi/detail/nonreversible_roots.hpp"
#include "aioi/search.hpp"
#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <map>
#include <stdexcept>

using namespace aioi;
using Edge = std::pair<NodeId, NodeId>;
constexpr double tolerance = 1e-8;

struct Graph {
    Tree skeleton;
    std::vector<std::map<NodeId,double>> adj;
    explicit Graph(const Tree& tree): skeleton(tree), adj(tree.nodes.size()) {
        for (NodeId i=0; i<tree.nodes.size(); ++i) {
            const auto& n=tree.nodes[i];
            if (n.parent && *n.parent!=tree.root) connect(i,*n.parent,n.length.value());
        }
        const auto& ends=tree.nodes.at(tree.root).children;
        connect(ends.at(0),ends.at(1),*tree.nodes[ends[0]].length+*tree.nodes[ends[1]].length);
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
    UndatedDtl& dtl;
    double eta;
    bool nonrev;
    int evaluations=0, impossible=0;
    using Scores=std::map<Edge,double>;
    Scores reconciliation(const Graph& g) const {
        const auto tree=g.rooted(g.first_edge());
        RootInsideReuse reuse(&dtl,tree);
        RootCandidates roots(tree);
        Scores out;
        while (roots.next()) {
            const auto& t=roots.tree();
            const auto& ends=t.nodes[t.root].children;
            out.emplace(std::minmax(ends[0],ends[1]),dtl.evaluate(t,eta).log_likelihood);
        }
        if (out.size()+2!=tree.nodes.size()) throw std::logic_error("root inventory");
        return out;
    }
    Fit evaluate(const Graph& g,const Scores& rec) {
        ++evaluations;
        bool possible=false;
        for (const auto& [edge,ll]:rec) {
            if (std::isnan(ll) || ll==std::numeric_limits<double>::infinity())
                throw std::runtime_error("invalid reconciliation likelihood");
            possible = possible || std::isfinite(ll);
        }
        if (!possible) { ++impossible; return {}; }
        const auto tree=g.rooted(g.first_edge());
        const double rev=verifier.evaluate(tree);
        Scores marginal;
        if (nonrev) marginal=detail::circulation_roots(tree,verifier.compressed_patterns(),model,rev);
        Fit best;
        for (const auto& [edge,ll]:rec) {
            const double seq=nonrev?marginal.at(edge):rev;
            if (std::isnan(seq) || seq==std::numeric_limits<double>::infinity())
                throw std::runtime_error("invalid sequence likelihood");
            if (seq+ll>best.objective+tolerance) best={seq+ll,seq,ll,edge};
        }
        if (!std::isfinite(best.objective)) ++impossible;
        return best;
    }
};

int main(int argc,char** argv) try {
    if (argc!=12) return 2;
    const auto t=parse_newick(read_text(argv[1]),false);
    Graph graph(t);
    if (std::string(argv[11])=="list") {
        for (auto [a,b]:graph.internal()) for (int i=0;i<2;++i) {
            const auto g=graph.neighbor(a,b,i);
            std::cout<<canonical_newick(g.rooted({a,b}))<<"\n";
        }
        return 0;
    }
    const auto alignment=parse_fasta(read_text(argv[2]),"dna");
    const auto species=parse_newick(read_text(argv[3]),true);
    const auto mapping=parse_mapping(read_text(argv[4]));
    const auto model=make_substitution(parse_model("JC",alignment.datatype),alignment.datatype);
    SequenceLikelihood verifier(alignment,model);
    const auto quality=validate_quality({},species.leaf_labels(),{});
    const DtlParameters rates{std::stod(argv[5]),std::stod(argv[6]),std::stod(argv[7])};
    UndatedDtl dtl(species,quality,mapping,rates,argv[9],std::string(argv[10])=="1");
    std::string arm=argv[11];
    if (arm!="B" && arm!="C" && arm!="R") throw std::invalid_argument("arm");
    Scorer score{verifier,model,dtl,std::stod(argv[8]),arm!="R"};
    auto rec=score.reconciliation(graph);
    auto fit=score.evaluate(graph,rec);
    if (!std::isfinite(fit.objective)) throw std::runtime_error("infeasible initial tree");
    const double start=fit.objective;
    int moves=0,sweeps=0,neighbors=0;
    for (int sweep=0;sweep<2 && arm!="B";++sweep) {
        ++sweeps;
        Fit incumbent=fit,alternate;
        Graph keep=graph,change=graph;
        const auto edges=graph.internal();
        if (edges.size()+3!=t.leaf_labels().size()) throw std::logic_error("NNI inventory");
        for (const auto& [a,b]:edges) {
            const double length=graph.adj[a].at(b);
            for (int topology=-1;topology<2;++topology) {
                auto test=topology<0?graph:graph.neighbor(a,b,topology);
                const auto new_rec=topology<0?Scorer::Scores{}:score.reconciliation(test);
                const auto& rooted_rec=topology<0?rec:new_rec;
                if (topology>=0) ++neighbors;
                for (double factor:{1.,.5,2.}) {
                    const double d=factor==1.?length:std::clamp(factor*length,0.,10.);
                    if (d==length && (factor!=1. || topology<0)) continue;
                    test.connect(a,b,d);
                    const Fit candidate=score.evaluate(test,rooted_rec);
                    auto& best=topology<0?incumbent:alternate;
                    if (candidate.objective>best.objective+tolerance) {
                        best=candidate;
                        (topology<0?keep:change)=test;
                    }
                }
            }
        }
        if (alternate.objective<=incumbent.objective+tolerance) {graph=keep;fit=incumbent;break;}
        graph=change; fit=alternate; ++moves; rec=score.reconciliation(graph);
    }
    std::cout<<std::setprecision(17)<<start<<" "<<fit.objective<<" "<<fit.seq<<" "<<fit.rec<<" "
             <<moves<<" "<<sweeps<<" "<<neighbors<<" "<<score.evaluations<<" "<<score.impossible<<"\n"
             <<canonical_newick(graph.rooted(fit.root))<<"\n";
    return 0;
} catch (const std::exception& e) { std::cerr<<e.what()<<"\n";return 1; }
