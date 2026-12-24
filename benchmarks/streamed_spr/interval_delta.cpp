// Compile with PRODUCTION, INTERVAL_ONLY or neither against the matching tree.
#include "spr_clade.hpp"
#include <clade_hierarchy.hpp>
#include "aioi/detail/candidate_selection.hpp"
#include "aioi/sha256.hpp"
#include "aioi/memory.hpp"
#include "aioi/timing.hpp"
#include <bit>
#include <charconv>
#include <chrono>
#include <iomanip>
#include <iostream>
#include <random>
#include <sstream>

namespace {
using namespace aioi;
using namespace aioi::detail;
using std::size_t;
using Clock=std::chrono::steady_clock;
constexpr double band=1.e-6;
void check(bool ok,const char* why) {if(!ok) throw std::runtime_error(why);}
bool same(double a,double b) {return std::bit_cast<uint64_t>(a)==std::bit_cast<uint64_t>(b);}
size_t number(std::string_view s) {
    size_t n=0;
    auto [end,ec]=std::from_chars(s.data(),s.data()+s.size(),n);
    check(ec==std::errc{} && end==s.end(),"Bad number");
    return n;
}
struct Entry {size_t ordinal; SprMove move; JointScore score;};
struct Digest {
    std::string data;
    void word(uint64_t x) {
        for(unsigned i=0;i<8;++i) data.push_back(static_cast<char>(x>>(8*i)));
        if(data.size()==65536) data=sha256(data);
    }
    void real(double x) {word(std::bit_cast<uint64_t>(x));}
    void add(const Entry& e) {
        word(e.ordinal);word(e.move.pruned);word(e.move.target);
        real(e.score.sequence);real(e.score.reconciliation);real(e.score.ascertainment_correction);real(e.score.objective);
    }
    std::string finish() const {return sha256(data);}
};
struct Ranking {
    std::array<std::vector<Entry>,3> heaps;
    Digest trace;
    void add(const Entry& e,double mid,bool obligatory,bool recheck) {
        bool near=false;
        for(unsigned k=0;k<3;++k) {
            near|=near_candidate_prefix(heaps[k],e.score,k,k?4:8,band);
            keep_candidate_score_prefix(heaps[k],e,k,k?4:8);
        }
        if(near || obligatory || recheck) {trace.add(e);trace.real(mid);trace.word(obligatory);trace.word(recheck);}
    }
    std::string finish() {
        for(unsigned k=0;k<3;++k) {
            std::sort(heaps[k].begin(),heaps[k].end(),[k](const Entry& a,const Entry& b) {
                return candidate_score_precedes(a.score,a.ordinal,b.score,b.ordinal,k);
            });
            for(const auto& e:heaps[k]) trace.add(e);
        }
        return trace.finish();
    }
};

// Controlled R4 perturbation from the prior delta experiment, preserving unit mean.
void change(Substitution& m,DtlParameters& rates,std::string_view mode) {
    if(mode=="same") return;
    rates={1.8469456501221166,0.,1.1681926644849057};
    if(mode=="dtl") return;
    check(mode=="small" || mode=="large" || mode=="shift","Unknown change");
    const auto h=m.rates[3],w=m.weights[3];
    m.rates[3]=mode=="small"?5197.748006:(mode=="shift"?101.:100.);
    if(mode=="small") m.weights[3]=.0000882301;
    const double f=(1.-m.weights[3])/(1.-w);
    for(unsigned k=0;k<3;++k) {
        m.weights[k]*=f;
        m.rates[k]*=(1.-m.weights[3]*m.rates[3])/((1.-w*h)*f);
    }
}

#ifdef PRODUCTION
struct SprIntervals {
    struct Hit {size_t offset;NodeId cut,target;double score;};
    std::vector<Hit> hits;
    size_t size=0,early=0,grouped=0;
};
#endif
#if defined(PRODUCTION) || defined(INTERVAL_ONLY)
struct SprIntervalDelta {size_t records=0,covered=0,hits=0;std::vector<double> audit_upper;};
#else
void self_test() {
    auto balanced=[](auto&& self,unsigned i,unsigned n)->std::string {
        return n==1?"g"+std::to_string(i):"("+self(self,i,n/2)+","+self(self,i+n/2,n/2)+")";
    };
    const auto tree=parse_newick(balanced(balanced,0,8192)+";",false);
    Alignment a;
    a.datatype=Datatype::dna;
    a.columns=a.sites=48;
    std::mt19937 rng(197);
    for(const auto& name:tree.leaf_labels())
        for(unsigned j=0;j<a.sites;++j) a.masks[name].push_back(1u<<(rng()%4));
    auto m=make_substitution(parse_model("GTR+R4",a.datatype),a.datatype);
    m.rates={.17535019460165005,.52012876818878528,1.0899824096047761,5197.9006925189688};
    m.weights={.39768942555517184,.32421258051475921,.27800976464950627,8.8229280562661304e-05};
    for(unsigned i=1;i<8192;++i) if(i%4) a.masks.at("g"+std::to_string(i))=a.masks.at("g"+std::to_string(i-i%4));
    const auto p=compress_patterns(a);
    SprCandidates cursor(tree);
    const auto order=postorder(tree);
    const auto legal=cursor.unrestricted_size().value();
    std::vector<SprMove> moves;
    check(SprClade::append(cursor,moves,6007),"Short stream");
    SprIntervals panel;
    for(const auto& move:moves) {
        const auto j=size_t(std::ranges::find(order,move.target)-order.begin());
        if(panel.runs.empty() || panel.runs.back().last!=j)
            panel.runs.push_back({move.pruned,j,j,panel.size,0.});
        ++panel.runs.back().last;
        ++panel.size;
    }
    SprIntervalDelta d;
    SprSequenceLikelihood first(tree,p,m,0,8);
    check(!first.attach_delta(d,false,42,legal) && SprClade::supported(tree,m,legal,&first) &&
          first.attach_delta(d,false,42,legal),"Missing admission");
    d.audit_upper.assign(panel.size,INFINITY);
    check(first.filter_intervals(panel) && d.records,"Missing records");
    auto reject=[&](const Tree& t,const Patterns& patterns,size_t prefix,size_t n) {
        SprSequenceLikelihood b(t,patterns,m,0,8);
        check(SprClade::supported(t,m,n,&b) && !b.attach_delta(d,true,prefix,n),"Invalid owner or budget");
    };
    auto other=tree;
    std::ranges::reverse(other.nodes[other.root].children);
    reject(other,p,42,legal);
    reject(tree,Patterns(p),42,legal);
    reject(tree,p,41,legal);
    reject(tree,p,42,legal-1);
    {CpuBudget budget(60.);reject(tree,p,42,legal);}
    DtlParameters rates;
    auto next=m;
    change(next,rates,"small");
    SprSequenceLikelihood second(tree,p,next,0,8),exact(tree,p,next,0,8);
    // Open a previously certified ordinal, splitting its old group.
    const auto pos=size_t(std::ranges::find_if(d.audit_upper,[](double x){return std::isfinite(x);})-d.audit_upper.begin());
    check(pos<panel.size,"No group to protect");
    auto old=std::move(panel.runs);
    panel.runs.clear();
    for(auto r:old) {
        if(pos>=r.offset && pos-r.offset<r.last-r.first) {
            const auto j=r.first+pos-r.offset;
            if(j>r.first) panel.runs.push_back({r.cut,r.first,j,r.offset,0.});
            panel.runs.push_back({r.cut,j,j+1,pos,-INFINITY});
            if(j+1<r.last) panel.runs.push_back({r.cut,j+1,r.last,pos+1,0.});
        } else panel.runs.push_back(r);
    }
    d.audit_upper.assign(panel.size,INFINITY);
    check(SprClade::supported(tree,next,legal,&second) && second.attach_delta(d,true,42,legal) &&
          second.filter_intervals(panel) && d.hits,"Missing replay");
    const auto raw=exact.score_selected(moves).value();
    size_t hits=0,live=0;
    for(size_t i=0;i<moves.size();++i) {
        if(std::isfinite(d.audit_upper[i])) {check(raw[i]<=d.audit_upper[i],"Bad bound");++hits;}
        if(live<panel.hits.size() && panel.hits[live].offset==i) check(same(raw[i],panel.hits[live++].score),"Score drift");
        else check(i!=pos && raw[i]<0.,"Invalid drop");
    }
    check(hits==d.hits && hits<d.covered && live==panel.hits.size(),"Counter drift");
    // Full edges of length .1 still pass. The fused .2 edge fails.
    auto broken=m;
    *std::ranges::max_element(broken.eigenvalues)=1.3e-9;
    SprSequenceLikelihood unsafe(tree,p,broken,0,8);
    check(SprClade::supported(tree,broken,legal,&unsafe) && unsafe.attach_delta(d,true,42,legal) &&
          unsafe.filter_intervals(panel) && panel.hits.size()==panel.size && !panel.early &&
          hits==d.hits,"Replayed on unsafe fusion");
    std::cout<<"positions="<<panel.size<<" groups="<<d.records<<" hits="<<hits<<" violations=0\n";
}
#endif
}

