#include "spr_boundary.hpp"
#include "spr_clade.hpp"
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
    Tree tree,species;
    QualityResult quality;
    std::map<std::string,std::string> mapping;
    Alignment data;
    Substitution model=make_substitution(parse_model("GTR+R4",Datatype::dna),Datatype::dna);
    SearchOptions options;
    DtlParameters rates{1.84687,0.,1.1681};
    explicit Fixture(unsigned tips=4096)
        :tree(parse_newick(balanced(0,tips)+";",false)),
         species(parse_newick(balanced(0,tips/16)+";",true)) {
        options.optimize_branches=false;
        options.topology_moves="spr";
        options.spr_scoring_workers=8;
        options.max_rounds=1;
        for(auto& node:tree.nodes) if(node.parent) node.length=.075;
        for(const auto& s:species.leaf_labels()) quality.species[s].detection=1.;
        data.datatype=Datatype::dna;
        data.columns=data.sites=48;
        std::mt19937 rng(197);
        for(unsigned i=0;i<tips;++i) {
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
            a.rounds==b.rounds && a.completed_neighborhoods==b.completed_neighborhoods &&
            a.tree.nodes.size()==b.tree.nodes.size() && same(a.starting_objective,b.starting_objective) &&
            same(a.score.parameter_prior,b.score.parameter_prior) &&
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

// Exercise the same factory used after a fit, including unsupported and
// numerically unsafe rate generations. None may supply pruning thresholds.
void clade_guards(const Fixture& x) {
    auto admitted=[&](const UndatedDtl& dtl){return bool(CladeRecBound::make(x.tree,dtl));};
    const UndatedDtl model(x.species,x.quality,x.mapping,x.rates);
    require(admitted(model),"Missing conditioned DL bound");
    auto quality=x.quality;
    quality.species.begin()->second.detection=.999;
    require(!admitted(UndatedDtl(x.species,quality,x.mapping,x.rates)) &&
            !admitted(UndatedDtl(x.species,x.quality,x.mapping,x.rates,"crown")) &&
            !admitted(UndatedDtl(x.species,x.quality,x.mapping,x.rates,"uniform",false)) &&
            !admitted(UndatedDtl(x.species,x.quality,x.mapping,x.rates,"uniform",true,true,false)),
            "Incomplete detection, origin, ascertainment or uncached context admitted");
    auto weights=std::vector<double>(x.species.nodes.size(),1.);
    weights.front()=.9;
    require(!admitted(UndatedDtl(x.species,x.quality,x.mapping,x.rates,"uniform",true,true,true,
                    RecipientAggregation::explicit_sum,ReferenceSolve::scalar,
                    OptimizedRecipients::positive_exceptions,weights)),"Nonunit exposure admitted");
    for(auto rates:{DtlParameters{.1,0.,0.},DtlParameters{0.,0.,.2},DtlParameters{.1,.001,.2},
                    DtlParameters{.1,0.,1.e-80},DtlParameters{1.e-80,0.,.2}})
        require(!admitted(*model.with_parameters(rates)),"Unsupported or unsafe DL generation admitted");

    SprClade screen{-12.,-1.};
    require(screen.floor(-4.)==-7.-1.e-5,"Missing prior or joint guard");
    screen.ranks=std::array{-13.,-9.,-3.};
    require(screen.floor(-4.)==-9.-1.e-5 && screen.floor(-3.5)==-9.-1.e-5 &&
            screen.floor(-3.-1.e-6)==-INFINITY && screen.floor(-3.)==-INFINITY,
            "Missing component or near-tie guard");
    screen.ranks=std::array{-15.,-9.,-3.};
    require(screen.floor(-4.)==-10.-1.e-5,"Joint rank did not govern the floor");
    for(double bad:{double(NAN),double(INFINITY),-double(INFINITY)}) {
        require(screen.floor(bad)==-INFINITY && SprClade{bad,0.}.floor(-4.)==-INFINITY &&
                SprClade{-12.,bad}.floor(-4.)==-INFINITY,"Nonfinite floor input");
        for(unsigned k=0;k<3;++k) {
            auto copy=screen;
            (*copy.ranks)[k]=bad;
            require(copy.floor(-4.)==-INFINITY,"Nonfinite rank used for a drop");
        }
    }
    require(SprClade{-1.e30,-1.e30}.floor(-4.)==-INFINITY,"Rounded-away joint margin");

    // Only ordinals inside this panel may mask a floor. The first and last
    // slots lie on different sides of a fitted/exploratory pair.
    std::array<double,6> mask{};
    const std::array<std::size_t,4> explore{19,20,24,26};
    const std::map<std::size_t,int> fitted{{11,0},{15,0},{16,0}};
    SprClade::protect(mask,10,10,explore,fitted.begin(),fitted.end());
    require(mask==std::array<double,6>{-INFINITY,-INFINITY,0.,0.,-INFINITY,-INFINITY},
            "Wrong panel offset or protected ordinal");

    auto bound=CladeRecBound::make(x.tree,model);
    const auto order=postorder(x.tree);
    const auto cut=order[0],stem=order[9];
    const auto group=bound->subtree(stem);
    require(group.size()==3 && bound->eligible(cut,stem),"Missing eligible test group");
    std::array<SprMove,3> moves{{{cut,group[0]},{cut,group[1]},{cut,stem}}};
    std::vector<double> floors;
    const SprClade joint{-100.,0.};
    require(joint.floors(*bound,moves,floors) && std::isfinite(floors[2]) &&
            floors[0]==floors[2] && floors[1]==floors[2],"Missing complete group");
    moves[0].pruned=order[1];
    require(joint.floors(*bound,moves,floors) && floors[2]==-INFINITY &&
            std::isfinite(floors[1]),"Bound crossed a cut change");
    moves[0]={cut,order[4]};
    require(joint.floors(*bound,moves,floors) && floors[2]==-INFINITY,
            "Bound crossed a gap");
}

// Replay real ranked panels with a new rate generation and branch-fitted
// trees. Compare *every* rejection with a separate unfiltered cursor and
// *every* retained midpoint with its ordinary score.
void clade_replay(const Fixture& x) {
    const UndatedDtl initial(x.species,x.quality,x.mapping,x.rates);
    const auto patterns=compress_patterns(x.data);
    constexpr std::size_t seed=1024;
    constexpr std::size_t nni=8188;
    constexpr std::array<std::size_t,4> explore{0,nni+seed,nni+9000,nni+prefix-1};
    const std::map<std::size_t,double> fitted{{seed+1,.23},{9001,.33},{prefix-2,.24}};
    constexpr double prior=-.125;
    double previous=0.;
    for(auto rates:{x.rates,DtlParameters{.37,0.,.53},x.rates}) {
        auto dtl=initial.with_parameters(rates);
        auto bound=CladeRecBound::make(x.tree,*dtl);
        require(bool(bound),"Missing regenerated bound");
        SequenceLikelihood ordinary(x.data,x.model,true,true);
        const double incumbent=score_tree(x.tree,ordinary,dtl.get(),0.).objective+prior;
        require(incumbent!=previous,"Stale fitted rates");
        previous=incumbent;
        SprSequenceLikelihood batch(x.tree,patterns,x.model,0,8),exact(x.tree,patterns,x.model,0,8);
        SprCandidates ahead(x.tree),cursor(x.tree);
        Ranks ranked,reference;
        std::size_t dropped=0,protected_count=0;
        auto insert=[](Ranks& heaps,Rank entry) {
            for(unsigned k=0;k<3;++k) keep_candidate_score_prefix(heaps[k],entry,k,k?4:8);
        };
        for(auto begin:{std::size_t{0},seed}) {
            const auto count=begin?prefix-begin:seed;
            std::vector<SprMove> panel;
            require(SprClade::append(ahead,panel,count),"Interrupted panel");
            std::vector<double> floors(count,-INFINITY);
            SprClade screen{incumbent,prior};
            if(begin) {
                auto& ranks=screen.ranks.emplace();
                for(unsigned k=0;k<3;++k) ranks[k]=candidate_component(ranked[k].front().score,k);
                require(screen.floors(*bound,panel,floors),"Missing clade floors");
                SprClade::protect(floors,begin,nni,explore,fitted.begin(),fitted.end());
            }
            auto filtered=batch.filter(panel,floors);
            require(filtered && filtered->size()==count,"Short filtered panel");
            for(std::size_t j=0;j<count;++j) {
                const auto i=begin+j;
                require(cursor.next() && cursor.move().pruned==panel[j].pruned &&
                        cursor.move().target==panel[j].target,"Clade cursor mismatch");
                const auto m=cursor.move();
                const auto value=(*filtered)[j];
                if(fitted.contains(i) || std::ranges::find(explore,nni+i)!=explore.end()) {
                    require(floors[j]==-INFINITY && value,"Dropped fitted or exploratory ordinal");
                    ++protected_count;
                }
                JointScore score;
                score.sequence=exact.score(m.pruned,m.target).value();
                score.reconciliation=dtl->evaluate(cursor.view()).log_likelihood;
                score.parameter_prior=prior;
                score.update_objective();
                require(std::isfinite(score.sequence) && std::isfinite(score.reconciliation) &&
                        std::isfinite(score.objective),"Infeasible reference placement");
                if(value) require(same(*value,score.sequence),"Midpoint changed");
                else {
                    require(screen.ranks && std::isfinite(floors[j]) && score.sequence<floors[j] &&
                            score.objective<incumbent-1.e-6,"Missed contender or seed");
                    for(unsigned k=0;k<3;++k)
                        require(candidate_component(score,k)<(*screen.ranks)[k]-1.e-6,"Missed rank or tie");
                    ++dropped;
                }
                if(fitted.contains(i)) {
                    auto tree=cursor.tree();
                    tree.nodes[m.pruned].length=fitted.at(i);
                    score.sequence=ordinary.evaluate(tree);
                } else if(score.objective>=incumbent-1.e-6) score.sequence=ordinary.evaluate(cursor.view());
                score.update_objective();
                insert(reference,{i,score});
                if(value) insert(ranked,{i,score});
            }
        }
        require(dropped && protected_count==6,"Missing ranked drops or replay protections");
        for(unsigned k=0;k<3;++k) {
            auto by_id=[](const Rank& a,const Rank& b){return a.ordinal<b.ordinal;};
            std::sort(reference[k].begin(),reference[k].end(),by_id);
            std::sort(ranked[k].begin(),ranked[k].end(),by_id);
            require(ranked[k].size()==(k?4u:8u),"Short heap");
            for(std::size_t j=0;j<ranked[k].size();++j)
                require(ranked[k][j].ordinal==reference[k][j].ordinal,"Lost ranked position");
        }
    }
}

double after_drop() {
    const auto& counters=TimingSession::current()->counters();
    return counters[static_cast<std::size_t>(TimingCounter::spr_dominated_bounds)]?601.:0.;
}

void activated_screen() {
    Fixture x(8192);
    constexpr std::size_t width=150000;
    require(!SprClade::supported(x.tree,x.model,width-1) && SprClade::supported(x.tree,x.model,width),
            "Wrong clade panel admission");
    auto extreme=x.model;
    extreme.weights[0]=1.e-300;
    require(!SprClade::supported(x.tree,extreme,width),"Extreme weight admitted");
    extreme=x.model;
    extreme.rates[0]=1.e-300;
    require(!SprClade::supported(x.tree,extreme,width),"Extreme rate admitted");
    extreme=x.model;
    extreme.q[1]=1.e-300;
    require(!SprClade::supported(x.tree,extreme,width),"Extreme generator admitted");
    const auto nni=NniCandidates(x.tree).size().value();
    auto run=[&](unsigned workers,std::size_t count,bool active,CpuBudget::Clock clock=monotonic_seconds) {
        auto options=x.options;
        options.spr_scoring_workers=workers;
        options.max_evaluations=1+nni+count;
        SequenceLikelihood seq(x.data,x.model,true,true,0,nullptr,8);
        seq.set_model_fit_workers(8);
        UndatedDtl dtl(x.species,x.quality,x.mapping,x.rates);
        TimingSession timing(true);
        CpuBudget timer({},process_cpu_seconds,600.,clock);
        const auto result=search_nni(x.tree,seq,&dtl,0.,options);
        const auto completed=result.evaluations-1-nni;
        const auto drops=timing.counters()[static_cast<std::size_t>(TimingCounter::spr_dominated_bounds)];
        require(result.spr_scoring_workers_used<=workers && generated()==completed+1 &&
                result.topology_candidates==nni+generated() && result.budget_exhausted &&
                !result.completed_neighborhoods,"Incorrect clade accounting");
        if(clock==monotonic_seconds) {
            require(completed==count && result.stop_reason=="max-evaluations","Short clade prefix");
            require(active?(drops && drops<count):!drops,"Unexpected clade dispatch");
            if(!active && workers==8)
                require(timing.counters()[static_cast<std::size_t>(TimingCounter::dtl_backends_completed)]==4,
                        "Lost four-way boundary fallback");
        } else {
            require(result.stop_reason=="max-wall-seconds" &&
                    (clock==during_fill?(!completed && !drops):(drops && completed<count)),
                    "Speculative clade rows charged after stop");
        }
        return result;
    };
    // Seven workers use ordinary exact midpoint and reconciliation scoring.
    // The eighth enables the production screen, with no dispatch override.
    const auto exact=run(7,width,false);
    compare(exact,run(8,width,true));
    require(exact.spr_moves==1 && exact.score.objective>exact.starting_objective,"No SPR winner");
    compare(run(7,0,false),run(8,width,true,during_fill));
    const auto stopped=run(8,width,true,after_drop);
    compare(run(7,stopped.evaluations-1-nni,false),stopped);
    compare(run(7,width-1,false),run(8,width-1,false));
    auto& edge=x.tree.nodes.at(postorder(x.tree).front());
    edge.length=1.e-300;
    require(!SprClade::supported(x.tree,x.model,width),"Underflowing midpoint admitted");
    edge.length=0.;
    compare(run(7,width,false),run(8,width,false));
}

}

int main() try {
    Fixture x;
    admission(x);
    clade_guards(x);
    clade_replay(x);
    activated_screen();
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
    std::cout<<"SPR worker limits, 60000 midpoints, clade screening, fitted replay, rechecks, budgets and zero branches passed\n";
    return 0;
} catch(const std::exception& e) {
    std::cerr<<e.what()<<'\n';
    return 1;
}
