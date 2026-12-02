#include "aioi/likelihood.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <bit>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>

namespace aioi {
double legacy_edge_evaluate(const EdgeLikelihood&,double);
std::array<double,3> legacy_edge_derivatives(const EdgeLikelihood&,double);
}
namespace {
std::size_t checks=0;
void exact(double actual,double expected) {
    ++checks;
    if(std::bit_cast<std::uint64_t>(actual)!=std::bit_cast<std::uint64_t>(expected))
        throw std::runtime_error("Edge likelihood changed floating-point bits");
}
void run() {
    const auto tree=aioi::parse_newick("(((a:0,b:0.2):0.1,(c:0.3,d:0.4):0.05):0.07,((e:0.1,f:0.2):0.3,(g:0.4,h:0.1):0.2):0.1);",false);
    for(const std::string name:{"JC","JC+I","GTR+G4","GTR+R4","GTR+G4+I","HKY+G8+I","LG","LG+G4+I","WAG+G8+I","LG+G16+I"}) {
        const bool aa=name.starts_with("LG")||name.starts_with("WAG");
        const auto datatype=aa?aioi::Datatype::aa:aioi::Datatype::dna;
        std::string fasta;
        const std::string alphabet=aa?"ARNDCQEGHILKMFPSTWYVBZJX?-":"ACGTRYSWKMBDHVN?-";
        for(unsigned taxon=0;taxon<8;++taxon) {
            fasta+='>';fasta+=static_cast<char>('a'+taxon);fasta+='\n';
            for(unsigned site=0;site<128;++site)
                fasta+=site%7==0?'A':alphabet[(site*11+(site%5==0?0:taxon*3))%alphabet.size()];
            fasta+='\n';
        }
        const auto alignment=aioi::parse_fasta(fasta,aa?"aa":"dna");
        for(double invariant:{0.,.3,.9,.999}) for(bool incremental:{false,true}) {
            aioi::SubstitutionParameters parameters;
            parameters.gamma_shape=.45;parameters.invariant_fraction=invariant;
            parameters.frequencies={.17,.23,.29,.31};
            const auto substitution=aioi::make_substitution(aioi::parse_model(name,datatype),datatype,parameters);
            aioi::SequenceLikelihood likelihood(alignment,substitution,incremental);
            for(auto id:aioi::postorder(tree)) if(id!=tree.root) {
                auto edge=likelihood.edge_likelihood(tree,id);
                for(bool mixture_cache:{true,false}) {
                    if(!mixture_cache) {edge.mixture_centers.clear();edge.category_scales.clear();}
                    for(double length:{0.,std::numeric_limits<double>::denorm_min(),1e-12,.01,.5,10.}) {
                        // Short positive categories use the stable transition
                        // path tested against the closed form in branch tests.
                        if(std::any_of(substitution.rates.begin(),substitution.rates.end(),[&](double rate) {
                            const auto distance=length*rate;
                            return distance>0&&distance<=1e-8;
                        })) continue;
                        exact(edge.evaluate(length),aioi::legacy_edge_evaluate(edge,length));
                        const auto actual=edge.derivatives(length);
                        const auto expected=aioi::legacy_edge_derivatives(edge,length);
                        for(unsigned k=0;k<3;++k) exact(actual[k],expected[k]);
                    }
                }
            }
        }
    }
}
}
int main() {
    try {run();std::cout<<checks<<" exact edge checks passed\n";return 0;}
    catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}
}
