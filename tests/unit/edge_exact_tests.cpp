#include "aioi/likelihood.hpp"
#include "aioi/detail/branch_trials.hpp"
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
void check_branch_trials(const aioi::Tree& tree,bool protein) {
    const auto datatype=protein?aioi::Datatype::aa:aioi::Datatype::dna;
    const std::string alphabet=protein?"ARNDCQEGHILKMFPSTWYV":"ACGT";
    std::string fasta;
    for(unsigned t=0;t<8;++t) {
        fasta+='>';fasta+=static_cast<char>('a'+t);fasta+='\n';
        for(unsigned i=0;i<512;++i) {
            const auto state=t<5?(i>>(2*t))%4:(i*11+t)%alphabet.size();
            fasta+=t==6 && i%17==0?'-':alphabet[state];
        }
        fasta+='\n';
    }
    const auto model=aioi::parse_model(protein?"LG+R4":"GTR+R4",datatype);
    const auto alignment=aioi::parse_fasta(fasta,protein?"aa":"dna");
    aioi::SequenceLikelihood sequence(alignment,aioi::make_substitution(model,datatype),true);
    std::vector<double> scratch;
    auto compare=[&](const aioi::EdgeLikelihood& edge) {
        const aioi::detail::BranchTrials trials(edge,&scratch);
        for(double length:{0.,1e-12,.003,.25,10.}) {
            exact(trials.evaluate(length),edge.evaluate(length));
            const auto d=trials.derivatives(length),reference=edge.derivatives(length);
            for(unsigned j=0;j<3;++j) exact(d[j],reference[j]);
        }
    };
    for(auto id:tree.nodes[tree.root].children) {
        auto edge=sequence.edge_likelihood(tree,id);
        edge.lg_branch_category_packets=protein;
        if(edge.pattern_weights.size()!=512) throw std::runtime_error("Unexpected branch pattern count");
        compare(edge);
        // An identity endpoint uses the ordinary side rows, including on
        // the last site. A tiny mixture needs the original log-space sum.
        auto tiny=edge;
        const auto width=4*edge.substitution.states;
        std::fill_n(tiny.inside.end()-static_cast<std::ptrdiff_t>(width),width,1.);
        for(double mass:{1.e-240,0.}) {
            std::fill_n(tiny.outside.end()-static_cast<std::ptrdiff_t>(width),width,mass);
            const aioi::detail::BranchTrials endpoint(tiny,&scratch);
            const auto expected=tiny.evaluate(0.);
            if(mass!=0. ? !std::isfinite(expected) : expected!=-std::numeric_limits<double>::infinity())
                throw std::runtime_error("Missing identity endpoint fallback");
            exact(endpoint.evaluate(0.),expected);
        }
        // Force a late positive-product retry after many regular packets.
        std::fill_n(edge.coefficients.end()-static_cast<std::ptrdiff_t>(edge.substitution.states),
                    edge.substitution.states,0.);
        compare(edge);
        std::fill_n(edge.category_scales.end()-4,4,0.);
        compare(edge);
        edge.substitution.rates.front()=0;
        edge.prepare_mixture();
        compare(edge);
        edge.mixture_centers.clear();
        edge.category_scales.clear();
        compare(edge);
    }
    std::cout<<(protein?"LG":"GTR")<<" branch scratch doubles "<<scratch.size()<<'\n';
}
void run() {
    const auto tree=aioi::parse_newick("(((a:0,b:0.2):0.1,(c:0.3,d:0.4):0.05):0.07,((e:0.1,f:0.2):0.3,(g:0.4,h:0.1):0.2):0.1);",false);
    check_branch_trials(tree,false);
    check_branch_trials(tree,true);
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
