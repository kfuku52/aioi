// Link to the patched core. Define BASELINE for the supplied unmodified core.
#include "clade_joint.hpp"
#include "spr_clade.hpp"
#include <clade_hierarchy.hpp>
#include "aioi/memory.hpp"
#include <charconv>
#include <chrono>
#include <iomanip>
#include <iostream>
#include <random>
#include <sstream>

namespace {
using namespace joint_probe;
using namespace aioi::detail;
using Clock=std::chrono::steady_clock;
#ifdef BASELINE
struct SprRefitDelta {
    size_t records=0,regions=0,hits=0,guarded=0;
    std::vector<double> audit_upper;
};
#endif

size_t number(std::string_view s) {
    size_t n=0;
    auto [end,ec]=std::from_chars(s.data(),s.data()+s.size(),n);
    check(ec==std::errc{} && end==s.data()+s.size(),"Invalid number");
    return n;
}

#ifndef BASELINE
void test() {
    auto balanced=[](auto&& self,unsigned i,unsigned n)->std::string {
        return n==1?"g"+std::to_string(i):"("+self(self,i,n/2)+","+self(self,i+n/2,n/2)+")";
    };
    auto t=parse_newick(balanced(balanced,0,8192)+";",false);
    Alignment a;
    a.datatype=Datatype::dna;
    a.columns=a.sites=48;
    std::mt19937 rng(197);
    for(const auto& name:t.leaf_labels())
        for(unsigned j=0;j<a.sites;++j) a.masks[name].push_back(1u<<(rng()%4));
    auto m=make_substitution(parse_model("GTR+R4",a.datatype),a.datatype);
    const auto p=compress_patterns(a);
    SprCandidates cursor(t);
    const auto legal=cursor.unrestricted_size().value();
    std::vector<SprMove> moves;
    check(SprClade::append(cursor,moves,6007),"Short panel");
    std::vector<double> floor(moves.size(),-1.);
    SprRefitDelta d;
    {
        SprSequenceLikelihood first(t,p,m,0,8);
        check(first.attach_refit(d,false,42,legal) && first.filter(moves,floor) &&
              d.records==moves.size(),"Recording failed");
    }
    auto other=t;
    auto independent=p;
    std::ranges::reverse(other.nodes[other.root].children);
    other.nodes[other.nodes[other.root].children.front()].length=.18;
    check(!SprSequenceLikelihood(other,p,m,0,8).attach_refit(d,true,42,legal) &&
          !SprSequenceLikelihood(t,independent,m,0,8).attach_refit(d,true,42,legal) &&
          !SprSequenceLikelihood(t,p,m,0,8).attach_refit(d,true,41,legal) &&
          !SprSequenceLikelihood(t,p,m,0,8).attach_refit(d,true,42,legal-1),"Provenance");
    auto invalid=m;
    invalid.weights.front()=NAN;
    check(!SprSequenceLikelihood(t,p,invalid,0,8).attach_refit(d,true,42,legal),"Bad weight");
    {
        CpuBudget cpu(60.);
        check(!SprSequenceLikelihood(t,p,m,0,8).attach_refit(d,true,42,legal),"CPU budget");
    }
    const auto rank=SprClade{-2.,0.,std::array{-3.,-4.,-5.}};
    check(rank.floor(-5.)==-INFINITY && rank.floor(NAN)==-INFINITY,"Tie or NaN");
    m.rates[0]+=.000001;
    m.rates[1]-=.000001*m.weights[0]/m.weights[1];
    SprSequenceLikelihood after(t,p,m,0,8),exact(t,p,m,0,8);
    check(after.attach_refit(d,true,42,legal),"No replay");
    const std::array<size_t,1> explore{42+13};
    const std::map<size_t,double> fitted{{17,0.}};
    SprClade::protect(floor,0,42,explore,fitted.begin(),fitted.end());
    floor[30]=NAN;
    floor[40]=-1.e9;
    d.audit_upper.assign(moves.size(),INFINITY);
    const auto replay=after.filter(moves,floor).value();
    const auto all=exact.score_selected(moves).value();
    check(d.hits>0 && replay[13] && replay[17] && replay[30] && replay[40],"Protection");
    for(size_t i=0;i<moves.size();++i)
        check(replay[i]?same(*replay[i],all[i]):all[i]<floor[i] && all[i]<=d.audit_upper[i],"False drop");
    std::cout<<"checked="<<all.size()<<" hits="<<d.hits<<" violations=0\n";
}
#endif

// Controlled coordinate changes on the same immutable round source.
// Hold mean rate one. Change no branch of any inherited candidate.
void change(Substitution& m,DtlParameters& dtl,std::string_view mode) {
    if(mode=="same") return;
    dtl.duplication=1.8469456501221166;
    dtl.loss=1.1681926644849057;
    if(mode=="dtl") return;
    const auto h=m.rates[3],w=m.weights[3];
    if(mode=="small") {
        m.rates[3]=5197.748006;
        m.weights[3]=.0000882301;
    } else if(mode=="large") m.rates[3]=100.;
    else throw std::runtime_error("Unknown change");
    const double f=(1.-m.weights[3])/(1.-w);
    for(unsigned k=0;k<3;++k) {
        m.weights[k]*=f;
        m.rates[k]*=(1.-m.weights[3]*m.rates[3])/((1.-w*h)*f);
    }
}
}

