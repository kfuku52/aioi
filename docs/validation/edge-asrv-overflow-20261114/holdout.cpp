#include "aioi/likelihood.hpp"
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>

int main() {
    std::cout<<std::setprecision(17);
    for(const std::string base:{"JC","HKY","GTR","LG","WAG"}) {
        const bool aa=base=="LG"||base=="WAG";
        const auto datatype=aa?aioi::Datatype::aa:aioi::Datatype::dna;
        const auto alignment=aioi::parse_fasta(aa?
            ">a\nARNDQEGHKMFP\n>b\nVRNDCESHKIYP\n>c\nARGDAEGHLMFP\n>d\nARNDCEGHRMFA\n":
            ">a\nACGTAGGCATT\n>b\nTGGTATGCCTT\n>c\nACGCATGCATC\n",aa?"aa":"dna");
        const auto tree=aioi::parse_newick(aa?"((a:.22,b:.37):.19,(c:.24,d:.11):.09);":
                                               "((a:.14,b:.13):.17,c:.23);",false);
        for(unsigned mix=0;mix<3;++mix) {
            aioi::SubstitutionParameters p;
            p.frequencies={.19,.27,.32,.22};p.kappa=2.7;
            p.exchangeabilities={1.1,2.7,.8,1.3,3.2,.9};
            p.free_rate_rates=mix==1?std::vector<double>{0,7e-309,1.}:
                std::vector<double>{mix==0?1.7e-308:2.5e-308,1.};
            p.free_rate_weights=mix==1?std::vector<double>{.02,.10,1.}:
                std::vector<double>{mix==0?.08:.12,1.};
            p.invariant_fraction=.04;
            const auto model=aioi::parse_model(base+(mix==1?"+R3":mix==2?"+R2+I":"+R2"),datatype);
            const auto s=aioi::make_substitution(model,datatype,p);
            aioi::SequenceLikelihood backend(alignment,s);
            for(std::string_view label:{"a","c"}) {
                aioi::NodeId id=0; while(tree.nodes.at(id).label!=label) ++id;
                const auto edge=backend.edge_likelihood(tree,id);
                for(double length:{1.17e308,1.32e308,1.49e308}) {
                    if(!std::isfinite(length*s.rates.back())) return 3;
                    auto t=tree;
                    t.nodes[id].length=length;
                    const auto d=edge.derivatives(length);
                    std::cout<<base<<' '<<mix<<' '<<label<<' '<<length<<' '<<edge.evaluate(length)<<' '<<d[0]
                             <<' '<<backend.evaluate(t)<<' '<<d[1]*length;
                    for(const auto* values:{&s.frequencies,&s.q,&s.rates,&s.weights})
                        for(double value:*values) std::cout<<' '<<value;
                    std::cout<<'\n';
                }
            }
        }
    }
}
