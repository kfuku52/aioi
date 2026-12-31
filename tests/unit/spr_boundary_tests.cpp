#include "spr_boundary.hpp"
#include "native_lg_conflicts.hpp"
#include "spr_panel_probe.hpp"
#include "aioi/detail/dtl_graft.hpp"
#include "aioi/detail/free_rate_line.hpp"
#include "aioi/detail/spr_dtl_neighborhood.hpp"
#include "spr_clade.hpp"
#include "clade_hierarchy.hpp"
#include "aioi/detail/candidate_selection.hpp"
#include <bit>
#include <cmath>
#include <initializer_list>
#include <iostream>
#include <iterator>
#include <random>
#include <new>
#include <string_view>
#include <tuple>

namespace {
using namespace aioi;
using namespace aioi::detail;
using panel_test::Probe;

void require(bool condition,const char* why) {
    if(!condition) throw std::runtime_error(why);
}

bool same(double a,double b) {
    return std::bit_cast<std::uint64_t>(a)==std::bit_cast<std::uint64_t>(b);
}

void protein_projections() {
    std::array<std::array<double,400>,4> matrix{};
    std::array<double,80> input{},actual{};
    std::mt19937_64 random(8921);
    // Include every single observed state and mixtures with low bits
    // that depend on the order of the twenty additions.
    for(unsigned trial=0;trial<36;++trial) {
        for(unsigned k=0;k<4;++k) {
            for(double& x:matrix[k]) x=static_cast<double>(random()>>11)*0x1p-53;
            for(unsigned j=0;j<20;++j)
                input[k*20+j]=trial<20?double(j==trial):std::ldexp(1.,-static_cast<int>(random()%60));
        }
        require(probe_protein_projection(matrix,input,actual)==-27,"Changed protein projection scale");
        for(unsigned k=0;k<4;++k) for(unsigned i=0;i<20;++i) {
            double expected=0.;
            for(unsigned j=0;j<20;++j) expected+=matrix[k][j*20+i]*input[k*20+j];
            require(same(expected,actual[k*20+i]),"Changed ordered protein projection");
        }
    }
}

template<unsigned States>
void spr_products() {
    constexpr unsigned count=4*States;
    // Put the maximum in every lane, including the last rate class.
    // Check both sides of the rescale threshold and a factor too large
    // to represent directly. The scalar reference scales entry by entry.
    const double tiny=std::numeric_limits<double>::denorm_min();
    for(double peak:{0.,tiny,0x1p-1025,0x1p-1024,0x1p-1022,1e-190,
                     std::nextafter(1e-65,0.),1e-65,0.125,1.}) {
        for(unsigned hot=0;hot<count;++hot) {
            std::array<double,count> a{},b{},expected{},actual{};
            for(unsigned j=0;j<count;++j) {
                a[j]=j==hot?peak:j%7==0?-0.:j%11==0?std::min(peak,tiny):peak;
                b[j]=j==hot?1.:static_cast<double>(j+1)/128.;
                expected[j]=a[j]*b[j];
            }
            int shift=0;
            if(peak>0. && peak<1e-65) std::frexp(peak,&shift);
            require(probe_spr_product<States>(a,b,actual)==-55+shift,"Wrong SPR product scale");
            for(unsigned j=0;j<count;++j)
                require(same(actual[j],std::ldexp(expected[j],-shift)),"Changed SPR product bits");
        }
    }
}

std::string balanced(unsigned i,unsigned count) {
    if(count==1) return "g"+std::to_string(i);
    return "("+balanced(i,count/2)+","+balanced(i+count/2,count-count/2)+")";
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

void check_ranked(Ranks& ranked,std::vector<Rank>& reference,bool require_tie=false) {
    for(unsigned k=0;k<3;++k) {
        // Independent successive stable sorts of the entire unfiltered stream.
        std::stable_sort(reference.begin(),reference.end(),[k](const Rank& a,const Rank& b) {
            return candidate_component(a.score,k)>candidate_component(b.score,k);
        });
        std::sort(ranked[k].begin(),ranked[k].end(),[k](const Rank& a,const Rank& b) {
            return candidate_score_precedes(a.score,a.ordinal,b.score,b.ordinal,k);
        });
        require(ranked[k].size()==(k?4u:8u),"Short heap");
        if(require_tie && k==2) require(reference[3].score.reconciliation==reference[4].score.reconciliation,
                                        "Missing binding reconciliation tie");
        for(std::size_t j=0;j<ranked[k].size();++j)
            require(ranked[k][j].ordinal==reference[j].ordinal &&
                    same(ranked[k][j].score.sequence,reference[j].score.sequence) &&
                    same(ranked[k][j].score.reconciliation,reference[j].score.reconciliation) &&
                    same(ranked[k][j].score.objective,reference[j].score.objective),"Lost ranked position");
    }
}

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

void native_lg_controls() {
    Fixture x(1024);
    x.data.datatype=Datatype::aa;
    x.data.sites=x.data.columns=1;
    for(auto& [label,row]:x.data.masks) row={label=="g0"?1u:2u};
    auto& tree=x.tree;
    auto tips=postorder(tree);
    std::erase_if(tips,[&](NodeId id){return !tree.nodes[id].leaf();});
    const auto u=tips[0],v=tips[4];
    tree.nodes[u].length=tree.nodes[v].length=0.;
    SubstitutionParameters params;
    params.free_rate_rates={0.,.25,1.,2.75};
    params.free_rate_weights={.25,.25,.25,.25};
    const auto model=make_substitution(parse_model("LG+R4",Datatype::aa),Datatype::aa,params);
    SequenceLikelihood native(x.data,model,true,true);
    auto patterns=native.compressed_patterns();
    const SprMove move{u,v};
    auto graft=tree;
    apply_spr(graft,move);
    const auto proof=[&] {return native_lg_conflict(tree,graft,patterns,move);};
    require(native.backend()=="aioi-native-double-shared" && model.rates.front()==0. &&
            std::isfinite(native.evaluate(tree)) && native.evaluate(graft)==-INFINITY &&
            can_check_native_lg_conflict(-INFINITY,-1.) && proof(),"Missing native LG contradiction");
    for(double value:{NAN,INFINITY,-1.f})
        require(!can_check_native_lg_conflict(value,-1.),"Invalid midpoint certified");
    for(double value:{NAN,INFINITY,-INFINITY})
        require(!can_check_native_lg_conflict(-INFINITY,value),"Protected floor certified");
    for(double value:{NAN,INFINITY,-1.f,0.f}) {
        patterns.weights[0]=value;
        require(!proof(),"Invalid weight supplied a contradiction");
    }
    patterns.weights[0]=1.;
    graft.nodes[u].length=.075;
    require(!proof() && std::isfinite(native.evaluate(graft)),"Refitted stem certified");
    graft.nodes[u].length.reset();
    require(!proof() && std::isfinite(native.evaluate(graft)),"Implicit stem certified");
    tree.nodes[v].length=std::numeric_limits<double>::denorm_min();
    graft=tree;
    apply_spr(graft,move);
    require(graft.nodes[v].length==0. && !proof(),"Rounded target split certified");

    // The product of two tiny positive transitions can vanish numerically.
    const SprMove tiny{u,*tree.nodes[tips[8]].parent};
    tree.nodes[v].length=.075;
    tree.nodes[tiny.target].length=0.;
    tree.nodes[tips[8]].length=tree.nodes[tips[9]].length=1.e-200;
    graft=tree;
    apply_spr(graft,tiny);
    require(std::isfinite(native.evaluate(tree)) && native.evaluate(graft)==-INFINITY &&
            !native_lg_conflict(tree,graft,patterns,tiny),"Underflow certified");
    graft.nodes[tips[8]].length=graft.nodes[tips[9]].length=1.e-120;
    require(std::isfinite(native.evaluate(graft)),"Underflow control did not recover");

    // The only incompatible tip is u, across the fused edge. Simulate
    // flushing either subnormal summand without changing the CPU mode.
    const SprMove fused{tips[1],tips[2]};
    const auto parent=*tree.nodes[u].parent;
    for(auto id:{fused.pruned,fused.target,parent,*tree.nodes[fused.target].parent})
        tree.nodes[id].length=0.;
    graft=tree;
    apply_spr(graft,fused);
    require(native_lg_conflict(tree,graft,patterns,fused),"Missed exact fused zero");
    for(auto id:{parent,u}) {
        tree.nodes[id].length=std::numeric_limits<double>::denorm_min();
        require(!native_lg_conflict(tree,graft,patterns,fused),"Flushed fused edge certified");
        tree.nodes[id].length=0.;
    }
}

// Both budgets fund a large ML panel. Only the full-neighborhood budget
// builds rank heaps, so its entire first panel has protected (-inf) floors.
void native_lg_panel(Fixture x) {
    x.options.optimize_branches=true;
    x.options.spr_scoring_workers=4;
    x.data.datatype=Datatype::aa;
    x.data.sites=x.data.columns=128;
    // Only the first cherry differs. ML fits its incoming branch, leaving
    // the cut tip and the first twelve targets connected by exact zeros.
    for(auto& node:x.tree.nodes) if(node.parent) node.length=0.;
    for(auto& node:x.tree.nodes) if(node.leaf()) {
        const auto i=std::stoul(node.label.substr(1));
        if(!i) x.tree.nodes[*node.parent].length=.075;
        auto& row=x.data.masks.at(node.label);
        row.resize(x.data.sites);
        for(std::size_t j=0;j<row.size();++j)
            row[j]=(i+j)%151==0 ? 0xfffffu : 1u<<((j+(i<2 && j%4==0))%20);
    }
    const auto lg=parse_model("LG+R4",Datatype::aa);
    const auto nni=NniCandidates(x.tree).size().value();
    constexpr std::size_t count=12;
    auto run=[&](const Substitution& model,bool ranked,std::size_t rechecks,const FreeRateLine* line=nullptr) {
        x.options.max_evaluations=ranked?100'000'000:2'000'000;
        SequenceLikelihood seq(x.data,model,true,true);
        require(seq.backend()=="aioi-native-double-shared" && seq.pattern_count()==128,"Wrong LG panel fixture");
        UndatedDtl dtl(x.species,x.quality,x.mapping,{.14,.008,.023});
        TimingSession timing(true);
        // Ignore lookahead generation. After the first completed fill only
        // the readout cursor advances, on the coordinator thread.
        static std::uint64_t first,before;
        first=0;
        CpuBudget stop({},process_cpu_seconds,1.,[] {
            const auto& phases=TimingSession::current()->phases();
            if(!phases[static_cast<std::size_t>(TimingPhase::spr_midpoint_scoring)].calls) return 0.;
            if(!first) {
                first=generated();
                before=phases[static_cast<std::size_t>(TimingPhase::sequence_evaluate)].calls;
            }
            return generated()-first>=count?2.:0.;
        });
        SearchModel search{seq,&dtl,0.,{},{}};
        search.free_rate_line=line;
        auto result=search_joint(x.tree,search,x.options);
        require(first>=160'000 && result.budget_exhausted && result.stop_reason=="max-wall-seconds" && result.branch_updates &&
                result.topology_candidates==nni+count+1 && !result.completed_neighborhoods &&
                !timing.counters()[static_cast<std::size_t>(TimingCounter::spr_dominated_bounds)],
                "Wrong ML panel prefix");
        require(timing.phases()[static_cast<std::size_t>(TimingPhase::spr_generation)].calls<first/8,
                "LG lookahead reverted to advancing one candidate at a time");
        const auto calls=timing.phases()[static_cast<std::size_t>(TimingPhase::sequence_evaluate)].calls;
        std::cout<<"LG ML panel ranked="<<ranked<<" zero="<<(model.rates.front()==0.)<<" known="<<(line!=nullptr)
                 <<" whole="<<calls<<" rechecks="<<calls-before<<" charged="<<result.evaluations<<'\n';
        require(calls-before==rechecks,"Wrong whole sequence rechecks on ML panel");
        return result;
    };
    const auto model=make_substitution(lg,Datatype::aa);
    const auto protected_result=run(model,true,count);
    compare(protected_result,run(model,false,0));

    // These two models have identical stored mixtures. A zero rate alone
    // cannot distinguish an invariant class from a genuine FreeRate class.
    SubstitutionParameters params;
    params.invariant_fraction=.5;
    params.free_rate_rates={.5,1.,2.};
    params.free_rate_weights={.5,.25,.25};
    const auto invariant=make_substitution(parse_model("LG+R3+I",Datatype::aa),Datatype::aa,params);
    const auto baseline=run(invariant,false,count);
    params.free_rate_rates={0.,1.,2.,4.};
    params.free_rate_weights={.5,.25,.125,.125};
    const FreeRateLine line{lg,params};
    const auto zero=make_substitution(lg,Datatype::aa,params);
    require(invariant.free_rate && invariant.rates==zero.rates && invariant.weights==zero.weights,
            "LG model ambiguity control changed");
    compare(baseline,run(zero,false,0,&line));
}

// A local single-move pass has no rank screen. Exact zero conflicts
// alone can avoid a second likelihood traversal after the midpoint.
void single_dna_conflicts() {
    Fixture x(512);
    for(unsigned i=0;i<512;++i) x.mapping.at("g"+std::to_string(i))="g"+std::to_string(i%32);
    for(NodeId id=0;id<x.tree.nodes.size();++id)
        if(x.tree.nodes[id].parent && id%3==0) x.tree.nodes[id].length=1.e-6;
    x.data.sites=x.data.columns=10;
    std::mt19937 rng(57);
    for(auto& [label,row]:x.data.masks) {
        row.resize(x.data.sites);
        for(auto& mask:row) mask=rng()%5<2 ? (1u<<(rng()%4)) : 15u;
    }
    auto run=[&](unsigned workers) {
        auto options=x.options;
        options.spr_scoring_workers=workers;
        options.optimize_branches=true;
        options.spr_adaptive_fitting=options.spr_expand_on_stall=true;
        options.nni_batching=options.spr_batching=false;
        options.branch_iterations=2;
        options.max_evaluations=100000;
        UndatedDtl dtl(x.species,x.quality,x.mapping,{.1,.03,.2});
        SequenceLikelihood seq(x.data,x.model);
        SearchModel model{seq,&dtl,0.,{},{}};
        model.fit_sequence_parameters=[](const auto&,auto&,auto&,auto){return true;};
        TimingSession timing(true);
        auto result=search_joint(x.tree,model,options);
        const auto conflicts=timing.counters()[static_cast<std::size_t>(TimingCounter::spr_impossible_sequences)];
        require((conflicts>0)==(workers==8) && result.stop_reason=="max-rounds" &&
                !timing.counters()[static_cast<std::size_t>(TimingCounter::spr_dominated_bounds)],
                "Single DNA conflict dispatch or budget changed");
        return result;
    };
    compare(run(7),run(8));
}

void medium_x1_ranks(const Fixture& x) {
    constexpr double eta=.15;
    // Without transfer or stem duplications, some crossings of the
    // species root are impossible even with a positive X1 mixture.
    std::vector<double> weights(x.species.nodes.size(),1.);
    if(x.rates.transfer==0.) weights[x.species.root]=0.;
    UndatedDtl dtl(x.species,x.quality,x.mapping,x.rates,"uniform",true,true,true,
                   RecipientAggregation::explicit_sum,ReferenceSolve::scalar,
                   OptimizedRecipients::positive_exceptions,weights);
    if(x.rates.transfer==0.) {
        const auto admitted=DtlGraftLikelihood::supports_zero_transfer_screen;
        require(!SprDtlNeighborhood::supports(dtl) && admitted(dtl) &&
                !admitted(*dtl.with_parameters({.10,0.,0.})) &&
                !admitted(UndatedDtl(x.species,x.quality,x.mapping,x.rates,"uniform",true,false)) &&
                !admitted(UndatedDtl(x.species,x.quality,x.mapping,x.rates,"uniform",true,true,false)) &&
                !admitted(UndatedDtl(x.species,x.quality,x.mapping,x.rates,"uniform",true,true,true,
                    RecipientAggregation::explicit_sum,ReferenceSolve::scalar,
                    OptimizedRecipients::positive_exceptions,OptimizedSolve::legacy)),
                "Wrong zero-transfer graft screen admission");
    }
    auto grafts=DtlGraftLikelihood::make(dtl,x.tree,8,0,DtlGraftLikelihood::default_workspace_bytes,eta);
    SequenceLikelihood ordinary(x.data,x.model);
    const auto incumbent=score_tree(x.tree,ordinary,&dtl,eta).objective;
    const auto& patterns=ordinary.compressed_patterns();
    SprSequenceLikelihood dense(x.tree,patterns,x.model,0,8),bounded(x.tree,patterns,x.model,0,8);
    require(grafts && std::isfinite(incumbent) && bounded.enable_medium_screen(),"Missing guarded medium DNA scorer");
    SprCandidates cursor(x.tree);
    const auto total=cursor.unrestricted_size().value(),nni=NniCandidates(x.tree).size().value();
    std::array<std::size_t,4> explore{};
    for(std::size_t i=0;i<explore.size();++i) explore[i]=i*(total+nni)/4;
    const std::map<std::size_t,double> fitted;
    Ranks ranked;
    std::vector<Rank> reference;
    std::size_t next=0,dropped=0,contenders=0,impossible=0;
    // Seed all three heaps, cross an exploratory ordinal and finish with
    // one target on the last cut. Score every sampled placement both ways.
    auto check=[&](std::size_t start,std::size_t count) {
        require(cursor.skip_deferred(start-next)==start-next,"Short DNA rank cursor");
        auto ahead=cursor;
        std::vector<SprMove> panel;
        require(SprClade::append(ahead,panel,count),"Short DNA rank panel");
        SprClade screen{incumbent,0.};
        if(start) screen.ranks=std::array{ranked[0].front().score.objective,
            ranked[1].front().score.sequence,ranked[2].front().score.reconciliation};
        std::vector<double> floors(count,-INFINITY),reconciliation(count);
        for(std::size_t j=0;j<count;++j) {
            const auto m=panel[j];
            reconciliation[j]=grafts->score(m.pruned,m.target,total-start-j).value().log_likelihood;
            if(start) floors[j]=screen.floor(reconciliation[j]);
        }
        SprClade::protect(floors,start,nni,explore,fitted.begin(),fitted.end());
        const auto values=bounded.filter(panel,floors).value();
        require(values.size()==count,"Short DNA rank readout");
        for(std::size_t j=0;j<count;++j) {
            const auto i=start+j;
            require(cursor.next() && cursor.move().pruned==panel[j].pruned &&
                    cursor.move().target==panel[j].target,"DNA rank cursor drift");
            const auto m=cursor.move();
            JointScore score;
            score.sequence=dense.score(m.pruned,m.target,total-i).value();
            score.reconciliation=reconciliation[j];
            score.update_objective();
            if(score.reconciliation==-INFINITY) {
                require(x.rates.transfer==0. && std::isfinite(score.sequence) && floors[j]==-INFINITY && values[j] &&
                        dtl.evaluate(cursor.view(),eta).log_likelihood==-INFINITY,
                        "Lost impossible DNA graft before ordinary reconciliation");
                if(start) ++impossible;
            } else require(std::isfinite(score.objective),"Nonfinite DNA reference");
            if(values[j]) require(same(*values[j],score.sequence),"Changed DNA midpoint bits");
            else {
                require(screen.ranks && std::ranges::find(explore,i+nni)==explore.end() && score.sequence<floors[j] &&
                        score.objective<incumbent-1.e-6,"Lost exploratory or greedy SPR");
                for(unsigned k=0;k<3;++k)
                    require(candidate_component(score,k)<(*screen.ranks)[k]-1.e-6,"Lost DNA rank or tie");
                ++dropped;
            }
            if(score.objective>=incumbent-1.e-6) {
                score.sequence=ordinary.evaluate(cursor.view());
                score.reconciliation=dtl.evaluate(cursor.view(),eta).log_likelihood;
                score.update_objective();
                ++contenders;
            }
            reference.push_back({i,score});
            if(values[j]) for(unsigned k=0;k<3;++k)
                keep_candidate_score_prefix(ranked[k],reference.back(),k,k?4:8);
        }
        next=start+count;
    };
    check(0,8192);
    check(explore[1]-nni-1024,8192);
    check(total-1,1);
    require(dropped && contenders && !cursor.next(),"Incomplete medium DNA rank coverage");
    if(x.rates.transfer==0.) require(impossible,"Missing impossible graft in ranked panel");
    check_ranked(ranked,reference);
}

void medium_x1_search(double transfer=.008) {
    Fixture x(400);
    x.species=parse_newick(balanced(0,24)+";",true);
    x.quality.species.clear();
    for(const auto& label:x.species.leaf_labels()) x.quality.species[label].detection=.97;
    x.rates={.10,transfer,.023};
    std::mt19937 rng(173);
    x.data.sites=x.data.columns=193;
    for(unsigned i=0;i<400;++i) {
        const auto label="g"+std::to_string(i);
        x.mapping[label]="g"+std::to_string(i*24/400);
        auto& row=x.data.masks.at(label);
        row.resize(x.data.sites);
        for(auto& mask:row) mask=1u<<(rng()%4);
    }
    medium_x1_ranks(x);

    // Repeated observations within species produce zero edges, tied
    // placements and greedy additions. The last block contains one site.
    x.data.sites=x.data.columns=65;
    rng.seed(173);
    for(unsigned i=0;i<400;++i) {
        auto& row=x.data.masks.at("g"+std::to_string(i));
        row.resize(x.data.sites);
        for(unsigned j=0;j<row.size();++j) row[j]=rng()%4==0?15u:1u<<(i*24/400==j%24);
    }
    auto run=[&](Probe::Fault fault) {
        const auto spec=parse_model("GTR+R4",Datatype::dna);
        SubstitutionParameters parameters;
        const FreeRateLine line{spec,parameters};
        SequenceLikelihood seq(x.data,x.model);
        UndatedDtl dtl(x.species,x.quality,x.mapping,x.rates);
        SearchModel model{seq,&dtl,.15,{},{}};
        model.free_rate_line=&line;
        model.fit_sequence_parameters=[](const auto&,auto&,auto&,auto){return true;};
        auto options=x.options;
        options.optimize_branches=options.spr_batching=true;
        options.spr_expand_on_stall=options.spr_adaptive_fitting=true;
        options.nni_batching=false;
        options.candidate_refinements=2;
        options.branch_iterations=1;
        options.max_rounds=7;
        options.max_evaluations=1'000'000;
        TimingSession timing(true);
        Probe probe(fault,x.tree.nodes.size(),seq.pattern_count());
        auto result=search_joint(x.tree,model,options);
        const auto count=[&](TimingCounter k){return timing.counters()[static_cast<std::size_t>(k)];};
        const auto drops=count(TimingCounter::spr_dominated_bounds);
        const auto group=[](const std::string& step){return step.find("\"spr-batch\"")!=std::string::npos;};
        require(probe.denied==(fault!=Probe::none) && (drops>0)==(fault==Probe::none) && result.completed_neighborhoods &&
                result.spr_scoring_workers_used==8 && std::ranges::any_of(result.trace,group) &&
                count(TimingCounter::dtl_graft_scores) && count(TimingCounter::spr_impossible_sequences),
                "Missing grouped X1 DNA scan, pruning or allocation fallback");
        return std::tuple{std::move(result),generated(),count(TimingCounter::dtl_graft_scores),
                          count(TimingCounter::spr_impossible_sequences)};
    };
    // Denying the scale table keeps the original full list. A thread
    // failure occurs later, after the seed panel has already scored grafts.
    const auto [full,placements,grafts,conflicts]=run(Probe::scales);
    for(auto fault:{Probe::none,Probe::threads}) {
        const auto [bounded,charged,scored,zeros]=run(fault);
        compare(full,bounded);
        require(placements==charged && grafts==scored && conflicts==zeros &&
                full.stop_reason==bounded.stop_reason && full.budget_exhausted==bounded.budget_exhausted &&
                full.branch_updates==bounded.branch_updates && full.rescue_candidates==bounded.rescue_candidates &&
                full.completed_rounds==bounded.completed_rounds,"Grouped X1 DNA accounting changed");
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
    const auto fixed=floors;
    const auto upper=bound->stem_upper(cut,stem);
    require(joint.floors(*bound,moves,floors,{},true) && std::isfinite(upper) &&
            floors[2]==joint.floor(upper) && floors[0]==fixed[0] && floors[1]==fixed[1],
            "LG gap changed more than the stem");
    for(auto endpoint:{cut,stem}) {
        std::vector<unsigned char> protected_edges(order.size());
        protected_edges[endpoint]=1;
        require(joint.floors(*bound,moves,floors,protected_edges,true) && floors[2]==-INFINITY,
                "LG stem ignored a protected endpoint");
    }
    moves[2]={cut,*x.tree.nodes[cut].parent};
    require(joint.floors(*bound,moves,floors,{},true) && floors[2]==-INFINITY,
            "LG stem admitted a cut ancestor");
}

void lg_stems(const Fixture& x,std::span<const SprMove> panel) {
    // Map a distant target tip to the cut species so an interior placement
    // beats the stem. The whole-clade envelope must then be strictly looser.
    const auto [cut,stem]=panel.back();
    auto mapping=x.mapping;
    mapping.at(x.tree.nodes[panel.front().target].label)=mapping.at(x.tree.nodes[cut].label);
    const UndatedDtl model(x.species,x.quality,mapping,x.rates);
    auto bound=CladeRecBound::make(x.tree,model);
    require(bool(bound),"Missing LG bound");
    auto graft=x.tree;
    apply_spr(graft,panel.back());
    const double exact=model.evaluate(graft).log_likelihood;
    const double upper=bound->stem_upper(cut,stem);
    require(std::isfinite(exact) && exact<=upper && upper<bound->upper(cut,stem),
            "Unsafe or nonspecific LG stem bound");
    SprClade lg{exact-100.,-.125};
    std::vector<double> fixed,floors;
    require(lg.floors(*bound,panel,fixed) && fixed.back()==-INFINITY &&
            lg.floors(*bound,panel,floors,{},true) && floors.back()==lg.floor(upper) &&
            std::equal(fixed.begin(),fixed.end()-1,floors.begin()),"LG stem changed child floors");
    lg.ranks=std::array{lg.incumbent,-110.,upper+5.e-7};
    require(lg.floors(*bound,panel,floors,{},true) && floors.back()==-INFINITY,
            "LG stem screened a near-tied reconciliation");
}

void clade_hierarchy(const Fixture& x) {
    const UndatedDtl model(x.species,x.quality,x.mapping,x.rates);
    auto bound=CladeRecBound::make(x.tree,model);
    require(bool(bound),"Missing hierarchy bound");
    const auto order=postorder(x.tree);
    const auto cut=order.front();
    const auto stem=std::ranges::find_if(order,[&](NodeId v){
        return bound->subtree(v).size()==127 && bound->eligible(cut,v);
    });
    require(stem!=order.end(),"Missing disjoint 64-tip clade");
    std::vector<SprMove> panel;
    for(auto v:bound->subtree(*stem)) panel.push_back({cut,v});
    lg_stems(x,panel);
    const double upper=bound->upper(cut,*stem);
    SprClade screen{upper-100.,-.125};
    screen.ranks=std::array{upper-105.,-110.,upper+1.};
    std::vector<double> fixed,floors;
    CladeHierarchy capped;
    require(screen.floors(*bound,panel,fixed) && fixed.back()==-INFINITY &&
            CladeHierarchy{}.floors(screen,*bound,panel,floors,[](auto...){},true) &&
            floors==fixed,"Hierarchy changed the fixed partition");
    require(capped.floors(screen,*bound,panel,floors) && capped.broad==1 &&
            capped.capped==panel.size() && std::isfinite(floors.back()) &&
            std::ranges::all_of(floors,[&](double f){return f==screen.floor(upper);}),
            "Sequence cap failed to cover the complete outer interval");
    panel.front().pruned=order[1];
    require(CladeHierarchy{}.floors(screen,*bound,panel,floors) && floors.back()==-INFINITY,
            "Outer bound crossed a cut change");
    panel.front().pruned=cut;

    // When the joint rank binds, keep the outer stem and tighten both interiors.
    (*screen.ranks)[1]=-20.;
    require(screen.floors(*bound,panel,fixed) && CladeHierarchy{}.floors(screen,*bound,panel,floors) &&
            floors.back()==screen.floor(upper) && floors.front()>floors.back() &&
            std::equal(fixed.begin(),fixed.end()-1,floors.begin()),"Lost a stronger inner floor");

    // Tie the 63-edge parent's R rank. Only its two 31-edge children can close.
    const auto half=std::span<const SprMove>(panel).first(63);
    (*screen.ranks)[2]=bound->upper(cut,half.back().target);
    CladeHierarchy split;
    require(split.floors(screen,*bound,half,floors) && split.probes==2 && split.opened==62 &&
            floors.back()==-INFINITY,"Child bound leaked onto the tied parent stem");
    for(std::size_t i=0;i+1<half.size();++i) {
        auto tree=x.tree;
        apply_spr(tree,half[i]);
        const double exact=model.evaluate(tree).log_likelihood;
        require(std::isfinite(floors[i]) && floors[i]<=screen.floor(exact),
                "Child floor exceeds the exact placement threshold");
    }
    static double now;
    now=0.;
    CpuBudget wall({},process_cpu_seconds,1.,[](){return now;});
    CladeHierarchy cancelled;
    require(!cancelled.floors(screen,*bound,half,floors,[](auto...){now=2.;}) &&
            !cancelled.probes && CpuBudget::expired(),"Ignored deadline before subdivision");
}

// Replay real ranked panels with a new rate generation and branch-fitted
// trees. Compare *every* rejection with a separate unfiltered cursor and
// *every* retained midpoint with its ordinary score.
void clade_replay(const Fixture& x,bool ranges=false) {
    const UndatedDtl initial(x.species,x.quality,x.mapping,x.rates);
    const auto patterns=compress_patterns(x.data);
    constexpr std::size_t seed=1024;
    const auto mask=SprClade::protected_edges(x.tree);
    const auto nni=NniCandidates(x.tree).size().value();
    const std::array<std::size_t,4> explore{0,nni+seed,nni+9000,nni+prefix-1};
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
        SprScoringActivity activity;
        SprSequenceLikelihood batch(x.tree,patterns,x.model,0,8,&activity),exact(x.tree,patterns,x.model,0,8);
        const bool high=std::ranges::max(x.model.rates)>100.;
        if(high) require(SprClade::supported(x.tree,x.model,150000,&batch),"High-rate replay excluded");
        SprCandidates ahead(x.tree),cursor(x.tree);
        Ranks ranked;
        std::vector<Rank> reference;
        std::size_t dropped=0,protected_count=0,affected=0;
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
                require(high ? CladeHierarchy{}.floors(screen,*bound,panel,floors)
                             : screen.floors(*bound,panel,floors,mask),"Missing clade floors");
                SprClade::protect(floors,begin,nni,explore,fitted.begin(),fitted.end());
            }
            std::optional<SprSequenceLikelihood::Filtered> filtered;
            if(begin && ranges) {
                auto look=cursor;
                SprIntervals compact;
                std::vector<std::size_t> required;
                for(auto i:explore) if(i>=nni+begin) required.push_back(i-nni-begin);
                for(auto [i,length]:fitted) required.push_back(i-begin);
                require(screen.intervals(look,*bound,x.tree.root,count,compact,required) &&
                        batch.filter_intervals(compact),"Missing interval readout");
                const auto order=postorder(x.tree);
                std::size_t pos=0;
                for(auto run:compact.runs) {
                    require(run.offset==pos,"Wrong interval offset");
                    for(auto j=run.first;j<run.last;++j,++pos) {
                        require(panel.at(pos).pruned==run.cut && panel[pos].target==order[j],"Interval drift");
                        floors[pos]=run.floor;
                    }
                }
                require(pos==count,"Incomplete interval coverage");
                filtered.emplace(count);
                for(auto hit:compact.hits) {
                    require(panel.at(hit.offset).target==hit.target && panel[hit.offset].pruned==hit.cut &&
                            !filtered->at(hit.offset),"Interval survivor drift");
                    (*filtered)[hit.offset]=hit.score;
                }
            } else filtered=batch.filter(panel,floors);
            require(filtered && filtered->size()==count,"Short filtered panel");
            for(std::size_t j=0;j<count;++j) {
                const auto i=begin+j;
                require(cursor.next() && cursor.move().pruned==panel[j].pruned &&
                        cursor.move().target==panel[j].target,"Clade cursor mismatch");
                const auto m=cursor.move();
                const auto value=(*filtered)[j];
                if(begin && !mask.empty() && (mask[m.pruned] || mask[m.target])) {
                    require(floors[j]==-INFINITY && value,"Exposed a zero-edge placement");
                    ++affected;
                }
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
                reference.push_back({i,score});
                if(value) insert(ranked,{i,score});
            }
        }
        require(dropped && protected_count==6 && (mask.empty() || affected),
                "Missing ranked drops or replay protections");
        check_ranked(ranked,reference,high);
    }
}