int main(int argc,char** argv) try {
#ifndef BASELINE
    if(argc==2 && std::string_view(argv[1])=="--self-test") {test();return 0;}
#endif
    check(argc==7 || argc==8,"DIR STATE SITES COUNT same|dtl|small|large time|audit [OFFSET]");
    const std::string dir=argv[1],mode=argv[5];
    const bool audit=std::string_view(argv[6])=="audit";
    check(audit || std::string_view(argv[6])=="time","Bad run type");
    const auto sites=number(argv[3]),count=number(argv[4]),offset=argc==8?number(argv[7]):0;
    std::istringstream in(read_text(argv[2]));
    std::string stage,nwk;
    size_t round,used;
    double joint,s,r,eta,prior,mad;
    DtlParameters rates;
    in>>stage>>round>>used>>joint>>s>>r>>rates.duplication>>rates.transfer>>rates.loss>>eta>>prior>>mad>>nwk;
    const auto t=parse_newick(nwk,false),species=parse_newick(read_text(dir+"/species.nwk"),true);
    SubstitutionParameters p;
    for(auto& x:p.frequencies) in>>x;
    // The common scale from high_rate.cpp recovers the saved Q exactly.
    p.exchangeabilities={.6966250100239938,2.4981597364781081,.85121753300037262,
                         1.042449983557403,1.7933119971357883,1.0000000000079747};
    auto m=make_substitution(parse_model("GTR+R4",Datatype::dna),Datatype::dna,p);
    std::vector<double> q(16);
    for(auto* row:{&q,&m.rates,&m.weights}) for(auto& x:*row) in>>x;
    check(in && stage=="root_scan" && round==10 && eta==0 && rates.transfer==0 && q==m.q &&
          m.rates.back()==5197.9006925189688,"Unexpected saved state");
    auto data=parse_fasta(read_text(dir+"/alignment.fa"),"dna");
    const auto legal=SprCandidates(t).unrestricted_size().value(),prefix=NniCandidates(t).size().value();
    check(legal==399526802 && prefix==19996 && count>1024 && count<=legal && offset<=legal-count &&
          sites && sites<=data.sites && data.masks.size()==10000,"Wrong input or window");
    data.columns=data.sites=sites;
    for(auto& [_,row]:data.masks) row.resize(sites);
    QualityResult quality;
    for(const auto& name:species.leaf_labels()) quality.species[name].detection=1.;
    const auto mapping=parse_mapping(read_text(dir+"/mapping.tsv"));
    SequenceLikelihood seq(data,m,true,true,0,nullptr,8);
    const auto& pat=seq.compressed_patterns();
    check(seq.pattern_count()==seq.site_block_patterns(),"Blocked patterns");
    SprRefitDelta d;
    for(bool replay:{false,true}) {
        if(replay) {change(m,rates,mode);seq.set_substitution(m);}
        UndatedDtl dtl(species,quality,mapping,rates);
        const auto initial=score_tree(t,seq,&dtl,0.);
        check(std::isfinite(initial.objective) && (&seq.compressed_patterns()==&pat),"Invalid source");
        SprCandidates cursor(t);
        check(cursor.skip_deferred(offset)==offset,"Short seek");
        const auto cpu=process_cpu_seconds();
        const auto start=Clock::now();
        SprSequenceLikelihood batch(t,pat,m,0,8);
        auto bound=CladeRecBound::make(t,dtl);
        check(bound && SprClade::supported(t,m,legal,&batch),"Ineligible scan");
        const auto setup=Clock::now();
        bool attached=false;
#ifndef BASELINE
        attached=batch.attach_refit(d,replay,prefix,legal);
#endif
        const auto setup_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-setup).count();
        Ranking kept(initial,false),all(initial,false);
        auto ahead=cursor;
        size_t drops=0,checks=0,certs=0;
        double gap=INFINITY;
        const std::array<size_t,1> explore{prefix+offset+1100};
        const std::map<size_t,double> fitted{{offset+1150,0.}};
        std::unique_ptr<SprSequenceLikelihood> exact;
        if(audit) exact=std::make_unique<SprSequenceLikelihood>(t,pat,m,0,8);
        for(size_t j=0;j<count;) {
            std::vector<SprMove> moves;
            check(SprClade::append(ahead,moves,j?std::min<size_t>(320000,count-j):1024),"Short panel");
            std::vector<double> floors(moves.size(),-INFINITY);
            SprClade screen{initial.objective,0.};
            if(j) {
                for(unsigned k=0;k<3;++k) check(kept.heaps[k].size()==limits[k],"Unfilled heap");
                screen.ranks=std::array{kept.heaps[0].front().score.objective,
                    kept.heaps[1].front().score.sequence,kept.heaps[2].front().score.reconciliation};
                check(moves.size()==320000?CladeHierarchy{}.floors(screen,*bound,moves,floors):
                      screen.floors(*bound,moves,floors),"Short walk");
                SprClade::protect(floors,offset+j,prefix,explore,fitted.lower_bound(offset+j),fitted.end());
            }
            if(audit && replay) d.audit_upper.assign(moves.size(),INFINITY);
            const auto values=batch.filter(moves,floors).value();
            const auto raw=audit?exact->score_selected(moves).value():std::vector<double>{};
            for(size_t i=0;i<moves.size();++i) {
                check(cursor.next_deferred() && same(cursor.move(),moves[i]),"Cursor mismatch");
                if(!values[i]) {
                    ++drops;
                    check(std::isfinite(floors[i]),"Protected drop");
                    if(!audit) continue;
                }
                const double mid=audit?raw[i]:values[i].value();
                const auto rec=dtl.evaluate(cursor.view(),0.);
                Entry e{offset+j+i,moves[i],{}};
                auto& score=e.score;
                score.sequence=mid;
                score.reconciliation=rec.log_likelihood;
                score.ascertainment_correction=rec.log_ascertainment_correction;
                score.update_objective();
                check(std::isfinite(score.objective),"Nonfinite candidate");
                if(!values[i]) {
                    check(mid<floors[i] && score.objective<initial.objective-near_band,"False drop");
                    for(unsigned k=0;k<3;++k)
                        check(candidate_component(score,k)<screen.ranks.value()[k]-near_band,"Rank loss");
                    if(replay && std::isfinite(d.audit_upper[i])) {
                        check(mid<=d.audit_upper[i],"Differential ceiling violated");
                        gap=std::min(gap,d.audit_upper[i]-mid);
                        ++certs;
                    }
                    ++checks;
                } else check(same(mid,*values[i]),"Midpoint mismatch");
                if(score.objective>=initial.objective-near_band) {
                    e.flags|=rechecked;
                    score.sequence=seq.evaluate(cursor.view());
                    score.update_objective();
                }
                if(e.ordinal+prefix==explore[0] || fitted.contains(e.ordinal)) e.flags|=exploration;
                auto survivor=e;
                if(audit) all.add(e,mid,rec.log_likelihood);
                if(values[i]) kept.add(survivor,mid,rec.log_likelihood);
            }
            j+=moves.size();
        }
        Digest a,b;
        kept.finish(a);
        auto ns=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count();
        if(audit) {
            all.finish(b);
            check(a.finish()==b.finish() && all.trace.finish()==kept.trace.finish() &&
                  certs==d.hits && checks==drops,"Audit disagreement");
        }
        std::cout<<std::setprecision(17)<<"replay="<<replay<<" initial="<<initial.objective
            <<" ns="<<ns<<" cpu="<<process_cpu_seconds()-cpu<<" setup="<<setup_ns<<" active="<<attached<<" records="<<d.records
            <<" groups="<<d.regions<<" guarded="<<d.guarded<<" hits="<<d.hits<<" drops="<<drops
            <<" checked="<<checks<<" gap="<<(certs?gap:0.)<<" ranks="<<a.finish()<<" trace="<<kept.trace.finish()
            <<" peak="<<process_peak_bytes()<<(audit?" violations=0":"")<<'\n';
    }
} catch(const std::exception& e) {
    std::cerr<<e.what()<<'\n';
    return 1;
}
