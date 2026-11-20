// Bounded from-NJ experiment. Both arms share the search and parameter fitter.
#include "aioi/detail/nonreversible_roots.hpp"
#include "aioi/parameters.hpp"
#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <stdexcept>

using namespace aioi;
using Edge = std::pair<NodeId,NodeId>;
using EdgeScores = detail::EdgeLogLikelihoods;
constexpr double eps=1e-8;
constexpr double neg=-std::numeric_limits<double>::infinity();
struct Parameters { DtlParameters rates{.1,.1,.2}; double eta=.1; };
struct Score { double joint=neg, sequence=neg, reconciliation=neg; Edge root{}; };
struct Fit { Tree tree; Parameters p; Score score; };
struct Counts { std::size_t sequence=0,roots=0,rate_trials=0,proposals=0; };

Edge ends(const Tree& tree) {
    const auto& c=tree.nodes.at(tree.root).children;
    return std::minmax(c.at(0),c.at(1));
}
Tree reroot(const Tree& tree,Edge edge) {
    RootCandidates candidates(tree);
    while(candidates.next()) if(ends(candidates.tree())==edge) return candidates.tree();
    throw std::logic_error("root edge missing");
}
Tree anchor(const Tree& tree) {
    const auto tips=tree.leaf_labels();
    const auto label=*std::min_element(tips.begin(),tips.end());
    RootCandidates candidates(tree);
    while(candidates.next()) {
        const auto& t=candidates.tree();const auto [a,b]=ends(t);
        if(t.nodes[a].label==label || t.nodes[b].label==label) return t;
    }
    throw std::logic_error("anchor tip missing");
}

class Search {
public:
    Search(const ValidationReport& data,std::map<std::string,std::string> mapping,bool circulation):
        data_(data),mapping_(std::move(mapping)),circulation_(circulation),
        substitution_(make_substitution(data.model,data.alignment.datatype)),
        seq_(data.alignment,substitution_),interior_(backend(Parameters{})) {}

    Fit initial(const Tree& nj) {
        Fit state{anchor(nj),{},{}};
        state.score=joint(sequence(state.tree),reconciliation(state.tree,*interior_,state.p.eta));
        initial_score=state.score;
        if (!std::isfinite(state.score.joint)) throw std::runtime_error("infeasible NJ");
        refit(state);
        return state;
    }
    Fit sweep(const Fit& start) {
        auto fitted=backend(start.p);
        const auto topology=canonical_newick(start.tree,false);
        std::set<std::string> seen{topology};
        std::vector<Fit> leading;
        SprCandidates proposals(start.tree,5);
        while(proposals.next()) {
            auto tree=anchor(proposals.tree());
            if(!seen.insert(canonical_newick(tree,false)).second) continue;
            ++counts.proposals;
            const auto ll=sequence(tree);
            auto scored=joint(ll,reconciliation(tree,*fitted,start.p.eta));
            const auto alternate=joint(ll,reconciliation(tree,*interior_,Parameters{}.eta));
            Parameters p=start.p;
            if(alternate.joint>scored.joint+eps) {scored=alternate;p={};}
            if(!std::isfinite(scored.joint)) continue;
            auto it=leading.begin();
            while(it!=leading.end() && scored.joint<=it->score.joint+eps) ++it;
            if(it!=leading.end() || leading.size()<2) {
                leading.insert(it,Fit{std::move(tree),p,scored});
                if(leading.size()>2) leading.pop_back();
            }
        }
        Fit best=start;
        polish(best);
        for(auto& state:leading) {
            polish(state);
            if(state.score.joint>best.score.joint+eps) best=std::move(state);
        }
        if(best.score.joint+eps<start.score.joint) throw std::logic_error("objective decrease");
        return best;
    }
    Counts counts;
    Score initial_score;
private:
    const ValidationReport& data_;
    std::map<std::string,std::string> mapping_;
    bool circulation_;
    Substitution substitution_;
    SequenceLikelihood seq_;
    std::unique_ptr<UndatedDtl> interior_;