double after_drop() {
    const auto& counters=TimingSession::current()->counters();
    return counters[static_cast<std::size_t>(TimingCounter::spr_dominated_bounds)]?601.:0.;
}

void zero_guards(Fixture& x) {
    auto& tree=x.tree;
    auto tips=postorder(tree);
    std::erase_if(tips,[&](auto id){return !tree.nodes[id].leaf();});
    const auto parent=[&](NodeId id){return *tree.nodes[id].parent;};
    const auto admitted=[&]{return SprClade::supported(tree,x.model,150000);};
    const auto first=tips[0],second=tips[16];
    tree.nodes[first].length=0.;
    tree.nodes[tips[1]].length=0.;
    require(!admitted(),"Zero sisters admitted");
    tree.nodes[tips[1]].length=.075;
    tree.nodes[second].length=0.;
    require(admitted(),"Separate zero tips rejected");
    // Only the last block conflicts. Even a floor above every finite
    // likelihood must return the impossible score for ordinary rechecking.
    auto patterns=compress_patterns(x.data);
    const auto index=[&](NodeId id) {
        return std::size_t(std::ranges::lower_bound(patterns.taxa,tree.nodes[id].label)-patterns.taxa.begin());
    };
    const auto a=index(first),b=index(second);
    for(auto& row:patterns.masks) row[a]=row[b]=1;
    patterns.masks.back()[b]=2;
    const std::array<SprMove,1> conflict{{{first,second}}};
    const std::array<double,1> high{0.};
    SprScoringActivity activity;
    {
        SprSequenceLikelihood batch(tree,patterns,x.model,0,8,&activity);
        const auto scores=batch.filter(conflict,high);
        require(scores && scores->front()==-INFINITY,"Lost nonfinite zero graft");
    }
    tree.nodes[first].length=.075;
    const std::array<SprMove,1> move{{{first,tips[100]}}};
    {
        // The length and generator pass the admission thresholds separately,
        // but together give a very small off-diagonal transition.
        auto short_edge=tree;
        short_edge.nodes[tips[256]].length=2.e-9;
        SubstitutionParameters params;
        params.exchangeabilities[0]=1.e-5;
        const auto model=make_substitution(parse_model("GTR+R4",Datatype::dna),Datatype::dna,params);
        require(SprClade::supported(short_edge,model,150000),"Missing small matrix test");
        SprSequenceLikelihood batch(short_edge,patterns,model,0,8,&activity);
        const auto exact=batch.score_selected(move);
        const auto scores=batch.filter(move,high);
        require(exact && std::isfinite(exact->front()) && scores && scores->front()==exact->front(),
                "Unsafe positive transition admitted");
    }
    // One half strongly favors slow categories and the other fast ones.
    // A finite midpoint still needs protection when the path margin fails.
    auto mixed=tree;
    for(auto& node:mixed.nodes) if(node.length!=0. && node.parent) node.length=.02;
    for(std::size_t i=0;i<tips.size()/2;++i) patterns.masks.back()[index(tips[i])]=1;
    {
        SprSequenceLikelihood batch(mixed,patterns,x.model,0,8,&activity);
        const auto exact=batch.score_selected(move);
        const auto scores=batch.filter(move,high);
        require(exact && std::isfinite(exact->front()) && scores && scores->front()==exact->front(),
                "Screened an uncertain rate mixture");
    }
    // Match the four isolated stem sizes of the fitted protein start.
    tree.nodes[second].length=.075;
    tree.nodes[tips[1024]].length=0.;
    const auto cherry=parent(tips[2048]);
    tree.nodes[cherry].length=0.;
    for(auto start:{3072u,4096u}) {
        const auto stem=parent(tips[start]);
        apply_spr(tree,{tips[start],parent(tips[start+4])});
        tree.nodes[stem].length=0.;
    }
    const auto mask=SprClade::protected_edges(tree);
    require(admitted() && mask.size()==tree.nodes.size() && !mask[first] &&
            mask[cherry] && mask[parent(cherry)] && mask[tips[2048]] && mask[parent(tips[2050])],
            "Missing suppression, fusion or graft protection");
    clade_replay(x);
}

