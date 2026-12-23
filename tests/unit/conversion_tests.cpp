#include "aioi/detail/conversion.hpp"
#include "aioi/detail/x1_profile.hpp"
#include "aioi/search.hpp"

#include <algorithm>
#include <bit>
#include <cmath>
#include <iostream>
#include <stdexcept>

namespace {
using namespace aioi;
using Mapping=std::map<std::string,std::string>;
void check(bool ok,const char* reason) { if(!ok) throw std::runtime_error(reason); }
void close(double x,double y) { check(std::abs(x-y)<1e-9,"Mismatch with independent enumeration"); }

// Directly re-prune each site with each possible recipient unobserved.
// Explicitly enumerate every ordered pair and every inclusive interval.
void enumerate(const Tree& tree,const Alignment& a,const Substitution& subst,const Mapping& mapping) {
    const auto score=[&](const Alignment& x){
        return reference_sequence_log_likelihood(tree,compress_patterns(x),subst);
    };
    const double background=score(a);
    const auto out=detail::conversion_profile(tree,a,subst,mapping,background,-3,4,.02);
    const auto copy=subst.transition(.02);
    struct Result { double sum=0,best=0,whole=0;std::size_t start=0,end=0; };
    std::map<std::pair<std::string,std::string>,Result> results;
    double total=0,prior=0,whole=0;
    for(const auto& [d,u]:a.masks) for(const auto& [r,v]:a.masks) {
        if(r==d || mapping.at(d)!=mapping.at(r)) continue;
        std::vector<double> ratios(a.sites,1);
        for(std::size_t i=0;i<a.sites;++i) if(std::has_single_bit(u[i]) && std::has_single_bit(v[i])) {
            auto missing=a;
            missing.masks[r][i]=15;
            ratios[i]=std::exp(score(missing)-background)*copy[4*std::countr_zero(u[i])+std::countr_zero(v[i])];
        }
        auto& result=results[{d,r}];
        for(std::size_t i=0;i<a.sites;++i) for(std::size_t j=i;j<a.sites;++j) {
            double weight=std::pow(.75,double(j-i));
            prior+=weight;
            for(auto pos=i;pos<=j;++pos) weight*=ratios[pos];
            total+=weight;
            result.sum+=weight;
            if(!i && j+1==a.sites) {
                result.whole=weight/std::pow(.75,double(j));
                whole+=result.whole;
            }
            if(weight>result.best) {result.best=weight;result.start=i+1;result.end=j+1;}
        }
    }
    check(out.at("ordered_pairs").number()==results.size(),"Cross-species or self pair");
    close(out.at("log_likelihood_ratio").number(),std::log(total/prior));
    close(detail::terminal_log_ratio(tree,a,subst,mapping,background,4,.02),std::log(total/prior));
    close(out.at("log_whole_over_no_c").number(),std::log(whole/results.size()));
    close(out.at("log_tract_over_whole").number(),std::log(total/prior)-std::log(whole/results.size()));
    close(out.at("log_joint_one_c").number(),background-3+std::log(total/prior));
    const auto& c=out.at("candidate");
    const auto& donor=c.at("donor").string();
    const auto& recipient=c.at("recipient").string();
    const auto& hit=results.at({donor,recipient});
    for(const auto& [key,v]:results) check(v.sum<=hit.sum+1e-10,"Wrong ordered pair");
    close(c.at("log_tract_over_whole_pair").number(),std::log(hit.sum*results.size()/prior/hit.whole));
    for(const std::string part:{"left_","","right_"}) {
        std::size_t sites=0,matches=0;
        for(std::size_t i=1;i<=a.sites;++i) {
            if((i<hit.start ? "left_" : i>hit.end ? "right_" : "")!=part) continue;
            auto u=a.masks.at(donor)[i-1],v=a.masks.at(recipient)[i-1];
            if(std::has_single_bit(u) && std::has_single_bit(v)) { ++sites;matches+=u==v; }
        }
        close(c.at(part+"callable_sites").number(),sites);
        close(c.at(part+"matches").number(),matches);
    }
    close(c.at("pair_weight").number(),hit.sum/total);
    close(c.at("reverse_pair_weight").number(),results.at({recipient,donor}).sum/total);
    close(c.at("interval_weight_given_pair").number(),hit.best/hit.sum);
    check(c.at("start").number()==hit.start && c.at("end").number()==hit.end,"Off-by-one tract");
}
// Duplicated at AB, one copy lost from B. Its singleton survivor
// still has an ancestral opportunity with the retained AB copy.
void survivor(const Substitution& model) {
    const auto sp=parse_newick("((A,B),C);",true);
    const Mapping mapping{{"a","A"},{"b","A"},{"c","B"},{"d","C"}};
    const auto g=parse_newick("((a:.30,(b:.01,c:.01):.20):.10,d:.10);",false);
    const auto a=parse_fasta(">a\nGACT--AR\n>b\nGAATCTAC\n>c\nGACGCTNC\n>d\nTATCAAAT\n","dna");
    QualityResult q;
    for(const auto* name:{"A","B","C"}) q.species[name].detection=1;
    const DtlParameters rates{.1,0,.2};
    const double eta=0;
    const std::string origin="uniform";
    const detail::ConversionAncestry extra{q,rates,eta,origin,true};
    const auto bg=reference_sequence_log_likelihood(g,compress_patterns(a),model);
    const auto z=detail::ancestral_conversion_profile(g,sp,a,model,mapping,bg,4,.01,&extra);
    close(z.at("added_pairs").number(),2);
    close(z.at("ordered_pairs").number(),2);
    double total=0,prior=0;
    for(const auto* nw:{"((a:.15,(b:.01,c:.01):.11):.25,d:.10);",
                       "((a:.16,(b:.01,c:.01):.10):.20,d:.10);"}) {
        const auto graft=parse_newick(nw,false);
        for(std::size_t i=0;i<a.sites;++i) for(std::size_t j=i;j<a.sites;++j) {
            double value=0;
            for(std::size_t k=0;k<a.sites;++k) {
                auto site=a;
                for(auto& [name,bases]:site.masks) bases={bases[k]};
                site.columns=site.sites=1;
                value+=reference_sequence_log_likelihood(k>=i && k<=j ? graft : g,compress_patterns(site),model);
            }
            const auto weight=std::pow(.75,double(j-i));
            total+=weight*std::exp(value-bg);
            prior+=weight;
        }
    }
    close(z.at("log_likelihood_ratio").number(),std::log(total/prior));
    const auto m=detail::recurrent_conversion_profile(g,sp,a,model,mapping,bg,4,.01,&extra);
    close(m.at("ancestral_pairs").number(),2);
    close(m.at("terminal_pairs").number(),2);
    const auto young=parse_newick("(((a:.1,b:.1):.2,c:.3):.1,d:.1);",false);
    const auto none=detail::ancestral_conversion_profile(young,sp,a,model,mapping,0,4,.01,&extra);
    check(none.at("status").string()=="no_ancestral_pair","Recent duplication leaked into ancestor");
}
// Re-prune two explicitly grafted whole trees, including paths on both
// sides of the LCA and evidence outside it. Compare all possible tracts.
void ancestral(const Substitution& model) {
    const auto sp=parse_newick("((((A,B),E),F),G);",true);
    const Mapping mapping{{"a","A"},{"b","B"},{"c","A"},{"d","B"},{"e","E"},{"f","F"},{"g","G"}};
    const auto g=parse_newick("((((a:.01,b:.01):.2,e:.05):.3,((c:.01,d:.01):.4,f:.04):.21):.05,g:.08);",false);
    const auto left=parse_newick("(((((a:.01,b:.01):.1,(c:.01,d:.01):.21):.1,e:.05):.3,f:.25):.05,g:.08);",false);
    const auto right=parse_newick("((e:.35,(((a:.01,b:.01):.11,(c:.01,d:.01):.2):.2,f:.04):.21):.05,g:.08);",false);
    const auto a=parse_fasta(">a\nAACCGAAG\n>b\nAACCGAAG\n>c\nTACCGAAC\n>d\nTANCGAAC\n>e\nAATTGTGG\n>f\nTTTTGTGC\n>g\nT--RAGGG\n","dna");
    const auto score=reference_sequence_log_likelihood(g,compress_patterns(a),model);
    const auto profile=detail::ancestral_conversion_profile(g,sp,a,model,mapping,score,4,.01);
    close(profile.at("ordered_pairs").number(),2);
    double total=0,whole=0,prior=0;
    std::vector<std::vector<double>> emissions;
    for(const auto& tree:{left,right}) {
        std::vector<double> ratios;
        for(std::size_t i=0;i<a.sites;++i) {
            auto site=a;
            site.columns=site.sites=1;
            for(auto& [k,v]:site.masks) v={v.at(i)};
            const auto patterns=compress_patterns(site);
            ratios.push_back(std::exp(reference_sequence_log_likelihood(tree,patterns,model)-
                                      reference_sequence_log_likelihood(g,patterns,model)));
        }
        emissions.push_back(ratios);
        for(std::size_t i=0;i<a.sites;++i) {
            double ratio=1;
            for(std::size_t j=i;j<a.sites;++j) {
                ratio*=ratios[j];
                const auto weight=std::pow(.75,double(j-i));
                total+=weight*ratio;
                prior+=weight;
                if(!i && j+1==a.sites) whole+=ratio;
            }
        }
    }
    close(profile.at("log_likelihood_ratio").number(),std::log(total/prior));
    close(profile.at("log_whole_over_no_c").number(),std::log(whole/2));

    // Explicitly sum every path on the two grafts and four terminal
    // copies. Each background site can stay ordinary or start any copy.
    const auto kernel=model.transition(.01);
    for(const auto& [d,u]:a.masks) for(const auto& [r,v]:a.masks) {
        if(d==r || mapping.at(d)!=mapping.at(r)) continue;
        auto& ratios=emissions.emplace_back(a.sites,1.);
        for(std::size_t i=0;i<a.sites;++i) if(std::has_single_bit(u[i]) && std::has_single_bit(v[i])) {
            auto missing=a;
            missing.masks[r][i]=15;
            const auto z=reference_sequence_log_likelihood(g,compress_patterns(missing),model);
            ratios[i]=std::exp(z-score)*kernel[4*std::countr_zero(u[i])+std::countr_zero(v[i])];
        }
    }
    const double start=1-std::pow(.5,1./a.sites);
    double mass=0,marked=0;
    const auto bg=emissions.size();
    const auto visit=[&](auto&& self,std::size_t i,std::size_t last,double p,unsigned count)->void {
        if(i==a.sites) {mass+=p;marked+=count*p;return;}
        if(last==bg) {
            self(self,i+1,bg,p*(1-start),count);
            for(std::size_t j=0;j<bg;++j)
                self(self,i+1,j,p*start*(j<2?.25:.125)*emissions[j][i],count+1);
        } else {
            self(self,i+1,bg,p*.25,count);
            self(self,i+1,last,p*.75*emissions[last][i],count);
        }
    };
    visit(visit,0,bg,1.,0);
    const auto multi=detail::recurrent_conversion_profile(g,sp,a,model,mapping,score,4,.01);
    close(multi.at("log_likelihood_ratio").number(),std::log(mass));
    close(multi.at("mean_tracts").number(),marked/mass);
    close(multi.at("probability_no_c").number(),.5/mass);
}
}

