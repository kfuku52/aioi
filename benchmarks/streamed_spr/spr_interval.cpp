// Link against the patched core. Reuse the saved-Q reconstruction and audit helpers.
#define main high_rate_main
#include "high_rate.cpp"
#undef main

namespace {
using namespace joint_probe;
using namespace aioi::detail;

void self_test() {
    const auto gene=parse_newick("(((a,b),(c,d)),(e,(f,(g,h))));",false);
    const auto species=parse_newick("((A,B),(C,D));",true);
    QualityResult q;
    for(auto& s:species.leaf_labels()) q.species[s].detection=1.;
    CladeRecBound bound(gene,species,q,{{"a","A"},{"b","B"},{"c","C"},{"d","D"},
                                        {"e","A"},{"f","B"},{"g","C"},{"h","D"}},{.2,0.,.3});
    const auto order=postorder(gene);
    SprCandidates cursor(gene),look(cursor),skip(cursor);
    const auto size=cursor.unrestricted_size().value();
    size_t done=0;
    while(done<size) {
        const auto n=std::min(size-done,1+done%17);
        SprIntervals panel;
        check(SprClade{-10.,0.}.intervals(look,bound,gene.root,n,panel,{n/2}),"Short interval");
        size_t i=0;
        for(auto r:panel.runs) {
            check(i==r.offset,"Ordinal drift");
            for(auto j=r.first;j<r.last;++j,++i) {
                check(cursor.next() && same(cursor.move(),{r.cut,order[j]}),"Endpoint drift");
                if(i==n/2) check(r.floor==-INFINITY,"Lost protection");
            }
        }
        check(i==n && SprClade::advance(skip,bound,n)==n && same(skip.move(),cursor.move()) &&
              canonical_newick(skip.tree())==canonical_newick(cursor.tree()),"Skip drift");
        done+=n;
    }
    check(!cursor.next() && !look.next() && !skip.next(),"Unexpected tail");
    std::cout<<"self-test positions="<<done<<" violations=0\n";
}

void replay(const Tree& tree,const Substitution& model,SequenceLikelihood& seq,UndatedDtl& dtl,std::string mode,size_t offset,size_t panels) {
    const bool audit=mode=="audit",base=mode=="base";
    check(base || audit || mode=="range","Unknown mode");
    const auto initial=score_tree(tree,seq,&dtl,0.);
    const auto& patterns=seq.compressed_patterns();
    const auto order=postorder(tree);
    SprCandidates cursor(tree);
    const auto legal=cursor.unrestricted_size().value(),prefix=NniCandidates(tree).size().value();
    check(legal==399526802 && panels && offset<legal-1024 && panels<=(legal-offset-1024)/320000 &&
          cursor.skip_deferred(offset)==offset,"Invalid window");
    auto ahead=cursor;
    std::array<size_t,4> explore{};
    for(size_t j=0;j<4;++j) explore[j]=j*(prefix+legal)/4;
    auto bound=CladeRecBound::make(tree,dtl);
    auto live=dtl.positive_nni_worker();
    SprSequenceLikelihood batch(tree,patterns,model,0,8);
    check(bound && SprClade::supported(tree,model,legal,&batch),"Missing admission");
    std::unique_ptr<SprSequenceLikelihood> exact;
    if(audit) exact=std::make_unique<SprSequenceLikelihood>(tree,patterns,model,0,8);
    Ranking all(initial,false),kept(initial,false);
    size_t ordinal=offset,drops=0,early=0,grouped=0,largest=0,wide=0,protected_count=0,full=0;
    double gen=0,filter=0,read=0,delta=0;
    TimingSession timing(true);
    const auto start=monotonic_seconds(),cpu=process_cpu_seconds();
    for(size_t k=0;k<=panels;++k) {
        const size_t n=k?320000:1024;
        SprClade snapshot{initial.objective,0.};
        if(k) {
            auto& ranks=snapshot.ranks.emplace();
            for(unsigned h=0;h<3;++h) ranks[h]=candidate_component(kept.heaps[h].front().score,h);
        }
        std::vector<size_t> required;
        if(audit && k) required={0,n/2,n-1};
        for(auto id:explore) if(id>=ordinal+prefix && id-ordinal-prefix<n) required.push_back(id-ordinal-prefix);
        protected_count+=required.size();
        const auto before=monotonic_seconds();
        SprIntervals panel;
        std::vector<SprMove> moves;
        std::vector<double> floors;
        if(base || !k) {
            check(SprClade::append(ahead,moves,n),"Short append");
            floors.assign(n,-INFINITY);
            if(k) check(CladeHierarchy{}.floors(snapshot,*bound,moves,floors),"Short walk");
            for(auto i:required) floors[i]=-INFINITY;
        } else {
            check(snapshot.intervals(ahead,*bound,tree.root,n,panel,required),"Short panel");
            for(auto& r:panel.runs) if(r.last-r.first>255) ++wide;
        }
        const auto ready=monotonic_seconds();
        if(base || !k) {
            auto scores=batch.filter(moves,floors).value();
            for(size_t j=0;j<n;++j) if(scores[j])
                panel.hits.push_back({j,moves[j].pruned,moves[j].target,*scores[j]});
        } else check(batch.filter_intervals(panel),"Missing interval scores");
        const auto scored=monotonic_seconds();
        early+=panel.early;
        grouped+=panel.grouped;
        largest=std::max(largest,panel.largest);
        drops+=n-panel.hits.size();
        std::cout<<"panel="<<k<<" runs="<<panel.runs.size()<<" early="<<panel.early<<" grouped="<<panel.grouped
                 <<" live="<<panel.hits.size()<<" setup="<<ready-before<<" filter="<<scored-ready<<std::endl;
        size_t index=0,run=0;
        for(size_t i=0;i<n;) {
            const auto next=index<panel.hits.size()?panel.hits[index].offset:n;
            if(!audit && i<next) {
                const auto count=std::min<size_t>(next-i,1024);
                check((base?cursor.skip_deferred(count):SprClade::advance(cursor,*bound,count))==count,"Short skip");
                i+=count;
                continue;
            }
            check(cursor.next_deferred(),"Short stream");
            const auto m=cursor.move();
            const auto id=ordinal+i;
            const bool required_here=std::ranges::find(required,i)!=required.end();
            const auto* hit=next==i?&panel.hits[index++]:nullptr;
            if(hit) check(same(m,{hit->cut,hit->target}),"Hit drift");
            check(hit || !required_here,"Lost protected position");
            const double mid=audit?exact->score(m.pruned,m.target,n-i).value():hit->score;
            const auto view=cursor.view();
            const auto rec=(audit?dtl:*live).evaluate(view,0.);
            Entry e{id,m,{}};
            auto& s=e.score;
            s.sequence=mid;s.reconciliation=rec.log_likelihood;
            s.ascertainment_correction=rec.log_ascertainment_correction;s.update_objective();
            check(std::isfinite(s.objective),"Nonfinite score");
            if(s.objective>=initial.objective-near_band) {
                s.sequence=seq.evaluate(view);s.update_objective();e.flags|=rechecked;
            }
            if(std::ranges::find(explore,id+prefix)!=explore.end()) e.flags|=exploration;
            auto copy=e;
            if(audit) {
                all.add(copy,mid,s.reconciliation);
                if(k) {
                    while(run+1<panel.runs.size() && panel.runs[run+1].offset<=i) ++run;
                    const auto& r=panel.runs.at(run);
                    const auto j=r.first+i-r.offset;
                    check(j<r.last && same(m,{r.cut,order[j]}),"Range drift");
                    if(required_here) check(r.floor==-INFINITY,"Finite protected floor");
                    if(!hit) {
                        check(!e.flags && mid<r.floor && s.objective<initial.objective-near_band,"Lost contender");
                        for(unsigned h=0;h<3;++h)
                            check(candidate_component(s,h)<snapshot.ranks.value()[h]-near_band,"Lost rank or tie");
                        if(i%4096==0) {
                            const auto ordinary=seq.evaluate(view);
                            delta=std::max(delta,std::abs(ordinary-mid));++full;
                            check(ordinary<r.floor && std::abs(ordinary-mid)<near_band,"Full score mismatch");
                        }
                    }
                }
            }
            if(hit) {
                check(same(mid,hit->score),"Midpoint drift");
                if(audit) {
                    const auto other=live->evaluate(view,0.);
                    check(same(other.log_likelihood,s.reconciliation) &&
                          same(other.log_ascertainment_correction,s.ascertainment_correction),"R drift");
                }
                kept.add(e,mid,s.reconciliation);
            }
            ++i;
        }
        check(index==panel.hits.size(),"Unread hits");
        ordinal+=n;
        gen+=ready-before;filter+=scored-ready;read+=monotonic_seconds()-scored;
    }
    const auto wall=monotonic_seconds()-start,used=process_cpu_seconds()-cpu;
    Digest a,b;
    kept.finish(b);
    if(audit) {
        all.finish(a);
        check(a.finish()==b.finish() && all.trace.finish()==kept.trace.finish(),"Rank or trace mismatch");
    }
    check(timing.counters()[size_t(TimingCounter::spr_candidates)]==ordinal-offset,"Charge drift");
    std::cout<<"mode="<<mode<<" offset="<<offset<<" n="<<ordinal-offset<<" patterns="<<patterns.masks.size()
             <<" wall="<<wall<<" cpu="<<used<<" gen="<<gen<<" filter="<<filter<<" read="<<read
             <<" rss="<<process_peak_bytes()<<" wide="<<wide<<" early="<<early<<" grouped="<<grouped<<" largest="<<largest
             <<" drops="<<drops<<" protected="<<protected_count<<" full="<<full<<" delta="<<delta
             <<" rechecks="<<kept.rechecks<<" best="<<kept.best<<" ranks="<<b.finish()
             <<" trace="<<kept.trace.finish()<<" violations=0\n";
}
}

