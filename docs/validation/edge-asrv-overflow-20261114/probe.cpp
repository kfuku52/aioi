#include "aioi/likelihood.hpp"
#include <iomanip>
#include <iostream>
#include <map>
#include <limits>
int main() {
    const auto alignment=aioi::parse_fasta(">a\nAACCGGTT\n>b\nCACCAGTT\n","dna");
    const auto tree=aioi::parse_newick("(a:.5,b:.3);",false);
    const auto model=aioi::parse_model("JC+R2",aioi::Datatype::dna);
    aioi::SubstitutionParameters params;
    params.free_rate_rates={1e-308,1.1};
    params.free_rate_weights={.1,1};
    const auto s=aioi::make_substitution(model,aioi::Datatype::dna,params);
    aioi::SequenceLikelihood backend(alignment,s);
    const auto id=tree.nodes[tree.root].children[0];
    const auto edge=backend.edge_likelihood(tree,id);
    std::cout<<std::setprecision(17);
    for(double length:{1.2e308,1.4e308,1.5e308}) {
        auto trial=tree;
        trial.nodes[id].length=length;
        std::cout<<length<<' '<<edge.evaluate(length)<<' '<<edge.derivatives(length)[0]<<' '<<backend.evaluate(trial)<<'\n';
    }
}
