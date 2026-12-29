// Development only. Each input line is the embedded reconciliation_state
// from a trusted constant undated DTLX run. No input paths or refitting.
#include "aioi/history_io.hpp"
#include "aioi/reconciliation.hpp"
#include "aioi/sha256.hpp"
#include "event_counts.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <iostream>
#include <limits>
#include <map>
#include <string_view>

namespace {
using namespace aioi;
using namespace std::string_literals;
constexpr double impossible=-std::numeric_limits<double>::infinity();
constexpr double tolerance=1e-8;
constexpr std::size_t optimized_min_nodes=1024;

struct Candidate {
    double sum=impossible,weight=0;
    detail::EventCounts counts;
    Json::Array blocks;

    // A hidden transfer contributes to both T and empty boundaries.
    auto cost(unsigned transfer=1) const {
        return counts.d+transfer*(counts.t1+counts.t2)+(counts.empty-counts.t1);
    }
    Json report() {
        const bool ok=sum!=impossible;
        return Json::Object{{"feasible",ok},{"log_reconciliation",ok?Json(sum):Json()},
            {"log_weight",ok?Json(weight):Json()},{"counts",ok?counts.report():Json()},
            {"cost",ok?Json(double(cost())):Json()},{"cost_double_T",ok?Json(double(cost(2))):Json()},
            {"blocks",std::move(blocks)}};
    }
};

// Replay establishes that H and G have the same parent clade. Compare
// its digest and the two consumed clade digests, counting repeated triples.
struct MixedChanges { int lost=0,gained=0; };

MixedChanges mixed_changes(const Json::Array& baseline,const Json::Array& restricted) {
    std::map<std::array<std::string_view,3>,int> delta;
    auto digest=[](const Json& id) { return std::string_view(id.string()).substr(2); }; // H: or G:
    auto add=[&](const Json::Array& blocks,int sign) {
        for(const auto& block:blocks) {
            if(block.at("scope").string()=="within_species") continue;
            const auto& h=block.at("source_nodes").array();
            const auto& g=block.at("target_nodes").array();
            delta[{digest(h[0]),digest(h[1]),digest(g[1])}]+=sign;
        }
    };
    add(baseline,1);
    add(restricted,-1);
    MixedChanges changes;
    for(const auto& [id,count]:delta) {
        if(count>0) changes.lost+=count;
        else changes.gained-=count;
    }
    return changes;
}

Json selection(const Candidate& base,const Candidate& restricted) {
    const bool feasible=restricted.sum!=impossible;
    const bool within=base.counts.x[static_cast<unsigned>(detail::XScope::within)]!=0;
    const double gain=feasible?base.sum-restricted.sum:0;
    auto choose=[&](unsigned transfer,bool allow_equal) {
        if(!feasible || !within) return "baseline"s;
        const auto a=base.cost(transfer),b=restricted.cost(transfer);
        return gain>tolerance && (a<b || (allow_equal && a==b)) ? "baseline"s : "restricted"s;
    };
    const auto strict=choose(1,false);
    const auto [lost,gained]=feasible?mixed_changes(base.blocks,restricted.blocks):MixedChanges{};
    return Json::Object{{"status",!feasible?"restricted_infeasible"s:!within?"no_within_X"s:"compared"s},
        {"log_gain",feasible?Json(gain):Json()},{"strict",strict},{"nonincrease",choose(1,true)},
        {"strict_lock",lost || gained ? "baseline"s : strict},
        {"mixed_lost",feasible?Json(double(lost)):Json()},{"mixed_gained",feasible?Json(double(gained)):Json()},
        {"double_T",choose(2,false)},{"double_T_nonincrease",choose(2,true)}};
}

UndatedDtl scoped_backend(const Tree& s,const QualityResult& q,const std::map<std::string,std::string>& m,
                          DtlParameters rates,const std::string& origin,bool cond,bool optimized) {
    // Scoped evaluation joins one row at a time, even with batched LU.
    // Use the structured (zero-transfer triangular) solve on large trees.
    if(optimized) return UndatedDtl(s,q,m,rates,origin,cond,true,false);
    return UndatedDtl(s,q,m,rates,origin,cond,false,false,
                      RecipientAggregation::positive_subtrees,ReferenceSolve::batched);
}

Json trial(const Json& state) {
    if(state.object().size()!=15 || state.at("kind").string()!="fixed_reconciliation_state" ||
       state.at("schema_version").string()!="0.1.0" || state.at("model").string()!="DTLX")
        unsupported("Expected a fixed DTLX reconciliation_state v0.1.0 with exactly 15 fields");
    const auto& units=state.at("species_units").string();
    if(units!="topology" && units!="coalescent" && units!="time" && units!="substitutions")
        invalid("Unknown species_units");
    const auto s=parse_newick(state.at("species_tree").string(),true);
    const auto g=parse_newick(state.at("gene_tree").string(),false);
    const double eta=state.at("eta").number(),saved=state.at("log_reconciliation").number();
    detail::checked_history_cells(s,g,eta,detail::history_cell_limit);
    const auto& detection=state.at("detection");
    const auto& mapping=state.at("mapping");
    QualityResult q;
    std::map<std::string,std::string> m;
    for(const auto& name:s.leaf_labels()) {
        const double rho=detection.at(name).number();
        if(!(rho>=0 && rho<=1)) invalid("Detection outside [0,1]");
        q.species[name].detection=rho;
    }
    for(const auto& name:g.leaf_labels()) {
        const auto& species=mapping.at(name).string();
        if(!q.species.contains(species)) invalid("Mapping to unknown species");
        m.emplace(name,species);
    }
    if(q.species.size()!=detection.object().size() || m.size()!=mapping.object().size())
        invalid("Detection or mapping keys differ from tree leaves");
    const DtlParameters rates{state.at("duplication").number(),state.at("transfer").number(),state.at("loss").number()};
    const auto& origin=state.at("origin").string();
    const bool cond=state.at("ascertainment").boolean();
    Candidate base,restricted;
    {
        auto backend=scoped_backend(s,q,m,rates,origin,cond,s.nodes.size()>=optimized_min_nodes);
        base.sum=backend.evaluate_x1_scopes(g,eta,eta).log_likelihood;
        if(!std::isfinite(base.sum) || !std::isfinite(saved) || std::abs(base.sum-saved)>tolerance)
            throw Error(ExitCode::numerical,"Diagonal does not reproduce saved log_reconciliation");
        restricted.sum=backend.evaluate_x1_scopes(g,0,eta).log_likelihood;
    }
    const auto gid=detail::derivation_node_ids(g,"G");
    auto decode=[&](Candidate& out,double within) {
        if(out.sum==impossible) return;
        if(!std::isfinite(out.sum)) throw Error(ExitCode::numerical,"Invalid scoped sum");
        const auto h=detail::traceback_history_scopes(s,q,m,rates,origin,cond,g,within,eta);
        const auto r=detail::replay_history_scopes(s,q,m,rates,origin,cond,g,within,eta,h);
        const double eps=1e-10*std::max(1.,std::abs(h.log_weight));
        if(!(std::abs(r.log_weight-h.log_weight)<=eps && std::abs(r.log_unconditional-h.log_unconditional)<=eps &&
             std::abs(r.log_ascertainment_correction-h.log_correction)<=eps && h.log_weight<=out.sum+eps))
            throw Error(ExitCode::numerical,"Scoped history failed independent replay or exceeds sum");
        out.weight=h.log_weight;
        for(const auto& e:h.events) out.counts.add(e.kind);
        if(h.blocks.empty()) return;
        const auto hid=detail::derivation_node_ids(h.latent_tree,"H");
        for(const auto& b:h.blocks) {
            const auto scope=detail::x_scope(g,m,b);
            out.counts.add(scope);
            // G joins boundaries 0 and 1. H joins resolution-1 and 2.
            const auto [left,right,other]=b.boundary;
            out.blocks.emplace_back(Json::Object{
                {"source_nodes",Json::Array{hid[b.source],hid[b.consumed]}},
                {"target_nodes",Json::Array{gid[b.target],gid[b.target_consumed]}},
                {"boundaries",Json::Array{gid[left],gid[right],gid[other]}},{"resolution",double(b.resolution)},
                {"scope",std::string(detail::x_scope_names[static_cast<unsigned>(scope)])}});
        }
    };
    decode(base,eta);
    decode(restricted,0);
    return Json::Object{{"selection",selection(base,restricted)},{"baseline",base.report()},
                        {"restricted",restricted.report()}};
}

void check(bool ok,const char* why) {
    if(!ok) throw std::runtime_error(why);
}

void check_mixed_lock(const Json& trial_result) {
    const auto& base=trial_result.at("baseline");
    const auto& restricted=trial_result.at("restricted");
    // Joining z to either internal all-A clade gives the same three
    // duplications, B-to-A transfer and eta/4. Rounding can break the tie.
    auto blocks=[](const Json& history,unsigned within) -> const Json::Array& {
        const auto& result=history.at("blocks").array();
        const auto& counts=history.at("counts");
        const auto& scopes=counts.at("X_by_scope");
        check(result.size()==within+1 && counts.at("X").number()==within+1 &&
              scopes.at("within_species").number()==within && scopes.at("two_species").number()==1 &&
              counts.at("D").number()==3 && counts.at("T2").number()==1 && history.at("cost").number()==4,
              "Unexpected X1 block counts or event costs");
        return result;
    };
    const auto& before=blocks(base,1);
    const auto& after=blocks(restricted,0);
    const bool within_first=before.front().at("scope").string()=="within_species";
    const auto& within=before[within_first?0:1];
    const auto& root=before[within_first?1:0];
    check(within.at("scope").string()=="within_species","Missing within-species X1 block");

    // Identify the actual rotations by leaf set, independently of mixed_changes.
    const auto parent=sha256(R"(["a","b","c","d","e","z"])");
    const auto observed="G:"+sha256(R"(["a","b","c","d","e"])");
    const auto abz="H:"+sha256(R"(["a","b","z"])");
    const auto cdez="H:"+sha256(R"(["c","d","e","z"])");
    auto consumed=[&](const Json& block) {
        const auto& h=block.at("source_nodes").array();
        const auto& g=block.at("target_nodes").array();
        const auto& boundary=block.at("boundaries").array();
        const auto resolution=block.at("resolution").number();
        check(block.at("scope").string()=="two_species" && h.size()==2 && g.size()==2 &&
              h[0].string()=="H:"+parent && g[0].string()=="G:"+parent && g[1].string()==observed &&
              boundary.size()==3 && boundary[2].string()=="G:"+sha256(R"(["z"])") &&
              (resolution==1 || resolution==2),"Unexpected mixed X1 root assignment");
        const auto& joined=boundary[resolution==1?0:1].string();
        check((joined=="G:"+sha256(R"(["a","b"])") && h[1].string()==abz) ||
              (joined=="G:"+sha256(R"(["c","d","e"])") && h[1].string()==cdez),
              "Consumed H clade does not match the decoded rotation");
        return h[1].string();
    };
    auto expect=[](const Json& d,int lost,int gained,const char* why) {
        if(!(d.at("status").string()=="compared" && d.at("log_gain").number()>tolerance &&
             d.at("strict").string()=="restricted" && d.at("nonincrease").string()=="baseline" &&
             d.at("mixed_lost").number()==lost && d.at("mixed_gained").number()==gained &&
             d.at("strict_lock").string()==(lost || gained ? "baseline" : "restricted")))
            throw std::runtime_error(why+": "s+d.dump());
    };
    const int replaced=consumed(root)!=consumed(after.front());
    expect(trial_result.at("selection"),replaced,replaced,"Wrong lock for decoded mixed X1 blocks");

    // Exercise both decisions independently of the decoded tie. Isolate
    // the consumed H digest, keeping even boundaries and resolution fixed.
    auto compare=[&](Json::Array from,Json::Array to) {
        Candidate a,b;
        a.sum=base.at("log_reconciliation").number();
        b.sum=restricted.at("log_reconciliation").number();
        a.counts.d=b.counts.d=3;
        a.counts.t2=b.counts.t2=1;
        a.counts.x[static_cast<unsigned>(detail::XScope::two)]=from.size();
        b.counts.x[static_cast<unsigned>(detail::XScope::two)]=to.size();
        a.counts.add(detail::XScope::within);
        from.push_back(within);
        a.blocks=std::move(from);
        b.blocks=std::move(to);
        return selection(a,b);
    };
    auto first=root.object(),second=first;
    first["source_nodes"]=Json::Array{"H:"+parent,abz};
    second["source_nodes"]=Json::Array{"H:"+parent,cdez};
    expect(compare({first},{first}),0,0,"Unchanged mixed X1 assignment locked");
    expect(compare({first},{second}),1,1,"Equal mixed counts hid a changed X1 assignment");
    expect(compare({first},{}),1,0,"Lost mixed X1 assignment did not lock");
    expect(compare({},{first}),0,1,"Gained mixed X1 assignment did not lock");
    expect(compare({first,first,second},{first,second,second}),1,1,"Mixed X1 multiplicity change hidden");

    auto retargeted=first,moved=first;
    retargeted["target_nodes"]=Json::Array{"G:"+parent,root.at("boundaries").array().at(0)};
    const auto larger=sha256(R"(["a","b","c","d","e","f","z"])");
    moved["source_nodes"]=Json::Array{"H:"+larger,abz};
    moved["target_nodes"]=Json::Array{"G:"+larger,observed};
    expect(compare({first},{retargeted}),1,1,"Consumed G clade ignored");
    expect(compare({first},{moved}),1,1,"Mixed parent clade ignored");
}

void self_test() {
    // 31 species nodes suffice to exercise tree elimination with transfer.
    const auto species=parse_newick("((((A,B),(C,D)),((E,F),(G,H))),(((I,J),(K,L)),((M,N),(O,P))));",true);
    const auto gene=parse_newick("((((a,b),(c,d)),z),e);",false);
    QualityResult quality;
    for(const auto& name:species.leaf_labels()) quality.species[name].detection=.94;
    const std::map<std::string,std::string> mapping{
        {"a","A"},{"b","A"},{"c","A"},{"d","A"},{"e","A"},{"z","B"}};
    for(double transfer:{0.,.03}) {
        const DtlParameters rates{.1,transfer,.12};
        auto reference=scoped_backend(species,quality,mapping,rates,"uniform",true,false);
        auto optimized=scoped_backend(species,quality,mapping,rates,"uniform",true,true);
        const double eta=.62;
        const double saved=UndatedDtl(species,quality,mapping,rates).evaluate(gene,eta).log_likelihood;
        for(double within:{eta,0.}) {
            const double a=reference.evaluate_x1_scopes(gene,within,eta).log_likelihood;
            const double b=optimized.evaluate_x1_scopes(gene,within,eta).log_likelihood;
            check(std::abs(a-b)<=tolerance,"Scoped backends disagree");
            check(within==eta ? std::abs(b-saved)<=tolerance : std::abs(b-saved)>tolerance,
                  "Shared and split X1 scores did not exercise the expected scopes");
        }
        const auto stats=optimized.linear_solver_statistics();
        check(reference.linear_solver_statistics().dense>0 &&
              (transfer==0 ? stats.triangular : stats.structured)>0,"Wrong scoped solver exercised");
    }

    const auto s=parse_newick("(A,B);",true);
    QualityResult q;
    q.species["A"].detection=q.species["B"].detection=1;
    auto fixture=[&](const char* tree,double eta=1.,DtlParameters p={.1,0,0}) {
        const auto g=parse_newick(tree,false);
        std::map<std::string,std::string> m;
        for(const auto& name:g.leaf_labels()) m[name]=name=="z"?"B":"A";
        const double saved=UndatedDtl(s,q,m,p).evaluate(g,eta).log_likelihood;
        return fixed_history_state(s,g,q,m,p,"uniform",true,eta,"DTLX",saved,"topology");
    };
    const auto mixed=trial(fixture("((a,z),b);"));
    check(mixed.at("baseline").dump()==mixed.at("restricted").dump() &&
          mixed.at("baseline").at("blocks").array().at(0).at("scope").string()=="two_species" &&
          mixed.at("selection").at("strict").string()=="baseline" &&
          mixed.at("selection").at("strict_lock").string()=="baseline","Mixed-only history changed");
    auto state=fixture("((a,b),c);");
    const auto pure=trial(state);
    check(pure.at("baseline").at("blocks").array().size()==1 &&
          pure.at("restricted").at("blocks").array().empty() &&
          pure.at("selection").at("nonincrease").string()=="restricted","Flat within triplet retained");
    // The mixed root consumes a raw five-A join. The balanced four-A
    // boundary has a factor-two summed advantage but no event savings.
    const auto nested=trial(fixture("((((a,b),(c,d)),z),e);"));
    const auto& decision=nested.at("selection");
    check(nested.at("baseline").at("counts").at("X").number()==2 &&
          nested.at("restricted").at("blocks").array().size()==1 &&
          nested.at("restricted").at("blocks").array()[0].at("scope").string()=="two_species" &&
          std::abs(decision.at("log_gain").number()-std::log(2.))<1e-10 &&
          decision.at("mixed_lost").number()==0 && decision.at("mixed_gained").number()==0 &&
          decision.at("strict_lock").string()=="restricted" &&
          decision.at("strict").string()=="restricted" && decision.at("nonincrease").string()=="baseline",
          "Nested scoped channel or equal-cost gate failed");
    const auto tied=trial(fixture("(z,((a,b),(c,(d,e))));",.96,{.1,.03,.12}));
    check_mixed_lock(tied);

    const auto& x=mixed.at("baseline").at("blocks").array().at(0);
    const auto& y=tied.at("restricted").at("blocks").array().at(0);
    auto reordered=y.object();
    auto boundaries=y.at("boundaries").array();
    std::swap(boundaries[0],boundaries[1]);
    reordered["boundaries"]=std::move(boundaries);
    reordered["resolution"]=3.-y.at("resolution").number();
    const auto same=mixed_changes({x,y},{reordered,x});
    check(!same.lost && !same.gained,"Block or resolution order changed mixed identity");
    const auto repeated=mixed_changes({x,y,x},{y,x,y,y});
    check(repeated.lost==1 && repeated.gained==2,"Mixed multiplicities or direction lost");
    const auto quiet=trial(fixture("((a,b),(c,d));",.1));
    check(quiet.at("selection").at("status").string()=="no_within_X" &&
          quiet.at("selection").at("strict").string()=="baseline","Changed a history without within X");

    Candidate a,b;
    a.sum=1e-8;
    a.counts.add(detail::XScope::within);
    a.counts.add(HistoryKind::hidden_transfer);
    a.counts.add(HistoryKind::transfer);
    const auto infeasible=selection(a,b);
    check(infeasible.at("status").string()=="restricted_infeasible" &&
          infeasible.at("strict").string()=="baseline" && infeasible.at("strict_lock").string()=="baseline" &&
          infeasible.at("mixed_lost").null() && infeasible.at("mixed_gained").null() &&
          b.report().at("log_weight").null(),
          "Infeasible restriction mishandled");
    b.sum=0;
    b.counts.d=3;
    check(selection(a,b).at("strict").string()=="restricted","Accepted likelihood threshold equality");
    a.sum=2e-8;
    check(selection(a,b).at("strict").string()=="baseline" &&
          selection(a,b).at("double_T").string()=="restricted","Transfer costs or strict gate failed");
    for(const auto& [field,value]:Json::Object{{"model","DTL"s},{"eta",-1.},{"log_reconciliation",0.},
                                               {"extra",true},{"mapping",Json::Object{{"a","Z"s}}}}) {
        auto bad=state;
        std::get<Json::Object>(bad.value)[field]=value;
        try {trial(bad); throw std::runtime_error("Accepted bad "+field);}
        catch(const Error&) {}
    }
}
} // namespace

