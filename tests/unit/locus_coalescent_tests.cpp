#include "aioi/research/locus_coalescent.hpp"
#include "aioi/input.hpp"
#include "aioi/error.hpp"
#include <cmath>
#include <iostream>
#include <stdexcept>
using namespace aioi;using namespace aioi::research;
void near(double a,double b) {if(std::abs(a-b)>2e-10) throw std::runtime_error("locus/coalescent probability mismatch");}
int main() {try {
    const auto s=parse_newick("(A:1,B:1);",true);LocusModelOptions o;o.duplication=.25;o.loss=.2;o.steps_per_epoch=4;
    LocusCoalescentModel dl(s,o);near(dl.total_history_mass(),1);
    auto counts=dl.copy_count_distribution();double sum=0;for(const auto& [k,p]:counts) {(void)k;sum+=p;}near(sum,1);
    const std::map<std::string,std::string> mapping={{"a0","A"},{"a1","A"},{"b0","B"}};
    double total=0;for(auto text:{"((a0,a1),b0);","((a0,b0),a1);","((a1,b0),a0);"}) total+=std::exp(dl.evaluate(parse_newick(text,false),mapping).log_probability);
    near(total,counts.at("A:2,B:1")/dl.nonempty_probability());
    near(dl.evaluate(parse_newick("((a0,b0),a1);",false),mapping).log_probability,dl.evaluate(parse_newick("((a1,b0),a0);",false),mapping).log_probability);
    o.allow_transfer=true;LocusCoalescentModel dtl_zero(s,o);
    near(dtl_zero.evaluate(parse_newick("((a0,a1),b0);",false),mapping).log_probability,dl.evaluate(parse_newick("((a0,a1),b0);",false),mapping).log_probability);
    o.duplication=0;o.transfer=.3;o.loss=0;LocusCoalescentModel transfer(s,o);
    auto t=transfer.evaluate(parse_newick("((a0,a1),b0);",false),mapping);near(t.conditional_event_expectations[1],1);
    o.loss=.2;LocusCoalescentModel recolonization(s,o);
    if(recolonization.copy_count_distribution().at("A:0,B:2")<=0) throw std::runtime_error("transfer/loss histories not represented");
    o={};LocusCoalescentModel zero(parse_newick("((A:.4,B:.4):.6,C:1);",true),o);
    near(std::exp(zero.evaluate(parse_newick("((a,b),c);",false),{{"a","A"},{"b","B"},{"c","C"}}).log_probability),1-2*std::exp(-.6)/3);
    o.duplication=.25;o.loss=.2;o.continuous_monte_carlo=true;o.samples=256;o.seed=42;
    LocusCoalescentModel continuous_dl(s,o);o.allow_transfer=true;LocusCoalescentModel continuous_dtl(s,o);
    if(continuous_dl.copy_count_distribution()!=continuous_dtl.copy_count_distribution()) throw std::runtime_error("continuous T=0 not DL");
    o.history_limit=1;bool rejected=false;try {LocusCoalescentModel too_large(s,o);}catch(const Error& e){rejected=e.code()==ExitCode::resource;}
    if(!rejected) throw std::runtime_error("history resource limit must fail explicitly");
    o={};o.transfer=.2;rejected=false;try {LocusCoalescentModel unsupported_transfer(s,o);}catch(const Error& e){rejected=e.code()==ExitCode::unsupported;}
    if(!rejected) throw std::runtime_error("DL must not silently accept transfer");
    o={};rejected=false;
    try {LocusCoalescentModel stem(parse_newick("(A:1,B:1):.2;",true),o);}catch(const Error& e){rejected=e.code()==ExitCode::unsupported;}
    if(!rejected) throw std::runtime_error("root stem must not be silently discarded");
    auto unrooted=parse_newick("(a,b);",false);unrooted.unrooted=true;rejected=false;
    try {(void)zero.evaluate(unrooted,{{"a","A"},{"b","B"}});}catch(const Error& e){rejected=e.code()==ExitCode::input;}
    if(!rejected) throw std::runtime_error("two-tip shortcut must require rooted genealogy");
    std::cout<<"locus probability, labels, transfer, continuous boundary and resource checks passed\n";return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