// A cancelled table build must be retried from the source rows. The
// second panel changes the cuts and reuses only immutable certificates.
double interrupt_table() {
    static unsigned calls=0;
    return ++calls>3 ? 2. : 0.;
}

// Lossless X1 ranks even impossible reconciliations by sequence. No
// boundary activity or caller mask accompanies this independent workspace.
void lossless_lg(const Fixture& x,const Tree& tree,const Patterns& patterns,const Substitution& model,
                 std::span<const SprMove> moves,std::span<const double> exact) {
    const UndatedDtl dtl(x.species,x.quality,x.mapping,{.8,0.,0.});
    LosslessSprScore support(dtl,.54);
    SprCandidates cursor(tree);
    const auto mask=SprClade::protected_edges(tree);
    SprSequenceLikelihood batch(tree,patterns,model,0,8);
    batch.enable_lg_certificates();
    TimingSession timing(true);
    const auto& early=timing.counters()[static_cast<std::size_t>(TimingCounter::spr_lg_early_targets)];
    std::size_t protected_count=0,feasible=0;
    for(std::size_t offset:{0u,120000u}) {
        const auto panel=moves.subspan(offset,120000);
        const auto reference=exact.subspan(offset,panel.size());
        std::vector<double> floors(panel.size(),std::ranges::max(reference)-1.e-5);
        for(std::size_t j=0;j<panel.size();++j) {
            require(cursor.next_deferred() && cursor.move().pruned==panel[j].pruned &&
                    cursor.move().target==panel[j].target,"Lossless LG cursor drift");
            const auto rec=support.score(cursor.view()).value();
            if(std::isfinite(rec.log_likelihood)) {++feasible;floors[j]=-INFINITY;}
            else if(j%1021==0) floors[j]=-INFINITY;
            else if(j%251==0) floors[j]=reference[j];
            else if(j%257==0) floors[j]=std::nextafter(reference[j],0.);
            else if(mask[panel[j].pruned] || mask[panel[j].target]) {
                ++protected_count;
                floors[j]=0.; // Even this floor must leave an incident edge open.
            }
        }
        if(offset) {
            CpuBudget stop({},process_cpu_seconds,1.,[] {
                static unsigned calls=0;
                return ++calls>2 ? 2. : 0.;
            });
            require(!batch.filter(panel,floors),"Published interrupted independent LG panel");
        }
        const auto before=early;
        Probe probe(Probe::none,tree.nodes.size(),patterns.masks.size());
        const auto scores=batch.filter(panel,floors).value();
        require(!probe.bank,"Gapped ranked LG acquired measured paths");
        require(early>before && scores.size()==panel.size(),"Inactive lossless zero-edge LG screen");
        for(std::size_t j=0;j<panel.size();++j) {
            const auto [cut,target]=panel[j];
            if(scores[j]) require(same(*scores[j],reference[j]),"Lossless LG survivor changed");
            else require(!mask[cut] && !mask[target] && std::nextafter(reference[j],0.)<floors[j],
                         "Lost an incident edge, protected placement or tie");
        }
    }
    require(protected_count && feasible,"Missing protected or feasible LG targets");
    auto root_zero=tree;
    root_zero.nodes[root_zero.nodes[tree.root].children.front()].length=0.;
    require(!SprClade::supported(root_zero,model,960000),"Root identity admitted to LG screening");

    // One pattern at the end favors incompatible rates on the two sides.
    // Its scale check must reopen the entire cut before any block can drop.
    auto mixed=patterns;
    for(std::size_t i=0;i<mixed.taxa.size();++i) {
        const auto id=std::stoul(mixed.taxa[i].substr(1));
        mixed.masks.back()[i]=id<4096 ? 1u : 1u<<(id%20);
    }
    SprSequenceLikelihood guarded(tree,mixed,model,0,8);
    guarded.enable_lg_certificates();
    const auto panel=moves.first(120000);
    const auto probe=panel[2000];
    require(!mask[probe.pruned] && !mask[probe.target],"Masked LG scale probe");
    const auto expected=guarded.score_selected(panel).value();
    const std::vector<double> high(panel.size(),0.);
    const auto& fills=timing.phases()[static_cast<std::size_t>(TimingPhase::spr_midpoint_scoring)];
    const auto before=fills.calls;
    {
        CpuBudget stop({},process_cpu_seconds,1.,[] {
            static unsigned calls=0;
            return ++calls>2 ? 2. : 0.;
        });
        require(!guarded.filter(panel,high) && fills.calls==before,
                "Missed deadline during LG matrix validation");
    }
    const auto result=guarded.filter(panel,high).value();
    require(result.size()==panel.size() && result[2000],"Uncertain last LG pattern screened");
    for(std::size_t j=0;j<panel.size();++j) {
        if(result[j]) require(same(*result[j],expected[j]),"LG scale retry drift");
        else require(panel[j].pruned!=probe.pruned && expected[j]<high[j],"Lost uncertain LG cut");
    }
}

// Neither a zero stem, a zero on the suppressed pair nor an identity
// at the graft may lose its ordinary midpoint on a ranked panel.
void lossless_lg_zeros(const Fixture& x,Patterns patterns,const Substitution& model) {
    auto tree=x.tree;
    auto tips=postorder(tree);
    std::erase_if(tips,[&](NodeId id){return !tree.nodes[id].leaf();});
    const auto a=tips[0],b=tips[16],far=tips[512],parent=*tree.nodes[a].parent;
    tree.nodes[a].length=tree.nodes[b].length=0.;
    const auto index=[&](NodeId id) {
        return std::size_t(std::ranges::lower_bound(patterns.taxa,tree.nodes[id].label)-patterns.taxa.begin());
    };
    const auto i=index(a),j=index(b);
    for(auto& row:patterns.masks) row[i]=row[j]=1;
    patterns.masks.back()[j]=2;
    const std::array<SprMove,8> moves{{{a,b},{a,far},{tips[1],far},{parent,far},
                                       {far,a},{far,tips[1]},{far,parent},{far,tips[256]}}};
    const std::array<double,moves.size()> high{};
    require(SprClade::supported(tree,model,960000),"Missing isolated LG identities");
    {
        SprSequenceLikelihood batch(tree,patterns,model,0,8);
        batch.enable_lg_certificates();
        const auto exact=batch.score_selected(moves).value();
        const auto scores=batch.filter(moves,high).value();
        require(exact.front()==-INFINITY && !scores.back(),"Missing LG zero conflict or unmasked control");
        for(std::size_t k=0;k+1<moves.size();++k)
            require(scores[k] && same(*scores[k],exact[k]),"Changed LG zero-edge placement");
    }
    // The lengths pass admission but a positive matrix entry is too small.
    // Even the unmasked control must now be scored normally.
    tree.nodes[tips[1024]].length=2.1e-10/std::ranges::min(model.rates);
    require(SprClade::supported(tree,model,960000),"Missing short positive LG edge");
    SprSequenceLikelihood unsafe(tree,patterns,model,0,8);
    unsafe.enable_lg_certificates();
    const auto exact=unsafe.score_selected(moves).value();
    const auto scores=unsafe.filter(moves,high).value();
    for(std::size_t k=0;k<moves.size();++k)
        require(scores[k] && same(*scores[k],exact[k]),"Unsafe LG projection rejected a placement");
}

