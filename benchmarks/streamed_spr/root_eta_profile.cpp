// Component diagnostic. Compile in the same translation unit as the internal
// worker pool so that this harness can verify the ordered individual results.
#include "../../src/search/nni.cpp"
#include <fstream>
#include <iostream>
#include <iomanip>
#include <string>
using namespace aioi;
static void require(bool ok,const char* reason) {if(!ok)throw std::runtime_error(reason);}
static std::string read_data(const std::string& name){
    std::ifstream in(name);require(bool(in),"Input unreadable");
    return {std::istreambuf_iterator<char>(in),{}};
}
int main(int argc,char** argv) try {
    const bool triangular=argc>=5 && std::string_view(argv[1])=="--zero-transfer";
    DtlParameters rates{.1,.1,.2};
    double eta0=0.;
    if(triangular) {
        rates={std::stod(argv[2]),0.,std::stod(argv[3])};
        eta0=std::stod(argv[4]);
        require(eta0>=0. && eta0<=1.,"invalid eta");
        argc-=4;argv+=4;
    }
    require(argc==6||argc==7,"usage: profile [--zero-transfer D L eta] data-dir aa|dna 1|8 roots max-evals [screened.tsv]");
    const std::string path=std::string(argv[1])+"/";
    const std::string dt=argv[2]; const auto width=std::stoul(argv[3]);
    const auto count=std::stoul(argv[4]),budget=std::stoul(argv[5]);
    require((dt=="aa"||dt=="dna") && (width==1||width==8) && count && budget,"invalid input");
    const auto species=parse_newick(read_data(path+"species.nwk"),true);
    const auto gene=parse_newick(read_data(path+"start.nwk"),false);
    QualityResult quality;
    for(const auto& s:species.leaf_labels()) quality.species[s].detection=1.;
    std::map<std::string,std::string> mapping;
    std::ifstream input(path+"mapping.tsv");
    std::string leaf,s;input>>leaf>>s;
    while(input>>leaf>>s) mapping[leaf]=s;
    require(mapping.size()==10000 && species.leaf_labels().size()==1000,"wrong trees");
    auto alignment=parse_fasta(read_data(path+"alignment.fa"),dt);
    auto sub=make_substitution(parse_model(dt=="dna"?"GTR+R4":"LG+R4",alignment.datatype),alignment.datatype);
    SequenceLikelihood seq(alignment,sub,true,true);
    UndatedDtl dtl(species,quality,mapping,rates);
    require(triangular?dtl.supports_zero_transfer_root_workers():dtl.supports_positive_nni_workers(),"wrong solver");
    SearchModel model{seq,&dtl,triangular?eta0:(dt=="dna"?.35:.45),{},{}};
    model.profile_root_eta=true;
    SearchOptions options;options.root_search="all";options.spr_scoring_workers=8;
    options.parallel_root_profiles=width==8;
    auto baseline=score_tree(gene,seq,&dtl,model.eta);
    require(std::isfinite(baseline.objective),"infeasible input");
    std::cout<<std::setprecision(17);
    std::cerr<<"initial="<<std::setprecision(17)<<baseline.objective<<std::endl;
    const auto begin=std::chrono::steady_clock::now();
    std::size_t done=0,eval=0,batched=0;
    std::ifstream mask;
    if(argc==7) {
        require(width==1,"Replay uses the scalar profile");
        mask.open(argv[6]);
        require(bool(mask),"No screening record");
    }
    unsigned workers=1;
    {
        RootCandidates roots(gene);
        RootCacheBudget cache(&dtl,options.root_cache);
        InsideCacheBudget inside(options.inside_cache);
        RootInsideReuse reuse(&dtl,gene,0.,RootInsideReuse::EtaProfile::active_incumbent);
        RootProfileWorkers profiles(model,options,gene,roots.size());
        require(profiles.enabled()==(width==8),"wrong dispatch");
        while(done<count && eval<budget && roots.next()){
            std::string line;
            if(argc==7) {
                require(bool(std::getline(mask,line)),"Short screening record");
                require(line.starts_with(std::to_string(done+1)+"\t"),"Unexpected root order");
                if(line.ends_with("\t-inf")) {++done;continue;}
            }
            auto batch=profiles.take(baseline,budget-eval);
            auto fit=batch?*batch:profile_root_eta(roots.view(),dtl,baseline,model.eta,0.,eval,budget);
            if(batch){eval+=fit.evaluations;++batched;}
            require(eval<=budget,"Evaluation budget exceeded");
            if(argc==7) {
                std::istringstream row(line);
                std::size_t index,charged;
                bool complete;
                double eta,sequence,reconciliation,objective;
                require(bool(row>>index>>charged>>complete>>eta>>sequence>>reconciliation>>objective),
                        "Invalid screening record");
                require(charged==fit.evaluations+(triangular?0:32) && complete && fit.complete && eta==fit.eta &&
                        sequence==fit.score.sequence && reconciliation==fit.score.reconciliation &&
                        objective==fit.score.objective,"Profile changed during scalar replay");
            }
            std::cout<<++done<<'\t'<<fit.evaluations<<'\t'<<fit.complete<<'\t'<<fit.eta<<'\t'<<fit.score.sequence<<'\t'
                     <<fit.score.reconciliation<<'\t'<<fit.score.objective<<'\n';
            if(!fit.complete) break;
        }
        workers=profiles.workers_used();
    }
    const auto elapsed=std::chrono::duration<double>(std::chrono::steady_clock::now()-begin).count();
    std::cerr<<"done="<<done<<" eval="<<eval<<" workers="<<workers<<" batched="<<batched<<" seconds="<<elapsed<<std::endl;
    require((done==count||eval==budget) && (budget<32 || workers==width ||
            (triangular && batched && workers<=width)),"incomplete");
    require(argc!=7 || (eval && mask.peek()==std::char_traits<char>::eof()),"Incomplete replay");
    return 0;
} catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
