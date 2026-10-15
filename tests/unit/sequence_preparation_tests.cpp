#include "aioi/search.hpp"
#include <algorithm>
#include <cmath>
#include <iostream>
#include <limits>
#include <numeric>
#include <random>
#include <stdexcept>

namespace {
std::size_t checks=0;
void expect(bool ok,const char* message) {++checks;if(!ok) throw std::runtime_error(message);}
void close(double a,double b) {
    ++checks;
    if(a==-std::numeric_limits<double>::infinity()&&b==a) return;
    if(!(std::isfinite(a)&&std::isfinite(b)&&std::abs(a-b)<1e-8)) throw std::runtime_error("Prepared sequence likelihood differs from full pruning: "+std::to_string(a)+" vs "+std::to_string(b));
}
void patterns(const aioi::Alignment& a) {
    const auto p=aioi::compress_patterns(a);
    std::vector<double> weights(p.masks.size(),0);std::size_t first=0;
    for(std::size_t site=0;site<a.sites;++site) {
        std::vector<std::uint64_t> column;
        for(const auto& [label,masks]:a.masks) {(void)label;column.push_back(masks.at(site));}
        const auto it=std::find(p.masks.begin(),p.masks.end(),column);
        expect(it!=p.masks.end(),"Pattern lost an alignment column");
        const auto id=static_cast<std::size_t>(it-p.masks.begin());
        if(weights[id]==0) expect(id==first++,"Patterns changed first-occurrence order");
        ++weights[id];
    }
    std::vector<std::string> taxa;for(const auto& [label,masks]:a.masks) {(void)masks;taxa.push_back(label);}
    expect(taxa==p.taxa&&weights==p.weights&&first==p.masks.size(),"Pattern weights, taxa or unique count changed");
}
aioi::Tree permute(const aioi::Tree& t,std::mt19937& rng) {
    std::vector<aioi::NodeId> ids(t.nodes.size());std::iota(ids.begin(),ids.end(),0);std::shuffle(ids.begin(),ids.end(),rng);
    auto result=t;result.root=ids[t.root];
    for(std::size_t i=0;i<t.nodes.size();++i) {
        auto node=t.nodes[i];if(node.parent) node.parent=ids[*node.parent];for(auto& c:node.children) c=ids[c];result.nodes[ids[i]]=std::move(node);
    }
    return result;
}
}
int main() {try {
    std::mt19937 rng(2026101502);
    for(const auto& text:{">z\nACAC\n>a\nCACA\n",">z\nANR-?ACG\n>a\nCTYNNACG\n"}) patterns(aioi::parse_fasta(text,"dna"));
    patterns(aioi::parse_fasta(">z\nARNBX-\n>a\nARNDB?\n","aa"));
    patterns(aioi::parse_fasta(">z\nACGNNNACG\n>a\nTCG---TCG\n","codon"));
    for(unsigned n:{1U,2U,8U,64U}) {
        aioi::Alignment a;a.sites=250;
        for(unsigned i=0;i<n;++i) {auto& masks=a.masks["g"+std::to_string(i)];std::vector<std::uint64_t> prefix(17);for(auto& x:prefix) x=1+rng()%15;for(std::size_t j=0;j<a.sites;++j) masks.push_back(prefix[j%17]);}
        patterns(a);
    }
    const auto alignment=aioi::parse_fasta(">a\nACGTNRACGTAC\n>b\nACGTR?ACGTTC\n>c\nTCGTN-ACGTGC\n>d\nTCGTNYACGTGC\n","dna");
    auto tree=aioi::parse_newick("((a:0,b:0.3):0.2,(c:0.1,d:10):0.4);",false);
    for(const std::string model:{"JC","GTR+G4+I"}) {
        aioi::SubstitutionParameters params;params.frequencies={.17,.21,.33,.29};
        auto s=aioi::make_substitution(aioi::parse_model(model,aioi::Datatype::dna),aioi::Datatype::dna,params);
        aioi::SequenceLikelihood cached(alignment,s),fresh(alignment,s,false);
        for(unsigned i=0;i<80;++i) {
            if(i%10==0) {params.gamma_shape=.01+.3*(i+1);params.frequencies={.2,.3,.1,.4};s=aioi::make_substitution(aioi::parse_model(model,aioi::Datatype::dna),aioi::Datatype::dna,params);cached.set_substitution(s);fresh.set_substitution(s);}
            const auto original=tree;
            const auto moves=i%2?aioi::root_candidates(tree):aioi::nni_neighbors(tree);tree=moves[rng()%moves.size()];
            if(i%3==0) tree=permute(tree,rng);
            if(i%5==0) {std::vector<aioi::NodeId> tips;for(auto id:aioi::postorder(tree)) if(tree.nodes[id].leaf()) tips.push_back(id);std::swap(tree.nodes[tips[0]].label,tree.nodes[tips[1]].label);}
            for(const auto& t:{tree,original,tree}) {
                close(cached.evaluate(t),fresh.evaluate(t));close(cached.evaluate(t),aioi::reference_sequence_log_likelihood(t,aioi::compress_patterns(alignment),s));
                for(auto edge:aioi::postorder(t)) if(edge!=t.root) {
                    const auto a=cached.edge_likelihood(t,edge),b=fresh.edge_likelihood(t,edge);
                    for(double length:{0.,1e-12,.05,10.}) {close(a.evaluate(length),b.evaluate(length));auto changed=t;changed.nodes[edge].length=length;close(a.evaluate(length),fresh.evaluate(changed));}
                }
            }
        }
    }
    std::cout<<"Sequence preparation checks="<<checks<<"; column reconstruction, first occurrence, relabel, NodeId permutations, model invalidation and rollback verified\n";
}catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