void lg_certificates(const Fixture& x) {
    auto tree=x.tree;
    const auto order=postorder(tree);
    tree.nodes[order[1024]].length=0.;
    const auto mask=SprClade::protected_edges(tree);
    auto data=x.data;
    data.datatype=Datatype::aa;
    data.sites=data.columns=19;
    // Related tips share an observation within each group of 16 copies.
    // String ordering would interleave otherwise unrelated gene groups.
    for(std::size_t i=0;i<data.masks.size();++i) {
        auto& row=data.masks.at("g"+std::to_string(i));
        row.resize(data.sites);
        for(std::size_t j=0;j<row.size();++j)
            row[j]=(i+j)%97==0 ? 0xfffffu : 1u<<((i/16+j)%20);
    }
    const auto patterns=compress_patterns(data);
    const auto model=make_substitution(parse_model("LG+R4",Datatype::aa),Datatype::aa);
    require(patterns.masks.size()==19 && SprClade::supported(tree,model,960000) && !mask.empty(),
            "Missing LG certificate fixture");
    SprCandidates cursor(tree);
    std::vector<SprMove> moves;
    require(SprClade::append(cursor,moves,240000),"Short LG replay");
    std::vector<double> exact;
    {
        SprSequenceLikelihood unfiltered(tree,patterns,model,0,8);
        exact=unfiltered.score_selected(moves).value();
    }
    lossless_lg(x,tree,patterns,model,moves,exact);
    lossless_lg_zeros(x,patterns,model);
    SprScoringActivity activity;
    SprSequenceLikelihood batch(tree,patterns,model,0,8,&activity);
    batch.enable_lg_certificates();
    TimingSession timing(true);
    // One cut seeds the heaps with all floors open. The dense postorder
    // partition crosses subtree boundaries and ends on a short site block.
    const auto seed=std::span(moves).first(1024);
    require(seed.front().pruned==seed.back().pruned,"Missing single-cut LG seed");
    const auto warm=batch.filter(seed,std::vector<double>(seed.size(),-INFINITY)).value();
    require(batch.workers_used()==8 && warm.size()==seed.size(),"Serial or incomplete LG seed");
    for(std::size_t j=0;j<seed.size();++j)
        require(warm[j] && same(*warm[j],exact[j]),"Changed LG seed midpoint");
    for(std::size_t offset:{0u,120000u}) {
        const auto panel=std::span(moves).subspan(offset,120000);
        const auto reference=std::span(exact).subspan(offset,panel.size());
        const auto threshold=std::ranges::max(reference);
        std::vector<double> floors(panel.size(),threshold);
        for(std::size_t j=0;j<panel.size();++j) {
            const auto [cut,target]=panel[j];
            if(mask[cut] || mask[target] || j%1021==0) floors[j]=-INFINITY;
            else if(j%251==0) floors[j]=reference[j];
            else if(j%257==0) floors[j]=std::nextafter(reference[j],0.);
        }
        if(!offset) {
            CpuBudget stop({},process_cpu_seconds,1.,interrupt_table);
            require(!batch.filter(panel,floors),"Published interrupted LG table");
        }
        const auto& early=timing.counters()[static_cast<std::size_t>(TimingCounter::spr_lg_early_targets)];
        const auto previous=early;
        Probe probe(Probe::none,tree.nodes.size(),patterns.masks.size());
        const auto scores=batch.filter(panel,floors).value();
        require(!probe.bank,"Gapped boundary LG acquired measured paths");
        require(early>previous && scores.size()==panel.size(),"Inactive LG certificate panel");
        for(std::size_t j=0;j<panel.size();++j) {
            if(scores[j]) require(same(*scores[j],reference[j]),"LG score drift");
            else require(std::nextafter(reference[j],0.)<floors[j],"Lost LG tie or protected target");
        }
    }
    // Reopen distant targets under a high floor. Paths across saved
    // subtree boundaries must be reconstructed for the new live set.
    const auto tail=std::span(moves).last(4096);
    std::vector<double> high(tail.size(),0.);
    for(std::size_t j=0;j<tail.size();++j)
        if(mask[tail[j].pruned] || mask[tail[j].target]) high[j]=-INFINITY;
    const auto screened=batch.filter(tail,high).value();
    require(std::ranges::any_of(screened,[](const auto& v){return !v;}),"No screened LG tail");
    for(std::size_t j=0;j<tail.size();++j) {
        const auto expected=exact[exact.size()-tail.size()+j];
        if(screened[j]) require(same(*screened[j],expected),"Stale LG subtree row");
        else require(expected<high[j],"Lost protected LG tail");
        if(j%509==0) high[j]=-INFINITY;
    }
    const auto restored=batch.filter(tail,high).value();
    for(std::size_t j=0;j<tail.size();++j) {
        const auto expected=exact[exact.size()-tail.size()+j];
        if(restored[j]) require(same(*restored[j],expected),"Stale reopened LG subtree");
        else require(high[j]>expected && !screened[j],"Lost reopened LG target");
    }
}

// An unsafe final pattern must keep the whole cut open on both the
// dense and sparse walk, even with a floor above every finite score.
void lg_scale_retry(const Fixture& x) {
    auto tree=x.tree;
    tree.nodes[postorder(tree)[1024]].length=0.;
    const auto mask=SprClade::protected_edges(tree);
    auto patterns=compress_patterns(x.data);
    patterns.masks.resize(9);
    patterns.weights.resize(9);
    for(std::size_t i=0;i<patterns.taxa.size();++i) {
        const auto gene=std::stoul(patterns.taxa[i].substr(1));
        for(std::size_t j=0;j<8;++j) patterns.masks[j][i]=1u<<((gene/16+j)%20);
        patterns.masks.back()[i]=gene<4096?1u:1u<<(gene%20);
    }
    const auto model=make_substitution(parse_model("LG+R4",Datatype::aa),Datatype::aa);
    SprCandidates cursor(tree);
    std::vector<SprMove> moves;
    require(SprClade::append(cursor,moves,120000),"Missing LG scale panel");
    const auto probe=moves[2000];
    require(!mask[probe.pruned] && !mask[probe.target],"Masked LG scale control");
    SprScoringActivity activity;
    SprSequenceLikelihood batch(tree,patterns,model,0,8,&activity);
    batch.enable_lg_certificates();
    const auto exact=batch.score_selected(moves).value();
    std::vector<double> high(moves.size(),0.);
    for(std::size_t j=0;j<moves.size();++j)
        if(mask[moves[j].pruned] || mask[moves[j].target]) high[j]=-INFINITY;
    for(unsigned pass=0;pass<2;++pass) {
        if(pass) {
            CpuBudget stop({},process_cpu_seconds,1.,[] {
                static unsigned calls=0;
                return ++calls>3?2.:0.;
            });
            require(!batch.filter(moves,high),"Published interrupted sparse LG pass");
        }
        const auto scores=batch.filter(moves,high).value();
        for(std::size_t j=0;j<moves.size();++j) {
            if(scores[j]) require(same(*scores[j],exact[j]),"LG scale fallback drift");
            else require(moves[j].pruned!=probe.pruned && exact[j]<high[j],"Lost uncertain LG cut");
        }
    }
}

// Lossless ranking uses selected panels, with no interval runs or
// boundary activity. Check the same guard on changed cuts and a short
// final site block, including a retry after an interrupted measurement.
void dna_panel_reuse(const Fixture& x,unsigned workers) {
    auto data=x.data;
    data.columns=data.sites=37;
    for(auto& [label,row]:data.masks) row.resize(data.sites);
    data.masks.at("g6").back()=15;
    const auto patterns=compress_patterns(data);
    require(patterns.masks.size()==37,"Missing partial DNA block");
    SprCandidates cursor(x.tree);
    std::vector<SprMove> moves;
    constexpr std::size_t count=120000;
    require(SprClade::append(cursor,moves,2*count),"Short DNA replay");
    SprSequenceLikelihood batch(x.tree,patterns,x.model,0,workers);
    require(SprClade::supported(x.tree,x.model,960000,&batch),"Missing DNA guard");
    batch.enable_dna_panel_reuse();
    TimingSession timing(true);
    const auto& reused=timing.counters()[static_cast<std::size_t>(TimingCounter::spr_reused_scale_blocks)];
    for(auto offset:{0u,120000u}) {
        const auto panel=std::span(moves).subspan(offset,count);
        SprSequenceLikelihood reference(x.tree,patterns,x.model,0,8);
        const auto exact=reference.score_selected(panel).value();
        std::vector<double> floors(count,std::ranges::max(exact));
        for(std::size_t j=0;j<count;++j) {
            if(j%251==0) floors[j]=-INFINITY;
            else if(j%97==0) floors[j]=exact[j];
            else if(j%59==0) floors[j]=std::nextafter(exact[j],INFINITY);
        }
        if(!offset) {
            // First the open seed, then a stop during table construction.
            const auto seed=batch.score_selected(panel.first(1024)).value();
            require(std::equal(seed.begin(),seed.end(),exact.begin(),same),"DNA seed drift");
            static unsigned calls;
            calls=0;
            CpuBudget stop({},process_cpu_seconds,1.,[] {return ++calls>3?2.:0.;});
            require(!batch.filter(panel,floors) && !reused,"Published incomplete DNA cache");
        }
        Probe probe(Probe::none,x.tree.nodes.size(),patterns.masks.size());
        const auto scores=batch.filter(panel,floors).value();
        require(scores.size()==count && reused==(offset?3u:0u) &&
                probe.source_lanes==(offset?0u:workers),"Wrong DNA scale reuse");
        std::size_t dropped=0;
        for(std::size_t j=0;j<count;++j) {
            if(scores[j]) require(same(*scores[j],exact[j]),"DNA midpoint drift");
            else {
                require(exact[j]<floors[j] && j%59!=0,"Lost protected DNA score or near tie");
                ++dropped;
            }
        }
        require(dropped>0,"Inactive DNA panel filter");
    }
}

void high_rate_guards(Fixture& x) {
    constexpr std::size_t width=150000;
    auto& tree=x.tree;
    auto patterns=compress_patterns(x.data);
    const auto order=postorder(tree);
    const std::array<SprMove,1> move{{{order[0],order[31]}}};
    const std::array<double,1> high{0.};
    SprIntervals single;
    single.runs.push_back({order[0],31,32,0,0.});
    single.size=1;
    const auto admitted=[&](const Substitution& s) {
        SprSequenceLikelihood batch(tree,patterns,s,0,8);
        return SprClade::supported(tree,s,width,&batch);
    };
    require(x.model.rates.back()>5000. && !SprClade::supported(tree,x.model,width),
            "Standalone hierarchy bypassed the matrix guard");
    auto boundary=x.model;
    boundary.rates={.5,.5,.5,100.};
    boundary.weights={66./199.,66./199.,66./199.,1./199.};
    require(SprClade::supported(tree,boundary,width),"Lost ordinary rate boundary");
    boundary.rates.back()=std::nextafter(100.,INFINITY);
    require(!SprClade::supported(tree,boundary,width) && admitted(boundary),"Wrong extended rate boundary");
    {
        SprSequenceLikelihood batch(tree,patterns,x.model,0,8);
        const auto other=x.model;
        require(!SprClade::supported(tree,other,width,&batch) &&
                SprClade::supported(tree,x.model,width,&batch),"Stale or missing source certificate");
        const auto exact=batch.score_selected(move).value();
        require(std::isfinite(exact[0]) && !batch.filter(move,high).value()[0] &&
                batch.filter(move,exact).value()[0]==exact[0],"Missing high-rate drop or lost exact tie");
    }
    {
        // Cache all original peaks, then change both the suppression path
        // and the floor. Ordinary selected scores supply independent ties.
        auto mixed=patterns;
        mixed.masks.back().front()=15;
        SprSequenceLikelihood batch(tree,mixed,x.model,0,8);
        require(SprClade::supported(tree,x.model,width,&batch),"Missing interval scale guard");
        TimingSession timing(true);
        const auto& reused=timing.counters()[static_cast<std::size_t>(TimingCounter::spr_reused_scale_blocks)];
        for(auto index:{0u,64u}) {
            const auto cut=order[index];
            const std::array<SprMove,1> selected{{{cut,order[31]}}};
            const auto exact=batch.score_selected(selected).value().front();
            auto run=single;
            run.runs.front().cut=cut;
            run.runs.front().floor=exact;
            require(batch.filter_intervals(run) && run.hits.size()==1 && same(run.hits[0].score,exact),
                    "Interval cache lost a tie");
            require(reused==(index?(mixed.masks.size()+15)/16:0),"Missing source scale reuse");
        }
        MemoryPlan plan;
        plan.limit=std::numeric_limits<std::size_t>::max();
        MemoryBudget budget(plan);
        require(!batch.filter_intervals(single),"Interval cache bypassed explicit memory limit");
    }
    auto broken=x.model;
    broken.rates.back()*=2.;
    require(!admitted(broken),"Unnormalized mixture admitted");
    for(double r:{double(NAN),double(INFINITY),0.,1.e-300}) {
        broken.rates.back()=r;
        require(!SprClade::supported(tree,broken,width),"Nonfinite or tiny rate admitted");
    }
    auto& length=tree.nodes[order[256]].length;
    length=0.;
    require(!admitted(x.model),"High-rate zero edge admitted");
    length=.075;
    // Perturb the stationary eigenvalue so every original row passes,
    // but the newly fused .15 edge exceeds the row-sum allowance.
    broken=x.model;
    auto& stationary=*std::ranges::max_element(broken.eigenvalues);
    stationary=1.8e-9;
    {
        SprSequenceLikelihood batch(tree,patterns,broken,0,8);
        const auto exact=batch.score_selected(move).value();
        require(SprClade::supported(tree,broken,width,&batch) && std::isfinite(exact[0]) &&
                batch.filter(move,high).value()[0]==exact[0],"Unsafe fused edge screened");
        require(batch.filter_intervals(single) && single.hits.size()==1 && same(single.hits[0].score,exact[0]),
                "Interval screened unsafe fusion");
    }
    stationary=4.e-9;
    require(!admitted(broken),"Unsafe full matrix admitted");
    // The last site alone has incompatible rate preferences across the
    // two halves. Its uncertain scale must prevent an early block drop.
    for(std::size_t i=0;i<4096;++i) {
        const auto label="g"+std::to_string(i);
        patterns.masks.back()[std::ranges::lower_bound(patterns.taxa,label)-patterns.taxa.begin()]=1;
    }
    SprSequenceLikelihood mixed(tree,patterns,x.model,0,8);
    const auto exact=mixed.score_selected(move).value();
    require(exact[0]==-INFINITY && SprClade::supported(tree,x.model,width,&mixed) &&
            mixed.filter(move,high).value()[0]==exact[0],"Uncertain final site screened");
    mixed.enable_dna_panel_reuse();
    require(mixed.filter(move,high).value()[0]==exact[0],"DNA hints bypassed uncertain last site");
    require(!mixed.filter_intervals(single) && !single.early,"Uncertain interval escaped full recheck");
}

