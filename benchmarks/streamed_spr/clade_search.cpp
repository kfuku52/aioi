// Build in a disposable patched source. The probe alone enables the trial
// and the extra fixed-budget compact ranking diagnostic.
#include "aioi/detail/candidate_selection.hpp"
#include "aioi/detail/clade_search.hpp"
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/detail/spr_likelihood.hpp"
#include "aioi/memory.hpp"
#include "aioi/search.hpp"
#include "aioi/sha256.hpp"
#include "aioi/timing.hpp"
#include <algorithm>
#include <charconv>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <random>
#include <sstream>
#include <stdexcept>
#include <string_view>

namespace {
using namespace aioi;
using namespace aioi::detail;

void check(bool ok,const char* why) {if(!ok) throw std::runtime_error(why);}
unsigned number(std::string_view arg,unsigned limit) {
    unsigned n=0;
    auto [end,error]=std::from_chars(arg.data(),arg.data()+arg.size(),n);
    check(error==std::errc{} && end==arg.data()+arg.size() && n<=limit,"Invalid number");
    return n;
}

struct Input {
    Tree tree,species;
    Alignment data;
    std::map<std::string,std::string> mapping;
};

Input load(std::string dir,std::string type,unsigned sites) {
    check(type=="dna" || type=="aa","Expected dna or aa");
    Input x;
    x.tree=parse_newick(read_text(dir+"/start.nwk"),false);
    x.species=parse_newick(read_text(dir+"/species.nwk"),true);
    x.data=parse_fasta(read_text(dir+"/alignment.fa"),type);
    x.mapping=parse_mapping(read_text(dir+"/mapping.tsv"));
    if(sites) {
        check(sites<=x.data.sites,"Too many sites");
        x.data.columns=x.data.sites=sites;
        for(auto& [label,row]:x.data.masks) row.resize(sites);
    }
    return x;
}

Input fixture(unsigned tips=4096) {
    Input x;
    x.data.datatype=Datatype::dna;
    x.data.sites=x.data.columns=48;
    std::mt19937 rng(197);
    auto build=[&](auto&& self,unsigned i,unsigned n,bool gene)->std::string {
        std::string node;
        if(n>1) {
            auto left=self(self,i,n/2,gene);
            node="("+left+","+self(self,i+n/2,n/2,gene)+")";
        } else {
            node=std::string(gene?"g":"s")+std::to_string(i);
            if(gene) {
                x.mapping[node]="s"+std::to_string(i/16);
                auto& row=x.data.masks[node];
                for(std::size_t k=0;k<x.data.sites;++k) row.push_back(1u<<(rng()%4));
                if(i==2) row=x.data.masks.at("g0");
            }
        }
        return node+(gene?":0.075":":1");
    };
    x.tree=parse_newick(build(build,0,tips,true)+";",false);
    x.species=parse_newick(build(build,0,tips/16,false)+";",true);
    return x;
}

// Include ordered topology, unrounded lengths, components and the whole trace.
// Physical worker and cache statistics can differ across builds.
std::string fingerprint(const SearchResult& r,const CladeSearchProbe& probe) {
    std::ostringstream out;
    out<<std::hexfloat<<r.starting_objective<<' '<<r.score.objective<<' '<<r.score.sequence
       <<' '<<r.score.reconciliation<<' '<<r.score.ascertainment_correction<<' '<<r.score.parameter_prior
       <<' '<<r.evaluations<<' '<<r.topology_candidates<<' '<<r.accepted_moves<<' '<<r.spr_moves
       <<' '<<r.rounds<<' '<<r.completed_rounds<<' '<<r.completed_neighborhoods<<' '<<r.stop_reason
       <<' '<<r.tree.root<<'\n';
    for(const auto& node:r.tree.nodes) {
        out<<std::quoted(node.label)<<' '<<node.length.value_or(-1.);
        for(auto child:node.children) out<<' '<<child;
        out<<'\n';
    }
    for(const auto& line:r.trace) out<<line<<'\n';
    out<<r.budget_exhausted<<' '<<r.evaluation_allowance<<' '<<r.branch_updates<<' '
       <<r.root_candidates<<' '<<r.root_moves<<' '<<r.root_eta_evaluations<<' '<<probe.quota<<'\n';
    for(const auto& prefix:probe.ranks) {
        out<<prefix.size()<<'\n';
        for(const auto& e:prefix)
            out<<e.ordinal<<' '<<e.move.pruned<<' '<<e.move.target<<' '<<e.score.objective<<' '
               <<e.score.sequence<<' '<<e.score.reconciliation<<' '<<e.score.ascertainment_correction
               <<' '<<e.score.parameter_prior<<'\n';
    }
    for(const auto& [move,score]:probe.improving) out<<move.pruned<<' '<<move.target<<' '<<score<<'\n';
    return sha256(out.str());
}

// Replay outside the search clock. Score every discarded move without a
// floor and evaluate R on an independent, ordered, materialized cursor.
void audit(const Tree& tree,const Patterns& patterns,const Substitution& model,
           const UndatedDtl& dtl,const CladeSearchProbe& probe,double incumbent) {
    check(probe.audit.size()==probe.dropped,"Unverified screened run");
    if(probe.audit.empty()) return;
    SprCandidates cursor(tree);
    SprSequenceLikelihood full(tree,patterns,model,0,8);
    auto exact=dtl.positive_nni_worker();
    std::size_t next=0;
    for(std::size_t i=0;i<probe.audit.size();) {
        const auto end=std::min(i+160000,probe.audit.size());
        std::vector<SprMove> moves;
        for(auto j=i;j<end;++j) moves.push_back(probe.audit[j].move);
        const auto scores=full.score_selected(moves);
        check(scores && scores->size()==moves.size(),"Short shadow sequence pass");
        for(std::size_t k=0;i<end;++i,++k) {
            const auto& drop=probe.audit[i];
            check(drop.ordinal>=next,"Shadow ordinal regression");
            while(next<=drop.ordinal) {
                check(cursor.next(),"Short shadow cursor");
                ++next;
            }
            check(cursor.move().pruned==drop.move.pruned && cursor.move().target==drop.move.target,
                  "Shadow cursor mismatch");
            const auto r=exact->evaluate(cursor.view()).log_likelihood;
            check(std::isfinite(r) && std::isfinite(drop.upper) && r<=drop.upper,"Reconciliation bound violation");
            const auto s=scores->at(k);
            check(std::isfinite(s) && s<drop.floor,"False sequence drop");
            // The probe has zero parameter prior. Check the admission bands
            // independently of the floor calculation in the patched core.
            check(s+r<incumbent-1.e-6,"Missed incumbent recheck");
            if(probe.quota) {
                check(s+r<probe.ranks[0].back().score.objective-1.e-6 &&
                      s<probe.ranks[1].back().score.sequence-1.e-6 &&
                      r<probe.ranks[2].back().score.reconciliation-1.e-6,"Lost rank or near tie");
            }
        }
    }
}

struct ProbeScope {
    explicit ProbeScope(CladeSearchProbe& p) {
        check(!clade_probe,"Nested diagnostic");
        clade_probe=&p;
    }
    ~ProbeScope() {clade_probe=nullptr;}
};

enum class Test {none,active,allocation,zero};

std::string run(const Input& x,std::size_t count,bool trial,bool quota,bool shadow=false,Test test=Test::none) {
    constexpr unsigned workers=8;
    const bool dna=x.data.datatype==Datatype::dna;
    QualityResult quality;
    for(const auto& name:x.species.leaf_labels()) quality.species[name].detection=1.;
    const auto labels=x.tree.leaf_labels();
    check(!x.tree.unrooted && labels.size()<=10000 &&
          labels.size()==x.mapping.size() && labels.size()==x.data.masks.size(),"Invalid rooted family");
    for(const auto& name:labels)
        check(x.data.masks.contains(name) && quality.species.contains(x.mapping.at(name)),"Mismatched labels");
    const auto nni=NniCandidates(x.tree).size().value();
    const auto total=SprCandidates(x.tree).unrestricted_size().value();
    check(count && count<=total,"Need a positive prefix within the legal SPR stream");
    const auto model=make_substitution(parse_model(dna?"GTR+R4":"LG+R4",x.data.datatype),x.data.datatype);
    const auto rates=dna?DtlParameters{1.84687,0,1.1681}:DtlParameters{2.20077,0,1.564};
    UndatedDtl dtl(x.species,quality,x.mapping,rates);
    SequenceLikelihood seq(x.data,model,true,true,0,nullptr,workers);
    seq.set_model_fit_workers(workers);
    check(seq.site_block_patterns()==seq.pattern_count(),"Need complete patterns");
    SearchOptions options;
    options.optimize_branches=false;
    options.topology_moves="spr";
    options.max_rounds=1;
    options.max_evaluations=1+nni+count;
    options.spr_scoring_workers=workers;
    const auto zeros=std::ranges::count_if(x.tree.nodes,[](const auto& n){return n.parent && n.length==0.;});
    std::cout<<"mode="<<(trial?"trial":"base")<<" pass="<<(quota?"ranked":"joint")
             <<" tips="<<labels.size()<<" sites="<<x.data.sites<<" patterns="<<seq.pattern_count()
             <<" zero_edges="<<zeros<<" nni="<<nni<<" spr="<<count<<"/"<<total
             <<" workers="<<workers<<std::endl;

    CladeSearchProbe probe;
    probe.trial=trial;
    probe.quota=quota;
    probe.shadow=shadow && trial;
    if(test==Test::allocation) probe.fail_panel=2;
    ProbeScope scope(probe);
    TimingSession timing(test!=Test::none);
    CpuBudget clock({},process_cpu_seconds,3600.);
    const auto r=search_nni(x.tree,seq,&dtl,0.,options);
    const auto elapsed=clock.wall_elapsed(),cpu=clock.elapsed();
    clock.finish_search();
    const auto peak=process_peak_bytes();
    if(test!=Test::none) {
        const auto counter=[&](TimingCounter k){return timing.counters()[static_cast<std::size_t>(k)];};
        check(counter(TimingCounter::spr_candidates)==count+(count<total) &&
              counter(TimingCounter::spr_dominated_bounds)==probe.dropped,"Physical lookahead charged twice");
        if(!trial || test==Test::zero)
            check(probe.boundary==count && !probe.panels && !probe.dropped,"Missing original 4+4 scan");
        else if(test==Test::allocation)
            check(probe.panels==1 && probe.boundary==count-1024 && !probe.dropped,"Lost allocation fallback");
        else
            check(probe.panels==(quota?2u:1u) && probe.groups && probe.floors && probe.dropped &&
                  probe.dropped<probe.covered && probe.covered<count && !probe.boundary,
                  "Did not exercise both screening and ordinary scoring");
        if(test==Test::active)
            check(r.accepted_moves==1 && r.spr_moves==1 && r.score.objective>r.starting_objective &&
                  (!quota || !probe.improving.empty()),"Lost improving SPR");
    }
    check(r.evaluations==options.max_evaluations && r.spr_scoring_workers_used<=workers &&
          std::isfinite(r.starting_objective) && std::isfinite(r.score.objective),"Bad endpoint or accounting");
    if(count<total)
        check(r.budget_exhausted && r.stop_reason=="max-evaluations" &&
              r.topology_candidates==options.max_evaluations && !r.completed_neighborhoods,"Incomplete prefix");
    else check(r.completed_neighborhoods==1 && r.topology_candidates==count+nni,"Incomplete neighborhood");
    if(quota && total>=4) {
        check(probe.limits==std::array<std::size_t,3>{8,4,4},"Incorrect quotas");
        for(unsigned k=0;k<3;++k) {
            auto& heap=probe.ranks[k];
            check(heap.size()==std::min(probe.limits[k],count),"Unfilled prefix");
            const auto before=[k](const auto& a,const auto& b) {
                return candidate_score_precedes(a.score,a.ordinal,b.score,b.ordinal,k);
            };
            check(std::is_heap(heap.begin(),heap.end(),before),"Invalid rank heap");
            std::sort(heap.begin(),heap.end(),before);
        }
        std::size_t index=0;
        for(std::size_t j=0;j<4;++j) {
            const auto id=j*(nni+count)/4;
            if(id>=nni) check(probe.ranks[3].at(index++).ordinal==id-nni,"Exploration drift");
        }
        check(probe.ranks[3].size()==index,"Extra exploration");
    }
    if(probe.shadow) audit(x.tree,seq.compressed_patterns(),model,dtl,probe,r.starting_objective);
    const auto digest=fingerprint(r,probe);
    std::cout<<std::setprecision(9)<<"wall="<<elapsed<<" cpu="<<cpu<<" cores="<<cpu/elapsed
             <<" peak_MiB="<<peak/1048576.<<" used="<<r.spr_scoring_workers_used
             <<" owner_joins="<<dtl.cache_statistics().joins<<" stop="<<r.stop_reason
             <<" boundary="<<probe.boundary<<" panels="<<probe.panels<<" groups="<<probe.groups
             <<" covered="<<probe.covered<<" floors="<<probe.floors<<" pruned="<<probe.dropped
             <<" survivors="<<count-probe.dropped<<" shadow="<<probe.audit.size()<<" ranks="<<probe.ranks[0].size()<<'/'
             <<probe.ranks[1].size()<<'/'<<probe.ranks[2].size()<<" exploratory="<<probe.ranks[3].size()
             <<" improving="<<probe.improving.size()<<std::endl;
    std::cout<<std::setprecision(17)<<"evaluations="<<r.evaluations<<" candidates="<<r.topology_candidates
             <<" accepted="<<r.accepted_moves<<" spr_moves="<<r.spr_moves<<" start="<<r.starting_objective
             <<" seq="<<r.score.sequence<<" rec="<<r.score.reconciliation<<" asc="<<r.score.ascertainment_correction
             <<" best="<<r.score.objective<<" sha256="<<digest<<std::endl;
    return digest;
}

// The fake wall expires after a panel has been built and before its first
// charge. A clock stop must not commit a speculative readout.
double panel_deadline() {return clade_probe && clade_probe->panels ? 2. : 0.;}

void guards(const Input& x) {
    QualityResult quality;
    for(const auto& name:x.species.leaf_labels()) quality.species[name].detection=1.;
    const DtlParameters rates{1.84687,0.,1.1681};
    const auto model=make_substitution(parse_model("GTR+R4",Datatype::dna),Datatype::dna);
    SearchOptions options;
    options.optimize_branches=false;
    options.topology_moves="spr";
    options.max_rounds=1;
    const auto nni=NniCandidates(x.tree).size().value();
    options.max_evaluations=1+nni+9000;
    options.spr_scoring_workers=8;
    auto scan=[&](const UndatedDtl& dtl,bool expire=false,bool cpu=false) {
        SequenceLikelihood seq(x.data,model,true,true,0,nullptr,8);
        CladeSearchProbe probe;
        probe.trial=true;
        ProbeScope scope(probe);
        CpuBudget clock(cpu?std::optional{600.}:std::nullopt,process_cpu_seconds,
                        expire?1.:600.,expire?panel_deadline:monotonic_seconds);
        const auto result=search_nni(x.tree,seq,&dtl,0.,options);
        if(expire)
            check(result.budget_exhausted && result.stop_reason=="max-wall-seconds" &&
                  probe.panels==1 && !probe.dropped && result.evaluations==nni+1 &&
                  result.topology_candidates==nni+1,"Wall cap charged speculative work");
        else
            check(result.stop_reason=="max-evaluations" && result.evaluations==options.max_evaluations &&
                  !probe.panels && (cpu?!probe.boundary:probe.boundary==9000),"Unsupported context admitted");
    };
    UndatedDtl ordinary(x.species,quality,x.mapping,rates);
    scan(ordinary,true);
    scan(ordinary,false,true);
    scan(UndatedDtl(x.species,quality,x.mapping,rates,"crown"));
    scan(UndatedDtl(x.species,quality,x.mapping,rates,"uniform",false));
    auto weights=std::vector<double>(x.species.nodes.size(),1.);
    weights.front()=.9;
    scan(UndatedDtl(x.species,quality,x.mapping,rates,"uniform",true,true,true,
                    RecipientAggregation::explicit_sum,ReferenceSolve::scalar,
                    OptimizedRecipients::positive_exceptions,weights));
    quality.species.begin()->second.detection=.9;
    scan(UndatedDtl(x.species,quality,x.mapping,rates));
}
}

