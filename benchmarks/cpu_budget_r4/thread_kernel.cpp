// Fixed-tree, warmed model trials for the R4 threading study.
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/likelihood.hpp"
#if __has_include("aioi/detail/study_threads.hpp")
#include "aioi/detail/study_threads.hpp"
#endif
#include <chrono>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <stdexcept>

int main(int argc,char** argv) {
    try {
        if(argc!=5) throw std::invalid_argument("Expected alignment.fa gene.nwk dna|aa workers");
        const std::string datatype=argv[3];
        const unsigned threads=static_cast<unsigned>(std::stoul(argv[4]));
        if(threads!=1 && threads!=2 && threads!=4 && threads!=8)
            throw std::invalid_argument("Choose 1, 2, 4, or 8 workers");
#if __has_include("aioi/detail/study_threads.hpp")
        aioi::detail::study_threads=threads;
#else
        if(threads!=1) throw std::invalid_argument("Stock supports one worker");
#endif
        const auto alignment=aioi::parse_fasta(aioi::read_text(argv[1]),datatype);
        const auto tree=aioi::parse_newick(aioi::read_text(argv[2]),false);
        const auto model=aioi::parse_model(datatype=="dna"?"GTR+R4":"LG+R4",alignment.datatype);
        aioi::SubstitutionParameters parameters;
        if(datatype=="dna") {
            parameters.frequencies={.21,.27,.23,.29};
            parameters.exchangeabilities={.7,1.4,.6,.8,1.2,1.};
        }
        parameters.free_rate_rates={.1,.5,1.,3.};
        parameters.free_rate_weights={1.,1.,1.,1.};
        auto substitution=aioi::make_substitution(model,alignment.datatype,parameters);
        aioi::SequenceLikelihood engine(alignment,substitution,true,true);
        engine.evaluate(tree); // Allocate workspaces and establish site equivalences.
        std::vector<double> scores;
        const auto begin=std::chrono::steady_clock::now();
        const double cpu_start=aioi::detail::process_cpu_seconds();
        for(unsigned i=1;i<=6;++i) {
            parameters.free_rate_rates[1]=.5+.01*i;
            substitution=aioi::make_substitution(model,alignment.datatype,parameters);
            engine.set_substitution(substitution);
            scores.push_back(engine.evaluate(tree));
        }
        const double cpu=aioi::detail::process_cpu_seconds()-cpu_start;
        const double wall=std::chrono::duration<double>(std::chrono::steady_clock::now()-begin).count();
        engine.release_workspace();
        aioi::SequenceLikelihood fresh(alignment,substitution,false);
        const double independent=fresh.evaluate(tree);
        const double difference=scores.back()-independent;
        for(double score:scores) {
            if(!std::isfinite(score)) throw std::runtime_error("Non-finite native score");
        }
        if(!std::isfinite(difference)) throw std::runtime_error("Non-finite verification difference");
        const bool verified=std::abs(difference)<=1e-7;
        std::cout<<std::setprecision(17)<<"{\"cpu_seconds\":"<<cpu<<",\"wall_seconds\":"<<wall
                 <<",\"verified\":"<<(verified?"true":"false")<<",\"independent_score\":"<<independent
                 <<",\"last_verification_difference\":"<<difference<<",\"scores\":[";
        for(std::size_t i=0;i<scores.size();++i) std::cout<<(i?",":"")<<scores[i];
        std::cout<<"]}\n";
        if(!verified) {
            std::cerr<<"Final model trial failed independent score verification\n";
            return 4;
        }
    } catch(const std::exception& error) {
        std::cerr<<error.what()<<'\n';return 1;
    }
}
