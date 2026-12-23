#include "spr_boundary.hpp"
#include "aioi/detail/candidate_selection.hpp"
#include <bit>
#include <cmath>
#include <iostream>
#include <random>

namespace {
using namespace aioi;
using namespace aioi::detail;

void require(bool condition,const char* why) {
    if(!condition) throw std::runtime_error(why);
}

bool same(double a,double b) {
    return std::bit_cast<std::uint64_t>(a)==std::bit_cast<std::uint64_t>(b);
}

std::string balanced(unsigned i,unsigned count) {
    if(count==1) return "g"+std::to_string(i);
    return "("+balanced(i,count/2)+","+balanced(i+count/2,count/2)+")";
}
struct Fixture {
    Tree tree=parse_newick(balanced(0,4096)+";",false);
    Tree species=parse_newick(balanced(0,256)+";",true);
    QualityResult quality;
    std::map<std::string,std::string> mapping;
    Alignment data;
    Substitution model=make_substitution(parse_model("GTR+R4",Datatype::dna),Datatype::dna);
    SearchOptions options;
    DtlParameters rates{1.84687,0.,1.1681};
    Fixture() {
        options.optimize_branches=false;
        options.topology_moves="spr";
        options.spr_scoring_workers=8;
        options.max_rounds=1;
        for(auto& node:tree.nodes) if(node.parent) node.length=.075;
        for(const auto& s:species.leaf_labels()) quality.species[s].detection=1.;
        data.datatype=Datatype::dna;
        data.columns=data.sites=48;
        std::mt19937 rng(197);
        for(unsigned i=0;i<4096;++i) {
            const auto label="g"+std::to_string(i);
            mapping[label]="g"+std::to_string(i/16);
            auto& row=data.masks[label];
            for(unsigned j=0;j<data.sites;++j) row.push_back(1u<<(rng()%4));
            if(i==2) row=data.masks.at("g0");
        }
    }
};
constexpr std::size_t prefix=18323;

void admission(const Fixture& x) {
    UndatedDtl dtl(x.species,x.quality,x.mapping,x.rates);
    auto options=x.options;
    auto allowed=[&](double eta=0.,std::size_t n=prefix) {
        return bool(SprBoundary::make(dtl,options,eta,x.tree.nodes.size(),n));
    };
    require(allowed() && !allowed(.01) && !allowed(0.,8190),"Boundary or short scan admission");
    options.spr_scoring_workers=7;
    require(!allowed(),"Insufficient worker budget");
    options=x.options;
    --options.inside_cache.entries;
    require(!allowed(),"Explicit inside limits");
    options=x.options;
    ++options.root_cache.bytes;
    require(!allowed(),"Explicit root limits");
    options=x.options;
    {
        MemoryPlan plan;
        plan.limit=std::numeric_limits<std::size_t>::max();
        MemoryBudget budget(plan);
        require(!allowed(),"Explicit memory plan");
    }
    {
        CpuBudget cpu(600.);
        require(!allowed(),"CPU-limited scan");
    }
    {
        CpuBudget wall({},process_cpu_seconds,600.);
        require(allowed(),"Live wall cap excluded sharing");
    }
    auto quality=x.quality;
    quality.species.begin()->second.detection=.9;
    for(auto rates:{DtlParameters{.1,0.,0.},DtlParameters{.1,.001,.2}}) {
        UndatedDtl other(x.species,quality,x.mapping,rates);
        require(!SprBoundary::make(other,options,0.,8191,prefix),"Lossless or positive-transfer admission");
    }
}

struct Rank {std::size_t ordinal; JointScore score;};
using Ranks=std::array<std::vector<Rank>,3>;

// Replay from a new generation. Compare every inherited value and all three
// stable heaps against a serial cursor, with fitted positions and a short tail.
void replay(const Fixture& x) {
    UndatedDtl dtl(x.species,x.quality,x.mapping,{.37,0.,.53});
    const auto patterns=compress_patterns(x.data);
    auto team=SprBoundary::make(dtl,x.options,0.,x.tree.nodes.size(),prefix);
    require(bool(team),"Replay not admitted");
    SprSequenceLikelihood full(x.tree,patterns,x.model,0,8);
    SprSequenceLikelihood shared(x.tree,patterns,x.model,0,8,&team->activity());
    SequenceLikelihood ordinary(x.data,x.model,true,true);
    SprCandidates cursor(x.tree),reference(x.tree);
    Ranks ranked,serial;
    std::size_t inherited=0,stored=0;
    for(std::size_t i=0;i<prefix;++i) {
        require(cursor.next() && reference.next(),"Short replay");
        const auto m=cursor.move();
        const auto end=i<=9001?9001u:i<=18003?18003u:prefix;
        const bool staged=team->prepare(cursor,end-i);
        require(staged==(i<end && end!=prefix),"Panel crossed fitted position or shared a short tail");
        JointScore a,b;
        if(i==end) {
            auto fitted=cursor.tree();
            fitted.nodes[m.pruned].length=.33;
            a=b=score_tree(fitted,ordinary,&dtl,0.);
            ++stored;
        } else {
            // A fitted ordinal clips reconciliation lookahead, never the
            // sequence batch width. Give both scorers eight full cuts.
            const auto remaining=8*x.tree.nodes.size()+prefix-i;
            a.sequence=shared.score(m.pruned,m.target,remaining).value();
            if(!i) {
                auto wrong=m;
                wrong.target=m.pruned;
                bool rejected=false;
                try {(void)team->take(wrong);} catch(const std::logic_error&) {rejected=true;}
                require(rejected,"Wrong endpoint consumed");
            }
            const auto rec=staged?team->take(m).value():dtl.evaluate(cursor.view());
            if(staged) ++inherited;
            const auto expected=dtl.evaluate(reference.view());
            b.sequence=full.score(m.pruned,m.target,remaining).value();
            a.reconciliation=rec.log_likelihood;
            b.reconciliation=expected.log_likelihood;
            a.update_objective();b.update_objective();
            require(same(a.sequence,b.sequence) && same(a.objective,b.objective) &&
                    same(a.reconciliation,b.reconciliation) && same(rec.log_unconditional,expected.log_unconditional) &&
                    same(rec.log_ascertainment_correction,expected.log_ascertainment_correction),
                    "Serial and shared placement scores differ");
        }
        for(unsigned k=0;k<3;++k) {
            keep_candidate_score_prefix(ranked[k],Rank{i,a},k,k?4:8);
            keep_candidate_score_prefix(serial[k],Rank{i,b},k,k?4:8);
        }
    }
    for(unsigned k=0;k<3;++k) for(unsigned j=0;j<(k?4u:8u);++j)
        require(ranked[k].at(j).ordinal==serial[k].at(j).ordinal,"Replay changed shortlist");
    require(stored==2 && inherited==18002 && team->activity().peak()>1 && team->activity().peak()<=8 &&
            team->activity().sequence_limit()==8,"Incomplete replay or bad worker bound");
}

void grow_team(const Fixture& x) {
    const auto patterns=compress_patterns(x.data);
    SprScoringActivity activity;
    unsigned blocks=0;
    SprSequenceLikelihood old(x.tree,patterns,x.model,0,8),shared(x.tree,patterns,x.model,0,8,&activity);
    activity.sequence_limit=[&] {
        if(blocks==1) require(shared.workers_used()==4,"First block ignored the four reserved workers");
        if(blocks==2) require(shared.workers_used()==8,"Second block did not recover the released slots");
        return ++blocks==1?4u:8u;
    };
    SprCandidates cursor(x.tree);
    for(unsigned i=0;i<60000;++i) {
        require(cursor.next(),"Missing cut");
        const auto m=cursor.move();
        require(same(old.score(m.pruned,m.target).value(),shared.score(m.pruned,m.target).value()),
                "Team growth changed midpoint");
    }
    require(blocks==3 && shared.workers_used()==8 && activity.peak()<=8,"Team did not grow between site blocks");
}

std::uint64_t generated() {
    return TimingSession::current()->counters()[static_cast<std::size_t>(TimingCounter::spr_candidates)];
}
double stop_after_prefix() {return generated()>317?601.:0.;}
double during_fill() {
    const auto& phases=TimingSession::current()->phases();
    return phases[static_cast<std::size_t>(TimingPhase::spr_midpoint_scoring)].calls?601.:0.;
}

SearchResult scan(const Fixture& x,std::size_t count,bool allow,CpuBudget::Clock clock=monotonic_seconds) {
    auto options=x.options;
    if(!allow) --options.root_cache.entries; // Fixed roots never consume this cache.
    const auto nni=NniCandidates(x.tree).size().value();
    options.max_evaluations=1+nni+count;
    SequenceLikelihood seq(x.data,x.model,true,true,0,nullptr,8);
    seq.set_model_fit_workers(8);
    UndatedDtl dtl(x.species,x.quality,x.mapping,x.rates);
    TimingSession session(true);
    CpuBudget timer({},process_cpu_seconds,600.,clock);
    SearchModel model{seq,&dtl,0.,{},{}};
    model.profile_root_eta=true;
    auto result=search_joint(x.tree,model,options);
    const auto clones=session.counters()[static_cast<std::size_t>(TimingCounter::dtl_backends_completed)];
    const auto completed=result.evaluations-1-nni;
    require(clones==(allow && count>=x.tree.nodes.size()?4u:0u),"Wrong production dispatch");
    require(result.spr_scoring_workers_used<=8 && generated()==completed+1 &&
            result.topology_candidates==nni+generated() && !result.completed_neighborhoods &&
            result.budget_exhausted,"Worker limit or ordered count changed");
    if(clock==monotonic_seconds) {
        require(completed==count && result.stop_reason=="max-evaluations","Lost counted prefix");
    } else {
        require(completed==(clock==during_fill?0u:317u) && result.stop_reason=="max-wall-seconds",
                "Wrong wall-clock prefix");
    }
    return result;
}

void compare(const SearchResult& a,const SearchResult& b) {
    require(a.trace==b.trace && a.evaluations==b.evaluations && a.accepted_moves==b.accepted_moves &&
            a.spr_moves==b.spr_moves && a.topology_candidates==b.topology_candidates &&
            same(a.score.sequence,b.score.sequence) && same(a.score.reconciliation,b.score.reconciliation) &&
            same(a.score.ascertainment_correction,b.score.ascertainment_correction) &&
            same(a.score.objective,b.score.objective) && a.tree.root==b.tree.root,"Search result changed");
    for(std::size_t i=0;i<a.tree.nodes.size();++i) {
        const auto& p=a.tree.nodes[i];
        const auto& q=b.tree.nodes.at(i);
        require(p.parent==q.parent && p.children==q.children && p.label==q.label && p.length==q.length,
                "Committed tree changed");
    }
}
}

int main() try {
    Fixture x;
    admission(x);
    grow_team(x);
    replay(x);
    const auto old=scan(x,prefix,false);
    require(old.spr_moves==1 && old.accepted_moves==1 && old.score.objective>old.starting_objective,
            "No accepted SPR contender");
    compare(old,scan(x,prefix,true));
    compare(old,scan(x,prefix,true));
    compare(scan(x,9,false),scan(x,9,true));
    compare(scan(x,317,false),scan(x,prefix,true,stop_after_prefix));
    compare(scan(x,0,false),scan(x,320000,true,during_fill));
    unsigned zeros=0;
    for(auto& node:x.tree.nodes) if(node.parent && !node.leaf() && zeros<4) {node.length=0.;++zeros;}
    require(zeros==4,"Missing zero branches");
    compare(scan(x,prefix,false),scan(x,prefix,true));
    std::cout<<"SPR worker limits, 60000 midpoints, fitted replay, rechecks, budgets and zero branches passed\n";
    return 0;
} catch(const std::exception& e) {
    std::cerr<<e.what()<<'\n';
    return 1;
}
