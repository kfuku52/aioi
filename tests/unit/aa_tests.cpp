#include "aioi/likelihood.hpp"
#include "aioi/detail/branch_trials.hpp"
#include "aioi/error.hpp"
#include "aioi/search.hpp"
#include "aioi/parameters.hpp"
#include <algorithm>
#include <cmath>
#include <iostream>
#include <limits>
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
std::vector<double> uniformization(const aioi::Substitution& s,double distance) {
    double lambda=0;for(std::size_t i=0;i<20;++i) lambda=std::max(lambda,-s.q[i*20+i]);
    std::vector<double> power(400,0),sum(400,0),r=s.q;
    for(double& x:r)x/=lambda;
    for(std::size_t i=0;i<20;++i) {power[i*20+i]=1;r[i*20+i]+=1;}
    double coefficient=std::exp(-lambda*distance);
    for(unsigned k=0;k<120;++k) {
        for(std::size_t i=0;i<400;++i)sum[i]+=coefficient*power[i];
        std::vector<double> next(400,0);
        for(std::size_t i=0;i<20;++i)for(std::size_t j=0;j<20;++j)for(std::size_t l=0;l<20;++l)next[i*20+j]+=power[i*20+l]*r[l*20+j];
        power=std::move(next);coefficient*=lambda*distance/(k+1);
    }
    return sum;
}

void protein_transitions(const aioi::Substitution& s) {
    const double boundary=1/(-*std::min_element(s.eigenvalues.begin(),s.eigenvalues.end()));
    for(double t : {-0.,0.,1e-200,1e-12,1e-8,std::nextafter(1e-8,1.),1e-6,3e-4,.05,
                    std::nextafter(boundary,0.),boundary,std::nextafter(boundary,1.),2.}) {
        const auto p=s.transition(t),expected=uniformization(s,t);
        for(std::size_t i=0;i<20;++i) {
            double sum=0;
            for(std::size_t j=0;j<20;++j) {
                const auto k=20*i+j;
                sum+=p[k];
                if(t==0) close(p[k],i==j?1.:0.,0.,"Protein identity");
                else close(p[k]/expected[k],1.,1e-11,"Relative protein transition vs uniformization");
                close(s.frequencies[i]*p[k],s.frequencies[j]*p[20*j+i],1e-14,"Protein reversibility");
            }
            close(sum,1.,2e-14,"Protein transition row sum");
        }
    }
    const auto limit=s.transition(1e6);
    for(std::size_t k=0;k<400;++k)
        close(limit[k],s.frequencies[k%20],1e-13,"Saturated protein transition");
    for(double t : {-1.,std::numeric_limits<double>::infinity(),std::numeric_limits<double>::quiet_NaN()}) {
        try {s.transition(t);}
        catch(const aioi::Error& e) {if(e.code()==aioi::ExitCode::input) continue;}
        throw std::runtime_error("Invalid protein distance accepted");
    }
}