int main(int argc,char** argv) try {
    if(argc==2 && std::string_view(argv[1])=="--self-test") {self_test();return 0;}
    check(argc==7,"Usage DIR STATE ml|mix base|range|audit OFFSET PANELS");
    const std::string dir=argv[1],kind=argv[3];
    std::istringstream in(read_text(argv[2]));
    std::string line,nwk;
    std::getline(in,line);std::getline(in,nwk);
    std::vector<double> pi(4),q(16);
    for(auto& x:pi) in>>x;
    auto model=fitted(pi);
    for(auto* row:{&q,&model.rates,&model.weights}) for(auto& x:*row) in>>x;
    check(in && q==model.q && model.rates.back()==5197.9006925189688,"Invalid saved fit");
    DtlParameters rates{1.8469665432908,0.,1.168193297651436};
    if(kind=="mix") {
        SubstitutionParameters p;
        p.frequencies={.31052466550152047,.1903273331530583,.22989434411017098,.2692536572352502};
        p.exchangeabilities={1.2005432248255277,4.015139101409023,.6970205791165599,
                             .7967129532125016,3.0175013126151895,1.};
        p.free_rate_rates=model.rates;p.free_rate_weights=model.weights;
        model=make_substitution(parse_model("GTR+R4",Datatype::dna),Datatype::dna,p);
        rates={1.84687,0.,1.1681};
    } else check(kind=="ml","Invalid model");
    const auto tree=parse_newick(nwk,false),species=parse_newick(read_text(dir+"/species.nwk"),true);
    const auto data=parse_fasta(read_text(dir+"/alignment.fa"),"dna");
    const auto mapping=parse_mapping(read_text(dir+"/mapping.tsv"));
    QualityResult quality;
    for(const auto& label:species.leaf_labels()) quality.species[label].detection=1.;
    UndatedDtl dtl(species,quality,mapping,rates);
    SequenceLikelihood seq(data,model,true,true,0,nullptr,8);
    seq.set_model_fit_workers(8);
    std::cout<<std::setprecision(17);
    replay(tree,model,seq,dtl,argv[4],number(argv[5]),number(argv[6]));
    return 0;
} catch(const std::exception& e) {
    std::cerr<<e.what()<<'\n';
    return 1;
}
