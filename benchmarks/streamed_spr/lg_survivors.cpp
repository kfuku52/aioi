// Build in the patched scratch tree. Reuse the fixed X1 input and heap oracle.
#define main hierarchy_main
#include "clade_hierarchy.cpp"
#undef main

namespace {
void exercise(const Input& x,size_t n,bool audit,bool stems,size_t offset=0) {
    Window w(x.gene,offset,n);
    UndatedDtl dtl(x.species,x.quality,x.mapping,x.rates);
    SequenceLikelihood seq(x.data,x.model,true,true,0,nullptr,workers);
    const auto initial=score_tree(x.gene,seq,&dtl,0.);
    auto bound=CladeRecBound::make(x.gene,dtl);
    check(bound && SprClade::supported(x.gene,x.model,n) && std::isfinite(initial.objective) &&
          x.model.states==20 && seq.pattern_count()>=128,"Ineligible workload");
    auto mask=SprClade::protected_edges(x.gene);
    TimingSession timing(true);
    std::vector<SprMove> moves;
    auto ahead=w.start;
    check(SprClade::append(ahead,moves,n),"Interrupted lookahead");
    std::vector<Row> all;
    SprClade screen{initial.objective,0.};
    if(audit) {
        SprSequenceLikelihood exact(x.gene,seq.compressed_patterns(),x.model,0,workers);
        const auto scores=exact.score_selected(moves).value();
        Ranking ranks(initial,false);
        auto cursor=w.start;
        all.reserve(n);
        for(size_t i=0;i<n;++i) {
            check(cursor.next_deferred() && same(moves[i],cursor.move()),"Wrong ordinal");
            const auto rec=dtl.evaluate(cursor.view(),0.);
            Entry e{offset+i,moves[i],{}};
            auto& s=e.score;
            s.sequence=scores.at(i);
            s.reconciliation=rec.log_likelihood;
            s.ascertainment_correction=rec.log_ascertainment_correction;
            s.update_objective();
            check(std::isfinite(s.objective),"Nonfinite oracle");
            if(s.objective>=initial.objective-near_band) {
                s.sequence=seq.evaluate(cursor.view());
                s.update_objective();
                e.flags|=rechecked;
            }
            ranks.add(e,scores[i],rec.log_likelihood);
            all.push_back({e,scores[i],rec.log_likelihood,rec.log_ascertainment_correction});
            if(i+1==seed) {
                auto& r=screen.ranks.emplace();
                for(unsigned k=0;k<3;++k) r[k]=candidate_component(ranks.heaps[k].front().score,k);
            }
        }
        Digest digest;
        ranks.finish(digest);
        check_ranks(ranks,all);
    }
    check(timing.counters()[static_cast<size_t>(TimingCounter::spr_candidates)]==(audit?n:0),
          "Wrong proposal charge");
    const auto before=monotonic_seconds();
    std::vector<double> floors,fixed;
    check(screen.floors(*bound,moves,floors,mask,stems),"Interrupted grouping");
    if(audit) {
        check(screen.floors(*bound,moves,fixed,mask),"Missing fixed groups");
        std::fill_n(floors.begin(),seed,-INFINITY);
        // Test protection on either side of a chunk boundary.
        w.fitted={{offset+2047,.02},{offset+2050,.03}};
        w.explore[0]=w.nni+offset+2048;
    }
    SprClade::protect(floors,offset,w.nni,w.explore,w.fitted.begin(),w.fitted.end());
    const auto grouped=monotonic_seconds();
    SprScoringActivity activity;
    SprSequenceLikelihood batch(x.gene,seq.compressed_patterns(),x.model,0,workers,&activity);
    const auto ready=monotonic_seconds();
    if(audit) {
        static int ticks;
        ticks=0;
        CpuBudget wall({},process_cpu_seconds,1.,[](){return ++ticks>4?2.:0.;});
        check(!batch.filter(moves,floors),"Interrupted panel published");
    }
    const auto values=batch.filter(moves,floors).value();
    const auto done=monotonic_seconds();
    size_t kept=0,extra=0,covered=0;
    Ranking retained(initial,false);
    Result check_result;
    for(size_t i=0;i<n;++i) {
        const auto m=moves[i];
        const auto ordinal=offset+i;
        const bool marked=!mask.empty() && (mask[m.pruned] || mask[m.target]);
        covered+=marked;
        if(marked || w.fitted.contains(ordinal) || w.explores(ordinal))
            require_at(floors[i]==-INFINITY && values.at(i),ordinal,"Lost protected move");
        if(values.at(i)) ++kept;
        else require_at(std::isfinite(floors[i]),ordinal,"Open floor dropped");
        if(!audit) continue;
        if(std::isfinite(floors[i]) && !std::isfinite(fixed[i])) {
            const auto upper=bound->stem_upper(m.pruned,m.target);
            require_at(all[i].rec<=upper && floors[i]==screen.floor(upper),ordinal,"Unsafe stem");
            ++extra;
        }
        if(!values[i]) check_drop(all[i],screen,floors[i],check_result);
        else {
            require_at(same(*values[i],all[i].midpoint),ordinal,"Midpoint drift");
            auto e=all[i].entry;
            retained.add(e,*values[i],all[i].rec);
        }
    }
    if(audit) {
        Digest digest;
        retained.finish(digest);
        check_ranks(retained,all);
        check(extra && kept<n && (mask.empty() || covered),"Inactive trial");
        // Reuse the saved rows with a different live set and open floors.
        for(size_t i=0;i<n;i+=97) floors[i]=-INFINITY;
        const auto again=batch.filter(moves,floors).value();
        for(size_t i=0;i<n;++i) {
            if(again.at(i)) require_at(same(*again[i],all[i].midpoint),offset+i,"Stale row");
            else require_at(std::isfinite(floors[i]) && !values[i],offset+i,"Lost replay survivor");
        }
    }
    if(offset) std::cout<<"offset="<<offset<<" ";
    std::cout<<std::setprecision(12)<<"positions="<<n<<" patterns="<<seq.pattern_count()
             <<" mask="<<std::ranges::count(mask,1)<<" covered="<<covered<<" kept="<<kept
             <<" checked_stems="<<extra<<" audit="<<audit<<" grouping="<<grouped-before
             <<" setup="<<ready-grouped<<" filter="<<done-ready<<" violations=0\n";
}

void matrix_control(Input x) {
    // Admission checks lengths and rates separately. An actual half matrix
    // with a tiny off-diagonal must reopen even an impossible score floor.
    std::ranges::find_if(x.gene.nodes,[](const auto& a){return a.label=="g300";})->length=2.e-9;
    check(SprClade::supported(x.gene,x.model,150000),"Missing matrix control");
    SequenceLikelihood seq(x.data,x.model,true,true);
    SprScoringActivity activity;
    SprSequenceLikelihood batch(x.gene,seq.compressed_patterns(),x.model,0,workers,&activity);
    SprCandidates cursor(x.gene);
    check(cursor.next_deferred(),"Missing matrix control placement");
    const std::array<SprMove,1> move{cursor.move()};
    const auto exact=batch.score_selected(move).value().front();
    const auto kept=batch.filter(move,std::array{0.}).value().front();
    check(kept && std::isfinite(exact) && same(*kept,exact),"Unsafe projection screened");
}

void test_lg() {
    auto x=fixture(8192,16);
    x.data.datatype=Datatype::aa;
    x.data.sites=x.data.columns=129;
    for(auto& [name,row]:x.data.masks) {
        row.resize(x.data.sites);
        for(size_t j=0;j<row.size();++j) row[j]<<=j%17;
        if(name=="g200") row.back()=0xfffff;
    }
    x.prepare();
    const auto v=std::ranges::find_if(x.gene.nodes,[](const auto& a){return a.label=="g200";});
    v->length=0.;
    auto& parent=x.gene.nodes[*v->parent];
    parent.length=0.;
    check(!SprClade::supported(x.gene,x.model,150000),"Adjacent zeros admitted");
    parent.length=.075;
    auto high=x.model;
    high.rates.back()=101.;
    check(!SprClade::supported(x.gene,high,150000) && !SprClade::supported(x.gene,x.model,149999),
          "High rate or short budget admitted");
    matrix_control(x);
    exercise(x,150000,true,true);
}
}

int main(int argc,char** argv) try {
    if(argc==2 && std::string_view(argv[1])=="--self-test") test_lg();
    else {
        check(argc==4 || argc==5,"Usage lg_survivors DIR COUNT audit|fixed|stem [OFFSET]");
        const std::string_view mode=argv[3];
        check(mode=="audit" || mode=="fixed" || mode=="stem","Unknown mode");
        exercise(load(argv[1],"aa"),number(argv[2]),mode=="audit",mode!="fixed",argc==5?number(argv[4]):0);
    }
    return 0;
} catch(const std::exception& e) {
    std::cerr<<"violations=1 "<<e.what()<<'\n';
    return 1;
}
