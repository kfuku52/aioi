// Fixed-state diagnostic. Compile separately from the production library target.
#include "../../src/reconciliation/event_decision.cpp"
#include <bit>
#include <iostream>
#include <tuple>

namespace aioi {
namespace {
using Counts = std::map<std::string, unsigned>;
std::vector<Labels> clades(const Tree& tree) {
    std::vector<Labels> result(tree.nodes.size());
    for (auto i : postorder(tree)) {
        const auto& node = tree.nodes[i];
        if (node.leaf()) result[i] = {node.label};
        else for (auto c : node.children) result[i] = unite(result[i], result[c]);
    }
    return result;
}
Counts boundaries(const History& h, const std::vector<Labels>& genes, const std::vector<Labels>& species) {
    Counts counts;
    for (const auto& e : h.events) if (e.kind == HistoryKind::hidden_speciation || e.kind == HistoryKind::hidden_transfer) {
        ++counts[Json(Json::Array{labels(genes.at(e.gene)), labels(species.at(e.marginalized))}).dump()];
    }
    return counts;
}
Json repeated(const Counts& counts) {
    Json::Array out;
    for (const auto& [key,n] : counts) for (unsigned i=0; i<n; ++i) out.emplace_back(key);
    return out;
}
Json diagnose(const Json& r) {
    const auto& st=r.at("state");
    auto s=parse_newick(st.at("species_tree").string(),true), g=parse_newick(st.at("gene_tree").string(),false);
    QualityResult q;
    std::map<std::string,std::string> mapping;
    for (const auto& [k,v]: st.at("mapping").object()) mapping[k]=v.string();
    for (const auto& [k,v]: st.at("detection").object()) q.species[k].detection=v.number();
    DtlParameters p{st.at("duplication").number(),st.at("transfer").number(),st.at("loss").number()};
    const auto eta=st.at("eta").number();
    const auto origin=st.at("origin").string();
    const auto cond=st.at("ascertainment").boolean();
    const auto sp=clades(s);
    auto representative=[&](DtlParameters params) {
        auto h=traceback_history(s,q,mapping,params,origin,cond,g,eta);
        const auto replay=replay_history(s,q,mapping,params,origin,cond,g,eta,h);
        if (std::abs(replay.log_weight-h.log_weight)>1e-7) throw std::runtime_error("representative replay mismatch");
        auto hs=clades(h.latent_tree);
        Json::Array transfers;
        for (const auto& e:h.events) if(e.kind==HistoryKind::transfer)
            transfers.emplace_back(Json(Json::Array{labels(hs.at(e.genes[0])),labels(hs.at(e.genes[1])),labels(sp.at(e.species)),labels(sp.at(e.states[1]))}).dump());
        return Json(Json::Object{{"L",repeated(boundaries(h,hs,sp))},{"T2",transfers}});
    };
    Json::Object out{{"baseline",representative(p)}};
    UndatedDtl backend(s,q,mapping,p,origin,cond);
    auto ll=backend.evaluate(g,eta).log_likelihood;
    if (st.contains("log_reconciliation") && std::abs(ll-st.at("log_reconciliation").number())>1e-7)
        throw std::runtime_error("archived reconciliation likelihood mismatch");
    out["log_reconciliation"]=ll;
    if (r.contains("oracle")) {
        auto replace=p; replace.loss=r.at("oracle").number();
        out["oracle"]=representative(replace);
    }
    const auto draws=static_cast<unsigned>(r.at("draws").number());
    Json::Object support;
    if(draws && p.loss>0) {
        Primitive primitive(s,q,mapping,p,origin,backend);
        std::mt19937_64 rng(static_cast<uint64_t>(r.at("seed").number()));
        Sampler sampler(g,backend,primitive,eta,rng);
        const auto expr=sampler.F(g.root);
        std::vector<double> roots;
        for (NodeId i=0;i<sp.size();++i) roots.push_back(lp(primitive.q[i])+sampler.value(expr,i));
        std::map<std::string,std::vector<unsigned>> votes;
        for(unsigned i=0;i<draws;++i){
            History h;
            std::set<std::string> features;
            sampler.steps=0;
            sampler.materialized_genes.clear();
            sampler.materialized=&h;
            h.latent_tree.root=sampler.sample(expr,sampler.choose(roots),features);
            // Observe the complete visible path, including T1 cycles, before canonicalisation.
            for(const auto& [key,n]:boundaries(h,sampler.materialized_genes,sp)) {
                auto& v=votes[key]; if(v.size()<n)v.resize(n);
                for(unsigned j=0;j<n;++j) ++v[j];
            }
            sampler.materialized=nullptr;
        }
        for(const auto& [key,v]:votes) {Json::Array a;for(auto n:v)a.emplace_back(double(n));support[key]=a;}
    }
    out["votes"]=support;
    return out;
}

// Common sufficient statistics for importance weighting complete branching histories.
Json selection(const Json& r) {
    auto s=parse_newick(r.at("species").string(),true);
    auto g=parse_newick(r.at("gene").string(),false);
    std::map<std::string,std::string> mapping;
    for(const auto& [k,v]:r.at("mapping").object()) mapping[k]=v.string();
    QualityResult q;
    for(const auto& name:s.leaf_labels()) q.species[name].detection=1;
    constexpr double d=.25,t=.12,eta=.25;
    UndatedDtl ref(s,q,mapping,{d,t,.35},"uniform",true);
    Primitive p(s,q,mapping,{d,t,.35},"uniform",ref);
    Json::Array grid;
    for(int j=0;j<=24;++j){
        const auto loss=j*.05;
        try{
            auto k=ref.with_parameters({d,t,loss});
            auto ll=k->evaluate(g,eta).log_unconditional;
            grid.emplace_back(Json::Object{{"ll",std::isfinite(ll)?Json(ll):Json()},{"z",k->ascertainment_probability()}});
        }catch(const Error& e){if(std::string(e.what()).find("subcritical")==std::string::npos)throw;grid.emplace_back(Json());}
    }
    Json::Object out{{"grid",grid}};
    if(!r.at("simulate").boolean())return out;
    std::vector<unsigned> tip(s.nodes.size());unsigned index=0;
    for(NodeId j=0;j<s.nodes.size();++j) if(s.nodes[j].leaf())tip[j]=1U<<index++;
    if(index!=16)throw std::runtime_error("expected 16 species");
    Json::Array replicates;
    const bool audit=r.contains("audit") && r.at("audit").boolean();
    const std::vector<double> proposals=audit?std::vector<double>{0,.15,.35,.65,.95,1.2}:std::vector<double>{.15,.35,.65,.95};
    for(unsigned rep=0;rep<2;++rep){
        std::mt19937_64 rng(static_cast<uint64_t>(r.at("seed").number())+rep*1299709ULL);
        std::map<std::tuple<unsigned,unsigned,unsigned>,std::array<unsigned,2>> histogram;
        const auto unit=[&](){return std::generate_canonical<double,53>(rng);};
        for(double l:proposals)for(unsigned k=0;k<(audit?32768U:16384U);++k){
            unsigned losses=0,rootsteps=0,steps=0,copies=0,mask=0;
            std::vector<NodeId> stack{std::uniform_int_distribution<NodeId>(0,s.nodes.size()-1)(rng)};
            while(!stack.empty()){
                const auto i=stack.back();stack.pop_back();
                const auto& rec=p.rec[i];const double tr=rec.empty()?0:t;
                ++steps;rootsteps+=rec.empty();
                if(steps>5000000)throw std::runtime_error("branching simulation cap");
                const auto u=unit()*(1+d+tr+l);
                if(u<1){
                    if(s.nodes[i].leaf()){++copies;mask|=tip[i];}
                    else for(auto child:s.nodes[i].children) stack.push_back(child);
                }else if(u<1+d){stack.push_back(i);stack.push_back(i);}
                else if(u<1+d+tr){
                    stack.push_back(i);
                    stack.push_back(rec[std::uniform_int_distribution<size_t>(0,rec.size()-1)(rng)]);
                }else ++losses;
            }
            auto& c=histogram[{losses,rootsteps,steps-rootsteps}];
            c[0]+=copies>0;c[1]+=copies>=12&&copies<=24&&std::popcount(mask)>=8;
        }
        Json::Array h;
        for(auto [key,c]:histogram)if(c[0]){
            auto [l,root,other]=key;
            h.emplace_back(Json::Array{double(l),double(root),double(other),double(c[0]),double(c[1])});
        }
        replicates.emplace_back(h);
    }
    out["hist"]=replicates;
    return out;
}
}
}
int main(){
    std::string line;
    while(std::getline(std::cin,line)){
        try {auto r=aioi::parse_json(line);auto result=r.contains("state")?aioi::diagnose(r):aioi::selection(r);std::cout<<result.dump()<<'\n';}
        catch(const std::exception& e){std::cout<<aioi::Json(aioi::Json::Object{{"error",std::string(e.what())}}).dump()<<'\n';}
    }
}

