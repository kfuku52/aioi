// Research driver linked to the released aioi_core. Public infer is unchanged.
#include "aioi/detail/directional.hpp"
#include "aioi/parameters.hpp"
#include <algorithm>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>

using namespace aioi;
using Edge = std::pair<NodeId, NodeId>;
using Scores = detail::EdgeLogLikelihoods;
constexpr double tolerance = 1e-8;
constexpr size_t budget = 500000;

Edge ends(const Tree& t) {
    const auto& children=t.nodes.at(t.root).children;
    return std::minmax(children.at(0),children.at(1));
}
Tree at_edge(const Tree& t, Edge edge) {
    RootCandidates roots(t);
    while (roots.next()) if (ends(roots.tree())==edge) return roots.tree();
    throw std::logic_error("physical root edge missing");
}
Tree anchored(const Tree& t) {
    auto labels=t.leaf_labels();
    auto first=*std::min_element(labels.begin(),labels.end());
    RootCandidates roots(t);
    while (roots.next()) {
        auto [a,b]=ends(roots.tree());
        if (t.nodes[a].label==first || t.nodes[b].label==first) return roots.tree();
    }
    throw std::logic_error("anchor tip missing");
}
struct Rates {DtlParameters dtl{.1,.1,.2}; double eta=.2;};
struct Best {
    Edge root{};
    double seq=-INFINITY, rec=-INFINITY;
    Rates rates;
    double joint() const {return seq+rec;}
};
struct Trial {Tree tree; Best best; NodeId center{};};
struct Search {
    const ValidationReport& data;
    const std::map<std::string,std::string>& mapping;
    const Substitution& gtr;
    SequenceLikelihood& sequence;
    std::string arm;
    size_t evaluations=0, forwards=0, profiles=0, proposals=0, moves=0, sweeps=0;
    bool capped=false;
    double initial=0, last_search=0;

