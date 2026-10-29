#include "aioi/search.hpp"
#include "aioi/search_deadline.hpp"
#include <bit>
#include <cmath>
#include <iostream>
#include <set>
#include <stdexcept>

struct Probe final: aioi::ReconciliationBackend {
    mutable std::size_t calls=0;
    mutable std::set<std::uint64_t> keys;
    aioi::ReconciliationScore evaluate(const aioi::Tree&,double eta) const override {
        ++calls;keys.insert(std::bit_cast<std::uint64_t>(eta));
        const double value=-(eta-.61)*(eta-.61);
        return {value,0,value,0};
    }
    std::unique_ptr<aioi::ReconciliationBackend> clone_parameters(aioi::DtlParameters) const override {return std::make_unique<Probe>();}
    double ascertainment_probability() const override {return 1;}
    std::size_t working_memory_bytes() const override {return sizeof(*this);}
};
void check(bool value,const char* message) {if(!value) throw std::runtime_error(message);}
int main() {try {
    const auto tree=aioi::parse_newick("((a,b),(c,d));",false);aioi::JointScore score;
    std::size_t checked=0;
    for(std::size_t cap:{0,1,2,4,8,16,30,100}) for(double start:{0.,.2,.5,1.,.61}) {
        Probe backend;std::size_t used=0;
        const auto fit=aioi::profile_root_eta(tree,backend,score,start,.1,used,cap,2,.4,.9);
        check(used<=cap&&used==fit.evaluations,"Trial budget changed");
        check(backend.calls==backend.keys.size(),"Repeated exact eta recomputed");
        if(used) {
            const double expected=-(fit.eta-.61)*(fit.eta-.61)-.1*fit.eta-2*(fit.eta-.4)*(fit.eta-.4);
            check(std::abs(fit.score.objective-expected)<1e-15,"Wrong eta/prior score");
        }
        if(cap==100) check(fit.complete&&used>backend.calls,"Repeated endpoint not reused");
        ++checked;
    }
    Probe backend;std::size_t used=7;
    aioi::SearchDeadline deadline(aioi::SearchDeadline::Clock::time_point::min());
    const auto stopped=aioi::profile_root_eta(tree,backend,score,.2,0,used,100);
    check(!stopped.complete&&used==7&&backend.calls==0,"Deadline bypassed");
    std::cout<<checked<<" budget/start/hint cases and deadline passed\n";
}catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 1;}}
