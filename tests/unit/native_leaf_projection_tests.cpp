#include "aioi/likelihood.hpp"
#include "aioi/search.hpp"
#include <bit>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <stdexcept>

namespace {
std::size_t checks=0;
void verify(const aioi::EdgeLikelihood& p) {
    const auto& s=p.substitution;const auto n=s.states,cats=s.rates.size();
    for(std::size_t site=0;site<p.pattern_weights.size();++site) for(std::size_t cat=0;cat<cats;++cat) {
        const auto offset=(site*cats+cat)*n;
        for(std::size_t k=0;k<n;++k) {
            // Independent slow dense projection of the public profile values.
            double left=0,right=0;
            for(std::size_t i=0;i<n;++i) {
                const double root=std::sqrt(s.frequencies[i]);
                left+=p.outside[offset+i]*(s.eigenvectors[i*n+k]/root);
                right+=p.inside[offset+i]*(s.eigenvectors[i*n+k]*root);
            }
            ++checks;
            if(std::bit_cast<std::uint64_t>(p.coefficients[offset+k])!=std::bit_cast<std::uint64_t>(left*right))
                throw std::runtime_error("Native projection changed coefficient bits");
        }
    }
}
}
int main() {try {
    const auto initial=aioi::parse_newick("(((a:0,b:1e-12):0.1,c:0.3):0.05,(d:0.2,(e:0.1,f:0.4):0.2):0.1);",false);
    for(const std::string model:{"JC","GTR+G4+I","HKY+G8+I","LG+G4+I","WAG+G8+I"}) {
        const bool aa=model.starts_with("LG")||model.starts_with("WAG");const auto type=aa?aioi::Datatype::aa:aioi::Datatype::dna;
        const std::string alphabet=aa?"ARNDCQEGHILKMFPSTWYV":"ACGT";std::string fasta;
        for(unsigned tip=0;tip<6;++tip) {
            fasta+='>';fasta+=static_cast<char>('a'+tip);fasta+='\n';
            for(unsigned site=0;site<37;++site) fasta+=site%11==0?'?':site%7==0?(aa?'B':'R'):alphabet[(site*7+tip*3)%alphabet.size()];
            fasta+='\n';
        }
        const auto alignment=aioi::parse_fasta(fasta,aa?"aa":"dna");
        for(bool cache:{false,true}) {
            aioi::SubstitutionParameters parameters;parameters.gamma_shape=.45;parameters.invariant_fraction=.3;parameters.frequencies={.17,.23,.29,.31};
            auto substitution=aioi::make_substitution(aioi::parse_model(model,type),type,parameters);
            aioi::SequenceLikelihood likelihood(alignment,substitution,cache);auto tree=initial;
            for(unsigned phase=0;phase<6;++phase) {
                if(phase==1) tree=aioi::nni_neighbors(initial).front();
                if(phase==2) tree=aioi::root_candidates(initial).front();
                if(phase==3) {
                    tree=initial;const auto size=initial.nodes.size();tree.root=size-1-initial.root;
                    for(std::size_t i=0;i<size;++i) {
                        auto node=initial.nodes[i];if(node.parent) node.parent=size-1-*node.parent;
                        for(auto& child:node.children) child=size-1-child;
                        tree.nodes[size-1-i]=std::move(node);
                    }
                    likelihood.release_workspace();
                }
                if(phase==4) {parameters.gamma_shape=.81;parameters.invariant_fraction=.9;substitution=aioi::make_substitution(aioi::parse_model(model,type),type,parameters);likelihood.set_substitution(substitution);}
                if(phase==5) tree=initial;
                for(auto edge:aioi::postorder(tree)) if(edge!=tree.root) verify(likelihood.edge_likelihood(tree,edge));
            }
        }
    }
    std::cout<<checks<<" exact dense-reference coefficients passed across clear/ambiguous/missing states, topology/root, model and workspace changes\n";
} catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
