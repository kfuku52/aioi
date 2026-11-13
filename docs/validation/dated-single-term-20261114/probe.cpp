#include "aioi/dated.hpp"
#include "aioi/likelihood.hpp"
#include "aioi/sha256.hpp"
#include <algorithm>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>

std::string checksum(const std::vector<double>& values) {
    return aioi::sha256({reinterpret_cast<const char*>(values.data()), values.size()*sizeof(double)});
}
int main() {
    std::cout << std::setprecision(17);
    for (std::string line; std::getline(std::cin, line);) {
        std::istringstream row(line);
        std::string species_newick,gene_newick,origin;
        double stem,eta,step;
        aioi::DtlParameters rates;
        bool condition;
        row >> species_newick >> gene_newick >> origin >> condition >> stem >> eta >> step
            >> rates.duplication >> rates.transfer >> rates.loss;
        if (!row) return 1;
        const auto species=aioi::parse_newick(species_newick,true);
        const auto gene=aioi::parse_newick(gene_newick,false);
        aioi::QualityResult quality;
        const auto species_labels=species.leaf_labels();
        for(std::size_t j=0;j<species_labels.size();++j)
            quality.species[species_labels[j]].detection=.55+(j%7)*.05;
        std::map<std::string,std::string> mapping;
        for (const auto& label : gene.leaf_labels())
            mapping[label]=species_labels.at(std::stoul(label.substr(1))%species_labels.size());
        aioi::TimeMetadata time;
        time.ages.resize(species.nodes.size());
        for(auto id:aioi::postorder(species))
            for(auto child:species.nodes[id].children)
                time.ages[id]=std::max(time.ages[id],time.ages[child]+*species.nodes[child].length);
        time.scale=time.ages[species.root];
        time.stem=stem;
        const aioi::DatedDtl model(species,time,quality,mapping,rates,origin,condition,step);
        const auto score=model.evaluate(gene,eta);
        std::cout << score.log_unconditional << ' ' << score.log_ascertainment_correction
                  << ' ' << score.log_likelihood << ' ' << score.bilinear_operations << ' '
                  << model.ascertainment_probability() << ' ' << checksum(model.extinction())
                  << ' ' << checksum(model.biological_extinction()) << ' '
                  << aioi::sha256(model.numerical_diagnostics()) << '\n';
    }
}
