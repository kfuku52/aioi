#include "aioi/detail/cpu_budget.hpp"
#include "aioi/detail/free_rate_line.hpp"
#include <algorithm>
#include <cfenv>
#include <cmath>
#include <iostream>
#include <numeric>
#include <stdexcept>

namespace {
using namespace aioi;
void require(bool ok,const char* message) {
    if(!ok) throw std::runtime_error(message);
}
void near(double x,double y,const char* message,double tolerance=1e-11) {
    require(std::abs(x-y)<=tolerance,message);
}
std::string subtree(unsigned start,unsigned size,double length) {
    if(size==1) return "g"+std::to_string(start)+":"+std::to_string(length);
    const auto half=size/2;
    return "("+subtree(start+half,half,length)+","+subtree(start,half,length)+")";
}
Tree balanced(unsigned tips,double length) {
    auto tree=parse_newick(subtree(0,tips,length)+";",false);
    for(auto& node:tree.nodes) if(node.parent && !node.leaf()) node.length=0.;
    return tree;
}
using Columns=std::vector<std::pair<std::string,std::size_t>>;
Alignment alignment(const Columns& columns,Datatype type) {
    std::string fasta;
    for(std::size_t t=0;t<columns.front().first.size();++t) {
        fasta+=">g"+std::to_string(t)+"\n";
        for(const auto& [sites,count]:columns) fasta.append(count,sites.at(t));
        fasta+='\n';
    }
    return parse_fasta(fasta,type==Datatype::dna?"dna":"aa");
}

void check_proxy(Datatype type) {
    const bool dna=type==Datatype::dna;
    const auto model=parse_model(dna?"GTR+R4":"LG+R4",type);
    const auto tree=balanced(8,.1);
    // The two middle columns both cost one change. Half coverage doubles
    // the latter's proxy. A partial ambiguity intersects the consensus.
    const auto patterns=compress_patterns(alignment({{dna?"RAAAAAAA":"BDDDDDDD",28},
        {"CAAAAAAA",34},{dna?"CAAA-?N-":"CAAA-?X-",10},{"CACACACA",28},{"--------",13}},type));
    require(patterns.weights.size()==5,"pattern compression fixture");
    SubstitutionParameters p;
    p.free_rate_rates={.04,.25,1,3000};
    p.free_rate_weights={.3,.3,.4,.0001};
    const auto original=make_substitution(model,type,p);
    const auto factor=detail::split_free_rate(tree,patterns,original,p);
    require(factor.has_value(),"missing split of repeated gappy columns");
    const auto trial=make_substitution(model,type,p);
    // The cuts move from 30/60 to 28/62. Only the last class can split.
    const double mean=(10*3.+28*4.5)/38;
    const double weights[]{.28,.34,.10,.28};
    const double raw[]{original.rates[0],original.rates[1],
                       original.rates[2]*3/mean,original.rates[2]*4.5/mean};
    for(unsigned i=0;i<4;++i) {
        near(trial.weights[i],weights[i],"wrong boundary or multiplicity");
        near(trial.rates[i] * *factor,raw[i],"incorrect coverage or split scaling");
    }
    // All three groups can split. The first has the greatest deviance
    // reduction despite the larger absolute gap in the last group. Its
    // upper rate crosses the second rate, which must keep its own weight.
    const auto varied=alignment({{"AAAAAAAA",12},{"CAAAAAAA",18},{"CACAAAAA",12},
                                 {"CACACAAA",18},{"CACACACA",20},{"CA------",20}},type);
    p.free_rate_rates={.23,.25,1,3000};
    p.free_rate_weights={.3,.3,.4,.0001};
    const auto crossed=make_substitution(model,type,p);
    require(detail::split_free_rate(tree,compress_patterns(varied),crossed,p).has_value(),"missing competitive split");
    const auto ordered=make_substitution(model,type,p);
    const double expected[]{.12,.30,.18,.40};
    for(unsigned i=0;i<4;++i) near(ordered.weights[i],expected[i],"wrong Poisson winner or rate order");

    // Reject 7/40 (<8 sites) and 9/600 (<2%). The largest gap at the
    // second boundary remains between one and three changes.
    for(const auto size:{100u,1500u}) {
        const unsigned small=size==100?7:9;
        const auto data=alignment({{"AAAAAAAA",size*3/10},{"CAAAAAAA",size*3/10},
                                   {"CACACAAA",small},{"CACACACA",size*4/10-small}},type);
        require(!detail::split_free_rate(tree,compress_patterns(data),original,p),"undersized split");
    }
}

double ticks=0;
double clock_step() {return ticks++;}
void check_gate() {
    const auto tree=balanced(8,.1);
    const auto data=alignment({{"AAAAAAAA",25},{"CAAAAAAA",25},{"CACAAAAA",20},{"CACACACA",30}},Datatype::dna);
    auto run=[&](std::string name,std::vector<double> rates,std::vector<double> weights,bool timeout=false) {
        const auto model=parse_model(name,Datatype::dna);
        SubstitutionParameters p;
        p.free_rate_rates=rates;
        p.free_rate_weights=weights;
        SequenceLikelihood seq(data,make_substitution(model,Datatype::dna,p));
        SearchResult result;
        result.tree=tree;
        result.score=score_tree(tree,seq,nullptr,0);
        detail::FreeRateRestart restart;
        detail::FreeRateLine line{model,p,&restart};
        const bool complete=line.scale(seq,result,[](const Tree&,JointScore&)->bool {
            throw std::runtime_error("ineligible or expired restart scored");
        },[]{});
        require(complete!=timeout && result.budget_exhausted==timeout && restart.attempted==timeout &&
                !restart.evaluated && !restart.accepted && p.free_rate_rates==rates &&
                p.free_rate_weights==weights,"restart eligibility or deadline");
    };
    run("GTR+R4",{.1,.2,1,100},{5,6,8,1}); // exactly 5% weight
    run("GTR+R4",{1,1,1,25},{20,30,50,1}); // exactly 20% of mean
    run("GTR+R4",{0,.2,1,100},{25,25,50,1});
    run("GTR+R4+I",{.1,.2,1,100},{25,25,50,1});
    run("GTR+R3",{.1,.2,100},{50,50,1});
    run("HKY+R4",{.1,.2,1,100},{25,25,50,1});
    detail::CpuBudget budget({},clock_step,3.,clock_step);
    run("GTR+R4",{.1,.2,1,100},{25,25,50,1},true);
}

void check_trial(Datatype type,bool genuine_rare,unsigned budget,bool fail=false) {
    const auto model=parse_model(type==Datatype::dna?"GTR+R4":"LG+R4",type);
    constexpr unsigned tips=64;
    const auto tree=balanced(tips,genuine_rare?.045:.25);
    Columns cols;
    for(unsigned changes:genuine_rare?std::array{0u,1u,2u,3u}:std::array{0u,2u,5u,24u}) {
        std::string col(tips,'A');
        for(unsigned j=0;j<changes;++j) col[2*j]='C';
        cols.emplace_back(col,25);
    }
    if(genuine_rare) {
        std::string rare;
        for(unsigned i=0;i<tips;++i) rare+="ACGT"[i%4];
        cols.emplace_back(rare,1);
    }
    const auto data=alignment(cols,type);
    auto patterns=compress_patterns(data);
    SubstitutionParameters state;
    // Fastest is deliberately not the unit anchor.
    state.free_rate_rates={genuine_rare?52.:4000.,.02,.16,1.};
    state.free_rate_weights={genuine_rare?.02:.00024,.5,.5,1.};
    const auto old=state;
    const auto start=make_substitution(model,type,state);
    auto last=patterns;
    last.masks={patterns.masks.back()};
    last.weights={1};
    auto fast=start;
    fast.rates={start.rates.back()};
    fast.weights={1};
    const auto posterior=start.weights.back()*std::exp(reference_sequence_log_likelihood(tree,last,fast)
                            -reference_sequence_log_likelihood(tree,last,start));
    require(genuine_rare?posterior>.99:posterior<1e-6,"fixture lacks expected fast-class membership");

    SequenceLikelihood seq(data,start);
    const auto species=parse_newick("(A,B);",true);
    QualityResult quality;
    quality.species["A"].detection=quality.species["B"].detection=.9;
    std::map<std::string,std::string> mapping;
    for(unsigned i=0;i<tips;++i) mapping["g"+std::to_string(i)]=i<tips/2?"A":"B";
    UndatedDtl dtl(species,quality,mapping,{.1,.05,.2});
    SearchResult result;
    result.tree=tree;
    result.score=score_tree(tree,seq,&dtl,.1,2.);
    const auto initial=result.score;
    detail::FreeRateRestart restart;
    const detail::FreeRateLine line{model,state,&restart};
    unsigned accepted=0;
    auto evaluate=[&](const Tree& trial,JointScore& score) {
        if(result.evaluations>=budget) return false;
        ++result.evaluations;
        score=score_tree(trial,seq,&dtl,.1,2.);
        if(fail) throw std::logic_error("test interruption after scoring");
        require(genuine_rare?score.objective<initial.objective:score.objective>initial.objective,
                "unexpected real likelihood direction");
        return true;
    };
    try {
        const auto complete=line.scale(seq,result,evaluate,[&]{++accepted;});
        require(!fail && complete==(budget!=0),"trial completion");
    } catch(const std::logic_error&) {if(!fail) throw;}
    const bool gain=budget && !fail && !genuine_rare;
    require(restart.attempted && restart.evaluated==(budget && !fail) && restart.accepted==gain &&
            accepted==unsigned(gain) && result.branch_updates==(gain?tips:0),"trial accounting");
    require(canonical_newick(tree,false)==canonical_newick(result.tree,false) &&
            result.score.reconciliation==initial.reconciliation && result.score.parameter_prior==initial.parameter_prior &&
            result.score.ascertainment_correction==initial.ascertainment_correction,"topology or DTLX changed");
    if(!gain) {
        require(state.free_rate_rates==old.free_rate_rates && state.free_rate_weights==old.free_rate_weights &&
                canonical_newick(tree)==canonical_newick(result.tree) && result.score.objective==initial.objective,
                "lost incumbent on rollback");
    } else {
        require(state.free_rate_rates.back()==1 && state.free_rate_weights.back()==1,"lost optimizer anchor");
        const double factor=.25*start.rates[0]+.25*start.rates[1]+.5*start.rates[2];
        for(const auto& node:result.tree.nodes) if(node.parent)
            near(*node.length,node.leaf()?.25*factor:0.,"incorrect length compensation");
        const std::vector<double> lengths(tree.nodes.size(),.25);
        require(line.extend(seq,result,old,lengths,evaluate,[]{}),"extrapolated across reordered classes");
    }
    require(line.scale(seq,result,evaluate,[&]{++accepted;}) && result.evaluations==budget &&
            accepted==unsigned(gain),"restart repeated");
    const auto final=make_substitution(model,type,state);
    near(std::inner_product(final.rates.begin(),final.rates.end(),final.weights.begin(),0.),1.,"mixture mean");
    const auto reference=reference_sequence_log_likelihood(result.tree,patterns,final);
    near(result.score.sequence,reference,"returned score",1e-8);
    near(seq.evaluate(result.tree),reference,"stale sequence model",1e-8);
    auto probe=tree;
    probe.nodes[tree.nodes[tree.root].children[0]].length=.01;
    near(seq.evaluate(probe),reference_sequence_log_likelihood(probe,patterns,final),"stale branch cache",1e-8);
}

const detail::FreeRateRestart* observed=nullptr;
double score_clock() {return static_cast<double>(observed->checks);}

void check_projection() {
    const auto model=parse_model("LG+R4",Datatype::aa);
    const auto data=alignment({{"AAAAAAAA",64},{"AAAAAAAX",8}},Datatype::aa);
    const auto patterns=compress_patterns(data);
    const auto original=balanced(8,.1);
    const auto edge=original.nodes[original.root].children.front();
    const auto tip=original.nodes[original.nodes[edge].children.front()].children.front();
    // Anchor in the middle of the sorted rates. Constant sites favor a
    // further shift to the slow class, a reverse tilt loses at both scales.
    SubstitutionParameters initial;
    initial.free_rate_rates={2.4,.1,.44,1};
    initial.free_rate_weights={1.4,.5,1.2,1};
    auto run=[&](std::string_view kind,unsigned spare,unsigned checks,bool accept=false,double deadline=10.) {
        auto state=initial;
        auto tree=original;
        if(kind=="upper") tree.nodes[tip].length=10;
        if(kind=="zero rate") state.free_rate_rates[1]=0;
        const auto start=state;
        const auto basis=make_substitution(model,Datatype::aa,state);
        SequenceLikelihood seq(data,basis);
        SearchResult result;
        result.tree=tree;
        result.score=score_tree(tree,seq,nullptr,.3,2.);
        result.evaluations=10;
        near(seq.edge_likelihood(tree,edge).evaluate(0.),result.score.sequence,"warm edge",1e-8);
        const auto true_score=result.score;
        if(kind=="stale score") {
            result.score.sequence+=.1;
            result.score.update_objective();
        }
        const auto baseline=result.score;
        auto prior=state;
        auto from=tree;
        prior.free_rate_weights[1]+=(kind=="loss" || kind=="upper")?.001:-.001;
        if(kind=="flat") prior=state;
        if(kind=="root") from.root=edge;
        if(kind=="label") from.nodes[tip].label="other";
        if(kind=="order") std::swap(from.nodes[from.root].children[0],from.nodes[from.root].children[1]);
        if(kind=="cross") std::swap(prior.free_rate_rates[0],prior.free_rate_rates[1]);
        if(kind=="tie") prior.free_rate_rates[0]=prior.free_rate_rates[1]*(1+1e-13);
        if(kind=="zero") prior.free_rate_rates[1]=0;
        if(kind=="weight") prior.free_rate_weights[0]=1e9;
        if(kind=="nan") prior.free_rate_rates[1]=NAN;
        if(kind=="anchor") prior.free_rate_rates.back()=.8;
        if(kind=="length") from.nodes[edge].length=11;
        if(kind=="inf") from.nodes[edge].length=INFINITY;
        if(kind=="missing") from.nodes[edge].length.reset();
        auto live=basis;
        if(kind=="stale model") live.weights[0]*=.9;
        detail::FreeRateRestart restart;
        if(kind!="off") restart.plateau_data=&data;
        restart.accepted=kind!="inactive";
        restart.just_reanchored=kind=="split";
        const detail::FreeRateLine line{model,state,&restart};
        observed=&restart;
        detail::CpuBudget budget({},clock_step,deadline==0?1.:deadline,deadline==0?clock_step:score_clock);
        const int rounding=std::fegetround();
        if(kind=="rounding") require(std::fesetround(FE_DOWNWARD)==0,"set test rounding");
        const bool complete=line.project(seq,live,result,from,prior,.004,10+spare,
            [&](const char* event){result.trace.emplace_back(event);});
        if(kind=="rounding") require(std::fesetround(rounding)==0,"restore rounding");
        budget.finish_search();
        observed=nullptr;
        const bool timeout=deadline<=checks;
        require(complete!=timeout && result.budget_exhausted==timeout &&
                (!timeout || (result.stop_reason=="max-wall-seconds" && result.trace.back()=="r4-plateau-timeout")),
                "plateau deadline");
        require(result.evaluations==10+checks && restart.checks==checks && restart.jumps==unsigned(accept) &&
                result.branch_updates==(accept?8:0),"plateau work");
        require(result.tree.root==tree.root && canonical_newick(tree,false)==canonical_newick(result.tree,false) &&
                result.score.parameter_prior==baseline.parameter_prior && !result.accepted_moves &&
                state.free_rate_rates==start.free_rate_rates,"plateau changed fixed terms");
        const auto final=make_substitution(model,Datatype::aa,state);
        if(!accept) {
            require(state.free_rate_weights==start.free_rate_weights && canonical_newick(result.tree)==canonical_newick(tree) &&
                    result.score.sequence==baseline.sequence && result.score.objective==baseline.objective &&
                    restart.gain==0,"plateau rollback");
            if(kind=="stale score") require(result.trace.back()=="r4-plateau-unverified","missed stale score");
            if(kind=="loss" && !timeout) require(result.trace.back()=="r4-plateau-reject","missing rejection");
        } else {
            require(result.score.objective>baseline.objective+1e-8 && result.trace.back()=="r4-plateau-accept" &&
                    state.free_rate_weights.back()==1,"plateau acceptance");
            near(std::accumulate(final.weights.begin(),final.weights.end(),0.),1.,"weight sum");
            near(std::inner_product(final.rates.begin(),final.rates.end(),final.weights.begin(),0.),1.,"rate mean");
            for(std::size_t i=0;i<tree.nodes.size();++i) if(tree.nodes[i].parent) {
                if(*tree.nodes[i].length==0) require(*result.tree.nodes[i].length==0,"zero edge changed");
                for(unsigned k=0;k<4;++k)
                    near(*result.tree.nodes[i].length*final.rates[k],*tree.nodes[i].length*basis.rates[k],"distance");
            }
        }
        const double expected=accept?result.score.sequence:true_score.sequence;
        near(reference_sequence_log_likelihood(result.tree,patterns,final),expected,"plateau score",1e-8);
        near(seq.evaluate(result.tree),expected,"plateau stale kernel",1e-8);
        auto probe=result.tree;
        probe.nodes[edge].length=.03;
        near(seq.edge_likelihood(result.tree,edge).evaluate(.03),
             reference_sequence_log_likelihood(probe,patterns,final),"plateau stale profile",1e-8);
    };
    for(auto kind:{"off","inactive","split","flat","root","label","order","cross","tie","zero","zero rate",
                   "anchor","weight","nan","length","missing","inf","upper","stale model","rounding"})
        run(kind,3,0);
    run("stale score",3,1);
    run("gain",1,0);
    run("gain",2,2,true);
    run("loss",2,2);
    run("loss",3,3);
    run("gain",3,0,false,0.);
    run("gain",3,1,false,1.);
    run("gain",3,2,false,2.);
    run("loss",3,3,false,3.);
}

void check_plateau_search() {
    const auto data=alignment({{"AAAA",641},{"AILV",127}},Datatype::aa);
    const auto tree=balanced(4,.1);
    const auto model=parse_model("LG+R4",Datatype::aa);
    const auto species=parse_newick("(A,B);",true);
    QualityResult quality;
    quality.species["A"].detection=quality.species["B"].detection=.9;
    UndatedDtl dtl(species,quality,{{"g0","A"},{"g1","A"},{"g2","B"},{"g3","B"}},{.1,.05,.2});
    // Exercise the search loop below the CLI size gate. Start just after
    // recovery and take deliberately small, fully scored weight steps.
    auto run=[&](SearchOptions options,bool enabled) {
        SubstitutionParameters p;
        p.free_rate_rates={.06,.22,.5,1};
        p.free_rate_weights={.11/.23,.32/.23,.34/.23,1};
        SequenceLikelihood seq(data,make_substitution(model,Datatype::aa,p));
        detail::FreeRateRestart restart;
        restart.attempted=restart.evaluated=restart.accepted=true;
        if(enabled) restart.plateau_data=&data;
        const detail::FreeRateLine line{model,p,&restart};
        SearchModel search{seq,&dtl,.5};
        search.free_rate_line=&line;
        search.fit_sequence_parameters=[&](const Tree& t,JointScore& score,std::size_t& used,std::size_t limit) {
            if(used>=limit) return false;
            score=score_tree(t,seq,&dtl,.5);
            ++used;
            return true;
        };
        search.fit_parameters=[&](const Tree& t,JointScore& score,std::size_t& used,std::size_t limit) {
            if(used>=limit) return false;
            p.free_rate_weights[0]+=.00015;
            seq.set_substitution(make_substitution(model,Datatype::aa,p));
            return search.fit_sequence_parameters(t,score,used,limit);
        };
        auto result=search_joint(tree,search,options);
        const auto final=make_substitution(model,Datatype::aa,p);
        near(reference_sequence_log_likelihood(result.tree,seq.compressed_patterns(),final),
             result.score.sequence,"plateau search model",1e-8);
        near(score_tree(result.tree,seq,&dtl,.5).objective,result.score.objective,"plateau search score",1e-8);
        require(result.evaluations<=options.max_evaluations,"plateau exceeded search budget");
        return std::pair{std::move(result),restart};
    };
    SearchOptions options;
    options.freerate_scale_step=true;
    options.max_rounds=2;
    const auto [base,off]=run(options,false);
    require(!off.pairs && base.stop_reason=="max-rounds","unexpected control stop");
    // Include the branch optimizer's reserved verification slot at the cap.
    for(auto cap:{base.evaluations-1,base.evaluations,base.evaluations+1}) {
        options.max_evaluations=cap;
        const auto [control,unused]=run(options,false);
        const auto [limited,state]=run(options,true);
        require(!state.checks && !state.jumps && limited.evaluations==control.evaluations &&
                limited.branch_updates==control.branch_updates && limited.trace==control.trace &&
                limited.stop_reason==control.stop_reason && canonical_newick(limited.tree)==canonical_newick(control.tree),
                "plateau changed a branch-budget checkpoint");
    }
    options.max_evaluations=base.evaluations+2;
    const auto [jump,state]=run(options,true);
    require(state.pairs==1 && state.checks==2 && state.jumps==1 && state.gain>1e-8 &&
            jump.evaluations==options.max_evaluations && jump.stop_reason=="max-rounds" &&
            jump.score.reconciliation==base.score.reconciliation && jump.accepted_moves==base.accepted_moves &&
            jump.trace.size()==base.trace.size()+2 && std::equal(base.trace.begin(),base.trace.end()-1,jump.trace.begin()) &&
            jump.trace[jump.trace.size()-2].find("r4-plateau-accept")!=std::string::npos,"missing verified jump");
    near(jump.score.objective-base.score.objective,state.gain,"plateau gain accounting");
    options.max_evaluations=10000;
    options.max_rounds=3;
    const auto [continued,next]=run(options,true);
    require(next.pairs==1 && continued.completed_neighborhoods==3 &&
            continued.topology_candidates>jump.topology_candidates,"jump skipped a new NNI neighborhood");
    options.topology_moves="spr";
    require(!run(options,true).second.pairs,"plateau reached SPR");
    options.spr_expand_on_stall=options.spr_adaptive_fitting=true;
    require(!run(options,true).second.pairs,"plateau reached adaptive SPR");
}
}
int main() try {
    check_gate();
    check_projection();
    check_plateau_search();
    for(auto type:{Datatype::dna,Datatype::aa}) {
        check_proxy(type);
        check_trial(type,false,0);
        check_trial(type,false,1);
        check_trial(type,true,1);
        check_trial(type,false,1,true);
    }
    std::cout<<"R4 split, rare-class retention, plateau acceleration, budgets and rollback verified\n";
} catch(const std::exception& error) {
    std::cerr<<error.what()<<'\n';
    return 1;
}
