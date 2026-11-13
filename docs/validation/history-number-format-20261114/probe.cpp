#include "aioi/history.hpp"
#include "aioi/reconciliation.hpp"
#include "aioi/error.hpp"
#include "aioi/json.hpp"
#include <iostream>
#include <limits>
#include <locale>
#include <string>

struct DecimalComma : std::numpunct<char> {
    char do_decimal_point() const override {return ',';}
    char do_thousands_sep() const override {return '.';}
    std::string do_grouping() const override {return "\3";}
};

int main(int argc,char** argv) {
    if (argc != 2) return 1;
    const bool localized = std::string(argv[1]) == "localized";
    const std::locale comma(std::locale::classic(),new DecimalComma);
    std::string species_text,gene_text,model,origin;
    aioi::DtlParameters rates;
    double rho,eta;
    bool condition;
    std::size_t cases=0;
    while(std::cin >> species_text >> gene_text >> model >> origin >> condition
                   >> rho >> rates.duplication >> rates.transfer >> rates.loss >> eta) {
        const auto species=aioi::parse_newick(species_text,true);
        const auto genes=aioi::parse_newick(gene_text,false);
        const auto labels=species.leaf_labels();
        aioi::QualityResult quality;
        for(const auto& label:labels) quality.species[label].detection=rho;
        std::map<std::string,std::string> mapping;
        for(const auto& label:genes.leaf_labels())
            mapping[label]=labels.at(std::stoul(label.substr(1))%labels.size());
        auto history=aioi::traceback_history(species,quality,mapping,rates,origin,condition,genes,eta);
        if(localized) std::locale::global(comma);
        std::cout << aioi::history_document_json(species,genes,history,rates,origin,condition,eta,model) << '\n';
        if(cases++==0) {
            history.log_weight=std::numeric_limits<double>::infinity();
            try {
                aioi::history_document_json(species,genes,history,rates,origin,condition,eta,model);
                return 1;
            } catch(const aioi::Error& error) {
                std::cerr << static_cast<int>(error.code()) << ' ' << error.what() << '\n';
            }
        }
        std::locale::global(std::locale::classic());
    }
}