// Eight neighboring cuts share part of their outside walk. Force the
// changed path to shorten, then reopen both a high ancestor and a remote
// target. Include isolated identities and a partial final site block.
void wide_lg_stream(const Fixture& x) {
    auto tree=x.tree;
    const auto order=postorder(tree);
    tree.nodes[order[1024]].length=0.;
    const auto mask=SprClade::protected_edges(tree);
    auto data=x.data;
    data.datatype=Datatype::aa;
    data.sites=data.columns=35;
    for(std::size_t i=0;i<data.masks.size();++i) {
        auto& row=data.masks.at("g"+std::to_string(i));
        row.resize(data.sites);
        for(std::size_t j=0;j<row.size();++j)
            row[j]=1u<<((i/16+j+(i==j?1:0))%20);
    }
    const auto patterns=compress_patterns(data);
    const auto model=make_substitution(parse_model("LG+R4",Datatype::aa),Datatype::aa);
    require(patterns.masks.size()==data.sites && SprClade::supported(tree,model,960000),
            "Missing wide LG stream fixture");
    SprCandidates cursor(tree);
    std::vector<SprMove> moves;
    require(SprClade::append(cursor,moves,120000),"Short wide LG panel");
    std::vector<double> exact;
    {
        SprSequenceLikelihood oracle(tree,patterns,model,0,8);
        exact=oracle.score_selected(moves).value();
    }
    enum Mode { ranked, clade, short_scan, no_rows, no_outside };
    for(const auto mode:{ranked,clade,short_scan,no_rows,no_outside}) {
        SprScoringActivity activity;
        SprSequenceLikelihood batch(tree,patterns,model,0,8,mode==ranked?nullptr:&activity);
        batch.enable_lg_certificates(mode!=short_scan);
        const auto fault=mode==no_rows?Probe::measured:mode==no_outside?Probe::outside:Probe::none;
        TimingSession timing(true);
        std::vector<double> floors(moves.size(),0.);
        for(std::size_t i=0;i<moves.size();++i) {
            const auto [cut,target]=moves[i];
            if(mask[cut] || mask[target] || target==order[29]) floors[i]=-INFINITY;
        }
        // The boundary caller has no preceding ranked-edge clock poll.
        if(mode==clade) {
            CpuBudget stop({},process_cpu_seconds,1.,[] {
                static unsigned calls=0;
                return ++calls>1 ? 2. : 0.;
            });
            require(!batch.filter(moves,floors) && CpuBudget::expired(),"Skipped LG mask deadline");
        }
        Probe probe(fault,tree.nodes.size(),data.sites);
        const auto first=batch.filter(moves,floors).value();
        require(probe.bank==(mode!=short_scan) && probe.shared==probe.bank &&
                probe.denied==(fault!=Probe::none),"Wrong LG path allocation or fallback");
        const auto& early=timing.counters()[static_cast<std::size_t>(TimingCounter::spr_lg_early_targets)];
        require(early && first.size()==moves.size(),"Inactive wide LG stream");
        std::size_t reopened=0;
        for(std::size_t i=0;i<moves.size();++i) {
            if(first[i]) require(same(*first[i],exact[i]),"Wide LG midpoint drift");
            else require(exact[i]<floors[i],"Dropped protected LG midpoint");
            const auto [cut,target]=moves[i];
            if(target==order[15000] || target==order[4094] || i%977==0) {
                reopened+=!first[i];
                floors[i]=exact[i];
            }
        }
        require(reopened,"Wide LG panel did not reopen a target");
        {
            // Interrupt the exact pass after all five measurement blocks.
            static unsigned calls;
            calls=0;
            CpuBudget wall({},process_cpu_seconds,1.,[] {
                return ++calls>15 ? 2. : 0.;
            });
            require(!batch.filter(moves,floors),"Published interrupted wide LG scores");
        }
        const auto again=batch.filter(moves,floors).value();
        require(again.size()==moves.size(),"Short wide LG retry");
        for(std::size_t i=0;i<moves.size();++i) {
            if(again[i]) require(same(*again[i],exact[i]),"Stale LG outside path");
            else require(!first[i] && exact[i]<floors[i],"Lost LG tie on retry");
        }
    }
}

// Compare every decision to the ordinary scorer, including unsupported
// identities. A high floor alone must never dispose of a nonfinite score.
void transfer_identities(Tree source,Patterns mixed,const Substitution& model,
                         const std::vector<NodeId>& tips,bool zero_class) {
    const auto parent=[&](NodeId id){return *source.nodes[id].parent;};
    const auto target=parent(tips[18]),forced=parent(tips[16]),isolated=parent(tips[64]);
    const auto stem=parent(tips[8]),sibling=parent(tips[10]),ancestor=parent(parent(tips[4]));
    const auto adjacent=parent(tips[48]);
    const auto& root=source.nodes[source.root].children;
    const auto near=source.nodes[root[0]].children[1];
    for(auto id:{target,forced,isolated,stem,sibling,ancestor,adjacent,parent(adjacent),root[1],near})
        source.nodes[id].length=0.;
    // Suppression lengthens tip 1. Its state cannot constrain tip 0
    // after the move, even though both original tip edges are zero.
    source.nodes[parent(tips[0])].length=.075;
    const auto index=[&](NodeId id) {
        return static_cast<std::size_t>(std::ranges::lower_bound(mixed.taxa,source.nodes[id].label)-mixed.taxa.begin());
    };
    const auto a=index(tips[0]),b=index(tips[1]),late=index(tips[1024]);
    const auto c=index(tips[16]),d=index(tips[4]);
    for(std::size_t i=0;i<mixed.masks.size();++i) {
        auto& row=mixed.masks[i];
        row[a]=i%2?3u:0xfffffu;
        row[b]=1u;
        row[d]=9u;
        row[c]=i<63?3u:6u;
        row[late]=i==64?2u:1u;
    }
    enum Outcome { conflict, late_conflict, finite_loss, uncertain };
    struct Example {SprMove move; Outcome outcome;};
    const Example examples[]{
        {{tips[4],target},conflict}, // disjoint ambiguities via the parent at pattern 63
        {{tips[4],tips[1024]},late_conflict}, // pattern 64 is outside the prefix
        {{tips[4],ancestor},finite_loss}, // one child becomes the fused edge
        {{tips[4],root[1]},finite_loss}, // unit outside the root
        {{tips[0],tips[16]},uncertain}, // overlapping masks after suppression
        {{tips[0],isolated},finite_loss},
        {{tips[0],adjacent},uncertain}, // incoming identity
        {{tips[0],near},finite_loss},
        {{stem,tips[16]},finite_loss}, // measured stem against a forced tip
        {{stem,target},finite_loss},
        {{stem,sibling},uncertain}, // defensive probe, excluded by the normal iterator
        {{forced,tips[4]},conflict},
        {{forced,isolated},uncertain}, // zero-linked tip on an internal stem
        {{tips[1],tips[16]},conflict},
        {{tips[1024],tips[16]},conflict},
        {{tips[16],isolated},finite_loss},
        {{target,tips[4]},finite_loss} // the forced tip is outside this cut
    };
    std::vector<SprMove> joins;
    for(auto example:examples) joins.push_back(example.move);
    const auto oracle=SprSequenceLikelihood(source,mixed,model,0,8).score_selected(joins).value();
    for(std::size_t j=0;j<joins.size();++j) {
        const auto outcome=examples[j].outcome;
        require(outcome==conflict || outcome==late_conflict ? oracle[j]==-INFINITY :
                std::isfinite(oracle[j]) && oracle[j]<0.,"Bad identity control");
        auto graft=source;
        apply_spr(graft,joins[j]);
        // Check the witness independently of the midpoint, including
        // compatible masks and the conflict just beyond the prefix.
        require(native_lg_conflict(source,graft,mixed,joins[j])==(outcome==conflict),
                "Wrong actual-graft LG support");
    }
    for(auto fault:{Probe::none,Probe::components}) {
        SprSequenceLikelihood trial(source,mixed,model,0,8);
        {
            Probe probe(fault,source.nodes.size(),mixed.masks.size());
            if(!zero_class && fault==Probe::none) {
                CpuBudget deadline({},process_cpu_seconds,1.,[] {return Probe::active->indexed?2.:0.;});
                require(!trial.enable_transfer_lg_screen(true) && CpuBudget::expired(),
                        "Missed deadline during component indexing");
            }
            require(trial.enable_transfer_lg_screen(true) && probe.indexed==!zero_class &&
                    probe.denied==(!zero_class && fault==Probe::components),"Wrong identity admission");
        }
        std::vector<double> floors(joins.size(),0.);
        const auto screened=trial.filter(joins,floors).value();
        for(std::size_t j=0;j<joins.size();++j) {
            const auto outcome=examples[j].outcome;
            const bool drop=!zero_class && fault==Probe::none && (outcome==conflict || outcome==finite_loss);
            require(drop ? !screened[j] && std::nextafter(oracle[j],0.)<floors[j] :
                    screened[j] && same(*screened[j],oracle[j]),"Incorrect identity rejection");
            floors[j]=std::isfinite(oracle[j]) && j%2 ? std::nextafter(oracle[j],0.) : oracle[j];
        }
        const auto kept=trial.filter(joins,floors).value();
        for(std::size_t j=0;j<joins.size();++j)
            require(kept[j] && same(*kept[j],oracle[j]),"Lost obligatory score or tie");
    }
    if(zero_class) return;
    // In the last partial block, 42 variable tips put log2(P/W) just
    // above 190 (190.013 on the measured stem). Even finite losses
    // must stay open. With half the tree variable whole classes vanish.
    for(std::size_t varied:{42u,4096u}) {
        for(std::size_t i=0;i<tips.size();++i)
            mixed.masks.back()[index(tips[i])]=i<tips.size()-varied ? 1u : 1u<<(i%20);
        SprSequenceLikelihood unsafe(source,mixed,model,0,8);
        const auto exact=unsafe.score_selected(joins).value();
        require(unsafe.enable_transfer_lg_screen(true),"Missing scale failure guard");
        const auto kept=unsafe.filter(joins,std::vector<double>(joins.size(),0.)).value();
        for(std::size_t j=0;j<joins.size();++j) {
            if(varied==42 && examples[j].outcome==finite_loss)
                require(std::isfinite(exact[j]),"Missing finite score at scale boundary");
            require(kept[j] && same(*kept[j],exact[j]),"Lost identity on an uncertain cut");
        }
    }
}

// Two four-tip stems straddle the 1e-27 minimum/peak test. Only the
// last pattern breaks the weaker stem. Positive targets remain eligible.
void transfer_stem_support(Tree tree,Patterns patterns,const Substitution& model,
                           const std::vector<NodeId>& tips) {
    const auto parent=[&](NodeId id){return *tree.nodes[id].parent;};
    const auto weak=parent(parent(tips[8])),strong=parent(parent(tips[12]));
    for(std::size_t i=8;i<16;++i) {
        const auto tip=tips[i];
        tree.nodes[tip].length=i<12?.0001095:.0001097;
        tree.nodes[parent(tip)].length=tree.nodes[parent(parent(tip))].length=0.;
        const auto column=static_cast<std::size_t>(
            std::ranges::lower_bound(patterns.taxa,tree.nodes[tip].label)-patterns.taxa.begin());
        for(auto& row:patterns.masks) row[column]=0xfffffu;
        patterns.masks.back()[column]=1u;
    }
    const std::vector<SprMove> pairs{{weak,tips[16]},{weak,tips[1024]},{weak,tips[17]},
                                     {strong,tips[16]},{strong,tips[1024]}};
    SprSequenceLikelihood trial(tree,patterns,model,0,8);
    const auto exact=trial.score_selected(pairs).value();
    require(trial.enable_transfer_lg_screen(true),"Missing stem support guard");
    const auto kept=trial.filter(pairs,std::vector<double>(pairs.size(),0.)).value();
    for(std::size_t j=0;j<pairs.size();++j)
        require(std::isfinite(exact[j]) && exact[j]<0. &&
                (j<2 ? kept[j] && same(*kept[j],exact[j]) : !kept[j]),"Wrong stem support boundary");
}

void skewed_transfer_panel(SprSequenceLikelihood& batch,std::span<const SprMove> moves,
                           std::span<const double> exact,std::size_t nodes,std::size_t sites,
                           unsigned width,SprSequenceLikelihood::Filtered& reference) {
    // Put the busiest cut last, beyond the eight scratch slots. Keep a
    // handful of ties and mandatory placements in the other eight cuts.
    const auto heavy=moves.front().pruned;
    const auto split=std::find_if(moves.begin(),moves.end(),[&](auto m){return m.pruned!=heavy;});
    const auto shift=static_cast<std::size_t>(split-moves.begin());
    std::vector<SprMove> panel(split,moves.end());
    panel.insert(panel.end(),moves.begin(),split);
    std::vector<double> floors(panel.size(),0.);
    const auto oracle=[&](std::size_t i){return exact[(i+shift)%panel.size()];};
    for(std::size_t i=0;i<panel.size();++i) {
        if(i==0 || panel[i].pruned!=panel[i-1].pruned || (panel[i].pruned==heavy && i%3==0))
            floors[i]=-INFINITY;
        else if(i%997==0) floors[i]=oracle(i);
        else if(i%991==0) floors[i]=std::nextafter(oracle(i),INFINITY);
    }
    if(width==8) {
        {
            // All scale, hint and path storage is warm. Deny the first
            // instrumented allocation, now the optional range plan.
            Probe probe(Probe::scales,nodes,sites);
            reference=batch.filter(panel,floors).value();
            require(probe.denied && !probe.range_lanes && reference.size()==panel.size(),
                    "Failed transfer range plan did not fall back to whole cuts");
        }
        // A short last panel has fewer cuts than workers. Interrupt after
        // the fan-out, then reuse the workspace on the full nine-cut panel.
        {
            Probe probe(Probe::none,nodes,sites);
            CpuBudget wall({},process_cpu_seconds,1.,[] {return Probe::active->range_lanes?2.:0.;});
            require(!batch.filter(std::span(panel).last(100'000),std::span(floors).last(100'000)) &&
                    CpuBudget::expired() && probe.range_lanes==probe.cut_lanes && probe.cut_lanes<8 &&
                    !probe.full_hits && !probe.full_builds,
                    "Interrupted partial transfer panel published scores or grew the team");
        }
        {
            Probe probe(Probe::range,nodes,sites);
            bool failed=false;
            try {(void)batch.filter(panel,floors);}
            catch(const std::bad_alloc&) {failed=true;}
            require(failed,"Missing eight-worker transfer range failure");
        }
    }
    Probe probe(width==8?Probe::source_view:Probe::none,nodes,sites);
    auto scores=batch.filter(panel,floors).value();
    require(scores.size()==panel.size() && probe.range_lanes==width && batch.workers_used()==width,
            "Skewed transfer panel did not share the surviving walk");
    if(width==8)
        require(!probe.source_bytes && probe.full_hits && !probe.full_builds && probe.half_hits,
                "Repeated skewed transfer walk rebuilt internal source projections");
    std::size_t drops=0;
    for(std::size_t i=0;i<scores.size();++i) {
        if(scores[i]) require(same(*scores[i],oracle(i)),"Shifted transfer range changed midpoint bits");
        else {
            ++drops;
            require(floors[i]==0. && std::isfinite(oracle(i)) && oracle(i)<0.,
                    "Skewed transfer panel lost a tie or required placement");
        }
        require(bool(scores[i])==bool(reference.at(i)) && (!scores[i] || same(*scores[i],*reference[i])),
                "Transfer range drift from eight-worker whole cuts");
    }
    require(drops>panel.size()/2,"Missing transfer cut imbalance");
}

