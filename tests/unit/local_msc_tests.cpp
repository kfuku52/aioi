#include "aioi/local_msc.hpp"
#include "aioi/error.hpp"
#include <cmath>
#include <iostream>
#include <stdexcept>
using namespace aioi;
void near(double a,double b,double tolerance=1e-8) {if(std::abs(a-b)>tolerance) throw std::runtime_error("local MSC numerical mismatch");}
int main() {try {
    const auto p=LocalMscGuide::prior(1,0);near(p[0],2./3);near(p[1],1./6);near(p[0]+p[1]+p[2],1);
    const std::array<std::string,4> genes={"a","b","c","d"};
    near(LocalMscGuide::quartet_split(parse_newick("(a,(b,(c,d)));",false),genes),0);
    near(LocalMscGuide::quartet_split(parse_newick("((a,c),(b,d));",false),genes),1);
    const auto alignment=parse_fasta(">a\nAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA\n>b\nCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCC\n>c\nAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA\n>d\nCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCC\n","dna");
    const std::map<std::string,std::string> mapping={{"a","A"},{"b","B"},{"c","C"},{"d","D"}};
    LocalMscGuide guide(parse_newick("((A:1,B:1):1,(C:1,D:1):1);",true),mapping,alignment);
    LocalMscGuide reordered(parse_newick("((D:9,C:3):7,(B:2,A:6):5);",true),mapping,alignment);
    if(guide.windows().size()!=1) throw std::runtime_error("four-species quartet missing");
    const auto& w=guide.windows().front();double sum=0;
    for(unsigned i=0;i<3;++i) {
        near(w.log_sequence[i],reference_sequence_log_likelihood(w.fitted_trees[i],compress_patterns(alignment),make_substitution(parse_model("JC",Datatype::dna),Datatype::dna)));
        near(w.log_weight[i],reordered.windows()[0].log_weight[i]);sum+=std::exp(w.log_weight[i]);
    }near(sum,1);
    const auto ac=parse_newick("((a,c),(b,d));",false);if(!(guide.rank(ac)>guide.rank(parse_newick("((a,b),(c,d));",false)))) throw std::runtime_error("sequence evidence must be able to outweigh MSC prior");
    near(guide.rank(ac),guide.rank(parse_newick("(c,(a,(b,d)));",false)));
    LocalMscOptions small;small.evaluation_budget=9;LocalMscGuide limited(parse_newick("((A,B),(C,D));",true),mapping,alignment,small);
    if(limited.evaluations()>9||!limited.windows()[0].profile_budget_limited) throw std::runtime_error("profile budget not enforced");
    LocalMscGuide absent(parse_newick("((((A,X),(B,Y)),C),D);",true),mapping,alignment);
    near(absent.rank(ac),guide.rank(ac));
    bool rejected=false;try {(void)LocalMscGuide::prior(-1,0);}catch(const Error& e){rejected=e.code()==ExitCode::input;}
    if(!rejected) throw std::runtime_error("invalid prior accepted");
    std::cout<<"MSC prior, independent sequence pruning, input invariance, ranking and budget checks passed\n";return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
