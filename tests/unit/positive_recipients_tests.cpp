#include "aioi/detail/positive_recipients.hpp"
#include "aioi/reconciliation.hpp"
#include "aioi/search.hpp"
#include "aioi/timing.hpp"
#include <cmath>
#include <iostream>
#include <random>
#include <stdexcept>

namespace {
std::size_t checks=0;double maximum_score_difference=0;
void expect(bool pass,const char* message) {++checks;if(!pass) throw std::runtime_error(message);}
void close(double a,double b,double tol) {expect(a==b||(std::isfinite(a)&&std::isfinite(b)&&std::abs(a-b)<=tol),"Independent positive recipient reference differs from explicit dense oracle");}
std::string balanced(unsigned a,unsigned b) {
    if(b-a==1) return "S"+std::to_string(a);const auto m=(a+b)/2;return "("+balanced(a,m)+","+balanced(m,b)+")";
}
}
int main() {try {
    std::mt19937 rng(2026101501);
    for(unsigned ns:{1u,2u,3u,8u,16u,50u,100u,500u,1000u}) {
        const auto s=aioi::parse_newick(balanced(0,ns)+";",true);aioi::detail::PositiveRecipients plan(s);
        auto ancestor=[&](std::size_t a,std::size_t b) {for(;;) {if(a==b) return true;if(!s.nodes[b].parent) return false;b=*s.nodes[b].parent;}};
        std::vector<std::vector<std::size_t>> recipients(s.nodes.size());
        for(std::size_t i=0;i<s.nodes.size();++i) for(std::size_t j=0;j<s.nodes.size();++j) if(!ancestor(i,j)&&!ancestor(j,i)) recipients[i].push_back(j);
        for(std::size_t i=0;i<s.nodes.size();++i) expect(plan.counts()[i]==recipients[i].size(),"Recipient membership counts differ");
        for(unsigned trial=0;trial<12;++trial) {
            std::vector<double> values(s.nodes.size()),actual;
            for(std::size_t i=0;i<values.size();++i) values[i]=trial==0?0:trial<4?static_cast<double>(rng()%1000):trial<8?(i==trial?1:1e-280):std::ldexp(1.,-static_cast<int>(rng()%1000));
            plan.means(values,actual);
            for(std::size_t i=0;i<values.size();++i) {
                // A compensated flat sum is independent of the tree operator.
                // Thousands of identical tiny values can accumulate rounding
                // error in the former naive double oracle itself.
                long double sum=0,compensation=0;
                for(auto j:recipients[i]) {const auto value=static_cast<long double>(values[j]);const auto next=sum+value;compensation+=std::abs(sum)>=std::abs(value)?(sum-next)+value:(value-next)+sum;sum=next;}
                const auto expected=recipients[i].empty()?0:static_cast<double>((sum+compensation)/static_cast<long double>(recipients[i].size()));
                if(trial<4) expect(actual[i]==expected,"Integer/zero recipient sums are not exact");
                else expect(std::abs(actual[i]-expected)<=3e-14*std::abs(expected),"Uneven positive sum lost relative precision");
                expect(actual[i]>=0,"Positive recipient sum became negative");
            }
            const auto retained=actual;std::vector<double> zero(values.size());plan.means(zero,actual);plan.means(values,actual);expect(actual==retained,"Recipient scratch leaked between calls");
        }
    }
    aioi::TimingSession timer(true);aioi::TimingScope scope(aioi::TimingPhase::run);
    for(unsigned ns:{4u,16u,50u}) {
        const auto s=aioi::parse_newick(balanced(0,ns)+";",true);auto g=aioi::parse_newick("(((a,b),c),(d,(e,f)));",false);
        std::map<std::string,std::string> mapping;unsigned k=0;for(auto gene:{"a","b","c","d","e","f"}) mapping[gene]="S"+std::to_string((k++*7)%ns);
        for(auto origin:{"uniform","crown"}) for(double rho:{1e-6,.7,1.}) for(auto p:{aioi::DtlParameters{.02,0,.3},aioi::DtlParameters{.08,.04,.3}}) {
            aioi::QualityResult q;for(auto label:s.leaf_labels()) q.species[label].detection=rho;
            aioi::UndatedDtl old(s,q,mapping,p,origin,true,false);
            auto current=std::make_unique<aioi::UndatedDtl>(s,q,mapping,p,origin,true,false,false,aioi::RecipientAggregation::positive_subtrees);
            current=current->with_parameters(p);
            expect(old.extinction()==current->extinction()&&old.biological_extinction()==current->biological_extinction(),"Reference extinction setup changed");
            close(old.ascertainment_probability(),current->ascertainment_probability(),1e-12);
            for(unsigned trial=0;trial<30;++trial) {
                auto candidates=trial%2?aioi::nni_neighbors(g):aioi::root_candidates(g);g=candidates[rng()%candidates.size()];
                for(double eta:{0.,.3,1.}) {
                    const auto a=old.evaluate(g,eta),b=current->evaluate(g,eta);
                    close(a.log_likelihood,b.log_likelihood,1e-8);close(a.log_ascertainment_correction,b.log_ascertainment_correction,1e-12);
                    maximum_score_difference=std::max(maximum_score_difference,std::abs(a.log_likelihood-b.log_likelihood));
                    close(b.log_likelihood,current->evaluate(g,eta).log_likelihood,0);
                }
            }
            expect(current->linear_solver_statistics().iterative==0&&current->cache_statistics().subtree_hits==0,"Verifier uses optimized solve/cache");
        }
    }
    scope.finish();const auto& phases=timer.phases();
    expect(phases[static_cast<std::size_t>(aioi::TimingPhase::reference_recipient_positive)].calls>0,"Positive reference timing missing");
    expect(phases[static_cast<std::size_t>(aioi::TimingPhase::reference_recipient_explicit)].calls>0,"Explicit reference timing missing");
    expect(phases[static_cast<std::size_t>(aioi::TimingPhase::reference_lu_forward)].calls>0,"Reference substitution timing missing");
    std::uint64_t total=0;for(auto p:phases) total+=p.exclusive_ns;
    expect(total==phases[static_cast<std::size_t>(aioi::TimingPhase::run)].inclusive_ns,"Reference timings fail exclusive partition");
    std::cout<<checks<<" positive recipient checks; maximum dense score difference="<<maximum_score_difference<<"; counts/zeros/extreme mass/1000species/rates/eta/root/NNI/independence/timing verified\n";
}catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
