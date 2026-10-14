// Development-only diagnosis. Never changes the supplied unrooted topology.
// JC branch ML separates from undated reconciliation; every root receives the
// same rate/eta starts and stopping rules. Truth is only an external input.
#include "aioi/parameters.hpp"
#include "aioi/optimize.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>

using namespace aioi;
int main(int argc,char** argv) {try {
    if(argc!=8) unsupported("species mapping alignment tree DL|DTL|DTLX fresh-prefix total-cap");
    ValidationOptions options;options.species_tree=argv[1];options.mapping=argv[2];options.alignment=argv[3];
    options.gene_tree=argv[4];options.datatype="dna";options.model="JC";options.reconciliation=argv[5];
    if(options.reconciliation!="DTLX") {options.discordance_model="none";options.x_rate="off";}
    auto report=validate_inputs(options);const auto mapping=parse_mapping(read_text(options.mapping));
    if(report.gene_tree.leaf_labels().size()>64) unsupported("fixed-topology diagnostic limited to 64 genes");
    const std::string prefix=argv[6];if(std::filesystem::exists(prefix+".json")) invalid("preserve existing diagnostic");
    const auto cap=static_cast<std::size_t>(parse_number(argv[7],"diagnostic cap"));
    std::size_t evaluations=0;bool branches_complete=true,roots_complete=true;
    SubstitutionParameters sp;SequenceLikelihood seq(report.alignment,make_substitution(report.model,Datatype::dna,sp));
    auto consume=[&]() {if(evaluations>=cap) return false;++evaluations;return true;};
    auto original=root_candidates(report.gene_tree).front();Tree branch_tree;double branch_best=-INFINITY;
    for(double start:{.01,.1,1.}) {
        auto tree=original;for(auto id:postorder(tree)) if(id!=tree.root) tree.nodes[id].length=start;
        if(!consume()) {branches_complete=false;break;}double ll=seq.evaluate(tree);bool stationary=false;
        for(unsigned pass=0;pass<128;++pass) {
            const auto before=ll;
            for(auto id:postorder(tree)) if(id!=tree.root) {
                const auto edge=seq.edge_likelihood(tree,id);double selected=tree.nodes[id].length.value(),selected_ll=ll;
                auto trial=[&](double x,double& f) {if(!consume()) return false;f=edge.evaluate(x);if(f>selected_ll+1e-9) {selected=x;selected_ll=f;}return true;};
                const auto best=maximize_bounded(0,10,selected,ll,trial,1e-8,80);
                if(!best.complete) {branches_complete=false;break;}
                if(selected_ll>ll+1e-9) {tree.nodes[id].length=selected;if(!consume()) {branches_complete=false;break;}
                    const auto verified=seq.evaluate(tree);if(std::abs(verified-selected_ll)>1e-7) throw Error(ExitCode::numerical,"fixed branch verification");ll=verified;}
            }
            if(!branches_complete) break;
            if(ll-before<=1e-7) {stationary=true;break;}
        }
        branches_complete=branches_complete&&stationary;
        if(ll>branch_best) {branch_best=ll;branch_tree=std::move(tree);}
        if(evaluations>=cap) break;
    }
    if(branch_tree.nodes.empty()) throw Error(ExitCode::numerical,"no branch result");
    const bool x=report.reconciliation=="DTLX",dl=report.reconciliation=="DL";
    double best_score=-INFINITY,best_eta=0;DtlParameters best_rates;Tree best_tree;
    std::ostringstream roots;roots<<std::setprecision(17)<<'[';std::size_t index=0;
    RootCandidates candidates(branch_tree);
    while(candidates.next()) {
        const auto tree=candidates.tree();double root_best=-INFINITY,root_eta=0;DtlParameters root_rates;bool complete=true;
        for(double start: x?std::vector<double>{0,.2,.5,1}:std::vector<double>{0}) {
            DtlParameters p{.1,dl?0:.1,.2};auto dtl=std::make_unique<UndatedDtl>(report.species_tree,report.quality,mapping,p);
            SearchModel model{seq,dtl.get(),start,{}};if(!consume()) {complete=false;break;}
            auto score=score_tree(tree,seq,dtl.get(),start);ParameterEstimator fit(report,mapping,"uniform",true,x,sp,p,dtl,model);
            bool stationary=false;
            for(unsigned pass=0;pass<64;++pass) {const auto before=score.objective;
                if(!fit.fit(tree,score,evaluations,cap)) {complete=false;break;}
                if(score.objective-before<=1e-7) {stationary=true;break;}
            }
            complete=complete&&stationary;
            if(score.objective>root_best) {root_best=score.objective;root_eta=model.eta;root_rates=p;}
            if(evaluations>=cap) break;
        }
        roots_complete=roots_complete&&complete;
        if(index++) roots<<',';
        roots<<"{\"index\":"<<index-1<<",\"objective\":"<<root_best<<",\"eta\":"<<root_eta<<",\"complete\":"<<(complete?"true":"false")<<'}';
        if(root_best>best_score) {best_score=root_best;best_eta=root_eta;best_rates=root_rates;best_tree=tree;}
        if(evaluations>=cap) break;
    }
    roots<<']';if(best_tree.nodes.empty()) throw Error(ExitCode::numerical,"no root result");
    UndatedDtl verifier(report.species_tree,report.quality,mapping,best_rates,"uniform",true,false,false,RecipientAggregation::positive_subtrees,ReferenceSolve::batched);
    const auto rec=verifier.evaluate(best_tree,best_eta);const auto sequence=reference_sequence_log_likelihood(best_tree,compress_patterns(report.alignment),make_substitution(report.model,Datatype::dna,sp));
    if(std::abs(sequence+rec.log_likelihood-best_score)>1e-7) throw Error(ExitCode::numerical,"fixed topology final verification");
    std::ofstream(prefix+".nwk")<<canonical_newick(best_tree)<<'\n';std::ofstream out(prefix+".json");
    out<<std::setprecision(17)<<"{\"kind\":\"fixed_unrooted_topology_conditional_ML\",\"global_optimum_certified\":false,\"branches_complete\":"<<(branches_complete?"true":"false")
       <<",\"all_root_fits_complete\":"<<(roots_complete&&index==root_candidates(branch_tree).size()?"true":"false")<<",\"roots\":"<<index<<",\"evaluations\":"<<evaluations
       <<",\"cap\":"<<cap<<",\"objective\":"<<best_score<<",\"sequence\":"<<sequence<<",\"reconciliation\":"<<rec.log_likelihood<<",\"eta\":"<<best_eta
       <<",\"rates\":["<<best_rates.duplication<<','<<best_rates.transfer<<','<<best_rates.loss<<"],\"root_fits\":"<<roots.str()<<"}\n";
    return branches_complete&&roots_complete&&evaluations<cap?0:6;
}catch(const Error& e) {std::cerr<<e.what()<<'\n';return static_cast<int>(e.code());}
 catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