int main(int argc,char** argv) try {
    if(argc==2 && std::string_view(argv[1])=="--self-test") {
        auto x=fixture();
        for(bool quota:{false,true}) {
            const auto base=run(x,18323,false,quota,false,Test::active);
            check(run(x,18323,true,quota,true,Test::active)==base,"Search mismatch");
            if(quota) check(run(x,18323,true,true,false,Test::allocation)==base,"Fallback cursor drift");
        }
        guards(x);
        x.tree.nodes[x.tree.nodes[x.tree.root].children.front()].length=0.;
        const auto zero=run(x,18323,false,true,false,Test::zero);
        check(run(x,18323,true,true,false,Test::zero)==zero,"Zero control mismatch");
        const auto small=fixture(32);
        const auto total=SprCandidates(small.tree).unrestricted_size().value();
        for(bool quota:{false,true}) {
            const auto control=run(small,total,false,quota);
            check(run(small,total,true,quota)==control,"Complete control mismatch");
        }
        std::cout<<"self-test passed\n";
        return 0;
    }
    if(argc<5 || argc>6) {
        std::cerr<<"usage: probe --self-test | DIR dna|aa COUNT base|trial [SITES]\n";
        return 2;
    }
    const std::string_view mode=argv[4];
    check(mode=="trial" || mode=="base","Expected base or trial");
    const auto count=number(argv[3],1000000000);
    const auto data=load(argv[1],argv[2],argc==6?number(argv[5],1000000):0);
    for(bool quota:{false,true})
        run(data,count,mode=="trial",quota,std::getenv("AIOI_TEST_CLADE_SHADOW")!=nullptr);
    return 0;
} catch(const std::exception& e) {
    std::cerr<<"probe failed: "<<e.what()<<'\n';
    return 1;
}
