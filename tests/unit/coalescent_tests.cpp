#include "aioi/research/coalescent.hpp"
#include "aioi/input.hpp"
#include "aioi/error.hpp"
#include <cmath>
#include <iostream>
#include <stdexcept>
using namespace aioi;
using namespace aioi::research;
void near(double a,double b) {if(std::abs(a-b)>1e-11) throw std::runtime_error("coalescent analytic mismatch");}
int main() {try {
    auto p=species_populations(parse_newick("((A:.1,B:.1):.4,C:8);",true),{{"a","A"},{"b","B"},{"c","C"}});
    near(std::exp(coalescent_probability(p,parse_newick("((a,b),c);",false)).log_probability),1-2*std::exp(-.4)/3);
    near(std::exp(coalescent_probability(p,parse_newick("((a,c),b);",false)).log_probability),std::exp(-.4)/3);
    auto f=read_population_tsv("node\tparent\tlength\tfounder\tsamples\n0\t-\t0\t0\t-\n1\t0\t1\t0\ta\n2\t0\t.3\t1\t-\n3\t2\t0\t0\tb\n4\t2\t0\t0\tc\n");
    auto good=coalescent_probability(f,parse_newick("(a,(b,c));",false));near(std::exp(good.log_probability),1);
    near(std::exp(good.log_founder_condition),1-std::exp(-.3));
    auto bad=coalescent_probability(f,parse_newick("((a,b),c);",false));if(bad.feasible) throw std::runtime_error("founder violation must be infeasible");
    f.nodes[2].length=0;bool rejected=false;
    try {(void)coalescent_probability(f,parse_newick("(a,(b,c));",false));}catch(const Error& e) {rejected=e.code()==ExitCode::unsupported;}
    if(!rejected) throw std::runtime_error("zero founder conditioning not rejected");
    f.nodes[2].length=.3;f.nodes[4].samples={"b"};rejected=false;
    try {(void)coalescent_probability(f,parse_newick("(a,(b,c));",false));}catch(const Error& e) {rejected=e.code()==ExitCode::input;}
    if(!rejected) throw std::runtime_error("duplicate samples not rejected");
    std::cout<<"coalescent analytic, founder, zero-mass and input checks passed\n";return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
