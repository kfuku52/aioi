// Standalone diagnostic linked against the patched core. The CLI gates are
// tested separately. All scores here use the same tree topology and D/L.
#include "aioi/detail/free_rate_line.hpp"
#include "aioi/sha256.hpp"
#include <algorithm>
#include <chrono>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <numeric>
#include <sstream>
#include <stdexcept>

namespace {
using namespace aioi;

void check(bool ok,const char* why) {
    if(!ok) throw std::runtime_error(why);
}

void probe(const Alignment& data,const Tree& tree,UndatedDtl& dtl,SubstitutionParameters p,
           bool supported=false) {
    const auto type=data.datatype;
    const auto model=parse_model(type==Datatype::dna?"GTR+R4":"LG+R4",type);
    const auto start=make_substitution(model,type,p);
    // Use the CLI's raw coordinate convention for these sorted starts.
    for(auto* v:{&p.free_rate_rates,&p.free_rate_weights}) {
        const auto anchor=v->back();
        for(auto& x:*v) x/=anchor;
    }
    SequenceLikelihood seq(data,start,true,true,0,nullptr,8);
    seq.set_model_fit_workers(8);
    SearchResult out;
    out.tree=tree;
    out.score=score_tree(tree,seq,&dtl,0);
    const auto before=out.score;
    if(type==Datatype::dna && data.masks.size()==10000 && start.rates.back()>5000)
        check(std::abs(before.objective+6648076.696051472)<1e-6,"Saved state mismatch");
    const auto show=[&](const Substitution& m) {
        std::cout<<" S="<<out.score.sequence<<" J="<<out.score.objective<<" rates";
        for(auto x:m.rates) std::cout<<' '<<x;
        std::cout<<" weights";
        for(auto x:m.weights) std::cout<<' '<<x;
    };
    show(start);
    if(supported) {
        auto fast=start;
        fast.rates={start.rates.back()};
        fast.weights={1};
        const auto one=compress_patterns(parse_fasta(">a\nA\n>b\nC\n","dna"));
        const double mass=start.weights.back()*std::exp(reference_sequence_log_likelihood(tree,one,fast)-
            reference_sequence_log_likelihood(tree,one,start));
        std::cout<<" posterior="<<mass;
        check(mass>.8,"Weak fast class control");
    }
    const detail::FreeRateLine line{model,p};
    unsigned accepted=0;
    const auto t=std::chrono::steady_clock::now();
    const bool complete=line.scale(seq,out,[&](const Tree& trial,JointScore& s) {
        ++out.evaluations;
        s=before;
        s.sequence=seq.evaluate(trial);
        s.update_objective();
        return true;
    },[&]{++accepted;});
    const double wall=std::chrono::duration<double>(std::chrono::steady_clock::now()-t).count();
    const auto m=make_substitution(model,type,p);
    show(m);
    check(complete && out.evaluations>0 && (accepted?out.score.objective>before.objective:out.score.objective==before.objective)
          && out.score.reconciliation==before.reconciliation && canonical_newick(tree,false)==canonical_newick(out.tree,false),
          "Invalid commit");
    check(!supported || (!accepted && out.evaluations==5),"Lost supported class");
    if(type==Datatype::dna && data.masks.size()==10000)
        check(accepted==1 && out.evaluations==1,"Expected saved-tree gain");
    check(p.free_rate_rates.back()==1 && p.free_rate_weights.back()==1 &&
          std::is_sorted(m.rates.begin(),m.rates.end()),"Invalid anchor or order");
    long double sum=0,mean=0;
    for(unsigned k=0;k<4;++k) {
        check(p.free_rate_rates[k]>=0 && p.free_rate_rates[k]<=10000 &&
              std::abs(std::log(p.free_rate_weights[k]))<=16 && m.weights[k]>0,"Infeasible ratio");
        sum+=m.weights[k];
        mean+=m.weights[k]*m.rates[k];
    }
    double error=0;
    for(size_t i=0;i<tree.nodes.size();++i) if(tree.nodes[i].parent) {
        const double b=out.tree.nodes[i].length.value();
        check(b>=0 && b<=10,"Invalid edge");
        for(unsigned k=0;k<3;++k)
            error=std::max(error,std::abs(b*m.rates[k]-tree.nodes[i].length.value()*start.rates[k]));
    }
    const double norm=static_cast<double>(std::max(std::abs(sum-1),std::abs(mean-1)));
    check(norm<1e-14 && error<1e-13,"Normalization or product error");
    seq.set_substitution(m);
    seq.release_workspace();
    const auto fresh=score_tree(out.tree,seq,&dtl,0);
    check(std::abs(fresh.objective-out.score.objective)<1e-7,"Fresh score mismatch");
    std::cout<<" eval="<<out.evaluations<<" accepted="<<accepted<<" wall="<<wall<<" norm="<<norm
             <<" slow="<<error<<" fresh="<<fresh.objective-out.score.objective;
    if(data.masks.size()==2) {
        const auto patterns=compress_patterns(data);
        check(std::abs(reference_sequence_log_likelihood(out.tree,patterns,m)-out.score.sequence)<1e-9,
              "Reference likelihood mismatch");
        // Approach the incumbent along the accepted line in effective rates
        // and raw weight ratios. Independently normalize after interpolation.
        if(!supported) {
            check(accepted==1,"Expected a gain on constant sites");
            const auto child=tree.nodes[tree.root].children.front();
            const double c=out.tree.nodes[child].length.value()/tree.nodes[child].length.value();
            double last=INFINITY;
            for(double h:{1e-3,1e-6,1e-9}) {
                auto q=start;
                q.rates.back()+=h*(c*m.rates.back()-start.rates.back());
                q.weights.back()+=h*(m.weights.back()*start.weights[0]/m.weights[0]-start.weights.back());
                const double total=std::accumulate(q.weights.begin(),q.weights.end(),0.);
                for(auto& x:q.weights) x/=total;
                const double scale=std::inner_product(q.rates.begin(),q.rates.end(),q.weights.begin(),0.);
                for(auto& x:q.rates) x/=scale;
                auto near=tree;
                for(auto& n:near.nodes) if(n.parent) n.length.value()*=scale;
                const double delta=std::abs(reference_sequence_log_likelihood(near,patterns,q)-before.sequence);
                check(delta<last && delta<100*h,"Discontinuous likelihood");
                last=delta;
                std::cout<<" delta="<<delta;
            }
        }
    }
    std::cout<<'\n';
}

void run(std::string dir,std::string state) {
    const bool tiny=dir.empty();
    const auto species=parse_newick(tiny?"(A:1,B:1);":read_text(dir+"/species.nwk"),true);
    QualityResult quality;
    for(const auto& label:species.leaf_labels()) quality.species[label].detection=1;
    const auto mapping=tiny?std::map<std::string,std::string>{{"a","A"},{"b","B"}}:parse_mapping(read_text(dir+"/mapping.tsv"));
    SubstitutionParameters p;
    if(!tiny && state.empty()) {
        const auto data=parse_fasta(read_text(dir+"/alignment.fa"),"aa");
        check(data.masks.size()==10000 && data.sites==768 && quality.species.size()==1000,"Wrong protein fixture");
        UndatedDtl dtl(species,quality,mapping,{2.20077,0,1.564});
        p.free_rate_rates={.13731480773498894,.4126574221144735,1.207917253961966,3.277176902050291};
        p.free_rate_weights={.3182108545679704,.31347442231623485,.18368169164140388,.18463303147439086};
        probe(data,parse_newick(read_text(dir+"/start.nwk"),false),dtl,p);
        return;
    }
    UndatedDtl dtl(species,quality,mapping,{1.8469665432908,0,1.168193297651436});
    if(tiny) {
        p.free_rate_rates={.1,.3,.6,1};
        p.free_rate_weights={1,1,1,1};
        for(auto type:{"dna","aa"})
            probe(parse_fasta(">a\nAAAA\n>b\nAAAA\n",type),parse_newick("(a:.1,b:.1);",false),dtl,p);
        p.free_rate_rates={.00001,.00003,.00006,1};
        p.free_rate_weights.back()=.001;
        probe(parse_fasta(">a\nAAAA\n>b\nCCCC\n","dna"),parse_newick("(a:.0001,b:.0001);",false),dtl,p,true);
        return;
    }
    check(sha256(state)=="edd4b2fe0ad1aadeff56171f62c9f5385e7e1b7fdcbdbdc67972ce78e634f56b","Unexpected state");
    std::istringstream in(state);
    std::string row;
    std::getline(in,row);
    std::getline(in,row);
    const auto tree=parse_newick(row,false);
    for(auto& x:p.frequencies) in>>x;
    p.exchangeabilities={.6966250100239938,2.4981597364781081,.85121753300037262,
                         1.042449983557403,1.7933119971357883,1.0000000000079747};
    std::vector<double> q(16);
    for(auto& x:q) in>>x;
    check(q==make_substitution(parse_model("GTR+R4",Datatype::dna),Datatype::dna,p).q,"Q mismatch");
    for(auto* v:{&p.free_rate_rates,&p.free_rate_weights}) {
        v->resize(4);
        for(auto& x:*v) in>>x;
    }
    const auto data=parse_fasta(read_text(dir+"/alignment.fa"),"dna");
    check(in && data.masks.size()==10000 && data.sites==1536 && quality.species.size()==1000,"Wrong fixture");
    probe(data,tree,dtl,p);
    p.free_rate_rates={.14820763201446555,.4483963152962584,1.308584851521291,3.5509692814022684};
    p.free_rate_weights={.3387205763312944,.28182823445599237,.23367591484876238,.1457752743639509};
    probe(data,tree,dtl,p);
}
}

int main(int argc,char** argv) try {
    std::cout<<std::setprecision(17);
    if(argc==2 && std::string_view(argv[1])=="--self-test") run({},{});
    else if(argc==3 && std::string_view(argv[1])=="--lg") run(argv[2],{});
    else if(argc==3) run(argv[1],aioi::read_text(argv[2]));
    else throw std::runtime_error("Expected --self-test, --lg X1_A_AA_DIRECTORY or X1_B_DNA_DIRECTORY STATE");
    std::cout<<"violations=0\n";
} catch(const std::exception& e) {
    std::cerr<<e.what()<<'\n';
    return 1;
}
