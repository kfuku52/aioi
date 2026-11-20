// Fixed budget shared over eligible roots. Marginalize root before thresholding.
using Votes = std::map<LossBoundary,std::vector<unsigned>>;
constexpr unsigned draws = 256;

void add_occurrences(Votes& votes, const LossBoundary& boundary, unsigned count) {
    if (!count) return;
    auto& v=votes[boundary];
    if(v.size()<count) v.resize(count);
    for(unsigned i=0;i<count;++i) ++v[i];
}
Json summarize_votes(const Votes& votes, const Primitive& primitive) {
    Json::Array calls;
    for(const auto& [key,levels]:votes) for(std::size_t i=0;i<levels.size();++i) {
        const double support=double(levels[i])/draws;
        if(support<.35) break;
        calls.emplace_back(Json::Object{{"gene_clade",labels(key.first)},{"species_clade",labels(primitive.sp[key.second])},
            {"occurrence",double(i+1)},{"votes",double(levels[i])},{"support",support}});
    }
    return Json::Object{{"status",std::string("ok")},{"threshold",.35},{"draws_requested",double(draws)},{"calls",calls}};
}
Json extras(const Json& req,const Tree& species,const Tree& gene,const QualityResult& quality,
            const std::map<std::string,std::string>& mapping,DtlParameters rates,const std::string& prior,
            bool cond,double eta,const UndatedDtl& backend,double ll) {
    const auto mode=req.at("mode").string();
    if(mode!="mixed" && mode!="known_origin" && mode!="physical") throw std::runtime_error("unknown mode");
    Primitive primitive(species,quality,mapping,rates,prior,backend);
    std::vector<Tree> roots; std::vector<double> weights;
    if(mode=="mixed") {
        roots=root_candidates(gene);
        if(roots.size()!=2*gene.leaf_labels().size()-3) throw std::runtime_error("root inventory mismatch");
        std::set<Labels> seen;
        for(const auto& g:roots) {
            if(!seen.insert(root_split(g)).second)throw std::runtime_error("duplicate root");
            weights.push_back(backend.evaluate(g,eta).log_likelihood);
        }
        const double peak=*std::max_element(weights.begin(),weights.end());
        if(!std::isfinite(peak)) throw std::runtime_error("no finite root");
        for(auto& w:weights) w=std::exp(w-peak);
        const auto total=std::accumulate(weights.begin(),weights.end(),0.);
        for(auto& w:weights) w/=total;
    } else {roots.push_back(gene);weights.push_back(1.);}
    std::vector<double> physical;
    if(mode=="physical") {
        auto complete=quality;
        for(auto& [name,item]:complete.species) item.detection=1;
        const UndatedDtl full(species,complete,mapping,rates,prior,cond);
        const auto extinct=full.extinction();
        for(std::size_t i=0;i<extinct.size();++i){
            if(extinct[i]>primitive.e[i]+1e-10)throw std::runtime_error("physical probability exceeds missing probability");
            physical.push_back(primitive.e[i]>0?std::clamp(extinct[i]/primitive.e[i],0.,1.):0.);
        }
    }
    std::optional<NodeId> known;
    if(mode=="known_origin") {
        for(NodeId i=0;i<primitive.sp.size();++i)
            if(labels(primitive.sp[i]).dump()==req.at("origin_clade").dump())known=i;
        if(!known)throw std::runtime_error("unknown species origin clade");
    }
    std::mt19937_64 allocation_rng(2026112005),history_rng(0),side_rng(2026112006);
    auto offset=std::generate_canonical<double,53>(allocation_rng);
    std::vector<unsigned> counts(roots.size());
    unsigned allocated=0;double cumulative=0;
    for(std::size_t i=0;i<roots.size();++i) {
        cumulative+=weights[i];
        while(allocated<draws && (allocated+offset)/draws<cumulative) {++counts[i];++allocated;}
    }
    if(allocated!=draws || std::abs(cumulative-1)>1e-10)throw std::runtime_error("invalid root allocation");
    const bool exact_empty=rates.loss==0 && std::all_of(quality.species.begin(),quality.species.end(),
        [](const auto& item){return item.second.detection==1.;});
    Votes votes,physical_votes;std::set<std::string> unused;
    for(std::size_t i=0;i<roots.size();++i) {
        if(!counts[i] || (exact_empty && !known))continue;
        Sampler sampler(roots[i],backend,primitive,eta,history_rng);
        auto root=sampler.F(roots[i].root);
        std::vector<double> origins;
        for(NodeId j=0;j<primitive.q.size();++j) origins.push_back(lp(primitive.q[j])+sampler.value(root,j));
        if(known && !std::isfinite(sampler.value(root,*known)))
            return Json::Object{{"status",std::string("zero_origin_likelihood")}};
        DrawLosses losses;
        sampler.loss_events=&losses;
        for(unsigned n=0;n<counts[i];++n) {
            losses.clear();sampler.steps=0;
            auto origin=known?*known:sampler.choose(origins);
            sampler.sample(root,origin,unused);
            for(const auto& [key,k]:losses) {
                add_occurrences(votes,key,k);
                if(!physical.empty()) {
                    unsigned real=0;
                    for(unsigned j=0;j<k;++j) real+=std::generate_canonical<double,53>(side_rng)<physical[key.second];
                    add_occurrences(physical_votes,key,real);
                }
            }
        }
    }
    Json::Object output{{"status",std::string("ok")},{"report",summarize_votes(votes,primitive)},{"ll",ll}};
    output["exact_empty"]=exact_empty;
    if(!physical.empty()) output["physical"]=summarize_votes(physical_votes,primitive);
    if(mode=="mixed") {
        Json::Array allocations;for(std::size_t i=0;i<roots.size();++i)
            allocations.emplace_back(Json::Object{{"side",labels(root_split(roots[i]))},{"weight",weights[i]},{"draws",double(counts[i])}});
        output["root_allocations"]=allocations;
    }
    return output;
}
