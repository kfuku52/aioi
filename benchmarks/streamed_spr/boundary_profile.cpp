// Link against aioi_core in either revision. Run the actual fixed-state search,
// including the NNI preamble, under a counted prefix and a live wall clock.
#include "aioi/search.hpp"
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/memory.hpp"
#include "aioi/sha256.hpp"
#include "aioi/timing.hpp"
#include <algorithm>
#include <charconv>
#include <cmath>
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

Input load(std::string dir,std::string type,unsigned sites,const std::string& start) {
    check(type=="dna" || type=="aa","Expected dna or aa");
    Input x;
    x.tree=parse_newick(read_text(start.empty()?dir+"/start.nwk":start),false);
    x.species=parse_newick(read_text(dir+"/species.nwk"),true);
    x.data=parse_fasta(read_text(dir+"/alignment.fa"),type);
    x.mapping=parse_mapping(read_text(dir+"/mapping.tsv"));
    if(sites) {
        check(sites<=x.data.sites,"Too many sites");
        x.data.columns=x.data.sites=sites;
        for(auto& [label,row]:x.data.masks) row.resize(sites);
    }
#ifdef __APPLE__
    check(x.data.sites<=(type=="dna"?512:192),"Use a reduced Mac site prefix");
#endif
    return x;
}

Input fixture() {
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
    x.tree=parse_newick(build(build,0,4096,true)+";",false);
    x.species=parse_newick(build(build,0,256,false)+";",true);
    return x;
}

// Include ordered topology, unrounded lengths, components and the whole trace.
// Physical worker and cache statistics can differ across builds.
std::string fingerprint(const SearchResult& r) {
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
    return sha256(out.str());
}

std::string run(const Input& x,unsigned count,unsigned workers,unsigned wall,bool profile,bool self_test=false) {
    check(workers && count && wall,"Zero run limit");
    const bool dna=x.data.datatype==Datatype::dna;
    QualityResult quality;
    for(const auto& name:x.species.leaf_labels()) quality.species[name].detection=1.;
    const auto labels=x.tree.leaf_labels();
    check(!x.tree.unrooted && labels.size()>=4096 && labels.size()<=10000 &&
          quality.species.size()>=256 && quality.species.size()<=1024 &&
          labels.size()==x.mapping.size() && labels.size()==x.data.masks.size(),"Outside large SPR domain");
    for(const auto& name:labels)
        check(x.data.masks.contains(name) && quality.species.contains(x.mapping.at(name)),"Mismatched labels");
    const auto nni=NniCandidates(x.tree).size().value();
    const auto total=SprCandidates(x.tree).unrestricted_size().value();
    check(count<total,"Expected a strict SPR prefix");
    auto model=make_substitution(parse_model(dna?"GTR+R4":"LG+R4",x.data.datatype),x.data.datatype);
    const auto rates=dna?DtlParameters{1.84687,0,1.1681}:DtlParameters{2.20077,0,1.564};
    UndatedDtl dtl(x.species,quality,x.mapping,rates);
    SequenceLikelihood seq(x.data,model,true,true,0,nullptr,workers);
    seq.set_model_fit_workers(workers);
    check(seq.site_block_patterns()==seq.pattern_count() && (dna || seq.pattern_count()>=128),
          "Need complete patterns (at least 128 for LG)");
    SearchOptions options;
    options.optimize_branches=false;
    options.topology_moves="spr";
    options.max_rounds=1;
    options.max_evaluations=1+nni+count;
    options.spr_scoring_workers=workers;
    std::cout<<"tips="<<labels.size()<<" sites="<<x.data.sites<<" patterns="<<seq.pattern_count()
             <<" zero_edges="<<std::ranges::count_if(x.tree.nodes,[](const auto& n){return n.parent && n.length==0.;})
             <<" nni="<<nni<<" spr="<<count<<"/"<<total<<" workers="<<workers<<" cap_s="<<wall<<std::endl;
    TimingSession timing(profile);
    CpuBudget clock({},process_cpu_seconds,wall);
    const auto r=search_nni(x.tree,seq,&dtl,0.,options);
    const auto elapsed=clock.wall_elapsed(),cpu=clock.elapsed();
    clock.finish_search();
    const auto digest=fingerprint(r);
    std::cout<<std::setprecision(9)<<"wall="<<elapsed<<" cpu="<<cpu<<" cores="<<cpu/elapsed
             <<" peak_MiB="<<process_peak_bytes()/1048576.<<" used="<<r.spr_scoring_workers_used
             <<" owner_joins="<<dtl.cache_statistics().joins<<" stop="<<r.stop_reason<<std::endl;
    std::cout<<std::setprecision(17)<<"evaluations="<<r.evaluations<<" candidates="<<r.topology_candidates
             <<" accepted="<<r.accepted_moves<<" spr_moves="<<r.spr_moves<<" start="<<r.starting_objective
             <<" seq="<<r.score.sequence<<" rec="<<r.score.reconciliation<<" asc="<<r.score.ascertainment_correction
             <<" best="<<r.score.objective<<" sha256="<<digest<<std::endl;
    if(profile) std::cout<<timing.json();
    check(r.budget_exhausted && r.stop_reason=="max-evaluations" && r.evaluations==options.max_evaluations &&
          r.topology_candidates==options.max_evaluations && !r.completed_neighborhoods &&
          r.spr_scoring_workers_used<=workers && std::isfinite(r.score.objective),"Incomplete prefix or bad accounting");
    if(self_test) check(r.accepted_moves==1 && r.spr_moves==1 && r.score.objective>r.starting_objective,
                       "Missing improving SPR move");
    return digest;
}
}

int main(int argc,char** argv) try {
    if(argc==2 && std::string_view(argv[1])=="--self-test") {
        auto x=fixture();
        const auto serial=run(x,18323,4,120,false,true);
        check(serial==run(x,18323,8,120,false,true),"Search mismatch");
        std::cout<<"self-test passed\n";
        return 0;
    }
    const bool profile=argc>1 && std::string_view(argv[argc-1])=="--profile";
    if(profile) --argc;
    if(argc<4 || argc>8) {
        std::cerr<<"usage: probe --self-test | DIR dna|aa COUNT [WORKERS [SITES [WALL_SECONDS [START_NWK]]]] [--profile]\n";
        return 2;
    }
    const auto count=number(argv[3],1000000);
    const auto workers=argc>4?number(argv[4],8):8;
    const auto sites=argc>5?number(argv[5],100000):0;
    const auto wall=argc>6?number(argv[6],86400):3600;
    check(count && workers>=4 && wall,"Need a prefix, 4-8 workers and a positive clock");
    run(load(argv[1],argv[2],sites,argc>7?argv[7]:""),count,workers,wall,profile);
    return 0;
} catch(const std::exception& e) {
    std::cerr<<"probe failed: "<<e.what()<<'\n';
    return 1;
}
