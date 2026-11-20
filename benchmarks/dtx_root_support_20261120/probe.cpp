// Standalone benchmark using the production D/T2/X conditional history sampler.
#include "../../src/reconciliation/event_decision.cpp"
#include <fstream>
#include <iostream>

namespace aioi {
namespace {

Labels tip_labels(const Tree& tree, NodeId id) {
    if (tree.nodes[id].leaf()) return {tree.nodes[id].label};
    const auto& children = tree.nodes[id].children;
    return unite(tip_labels(tree,children[0]),tip_labels(tree,children[1]));
}

Json run(const Json& input) {
    const Tree species = parse_newick(input.at("species_tree").string(),true);
    const Tree gene = parse_newick(input.at("gene_tree").string(),false);
    const DtlParameters rates{input.at("duplication").number(),input.at("transfer").number(),input.at("loss").number()};
    const double eta = input.at("eta").number();
    const std::string origin = input.at("origin").string();
    const bool conditioned = input.at("ascertainment").boolean();
    QualityResult quality;
    std::map<std::string,std::string> mapping;
    for (const auto& [name,value]:input.at("mapping").object()) mapping[name]=value.string();
    for (const auto& [name,value]:input.at("detection").object()) quality.species[name].detection=value.number();
    const UndatedDtl backend(species,quality,mapping,rates,origin,conditioned);
    const Primitive primitive(species,quality,mapping,rates,origin,backend);
    const double ll=backend.evaluate(gene,eta).log_likelihood;
    if (!std::isfinite(ll) || std::abs(ll-input.at("log_reconciliation").number())>1e-7)
        throw std::runtime_error("Fitted likelihood replay failed");

    const auto roots=root_candidates(gene);
    std::vector<double> weights;
    for (const auto& tree:roots) weights.push_back(backend.evaluate(tree,eta).log_likelihood);
    const double peak=*std::max_element(weights.begin(),weights.end());
    for (auto& w:weights) w=std::exp(w-peak);
    const double total=std::accumulate(weights.begin(),weights.end(),0.);
    for (auto& w:weights) w/=total;

    Json::Object output;
    for (bool primary:{true,false}) {
        const unsigned draws=primary?256:1024;
        const unsigned seed=primary?0:17;
        std::mt19937_64 allocator(std::uint64_t{2026112005}^seed);
        const double offset=std::generate_canonical<double,53>(allocator);
        std::vector<unsigned> allocation;
        unsigned allocated=0;
        double cumulative=0;
        Json::Array edges;
        for (std::size_t i=0;i<weights.size();++i) {
            const unsigned before=allocated;
            cumulative+=weights[i];
            while (allocated<draws && (allocated+offset)/draws<cumulative) ++allocated;
            allocation.push_back(allocated-before);
            if (primary) {
                const auto& c=roots[i].nodes[roots[i].root].children;
                const auto side=std::min(tip_labels(roots[i],c.at(0)),tip_labels(roots[i],c.at(1)));
                edges.emplace_back(Json::Object{{"side",labels(side)},{"weight",weights[i]},{"draws",double(allocation.back())}});
            }
        }
        if (allocated!=draws) throw std::runtime_error("Incomplete systematic allocation");
        if (primary) output["edges"]=std::move(edges);
        for (bool mixed:{false,true}) {
            std::mt19937_64 random(seed);
            std::map<std::string,unsigned> hits;
            Json example;
            for (std::size_t i=0;i<(mixed?roots.size():1);++i) {
                const unsigned count=mixed?allocation[i]:draws;
                if (!count) continue;
                const auto& tree=mixed?roots[i]:gene;
                Sampler sampler(tree,backend,primitive,eta,random);
                for (unsigned j=0;j<count;++j) {
                    std::set<std::string> events;
                    if (primary && example.null()) {
                        History h;
                        sampler.draw(events,&h);
                        if (!conditioned) {h.log_correction=0; h.log_weight=h.log_unconditional;}
                        if (features(species,tree,h)!=events) throw std::runtime_error("Inconsistent sampled features");
                        Json::Array ids;
                        for (const auto& event:events) ids.push_back(parse_json(event));
                        example=Json::Object{{"events",std::move(ids)},{"document",parse_json(
                            history_document_json(species,tree,h,rates,origin,conditioned,eta,"DTLX"))}};
                    } else sampler.draw(events);
                    for (const auto& event:events) ++hits[event];
                }
            }
            Json::Array support;
            for (const auto& [event,count]:hits) support.emplace_back(Json::Array{parse_json(event),double(count)});
            output[std::string(mixed?"mixed":"fixed")+std::to_string(draws)]=std::move(support);
            if (primary) output[mixed?"mixed_check":"fixed_check"]=std::move(example);
        }
    }
    return output;
}
}
}

int main(int argc,char** argv) {
    try {
        if (argc!=2) throw std::runtime_error("Expected a saved fitted state");
        std::ifstream file(argv[1]);
        if (!file) throw std::runtime_error("Could not read state");
        std::string bytes((std::istreambuf_iterator<char>(file)),{});
        std::cout<<aioi::run(aioi::parse_json(bytes)).dump()<<'\n';
    } catch(const std::exception& e) { std::cerr<<e.what()<<'\n';return 1; }
}