int main(int argc,char** argv) try {
#if !defined(PRODUCTION) && !defined(INTERVAL_ONLY)
    if(argc==2 && std::string_view(argv[1])=="--self-test") {self_test();return 0;}
#endif
    check(argc==8,"DIR STATE SITES COUNT same|dtl|small|shift|large time|audit OFFSET");
    const std::string dir=argv[1],mode=argv[5];
    const bool audit=std::string_view(argv[6])=="audit";
    check(audit || std::string_view(argv[6])=="time","Bad run type");
    const auto sites=number(argv[3]),count=number(argv[4]),offset=number(argv[7]);
    std::istringstream in(read_text(argv[2]));
    std::string line,nwk;
    std::getline(in,line);std::getline(in,nwk);
    DtlParameters rates{1.8469665432908,0.,1.168193297651436};
    const auto t=parse_newick(nwk,false),species=parse_newick(read_text(dir+"/species.nwk"),true);
    SubstitutionParameters p;
    for(auto& x:p.frequencies) in>>x;
    p.exchangeabilities={.6966250100239938,2.4981597364781081,.85121753300037262,
                         1.042449983557403,1.7933119971357883,1.0000000000079747};
    auto m=make_substitution(parse_model("GTR+R4",Datatype::dna),Datatype::dna,p);
    std::vector<double> q(16);
    for(auto* row:{&q,&m.rates,&m.weights}) for(auto& x:*row) in>>x;
    check(in && q==m.q && m.rates.back()==5197.9006925189688,"Unexpected saved state");
    auto data=parse_fasta(read_text(dir+"/alignment.fa"),"dna");
    const auto order=postorder(t);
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
    SprIntervalDelta d;
    for(bool replay:{false,true}) {
        if(replay) {change(m,rates,mode);seq.set_substitution(m);}
        UndatedDtl dtl(species,quality,mapping,rates);
        const auto initial=score_tree(t,seq,&dtl,0.);
        check(std::isfinite(initial.objective) && (&seq.compressed_patterns()==&pat),"Invalid source");
        SprCandidates cursor(t);
        check(cursor.skip_deferred(offset)==offset,"Short seek");
        TimingSession timing(true);
        const auto cpu=process_cpu_seconds();
        const auto start=Clock::now();
        SprSequenceLikelihood batch(t,pat,m,0,8);
        auto bound=CladeRecBound::make(t,dtl);
        check(bound && SprClade::supported(t,m,count,&batch),"Ineligible scan");
        bool attached=false;
#if !defined(PRODUCTION) && !defined(INTERVAL_ONLY)
        attached=batch.attach_delta(d,replay,prefix,legal);
#endif
        Ranking kept,all;
        Digest floors,ordered,surviving;
        auto ahead=cursor;
        size_t drops=0,early=0,groups=0,checks=0,certs=0,rechecks=0;
        double gap=INFINITY;
        std::unique_ptr<SprSequenceLikelihood> exact;
        if(audit) exact=std::make_unique<SprSequenceLikelihood>(t,pat,m,0,8);
        for(size_t j=0;j<count;) {
            const auto n=j?std::min<size_t>(320000,count-j):1024;
            SprClade screen{initial.objective,0.};
            if(j) for(unsigned k=0;k<3;++k) {
                if(!k) screen.ranks.emplace();
                check(kept.heaps[k].size()==(k?4:8),"Unfilled heap");
                (*screen.ranks)[k]=candidate_component(kept.heaps[k].front().score,k);
            }
            std::vector<size_t> required;
            const auto protect=[&](size_t id) {
                if(id>=offset+j+prefix && id-offset-j-prefix<n) required.push_back(id-offset-j-prefix);
            };
            for(size_t i=0;i<4;++i) protect(i*(legal+prefix)/4);
            protect(offset+prefix+1100);
            if(replay) protect(offset+prefix+1150);
            SprIntervals panel;
            std::vector<SprMove> moves;
            std::vector<double> f;
            d.audit_upper.clear();
#ifndef PRODUCTION
            if(j && n>=150000 && m.rates.back()>100.) {
                if(audit) d.audit_upper.assign(n,INFINITY);
                check(screen.intervals(ahead,*bound,t.root,n,panel,required) && batch.filter_intervals(panel),"Interval failure");
                if(audit) for(auto r:panel.runs) {
                    check(r.offset==moves.size(),"Offset drift");
                    for(auto i=r.first;i<r.last;++i) {moves.push_back({r.cut,order[i]});f.push_back(r.floor);}
                }
            } else
#endif
            {
                check(SprClade::append(ahead,moves,n),"Short panel");
                f.assign(n,-INFINITY);
                if(j) check(n==320000?CladeHierarchy{}.floors(screen,*bound,moves,f):
                             screen.floors(*bound,moves,f),"Short walk");
                for(auto i:required) f[i]=-INFINITY;
                const auto values=batch.filter(moves,f).value();
                for(size_t i=0;i<n;++i) if(values[i]) panel.hits.push_back({i,moves[i].pruned,moves[i].target,*values[i]});
            }
            drops+=n-panel.hits.size();
            early+=panel.early;
            groups+=panel.grouped;
            size_t index=0;
            for(size_t i=0;i<n;) {
                const auto next=index<panel.hits.size()?panel.hits[index].offset:n;
                if(!audit && i<next) {
                    const auto skip=std::min<size_t>(1024,next-i);
#ifndef PRODUCTION
                    if(panel.size) check(SprClade::advance(cursor,*bound,skip)==skip,"Short jump");
                    else
#endif
                    check(cursor.skip_deferred(skip)==skip,"Short skip");
                    i+=skip;
                    continue;
                }
                check(cursor.next_deferred(),"Short stream");
                const auto move=cursor.move();
                const bool obligatory=std::ranges::find(required,i)!=required.end();
                const auto* hit=next==i?&panel.hits[index++]:nullptr;
                check((hit && hit->cut==move.pruned && hit->target==move.target) || (!hit && !obligatory),"Lost position");
                const double mid=audit?exact->score(move.pruned,move.target,n-i).value():hit->score;
                const auto rec=dtl.evaluate(cursor.view(),0.);
                Entry e{offset+j+i,move,{mid,rec.log_likelihood,rec.log_ascertainment_correction}};
                auto& score=e.score;
                score.update_objective();
                check(std::isfinite(score.objective),"Nonfinite candidate");
                if(audit) {
                    check(moves.at(i).pruned==move.pruned && moves.at(i).target==move.target,"Cursor drift");
                    floors.real(f.at(i));ordered.add(e);
                    if(obligatory) check(f[i]==-INFINITY,"Unprotected floor");
                    if(!d.audit_upper.empty() && std::isfinite(d.audit_upper[i])) {
                        check(!hit && mid<=d.audit_upper[i] && d.audit_upper[i]<f[i],"Bad certificate");
                        gap=std::min(gap,d.audit_upper[i]-mid);
                        ++certs;
                    }
                    if(!hit) {
                        check(std::isfinite(f[i]) && mid<f[i] && score.objective<initial.objective-band,"False drop");
                        for(unsigned k=0;k<3;++k)
                            check(candidate_component(score,k)<screen.ranks.value()[k]-band,"Rank loss");
                        ++checks;
                    }
                }
                const bool recheck=score.objective>=initial.objective-band;
                if(recheck) {score.sequence=seq.evaluate(cursor.view());score.update_objective();++rechecks;}
                if(audit) all.add(e,mid,obligatory,recheck);
                if(hit) {
                    check(same(mid,hit->score),"Midpoint mismatch");
                    kept.add(e,mid,obligatory,recheck);
                    if(audit) surviving.add(e);
                }
                ++i;
            }
            check(index==panel.hits.size(),"Unread scores");
            j+=n;
        }
        const auto ranks=kept.finish();
        const auto ns=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count();
        const auto used=process_cpu_seconds()-cpu;
        check(timing.counters()[size_t(TimingCounter::spr_candidates)]==count,"Charge drift");
        if(audit) {
            check(all.finish()==ranks && checks==drops && certs==(replay?d.hits:d.covered),"Audit disagreement");
            std::cout<<"ordered="<<ordered.finish()<<" floors="<<floors.finish()<<" survivors="<<surviving.finish()<<" ";
        }
        std::cout<<std::setprecision(17)<<"replay="<<replay<<" initial="<<initial.objective<<" ns="<<ns
            <<" cpu="<<used<<" active="<<attached<<" records="<<d.records<<" covered="<<d.covered
            <<" hits="<<d.hits<<" drops="<<drops<<" early="<<early<<" grouped="<<groups
            <<" checked="<<checks<<" gap="<<(certs?gap:0.)<<" rechecks="<<rechecks<<" ranks="<<ranks
            <<" peak="<<process_peak_bytes()<<(audit?" violations=0":"")<<std::endl;
    }
} catch(const std::exception& e) {
    std::cerr<<e.what()<<'\n';
    return 1;
}