    std::unique_ptr<UndatedDtl> backend(Parameters p) const {
        return std::make_unique<UndatedDtl>(data_.species_tree,data_.quality,mapping_,p.rates,"uniform",true);
    }
    EdgeScores reconciliation(const Tree& t,UndatedDtl& dtl,double eta) {
        RootInsideReuse reuse(&dtl,t);
        RootCandidates roots(t);
        EdgeScores result;
        while(roots.next()) {
            result.emplace(ends(roots.tree()),dtl.evaluate(roots.tree(),eta).log_likelihood);
            ++counts.roots;
        }
        if(result.size()+2!=t.nodes.size()) throw std::logic_error("root inventory");
        return result;
    }
    struct Sequence { double reversible; EdgeScores marginal; };
    Sequence sequence(const Tree& t) {
        ++counts.sequence;
        Sequence out{seq_.evaluate(t),{}};
        if(circulation_) out.marginal=detail::circulation_roots(t,seq_.compressed_patterns(),substitution_,out.reversible);
        return out;
    }
    Score joint(const Sequence& seq,const EdgeScores& rec) const {
        Score best;
        for(const auto& [edge,r]:rec) {
            const auto s=circulation_? seq.marginal.at(edge) : seq.reversible;
            if(std::isnan(s+r) || s+r==std::numeric_limits<double>::infinity())
                throw std::runtime_error("invalid likelihood");
            if(s+r>best.joint+eps) best={s+r,s,r,edge};
        }
        return best;
    }
    void refit(Fit& state) {
        const auto rooted=reroot(state.tree,state.score.root);
        auto dtl=backend(state.p);
        SearchModel model{seq_,dtl.get(),state.p.eta,{},{}};
        SubstitutionParameters sp;
        JointScore fitted;
        fitted.sequence=state.score.sequence;fitted.reconciliation=state.score.reconciliation;
        fitted.update_objective();
        ParameterEstimator estimator(data_,mapping_,"uniform",true,true,sp,state.p.rates,dtl,model);
        std::size_t trial=0;
        if(!estimator.fit(rooted,fitted,trial,100000)) throw std::runtime_error("rate fit limit");
        counts.rate_trials+=trial;
        state.p.eta=model.eta;
        const auto result=joint(sequence(state.tree),reconciliation(state.tree,*dtl,state.p.eta));
        if(result.joint+1e-6<state.score.joint || result.joint+1e-6<fitted.objective)
            throw std::logic_error("rate fit verification");
        state.score=result;
    }
    void polish(Fit& state) {
        refit(state);
        auto dtl=backend(state.p);
        const auto rec=reconciliation(state.tree,*dtl,state.p.eta);
        // A two-child artificial root splits one physical edge into two halves.
        const auto root=state.tree.root;
        const auto [a,b]=ends(state.tree);
        for(NodeId i=0;i<state.tree.nodes.size();++i) {
            if(i==root || i==b) continue;
            const auto original=*state.tree.nodes[i].length+(i==a ? *state.tree.nodes[b].length : 0.);
            auto set=[&](double d) {
                if(i==a) state.tree.nodes[a].length=state.tree.nodes[b].length=.5*d;
                else state.tree.nodes[i].length=d;
            };
            double chosen=original;
            for(double factor:{.5,2.}) {
                const auto d=std::clamp(original*factor,1e-6,10.);
                if(d==original) continue;
                set(d);
                const auto score=joint(sequence(state.tree),rec);
                if(score.joint>state.score.joint+eps) {chosen=d;state.score=score;}
            }
            set(chosen);
        }
        refit(state);
    }
};

int main(int argc,char** argv) try {
    if(argc!=6) return 2;
    const std::string arm=argv[5];
    if(arm!="N" && arm!="V") return 2;
    ValidationOptions opt;
    opt.gene_tree=argv[1];opt.alignment=argv[2];opt.species_tree=argv[3];opt.mapping=argv[4];
    opt.model="JC";opt.datatype="dna";opt.dtl_mode="undated";opt.reconciliation="DTLX";
    const auto data=validate_inputs(opt);
    Search search(data,parse_mapping(read_text(opt.mapping)),arm=="N");
    auto state=search.initial(data.gene_tree);
    int moves=0,rounds=0;bool capped=false;
    for(int i=0;i<3;++i) {
        ++rounds;
        auto next=search.sweep(state);
        const bool changed=canonical_newick(next.tree,false)!=canonical_newick(state.tree,false);
        state=std::move(next);
        if(!changed) break;
        ++moves;capped=i==2;
    }
    const auto& c=search.counts;const auto& p=state.p;
    std::cout<<std::setprecision(17)<<search.initial_score.joint<<" "<<state.score.joint<<" "
             <<state.score.sequence<<" "<<state.score.reconciliation<<" "<<p.rates.duplication<<" "
             <<p.rates.transfer<<" "<<p.rates.loss<<" "<<p.eta<<" "<<rounds<<" "<<moves<<" "
             <<capped<<" "<<c.sequence<<" "<<c.roots<<" "<<c.rate_trials<<" "<<c.proposals<<"\n"
             <<canonical_newick(reroot(state.tree,state.score.root))<<"\n";
    return 0;
} catch(const std::exception& e) {std::cerr<<e.what()<<"\n";return 1;}