void rare_protein_edge() {
    // An identity sister fixes the ancestor at C. Repeated observations
    // of E amplify a small relative error in this rare transition.
    constexpr std::size_t sites=768;
    const auto data=aioi::parse_fasta(">a\n"+std::string(sites,'C')+"\n>b\n"+std::string(sites,'E')+"\n","aa");
    auto tree=aioi::parse_newick("(a:0,b:0);",false);
    const auto tip=tree.nodes[tree.root].children.back();
    const auto model=aioi::make_substitution(aioi::parse_model("LG+R4",aioi::Datatype::aa),aioi::Datatype::aa);
    aioi::SequenceLikelihood cached(data,model),full(data,model,false);
    const auto edge=cached.edge_likelihood(tree,tip),uncached=full.edge_likelihood(tree,tip);
    // Expand the same observation to exercise the packet retry as well.
    auto expanded=edge;
    expanded.pattern_weights.assign(sites,1.);
    for(auto field : {&aioi::EdgeLikelihood::coefficients,&aioi::EdgeLikelihood::inside,
                      &aioi::EdgeLikelihood::outside,&aioi::EdgeLikelihood::log_scales}) {
        auto& values=expanded.*field;
        const auto& pattern=edge.*field;
        values.reserve(sites*pattern.size());
        for(std::size_t i=1;i<sites;++i) values.insert(values.end(),pattern.begin(),pattern.end());
    }
    expanded.prepare_mixture();
    expanded.lg_branch_category_packets=true;
    std::vector<double> scratch;
    const aioi::detail::BranchTrials trials(expanded,&scratch);
    for(double t : {1e-12,5e-6,3.5e-4,.001}) {
        double p=0,first=0,second=0;
        for(std::size_t c=0;c<model.rates.size();++c) {
            const auto rate=model.rates[c],weight=model.weights[c];
            const auto m=uniformization(model,t*rate);
            p+=weight*m[4*20+6];
            for(std::size_t i=0;i<20;++i) {
                const auto a=weight*rate*model.q[4*20+i];
                first+=a*m[i*20+6];
                for(std::size_t j=0;j<20;++j)
                    second+=a*rate*model.q[i*20+j]*m[j*20+6];
            }
        }
        tree.nodes[tip].length=t;
        const double expected=sites*std::log(model.frequencies[4]*p),slope=first/p;
        close(cached.evaluate(tree),expected,1e-8,"Cached rare protein score");
        close(full.evaluate(tree),expected,1e-8,"Fresh rare protein score");
        close(trials.evaluate(t),expected,1e-8,"Uncompressed protein trial");
        const auto trial=trials.derivatives(t);
        close(trial[0],expected,1e-8,"Uncompressed protein derivative score");
        close(trial[1]/(sites*slope),1.,1e-10,"Uncompressed protein gradient");
        close(trial[2]/(sites*(second/p-slope*slope)),1.,1e-10,"Uncompressed protein curvature");
        for(const auto* profile : {&edge,&uncached}) {
            close(profile->evaluate(t),expected,1e-8,"Rare protein edge score");
            const auto d=profile->derivatives(t);
            close(d[0],expected,1e-8,"Rare protein derivative score");
            close(d[1]/(sites*slope),1.,1e-10,"Rare protein gradient");
            close(d[2]/(sites*(second/p-slope*slope)),1.,1e-10,"Rare protein curvature");
        }
    }

    // Put rare sites on either side of a packet boundary and in the last
    // lane. Regular lanes must retain their original reductions on retry.
    const auto same=aioi::parse_fasta(">a\nC\n>b\nC\n","aa");
    const auto common=aioi::SequenceLikelihood(same,model).edge_likelihood(tree,tip);
    auto mixed=expanded;
    for(auto field : {&aioi::EdgeLikelihood::coefficients,&aioi::EdgeLikelihood::inside,
                      &aioi::EdgeLikelihood::outside,&aioi::EdgeLikelihood::log_scales}) {
        const auto& row=common.*field;
        for(std::size_t i=0;i<sites-1;++i) if(i!=7 && i!=8 && i!=509)
            std::copy(row.begin(),row.end(),(mixed.*field).data()+i*row.size());
    }
    mixed.prepare_mixture();
    std::vector<double> mixed_scratch;
    const aioi::detail::BranchTrials packets(mixed,&mixed_scratch);
    auto plain=mixed;
    plain.lg_branch_category_packets=false;
    for(double t : {3.5e-4,.001,.25}) {
        close(packets.evaluate(t),plain.evaluate(t),0.,"Mixed protein trial score order");
        const auto actual=packets.derivatives(t),scalar=plain.derivatives(t);
        const auto rare=edge.derivatives(t),regular=common.derivatives(t);
        for(unsigned i=0;i<3;++i) {
            close(actual[i],scalar[i],0.,"Mixed protein derivative order");
            const double expected=4.*rare[i]/sites+(sites-4)*regular[i];
            close(actual[i],expected,1e-10*std::max(1.,std::abs(expected)),"Mixed protein lane selection");
        }
    }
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

    protein_transitions(parallel[0]);
    protein_transitions(parallel[1]);
    rare_protein_edge();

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
    {
        aioi::SubstitutionParameters p;
        p.free_rate_rates={0.,.5,1.,1e4};
        p.free_rate_weights={.25,.5,.24995,.00005};
        const auto model=aioi::make_substitution(aioi::parse_model("LG+R4",aioi::Datatype::aa),aioi::Datatype::aa,p);
        auto changed=tree;
        changed.nodes[changed.nodes[changed.root].children.front()].length=0.;
        const auto expected=aioi::reference_sequence_log_likelihood(changed,aioi::compress_patterns(a),model);
        aioi::SequenceLikelihood cached(a,model),full(a,model,false);
        close(cached.evaluate(changed),expected,1e-8,"Ambiguous protein tips with zero and high rates");
        close(full.evaluate(changed),expected,1e-8,"Fresh protein mixture with identity and saturated rows");
    }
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
        const auto sum=uniformization(s,.5);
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
    for(const std::string unsupported:{"JTT","LG+F","LG+FO"}) {
        bool rejected=false;try {aioi::make_substitution(aioi::parse_model(unsupported,aioi::Datatype::aa),aioi::Datatype::aa);}catch(const aioi::Error& e){rejected=e.code()==aioi::ExitCode::unsupported;}
        if(!rejected)throw std::runtime_error("Unsupported AA option silently accepted");
    }
}
}
int main(){try{run();std::cout<<checks<<" AA checks passed\n";}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