// Same dimensions as the preceding generation, with a different branch and
// R4 mixture. Reopen different sparse targets after an interrupted exact pass.
void source_generation(Tree tree,const Patterns& patterns,std::span<const SprMove> moves,double old_score) {
    tree.nodes[moves[4096].target].length=.32;
    SubstitutionParameters params;
    params.free_rate_rates={.1,.3,1.,2.6};
    params.free_rate_weights={.25,.25,.25,.25};
    const auto model=make_substitution(parse_model("LG+R4",Datatype::aa),Datatype::aa,params);
    const auto nodes=tree.nodes.size(),sites=patterns.masks.size();
    const auto exact=SprSequenceLikelihood(tree,patterns,model,0,8).score_selected(moves).value();
    require(sites==131 && !same(exact.front(),old_score),"Missing changed LG source or final partial block");
    std::vector<double> first(moves.size(),0.),second(moves.size(),0.);
    for(std::size_t j=0;j<moves.size();++j) {
        if(j%997==0) first[j]=-INFINITY;
        if(j%211==0) second[j]=-INFINITY;
        else if(j%1009==0) second[j]=exact[j];
    }
    SprSequenceLikelihood batch(tree,patterns,model,0,8);
    require(batch.enable_transfer_lg_screen(),"Missing next-generation transfer guard");
    using Filtered=SprSequenceLikelihood::Filtered;
    const auto check=[&](const Filtered& values,const std::vector<double>& floors,const Filtered& reference={}) {
        require(values.size()==moves.size(),"Short source projection replay");
        for(std::size_t j=0;j<values.size();++j) {
            require(values[j]?same(*values[j],exact[j]):exact[j]<floors[j],"Source replay lost a tie or midpoint bits");
            if(!reference.empty()) require(bool(values[j])==bool(reference.at(j)),"Source replay changed rejections");
        }
    };
    {
        Probe cold(Probe::none,nodes,sites);
        check(batch.filter(moves,first).value(),first);
        require(!cold.source_bytes && !cold.full_hits && cold.source_lanes==8,"Cold transfer panel stored rows");
    }
    const auto planned=[&] {
        Probe probe(Probe::source,nodes,sites);
        check(batch.filter(moves,first).value(),first);
        require(!probe.source_bytes && !probe.full_builds && !probe.full_hits,"Source bank bypassed an explicit plan");
        require(!probe.half_builds && !probe.half_hits,"Explicit plan reused a source midpoint");
    };
    {
        MemoryPlan plan;
        plan.limit=std::numeric_limits<std::size_t>::max();
        MemoryBudget budget(plan);
        planned();
    }
    {
        CpuBudget budget(600.);
        planned();
    }
    Filtered reference;
    {
        Probe fault(Probe::source,nodes,sites);
        fault.try_dense=true;
        fault.dense_available=0;
        reference=batch.filter(moves,second).value();
        check(reference,second);
        require(fault.denied && !fault.dense_bytes && !fault.full_hits && fault.restored_sites,
                "Source allocation displaced cut reuse");
    }
    {
        Probe fault(Probe::source_worker,nodes,sites);
        fault.try_dense=fault.deny_dense=true;
        fault.dense_available=std::numeric_limits<std::size_t>::max();
        bool failed=false;
        try {(void)batch.filter(moves,first);}
        catch(const std::bad_alloc&) {failed=true;}
        require(failed && fault.dense_bytes && fault.source_bytes && fault.full_builds && !fault.full_hits,
                "Missing incomplete source dispatch after dense fallback");
    }
    {
        Probe stop(Probe::none,nodes,sites);
        CpuBudget wall({},process_cpu_seconds,1.,[] {return Probe::active->half_builds?2.:0.;});
        require(!batch.filter(moves,first) && CpuBudget::expired() && stop.source_bytes && stop.full_builds,
                "Interrupted source pass published scores or retained an incomplete dispatch");
    }
    for(unsigned pass=0;pass<2;++pass) {
        if(pass) {
            // Interrupt a fully published block. Reuse the same workspace
            // under an explicit plan with different targets before retrying.
            {
                Probe fault(Probe::warm_worker,nodes,sites);
                bool failed=false;
                try {(void)batch.filter(moves,second);}
                catch(const std::bad_alloc&) {failed=true;}
                require(failed && !fault.source_bytes && fault.full_hits && !fault.full_builds,
                        "Missing isolated warm source failure");
            }
            MemoryPlan plan;
            plan.limit=std::numeric_limits<std::size_t>::max();
            MemoryBudget budget(plan);
            planned();
        }
        Probe probe(Probe::source_view,nodes,sites);
        check(batch.filter(moves,second).value(),second,reference);
        require(!probe.source_bytes && probe.full_hits && probe.restored_sites &&
                (pass ? !probe.full_builds && probe.half_hits : probe.full_builds && probe.half_builds),
                "Wrong source coverage after a change of active targets");
        if(pass) {
            require(probe.omitted_tips,"Warm LG walk still projected every tip");
            std::cout<<"Warm source sites with untouched scratch full="<<probe.full_hits
                     <<" midpoint="<<probe.half_hits<<" omitted tips="<<probe.omitted_tips<<'\n';
        }
    }
}

