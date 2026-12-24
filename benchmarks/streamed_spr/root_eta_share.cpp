// Compile against each source tree's private ordered pool and matching static core.
#include "nni.cpp"
#include "aioi/sha256.hpp"
#include <fstream>
#include <iostream>

namespace {
using namespace aioi;
void require(bool ok,const char* reason) {if(!ok) throw std::runtime_error(reason);}

std::string balanced(unsigned a,unsigned b) {
    if(b-a==1) return "g"+std::to_string(a)+":0.1";
    const auto m=(a+b)/2;
    return "("+balanced(a,m)+","+balanced(m,b)+"):0.1";
}

void run(int argc,char** argv) {
    const bool test=argc==2 && std::string_view(argv[1])=="--self-test";
    require(test || (argc>=3 && argc<=9),
        "usage: pass --self-test | DIR dna|aa [wall [T [eta [edges [budget [D]]]]]]");
    const std::string dt=test?"dna":argv[2];
    require(dt=="dna" || dt=="aa","Expected dna or aa");
    const double wall=argc>3?std::stod(argv[3]):2400.;
    DtlParameters rates{argc>8?std::stod(argv[8]):.1,argc>4?std::stod(argv[4]):.1,.2};
    const double eta=argc>5?std::stod(argv[5]):(dt=="dna"?.35:.45);
    const auto budget=argc>7?std::stoull(argv[7]):2000000ULL;
    require(std::isfinite(wall) && wall>=0 && budget,"Invalid budget");
    auto input=[&](const char* file) {
        std::ifstream stream(std::string(argv[1])+"/"+file);
        require(bool(stream),"Missing fixture");
        return std::string(std::istreambuf_iterator<char>(stream),{});
    };
    std::string fasta,mappings="gene\tspecies\n";
    if(test) for(unsigned i=0;i<72;++i) {
        const auto id="g"+std::to_string(i);
        mappings+=id+"\tg"+std::to_string(i%24)+"\n";
        fasta+=">"+id+"\nACGTACGT\n";
    }
    const auto species=parse_newick(test?balanced(0,24)+";":input("species.nwk"),true);
    const auto gene=parse_newick(test?balanced(0,72)+";":input("start.nwk"),false);
    const auto mapping=parse_mapping(test?mappings:input("mapping.tsv"));
    auto aln=parse_fasta(test?fasta:input("alignment.fa"),dt);
    auto sub=make_substitution(parse_model(dt=="dna"?"GTR+R4":"LG+R4",aln.datatype),aln.datatype);
    SequenceLikelihood seq(aln,sub,true,true,128);
    QualityResult quality;
    for(const auto& s:species.leaf_labels()) quality.species[s].detection=1.;
    UndatedDtl dtl(species,quality,mapping,rates);
    SearchModel model{seq,&dtl,eta,{},{}};
    model.profile_root_eta=true;
    SearchOptions opt;
    opt.parallel_root_profiles=true;
    opt.spr_scoring_workers=8;
    opt.root_search="all";
    const auto start=score_tree(gene,seq,&dtl,eta);
    seq.release_workspace();
    require(std::isfinite(start.objective) && !gene.unrooted,"Invalid start");
    const auto count=gene.nodes.size()-2;
    const auto limit=argc>6?std::stoull(argv[6]):count;
    require(limit && limit<=count,"Invalid edge count");
    std::vector<RootEtaProfile> rows;
    rows.reserve(limit);
    std::size_t charged=0,pooled=0,skips=0,best=0;
    unsigned workers=1;
    TimingSession timing(true);
    detail::CpuBudget clock({},detail::process_cpu_seconds,wall?std::optional(wall):std::nullopt);
    const auto begin=detail::monotonic_seconds(),cpu=detail::process_cpu_seconds();
    {
        RootCandidates cursor(gene);
        RootCacheBudget cache(&dtl,opt.root_cache);
        InsideCacheBudget inside(opt.inside_cache);
        RootInsideReuse reuse(&dtl,gene,0.,RootInsideReuse::EtaProfile::active_incumbent);
        RootProfileWorkers pool(model,opt,gene,cursor.size());
        require(cursor.size()==count,"Wrong edge count");
        while(rows.size()<limit && charged<budget && cursor.next()) {
            auto fit=pool.take(start,budget-charged);
            if(fit) {++pooled;charged+=fit->evaluations;}
            else fit=profile_root_eta(cursor.view(),dtl,start,eta,0.,charged,budget);
            require(fit->complete && charged<=budget && !clock.expired(),"Partial pass");
            if(test) {
                std::size_t used=0;
                const auto ref=profile_root_eta(cursor.view(),dtl,start,eta,0.,used,budget);
                if(std::isfinite(fit->score.objective))
                    require(fit->score.objective==ref.score.objective && fit->eta==ref.eta &&
                            fit->evaluations==used+9,"Scalar mismatch");
                else require(ref.score.objective<=start.objective && fit->evaluations==9,"Unsafe skip");
            }
            rows.push_back(*fit);
        }
        workers=pool.workers_used();
    }
    const auto elapsed=detail::monotonic_seconds()-begin,used=detail::process_cpu_seconds()-cpu;
    const auto peak=process_peak_bytes();
    const auto metrics=timing.worker_metrics();
    const auto grid=metrics.counters[std::size_t(TimingCounter::root_eta_bound_scores)];
    const auto screen=metrics.phases[std::size_t(TimingPhase::root_eta_bound)].inclusive_ns*1e-9;
    require(rows.size()==limit && (!test || (pooled==count && grid==9*count)),"Incomplete scan");
    auto winner=start;
    double fitted=eta;
    std::ostringstream table;
    table<<std::setprecision(17);
    for(std::size_t i=0;i<rows.size();++i) {
        const auto& f=rows[i];
        auto s=f.score;
        if(s.objective==-std::numeric_limits<double>::infinity()) ++skips;
        else {
            s.update_objective();
            require(std::isfinite(s.objective) && s.objective==f.score.objective,"Invalid score");
            if(s.objective>winner.objective+1e-8) {winner=s;best=i+1;fitted=f.eta;}
        }
        table<<i+1<<'\t'<<f.evaluations<<'\t'<<f.complete<<'\t'<<f.eta<<'\t'<<s.sequence<<'\t'
             <<s.reconciliation<<'\t'<<s.parameter_prior<<'\t'<<s.ascertainment_correction<<'\t'
             <<s.log_mad_root_weight<<'\t'<<s.objective<<'\n';
    }
    if(!test) {std::cout<<table.str();require(bool(std::cout.flush()),"Write failed");}
    std::cerr<<std::setprecision(12)<<"wall="<<elapsed<<" cpu="<<used<<" screen="<<screen
             <<" peak_bytes="<<peak<<" workers="<<workers<<" rows="<<limit<<" pooled="<<pooled
             <<" grid="<<grid<<" charged="<<charged<<" skips="<<skips<<" edge="<<best
             <<std::setprecision(17)<<" eta="<<fitted<<" S="<<winner.sequence<<" R="<<winner.reconciliation
             <<" joint="<<winner.objective<<" initial="<<start.objective<<" sha256="<<sha256(table.str())
             <<" violations=0\n";
}
}

int main(int argc,char** argv) try {run(argc,argv);return 0;}
catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}
