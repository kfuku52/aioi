// Standalone verification only. Build and interpretation in
// docs/validation/clade_parity-20261223.md.
#define main clade_joint_main
#include "clade_joint.cpp"
#undef main
#include "../../src/search/spr_boundary.hpp"

namespace parity {
using namespace joint_probe;
using Bits=std::uint64_t;
static_assert(std::numeric_limits<double>::is_iec559 && sizeof(double)==sizeof(Bits));
constexpr size_t watch=288144;

Bits distance(double a,double b) {
    const auto key=[](double x) {
        constexpr Bits sign=Bits{1}<<63;
        const auto v=std::bit_cast<Bits>(x);
        return v&sign ? ~v : v^sign;
    };
    const auto u=key(a),v=key(b);
    return std::max(u,v)-std::min(u,v);
}
bool roundoff(double a,double b) {
    return std::isfinite(a) && std::isfinite(b) && distance(a,b)<=1 &&
           std::abs(a-b)<improvement/100;
}
void delta(const char* name,double x,double ref) {
    std::cout<<' '<<name<<'='<<x<<" bits=0x"<<std::hex<<std::bit_cast<Bits>(x)
             <<std::dec<<" delta="<<x-ref<<" ulp="<<distance(x,ref);
}

bool identical(const Tree& a,const Tree& b) {
    return a.root==b.root && a.unrooted==b.unrooted &&
        std::ranges::equal(a.nodes,b.nodes,[](const Node& u,const Node& v) {
            return u.label==v.label && u.parent==v.parent && u.children==v.children &&
                u.length.has_value()==v.length.has_value() && (!u.length || same(*u.length,*v.length));
        });
}

// The source has three copies of one mapped shape at 8294, 8302, 8307.
// After the watched graft only the latter two remain. Test opposite
// traversal orders without sharing any inside rows or changing the topology.
void order_control(const Input& x,const Tree& t,const Expected& a,double worker) {
    if(t.nodes.size()!=19999 || !same(a.move,{27,8297})) return;
    auto triple=[&](NodeId id,bool pair_first) {
        const auto& c=t.nodes[id].children;
        if(c.size()!=2) return false;
        const auto& pair=t.nodes[c[!pair_first]].children;
        if(pair.size()!=2) return false;
        for(auto tip:{c[pair_first],pair[0],pair[1]})
            if(!t.nodes[tip].leaf() || x.mapping.at(t.nodes[tip].label)!=x.mapping.at(t.nodes[8297].label))
                return false;
        return true;
    };
    if(!t.nodes[8297].leaf() || !triple(8302,true) || !triple(8307,false)) return;
    UndatedDtl model(x.species,x.quality,x.mapping,x.rates);
    InsideCacheBudget off({0,0});
    const auto score=[&](NodeId flip) {
        Tree copy=t;
        std::ranges::reverse(copy.nodes[flip].children);
        return model.evaluate(copy,0.).log_likelihood;
    };
    const auto left=score(8302),right=score(8307);
    // Independent dense joins around the graft.
    auto inside=[&](auto&& visit,NodeId id)->Inside {
        const auto& n=t.nodes[id];
        if(n.leaf()) return model.leaf(n.label);
        return model.join(visit(visit,n.children[0]),visit(visit,n.children[1]));
    };
    const auto u=inside(inside,8307),v=inside(inside,8302);
    size_t different=0;
    Bits max_ulp=0;
    for(size_t i=0;i<u.values.size();++i) {
        different+=!same(u.values[i],v.values[i]);
        max_ulp=std::max(max_ulp,distance(u.values[i],v.values[i]));
    }
    std::cout<<"ORDER rows=8307,8302 differing_states="<<different<<" max_ulp="<<max_ulp;
    if(t.nodes[8292].children==std::vector<NodeId>{8293,8302}) {
        const auto other=inside(inside,8293);
        const double before=model.join(other,u).log_scale;
        const double after=model.join(other,v).log_scale;
        std::cout<<" scale8292="<<before;
        delta("alternate_scale",after,before);
    }
    delta("tip_first_R",left,a.rec);
    delta("pair_first_R",right,a.rec);
    std::cout<<" split_explains="<<(same(a.rec,worker)?"no_split":
                 same(a.rec,left) && same(worker,right)?"yes":"no")<<'\n';
}

// Repeat the two histories independently, this time bypassing incremental
// topology preparation at the watched ordinal. No reads of private state.
void materialized(const Input& x,const Reference& ref,double worker) {
    Tree t=x.gene;
    const auto& a=ref.at(watch);
    apply_spr(t,a.move);
    UndatedDtl owner(x.species,x.quality,x.mapping,x.rates);
    owner.evaluate(x.gene);
    auto clone=owner.positive_nni_worker();
    for(bool lane:{false,true}) {
        InsideCacheLimits budget;
        if(lane) budget.bytes/=4;
        InsideCacheBudget scope(budget);
        auto& model=lane?*clone:owner;
        const auto prefix=[&](size_t first,size_t last) {
            SprCandidates cursor(x.gene);
            check(cursor.skip_deferred(first)==first,"short history seek");
            for(size_t i=first;i<last;++i) {
                check(cursor.next() && same(cursor.move(),ref[i].move),"history move mismatch");
                model.evaluate(cursor.view());
                if(!lane && (ref[i].flags&rechecked)) model.evaluate(cursor.view());
            }
        };
        if(lane) {
            prefix(3072,4096);
            prefix(124096,164096);
            prefix(280274,watch);
        } else prefix(0,watch);
        const auto stats=model.cache_statistics();
        const auto r=model.evaluate(t);
        std::cout<<"HISTORY role="<<(lane?"lane3":"owner")<<" entries="<<stats.entries
                 <<" bytes="<<stats.bytes<<" evictions="<<stats.lru_evictions
                 <<" joins="<<r.bilinear_operations;
        delta("materialized_R",r.log_likelihood,lane?worker:a.rec);
        std::cout<<std::endl;
        check(same(r.log_likelihood,lane?worker:a.rec) && same(r.log_ascertainment_correction,a.asc),
              "materialized history mismatch");
    }
}

struct Checks {
    size_t scored=0,strict=0,correction=0,fail=0,clean=0;
    Bits max_ulp=0,max_asc=0;
    double max_abs=0,max_abs_asc=0;
    size_t worst=0;
    double watched=NAN;
    std::map<size_t,double> alternatives;
    Digest differences;

