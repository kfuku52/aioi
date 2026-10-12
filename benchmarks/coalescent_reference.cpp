#include "aioi/research/coalescent.hpp"
#include "aioi/input.hpp"
#include "aioi/error.hpp"
#include <fstream>
#include <cmath>
#include <iomanip>
#include <iostream>
int main(int argc,char** argv) {try {
    if(argc!=4) return 3;
    const auto population=aioi::research::read_population_tsv(aioi::read_text(argv[1]));
    std::ifstream input(argv[2]);if(!input) aioi::invalid("missing candidate TSV");
    std::cout<<std::setprecision(17);std::string line;
    while(std::getline(input,line)) {
        auto tab=line.find('\t');if(tab==std::string::npos) aioi::invalid("invalid candidate TSV");
        auto g=aioi::parse_newick(line.substr(tab+1),false);auto score=aioi::research::coalescent_probability(population,g);
        std::cout<<"{\"id\":"<<aioi::json_string(line.substr(0,tab))<<",\"probability\":"<<(score.feasible?std::exp(score.log_probability):0)
                 <<",\"founder_probability\":"<<std::exp(score.log_founder_condition)<<"}\n";
    }return 0;
}catch(const aioi::Error& e){std::cerr<<e.what()<<'\n';return static_cast<int>(e.code());}
catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
