// Development driver for the X1 B DNA round-entry state. Link with aioi_core.
// Joint runs the production search. Shadow checks a joint panel. Audit
// checks a ranked panel after a fresh seed. Both use an unfiltered cursor.
#include "clade_joint.hpp"
#include "spr_clade.hpp"
#include "clade_hierarchy.hpp"
#include "aioi/detail/spr_likelihood.hpp"
#include "aioi/memory.hpp"
#include "aioi/timing.hpp"
#include <charconv>
#include <iomanip>
#include <iostream>
#include <sstream>

namespace {
using namespace joint_probe;
using namespace aioi::detail;

Substitution fitted(std::vector<double> pi) {
    SubstitutionParameters p;
    p.frequencies=std::move(pi);
    // One common scale of Qij/pi_j reproducing the saved normalized Q
    // exactly with both contracted and uncontracted mean reductions.
    p.exchangeabilities={.6966250100239938,2.4981597364781081,.85121753300037262,
                         1.042449983557403,1.7933119971357883,1.0000000000079747};
    return make_substitution(parse_model("GTR+R4",Datatype::dna),Datatype::dna,p);
}

size_t number(std::string_view s) {
    size_t n=0;
    auto [end,ec]=std::from_chars(s.data(),s.data()+s.size(),n);
    check(ec==std::errc{} && end==s.data()+s.size(),"Invalid number");
    return n;
}

void joint(const Tree& tree,SequenceLikelihood& seq,UndatedDtl& dtl,size_t count,bool profile) {
    SearchOptions options;
    options.optimize_branches=false;
    options.topology_moves="spr";
    options.spr_scoring_workers=8;
    options.max_rounds=1;
    options.max_evaluations=1+NniCandidates(tree).size().value()+count;
    TimingSession timing(profile);
    CpuBudget clock({},process_cpu_seconds,2400.);
    const auto r=search_nni(tree,seq,&dtl,0.,options);
    const auto wall=clock.wall_elapsed(),cpu=clock.elapsed();
    clock.finish_search();
    check(r.stop_reason=="max-evaluations" && r.budget_exhausted && !r.completed_neighborhoods &&
          r.evaluations==options.max_evaluations && r.topology_candidates==r.evaluations &&
          r.spr_scoring_workers_used<=8 && std::isfinite(r.score.objective),"Incomplete joint prefix");
    std::ostringstream trace;
    for(const auto& line:r.trace) trace<<line<<'\n';
    const auto nwk=canonical_newick(r.tree);
    std::cout<<" wall="<<wall<<" cpu="<<cpu<<" peak="<<process_peak_bytes()<<" used="<<r.spr_scoring_workers_used
             <<" eval="<<r.evaluations<<" accepted="<<r.accepted_moves<<" spr="<<r.spr_moves
             <<" start="<<r.starting_objective<<" best="<<r.score.objective<<" S="<<r.score.sequence
             <<" R="<<r.score.reconciliation<<" asc="<<r.score.ascertainment_correction
             <<" tree="<<sha256(nwk)<<" trace="<<sha256(trace.str());
    if(profile) std::cout<<" drops="<<timing.counters()[size_t(TimingCounter::spr_dominated_bounds)];
    std::cout<<'\n'<<nwk<<'\n';
}

// Build the same driver on both revisions, using each revision's gate.
template<class Screen>
bool admit(const Tree& t,const Substitution& m,size_t legal,SprSequenceLikelihood& batch) {
    if constexpr(requires { Screen::supported(t,m,legal,&batch); })
        return Screen::supported(t,m,legal,&batch);
    else return Screen::supported(t,m,legal);
}

void audit(const Tree& tree,const Substitution& model,SequenceLikelihood& seq,UndatedDtl& dtl,
           size_t offset,size_t count,bool ranked) {
    const auto initial=score_tree(tree,seq,&dtl,0.);
    auto live=dtl.positive_nni_worker();
    const auto& patterns=seq.compressed_patterns();
    const auto nni=NniCandidates(tree).size().value();
    const size_t seed=ranked?1024:0;
    check(count>seed && count<=seed+320000 && std::isfinite(initial.objective),"Invalid audit panel");
    SprCandidates cursor(tree);
    const auto legal=cursor.unrestricted_size().value();
    check(offset<=legal-count && cursor.skip_deferred(offset)==offset,"Short seek");
    std::array<size_t,4> explore{};
    if(ranked) for(size_t i=0;i<4;++i) explore[i]=i*(nni+legal)/4;
    std::vector<SprMove> panel;
    auto ahead=cursor;
    check(SprClade::append(ahead,panel,count),"Short panel");
    SprSequenceLikelihood exact(tree,patterns,model,0,8),batch(tree,patterns,model,0,8);
    const bool active=admit<SprClade>(tree,model,legal,batch);
    auto bound=CladeRecBound::make(tree,dtl);
    check(bound && SprClade::protected_edges(tree).empty(),"Expected positive DL case");
    Ranking all(initial,false),kept(initial,false);
    std::vector<double> floors;
    size_t drops=0,checks=0,samples=0;
    double delta=0.;
    for(size_t begin=0;begin<count;) {
        const auto moves=std::span(panel).subspan(begin,begin<seed?seed:count-begin);
        SprClade screen{initial.objective,0.};
        floors.assign(moves.size(),-INFINITY);
        std::vector<double> upper(moves.size(),INFINITY);
        if(begin==seed && active) {
            if(ranked) {
                auto& ranks=screen.ranks.emplace();
                for(unsigned k=0;k<3;++k) ranks[k]=candidate_component(kept.heaps[k].front().score,k);
            }
            auto observe=[&](size_t a,size_t b,double u) {
                for(;a<b;++a) upper[a]=std::min(upper[a],u);
            };
            const bool fixed=!ranked || moves.size()<320000;
            check(CladeHierarchy{}.floors(screen,*bound,moves,floors,observe,fixed),"Short walk");
            if(fixed) {
                std::vector<double> native;
                check(screen.floors(*bound,moves,native) && floors==native,"Fixed walk mismatch");
            }
            const std::map<size_t,double> fitted;
            SprClade::protect(floors,offset+begin,nni,explore,fitted.begin(),fitted.end());
        }
        const auto filtered=batch.filter(moves,floors).value();
        for(size_t j=0;j<moves.size();++j) {
            check(cursor.next() && same(cursor.move(),moves[j]),"Endpoint mismatch");
            const auto m=moves[j];
            Entry e{offset+begin+j,m,{}};
            auto& s=e.score;
            const double mid=exact.score(m.pruned,m.target,count-begin-j).value();
            const auto rec=dtl.evaluate(cursor.view(),0.);
            s.sequence=mid;
            s.reconciliation=rec.log_likelihood;
            s.ascertainment_correction=rec.log_ascertainment_correction;
            s.update_objective();
            check(std::isfinite(s.objective) && s.reconciliation<=upper[j],"Invalid score or R bound");
            checks+=std::isfinite(upper[j]);
            if(s.objective>=initial.objective-near_band) {
                s.sequence=seq.evaluate(cursor.view());
                s.update_objective();
                check(std::isfinite(s.objective),"Nonfinite recheck");
                e.flags|=rechecked;
            }
            if(std::ranges::find(explore,nni+e.ordinal)!=explore.end()) e.flags|=exploration;
            auto survivor=e;
            if(ranked || e.flags) all.add(e,mid,s.reconciliation);
            if(filtered[j]) {
                const auto other=live->evaluate(cursor.view(),0.);
                check(same(*filtered[j],mid) && same(other.log_likelihood,s.reconciliation) &&
                      same(other.log_ascertainment_correction,s.ascertainment_correction),"Changed survivor");
                if(ranked || survivor.flags) kept.add(survivor,*filtered[j],other.log_likelihood);
            } else {
                check(!e.flags && std::isfinite(floors[j]) && mid<floors[j] &&
                      s.objective<initial.objective-near_band,"Lost contender");
                if(ranked) for(unsigned k=0;k<3;++k)
                    check(candidate_component(s,k)<screen.ranks.value()[k]-near_band,"Lost rank");
                if(drops++%4096==0) {
                    const auto full=seq.evaluate(cursor.view());
                    check(std::isfinite(full) && full<floors[j] && std::abs(full-mid)<near_band,"Full recheck");
                    delta=std::max(delta,std::abs(full-mid));
                    ++samples;
                }
            }
        }
        begin+=moves.size();
    }
    Digest a,b;
    all.finish(a);
    kept.finish(b);
    check(a.finish()==b.finish() && all.trace.finish()==kept.trace.finish(),"Ordered rank or trace mismatch");
    std::cout<<" active="<<active<<" drops="<<drops<<" bounds="<<checks<<" rechecks="<<all.rechecks
             <<" explored="<<all.exploratory.size()<<" full="<<samples<<" max_delta="<<delta
             <<" ranks="<<(ranked?a.finish():"none")<<" trace="<<all.trace.finish()<<'\n';
}
}