    // All deviations are observed after the arm has made its own decisions.
    // Never replace an input to a heap, a threshold or a bound by oracle data.
    void inspect(const Input& x,std::string_view arm,size_t ord,const Expected& a,
                 const Row& row,const Tree& actual,size_t lane,bool discarded) {
        const bool mismatch=!same(a.rec,row.rec) || !same(a.asc,row.asc);
        if(ord==watch) watched=row.rec;
        const bool print_event=arm!="synthetic" && (ord==watch || strict<10);
        if(mismatch) {
            ++strict;
            correction+=!same(a.asc,row.asc);
            if(strict==1 || distance(a.rec,row.rec)>max_ulp) worst=ord;
            max_ulp=std::max(max_ulp,distance(a.rec,row.rec));
            max_abs=std::max(max_abs,std::abs(a.rec-row.rec));
            max_asc=std::max(max_asc,distance(a.asc,row.asc));
            max_abs_asc=std::max(max_abs_asc,std::abs(a.asc-row.asc));
            differences.word(ord);differences.word(a.move.pruned);differences.word(a.move.target);
            for(double v:{a.rec,row.rec,a.asc,row.asc}) differences.number(v);
        }
        Tree t=x.gene;
        apply_spr(t,a.move);
        require_at(identical(t,actual),"candidate tree mismatch",ord);
        UndatedDtl cold(x.species,x.quality,x.mapping,x.rates);
        const auto c=cold.evaluate(t,0.);
        // reuse_inside=false selects the ordinary dense traversal. It still
        // has a string-key cache, so also disable admission in both controls.
        const InsideCacheBudget off({0,0});
        const auto u=cold.with_parameters(x.rates)->evaluate(t,0.);
        UndatedDtl ordinary(x.species,x.quality,x.mapping,x.rates,"uniform",true,true,false);
        const auto d=ordinary.evaluate(t,0.);
        const auto high=std::max({row.rec,c.log_likelihood,u.log_likelihood,d.log_likelihood});
        if(high>a.rec || ord==watch) alternatives[ord]=std::max(a.rec,high);
        ++clean;
        bool ok=(!mismatch || discarded) && same(a.asc,row.asc) && roundoff(a.rec,row.rec);
        for(auto score:{c,u,d})
            ok=ok && same(a.asc,score.log_ascertainment_correction) &&
                roundoff(a.rec,score.log_likelihood) && roundoff(row.rec,score.log_likelihood);
        fail+=!ok;
        if(print_event) {
            std::cout<<std::setprecision(17)<<"EVENT arm="<<arm<<" ordinal="<<ord<<" lane="<<lane
                     <<" cut="<<a.move.pruned<<" target="<<a.move.target<<" tree_equal=1"
                     <<" flags="<<a.flags<<" seq_drop="<<(row.drop==Drop::sequence)
                     <<" strict="<<(mismatch?"FAIL":"PASS")<<" local="<<(ok?"PASS":"FAIL")
                     <<" oracle_R="<<a.rec<<" oracle_bits=0x"<<std::hex<<std::bit_cast<Bits>(a.rec)<<std::dec;
            delta("worker_R",row.rec,a.rec);
            std::cout<<" oracle_asc="<<a.asc<<" oracle_asc_bits=0x"<<std::hex
                     <<std::bit_cast<Bits>(a.asc)<<std::dec;
            delta("worker_asc",row.asc,a.asc);
            delta("cold_R",c.log_likelihood,a.rec);
            delta("uncached_R",u.log_likelihood,a.rec);
            delta("ordinary_R",d.log_likelihood,a.rec);
            std::cout<<" cold_asc="<<c.log_ascertainment_correction
                     <<" uncached_asc="<<u.log_ascertainment_correction
                     <<" ordinary_asc="<<d.log_ascertainment_correction
                     <<" oracle_S="<<a.seq<<" joint_delta="<<(a.seq+row.rec)-(a.seq+a.rec)<<'\n';
            if(ord==watch && arm=="base") order_control(x,t,a,row.rec);
        }
    }
    void report(std::string_view arm) const {
        std::cout<<std::setprecision(17)<<"RAW arm="<<arm<<" compared="<<scored
                 <<" strict="<<(strict?"FAIL":"PASS")<<" differing="<<strict
                 <<" correction_diff="<<correction<<" max_abs_R="<<max_abs<<" max_ulp_R="<<max_ulp
                 <<" max_abs_asc="<<max_abs_asc<<" max_ulp_asc="<<max_asc
                 <<" controls="<<clean<<" substantive="<<fail;
        if(strict) std::cout<<" worst_ordinal="<<worst<<" differences="<<differences.finish();
        std::cout<<std::endl;
    }
};

// Reconstruct the materialized worker cursor only for a flagged row. Use
// the same lane origin and the same runs of deferred clade skips as Team.
Tree replay(const SprCandidates& origin,std::span<const Row> rows,size_t first,size_t i,SprMove move) {
    SprCandidates cursor(origin);
    check(cursor.skip_deferred(first)==first,"short replay seek");
    for(auto j=first;j<=i;) {
        if(rows[j].drop==Drop::group) {
            const auto begin=j;
            while(j<i && rows[j].drop==Drop::group) ++j;
            check(j>begin && cursor.skip_deferred(j-begin)==j-begin,"short replay skip");
        } else {
            check(cursor.next(),"short replay");
            ++j;
        }
    }
    check(same(cursor.move(),move),"lane replay mismatch");
    return cursor.view().tree();
}

// Same panel schedule as live_scan. The only alternative readout is for
// a raw R failure. Run the original strict check even on that path.
void audit_row(const Input& x,std::string_view arm,size_t ordinal,const Expected& a,
               const SprCandidates& origin,std::span<const Row> rows,size_t i,size_t lanes,
               SprMove m,Cutoffs floors,const Entry* e,Checks& checks) {
    const auto& row=rows[i];
    const bool scored=row.drop!=Drop::group;
    checks.scored+=scored;
    const bool mismatch=scored && (!same(a.rec,row.rec) || !same(a.asc,row.asc));
    if(ordinal==watch && !scored)
        std::cout<<"EVENT arm="<<arm<<" ordinal="<<ordinal<<" cut="<<m.pruned
                 <<" target="<<m.target<<" group_drop=1\n";
    if(scored && (mismatch || ordinal==watch)) {
        const auto lane=((i+1)*lanes-1)/rows.size();
        const auto first=lane*rows.size()/lanes;
        const auto tree=replay(origin,rows,first,i,m);
        checks.inspect(x,arm,ordinal,a,row,tree,lane,!a.flags && (!e || !e->flags));
    }
    try {
        compare_position(a,row,m,ordinal,floors,e);
    } catch(const std::runtime_error& error) {
        if(!mismatch || error.what()!=std::string("raw R mismatch at ordinal ")+std::to_string(ordinal))
            throw;
        // compare_position stopped before its drop or readout assertions.
        // Demand actual exclusion under both scores, or an unflagged exact
        // sequence score with the arm's own R and objective intact.
        if(!e) {
            require_at(row.drop==Drop::sequence && !a.flags && floors.loses(a.rec,a.seq) &&
                       floors.loses(row.rec,a.seq) && std::isfinite(row.floor) &&
                       a.seq<row.floor && a.seq<floors.floor(a.rec,false),"false drop",ordinal);
        } else {
            require_at(!a.flags && !e->flags && same(row.seq,a.seq) && same(a.final_seq,a.seq) &&
                       same(a.final_rec,a.rec) && same_entry(*e,{ordinal,a.move,
                       {a.seq,row.rec,row.asc,a.seq+row.rec},0}),"retained or ordered mismatch",ordinal);
        }
    }
}

Result live(const Input& x,Window w,std::string_view arm,const Reference& ref,Checks& checks) {
    Result out;
    auto& st=out.stats;
    const bool filter=arm=="filter" || arm=="hybrid",group=arm=="group" || arm=="hybrid";
    const auto lanes=filter?w.workers:w.workers/2;
    SprCandidates cursor(x.gene);
    st.total_moves=cursor.unrestricted_size().value();
    UndatedDtl model(x.species,x.quality,x.mapping,x.rates);
    SequenceLikelihood ordinary(x.data,x.model,true,true,0,nullptr,w.workers);
    ordinary.set_model_fit_workers(w.workers);
    const auto initial=score_tree(x.gene,ordinary,&model,0.);
    const auto tips=x.mapping.size();
    Ranking ranks(initial,tips<500 && (x.model.states==4 || tips>=250) && w.count>=2048);
    Readout read(x.gene,ordinary,model,ranks,st,initial);
    SprScoringActivity activity;
    SprSequenceLikelihood batch(x.gene,ordinary.compressed_patterns(),x.model,0,lanes,&activity);
    std::optional<Bounds> bounds;
    if(group) bounds.emplace(x,ordinary.compressed_patterns(),w.workers);
    Team team(model,lanes,activity);
    check(cursor.skip_deferred(w.offset)==w.offset,"short initial seek");
    SprCandidates ahead(cursor);
    NodeId previous=SIZE_MAX;
    while(st.tested<w.count) {
        const size_t done=st.tested,start=w.offset+done;
        const size_t n=std::min(w.count-done,done?panel_limit:warmup);
        auto floors=ranks.snapshot();
        std::vector<SprMove> moves;
        std::vector<Row> rows(n);
        check(ahead.append_deferred(n,{},moves)==n,"short panel");
        const auto before=st.group_drop;
        if(bounds) bounds->screen(moves,rows,w.offset,done,floors,st,&ref);
        if(st.group_drop-before<n)
            team.score(cursor,moves,rows,!filter,[&] {
                selected(batch,moves,rows,start,floors,filter,before!=st.group_drop,st);
            },st);
        SprCandidates origin(cursor);
        ++st.panels;
        for(size_t i=0;i<n;++i) {
            check(cursor.next_deferred() && same(cursor.move(),moves[i]),"readout stream mismatch");
            st.cuts+=previous!=moves[i].pruned;
            previous=moves[i].pruned;
            std::optional<Entry> entry;
            if(rows[i].drop==Drop::none) {
                entry=read.accept(cursor,rows[i],start+i);
                ++st.exact;
            } else require_at(done>=warmup && floors.ready() && !explore(start+i,st.total_moves),
                              "dropped protected ordinal",start+i);
            audit_row(x,arm,start+i,ref.at(done+i),origin,rows,i,std::min<size_t>(lanes,n),
                      moves[i],floors,entry?&*entry:nullptr,checks);
            ++st.tested;
        }
    }
    check(activity.peak()<=w.workers && batch.workers_used()<=lanes &&
          checks.scored+st.group_drop==w.count && st.exact+st.seq_drop==checks.scored &&
          (!group || (st.finite && st.grouped==st.finite+st.abstain)),"arm accounting");
    verify_prefixes(ranks,ref,w.offset);
    read.shortlist_recheck(x.gene);
    Digest digest;
    out.shortlist=ranks.finish(digest);
    out.digest=digest.finish();out.trace=ranks.trace.finish();
    out.winner=ranks.winner;out.best=ranks.best;out.incumbent=ranks.incumbent;
    out.improving=ranks.improvements;out.changes=ranks.changes;out.close=ranks.close;
    out.rechecks=ranks.rechecks;out.rank_checks=ranks.rank_checks;out.explored=ranks.exploratory.size();
    return out;
}

// Separate R-only check of production's own contiguous (up to 320k)
// prepare/take path. This does not influence the oracle or any panel.
Checks production(const Input& x,Window w,const Reference& ref) {
    SearchOptions options;
    options.spr_scoring_workers=w.workers;
    UndatedDtl model(x.species,x.quality,x.mapping,x.rates);
    auto team=detail::SprBoundary::make(model,options,0.,x.gene.nodes.size(),w.count);
    SprCandidates cursor(x.gene);
    check(team && cursor.skip_deferred(w.offset)==w.offset,"missing production boundary");
    Checks checks;
    for(size_t i=0;i<w.count;++i) {
        const auto& a=ref[i];
        check(cursor.next() && same(cursor.move(),a.move),"production cursor mismatch");
        if(!team->prepare(cursor,w.count-i)) {
            check(w.count-i<x.gene.nodes.size(),"production boundary stopped early");
            break;
        }
        const auto r=team->take(cursor.move());
        check(r.has_value(),"missing boundary R");
        ++checks.scored;
        if(w.offset+i==watch || !same(a.rec,r->log_likelihood) || !same(a.asc,r->log_ascertainment_correction)) {
            const size_t n=std::min<size_t>(320000,w.count-i+i%320000);
            checks.inspect(x,"boundary",w.offset+i,a,{a.seq,r->log_likelihood,r->log_ascertainment_correction},
                           cursor.view().tree(),((i%320000+1)*4-1)/n,!a.flags);
        }
    }
    checks.report("boundary");
    return checks;
}

// Bounds::screen checks the full oracle twice, including the joint sum.
// Recheck the largest observed alternate R in its actual panel clade too.
// S is bit-identical, so monotonicity of addition also covers the joint.
void extra_bounds(const Input& x,Window w,const Reference& ref,const std::map<size_t,double>& high) {
    if(high.empty()) return;
    Partition layout(x.gene);
    detail::CladeRecBound rec(x.gene,x.species,x.quality,x.mapping,x.rates);
    for(size_t done=0;done<w.count;) {
        const auto n=std::min(w.count-done,done?panel_limit:warmup);
        const auto start=w.offset+done;
        const auto it=high.lower_bound(start);
        if(it!=high.end() && it->first<start+n) {
            std::vector<SprMove> moves;
            for(size_t i=0;i<n;++i) moves.push_back(ref[done+i].move);
            for(const auto& g:layout.groups(moves)) {
                for(auto p=high.lower_bound(start+g.first);p!=high.end() && p->first<start+g.end;++p) {
                    const auto upper=rec.upper(g.cut,g.root);
                    check_upper(p->second,upper,p->first,"alternate_R");
                    if(p->first==watch)
                        std::cout<<"WATCH clade_root="<<g.root<<" R_slack="<<upper-p->second<<'\n';
                }
            }
        }
        done+=n;
    }
}

void controls(const Input& x,const Reference& ref) {
    // Perturb a detached copy of a genuine unflagged row. Exercise the
    // strict exception and reject both multi-ULP and correction drift.
    size_t i=0;
    while(ref.at(i).flags) ++i;
    const auto& a=ref[i];
    SprCandidates cursor(x.gene);
    check(cursor.skip_deferred(i)==i,"control seek");
    const auto next=[](double v){return std::nextafter(v,0.);};
    const auto trial=[&](double r,double asc,bool rejected) {
        Checks checks;
        const Row row{a.seq,r,asc};
        const Entry e{i,a.move,{row.seq,r,asc,row.seq+r}};
        audit_row(x,"synthetic",i,a,cursor,std::span(&row,1),0,1,a.move,{},&e,checks);
        check(checks.strict==1 && checks.clean==1 && checks.fail==size_t(rejected),"drift control");
    };
    trial(next(a.rec),a.asc,false);
    trial(next(next(a.rec)),a.asc,true);
    trial(a.rec,next(a.asc),true);
}

void verify(const Input& x,Window w,bool self) {
    Reference ref;
    Result oracle;
    execute(x,w,"oracle",oracle,&ref,nullptr);
    std::cout<<std::setprecision(17)<<"ORACLE tips="<<x.mapping.size()<<" species="<<x.quality.species.size()
             <<" patterns="<<oracle.stats.patterns<<" legal="<<oracle.stats.total_moves
             <<" offset="<<w.offset<<" count="<<ref.size()<<" cuts="<<oracle.stats.cuts
             <<" near="<<oracle.close<<" rechecks="<<oracle.rechecks<<" rank_checks="<<oracle.rank_checks
             <<" improving="<<oracle.improving<<" changes="<<oracle.changes<<" explore="<<oracle.explored
             <<" retained="<<oracle.shortlist.size()<<" winner="
             <<(oracle.winner?std::to_string(oracle.winner->ordinal):"incumbent")
             <<" best="<<oracle.best<<" digest="<<oracle.digest<<" trace="<<oracle.trace<<std::endl;
    size_t strict=0,fail=0,grouped=0,filtered=0,finite=0;
    std::map<size_t,double> high;
    const auto collect=[&](const Checks& checks) {
        fail+=checks.fail;
        for(auto [id,r]:checks.alternatives) {
            auto p=high.try_emplace(id,r).first;
            p->second=std::max(p->second,r);
        }
    };
    for(std::string_view arm:{"base","group","filter","hybrid"}) {
        Checks checks;
        auto result=live(x,w,arm,ref,checks);
        checks.report(arm);
        strict+=checks.strict;
        collect(checks);
        compare(oracle,result);
        if(arm=="base" && !w.offset && w.count==319000 && same(ref[watch].move,{27,8297}))
            materialized(x,ref,checks.watched);
        const auto& st=result.stats;
        if(arm=="group") { grouped=st.group_drop;finite=st.finite; }
        if(arm=="filter") filtered=st.seq_drop;
        if(arm=="hybrid") check(grouped==st.group_drop && finite==st.finite,"clade decisions changed");
        std::cout<<"ARM name="<<arm<<" tested="<<st.tested<<" panels="<<st.panels
                 <<" groups="<<st.groups<<" finite="<<st.finite<<" abstain="<<st.abstain
                 <<" group_drop="<<st.group_drop<<" seq_drop="<<st.seq_drop<<" exact="<<st.exact;
        if(st.finite) std::cout<<" min_r="<<st.min_r<<" min_s="<<st.min_s;
        std::cout<<" violations=0 false_drops=0 heaps=exact ties=exact winner=exact trace=exact"<<std::endl;
    }
    if(self) check(grouped && filtered>grouped && oracle.explored==4 && oracle.close && oracle.rechecks &&
                   oracle.improving && oracle.winner,"generated coverage");
    if(self) controls(x,ref);
    size_t boundary=0,boundary_diff=0;
    if(oracle.stats.boundary) {
        auto extra=production(x,w,ref);
        collect(extra);
        boundary=extra.scored;
        boundary_diff=extra.strict;
    }
    extra_bounds(x,w,ref,high);
    std::cout<<"SUMMARY arms=4 compared="<<w.count<<" strict="<<(strict || boundary_diff?"FAIL":"PASS")
             <<" raw_failures="<<strict<<" boundary_scored="<<boundary<<" boundary_diff="<<boundary_diff
             <<" scientific="<<(fail?"FAIL":"PASS")<<std::endl;
    check(!fail,"substantive discrepancy");
}
}

int main(int argc,char** argv) try {
    using namespace parity;
    if(argc==2 && std::string_view(argv[1])=="--self-test") {
        check(roundoff(-1.,std::nextafter(-1.,0.)) && !roundoff(-1.,-1.-1.e-12) &&
              !roundoff(NAN,NAN),"roundoff controls");
        for(auto dt:{Datatype::dna,Datatype::aa}) {
            const auto x=fixture(dt);
            verify(x,{0,SprCandidates(x.gene).unrestricted_size().value(),8},true);
        }
        std::cout<<"self-test passed\n";
        return 0;
    }
    check(argc==7 && std::string_view(argv[5])=="verify" && number(argv[6])==8,
          "usage: probe --self-test | DIR dna|aa OFFSET COUNT verify 8");
    const std::string_view dt=argv[2];
    check(dt=="dna" || dt=="aa","expected dna or aa");
    verify(load(argv[1],dt),{number(argv[3]),number(argv[4]),8},false);
    return 0;
} catch(const aioi::Error& e) {
    std::cerr<<"probe: aioi error ("<<static_cast<int>(e.code())<<")\n";
    return 1;
} catch(const std::exception& e) {
    std::cerr<<"probe: "<<e.what()<<'\n';
    return 1;
}