int main(int argc,char** argv) {
    std::size_t number=0;
    try {
        if(argc==2 && std::string_view(argv[1])=="--self-test") {
            self_test();
            std::cout<<"X1 within trial self-test passed\n";
            return 0;
        }
        if(argc!=1) aioi::unsupported("Expected JSON lines on stdin or --self-test");
        std::cin.tie(nullptr);
        while(std::cin.peek()!=std::char_traits<char>::eof()) {
            ++number;
            std::string line;
            char c;
            while(std::cin.get(c) && c!='\n') {
                if(line.size()==aioi::detail::history_json_limit)
                    throw aioi::Error(aioi::ExitCode::resource,"State exceeds history JSON limit");
                line+=c;
            }
            if(std::cin.bad()) aioi::invalid("Cannot read state");
            std::cout<<trial(aioi::detail::parse_history_json(line)).dump()<<std::endl;
            if(!std::cout) throw aioi::Error(aioi::ExitCode::resource,"Cannot write result");
        }
        if(std::cin.bad()) aioi::invalid("Cannot read stdin");
    } catch(const aioi::Error& e) {
        if(number) std::cerr<<"line "<<number<<": ";
        std::cerr<<e.what()<<'\n';
        return static_cast<int>(e.code());
    } catch(const std::exception& e) {
        std::cerr<<e.what()<<'\n';
        return 1;
    }
}