// Match every drop against ordinary ordered midpoints and every rank
// against the full stream, including a zero chain and identity sisters.
// A production-sized unrestricted panel straddles nine cuts. In particular
// the requested width is larger than the number of private outside tables.
void many_core_panels(std::initializer_list<bool> panels) {
    Fixture x(10'000);
    SprCandidates cursor(x.tree);
    std::vector<SprMove> moves;
    require(SprClade::append(cursor,moves,160'000),"Short many-core SPR fixture");
    std::size_t cuts=1;
    for(std::size_t i=1;i<moves.size();++i) cuts+=moves[i-1].pruned!=moves[i].pruned;
    require(cuts==9,"Missing partial cut");
    for(bool lg:panels) {
        auto data=x.data;
        auto model=x.model;
        if(lg) {
            model=make_substitution(parse_model("LG+R4",Datatype::aa),Datatype::aa);
            data.datatype=Datatype::aa;
            data.sites=data.columns=131;
            for(unsigned i=0;i<10'000;++i) {
                auto& row=data.masks.at("g"+std::to_string(i));
                row.resize(data.sites);
                for(std::size_t j=0;j<row.size();++j)
                    row[j]=(i+j)%151==0 ? 0xfffffu : 1u<<((i/16+j)%20);
            }
        }
        const auto patterns=compress_patterns(data);
        const auto nodes=x.tree.nodes.size(),sites=patterns.masks.size();
        const auto exact=SprSequenceLikelihood(x.tree,patterns,model,0,8).score_selected(moves).value();
        std::vector<double> floors(moves.size(),0.);
        for(std::size_t i=0;i<moves.size();++i) {
            if(i%8==0) floors[i]=-INFINITY;
            else if(i%97==1) floors[i]=exact[i];
            else if(i%101==2) floors[i]=std::nextafter(exact[i],INFINITY);
        }
        using Filtered=SprSequenceLikelihood::Filtered;
        std::array<Filtered,2> control;
        Filtered skewed;
        const auto check=[&](const Filtered& scores,const Filtered& reference) {
            require(scores.size()==exact.size(),"Incomplete many-core panel");
            std::size_t rejected=0;
            for(std::size_t i=0;i<scores.size();++i) {
                if(scores[i]) require(same(*scores[i],exact[i]),"Many-core midpoint drift");
                else {
                    ++rejected;
                    require(std::isfinite(exact[i]) && std::nextafter(exact[i],INFINITY)<floors[i],
                            "Many-core rejection lost a tie or a mandatory placement");
                }
                if(!reference.empty())
                    require(bool(scores[i])==bool(reference.at(i)),"Changed eight-worker rejection mask");
            }
            require(rejected && rejected<scores.size(),"Missing mixed many-core readout");
        };
        for(unsigned width:{8u,16u,32u,64u}) {
            SprSequenceLikelihood batch(x.tree,patterns,model,0,width);
            if(lg) require(batch.enable_transfer_lg_screen(),"Missing many-core transfer guard");
            for(unsigned pass=0;pass<2;++pass) {
                Probe probe(Probe::none,nodes,sites);
                auto scores=batch.filter(moves,floors).value();
                check(scores,control[pass]);
                if(width==8) control[pass]=std::move(scores);
                require(probe.cut_lanes==std::min<std::size_t>(cuts,width) &&
                        probe.range_lanes==(width==8?0:width) && batch.workers_used()==width &&
                        probe.source_lanes==((lg?!pass:pass)?width:0) &&
                        bool(probe.restored_sites)==(lg && pass),"Wrong many-core dispatch");
                if(lg && width==8 && pass)
                    require(probe.source_bytes && probe.source_bytes<(2ull<<30) && probe.full_builds &&
                            probe.full_hits && probe.half_builds,"Missing bounded warm source pass");
                else require(!probe.source_bytes && !probe.full_hits && !probe.full_builds,
                             "Source bank escaped the repeated eight-worker transfer guard");
            }
            if(lg && (width==8 || width==16))
                skewed_transfer_panel(batch,moves,exact,nodes,sites,width,skewed);
        }
        if(lg) {
            source_generation(x.tree,patterns,moves,exact.front());
            // Force the large layout on this smaller alignment. Stop after
            // a completed block, resume and interleave a planned pass that
            // must leave the stored projections untouched.
            SprSequenceLikelihood batch(x.tree,patterns,model,0,8);
            require(batch.enable_transfer_lg_screen(),"Missing dense transfer guard");
            check(batch.filter(moves,floors).value(),control[0]);
            std::size_t built=0;
            {
                Probe stop(Probe::none,nodes,sites);
                stop.try_dense=true;
                stop.dense_available=std::numeric_limits<std::size_t>::max();
                CpuBudget wall({},process_cpu_seconds,1.,[] {return Probe::active->dense_builds?2.:0.;});
                require(!batch.filter(moves,floors) && CpuBudget::expired() && stop.dense_bytes &&
                        !stop.source_bytes && stop.dense_builds==1,"Dense source interruption missed");
                built=stop.dense_builds;
            }
            const auto blocks=(sites+7)/8;
            {
                Probe resumed(Probe::none,nodes,sites);
                check(batch.filter(moves,floors).value(),control[1]);
                require(!resumed.dense_bytes && resumed.dense_builds+built==blocks && resumed.dense_hits>built,
                        "Dense retry failed to complete and reuse the published blocks");
            }
            {
                MemoryPlan plan;
                plan.limit=std::numeric_limits<std::size_t>::max();
                MemoryBudget budget(plan);
                Probe planned(Probe::none,nodes,sites);
                check(batch.filter(moves,floors).value(),{});
                require(!planned.dense_hits && !planned.dense_builds,"Planned panel borrowed a dense source");
            }
            Probe warm(Probe::none,nodes,sites);
            check(batch.filter(moves,floors).value(),control[1]);
            require(!warm.dense_bytes && !warm.dense_builds && warm.dense_hits>blocks,
                    "Dense source blocks did not survive an explicit plan");
        }
        // Exercise the native branch fit and the actual positive-transfer
        // dispatcher. Fund the long scan but stop after a short readout.
        const auto prefix_search=[&](unsigned width) {
            auto options=x.options;
            options.optimize_branches=true;
            options.branch_iterations=1;
            options.spr_scoring_workers=width;
            options.max_evaluations=6'400'000;
            SequenceLikelihood seq(data,model,true,true,0,nullptr,8);
            require(seq.backend()=="aioi-native-double-shared","Missing native SPR control");
            UndatedDtl dtl(x.species,x.quality,x.mapping,{.14,.008,.023});
            TimingSession timing(true);
            static std::uint64_t first;
            first=0;
            CpuBudget stop({},process_cpu_seconds,1.,[] {
                if(!during_fill()) return 0.;
                if(!first) first=generated();
                return generated()-first>=257?2.:0.;
            });
            Probe probe(Probe::none,nodes,sites);
            auto result=search_nni(x.tree,seq,&dtl,0.,options);
            require(first>=160'000 && result.branch_updates && result.stop_reason=="max-wall-seconds" &&
                    result.spr_scoring_workers_used<=width && probe.cut_lanes==std::min<std::size_t>(cuts,width) &&
                    (!lg || probe.source_lanes==width),"Wrong native many-core SPR prefix");
            return result;
        };
        compare(prefix_search(8),prefix_search(16));
        SprSequenceLikelihood retry(x.tree,patterns,model,0,32);
        if(lg) require(retry.enable_transfer_lg_screen(),"Missing fallback guard");
        {
            Probe probe(Probe::threads,nodes,sites);
            check(retry.filter(moves,floors).value(),control[0]);
            require(probe.denied && probe.cut_lanes==4 && !probe.range_lanes && retry.workers_used()==4,
                    "Partial worker launch escaped its cap");
        }
        {
            Probe probe(Probe::range,nodes,sites);
            bool failed=false;
            try {(void)retry.filter(moves,floors);}
            catch(const std::bad_alloc&) {failed=true;}
            require(failed,"Range worker error was not propagated");
        }
        check(retry.filter(moves,floors).value(),control[1]);
        if(lg) {
            SprScoringActivity activity;
            require(!SprSequenceLikelihood(x.tree,patterns,model,0,16,&activity).enable_transfer_lg_screen() &&
                    !SprSequenceLikelihood(x.tree,patterns,model,0,12).enable_transfer_lg_screen(),
                    "Shared or unsupported transfer width admitted");
            CpuBudget cpu(600.);
            require(!SprSequenceLikelihood(x.tree,patterns,model,0,32).enable_transfer_lg_screen(),
                    "Wide transfer bypassed CPU guard");
        }
    }
}

void transfer_lg(const Fixture& x,bool zero_class) {
    auto tree=x.tree;
    auto tips=postorder(tree);
    std::erase_if(tips,[&](NodeId id){return !tree.nodes[id].leaf();});
    for(auto id:{tips[0],tips[1],*tree.nodes[tips[0]].parent,tips[4],tips[16],tips[1024]})
        tree.nodes[id].length=0.;
    SubstitutionParameters params;
    if(zero_class) {
        params.free_rate_rates={0.,.25,1.,2.75};
        params.free_rate_weights={.25,.25,.25,.25};
    }
    const auto spec=parse_model("LG+R4",Datatype::aa);
    const auto model=make_substitution(spec,Datatype::aa,params);
    auto data=x.data;
    data.datatype=Datatype::aa;
    data.sites=data.columns=zero_class?137:131;
    for(std::size_t i=0;i<tips.size();++i) {
        auto& row=data.masks.at(tree.nodes[tips[i]].label);
        row.resize(data.sites);
        for(std::size_t j=0;j<row.size();++j)
            row[j]=(i+j)%151==0 ? 0xfffffu : (i+j)%139==0 && i>32 ? 3u : 1u<<((i/16+j)%20);
        if(zero_class) {
            // The path to the lone A among W masks exceeds the generic
            // scale bound but the measured stem makes it certifiable.
            row[130]=i==2500?1u:1u<<17;
            // Preserve positive constant mass, including a repeated pattern.
            // B accepts N or D. Missing tips impose no restriction.
            row[131]=row[132]=1u;
            row[133]=i%3?12u:0xfffffu;
            row[134]=i%3?12u:4u;
            row[135]=0xfffffu;
            row[136]=i==5000?1u:12u;
        }
    }
    const auto patterns=compress_patterns(data);
    require(patterns.masks.size()==(zero_class?136u:131u) && !SprClade::supported(tree,model,1000000),
            "Missing gapped LG fixture");
    if(zero_class) {
        require(model.rates[0]==0. && model.weights[0]==.25 && patterns.weights[131]==2.,
                "Missing weighted zero class or compressed constant");
        auto tiny=params;
        tiny.free_rate_rates[0]=1.e-15;
        const auto near=make_substitution(parse_model("LG+R4",Datatype::aa),Datatype::aa,tiny);
        require(near.rates[0]>0. && !SprSequenceLikelihood(tree,patterns,near,0,8).enable_transfer_lg_screen(),
                "Near-zero rate admitted as an identity");
    }
    {
        const auto dna_patterns=compress_patterns(x.data);
        SprSequenceLikelihood dna(tree,dna_patterns,x.model,0,8);
        require(!dna.enable_transfer_lg_screen(),"DNA used transfer LG screening");
    }
    {
        auto tiny=tree;
        tiny.nodes[tips.back()].length=1.e-12;
        SprSequenceLikelihood unsafe(tiny,patterns,model,0,8);
        require(!unsafe.enable_transfer_lg_screen(),"Unsafe transfer projection admitted");
    }
    {
        SprScoringActivity activity;
        require(!SprSequenceLikelihood(tree,patterns,model,0,8,&activity).enable_transfer_lg_screen() &&
                !SprSequenceLikelihood(tree,patterns,model,0,7).enable_transfer_lg_screen() &&
                !SprSequenceLikelihood(tree,patterns,model,4,8).enable_transfer_lg_screen(),
                "Transfer LG interfered with boundary, worker or radius dispatch");
        const auto wag=make_substitution(parse_model("WAG+R4",Datatype::aa),Datatype::aa);
        require(!SprSequenceLikelihood(tree,patterns,wag,0,8).enable_transfer_lg_screen(),"Transfer admitted WAG");
        auto short_data=patterns;
        short_data.masks.resize(127);
        short_data.weights.resize(127);
        require(!SprSequenceLikelihood(tree,short_data,model,0,8).enable_transfer_lg_screen(),
                "Transfer admitted a short alignment");
        SprSequenceLikelihood ranked(tree,patterns,model,0,8);
        ranked.enable_lg_certificates();
        require(!ranked.enable_transfer_lg_screen(),"Transfer replaced the ranked endpoint guard");
    }
    SprCandidates cursor(tree);
    std::vector<SprMove> moves;
    require(SprClade::append(cursor,moves,120000),"Short transfer LG replay");
    std::vector<double> exact;
    {
        SprSequenceLikelihood ordinary(tree,patterns,model,0,8);
        exact=ordinary.score_selected(moves).value();
    }
    if(zero_class) {
        // The lone A among B masks makes the path to that tip uncertain.
        // A high floor must not lose it on either dense or sparse passes.
        // Force a missing scale cache separately from a missing hint table.
        for(auto fault:{Probe::none,Probe::scale_cache}) {
            SprSequenceLikelihood guarded(tree,patterns,model,0,8);
            require(guarded.enable_transfer_lg_screen(),"Missing zero-class guard");
            TimingSession session(true);
            const std::vector<double> high(moves.size(),0.);
            if(fault==Probe::none) {
                // One cut, 17 eight-site blocks. Interrupt the last block's
                // path checks and reuse this worker for a different first cut.
                static unsigned calls;
                calls=0;
                CpuBudget stop({},process_cpu_seconds,1.,[] {return ++calls>19 ? 2. : 0.;});
                require(!guarded.filter(std::span(moves).subspan(20000,1024),std::span(high).first(1024)) &&
                        CpuBudget::expired(),"Published interrupted zero-class path walk");
            }
            Probe probe(fault,tree.nodes.size(),patterns.masks.size());
            for(unsigned pass=0;pass<2;++pass) {
                const auto values=guarded.filter(moves,high).value();
                std::size_t protected_tips=0,drops=0;
                bool recovered=false;
                require(values.size()==moves.size(),"Short zero-class panel");
                for(std::size_t j=0;j<moves.size();++j) {
                    if(values[j]) {
                        require(same(*values[j],exact[j]),"Zero-class survivor drift");
                        protected_tips+=moves[j].target==tips[5000];
                    } else {
                        require(moves[j].target!=tips[5000] && std::isfinite(exact[j]) && exact[j]<high[j],
                                "Dropped an uncertain zero-class placement");
                        if(moves[j].pruned==tips[2] && moves[j].target==tips[2500]) recovered=true;
                        ++drops;
                    }
                }
                if(!pass || fault==Probe::none)
                    require(recovered,"Did not recover the finite W-conflict placement");
                require(protected_tips && (drops || (pass && fault==Probe::scale_cache)),
                        "Missing selective scale protection");
            }
            const auto reused=session.counters()[static_cast<std::size_t>(TimingCounter::spr_reused_scale_blocks)];
            require(probe.denied==(fault==Probe::scale_cache) && (reused!=0)==!probe.denied,
                    "Missing scale cache failure or reuse");
        }
    }
    transfer_identities(tree,patterns,model,tips,zero_class);
    if(!zero_class) transfer_stem_support(tree,patterns,model,tips);
    const DtlParameters rates{.14,.008,.023};
    // Enter through search, expire between measurement and readout and
    // compare the verified incumbent to a run funded only through NNI.
    const auto scan_to_panel=[&](const Tree& source,bool interrupt,unsigned workers=8,
                                 std::optional<double> profiled_eta={}) {
        auto options=x.options;
        options.spr_scoring_workers=workers;
        const auto prefix_count=1+NniCandidates(source).size().value();
        options.max_evaluations=prefix_count+(interrupt?1'000'000:0);
        SequenceLikelihood sequence(data,model,true,true,0,nullptr,8);
        sequence.set_model_fit_workers(8);
        UndatedDtl backend(x.species,x.quality,x.mapping,rates);
        TimingSession session(true);
        const auto after_measurement=+[] {
            const auto& counters=TimingSession::current()->counters();
            return counters[static_cast<std::size_t>(TimingCounter::spr_lg_early_targets)]?2.:0.;
        };
        CpuBudget clock({},process_cpu_seconds,1.,after_measurement);
        SearchResult result;
        if(profiled_eta) {
            if(*profiled_eta>0.) options.nni_batching=false;
            const FreeRateLine line{spec,params};
            SearchModel search{sequence,&backend,*profiled_eta,{},{}};
            search.profile_root_eta=true;
            search.free_rate_line=&line;
            result=search_joint(source,search,options);
            if(*profiled_eta>0.)
                require(std::isfinite(result.starting_objective) &&
                        session.counters()[static_cast<std::size_t>(TimingCounter::dtl_graft_scores)]==
                            (interrupt?160000u:0u),"Unexpected profiled LG lookahead");
        } else result=search_nni(source,sequence,&backend,0.,options);
        require(result.budget_exhausted && result.evaluations==prefix_count &&
                result.stop_reason==(interrupt?"max-wall-seconds":"max-evaluations") &&
                !session.counters()[static_cast<std::size_t>(TimingCounter::spr_dominated_bounds)] &&
                (after_measurement()>0.)==interrupt,"Incorrect transfer LG activation or speculative charge");
        return result;
    };
    const auto nni_only=scan_to_panel(tree,false);
    compare(nni_only,scan_to_panel(tree,true));
    if(zero_class) {
        // A genuine zero FreeRate class must still reach the guarded LG panel
        // when profiling is configured. Stop before any lookahead is charged.
        compare(nni_only,scan_to_panel(tree,true,8,0.));
    } else {
        compare(nni_only,scan_to_panel(tree,true,16));
        // A positive parent edge separates g16 from g0 and g1 until the NNI
        // puts all three on an identity path. SPR must still reach measurement.
        auto conflict=tree;
        conflict.nodes[tips[2]].length=0.;
        std::swap(conflict.nodes[tips[2]].label,conflict.nodes[tips[16]].label);
        const auto scores=nni_sequence_likelihoods(conflict,patterns,model,8).value();
        require(scores[*conflict.nodes[tips[2]].parent][1]==-INFINITY,"Missing LG NNI conflict");
        const auto baseline=scan_to_panel(conflict,false,8,.2);
        compare(baseline,scan_to_panel(conflict,true,8,.2));
    }
    const UndatedDtl dtl(x.species,x.quality,x.mapping,rates);
    std::vector<double> rec;
    {
        SprNeighborhoodStream stream(tree,dtl,SprCandidates(tree),8);
        for(auto move:moves) rec.push_back(stream.next(move,moves.size()-rec.size()).value().log_likelihood);
    }
    Ranks unfiltered;
    const auto insert=[&](Ranks& ranks,std::size_t j,double sequence) {
        JointScore score;
        score.sequence=sequence;
        score.reconciliation=rec[j];
        score.update_objective();
        for(unsigned k=0;k<3;++k) keep_candidate_score_prefix(ranks[k],Rank{j,score},k,k?4:8);
    };
    // Freeze cutoffs from a seed and protect exploration and ties.
    std::vector<double> floors(moves.size(),-INFINITY);
    SprClade screen{0.,0.};
    for(std::size_t j=0;j<moves.size();++j) {
        if(j==1024) {
            std::array<double,3> ranks{};
            for(unsigned k=0;k<3;++k) ranks[k]=candidate_component(unfiltered[k].front().score,k);
            screen.ranks=ranks;
        }
        if(screen.ranks && j%991) {
            floors[j]=screen.floor(rec[j]);
            if(j%769==0 && std::isfinite(floors[j])) floors[j]=std::min(floors[j],std::nextafter(exact[j],0.));
        }
        insert(unfiltered,j,exact[j]);
    }
    SprSequenceLikelihood batch(tree,patterns,model,0,8);
    {
        CpuBudget cpu(600.);
        require(!batch.enable_transfer_lg_screen(),"CPU budget bypassed");
    }
    {
        MemoryPlan plan;
        plan.limit=std::numeric_limits<std::size_t>::max();
        MemoryBudget budget(plan);
        require(!batch.enable_transfer_lg_screen(),"Memory plan bypassed");
    }
    {
        static unsigned polls;
        polls=0;
        CpuBudget stop({},process_cpu_seconds,1.,[] {return ++polls>2 ? 2. : 0.;});
        require(!batch.enable_transfer_lg_screen() && CpuBudget::expired(),"Missed transfer guard deadline");
    }
    {
        Probe probe(Probe::scales,tree.nodes.size(),patterns.masks.size());
        // A temporary buffer like stable_sort's must leave the panel fault armed.
        void* buffer=::operator new(64,std::nothrow);
        require(buffer!=nullptr,"Failed ordinary nothrow allocation");
        ::operator delete(buffer);
        require(!probe.denied,"Ordinary allocation consumed the panel fault");
        require(!batch.enable_transfer_lg_screen() && probe.denied,"Failed scale allocation admitted transfer");
    }
    require(!batch.enable_medium_screen() && batch.enable_transfer_lg_screen(),"Transfer LG guard unavailable");
    // An identity stem meeting an identity target must stay open even
    // under an impossible floor. Exercise finite and conflicting joins
    // as well as both ways a positive edge can supply support.
    {
        std::vector<SprMove> corner;
        std::vector<double> oracle;
        for(std::size_t j=0;j<moves.size();++j) {
            const auto [u,v]=moves[j];
            if((u==tips[0] && (v==tips[4] || v==tips[16] || v==tips[17])) ||
               (u==tips[2] && v==tips[16])) {
                corner.push_back(moves[j]);
                oracle.push_back(exact[j]);
            }
        }
        require(corner.size()==4,"Missing guarded corner placements");
        const auto kept=batch.filter(corner,std::vector<double>(4,0.)).value();
        unsigned finite=0,conflict=0,pruned=0;
        for(std::size_t j=0;j<corner.size();++j) {
            const auto [u,v]=corner[j];
            if(tree.nodes[u].length==0. && tree.nodes[v].length==0.) {
                require(kept[j] && same(*kept[j],oracle[j]),"Lost identity pair");
                if(std::isfinite(oracle[j])) ++finite;
                else if(oracle[j]==-INFINITY) ++conflict;
            } else if(!kept[j] && std::isfinite(oracle[j]) && oracle[j]<0.) ++pruned;
        }
        require(finite==1 && conflict==1 && pruned==2,"Missing mixed-edge guard coverage");
    }
    if(!zero_class) {
        // A positive-rate panel with a partial last block uses the same
        // scale guard when the full table does not fit.
        SprSequenceLikelihood fallback(tree,patterns,model,0,8);
        require(fallback.enable_transfer_lg_screen(),"Missing positive-rate guard");
        Probe probe(Probe::scale_cache,tree.nodes.size(),patterns.masks.size());
        TimingSession session(true);
        for(unsigned pass=0;pass<2;++pass) {
            const auto values=fallback.filter(moves,floors).value();
            require(probe.denied && values.size()==moves.size(),"Missing positive-rate scale fallback");
            for(std::size_t j=0;j<values.size();++j)
                require(values[j]?same(*values[j],exact[j]):std::isfinite(exact[j]) && exact[j]<floors[j],
                        "Block scales changed a positive-rate placement");
        }
        require(!session.counters()[static_cast<std::size_t>(TimingCounter::spr_reused_scale_blocks)],
                "Failed scale allocation published a table");
    }
    {
        SprSequenceLikelihood fallback(tree,patterns,model,0,8);
        require(fallback.enable_transfer_lg_screen(),"Missing transfer fallback guard");
        Probe probe(Probe::hints,tree.nodes.size(),patterns.masks.size());
        for(unsigned pass=0;pass<2;++pass) {
            const auto values=fallback.filter(moves,floors).value();
            require(probe.denied && !probe.bank && values.size()==moves.size(),"Missing transfer table fault");
            for(std::size_t j=0;j<values.size();++j)
                require(values[j]?same(*values[j],exact[j]):std::isfinite(exact[j]) && exact[j]<floors[j],
                        "Incomplete target table changed transfer results");
        }
    }
    TimingSession timing(true);
    const auto& early=timing.counters()[static_cast<std::size_t>(TimingCounter::spr_lg_early_targets)];
    // Each cut has a mandatory placement (every 991st floor is open).
    // Count one fused sibling instead of the suppressed parent, then
    // each ancestor below the root, for every real compressed pattern.
    std::size_t path_sites=0;
    for(std::size_t j=0;j<moves.size();++j) if(!j || moves[j-1].pruned!=moves[j].pruned)
        for(auto id=*tree.nodes[moves[j].pruned].parent;id!=tree.root;id=*tree.nodes[id].parent)
            path_sites+=patterns.masks.size();
    for(unsigned pass=0;pass<2;++pass) {
        SprSequenceLikelihood::Filtered rebuilt;
        if(pass) {
            // The first pass populated the source and hint caches. Deny
            // just the changed rows on the same reopened, ranked panel.
            Probe fault(Probe::measured,tree.nodes.size(),patterns.masks.size());
            rebuilt=batch.filter(moves,floors).value();
            require(fault.bank && fault.denied && !fault.shared && !fault.restored_sites &&
                    rebuilt.size()==moves.size(),"Missing transfer path fallback");
        }
        Probe probe(pass?Probe::source_view:Probe::none,tree.nodes.size(),patterns.masks.size());
        {
            static unsigned calls;
            calls=0;
            CpuBudget stop({},process_cpu_seconds,1.,[] {return ++calls>5 ? 2. : 0.;});
            // A partially written bank must not survive reassignment
            // to different cuts, even when every block has the same size.
            std::ranges::reverse(moves);
            std::ranges::reverse(floors);
            require(!batch.filter(moves,floors),"Published interrupted transfer panel");
            std::ranges::reverse(moves);
            std::ranges::reverse(floors);
        }
        require(!probe.restored_sites && probe.bank==(pass!=0),"Wrong interrupted path dispatch");
        const auto previous=early;
        const auto values=batch.filter(moves,floors).value();
        require(probe.bank==(pass!=0) && !probe.shared && probe.restored_sites==(pass?path_sites:0) &&
                values.size()==moves.size() && early>previous,"Wrong transfer LG dispatch");
        require(bool(probe.full_hits)==bool(pass) && bool(probe.half_hits)==bool(pass),
                "Wrong transfer source reuse on protected targets or zero-rate classes");
        const auto reused=timing.counters()[static_cast<std::size_t>(TimingCounter::spr_reused_scale_blocks)];
        require(reused==(pass?2u:0u)*((patterns.masks.size()+7)/8),
                "Transfer guard did not reuse exactly the completed scale blocks");
        Ranks filtered;
        std::size_t conflicts=0,reopen=0;
        for(std::size_t j=0;j<moves.size();++j) {
            if(pass) require(values[j].has_value()==rebuilt[j].has_value() &&
                             (!values[j] || same(*values[j],*rebuilt[j])),"Transfer path fallback drift");
            if(values[j]) {
                require(same(*values[j],exact[j]),"Transfer LG survivor changed");
                conflicts+=exact[j]==-INFINITY;
                insert(filtered,j,*values[j]);
            } else {
                require((tree.nodes[moves[j].pruned].length!=0. || tree.nodes[moves[j].target].length!=0.) &&
                        std::isfinite(exact[j]) && std::nextafter(exact[j],0.)<floors[j],
                        "Lost transfer LG conflict, tie or protected target");
                if(!pass && j%257==0) {floors[j]=exact[j];++reopen;}
            }
        }
        require(conflicts && (pass || reopen),"Missing conflict or reopened target");
        for(unsigned k=0;k<3;++k) for(std::size_t i=0;i<unfiltered[k].size();++i)
            require(unfiltered[k][i].ordinal==filtered[k].at(i).ordinal,"Transfer LG shortlist drift");
        if(pass) std::cout<<"Transfer LG patterns="<<patterns.masks.size()<<" moves="<<moves.size()
                          <<" restored full projections="<<probe.restored_sites<<'\n';
    }
}

void profiled_x1(Fixture x,bool conflict=false) {
    auto& data=x.data;
    for(unsigned i=1;i<8192;++i) if(i%4)
        data.masks.at("g"+std::to_string(i))=data.masks.at("g"+std::to_string(i-i%4));
    if(conflict) {
        // The source separates g0 from the zero path to g2. Exchanging
        // g1 with that path makes the first cherry impossible. A distant
        // zero target also forces an ordinary SPR recheck in the first cut.
        auto tips=postorder(x.tree);
        std::erase_if(tips,[&](auto id){return !x.tree.nodes[id].leaf();});
        for(auto id:{tips[0],tips[2],*x.tree.nodes[tips[2]].parent,tips[16]})
            x.tree.nodes[id].length=0.;
        data.masks.at("g2").back()=data.masks.at("g0").back()==1?2:1;
        data.masks.at("g16").back()=data.masks.at("g2").back();
        x.options.nni_batching=false;
        const auto patterns=compress_patterns(data);
        const auto nni_scores=nni_sequence_likelihoods(x.tree,patterns,x.model,8).value();
        require(nni_scores[*x.tree.nodes[tips[0]].parent][1]==-INFINITY &&
                ZeroLengthSpr(x.tree,patterns).impossible({tips[0],tips[16]}),
                "Missing conflicting NNI or SPR midpoint");
    }
    const auto spec=parse_model("GTR+R4",Datatype::dna);
    const auto nni=NniCandidates(x.tree).size().value();
    // Stop three placements into a new cut, where the ordinary scan
    // switches from graft scores to direct reconciliation.
    SprCandidates cursor(x.tree);
    std::size_t count=cursor.skip_deferred(640'000);
    const auto cut=cursor.move().pruned;
    while(cursor.next_deferred() && cursor.move().pruned==cut) ++count;
    count+=3;
    std::uint64_t rechecks=0;
    const auto run=[&](bool allow,Probe::Fault fault=Probe::none) {
        auto options=x.options;
        if(!allow) --options.root_cache.entries; // No root trials in this scan.
        options.max_evaluations=1+nni+count;
        SequenceLikelihood seq(data,x.model,true,true,0,nullptr,8);
        if(conflict) seq.set_model_fit_workers(8);
        UndatedDtl dtl(x.species,x.quality,x.mapping,{.14,.008,.023});
        SubstitutionParameters parameters;
        const FreeRateLine line{spec,parameters};
        SearchModel model{seq,&dtl,.2,{},{}};
        model.free_rate_line=&line;
        model.profile_root_eta=true;
        model.eta_penalty=.41;model.eta_precision=3.5;model.eta_center=.37;
        TimingSession timing(true);
        Probe probe(fault,x.tree.nodes.size(),seq.pattern_count());
        const auto result=search_joint(x.tree,model,options);
        const auto calls=timing.phases()[static_cast<std::size_t>(TimingPhase::sequence_evaluate)].calls;
        if(!allow) rechecks=calls;
        require(std::isfinite(result.starting_objective) && calls==rechecks,
                "Profiled X1 lost a full sequence recheck");
        const auto drops=timing.counters()[static_cast<std::size_t>(TimingCounter::spr_dominated_bounds)];
        const auto grafts=timing.counters()[static_cast<std::size_t>(TimingCounter::dtl_graft_scores)];
        std::cout<<"Profiled X1 allowed="<<allow<<" generated="<<generated()<<" grafts="<<grafts<<" dropped="<<drops<<" objective="<<result.score.objective<<std::endl;
        require(probe.denied==(fault!=Probe::none) &&
                (allow && !probe.denied ? drops && drops<count : !drops),"Unexpected profiled X1 dispatch");
        require(grafts==count-3 && generated()==count+1 && result.topology_candidates==nni+generated() &&
                result.evaluations==options.max_evaluations && result.stop_reason=="max-evaluations",
                "Profiled X1 accounting changed");
        return result;
    };
    const auto exact=run(false);
    compare(exact,run(true));
    if(conflict) compare(exact,run(true,Probe::scales));
}

void activated_screen() {
    Fixture x(8192);
    constexpr std::size_t width=150000;
    auto lg=make_substitution(parse_model("LG+R4",Datatype::aa),Datatype::aa);
    const auto wag=make_substitution(parse_model("WAG+R4",Datatype::aa),Datatype::aa);
    require(SprClade::supported(x.tree,lg,width) && !SprClade::supported(x.tree,wag,width),
            "Wrong LG exchangeability guard");
    lg.rates.back()=101.;
    require(!SprClade::supported(x.tree,lg,width),"High-rate LG admitted to DNA screening");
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
    const auto order=postorder(x.tree);
    {
        const auto original=x.model;
        x.model.rates={.17535019460165005,.52012876818878528,1.0899824096047761,5197.9006925189688};
        x.model.weights={.39768942555517184,.32421258051475921,.27800976464950627,8.8229280562661304e-05};
        high_rate_guards(x);
        // Identical sister observations give binding ties and informative slow classes.
        const auto data=x.data;
        for(unsigned i=1;i<8192;++i) if(i%4)
            x.data.masks.at("g"+std::to_string(i))=x.data.masks.at("g"+std::to_string(i-i%4));
        clade_replay(x);
        dna_panel_reuse(x,8);
        dna_panel_reuse(x,32);
        clade_replay(x,true);
        compare(run(7,width,false),run(8,width,true));
        compare(run(7,0,false),run(8,width,true,during_fill));
        // The full edge is safe, but its slowest half projection is too small.
        SubstitutionParameters p;
        p.exchangeabilities[0]=1.e-5;
        p.free_rate_rates=x.model.rates;
        p.free_rate_weights=x.model.weights;
        x.model=make_substitution(parse_model("GTR+R4",Datatype::dna),Datatype::dna,p);
        x.tree.nodes[order[256]].length=2.e-6;
        const auto slow=x.model.rates.front();
        require(x.model.transition(2.e-6*slow)[1]>=1.e-12 && x.model.transition(1.e-6*slow)[1]<1.e-12,
                "Missing unsafe half projection");
        compare(run(7,width,false),run(8,width,false));
        x.tree.nodes[order[256]].length=.075;
        x.model=original;
        x.data=data;
    }
    auto& edge=x.tree.nodes.at(order.front());
    edge.length=1.e-300;
    require(!SprClade::supported(x.tree,x.model,width),"Underflowing midpoint admitted");
    edge.length=0.;
    require(SprClade::supported(x.tree,x.model,width),"Isolated zero disabled the entire scan");
    compare(run(7,width,false),run(8,width,true));
    x.tree.nodes[*edge.parent].length=0.;
    require(!SprClade::supported(x.tree,x.model,width),"Zero chain admitted");
    compare(run(7,width,false),run(8,width,false));
    x.tree.nodes[*edge.parent].length=.075;
    // Joining distant incompatible tips makes a nonfinite midpoint in
    // the first cut. The entire speculative panel must be abandoned.
    auto& other=x.tree.nodes[order[31]];
    require(other.leaf() && x.data.masks.at(other.label)!=x.data.masks.at(edge.label),
            "Missing zero conflict");
    other.length=0.;
    require(SprClade::supported(x.tree,x.model,width),"Missing speculative fallback case");
    compare(run(7,width,false),run(8,width,false));
    other.length=.075;
    zero_guards(x);
    compare(run(7,width,false),run(8,width,true));
}

void worker_limits() {
    Fixture x;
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
}

// Sections share no state, so CTest can run each in its own process.
struct Section {std::string_view name;void (*run)();};
constexpr Section sections[]{
    {"kernels",[] {
        protein_projections();
        spr_products<4>();spr_products<20>();
        Fixture x;
        admission(x);
        native_lg_controls();
        native_lg_panel(x);
        single_dna_conflicts();
    }},
    {"medium_x1",[] {medium_x1_search();medium_x1_search(0.);}},
    {"clades",[] {Fixture x;clade_guards(x);clade_hierarchy(x);clade_replay(x);}},
    {"many_core_dna",[] {many_core_panels({false});}},
    {"many_core_lg",[] {many_core_panels({true});}},
    {"profiled_x1",[] {Fixture x(8192);profiled_x1(x);profiled_x1(x,true);}},
    {"wide_lg",[] {wide_lg_stream(Fixture(8192));}},
    {"transfer_lg",[] {transfer_lg(Fixture(8192),false);}},
    {"transfer_lg_zero",[] {transfer_lg(Fixture(8192),true);}},
    {"lg_certificates",[] {Fixture x(8192);lg_certificates(x);lg_scale_retry(x);}},
    {"activated_screen",activated_screen},
    {"worker_limits",worker_limits},
};

}

// Without arguments, run every section. CTest passes one section and the
// number it registered, so a section missing from CMake fails the suite.
int main(int argc,char** argv) try {
    require(argc==1 || argc==3,"Expected no arguments or a section and the section count");
    require(argc==1 || std::to_string(std::size(sections))==argv[2],"CTest and spr_boundary sections differ");
    bool found=false;
    for(const auto& section:sections) if(argc==1 || section.name==argv[1]) {
        found=true;
        section.run();
        std::cout<<"SPR boundary section "<<section.name<<" passed"<<std::endl;
    }
    require(found,"Unknown spr_boundary section");
    return 0;
} catch(const std::exception& e) {
    std::cerr<<e.what()<<'\n';
    return 1;
}
