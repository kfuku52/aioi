#include "aioi/likelihood.hpp"
#include "aioi/search.hpp"
#include <cmath>
#include <iostream>
#include <stdexcept>

namespace {
std::size_t checks=0;
void close(double a,double b) {
    ++checks;
    if(a==b) return;
    if(!std::isfinite(a)||!std::isfinite(b)||std::abs(a-b)>1e-8)
        throw std::runtime_error("Compact tip likelihood differs from independent pruning");
}
}
int main() {try {
    const auto tree=aioi::parse_newick("(((a:0.1,b:0.2):0.1,c:0.3):0.1,(d:0.2,(e:0.1,f:0.2):0.1):0.2);",false);
    for(bool aa:{false,true}) for(unsigned ambiguity=0;ambiguity<4;++ambiguity) {
        const auto type=aa?aioi::Datatype::aa:aioi::Datatype::dna;
        const std::string alphabet=aa?"ARNDCQEGHILKMFPSTWYV":"ACGT";
        std::string fasta;
        for(unsigned tip=0;tip<6;++tip) {
            fasta+='>';fasta+=static_cast<char>('a'+tip);fasta+='\n';
            for(unsigned site=0;site<79;++site) {
                char state=alphabet[(site*7+tip*(site%5+1))%alphabet.size()];
                if(ambiguity==1&&tip%2==0&&site%7==0) state=aa?'B':'R';
                if(ambiguity==2&&site%11==0) state=aa?'X':'N';
                // All-missing columns in an otherwise valid alignment.
                if(ambiguity==3&&site>0) state='?';
                fasta+=state;
            }
            fasta+='\n';
        }
        const auto alignment=aioi::parse_fasta(fasta,aa?"aa":"dna");
        for(const std::string model:aa?std::vector<std::string>{"LG","WAG+G4+I"}:std::vector<std::string>{"JC","GTR+G4+I"}) {
            aioi::SubstitutionParameters p;p.gamma_shape=.45;p.invariant_fraction=.2;
            p.frequencies={.1,.2,.3,.4};p.exchangeabilities={1.,2.,3.,4.,5.,6.};
            auto substitution=aioi::make_substitution(aioi::parse_model(model,type),type,p);
            aioi::SequenceLikelihood cached(alignment,substitution),uncached(alignment,substitution,false);
            const auto patterns=aioi::compress_patterns(alignment);
            auto verify=[&](const aioi::Tree& candidate) {
                const double expected=aioi::reference_sequence_log_likelihood(candidate,patterns,substitution);
                close(cached.evaluate(candidate),expected);close(uncached.evaluate(candidate),expected);
                return expected;
            };
            verify(aioi::parse_newick("a;",false));
            const double original=verify(tree);
            for(double length:{0.,1e-12,.4}) {
                auto changed=tree;changed.nodes[changed.nodes[changed.root].children[0]].length=length;
                verify(changed);close(verify(tree),original);
            }
            for(const auto& candidate:aioi::nni_neighbors(tree)) verify(candidate);
            for(const auto& candidate:aioi::root_candidates(tree)) close(verify(candidate),original);
            const auto edge=tree.nodes[tree.root].children[0];
            const auto profile=cached.edge_likelihood(tree,edge);
            for(double length:{0.,1e-12,.2,1.}) {
                auto changed=tree;changed.nodes[edge].length=length;
                close(profile.evaluate(length),verify(changed));
            }
            if(ambiguity!=3) {
                constexpr double x=.3,h=1e-4;const auto derivatives=profile.derivatives(x);
                close(derivatives[0],profile.evaluate(x));
                const double finite=(profile.evaluate(x+h)-profile.evaluate(x-h))/(2*h);
                ++checks;if(std::abs(derivatives[1]-finite)>1e-4) throw std::runtime_error("Compact tip edge derivative differs");
            }
            cached.release_workspace();close(verify(tree),original);
            p.gamma_shape=.7;p.invariant_fraction=.3;
            substitution=aioi::make_substitution(aioi::parse_model(model,type),type,p);
            cached.set_substitution(substitution);uncached.set_substitution(substitution);verify(tree);
        }
    }
    std::cout<<checks<<" compact and mixed-tip pruning/edge/update checks passed\n";
} catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
