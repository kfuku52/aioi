#include "aioi/likelihood.hpp"
#include "aioi/sha256.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdlib>
#include <iostream>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
std::string subtree(unsigned first, unsigned last, bool ladder) {
    if(last-first==1) return "t"+std::to_string(first)+":0.17";
    // Join ladders with a balanced backbone to stay within the parser limit.
    const auto middle=ladder&&last-first<=250?last-1:(first+last)/2;
    return "("+subtree(first,middle,ladder)+","+subtree(middle,last,ladder)+"):0.13";
}

void append(std::string& bytes, const double* values, std::size_t count) {
    if(count) bytes.append(reinterpret_cast<const char*>(values),count*sizeof(double));
}

void record(aioi::SequenceLikelihood& likelihood, const aioi::Tree& tree, std::string& bytes) {
    const double root=likelihood.evaluate(tree);
    if(!std::isfinite(root)) throw std::runtime_error("Nonfinite root score");
    append(bytes,&root,1);
    const auto order=aioi::postorder(tree);
    const auto& children=tree.nodes[tree.root].children;
    for(auto edge:{order.front(),children[0],children[1]}) {
        const auto profile=likelihood.edge_likelihood(tree,edge);
        for(const auto* field:{&profile.inside,&profile.outside,&profile.log_scales,&profile.coefficients,
                               &profile.mixture_centers,&profile.category_scales}) append(bytes,field->data(),field->size());
        const double branch=profile.evaluate(tree.nodes[edge].length.value());
        if(!std::isfinite(branch)||std::abs(root-branch)>1e-6)
            throw std::runtime_error("Root and branch likelihood disagree");
        append(bytes,&branch,1);
        for(double length:{0.0,1e-12,0.17,8.0}) {
            const auto score=profile.evaluate(length);
            const auto derivatives=profile.derivatives(length);
            append(bytes,&score,1);
            append(bytes,derivatives.data(),derivatives.size());
        }
    }
}
}

int main(int argc, char** argv) {try {
    if(argc!=6) throw std::runtime_error("Usage: tip-layout TIPS SITES MODEL SHAPE SEED");
    const auto tips=static_cast<unsigned>(std::stoul(argv[1]));
    const auto sites=static_cast<unsigned>(std::stoul(argv[2]));
    const std::string model=argv[3],shape=argv[4];
    if(tips<4||sites==0||(shape!="balanced"&&shape!="ladder"))
        throw std::runtime_error("Invalid tip-layout fixture");
    const bool aa=model.starts_with("LG")||model.starts_with("WAG");
    const std::string states=aa?"ARNDCQEGHILKMFPSTWYV":"ACGT", ambiguous=aa?"BZX?-":"RYSWKMBDHVN?-";
    std::mt19937_64 rng(std::stoull(argv[5]));
    std::string fasta;
    for(unsigned tip=0;tip<tips;++tip) {
        fasta+=">t"+std::to_string(tip)+"\n";
        for(unsigned site=0;site<sites;++site) {
            const auto& alphabet=tip%2==1&&site%13==1?ambiguous:states;
            fasta+=site%31==0?states[0]:alphabet[rng()%alphabet.size()];
        }
        fasta+='\n';
    }
    const auto alignment=aioi::parse_fasta(fasta,aa?"aa":"dna");
    const auto datatype=aa?aioi::Datatype::aa:aioi::Datatype::dna;
    aioi::SubstitutionParameters parameters;
    parameters.gamma_shape=.45;
    parameters.invariant_fraction=.2;
    const auto substitution=aioi::make_substitution(aioi::parse_model(model,datatype),datatype,parameters);
    const auto tree=aioi::parse_newick(subtree(0,tips,shape=="ladder")+";",false);
    aioi::SequenceLikelihood likelihood(alignment,substitution,true,true);
    std::string bytes;
    record(likelihood,tree,bytes);
    std::cout<<likelihood.pattern_count()<<' '<<substitution.states<<' '<<substitution.rates.size()
             <<' '<<likelihood.backend()<<' '<<aioi::sha256(bytes)<<'\n';
    return 0;
} catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 1;}}
