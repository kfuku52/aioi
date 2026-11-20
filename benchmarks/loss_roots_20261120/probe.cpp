// Research executable linked to the measured native library. Uses its fixed-root sampler.
#include "../../src/reconciliation/event_decision.cpp"
#include <fstream>
#include <iostream>

namespace aioi {
namespace {
Labels tips_below(const Tree& tree, NodeId node) {
    if (tree.nodes[node].leaf()) return {tree.nodes[node].label};
    Labels result;
    for (auto child : tree.nodes[node].children) result=unite(result,tips_below(tree,child));
    return result;
}

Labels root_split(const Tree& tree) {
    const auto& c=tree.nodes.at(tree.root).children;
    return std::min(tips_below(tree,c.at(0)),tips_below(tree,c.at(1)));
}

#include "support.inc"

Json calculate(const Json& req) {
    const auto& st=req.at("state");
    const auto species=parse_newick(st.at("species_tree").string(),true);
    auto gene=parse_newick(st.at("gene_tree").string(),false);
    QualityResult quality;
    std::map<std::string,std::string> mapping;
    for (const auto& [name,x]:st.at("mapping").object()) mapping[name]=x.string();
    for (const auto& [name,x]:st.at("detection").object()) quality.species[name].detection=x.number();
    DtlParameters rates{st.at("duplication").number(),st.at("transfer").number(),st.at("loss").number()};
    const double eta=st.at("eta").number();
    auto prior=st.at("origin").string();
    const bool cond=st.at("ascertainment").boolean();
    const auto mode=req.at("mode").string();
    if(mode=="oracle") {
        auto side=root_split(parse_newick(req.at("true_tree").string(),false));
        unsigned found=0;
        for (const auto& tree:root_candidates(gene)) if(root_split(tree)==side) {gene=tree; ++found;}
        if(found!=1)throw std::runtime_error("oracle root edge missing or duplicated");
    }
    UndatedDtl backend(species,quality,mapping,rates,prior,cond);
    const double ll=backend.evaluate(gene,eta).log_likelihood;
    if(!std::isfinite(ll))return Json::Object{{"status",std::string("zero_likelihood")}};
    if(mode=="fixed" || mode=="oracle") {
        auto report=observable_loss_support(species,quality,mapping,rates,prior,cond,gene,eta,256,0);
        return Json::Object{{"status",std::string("ok")},{"fixed",report},{"ll",ll},
                            {"gene_tree",canonical_newick(gene)}};
    }
    return extras(req,species,gene,quality,mapping,rates,prior,cond,eta,backend,ll);
}
}
}

int main(int argc,char** argv) {
    try {
        if(argc!=2)throw std::runtime_error("expected request JSON path");
        std::ifstream in(argv[1]); if(!in)throw std::runtime_error("cannot read request");
        std::string data((std::istreambuf_iterator<char>(in)),{});
        std::cout<<aioi::calculate(aioi::parse_json(data)).dump()<<"\n";
    } catch(const std::exception& e){ std::cerr<<e.what()<<"\n";return 1; }
}
