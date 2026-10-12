#include "aioi/local_msc.hpp"
#include "aioi/error.hpp"
#include <cmath>
#include <algorithm>
#include <iostream>
using namespace aioi;
int main(int argc,char** argv) {try {
    if(argc!=7) return 3;
    LocalMscOptions options;options.prior_mean=parse_number(argv[4],"prior mean");
    const auto windows=parse_number(argv[5],"windows"),budget=parse_number(argv[6],"budget");
    if(windows<1||windows>64||std::floor(windows)!=windows||budget<3||budget>100000||std::floor(budget)!=budget) invalid("invalid diagnostic controls");
    options.max_windows=static_cast<std::size_t>(windows);options.evaluation_budget=static_cast<std::size_t>(budget);
    const auto species=parse_newick(read_text(argv[1]),true);const auto mapping=parse_mapping(read_text(argv[3]));
    LocalMscGuide guide(species,mapping,parse_fasta(read_text(argv[2]),"dna"),options);
    // Relabel an induced observed-species topology for a reproducible diagnostic
    // projection; the infer/evaluate CLI supplies the actual returned gene tree.
    auto gene=species;for(auto& n:gene.nodes) if(n.leaf()) {auto it=std::find_if(mapping.begin(),mapping.end(),[&](const auto& p){return p.second==n.label;});if(it==mapping.end()) unsupported("standalone diagnostic requires each species sampled");n.label=it->first;}
    std::cout<<guide.diagnostics(gene,"standalone-diagnostic")<<'\n';return 0;
}catch(const Error& e){std::cerr<<e.what()<<'\n';return static_cast<int>(e.code());}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
