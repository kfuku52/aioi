#include "aioi/search.hpp"
#include "aioi/error.hpp"
#include "aioi/timing.hpp"
#include <cmath>
#include <iostream>
#include <stdexcept>

namespace {
std::size_t checks=0;
void expect(bool ok,const char* text){++checks;if(!ok)throw std::runtime_error(text);}
void close(double x,double y,double tolerance,const char* text){expect(std::isfinite(x)==std::isfinite(y),text);if(std::isfinite(x))expect(std::abs(x-y)<=tolerance,text);}
}
int main(){try{
    using namespace aioi;
    const auto species=parse_newick("((A,B),(C,D));",true);
    const auto gene=parse_newick("(((a,c),e),(b,d));",false);
    const std::map<std::string,std::string> mapping{{"a","A"},{"b","B"},{"c","C"},{"d","D"},{"e","A"}};
    for(double rho:{1.,std::nextafter(1.,0.),.7})for(double transfer:{0.,1e-12,.04})for(auto limits:{InsideCacheLimits{0,0},InsideCacheLimits{4096,8},InsideCacheLimits{1048576,4096}}){
        QualityResult quality;for(const auto& label:species.leaf_labels())quality.species[label].detection=rho;
        InsideCacheBudget budget(limits);UndatedDtl cached(species,quality,mapping,{.02,transfer,.3});
        UndatedDtl oracle(species,quality,mapping,{.02,transfer,.3},"uniform",true,false,false);
        for(double eta:{0.,std::nextafter(0.,1.),.37,1.,0.}){
            const auto expected=oracle.evaluate(gene,eta).log_likelihood;
            close(cached.evaluate(gene,eta).log_likelihood,expected,1e-9,"Boundary likelihood differs from independent dense oracle");
            {RootInsideReuse scan(&cached,gene);RootCandidates roots(gene);for(unsigned i=0;i<3&&roots.next();++i)
                close(cached.evaluate(roots.view(),eta).log_likelihood,oracle.evaluate(roots.tree(),eta).log_likelihood,1e-9,"Root/eta cache contamination");}
        }
        for(std::size_t i=0;i<species.nodes.size();++i){
            close(cached.extinction()[i],oracle.extinction()[i],1e-12,"Observed extinction differs");
            close(cached.biological_extinction()[i],oracle.biological_extinction()[i],1e-12,"Biological extinction differs");
            expect(cached.biological_extinction()[i]<=cached.extinction()[i]+1e-13,"Detection changes biological extinction");
        }
        if(rho==1)expect(cached.extinction()==cached.biological_extinction(),"Complete-detection boundaries differ");
        if(transfer==0){
            const auto analytic=cached.evaluate_gradient(gene,.37,true);
            // First-order differences at h=1e-6 have O(1) truncation error
            // here even in the frozen baseline. Verify second-order forward
            // differences at two steps without crossing the rate boundary.
            for(double h:{1e-7,1e-8}) {
                auto one=cached.with_parameters({.02,h,.3});
                auto two=cached.with_parameters({.02,2*h,.3});
                const auto finite=(-3*cached.evaluate(gene,.37).log_likelihood+
                    4*one->evaluate(gene,.37).log_likelihood-two->evaluate(gene,.37).log_likelihood)/(2*h);
                close(analytic.gradient[1],finite,1e-3,"Zero-transfer specialization erased transfer derivative");
            }
        }
        auto changed=cached.with_parameters({.03,transfer,.2});UndatedDtl changed_oracle(species,quality,mapping,{.03,transfer,.2},"uniform",true,false,false);
        close(changed->evaluate(gene,.37).log_likelihood,changed_oracle.evaluate(gene,.37).log_likelihood,1e-9,"Rate-generation reuse changed score");
        const auto stats=cached.cache_statistics();expect(stats.bytes<=limits.bytes&&stats.entries<=limits.entries,"Inside cache budget exceeded");
    }
    for(double rho:{1.,std::nextafter(1.,0.),.7}){
        QualityResult quality;for(const auto& label:species.leaf_labels())quality.species[label].detection=rho;
        TimingSession timing(true);TimingScope run(TimingPhase::run);
        UndatedDtl model(species,quality,mapping,{.02,0,.3});
#if AIOI_TEST_COMPLETE_EXTINCTION
        expect(timing.phases()[static_cast<std::size_t>(TimingPhase::extinction_biological)].calls==(rho==1?0:1),"Biological extinction was skipped outside exact complete detection");
#endif
        const auto before=timing.counters()[static_cast<std::size_t>(TimingCounter::dtl_recipient_calls)];
        model.evaluate(gene,0);model.evaluate(gene,.37);
#if AIOI_TEST_ZERO_TRANSFER
        expect(timing.counters()[static_cast<std::size_t>(TimingCounter::dtl_recipient_calls)]==before,"Zero-transfer scoring still aggregated recipients");
#endif
        run.finish();
    }
    {
        // Complete mapped tips do not imply complete detection in an unmapped species.
        const auto expanded=parse_newick("(((A,B),(C,D)),E);",true);QualityResult quality;
        for(const auto& label:expanded.leaf_labels())quality.species[label].detection=label=="E"?.5:1.;
        UndatedDtl model(expanded,quality,mapping,{.02,.04,.3});
        UndatedDtl oracle(expanded,quality,mapping,{.02,.04,.3},"uniform",true,false,false);
        close(model.evaluate(gene,.37).log_likelihood,oracle.evaluate(gene,.37).log_likelihood,1e-9,"Unmapped detection was ignored");
        for(std::size_t i=0;i<expanded.nodes.size();++i)if(expanded.nodes[i].label=="E")
            expect(model.extinction()[i]>model.biological_extinction()[i],"Partial unmapped tip reused biological extinction");
    }
    std::cout<<"Recurrence boundary checks="<<checks<<"; dense likelihoods, eta cache reuse, detection boundaries, transfer derivative and rate generations verified\n";
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
