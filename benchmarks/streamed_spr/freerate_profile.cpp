// Development-only X1 B sensitivity analysis. Link to unmodified aioi_core.
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/detail/spr_likelihood.hpp"
#include "aioi/memory.hpp"
#include "aioi/search.hpp"
#include "aioi/sha256.hpp"
#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <numeric>
#include <sstream>
#include <stdexcept>

namespace {
using namespace aioi;
using Row = std::array<double,4>;

void check(bool ok,const char* why) {
    if(!ok) throw std::runtime_error(why);
}

void validate(const Substitution& m) {
    check(m.states==4 && m.rates.size()==4 && m.weights.size()==4 &&
          std::is_sorted(m.rates.begin(),m.rates.end()) && m.rates.front()>0 &&
          std::ranges::all_of(m.weights,[](double w){return w>0;}) &&
          std::abs(std::accumulate(m.weights.begin(),m.weights.end(),0.)-1)<1e-12 &&
          std::abs(std::inner_product(m.rates.begin(),m.rates.end(),m.weights.begin(),0.)-1)<1e-12,
          "Invalid R4 mixture");
}

double change(Substitution& m,Tree& tree,double h,bool compensate) {
    const double w=m.weights[3];
    check(h>0 && w*h<1,"Invalid target");
    const double c=(1-w*m.rates[3])/(1-w*h);
    for(size_t k=0;k<3;++k) m.rates[k]/=c;
    m.rates[3]=h;
    validate(m);
    if(compensate) for(auto& node:tree.nodes) if(node.parent) node.length.value()*=c;
    return c;
}

// Keep log posterior masses even when every binary64 probability rounds to zero.
double add(double a,double b) {
    if(a<b) std::swap(a,b);
    return a==-INFINITY ? a : a+std::log1p(std::exp(b-a));
}

struct Support {
    double score=0;
    Row log_count{-INFINITY,-INFINITY,-INFINITY,-INFINITY};
    Row winners{};
    std::vector<Row> log_p;
};

Support support(const EdgeLikelihood& e,double length) {
    const auto& m=e.substitution;
    std::array<std::vector<double>,4> matrix;
    for(size_t k=0;k<4;++k) matrix[k]=m.transition(length*m.rates[k]);
    Support out;
    for(size_t i=0;i<e.pattern_weights.size();++i) {
        Row p;
        double z=-INFINITY;
        for(size_t k=0;k<4;++k) {
            const auto slot=4*i+k;
            double value=0;
            for(size_t a=0;a<4;++a) for(size_t b=0;b<4;++b)
                value+=e.outside[4*slot+a]*matrix[k][4*a+b]*e.inside[4*slot+b];
            p[k]=std::log(m.weights[k])+e.log_scales[slot]+std::log(value);
            check(std::isfinite(p[k]),"Lost category likelihood");
            z=add(z,p[k]);
        }
        const auto n=e.pattern_weights[i];
        out.score+=n*z;
        out.winners[static_cast<size_t>(std::max_element(p.begin(),p.end())-p.begin())]+=n;
        for(size_t k=0;k<4;++k) {
            p[k]-=z;
            out.log_count[k]=add(out.log_count[k],std::log(n)+p[k]);
        }
        out.log_p.push_back(p);
    }
    check(std::abs(out.score-e.evaluate(length))<1e-6,"Edge score mismatch");
    return out;
}

// Independent full pruning of one column, both mixed and conditional on class.
Row reference(const Tree& tree,const Patterns& patterns,size_t i,const Substitution& m) {
    const Patterns one{patterns.taxa,{patterns.masks.at(i)},{1}};
    const auto z=reference_sequence_log_likelihood(tree,one,m);
    Row p;
    for(size_t k=0;k<4;++k) {
        auto only=m;
        only.rates={m.rates[k]};
        only.weights={1};
        p[k]=std::log(m.weights[k])+reference_sequence_log_likelihood(tree,one,only)-z;
    }
    return p;
}

void self_test() {
    const auto data=parse_fasta(">a\nAAACGT\n>b\nAAATGT\n>c\nTTTGNN\n>d\nCCCTTA\n","dna");
    const auto start=parse_newick("((a:0.1,b:0.2):0.04,(c:0.3,d:0.02):0.1);",false);
    SubstitutionParameters p;
    p.free_rate_rates={.2,.4,1.,5000.};
    p.free_rate_weights={.4,.3,.2999,.0001};
    const auto base=make_substitution(parse_model("GTR+R4",Datatype::dna),Datatype::dna,p);
    for(bool compensate:{false,true}) {
        auto tree=start;
        auto m=base;
        change(m,tree,100,compensate);
        check(m.weights==base.weights && m.rates.back()==100,"Intervention mismatch");
        const auto edge=tree.nodes[tree.root].children[0];
        const auto b=*tree.nodes[edge].length;
        for(size_t k=0;k<3;++k)
            check((std::abs(b*m.rates[k]-*start.nodes[edge].length*base.rates[k])<1e-14)==compensate,
                  "Wrong slow distance");
        SequenceLikelihood seq(data,m,true,true);
        const auto& patterns=seq.compressed_patterns();
        const auto s=support(seq.edge_likelihood(tree,edge),b);
        check(patterns.weights.front()==3 && std::abs(s.score-seq.evaluate(tree))<1e-10,
              "Compressed likelihood mismatch");
        Row counts{};
        for(size_t i=0;i<patterns.weights.size();++i) {
            const auto expected=reference(tree,patterns,i,m);
            for(size_t k=0;k<4;++k) {
                check(std::abs(s.log_p[i][k]-expected[k])<1e-10,"Posterior mismatch");
                counts[k]+=patterns.weights[i]*std::exp(expected[k]);
            }
        }
        for(size_t k=0;k<4;++k)
            check(std::abs(std::exp(s.log_count[k])-counts[k])<1e-10,"Occupancy mismatch");
    }
    check(std::abs(add(-2000,-2000)+2000-std::log(2.))<1e-12,"Log tail mismatch");
    std::cout<<"violations=0\n";
}

// Orient splits away from a common leaf. Suppress the duplicate root split.
using Splits = std::set<std::vector<std::string>>;
Splits splits(const Tree& tree) {
    const auto labels=tree.leaf_labels();
    std::vector<std::vector<std::string>> below(tree.nodes.size());
    Splits result;
    for(auto id:postorder(tree)) {
        auto& part=below[id];
        const auto& node=tree.nodes[id];
        if(node.leaf()) part.push_back(node.label);
        for(auto child:node.children) part.insert(part.end(),below[child].begin(),below[child].end());
        if(part.size()<2 || part.size()+1>=labels.size()) continue;
        std::ranges::sort(part);
        if(part.front()!=labels.front()) result.insert(part);
        else {
            std::vector<std::string> other;
            std::ranges::set_difference(labels,part,std::back_inserter(other));
            result.insert(std::move(other));
        }
    }
    check(result.size()+3==labels.size(),"Wrong split count");
    return result;
}

size_t rf(const Splits& a,const Splits& b) {
    size_t d=a.size()+b.size();
    for(const auto& split:a) if(b.contains(split)) d-=2;
    return d;
}

struct Panel {
    std::vector<NniMove> moves;
    std::vector<double> rec,baseline;
    Splits saved,truth;