int main(int argc,char** argv) try {
    if(argc==2 && std::string_view(argv[1])=="--self-test") {
        auto model=fitted({.28977926438657053,.19113279020713636,.23997930212147636,.2791086432848166});
        check(model.q.at(1)==.13541823452465612 && model.q.at(10)==-1.2227702465462884,"Q mismatch");
        for(double length:{.001,.002,.6,1.2}) {
            const auto p=model.transition(length*5197.9006925189688);
            for(unsigned i=0;i<16;i+=4)
                check(std::abs(std::accumulate(p.begin()+i,p.begin()+i+4,0.)-1.)<1.e-8,"Transition mismatch");
        }
        check(SprClade{-1.,0.,std::array{-2.,-2.,-3.}}.floor(-3.)==-INFINITY,"Tie lost");
        std::cout<<"self-test passed\n";
        return 0;
    }
    if(argc<6 || argc>7) throw std::runtime_error("Expected DIR STATE SITES COUNT joint|control [--profile] or audit|shadow [OFFSET]");
    const std::string dir=argv[1],mode=argv[5];
    const auto sites=number(argv[3]),count=number(argv[4]);
    std::istringstream in(read_text(argv[2]));
    std::string stage,nwk;
    size_t round,used;
    double start,s,r,eta,prior,mad;
    DtlParameters rates;
    in>>stage>>round>>used>>start>>s>>r>>rates.duplication>>rates.transfer>>rates.loss>>eta>>prior>>mad>>nwk;
    const auto tree=parse_newick(nwk,false),species=parse_newick(read_text(dir+"/species.nwk"),true);
    std::vector<double> pi(4),q(16);
    for(auto& x:pi) in>>x;
    auto model=fitted(pi);
    for(auto* row:{&q,&model.rates,&model.weights}) for(auto& x:*row) in>>x;
    check(in && stage=="root_scan" && round==10 && eta==0 && rates.transfer==0 && q==model.q &&
          model.rates.back()==5197.9006925189688,"Wrong fitted state");
    if(mode=="control") {
        model.rates={.14820763201446555,.4483963152962584,1.308584851521291,3.5509692814022684};
        model.weights={.3387205763312944,.28182823445599237,.23367591484876238,.1457752743639509};
    }
    auto data=parse_fasta(read_text(dir+"/alignment.fa"),"dna");
    const auto legal=SprCandidates(tree).unrestricted_size().value();
    check(sites && sites<=data.sites && count && count<legal && legal==399526802,"Invalid prefix");
    data.columns=data.sites=sites;
    for(auto& [_,row]:data.masks) row.resize(sites);
    QualityResult quality;
    for(const auto& name:species.leaf_labels()) quality.species[name].detection=1.;
    const auto mapping=parse_mapping(read_text(dir+"/mapping.tsv"));
    UndatedDtl dtl(species,quality,mapping,rates);
    SequenceLikelihood seq(data,model,true,true,0,nullptr,8);
    seq.set_model_fit_workers(8);
    check(seq.pattern_count()==seq.site_block_patterns(),"Blocked patterns");
    std::cout<<std::setprecision(17)<<"mode="<<mode<<" sites="<<sites<<" patterns="<<seq.pattern_count()<<" count="<<count;
    if(mode=="audit" || mode=="shadow") audit(tree,model,seq,dtl,argc==7?number(argv[6]):0,count,mode=="audit");
    else {
        check((mode=="joint" || mode=="control") && (argc==6 || std::string_view(argv[6])=="--profile"),"Bad mode");
        joint(tree,seq,dtl,count,argc==7);
    }
    return 0;
} catch(const std::exception& e) {
    std::cerr<<e.what()<<'\n';
    return 1;
}
