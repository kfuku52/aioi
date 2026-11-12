// Development-only output for an independent short-transition oracle.
#include "aioi/likelihood.hpp"
#include <cmath>
#include <iomanip>
#include <iostream>

namespace {
void array(const std::vector<double>& values) {
    std::cout << '[';
    for (std::size_t i=0;i<values.size();++i) {
        if (i) std::cout << ',';
        std::cout << values[i];
    }
    std::cout << ']';
}
void scalar(double value) {
    if (std::isfinite(value)) std::cout << value;
    else std::cout << "null";
}
}

int main() {
    using namespace aioi;
    std::cout << std::setprecision(17);
    for (const auto* name:{"JC","HKY","GTR","LG+G4+I","WAG"}) {
        const bool aa=std::string(name).starts_with("LG")||std::string(name)=="WAG";
        const auto type=aa?Datatype::aa:Datatype::dna;
        SubstitutionParameters params;
        if(!aa&&std::string(name)!="JC") params.frequencies={.17,.23,.29,.31};
        if(std::string(name)=="GTR") params.exchangeabilities={1e-250,1,.25,1,.15,.5};
        const auto sub=make_substitution(parse_model(name,type),type,params);
        const auto alignment=parse_fasta(aa?">a\nA\n>b\nR\n":">a\nA\n>b\nC\n",aa?"aa":"dna");
        SequenceLikelihood sequence(alignment,sub);
        const auto patterns=compress_patterns(alignment);
        for(const double t:{0.,1e-200,1e-20,1e-12,1e-9,1e-8,.01}) {
            auto tree=parse_newick("(a:0,b:0);",false);
            const auto children=tree.nodes[tree.root].children;
            for(auto id:children) tree.nodes[id].length=t;
            const auto p=sub.transition(t);
            const auto ll=sequence.evaluate(tree);
            const auto edge=sequence.edge_likelihood(tree,children[0]);
            std::cout << "{\"model\":" << json_string(name) << ",\"t\":" << t << ",\"n\":" << sub.states << ",\"q\":";
            array(sub.q);
            std::cout << ",\"p\":";array(p);
            std::cout << ",\"rates\":";array(sub.rates);
            std::cout << ",\"weights\":";array(sub.weights);
            std::cout << ",\"freq_A\":" << sub.frequencies[0] << ",\"beagle\":";scalar(ll);
            std::cout << ",\"reference\":";scalar(reference_sequence_log_likelihood(tree,patterns,sub));
            std::cout << ",\"edge\":";scalar(edge.evaluate(t));
            std::cout << ",\"derivative_objective\":";scalar(edge.derivatives(t)[0]);
            std::cout << "}\n";
        }
    }
}