    Panel(const Tree& tree,const Tree& target,UndatedDtl& dtl):saved(splits(tree)),truth(splits(target)) {
        NniCandidates cursor(tree);
        while(cursor.next()) {
            moves.push_back(cursor.move());
            const double r=dtl.evaluate(cursor.view(),0.).log_likelihood;
            check(std::isfinite(r),"Invalid NNI reconciliation");
            rec.push_back(r);
        }
        check(moves.size()==19996,"Incomplete NNI panel");
        std::cout<<" nni="<<moves.size()<<" saved_rf="<<rf(saved,truth)<<'\n';
    }

    void rank(const Tree& tree,const Substitution& model,SequenceLikelihood& seq,
              UndatedDtl& dtl,const JointScore& start) {
        const auto scores=detail::nni_sequence_likelihoods(tree,seq.compressed_patterns(),model,8).value();
        std::vector<double> ds,dj;
        for(size_t i=0;i<moves.size();++i) {
            const auto m=moves[i];
            ds.push_back(scores.at(m.child)[m.which]-start.sequence);
            dj.push_back(ds.back()+(rec[i]-start.reconciliation));
            check(std::isfinite(dj.back()),"Invalid NNI score");
        }
        if(baseline.empty()) baseline=dj;
        size_t flips=0;
        double drift=0;
        for(size_t i=0;i<dj.size();++i) {
            drift=std::max(drift,std::abs(dj[i]-baseline[i]));
            flips+=(dj[i]>1e-5 && baseline[i]<-1e-5) || (dj[i]<-1e-5 && baseline[i]>1e-5);
        }
        std::vector<size_t> order(dj.size());
        std::iota(order.begin(),order.end(),0);
        std::stable_sort(order.begin(),order.end(),[&](size_t a,size_t b){return dj[a]>dj[b];});
        const auto best=order.front();
        const auto s_best=static_cast<size_t>(std::max_element(ds.begin(),ds.end())-ds.begin());
        auto winner=tree;
        apply_nni(winner,moves[best]);
        const auto full=score_tree(winner,seq,&dtl,0.);
        check(std::isfinite(full.objective),"Nonfinite winner");
        const auto err=std::max(std::abs(full.sequence-start.sequence-ds[best]),
                                std::abs(full.reconciliation-rec[best]));
        check(err<1e-5,"NNI winner recheck failed");
        const auto bip=splits(winner);
        std::cout<<" max_drift="<<drift<<" flips="<<flips<<" better="
                 <<std::count_if(dj.begin(),dj.end(),[](double x){return x>1e-5;})
                 <<" seq_best="<<s_best<<" max_ds="<<ds[s_best]<<" ds="<<ds[best]
                 <<" dr="<<rec[best]-start.reconciliation<<" dj="<<dj[best]
                 <<" recheck="<<err<<" rf_saved="<<rf(bip,saved)<<" rf_truth="<<rf(bip,truth)<<" top";
        for(size_t i=0;i<10;++i) std::cout<<' '<<order[i];
    }
};

void report(const Support& s,const Tree& tree,const Patterns& patterns,const Substitution& m) {
    std::vector<std::pair<double,size_t>> tail;
    for(size_t i=0;i<s.log_p.size();++i) tail.emplace_back(s.log_p[i][3],i+1);
    std::ranges::sort(tail,std::greater{});
    std::cout<<" expected_slow";
    double total=0;
    for(size_t k=0;k<4;++k) {
        const double mass=std::exp(s.log_count[k]);
        total+=mass;
        if(k<3) std::cout<<' '<<mass;
    }
    check(std::abs(total-1536)<1e-7,"Missing site mass");
    std::cout<<" modal";
    for(double x:s.winners) std::cout<<' '<<x;
    std::cout<<" log10_E4="<<s.log_count[3]/std::log(10.)<<" top_sites_log10";
    for(size_t i=0;i<3;++i) std::cout<<' '<<tail[i].second<<' '<<tail[i].first/std::log(10.);
    const auto site=tail.front().second-1;
    const auto expected=reference(tree,patterns,site,m);
    for(size_t k=0;k<4;++k)
        check(std::abs(s.log_p[site][k]-expected[k])<1e-7,"Extreme site posterior mismatch");
    std::cout<<" log_p4_error="<<s.log_p[site][3]-expected[3];
}

// Change only mixing probabilities in the site likelihood. Rescale all
// distances reciprocally so that the reported rates still average one.
void weight_slice(const Tree& source,const Substitution& base,SequenceLikelihood& seq,double saved) {
    const double w=base.weights[3];
    for(double factor:{.5,2.}) {
        auto tree=source;
        auto m=base;
        const double scale=(1-factor*w)/(1-w);
        for(size_t k=0;k<3;++k) m.weights[k]*=scale;
        m.weights[3]*=factor;
        const double c=std::inner_product(m.rates.begin(),m.rates.end(),m.weights.begin(),0.);
        for(double& rate:m.rates) rate/=c;
        for(auto& node:tree.nodes) if(node.parent) node.length.value()*=c;
        validate(m);
        seq.set_substitution(m);
        const auto delta=seq.evaluate(tree)-saved;
        check(std::isfinite(delta),"Invalid weight slice");
        std::cout<<"w_factor="<<factor<<" c="<<c<<" h="<<m.rates[3]<<" delta="<<delta
                 <<" empty_limit="<<1536*std::log(scale)<<'\n';
    }
}

void profile(const std::string& dir,const std::string& state) {
    check(sha256(state)=="edd4b2fe0ad1aadeff56171f62c9f5385e7e1b7fdcbdbdc67972ce78e634f56b",
          "Expected previous.state from X1 B");
    std::istringstream in(state);
    std::string stage,nwk;
    size_t round,used;
    double joint,s,r,eta,prior,mad;
    DtlParameters rates;
    in>>stage>>round>>used>>joint>>s>>r>>rates.duplication>>rates.transfer>>rates.loss>>eta>>prior>>mad>>nwk;
    const auto source=parse_newick(nwk,false);
    SubstitutionParameters p;
    for(auto& x:p.frequencies) in>>x;
    // Same scale as high_rate.cpp. The saved Q must match entry by entry.
    p.exchangeabilities={.6966250100239938,2.4981597364781081,.85121753300037262,
                         1.042449983557403,1.7933119971357883,1.0000000000079747};
    auto base=make_substitution(parse_model("GTR+R4",Datatype::dna),Datatype::dna,p);
    std::vector<double> q(16);
    for(auto row:{&q,&base.rates,&base.weights}) for(auto& x:*row) in>>x;
    check(in && stage=="root_scan" && round==10 && used==7695449 && eta==0 && rates.transfer==0 &&
          rates.loss>0 && q==base.q && base.rates.back()==5197.9006925189688 &&
          SprCandidates(source).unrestricted_size()==399526802,"Unexpected fitted state");
    validate(base);
    const auto data=parse_fasta(read_text(dir+"/alignment.fa"),"dna");
    const auto species=parse_newick(read_text(dir+"/species.nwk"),true);
    const auto truth=parse_newick(read_text(dir+"/truth.nwk"),false);
    const auto mapping=parse_mapping(read_text(dir+"/mapping.tsv"));
    QualityResult quality;
    for(const auto& name:species.leaf_labels()) quality.species[name].detection=1.;
    check(data.sites==1536 && data.masks.size()==10000 && quality.species.size()==1000 &&
          truth.leaf_labels()==source.leaf_labels(),"Unexpected fixture");
    UndatedDtl dtl(species,quality,mapping,rates);
    SequenceLikelihood seq(data,base,true,true,0,nullptr,8);
    seq.set_model_fit_workers(8);
    check(seq.pattern_count()==data.sites && seq.site_block_patterns()==data.sites,"Expected unique sites");
    const auto saved=score_tree(source,seq,&dtl,0.);
    check(std::abs(saved.sequence-s)<1e-6 && std::abs(saved.reconciliation-r)<1e-8 &&
          std::abs(saved.objective-joint)<1e-6,"Saved likelihood mismatch");
    std::cout<<"backend="<<seq.backend()<<" s="<<saved.sequence<<" r="<<saved.reconciliation
             <<" joint="<<saved.objective;
    Panel panel(source,truth,dtl);
    for(double h:{base.rates[3],1000.,100.,10.,3.}) for(bool adjust:{false,true}) {
        if(adjust && h==base.rates[3]) continue;
        const auto wall=detail::monotonic_seconds(),cpu=detail::process_cpu_seconds();
        auto tree=source;
        auto m=base;
        const double c=change(m,tree,h,adjust);
        std::vector<double> lengths;
        double slow_error=0;
        for(size_t i=0;i<tree.nodes.size();++i) if(tree.nodes[i].parent) {
            const auto b=tree.nodes[i].length.value();
            check(b>0,"Nonpositive edge");
            lengths.push_back(h*b);
            for(size_t k=0;k<3;++k)
                slow_error=std::max(slow_error,std::abs(b*m.rates[k]-source.nodes[i].length.value()*base.rates[k]));
        }
        check(!adjust || slow_error<1e-14,"Failed compensation");
        std::ranges::sort(lengths);
        seq.set_substitution(m);
        const auto start=score_tree(tree,seq,&dtl,0.);
        const auto id=tree.nodes[tree.root].children[0];
        const auto sites=support(seq.edge_likelihood(tree,id),tree.nodes[id].length.value());
        check(std::abs(sites.score-start.sequence)<1e-6 &&
              std::abs(start.reconciliation-saved.reconciliation)<1e-8,"Profile score mismatch");
        const size_t mid=lengths.size()/2;
        std::cout<<"h="<<h<<" adjust="<<adjust<<" c="<<c<<" s="<<start.sequence
                 <<" delta="<<start.sequence-saved.sequence<<" edge_error="<<sites.score-start.sequence
                 <<" slow_error="<<slow_error<<" distances "<<lengths.front()<<' '
                 <<std::midpoint(lengths[mid-1],lengths[mid])<<' '<<lengths.back();
        report(sites,tree,seq.compressed_patterns(),m);
        panel.rank(tree,m,seq,dtl,start);
        std::cout<<" wall="<<detail::monotonic_seconds()-wall<<" cpu="<<detail::process_cpu_seconds()-cpu
                 <<" peak="<<process_peak_bytes()<<std::endl;
    }
    weight_slice(source,base,seq,saved.sequence);
    const auto initial=parse_newick(read_text(dir+"/start.nwk"),false);
    const auto defaults=make_substitution(parse_model("GTR+R4",Datatype::dna),Datatype::dna);
    seq.set_substitution(defaults);
    const auto id=initial.nodes[initial.root].children[0];
    const auto prefit=support(seq.edge_likelihood(initial,id),initial.nodes[id].length.value());
    check(std::abs(prefit.score-seq.evaluate(initial))<1e-6,"Initial score mismatch");
    std::cout<<"prefit s="<<prefit.score;
    report(prefit,initial,seq.compressed_patterns(),defaults);
    std::cout<<'\n';
    std::cout<<"violations=0\n";
}
}

int main(int argc,char** argv) try {
    std::cout<<std::setprecision(17);
    if(argc==2 && std::string_view(argv[1])=="--self-test") self_test();
    else if(argc==3) profile(argv[1],aioi::read_text(argv[2]));
    else throw std::runtime_error("Expected --self-test or DIR STATE");
    return 0;
} catch(const std::exception& e) {
    std::cerr<<e.what()<<'\n';
    return 1;
}
