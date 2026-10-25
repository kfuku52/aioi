#include "aioi/likelihood.hpp"
#include "aioi/reconciliation.hpp"
#include <algorithm>
#include <bit>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <random>
#include <stdexcept>

namespace {
std::string tree_text(unsigned first,unsigned last,bool ladder) {
    if(last-first==1) return "s"+std::to_string(first)+":0.1";
    const auto middle=ladder?last-1:(first+last)/2;
    return "("+tree_text(first,middle,ladder)+","+tree_text(middle,last,ladder)+"):0.1";
}
aioi::Alignment alignment(unsigned tips,unsigned sites,bool aa,bool repeated) {
    std::mt19937_64 rng(2026102501);
    const std::string alphabet=aa?"ARNDCQEGHILKMFPSTWYVBZX":"ACGTRYSWKMBDHVN";
    std::string fasta;
    for(unsigned tip=0;tip<tips;++tip) {
        fasta+=">s"+std::to_string(tip)+"\n";
        std::string row;
        for(unsigned site=0;site<sites;++site) row+=alphabet[rng()%alphabet.size()];
        if(repeated) for(unsigned site=16;site<sites;++site) row[site]=row[site%16];
        fasta+=row+"\n";
    }
    return aioi::parse_fasta(fasta,aa?"aa":"dna");
}
}
int main(int argc,char** argv) {try {
    if(argc!=7&&argc!=8) throw std::runtime_error("usage: ram_probe MODE TIPS SITES MODEL balanced|ladder unique|repeat [ITERATIONS]");
    const auto iterations=argc==8?std::stoul(argv[7]):1;
    if(iterations==0) throw std::runtime_error("ITERATIONS must be positive");
    const std::string mode=argv[1],model=argv[4];
    const auto tips=static_cast<unsigned>(std::stoul(argv[2])),sites=static_cast<unsigned>(std::stoul(argv[3]));
    const bool ladder=std::string(argv[5])=="ladder",repeated=std::string(argv[6])=="repeat",aa=model.starts_with("LG");
    auto tree=aioi::parse_newick(tree_text(0,tips,ladder)+";",false);
    std::uint64_t checksum=1469598103934665603ULL;
    auto accumulate=[&](double value) {checksum^=std::bit_cast<std::uint64_t>(value);checksum*=1099511628211ULL;};
    std::size_t patterns=0,profiles=0,owned_bytes=0;
    if(mode=="compress") {
        const auto a=alignment(tips,sites,aa,repeated);
        for(std::size_t repeat=0;repeat<iterations;++repeat) {
            const auto p=aioi::compress_patterns(a);patterns=p.masks.size();
            for(std::size_t i=0;i<p.masks.size();++i) {accumulate(p.weights[i]);for(auto mask:p.masks[i]) {checksum^=mask;checksum*=1099511628211ULL;}}
        }
    } else if(mode=="context"||mode=="dense-context"||mode=="gradient") {
        aioi::QualityResult quality;std::map<std::string,std::string> mapping;
        for(unsigned i=0;i<tips;++i) {const auto label="s"+std::to_string(i);quality.species[label].detection=.9;mapping[label]=label;}
        for(std::size_t repeat=0;repeat<iterations;++repeat) {
            aioi::UndatedDtl dtl(tree,quality,mapping,{.1,model=="DL"?0:.1,.2},"uniform",true,mode!="dense-context",false);
            if(mode=="gradient") {
                const auto result=dtl.evaluate_gradient(tree,model=="DTLX"?.3:0,model.starts_with("DTLX"));
                accumulate(result.score.log_unconditional);accumulate(result.score.log_likelihood);
                for(double value:result.gradient) accumulate(value);
            } else {accumulate(dtl.ascertainment_probability());for(double value:dtl.extinction()) accumulate(value);}
            owned_bytes=std::max(owned_bytes,dtl.working_memory_bytes());
        }
    } else {
        const auto a=alignment(tips,sites,aa,repeated);
        const auto datatype=aa?aioi::Datatype::aa:aioi::Datatype::dna;
        aioi::SubstitutionParameters parameters;parameters.gamma_shape=.45;parameters.invariant_fraction=.2;
        const auto substitution=aioi::make_substitution(aioi::parse_model(model,datatype),datatype,parameters);
        aioi::SequenceLikelihood likelihood(a,substitution,true,true);
        patterns=likelihood.pattern_count();accumulate(likelihood.evaluate(tree));
        aioi::EdgeLikelihood profile;
        auto order=aioi::postorder(tree);
        for(unsigned sweep=0;sweep<2;++sweep) {
            if(sweep) std::reverse(order.begin(),order.end());
            for(auto edge:order) if(edge!=tree.root) {
                likelihood.prepare_edge_likelihood(tree,edge,profile);
                const auto length=tree.nodes[edge].length.value();
                accumulate(profile.evaluate(length));
                for(double value:profile.derivatives(length)) accumulate(value);
                ++profiles;
                if(mode=="branches") {
                    tree.nodes[edge].length=.08+.001*static_cast<double>(edge%23);
                    accumulate(likelihood.evaluate(tree));
                }
            }
        }
        accumulate(likelihood.evaluate(tree));
    }
    std::cout<<"{\"checksum\":\""<<checksum<<"\",\"patterns\":"<<patterns<<",\"profiles\":"<<profiles<<"}\n";
    if(owned_bytes) std::cerr<<"model_owned_working_bytes="<<owned_bytes<<'\n';
    return 0;
} catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 1;}}