int main() try {
    const auto g=parse_newick("((a:.04,b:.15):.2,(c:.01,d:.02):.2);",false);
    const auto a=parse_fasta(">a\nAAG-GCTG\n>b\nCCNGRACA\n>c\nAAGAGCGT\n>d\nTTCCTATT\n","dna");
    const Mapping mapping{{"a","A"},{"b","A"},{"c","A"},{"d","B"}};
    for(auto model:{"JC","GTR+G4+I","GTR+R4"}) {
        auto m=parse_model(model,Datatype::dna);
        SubstitutionParameters pars;
        if(m.base=="GTR") {
            pars.frequencies={.1,.2,.3,.4};
            pars.exchangeabilities={1,1,2,3,4,1};
        }
        if(m.asrv=="free-rate") initialize_free_rate(m,pars);
        ancestral(make_substitution(m,Datatype::dna,pars));
        survivor(make_substitution(m,Datatype::dna,pars));
        enumerate(g,a,make_substitution(m,Datatype::dna,pars),mapping);
    }
    const auto jc=make_substitution(parse_model("JC",Datatype::dna),Datatype::dna);
    const auto missing=parse_fasta(">a\nN-A\n>b\n-CA\n>c\nT--\n>d\nTTT\n","dna");
    const Mapping disjoint{{"a","A"},{"b","B"},{"c","A"},{"d","C"}};
    const auto zero=detail::conversion_profile(g,missing,jc,disjoint,
        reference_sequence_log_likelihood(g,compress_patterns(missing),jc),0,100,.01);
    close(zero.at("log_likelihood_ratio").number(),0);
    check(zero.at("candidate").null(),"No overlap produced a candidate");
    const auto species=parse_newick("((A,B),(C,D));",true);
    const auto flat=detail::recurrent_conversion_profile(g,species,missing,jc,disjoint,
        reference_sequence_log_likelihood(g,compress_patterns(missing),jc),100,.01);
    close(flat.at("log_likelihood_ratio").number(),0);
    close(flat.at("probability_no_c").number(),.5);
    check(flat.at("map_tracts").array().empty(),"Uninformative sites produced tracts");
    const Mapping separate{{"a","A"},{"b","B"},{"c","D"},{"d","C"}};
    check(detail::recurrent_conversion_profile(g,species,a,jc,separate,0,100,.01).at("status").string()
          =="no_eligible_pair","Ineligible recurrent profile");
    check(detail::conversion_profile(g,a,jc,separate,0,0,100,.01).at("status").string()=="no_same_species_pair",
          "No eligible pair must be explicit");

    // One full group of eight donors and a partial group. The self
    // boundary and ambiguous masks must not change the pair average.
    {
        const auto multi=parse_newick("(((a,b),(c,d)),(((e,f),(g,h)),(i,j)));",false);
        const auto many=parse_fasta(">a\nAAAA\n>b\nGGGG\n>c\nCCNC\n>d\nTTTT\n>e\nA--G\n"
                                    ">f\nGCGA\n>g\nTACA\n>h\nRYCK\n>i\nCGGA\n>j\nGTAC\n","dna");
        Mapping group;
        for(const auto& name:multi.leaf_labels()) group[name]="A";
        enumerate(multi,many,jc,group);
    }
    // The linear-domain forward sum must fall back to log space when
    // copying many identical bases generates an extremely strong signal.
    {
        const auto same=std::string(3000,'A');
        const auto strong=parse_fasta(">a\n"+same+"\n>b\n"+same+"\n>c\n"+same+"\n>d\n"+same+"\n","dna");
        const auto deep=parse_newick("((a:2,b:2):1,(c:2,d:2):1);",false);
        const auto bg=reference_sequence_log_likelihood(deep,compress_patterns(strong),jc);
        const auto log=detail::conversion_profile(deep,strong,jc,mapping,bg,0,100,.01);
        check(log.at("log_likelihood_ratio").number()>1000,"Overflow case is too weak");
        close(detail::terminal_log_ratio(deep,strong,jc,mapping,bg,100,.01),log.at("log_likelihood_ratio").number());
    }
    const auto sp=parse_newick("(A,B);",true);
    QualityResult q;
    for(const auto& key:sp.leaf_labels()) q.species[key].detection=1;
    UndatedDtl dtl(sp,q,mapping,{.1,.02,.1});
    // Compare all edge sums to a separate full reconciliation per root.
    // A three-tip family permits exactly one block at most, so subtraction
    // of its no-rotation term also checks the marked inside recurrence.
    const auto trio=parse_newick("((a,b),d);",false);
    for(const auto& tree:{trio,g}) {
        const auto mix=detail::x1_root_mixture(dtl,tree);
        double mass=0,no_x=0;
        RootCandidates roots(tree);
        std::size_t count=0;
        while(roots.next()) {
            ++count;
            const auto z=std::exp(dtl.evaluate(roots.tree(),0).log_likelihood);
            for(int k=0;k<=10;++k) {
                const double eta=k/10.,prior=k==0?.5:.05;
                mass+=prior*std::exp(dtl.evaluate(roots.tree(),eta).log_likelihood);
                no_x+=prior*(1-eta)*z;
            }
        }
        close(mix.at("roots").number(),double(count));
        close(mix.at("log_marginal_reconciliation").number(),std::log(mass));
        if(count==3) close(mix.at("mean_X").number(),1-no_x/mass);
    }
    const auto patterns=compress_patterns(a);
    const auto seq=reference_sequence_log_likelihood(g,patterns,jc);
    const detail::X1Point p{.3,.1,.8};
    const auto rec=[&](const Tree& t,bool split) {
        return split ? dtl.evaluate_x1_scopes(t,p.within,p.mixed).log_likelihood :
                       dtl.evaluate(t,p.shared).log_likelihood;
    };
    const Json profile=Json::Object{{"log_shared",rec(g,false)},{"log_split",rec(g,true)}};
    const auto report=detail::x1_scope_nni(dtl,g,a,jc,seq,p,profile);
    check(report.at("neighbors").number()==4,"Incomplete rooted NNI scan");
    for(bool split:{false,true}) {
        double best=seq+rec(g,split);
        for(const auto& t:nni_neighbors(g))
            best=std::max(best,reference_sequence_log_likelihood(t,patterns,jc)+rec(t,split));
        const auto& result=report.at(split?"split":"shared");
        close(result.at("log_joint").number(),best);
        const auto selected=parse_newick(result.at("newick").string(),false);
        close(reference_sequence_log_likelihood(selected,patterns,jc)+rec(selected,split),best);
    }
    std::cout<<"Checked summed conversion likelihoods, localization and matched X1 candidates\n";
} catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}
