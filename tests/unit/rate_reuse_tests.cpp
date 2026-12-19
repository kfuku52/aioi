#include "aioi/parameters.hpp"
#include "aioi/timing.hpp"
#include "aioi/error.hpp"
#include <cmath>
#include <iostream>
#include <regex>
#include <stdexcept>

namespace {
std::size_t checks=0;
void expect(bool ok,const char* message) {++checks;if(!ok) throw std::runtime_error(message);}
void close(double a,double b) {expect(a==b||(std::isfinite(a)&&std::isfinite(b)&&std::abs(a-b)<1e-9),"Rate fit does not match independent dense likelihood");}
aioi::QualityResult quality(const aioi::Tree& s,double rho) {aioi::QualityResult q;for(const auto& label:s.leaf_labels()) q.species[label].detection=rho;return q;}
std::size_t field(const std::string& s,const std::string& key) {
    std::smatch match;expect(std::regex_search(s,match,std::regex("\""+key+"\":([0-9]+)")),"Missing rate reuse accounting");return std::stoull(match[1]);
}
std::string balanced(const std::vector<std::string>& s,std::size_t a,std::size_t b) {if(b-a==1) return s[a];const auto m=(a+b)/2;return "("+balanced(s,a,m)+","+balanced(s,m,b)+")";}
// A 256-species tree activates tree elimination. Leaf pairs repeat
// across worker blocks. Test both sides of the X1 boundary with a
// limited fit so only the first few rate trials are attempted.
void subtree_rate_trials() {
    std::vector<std::string> species,genes;
    std::map<std::string,std::string> mapping;
    aioi::ValidationReport report;
    report.model=aioi::parse_model("JC",aioi::Datatype::dna);
    report.reconciliation="DTLX";
    report.dtl_mode="undated";
    report.alignment.datatype=aioi::Datatype::dna;
    report.alignment.sites=report.alignment.columns=1;
    for(unsigned i=0;i<256;++i) species.push_back("S"+std::to_string(i));
    for(unsigned i=0;i<4096;++i) {
        const auto name="g"+std::to_string(i);
        genes.push_back(name);
        mapping.emplace(name,species[(i/3)%species.size()]);
        report.alignment.masks[name]={1};
    }
    report.species_tree=aioi::parse_newick(balanced(species,0,species.size())+";",true);
    report.quality=quality(report.species_tree,.875);
    const auto tree=aioi::parse_newick(balanced(genes,0,genes.size())+";",false);
    for(double eta : {0.,.3}) {
        double reference=0;
        aioi::DtlParameters expected;
        for(unsigned lanes : {1u,8u}) {
            aioi::SubstitutionParameters sub;
            aioi::SequenceLikelihood seq(report.alignment,aioi::make_substitution(report.model,aioi::Datatype::dna,sub));
            seq.set_model_fit_workers(lanes);
            aioi::DtlParameters rates{.04,.12,.25};
            auto dtl=std::make_unique<aioi::UndatedDtl>(report.species_tree,report.quality,mapping,rates);
            aioi::SearchModel model{seq,dtl.get(),eta,{},{}};
            aioi::ParameterEstimator fit(report,mapping,"uniform",true,false,sub,rates,dtl,model);
            auto score=aioi::score_tree(tree,seq,dtl.get(),eta);
            std::size_t used=0;
            aioi::TimingSession timer(true);
            expect(!fit.fit(tree,score,used,6) && used==6,"Subtree rate trial budget changed");
            expect(field(timer.json(),"threads")==lanes,"Rate fit did not honor worker limit");
            if(lanes==1) {
                reference=score.reconciliation;
                expected=rates;
            } else {
                close(reference,score.reconciliation);
                close(score.reconciliation,dtl->evaluate(tree,eta).log_likelihood);
                expect(expected.duplication==rates.duplication && expected.loss==rates.loss &&
                       expected.transfer==rates.transfer,"Parallel rate trials changed fitted rates");
            }
        }
    }
}
}
int main() {try {
    subtree_rate_trials();
    aioi::ValidationReport report;report.species_tree=aioi::parse_newick("((A,B),(C,D));",true);report.model=aioi::parse_model("JC",aioi::Datatype::dna);
    report.alignment=aioi::parse_fasta(">a\nACGTACGT\n>b\nTCGTACGT\n>c\nGGGTATGT\n>d\nACGTATGC\n>e\nTCGTTCGC\n>f\nGGGTTCGC\n","dna");
    const std::map<std::string,std::string> mapping{{"a","A"},{"b","B"},{"c","C"},{"d","D"},{"e","A"},{"f","B"}};
    auto tree=aioi::parse_newick("(((a:.1,c:.1):.1,b:.1):.1,(d:.1,(e:.1,f:.1):.1):.1);",false);
    // Early DTL starts use the caller's remaining budget and keep the best
    // completed trial, including when the next candidate cannot be evaluated.
    report.reconciliation="DTL";
    report.dtl_mode="undated";
    report.quality=quality(report.species_tree,1.);
    const std::array<aioi::DtlParameters,3> starts={{{.25,.05,.1},{.4,.001,.2},{.025,.025,.1}}};
    for(std::size_t remaining=0;remaining<=starts.size();++remaining) {
        aioi::SubstitutionParameters sub;
        const auto subst=aioi::make_substitution(report.model,aioi::Datatype::dna,sub);
        aioi::SequenceLikelihood seq(report.alignment,subst);
        aioi::DtlParameters fitted{.1,.1,.2},expected=fitted;
        auto backend=std::make_unique<aioi::UndatedDtl>(report.species_tree,report.quality,mapping,fitted);
        aioi::SearchModel model{seq,backend.get(),0,{},{}};
        auto score=aioi::score_tree(tree,seq,backend.get(),0);
        const double original_sequence=score.sequence;
        double expected_rec=score.reconciliation;
        for(std::size_t i=0;i<remaining;++i) {
            const aioi::UndatedDtl dense(report.species_tree,report.quality,mapping,starts[i],"uniform",true,false);
            const double v=dense.evaluate(tree,0).log_likelihood;
            if(v>expected_rec+1e-8) {expected_rec=v; expected=starts[i];}
        }
        aioi::ParameterEstimator est(report,mapping,"uniform",true,false,sub,fitted,backend,model);
        std::size_t used=7;
        const bool complete=est.screen_undated_dtl(tree,score,used,7+remaining);
        expect(used==7+remaining && complete==(remaining==starts.size()),"Early DTL screening exceeded or lost budget");
        expect(fitted.duplication==expected.duplication && fitted.transfer==expected.transfer && fitted.loss==expected.loss,
               "Early DTL screening must retain the best feasible positive incumbent");
        expect(model.reconciliation==backend.get() && score.sequence==original_sequence,
               "Early DTL screening lost the selected backend or altered sequence likelihood");
        close(score.reconciliation,expected_rec);
        close(score.objective,score.sequence+expected_rec);
        close(backend->evaluate(tree,0).log_likelihood,expected_rec);
    }
    std::size_t memo_hits=0,backend_hits=0,evictions=0;
    for(unsigned config=0;config<6;++config) for(std::size_t cap:{1,2,5,20,80,250,800,4000}) {
        report.reconciliation=config==0?"DL":"DTLX";report.quality=quality(report.species_tree,config%2?1:.1);
        const std::string origin=config%2?"crown":"uniform";
        aioi::SubstitutionParameters sub;const auto subst=aioi::make_substitution(report.model,aioi::Datatype::dna,sub);
        std::array<aioi::DtlParameters,2> rates;std::array<aioi::JointScore,2> scores;std::array<double,2> eta{};std::array<std::size_t,2> used{};std::array<bool,2> complete{};
        for(unsigned mode=0;mode<2;++mode) {
            rates[mode]={.1,config==0?0:.04,.2};aioi::SequenceLikelihood seq(report.alignment,subst);
            std::unique_ptr<aioi::ReconciliationBackend> dtl=std::make_unique<aioi::UndatedDtl>(report.species_tree,report.quality,mapping,rates[mode],origin);
            const double initial_eta=config==0||config==1?0:config==2?1:.3;
            aioi::SearchModel model{seq,dtl.get(),initial_eta,{}};
            if(config>=4) {model.eta_penalty=4;model.eta_precision=16;model.eta_center=.25;model.eta_hint=.9;}
            scores[mode]=aioi::score_tree(tree,seq,dtl.get(),model.eta,model.eta_penalty,model.eta_precision,model.eta_center);used[mode]=1;
            aioi::ParameterEstimator fit(report,mapping,origin,true,config!=0,sub,rates[mode],dtl,model,mode==1);
            complete[mode]=fit.fit(tree,scores[mode],used[mode],cap);eta[mode]=model.eta;expect(used[mode]<=cap,"Reused trial escaped evaluation cap");
            aioi::UndatedDtl dense(report.species_tree,report.quality,mapping,rates[mode],origin,true,false);
            close(scores[mode].reconciliation,dense.evaluate(tree,model.eta).log_likelihood);
            close(scores[mode].objective,aioi::score_tree(tree,seq,&dense,model.eta,model.eta_penalty,model.eta_precision,model.eta_center).objective);
            const auto diag=fit.diagnostics(tree);
            expect(field(diag,"DTL_rate_cache_peak_accounted_bytes")<=4194304,"Retained backend accounting limit exceeded");
            memo_hits+=field(diag,"DTL_rate_score_reuses");backend_hits+=field(diag,"DTL_rate_backend_hits");evictions+=field(diag,"DTL_rate_cache_evictions");
            // A subsequent different topology/parameter fit must start with a
            // fresh rate table, even after an interrupted first fit.
            auto moved=aioi::root_candidates(tree).back();auto score=aioi::score_tree(moved,seq,dtl.get(),model.eta,model.eta_penalty,model.eta_precision,model.eta_center);
            std::size_t n=1;fit.fit(moved,score,n,80);
            close(score.objective,aioi::score_tree(moved,seq,dtl.get(),model.eta,model.eta_penalty,model.eta_precision,model.eta_center).objective);
        }
        expect(used[0]==used[1]&&complete[0]==complete[1],"Rate reuse changed stopping or evaluation count");
        expect(eta[0]==eta[1]&&rates[0].duplication==rates[1].duplication&&rates[0].transfer==rates[1].transfer&&rates[0].loss==rates[1].loss,"Rate reuse changed fitted parameters");
        expect(scores[0].sequence==scores[1].sequence&&scores[0].reconciliation==scores[1].reconciliation&&scores[0].objective==scores[1].objective,"Rate reuse perturbed exact incumbent score");
    }
    expect(memo_hits>0&&backend_hits>0&&evictions>0,"Rate reuse/eviction fixtures exercised no cache");
    {
        // Three dense working backends already exceed the byte bound before
        // the four-entry bound. Exercise accounting on actual rare-detection
        // rate trials, not just small-model entry-count eviction. The160-species
        // fixture still crosses this bound with only two retained LU matrices.
        std::vector<std::string> names;for(unsigned i=0;i<160;++i) names.push_back("S"+std::to_string(i));
        auto r=report;r.species_tree=aioi::parse_newick(balanced(names,0,names.size())+";",true);r.quality=quality(r.species_tree,1e-6);r.reconciliation="DTLX";
        const std::map<std::string,std::string> m{{"a","S0"},{"b","S8"},{"c","S16"},{"d","S24"},{"e","S31"},{"f","S0"}};
        aioi::SubstitutionParameters sub;aioi::DtlParameters p{.1,.04,.2};aioi::SequenceLikelihood seq(r.alignment,aioi::make_substitution(r.model,aioi::Datatype::dna));
        std::unique_ptr<aioi::ReconciliationBackend> dtl=std::make_unique<aioi::UndatedDtl>(r.species_tree,r.quality,m,p,"uniform",true,true,true,aioi::RecipientAggregation::explicit_sum,aioi::ReferenceSolve::scalar,aioi::OptimizedRecipients::positive_exceptions,aioi::OptimizedSolve::legacy);auto inside=dtl->evaluate(tree,.3);
        expect(dtl->working_memory_bytes()>4194304/3,"Byte-eviction fixture does not allocate large dense state");
        aioi::SearchModel model{seq,dtl.get(),.3,{}};auto score=aioi::score_tree(tree,seq,dtl.get(),model.eta);std::size_t used=1;
        aioi::ParameterEstimator fit(r,m,"uniform",true,true,sub,p,dtl,model);fit.fit(tree,score,used,20);const auto diag=fit.diagnostics(tree);
        expect(field(diag,"DTL_rate_cache_evictions")>0,"Large working backends did not exercise eviction");
        expect(field(diag,"DTL_rate_cache_peak_accounted_bytes")<=4194304,"Growing dense working states escaped retained byte limit");
        close(score.objective,aioi::score_tree(tree,seq,dtl.get(),model.eta).objective);(void)inside;
    }
    std::vector<std::string> labels;for(unsigned i=0;i<32;++i) labels.push_back("S"+std::to_string(i));
    const auto species=aioi::parse_newick(balanced(labels,0,labels.size())+";",true);
    const std::map<std::string,std::string> large_map{{"a","S0"},{"b","S8"},{"c","S16"},{"d","S24"},{"e","S31"},{"f","S0"}};
    {
        aioi::TimingSession timer(true);aioi::UndatedDtl fast(species,quality(species,.8),large_map,{.02,.01,.3},"uniform",true,true,true,aioi::RecipientAggregation::explicit_sum,aioi::ReferenceSolve::scalar,aioi::OptimizedRecipients::positive_exceptions,aioi::OptimizedSolve::legacy);
        const auto initial=fast.working_memory_bytes();
        expect(timer.counters()[static_cast<std::size_t>(aioi::TimingCounter::dtl_dense_systems)]==0,"Iterative backend eagerly allocated dense hidden matrix");
        aioi::UndatedDtl dense(species,quality(species,.8),large_map,{.02,.01,.3},"uniform",true,false);
        expect(initial<dense.working_memory_bytes(),"Lazy dense backend did not reduce owned initial memory");
        for(double eta:{0.,.3,1.,.3}) close(fast.evaluate(tree,eta).log_likelihood,dense.evaluate(tree,eta).log_likelihood);
        expect(fast.linear_solver_statistics().iterative>0,"Lazy iterative path never solved actual inside");
        expect(fast.working_memory_bytes()>=initial,"Memory accounting omitted numerical/cache growth");
    }
    {
        aioi::TimingSession timer(true);aioi::UndatedDtl fallback(species,quality(species,1e-6),large_map,{.9,.001,1},"uniform",true,true,true,aioi::RecipientAggregation::explicit_sum,aioi::ReferenceSolve::scalar,aioi::OptimizedRecipients::positive_exceptions,aioi::OptimizedSolve::legacy);
        aioi::UndatedDtl dense(species,quality(species,1e-6),large_map,{.9,.001,1},"uniform",true,false);
        close(fallback.evaluate(tree,.5).log_likelihood,dense.evaluate(tree,.5).log_likelihood);
        expect(fallback.linear_solver_statistics().dense>0,"Dense numerical fallback was lost");
        expect(timer.counters()[static_cast<std::size_t>(aioi::TimingCounter::dtl_dense_systems)]>0,"Fallback dense matrix allocation missing");
    }
    std::cout<<"Rate reuse checks="<<checks<<", score hits="<<memo_hits<<", backend hits="<<backend_hits<<", evictions="<<evictions<<"; exact fit/budget/incumbent and independent dense/lazy fallback verified\n";
}catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
