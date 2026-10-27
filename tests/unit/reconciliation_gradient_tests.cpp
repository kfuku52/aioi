#include "aioi/reconciliation.hpp"
#include "aioi/search.hpp"
#include "aioi/parameters.hpp"
#include <cmath>
#include <iostream>
#include <limits>
#include <stdexcept>

using namespace aioi;
namespace {
std::string balanced(unsigned a,unsigned b) {if(b-a==1) return "S"+std::to_string(a);const auto m=(a+b)/2;return "("+balanced(a,m)+","+balanced(m,b)+")";}
Tree reverse_ids(const Tree& tree) {
    auto result=tree;const auto last=tree.nodes.size()-1;result.root=last-tree.root;
    for(NodeId i=0;i<tree.nodes.size();++i) {
        auto node=tree.nodes[i];if(node.parent) node.parent=last-*node.parent;
        for(auto& child:node.children) child=last-child;
        result.nodes[last-i]=std::move(node);
    }
    return result;
}
}
int main() {try {
    std::size_t checks=0;double max_error=0;
    auto tree=parse_newick("(((a:.1,c:.1):.1,b:.1):.1,(d:.1,(e:.1,f:.1):.1):.1);",false);
    for(unsigned ns:{4,16,32,64}) {
        auto species=parse_newick(balanced(0,ns)+";",true);
        std::map<std::string,std::string> mapping{{"a","S0"},{"b","S1"},{"c","S2"},{"d","S3"},{"e","S0"},{"f","S1"}};
        for(double rho:{1.,.8,1e-6}) for(bool condition:{false,true}) for(double eta:{0.,.3,1.}) {
            QualityResult quality;for(const auto& s:species.leaf_labels()) quality.species[s].detection=rho;
            DtlParameters rates{.02,.01,.3};UndatedDtl fast(species,quality,mapping,rates,"uniform",condition);
            const auto v=fast.evaluate_gradient(tree,eta);
            const auto without_eta=fast.evaluate_gradient(tree,eta,false);
            if(std::abs(without_eta.score.log_likelihood-v.score.log_likelihood)>1e-9)
                throw std::runtime_error("Skipping eta derivative changed gradient score");
            for(unsigned axis=0;axis<3;++axis) {
                if(std::abs(without_eta.gradient[axis]-v.gradient[axis])>1e-8*(1+std::abs(v.gradient[axis])))
                    throw std::runtime_error("Skipping eta derivative changed rate gradient");
                ++checks;
            }
            UndatedDtl oracle(species,quality,mapping,rates,"uniform",condition,false,false);
            if(std::abs(v.score.log_likelihood-oracle.evaluate(tree,eta).log_likelihood)>1e-9) throw std::runtime_error("gradient likelihood differs from dense reference");
            for(unsigned axis=0;axis<4;++axis) {
                const double x=axis==0?rates.duplication:axis==1?rates.transfer:axis==2?rates.loss:eta,h=1e-6;
                auto f=[&](double y) {auto p=rates;double e=eta;if(axis==0) p.duplication=y;else if(axis==1) p.transfer=y;else if(axis==2) p.loss=y;else e=y;
                    UndatedDtl d(species,quality,mapping,p,"uniform",condition,false,false);return d.evaluate(tree,e).log_likelihood;};
                double expected;
                if(x==0) expected=(-3*f(x)+4*f(x+h)-f(x+2*h))/(2*h);
                else if(axis==3&&x==1) expected=(3*f(x)-4*f(x-h)+f(x-2*h))/(2*h);
                else expected=(f(x+h)-f(x-h))/(2*h);
                const auto error=std::abs(v.gradient[axis]-expected)/(1+std::abs(expected));max_error=std::max(max_error,error);++checks;
                if(!std::isfinite(v.gradient[axis])||error>2e-5) {std::cerr<<"ns="<<ns<<" rho="<<rho<<" condition="<<condition<<" eta="<<eta<<" axis="<<axis<<" actual="<<v.gradient[axis]<<" expected="<<expected<<" error="<<error<<'\n';throw std::runtime_error("implicit reconciliation gradient fails independent finite differences");}
            }
        }
        // Zero transfer and duplication on a one-copy tree, eta endpoints, and
        // crown origin expose boundary derivatives that zero-weight X terms carry.
        auto single=parse_newick("((a,b),(c,d));",false);mapping.erase("e");mapping.erase("f");QualityResult q;for(const auto& s:species.leaf_labels()) q.species[s].detection=.7;
        for(double eta:{0.,.3,1.}) {UndatedDtl d(species,q,mapping,{0,0,.3},"crown");const auto v=d.evaluate_gradient(single,eta);
            if(std::isfinite(v.score.log_likelihood)) {
                for(unsigned k=0;k<4;++k) if(!std::isfinite(v.gradient[k])) throw std::runtime_error("nonfinite boundary derivative");
                UndatedDtl oracle(species,q,mapping,{0,0,.3},"crown",true,false,false);
                if(std::abs(v.score.log_likelihood-oracle.evaluate(single,eta).log_likelihood)>1e-9) throw std::runtime_error("boundary score mismatch");++checks;
            }
        }
    }
    { // Last-use reclamation must also cover shallow trees and arbitrary IDs.
        const auto species=parse_newick("((S0,S1),(S2,S3));",true);
        const std::map<std::string,std::string> mapping{{"a","S0"},{"b","S1"},{"c","S2"},{"d","S3"},{"e","S0"},{"f","S1"}};
        QualityResult q;for(const auto& s:species.leaf_labels()) q.species[s].detection=.8;
        const DtlParameters rates{.02,.01,.3};
        for(const auto& text:{"a;","(a,b);","((a,b),(c,d));","(((a,c),b),(d,(e,f)));"}) {
            const auto original=parse_newick(text,false);
            for(const auto& gene:{original,reverse_ids(original)}) for(double eta:{0.,.3,1.}) for(bool differentiate:{false,true}) {
                UndatedDtl fast(species,q,mapping,rates),dense(species,q,mapping,rates,"uniform",true,false,false);
                const auto value=fast.evaluate_gradient(gene,eta,differentiate);
                if(std::abs(value.score.log_likelihood-dense.evaluate(gene,eta).log_likelihood)>1e-9)
                    throw std::runtime_error("Gradient lifetime score failed shallow/permuted reference");
                for(unsigned axis=0;axis<3;++axis) {
                    auto plus=rates,minus=rates;constexpr double h=1e-6;
                    (axis==0?plus.duplication:axis==1?plus.transfer:plus.loss)+=h;
                    (axis==0?minus.duplication:axis==1?minus.transfer:minus.loss)-=h;
                    UndatedDtl a(species,q,mapping,plus,"uniform",true,false,false),b(species,q,mapping,minus,"uniform",true,false,false);
                    const double expected=(a.evaluate(gene,eta).log_likelihood-b.evaluate(gene,eta).log_likelihood)/(2*h);
                    if(!std::isfinite(value.gradient[axis])||std::abs(value.gradient[axis]-expected)>2e-5*(1+std::abs(expected)))
                        throw std::runtime_error("Gradient lifetime failed independent shallow/permuted finite difference");
                    ++checks;
                }
            }
        }
        for(auto& [label,quality]:q.species) {static_cast<void>(label);quality.detection=0;}
        UndatedDtl impossible(species,q,mapping,rates,"uniform",false);
        for(double eta:{0.,.3,1.}) for(bool differentiate:{false,true}) {
            const auto value=impossible.evaluate_gradient(tree,eta,differentiate);
            if(value.score.log_likelihood!=-std::numeric_limits<double>::infinity())
                throw std::runtime_error("Impossible gradient state changed feasibility");
            for(unsigned axis=0;axis<(differentiate?4U:3U);++axis) {
                if(!std::isnan(value.gradient[axis])) throw std::runtime_error("Impossible gradient lost undefined-derivative classification");
                ++checks;
            }
        }
    }
    {
        ValidationReport r;r.species_tree=parse_newick("((A,B),(C,D));",true);r.model=parse_model("JC",Datatype::dna);r.reconciliation="DTLX";
        r.alignment=parse_fasta(">a\nACGTACGT\n>b\nTCGTACGT\n>c\nGGGTATGT\n>d\nACGTATGC\n>e\nTCGTTCGC\n>f\nGGGTTCGC\n","dna");
        for(const auto& s:r.species_tree.leaf_labels()) r.quality.species[s].detection=.8;
        const std::map<std::string,std::string> m{{"a","A"},{"b","B"},{"c","C"},{"d","D"},{"e","A"},{"f","B"}};
        for(double eta:{0.,.3,1.}) for(std::size_t cap:{1,2,20,1000}) {
            SubstitutionParameters sp;DtlParameters p{.1,.04,.2};SequenceLikelihood seq(r.alignment,make_substitution(r.model,Datatype::dna));
            auto dtl=std::make_unique<UndatedDtl>(r.species_tree,r.quality,m,p);SearchModel model{seq,dtl.get(),eta,{}};
            model.eta_penalty=.2;model.eta_precision=2;model.eta_center=.25;
            auto score=score_tree(tree,seq,dtl.get(),eta,.2,2,.25);const auto initial=score.objective;std::size_t used=1;
            ParameterEstimator fit(r,m,"uniform",true,true,sp,p,dtl,model,true,true);fit.fit(tree,score,used,cap);
            UndatedDtl oracle(r.species_tree,r.quality,m,p,"uniform",true,false,false);
            const auto expected=score_tree(tree,seq,&oracle,model.eta,.2,2,.25);
            if(used>cap||score.objective<initial-1e-8||std::abs(expected.objective-score.objective)>1e-8) throw std::runtime_error("analytic optimizer violates budget/monotonicity/dense verification");++checks;
        }
    }
    {
        auto species=parse_newick(balanced(0,64)+";",true);QualityResult q;for(const auto& s:species.leaf_labels()) q.species[s].detection=.8;
        auto gene=species;std::map<std::string,std::string> mapping;unsigned i=0;
        for(auto id:postorder(gene)) if(gene.nodes[id].leaf()) {const auto label="g"+std::to_string(i);gene.nodes[id].label=label;mapping[label]="S"+std::to_string((7*i++)%64);}
        UndatedDtl cached(species,q,mapping,{.02,.01,.3});UndatedDtl dense(species,q,mapping,{.02,.01,.3},"uniform",true,false,false,RecipientAggregation::positive_subtrees,ReferenceSolve::batched);
        const auto roots=root_candidates(gene);
        for(unsigned pass=0;pass<2;++pass) for(unsigned j=0;j<24;++j) for(double eta:{0.,.15,.3,.6,1.}) {
            const auto& t=roots[j*(roots.size()-1)/23];const auto score=cached.evaluate(t,eta).log_likelihood;
            if(j%8==0&&std::abs(score-dense.evaluate(t,eta).log_likelihood)>1e-8) throw std::runtime_error("evicting cache differs from independent dense X1");
            const auto s=cached.cache_statistics();if(s.entries>4096||s.bytes>67108864) throw std::runtime_error("LRU cache escaped accounting ceiling");++checks;
        }
        if(cached.cache_statistics().lru_evictions==0) throw std::runtime_error("LRU fixture caused no actual eviction");
    }
    // Zero-transfer setup may omit recipient means, but its boundary gradient
    // must still include the first-order transfer contribution at the zero boundary.
    {
        const auto species=parse_newick("((A,B),(C,D));",true);
        const auto gene=parse_newick("((a,c),(b,d));",false);
        QualityResult q;for(const auto& label:species.leaf_labels()) q.species[label].detection=.8;
        const std::map<std::string,std::string> mapping{{"a","A"},{"b","B"},{"c","C"},{"d","D"}};
        auto oracle=[&](double transfer) {
            return UndatedDtl(species,q,mapping,{.02,transfer,.3},"uniform",true,false,false,
                RecipientAggregation::positive_subtrees,ReferenceSolve::scalar,
                OptimizedRecipients::positive_exceptions,OptimizedSolve::tree_elimination);
        };
        // Keep the independent positive reference separate from the optimized path.
        UndatedDtl fast(species,q,mapping,{.02,0,.3},"uniform",true,true,false,
            RecipientAggregation::explicit_sum,ReferenceSolve::scalar,
            OptimizedRecipients::positive_exceptions,OptimizedSolve::tree_elimination);
        const auto gradient=fast.evaluate_gradient(gene,.3);
        // The boundary slope is about 284 here; 1e-6 has visible O(h^2)
        // truncation in the one-sided formula. Resolve it before comparing.
        constexpr double h=1e-7;
        const double f0=oracle(0).evaluate(gene,.3).log_likelihood;
        const double f1=oracle(h).evaluate(gene,.3).log_likelihood;
        const double f2=oracle(2*h).evaluate(gene,.3).log_likelihood;
        if(std::abs(fast.evaluate(gene,.3).log_likelihood-f0)>1e-9 ||
           std::abs(gradient.score.log_likelihood-f0)>1e-9 ||
           std::abs(gradient.gradient[1]-(-3*f0+4*f1-f2)/(2*h))>1e-5)
            throw std::runtime_error("Zero-transfer boundary mismatch: score="+std::to_string(gradient.score.log_likelihood)+" reference="+std::to_string(f0)+
                " gradient="+std::to_string(gradient.gradient[1])+" finite_difference="+std::to_string((-3*f0+4*f1-f2)/(2*h)));
        ++checks;
    }
    std::cout<<"gradient/cache checks="<<checks<<", maximum scaled finite-difference error="<<max_error<<"\n";
}catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
