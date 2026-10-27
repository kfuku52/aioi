#include "aioi/likelihood.hpp"
#include "aioi/error.hpp"
#include "aioi/search.hpp"
#include "aioi/parameters.hpp"
#include <algorithm>
#include <cmath>
#include <iostream>
#include <stdexcept>
#include <thread>
#include <exception>

namespace {
std::size_t checks=0;
void close(double a,double b,double tolerance,const char* name) {
    ++checks;
    if(!std::isfinite(a)||!std::isfinite(b)||std::abs(a-b)>tolerance)
        throw std::runtime_error(std::string(name)+": "+std::to_string(a)+" vs "+std::to_string(b));
}
void run() {
    // Concurrent first calls and caller mutations must not share mutable state.
    std::array<aioi::Substitution,8> parallel;
    std::array<std::exception_ptr,8> errors{};
    std::vector<std::thread> workers;
    for(unsigned i=0;i<parallel.size();++i) workers.emplace_back([&,i] {
        try {parallel[i]=aioi::make_substitution(aioi::parse_model(i%2?"LG":"WAG",aioi::Datatype::aa),aioi::Datatype::aa);}
        catch(...) {errors[i]=std::current_exception();}
    });
    for(auto& worker:workers) worker.join();
    for(unsigned i=0;i<parallel.size();++i) {
        if(errors[i]) std::rethrow_exception(errors[i]);
        if(parallel[i].q!=parallel[i%2].q||parallel[i].eigenvalues!=parallel[i%2].eigenvalues||parallel[i].eigenvectors!=parallel[i%2].eigenvectors)
            throw std::runtime_error("Concurrent empirical model preparation changed the basis");
        const auto expected=parallel[i];parallel[i].q[0]=123;parallel[i].eigenvectors[0]=456;
        const auto fresh=aioi::make_substitution(aioi::parse_model(i%2?"LG":"WAG",aioi::Datatype::aa),aioi::Datatype::aa);
        if(fresh.q!=expected.q||fresh.eigenvalues!=expected.eigenvalues||fresh.eigenvectors!=expected.eigenvectors)
            throw std::runtime_error("Caller mutation escaped an owned empirical model");
        parallel[i]=expected;++checks;
    }

    const auto baseline=aioi::make_substitution(aioi::parse_model("JC",aioi::Datatype::dna),aioi::Datatype::dna);
    const aioi::Substitution legacy{baseline.states,baseline.frequencies,baseline.q,
        baseline.rates,baseline.weights,baseline.eigenvalues,baseline.eigenvectors};
    if(legacy.eigenvalues!=baseline.eigenvalues||legacy.eigenvectors!=baseline.eigenvectors||
       !legacy.empirical_exchangeabilities.empty()) throw std::runtime_error("Legacy Substitution aggregate initialization changed");
    for(double length:{0.,.4}) {
        const auto old_transition=legacy.transition(length),new_transition=baseline.transition(length);
        for(std::size_t i=0;i<old_transition.size();++i) close(old_transition[i],new_transition[i],0,"Legacy aggregate transition bits");
    }
    const auto a=aioi::parse_fasta(">a\nARNDCQEGHILKMFPSTWYVBZJX?-AAAA\n>b\nARNDCQEGHILKMFPSTWYVDQIX?-RRRR\n>c\nVRNDCQEGHILKMFPSTWYVNELX?-AAAA\n>d\nVRNDCQEGHILKMFPSTWYVDQIX?-RRRR\n","aa");
    const auto tree=aioi::parse_newick("((a:0.13,b:0.27):0.19,(c:0.31,d:0.12):0.22);",false);
    for(const std::string name:{"LG","WAG","LG+G4+I","WAG+G8+I"}) {
        aioi::SubstitutionParameters p;p.gamma_shape=.45;p.invariant_fraction=.3;
        const auto s=aioi::make_substitution(aioi::parse_model(name,aioi::Datatype::aa),aioi::Datatype::aa,p);
        close(static_cast<double>(s.states),20,0,"AA state count");
        close(s.empirical_exchangeabilities[0],name.starts_with("LG")?.425093:.551571,1e-14,"Published A/R exchangeability and alphabet order");
        double mean=0;
        for(std::size_t i=0;i<20;++i) {
            double row=0,stationary=0;mean-=s.frequencies[i]*s.q[i*20+i];
            for(std::size_t j=0;j<20;++j) {
                row+=s.q[i*20+j];stationary+=s.frequencies[j]*s.q[j*20+i];
                close(s.frequencies[i]*s.q[i*20+j],s.frequencies[j]*s.q[j*20+i],1e-14,"Detailed balance");
            }
            close(row,0,1e-13,"Q row sum");close(stationary,0,1e-13,"Stationarity");
        }
        close(mean,1,1e-13,"Unit expected substitution rate");
        double lambda=0;for(std::size_t i=0;i<20;++i) lambda=std::max(lambda,-s.q[i*20+i]);
        std::vector<double> power(400,0),sum(400,0),r=s.q;
        for(double& x:r)x/=lambda;
        for(std::size_t i=0;i<20;++i) {power[i*20+i]=1;r[i*20+i]+=1;}
        double coefficient=std::exp(-lambda*.5);
        for(unsigned k=0;k<120;++k) {
            for(std::size_t i=0;i<400;++i)sum[i]+=coefficient*power[i];
            std::vector<double> next(400,0);
            for(std::size_t i=0;i<20;++i)for(std::size_t j=0;j<20;++j)for(std::size_t l=0;l<20;++l)next[i*20+j]+=power[i*20+l]*r[l*20+j];
            power=std::move(next);coefficient*=lambda*.5/(k+1);
        }
        const auto transition=s.transition(.5);
        for(std::size_t i=0;i<400;++i)close(transition[i],sum[i],2e-12,"Independent uniformization");
        aioi::SequenceLikelihood cached(a,s),full(a,s,false);
        const auto expected=aioi::reference_sequence_log_likelihood(tree,aioi::compress_patterns(a),s);
        close(cached.evaluate(tree),expected,1e-8,"CPU BEAGLE vs independent scaled pruning");
        for(auto id:aioi::postorder(tree))if(id!=tree.root) {
            const auto edge=cached.edge_likelihood(tree,id),uncached=full.edge_likelihood(tree,id);
            for(double length:{0.,1e-12,.01,.5,10.}) {
                auto changed=tree;changed.nodes[id].length=length;
                close(edge.evaluate(length),cached.evaluate(changed),1e-8,"Cached edge vs full pruning");
                close(edge.evaluate(length),uncached.evaluate(length),1e-8,"Cached outside vs full outside");
            }
            const double x=.3,h=1e-4;const auto d=edge.derivatives(x);
            close(d[0],edge.evaluate(x),1e-8,"Derivative likelihood");
            close(d[1],(edge.evaluate(x+h)-edge.evaluate(x-h))/(2*h),1e-4,"Edge gradient finite difference");
            close(d[2],(edge.evaluate(x+h)-2*edge.evaluate(x)+edge.evaluate(x-h))/(h*h),1e-3,"Edge Hessian finite difference");
        }
        for(const auto& rooted:aioi::root_candidates(tree))close(cached.evaluate(rooted),expected,1e-8,"Root invariant AA pruning");
        cached.release_workspace();close(cached.evaluate(tree),expected,1e-8,"AA workspace recreation");
        // Empirical AA parameters stay fixed while Gamma/I are fitted.
        aioi::ValidationReport report;report.alignment=a;report.model=aioi::parse_model(name,aioi::Datatype::aa);report.reconciliation="none";
        aioi::SearchModel model{cached,nullptr,0};aioi::DtlParameters rates;
        aioi::JointScore score;score.sequence=score.objective=expected;score.reconciliation=0;
        std::unique_ptr<aioi::ReconciliationBackend> no_dtl;
        aioi::ParameterEstimator estimator(report,{},"uniform",true,false,p,rates,no_dtl,model);
        std::size_t evaluations=0;estimator.fit_sequence(tree,score,evaluations,4000);
        if(score.sequence<expected-1e-8)throw std::runtime_error("AA ML decreased likelihood");
        close(p.frequencies[0],.25,0,"Unused DNA frequencies are not fitted to AA data");
        close(score.sequence,cached.evaluate(tree),1e-8,"AA ML restores selected ASRV parameters");
    }
    for(const std::string unsupported:{"JTT","LG+F","LG+FO","LG+R4"}) {
        bool rejected=false;try {aioi::make_substitution(aioi::parse_model(unsupported,aioi::Datatype::aa),aioi::Datatype::aa);}catch(const aioi::Error& e){rejected=e.code()==aioi::ExitCode::unsupported;}
        if(!rejected)throw std::runtime_error("Unsupported AA option silently accepted");
    }
}
}
int main(){try{run();std::cout<<checks<<" AA checks passed\n";}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