    void charge(size_t n) {
        if (n>budget-evaluations) throw std::runtime_error("outer evaluation cap");
        evaluations+=n;
    }
    std::unique_ptr<UndatedDtl> backend(Rates p) const {
        return std::make_unique<UndatedDtl>(data.species_tree,data.quality,mapping,p.dtl,"uniform",true);
    }
    Scores sequence_scores(const Tree& t,const std::string& method) {
        charge(1);
        if (method=="unrest") {
            detail::DirectionalFits fits;
            auto values=detail::directional_roots(t,sequence.compressed_patterns(),true,fits);
            for (const auto& [edge,fit]:fits) {++profiles;forwards+=fit.evaluations;}
            return values;
        }
        const double ll=sequence.evaluate(t);
        double first_cycle=0;
        if (method=="cycle")
            return detail::final_circulation_roots(t,sequence.compressed_patterns(),gtr,ll,3,first_cycle);
        Scores values;
        RootCandidates roots(t);
        while (roots.next()) values.emplace(ends(roots.tree()),ll);
        return values;
    }
    Best select(const Tree& t,const Scores& scores,UndatedDtl& dtl,Rates rates) {
        RootInsideReuse reuse(&dtl,t);
        RootCandidates roots(t);
        Best best;
        size_t count=0;
        while (roots.next()) {
            charge(1); ++count;
            const auto& r=roots.tree();
            const auto edge=ends(r);
            const auto seq=scores.at(edge), rec=dtl.evaluate(r,rates.eta).log_likelihood;
            if (std::isnan(seq+rec) || seq+rec==INFINITY) throw std::logic_error("invalid root score");
            if (seq+rec>best.joint()+tolerance) best={edge,seq,rec,rates};
        }
        if (count!=scores.size() || count+2!=t.nodes.size()) throw std::logic_error("root inventory");
        return best;
    }
    void refit(Trial& state,const Scores& scores) {
        auto p=state.best.rates;
        auto dtl=backend(p);
        SearchModel model{sequence,dtl.get(),p.eta,{},{}};
        SubstitutionParameters unused;
        // The JC report gives the DTLX parameter fitter zero sequence axes.
        // The selected directional log likelihood stays constant during this fit.
        ParameterEstimator fit(data,mapping,"uniform",true,true,unused,p.dtl,dtl,model);
        JointScore joint;
        joint.sequence=state.best.seq; joint.reconciliation=state.best.rec; joint.update_objective();
        if (!fit.fit(at_edge(state.tree,state.best.root),joint,evaluations,budget))
            throw std::runtime_error("outer evaluation cap");
        p.eta=model.eta;
        auto best=select(state.tree,scores,*dtl,p);
        if (best.joint()+1e-6<joint.objective || best.joint()+1e-6<state.best.joint())
            throw std::logic_error("DTLX refit decreased joint likelihood");
        state.best=best;
    }
    Trial run() {
        Trial state{anchored(data.gene_tree),{}};
        auto interior=backend({});
        auto scores=sequence_scores(state.tree,arm);
        state.best=select(state.tree,scores,*interior,{});
        initial=state.best.joint();
        if (!std::isfinite(initial)) throw std::logic_error("infeasible start");
        refit(state,scores);
        for (size_t i=0;i<4;++i) {
            ++sweeps;
            auto current=state.best.rates;
            auto fitted=backend(current);
            auto evaluate=[&](const Tree& tree) {
                auto seq=sequence_scores(tree,arm);
                auto a=select(tree,seq,*fitted,current);
                auto b=select(tree,seq,*interior,{});
                return b.joint()>a.joint()+tolerance ? b : a;
            };
            Trial alternative;
            size_t count=0;
            // With a terminal anchor, every internal unrooted edge appears
            // exactly once as a child whose parent is not the artificial root.
            NniCandidates nni(state.tree);
            while (nni.next()) {
                const NodeId child=nni.move().child;
                if (*state.tree.nodes[child].parent==state.tree.root) continue;
                ++count;++proposals;
                auto best=evaluate(nni.tree());
                if (best.joint()>alternative.best.joint()+tolerance)
                    alternative={nni.tree(),best,child};
            }
            if (count!=2*(data.alignment.masks.size()-3)) throw std::logic_error("NNI inventory");
            if (!std::isfinite(alternative.best.joint())) break;
            const auto center=alternative.center;
            auto polish=[&](Trial& trial) {
                auto test=trial.tree;
                double length=*test.nodes[center].length;
                for (double factor:{.5,2.}) {
                    const double d=std::clamp(length*factor,1e-12,10.);
                    if (d==length) continue;
                    test.nodes[center].length=d;
                    auto best=evaluate(test);
                    if (best.joint()>trial.best.joint()+tolerance) trial={test,best,center};
                }
            };
            polish(state);polish(alternative);
            const bool changed=alternative.best.joint()>state.best.joint()+tolerance;
            if (changed) {state=std::move(alternative);++moves;}
            scores=sequence_scores(state.tree,arm);
            refit(state,scores);
            if (!changed) break;
            capped=i==3;
        }
        last_search=state.best.joint();
        if (last_search+1e-6<initial) throw std::logic_error("nonmonotone search");
        if (arm=="late") {
            auto final_dtl=backend(state.best.rates);
            state.best=select(state.tree,sequence_scores(state.tree,"unrest"),*final_dtl,state.best.rates);
        }
        return state;
    }
};

int main(int argc,char** argv) try {
    if (argc!=7) return 2;
    const std::string arm=argv[6];
    if (arm!="late" && arm!="cycle" && arm!="unrest") return 2;
    ValidationOptions options;
    options.gene_tree=argv[1]; options.alignment=argv[2]; options.species_tree=argv[3];options.mapping=argv[4];
    options.datatype="dna";options.model="JC";options.dtl_mode="undated";options.reconciliation="DTLX";
    const auto data=validate_inputs(options);
    auto mapping=parse_mapping(read_text(options.mapping));
    SubstitutionParameters p;
    std::ifstream input(argv[5]);
    for (auto& x:p.frequencies) input>>x;
    for (auto& x:p.exchangeabilities) input>>x;
    if (!input) throw std::runtime_error("invalid NJ GTR parameters");
    const auto gtr=make_substitution(parse_model("GTR",Datatype::dna),Datatype::dna,p);
    SequenceLikelihood sequence(data.alignment,gtr);
    Search search{data,mapping,gtr,sequence,arm};
    auto state=search.run();
    auto& b=state.best;
    std::cout<<std::setprecision(17)<<search.initial<<" "<<search.last_search<<" "<<b.seq<<" "<<b.rec
             <<" "<<b.rates.dtl.duplication<<" "<<b.rates.dtl.transfer<<" "<<b.rates.dtl.loss<<" "<<b.rates.eta
             <<" "<<search.sweeps<<" "<<search.moves<<" "<<search.proposals<<" "<<search.evaluations
             <<" "<<search.profiles<<" "<<search.forwards<<" "<<search.capped<<"\n"
             <<canonical_newick(at_edge(state.tree,b.root))<<"\n";
} catch (const std::exception& e) {std::cerr<<e.what()<<"\n";return 1;}
