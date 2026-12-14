// Time the same fixed-tree sequence parameter fit used during inference.
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/parameters.hpp"
#include "aioi/sha256.hpp"
#include <charconv>
#include <chrono>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string_view>

namespace {
void print_array(const std::vector<double>& values) {
    std::cout << '[';
    for (std::size_t i = 0; i < values.size(); ++i)
        std::cout << (i ? "," : "") << values[i];
    std::cout << ']';
}
}

int main(int argc, char** argv) {
    try {
        if (argc < 5 || argc > 7 || (argc == 7 && std::string_view(argv[6]) != "classes"))
            throw std::invalid_argument("Expected alignment.fa gene.nwk dna|aa positive_evaluation_limit [workers [classes]]");
        const std::string datatype = argv[3];
        if (datatype != "dna" && datatype != "aa") throw std::invalid_argument("Choose dna or aa");
        const std::string_view limit = argv[4];
        std::size_t budget = 0;
        const auto parsed = std::from_chars(limit.data(), limit.data() + limit.size(), budget);
        if (parsed.ec != std::errc{} || parsed.ptr != limit.data() + limit.size() || !budget)
            throw std::invalid_argument("Expected a positive evaluation limit");

        aioi::ValidationReport report;
        std::string alignment_hash;
        {
            const auto fasta = aioi::read_text(argv[1]);
            alignment_hash = aioi::sha256(fasta);
            report.alignment = aioi::parse_fasta(fasta, datatype);
        }
        const auto newick = aioi::read_text(argv[2]);
        const auto tree = aioi::parse_newick(newick, false);
        report.model = aioi::parse_model(datatype == "dna" ? "GTR+R4" : "LG+R4", report.alignment.datatype);
        report.reconciliation = "none";
        aioi::SubstitutionParameters parameters;
        auto substitution = aioi::make_substitution(report.model, report.alignment.datatype, parameters);
        aioi::SequenceLikelihood engine(report.alignment, substitution, true, true);
        if (argc >= 6) {
            unsigned workers = 0;
            const std::string_view input = argv[5];
            const auto converted = std::from_chars(input.data(), input.data() + input.size(), workers);
            if (converted.ec != std::errc{} || converted.ptr != input.data() + input.size() || workers == 0)
                throw std::invalid_argument("Expected a positive worker count");
            engine.set_model_fit_workers(workers);
        }
        if (argc == 7) engine.enable_model_fit_pattern_classes();
        aioi::SearchModel search{engine};
        aioi::DtlParameters rates;
        std::unique_ptr<aioi::ReconciliationBackend> no_reconciliation;
        aioi::ParameterEstimator estimator(report, {}, "uniform", true, false, parameters, rates,
                                          no_reconciliation, search);
        auto score = aioi::score_tree(tree, engine, nullptr, 0);
        const double start = score.sequence;
        std::size_t evaluations = 0;
        const auto cpu_begin = aioi::detail::process_cpu_seconds();
        const auto wall_begin = std::chrono::steady_clock::now();
        const bool complete = estimator.fit_sequence(tree, score, evaluations, budget, true);
        const double wall = std::chrono::duration<double>(std::chrono::steady_clock::now() - wall_begin).count();
        const double cpu = aioi::detail::process_cpu_seconds() - cpu_begin;

        engine.release_workspace();
        substitution = aioi::make_substitution(report.model, report.alignment.datatype, parameters);
        aioi::SequenceLikelihood verifier(report.alignment, substitution, false);
        const double independent = verifier.evaluate(tree);
        if (!std::isfinite(start) || !std::isfinite(score.sequence) || !std::isfinite(independent) ||
            score.sequence < start || std::abs(score.sequence - independent) > 1e-7)
            throw std::runtime_error("Fixed-tree optimizer score failed verification");
        if (evaluations > budget || (!complete && evaluations != budget))
            throw std::runtime_error("Fixed-tree optimizer failed evaluation accounting");

        std::cout << std::setprecision(17) << "{\"alignment_sha256\":\"" << alignment_hash
                  << "\",\"tree_sha256\":\"" << aioi::sha256(newick) << "\",\"model\":\"" << report.model.text
                  << "\",\"evaluation_limit\":" << budget << ",\"evaluations\":" << evaluations
                  << ",\"complete\":" << (complete ? "true" : "false") << ",\"cpu_seconds\":" << cpu
                  << ",\"model_fit_workers_used\":" << engine.model_fit_workers_used()
                  << ",\"model_fit_pattern_classes_used\":" << (engine.model_fit_pattern_classes_used() ? "true" : "false")
                  << ",\"wall_seconds\":" << wall << ",\"start_score\":" << start
                  << ",\"score\":" << score.sequence << ",\"independent_score\":" << independent
                  << ",\"frequencies\":";
        print_array(substitution.frequencies);
        std::cout << ",\"exchangeabilities\":";
        if (datatype == "dna") print_array(parameters.exchangeabilities);
        else print_array(substitution.empirical_exchangeabilities);
        std::cout << ",\"Q\":";
        print_array(substitution.q);
        std::cout << ",\"rates\":";
        print_array(substitution.rates);
        std::cout << ",\"weights\":";
        print_array(substitution.weights);
        std::cout << "}\n";
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
