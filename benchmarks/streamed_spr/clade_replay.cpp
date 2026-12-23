// Opt-in only. Build this translation unit alone, linked to aioi_core.
// Reuse the integrated input, partition, cutoffs, ranking, numerical rechecks,
// fixture, comparisons and digests without changing the original executable.
#define main clade_joint_main
#include "clade_joint.cpp"
#undef main
#include <cstdlib>
#include <deque>

namespace replay {
using namespace joint_probe;

constexpr std::array<std::string_view,5> cases{
    "shared","r_changed","s_changed","both_changed","fitted"};

struct Fitted {
    size_t ordinal;
    SprMove move;
    Tree tree;
};

// Every shared object is constructed const. The owned Input pins both ordered
// trees, labels, lengths, mapping, detection and all alignment/pattern inputs.
// Origin, conditioning, eta, prior, scorer, radius and rank rules are fixed.
// Changing even one of those contracts would require a new generation.
struct Generation {
    std::shared_ptr<const Input> source;
    std::shared_ptr<const DtlParameters> rates;
    std::shared_ptr<const Substitution> model;
    Window w;
    std::shared_ptr<const Fitted> fitted;

    bool exception(size_t id) const { return fitted && fitted->ordinal==id; }
};

struct Match { bool r,s; };
Match compatible(const Generation& a,const Generation& b) {
    const bool common=a.source==b.source && a.fitted==b.fitted &&
        a.w.offset==b.w.offset && a.w.count==b.w.count && a.w.workers==b.w.workers &&
        std::fegetround()==FE_TONEAREST;
    return {common && a.rates==b.rates,common && a.model==b.model};
}

Generation initial(std::shared_ptr<const Input> x,Window w) {
    return {x,std::make_shared<const DtlParameters>(x->rates),
              std::make_shared<const Substitution>(x->model),w,{}};
}

Generation changed(Generation g,std::string_view scenario) {
    if(scenario=="r_changed" || scenario=="both_changed")
        g.rates=std::make_shared<const DtlParameters>(.25,0.,.15);
    if(scenario=="s_changed" || scenario=="both_changed") {
        SubstitutionParameters p;
        p.free_rate_rates={.7,.9,1.1,1.3};
        p.free_rate_weights={.1,.4,.4,.1};
        const auto dt=g.source->data.datatype;
        const auto spec=parse_model(dt==Datatype::dna?"GTR+R4":"LG+R4",dt);
        g.model=std::make_shared<const Substitution>(make_substitution(spec,dt,p));
    }
    if(scenario=="fitted") {
        // Model a stored refinement, including the difficult case of a
        // non-exploratory position *after* the exact seed. Never feed this
        // score to the inherited screen. The exception set changes identity.
        const size_t id=g.w.offset+std::min(g.w.count-1,warmup+37);
        SprCandidates cursor(g.source->gene);
        check(cursor.skip_deferred(id)==id && cursor.next(),"missing fitted move");
        Fitted fit{id,cursor.move(),cursor.tree()};
        auto& length=fit.tree.nodes.at(fit.move.pruned).length;
        const double old=length.value_or(.1);
        length=old>.001?.5*old:.003;
        check(std::isfinite(*length) && *length!=old,"invalid fitted edge");
        g.fitted=std::make_shared<const Fitted>(std::move(fit));
    }
    return g;
}

struct Maximum {
    double r=-INFINITY,s=-INFINITY;
    void include(double rec,double seq) {
        check(std::isfinite(rec) && std::isfinite(seq),"missing maximum contribution");
        r=std::max(r,rec);
        s=std::max(s,seq);
    }
};
struct Stored {
    size_t first,end;
    SprMove clade;
    Maximum upper;
    bool matches(size_t start,Group g) const {
        return first==start+g.first && end==start+g.end && same(clade,{g.cut,g.root});
    }
};

// No entry per singleton or per warmup position. The cap is on payload.
// Regenerating the same complete clade from the pinned postorder verifies
// every member via Partition::groups, including holes and panel boundaries.
struct Cache {
    static constexpr size_t capacity=(256u<<20)/sizeof(Stored);
    Generation owner;
    std::deque<Stored> records;
};
struct Counters {
    size_t hits_r=0,hits_s=0,miss_r=0,miss_s=0,certified=0,stored=0,overflow=0;
    size_t queries=0,fitted=0,checked=0,shadow_drops=0;
    bool stale_rank=false;
    double recording=0,lookup=0;
};

struct Pass {
    Result result;
    Counters c;
    std::string topology,fit_digest;
};

// Independent scoring state even in verify. The only inputs retained between
// scans are const owners and (in trial) the bounded deque above.
struct Scan {
    const Generation& g;
    const Tree& gene;
    Pass& out;
    Stats& st;
    SprCandidates cursor;
    UndatedDtl dtl;
    SequenceLikelihood ordinary;
    JointScore source;
    Ranking ranks;
    Readout read;
    SprScoringActivity activity;
    SprSequenceLikelihood batch;
    Digest fits;

    static JointScore incumbent(const Generation& g,SequenceLikelihood& seq,UndatedDtl& model) {
        seq.set_model_fit_workers(g.w.workers);
        auto score=score_tree(g.source->gene,seq,&model,0.);
        check(std::isfinite(score.objective),"invalid incumbent");
        return score;
    }
    explicit Scan(const Generation& gen,Pass& p):
        g(gen),gene(g.source->gene),out(p),st(out.result.stats),cursor(gene),
        dtl(g.source->species,g.source->quality,g.source->mapping,*g.rates),
        ordinary(g.source->data,*g.model,true,true,0,nullptr,g.w.workers),
        source(incumbent(g,ordinary,dtl)),
        ranks(source,g.source->mapping.size()<500 &&
              (g.model->states==4 || g.source->mapping.size()>=250) &&
              g.w.workers>=4 && g.w.count>=2048),
        read(gene,ordinary,dtl,ranks,st,source),
        batch(gene,ordinary.compressed_patterns(),*g.model,0,g.w.workers,&activity) {
        st.total_moves=cursor.unrestricted_size().value_or(0);
        check(g.w.count && g.w.offset<st.total_moves && g.w.count<=st.total_moves-g.w.offset,
              "window outside unrestricted stream");
        check(cursor.skip_deferred(g.w.offset)==g.w.offset,"short initial seek");
        st.patterns=ordinary.pattern_count();
    }

    Entry accept(Row& row,size_t id) {
        if(!g.exception(id)) return read.accept(cursor,row,id);
        const auto& fit=*g.fitted;
        require_at(same(cursor.move(),fit.move) && row.drop==Drop::none,"fitted move lost",id);
        const auto score=score_tree(fit.tree,ordinary,&dtl,0.);
        require_at(std::isfinite(score.objective) && std::isfinite(score.ascertainment_correction),
                   "invalid stored tree score",id);
        row={score.sequence,score.reconciliation,score.ascertainment_correction};
        Entry e{id,fit.move,score};
        if(explore(id,st.total_moves)) e.flags|=exploration;
        ranks.add(e,row.seq,row.rec);
        fits.add(e);
        ++out.c.fitted;
        return e;
    }

    void finish() {
        // A fitted score is already ordinary. Don't let the small-workspace
        // tie replay substitute the inherited tree for this stored tree.
        std::optional<Entry> fit;
        if(ranks.small && g.fitted) {
            auto& kept=ranks.small_retained;
            auto it=std::ranges::find(kept,g.fitted->ordinal,&Entry::ordinal);
            if(it!=kept.end()) {
                fit=*it;
                kept.erase(it);
            }
        }
        read.shortlist_recheck(gene);
        if(fit) {
            insert(ranks.heaps,*fit);
            if(fit->flags&exploration) {
                ranks.exploratory.push_back(*fit);
                std::ranges::sort(ranks.exploratory,{},&Entry::ordinal);
            }
        }
        auto& r=out.result;
        Digest ranking;
        r.shortlist=ranks.finish(ranking);
        r.winner=ranks.winner;
        r.digest=ranking.finish();
        r.trace=ranks.trace.finish();
        r.close=ranks.close;
        r.rechecks=ranks.rechecks;
        r.rank_checks=ranks.rank_checks;
        r.changes=ranks.changes;
        r.improving=ranks.improvements;
        r.explored=ranks.exploratory.size();
        r.incumbent=ranks.incumbent;
        r.best=ranks.best;
        st.active=activity.peak();
        st.seq_workers=batch.workers_used();
        check(st.active<=g.w.workers && st.seq_workers<=g.w.workers,"worker cap exceeded");
        check(st.tested==g.w.count && st.rec_exact==st.exact &&
              st.exact+st.seq_drop+st.group_drop==st.tested &&
              out.c.fitted==size_t(bool(g.fitted)),"logical charge mismatch");
        if(g.w.offset+g.w.count==st.total_moves) check(!cursor.next(),"unconsumed legal move");

        Tree winner=gene;
        if(r.winner) {
            if(g.exception(r.winner->ordinal)) winner=g.fitted->tree;
            else apply_spr(winner,r.winner->move);
        }
        out.topology=canonical_newick(winner,false);
        out.fit_digest=fits.finish();
    }
};

void equivalent(const Pass& a,const Pass& b) {
    compare(a.result,b.result);
    check(a.result.stats.tested==b.result.stats.tested &&
          a.result.stats.neutral==b.result.stats.neutral && a.topology==b.topology &&
          a.c.fitted==b.c.fitted && a.fit_digest==b.fit_digest,"scan result mismatch");
}

// An ordinary next() walk with an unfiltered, dense scorer and owner-side
// reconciliation. Keep one panel for audit, not the whole neighborhood.
// For each criterion independently partial-sort its union with the previous
// top k. A candidate outside that earlier top k can never enter later.
struct Oracle {
    Pass expected;
    Scan scan;
    Reference ref;
    Heaps sorted,shadow;
    std::optional<Tree> winner;
    NodeId previous=SIZE_MAX;

    explicit Oracle(const Generation& g):scan(g,expected) {}
    void panel(size_t start,size_t count) {
        auto& q=scan;
        ref.clear();
        ref.reserve(count);
        for(size_t i=0;i<count;++i) {
            const size_t id=start+i;
            check(q.cursor.next(),"short oracle stream");
            const auto m=q.cursor.move();
            q.st.cuts+=previous!=m.pruned;
            previous=m.pruned;
            Row row;
            if(!q.g.exception(id)) {
                const auto s=q.batch.score(m.pruned,m.target,q.g.w.count-q.st.tested);
                require_at(s.has_value(),"oracle sequence failed",id);
                const auto r=q.dtl.evaluate(q.cursor.view(),0.);
                row={*s,r.log_likelihood,r.log_ascertainment_correction};
            }
            const auto e=q.accept(row,id);
            if(e.flags&new_best) winner=q.g.exception(id)?q.g.fitted->tree:q.cursor.tree();
            ref.push_back({m,row.seq,row.rec,row.asc,e.score.sequence,e.score.reconciliation,e.flags});
            ++q.st.tested;
            ++q.st.exact;
            ++q.st.rec_exact;
        }
        for(unsigned k=0;k<3;++k) {
            auto& prefix=sorted[k];
            for(size_t i=0;i<count;++i) prefix.push_back(entry(start,i));
            const size_t n=std::min(limits[k],prefix.size());
            std::partial_sort(prefix.begin(),prefix.begin()+n,prefix.end(),[k](const Entry& a,const Entry& b) {
                return detail::candidate_score_precedes(a.score,a.ordinal,b.score,b.ordinal,k);
            });
            prefix.resize(n);
            check(n==q.ranks.heaps[k].size(),"oracle heap size");
            for(const auto& e:prefix)
                require_at(std::ranges::any_of(q.ranks.heaps[k],[&](const Entry& a){return same_entry(a,e);}),
                           "oracle prefix mismatch",e.ordinal);
        }
    }
    Entry entry(size_t start,size_t i) const {
        const auto& a=ref.at(i);
        return {start+i,a.move,{a.final_seq,a.final_rec,a.asc,a.final_seq+a.final_rec},a.flags};
    }
    void finish(Pass& actual) {
        for(unsigned k=0;k<3;++k)
            for(const auto& e:sorted[k])
                if(std::ranges::none_of(shadow[k],[&](const Entry& a){return same_entry(a,e);}))
                    actual.c.stale_rank=true;
        scan.finish();
        equivalent(expected,actual);
        check(canonical_newick(winner?*winner:scan.gene,false)==actual.topology,
              "winner did not materialize to oracle topology");
    }
};

// Screen with the clade_search R ceiling and native S filter. Unlike an
// exact-R-first baseline, only survivors need ordinary reconciliation.
// Replaying an R ceiling alone can avoid a bound query. Replaying S with
// either a cached or a new R ceiling can bypass the sequence scorer too.
struct Screen {
    Scan& q;
    Partition layout;
    std::optional<detail::CladeRecBound> bound;
    Cache* recording;
    const Cache* prior;
    Match match;
    size_t next=0;

    explicit Screen(Scan& scan,Cache* store,const Cache* replay):
        q(scan),layout(q.gene),recording(store),prior(replay),
        match(prior?compatible(prior->owner,q.g):Match{}) {}

    double query(SprMove m) {
        if(!bound) {
            const auto& x=*q.g.source;
            bound.emplace(x.gene,x.species,x.quality,x.mapping,*q.g.rates);
        }
        ++q.out.c.queries;
        const auto upper=bound->upper(m.pruned,m.target);
        check(std::isfinite(upper) || upper==INFINITY,"invalid R ceiling");
        return upper;
    }

    static void audit_maximum(const Reference& ref,Group g,Maximum m,size_t start) {
        for(size_t i=g.first;i<g.end;++i) {
            const auto& a=ref.at(i);
            check_upper(a.rec,m.r,start+i,"max_R");
            check_upper(a.seq,m.s,start+i,"max_S");
            check_upper(a.final_rec,m.r,start+i,"rechecked_R");
            check_upper(a.final_seq,m.s,start+i,"rechecked_S");
        }
    }

    // For a missing position the R ceiling authorized the floor and the
    // native site-block certificate says S is strictly below that floor.
    // The least upper bound on binary64 values below f is its predecessor.
    void record(size_t start,const std::vector<Group>& groups,std::span<const Row> rows,
                std::span<const double> upper,const Oracle* audit) {
        if(!recording) return;
        const auto mark=Clock::now();
        auto& c=q.out.c;
        for(auto g:groups) {
            if(recording->records.size()>=Cache::capacity) { ++c.overflow; continue; }
            Maximum m;
            for(size_t i=g.first;i<g.end;++i) {
                const auto& row=rows[i];
                if(row.drop==Drop::none) m.include(row.rec,row.seq);
                else {
                    require_at(row.drop==Drop::sequence && std::isfinite(row.floor),
                               "uncertified omission",start+i);
                    m.include(upper[i],std::nextafter(row.floor,-INFINITY));
                    ++c.certified;
                }
            }
            if(audit) audit_maximum(audit->ref,g,m,start);
            recording->records.push_back({start+g.first,start+g.end,{g.cut,g.root},m});
            ++c.stored;
        }
        c.recording+=elapsed(mark);
    }

    void filter(size_t start,std::span<const SprMove> moves,std::span<Row> rows,
                std::span<double> upper,Cutoffs f,const std::vector<Group>& groups,
                Oracle* audit,std::vector<bool>& stale) {
        auto& st=q.st;
        auto& c=q.out.c;
        const auto mark=Clock::now();
        const auto before=st.groups_skipped;
        for(auto g:groups) {
            const auto n=g.end-g.first;
            ++st.groups;
            st.grouped+=n;
            bool required=false;
            for(size_t i=g.first;i<g.end;++i)
                required|=explore(start+i,st.total_moves) || q.g.exception(start+i);
            st.protected_groups+=required;
            const Stored* old=nullptr;
            if(prior) {
                if(next<prior->records.size()) {
                    const auto& record=prior->records[next];
                    if(record.matches(start,g)) old=&record;
                }
                ++next;
                (old && match.r?c.hits_r:c.miss_r)++;
                (old && match.s?c.hits_s:c.miss_s)++;
            }
            const double r=old && match.r?old->upper.r:query({g.cut,g.root});
            const double s=old && match.s?old->upper.s:INFINITY;
            if(audit) {
                for(size_t i=g.first;i<g.end;++i) if(!q.g.exception(start+i)) {
                    check_upper(audit->ref.at(i).rec,r,start+i,"active_R");
                    check_upper(audit->ref.at(i).seq,s,start+i,"active_S");
                }
                // Negative control only. Test the actual old maxima under
                // the new cutoffs offline, never as a live pruning rule.
                if(old && !required && !q.g.fitted && (!match.r || !match.s) &&
                   f.loses(old->upper.r,old->upper.s)) {
                    std::fill(stale.begin()+g.first,stale.begin()+g.end,true);
                    c.shadow_drops+=n;
                }
            }
            const bool drop=!required && f.loses(r,s);
            if(drop) {
                ++st.groups_skipped;
                st.group_drop+=n;
            }
            for(size_t i=g.first;i<g.end;++i) {
                upper[i]=r;
                if(drop) rows[i].drop=Drop::group;
            }
        }
        // Incomplete or singleton clades never occupy replay space. Like
        // clade_search, try eligible pendant edges, leave other holes open.
        std::vector<SprMove> selected;
        std::vector<double> floors;
        floors.reserve(moves.size());
        const bool sparse=st.groups_skipped!=before;
        if(sparse) selected.reserve(moves.size());
        for(size_t i=0;i<moves.size();++i) {
            auto& row=rows[i];
            if(row.drop==Drop::group) continue;
            if(sparse) selected.push_back(moves[i]);
            if(std::isnan(upper[i])) {
                upper[i]=q.gene.nodes[moves[i].target].leaf()?query(moves[i]):INFINITY;
                if(audit && !q.g.exception(start+i))
                    check_upper(audit->ref.at(i).rec,upper[i],start+i,"single_R");
            }
            row.floor=f.floor(upper[i],explore(start+i,st.total_moves) || q.g.exception(start+i));
            floors.push_back(row.floor);
        }
        c.lookup+=elapsed(mark);
        if(floors.empty()) return;
        const auto panel=sparse?std::span<const SprMove>(selected):moves;
        const auto scores=q.batch.filter(panel,floors);
        check(scores && scores->size()==panel.size(),"short filtered batch");
        size_t j=0;
        for(auto& row:rows) if(row.drop!=Drop::group) {
            if(const auto& score=(*scores)[j++]) row.seq=*score;
            else {
                check(std::isfinite(row.floor),"dropped open floor");
                row.drop=Drop::sequence;
                ++st.seq_drop;
            }
        }
        check(j==panel.size(),"short filtered readout");
    }
};

void walk(Scan& q,Cache* store,const Cache* prior,Oracle* audit) {
    const Window w=q.g.w;
    auto& st=q.st;
    auto& c=q.out.c;
    Screen screen(q,store,prior);
    SprCandidates ahead(q.cursor);
    NodeId previous=SIZE_MAX;
    while(st.tested<w.count) {
        const size_t start=w.offset+st.tested;
        const size_t n=std::min(w.count-st.tested,st.tested?panel_limit:warmup);
        const auto f=q.ranks.snapshot();
        ++st.panels;
        if(audit) audit->panel(start,n);
        std::vector<SprMove> moves;
        std::vector<Row> rows(n);
        std::vector<Group> groups;
        std::vector<double> upper;
        std::vector<bool> stale(audit?n:0);
        check(ahead.append_deferred(n,{},moves)==n,"short legal stream");
        if(!f.ready()) {
            check(!st.tested,"lost finite rank prefix");
            selected(q.batch,moves,rows,start,f,false,false,st);
        } else {
            groups=screen.layout.groups(moves);
            upper.assign(n,NAN);
            screen.filter(start,moves,rows,upper,f,groups,audit,stale);
        }
        for(size_t i=0;i<n;++i) {
            const size_t id=start+i;
            const auto m=moves[i];
            require_at(q.cursor.next_deferred() && same(q.cursor.move(),m),"readout endpoint mismatch",id);
            st.cuts+=previous!=m.pruned;
            previous=m.pruned;
            auto& row=rows[i];
            std::optional<Entry> exact;
            if(row.drop==Drop::none) {
                if(!q.g.exception(id)) {
                    const auto r=q.dtl.evaluate(q.cursor.view(),0.);
                    row.rec=r.log_likelihood;
                    row.asc=r.log_ascertainment_correction;
                    if(f.ready()) check_upper(row.rec,upper[i],id,"survivor_R");
                }
                exact=q.accept(row,id);
                ++st.exact;
                ++st.rec_exact;
            } else {
                require_at(f.ready() && st.tested>=warmup && !explore(id,st.total_moves) &&
                           !q.g.exception(id),"protected ordinal screened",id);
            }
            if(audit) {
                const auto& a=audit->ref.at(i);
                if(exact) compare_position(a,row,m,id,f,&*exact);
                else {
                    require_at(same(m,a.move) && !a.flags && f.loses(a.rec,a.seq) &&
                               (row.drop==Drop::group || a.seq<row.floor),"false drop",id);
                    ++c.checked;
                }
                if(!stale[i]) insert(audit->shadow,audit->entry(start,i));
                ++st.matched;
            }
            // Record both sides of an ordered ordinary recheck. Compact tie
            // refinement happens later and never sets a screening threshold.
            if(store && exact && (exact->flags&rechecked)) {
                row.rec=std::max(row.rec,exact->score.reconciliation);
                row.seq=std::max(row.seq,exact->score.sequence);
            }
            ++st.tested;
        }
        screen.record(start,groups,rows,upper,audit);
    }
    if(store) check(c.stored+c.overflow==st.groups,"cache accounting mismatch");
    if(prior)
        check(c.hits_r+c.miss_r==st.groups && c.hits_s+c.miss_s==st.groups,
              "lookup accounting mismatch");
    q.finish();
    if(audit) {
        check(st.matched==st.tested && c.checked==st.seq_drop+st.group_drop,"incomplete audit");
        audit->finish(q.out);
    }
}

struct Pair {
    Pass first,second;
    double first_s=0,second_s=0,total=0,cpu=0;
    size_t rss=0;
};

void execute_pass(const Generation& g,Pass& p,Cache* store,const Cache* replay,bool verify) {
    check(std::fegetround()==FE_TONEAREST,"unsupported rounding");
    std::optional<Oracle> oracle;
    if(verify) oracle.emplace(g);
    Scan scan(g,p);
    walk(scan,store,replay,oracle?&*oracle:nullptr);
}

template<class Loader>
Pair run_pair(Loader load_input,Window w,std::string_view scenario,bool trial,bool verify) {
    Pair pair;
    const auto start=Clock::now();
    const double cpu=process_cpu_seconds();
    {
        const auto first=initial(std::make_shared<const Input>(load_input()),w);
        std::optional<Cache> cache;
        if(trial) cache.emplace(Cache{first,{}});
        execute_pass(first,pair.first,trial?&*cache:nullptr,nullptr,verify);
        pair.first_s=elapsed(start);
        const auto second=changed(first,scenario);
        execute_pass(second,pair.second,nullptr,trial?&*cache:nullptr,verify);
    }
    pair.total=elapsed(start);
    pair.second_s=pair.total-pair.first_s;
    pair.cpu=process_cpu_seconds()-cpu;
    pair.rss=process_peak_bytes();
    if(scenario=="shared") equivalent(pair.first,pair.second);
    if(trial) {
        const auto& c=pair.second.c;
        const bool same_r=scenario=="shared" || scenario=="s_changed";
        const bool same_s=scenario=="shared" || scenario=="r_changed";
        check(c.hits_r==(same_r?pair.first.c.stored:0) &&
              c.hits_s==(same_s?pair.first.c.stored:0),"generation reuse mismatch");
    }
    return pair;
}

std::string science(const Pair& p,Window w) {
    Digest d;
    d.word(w.offset);
    d.word(w.count);
    std::string transcript;
    for(const auto* pass:{&p.first,&p.second}) {
        const auto& r=pass->result;
        d.word(r.stats.tested);
        d.word(r.stats.total_moves);
        d.word(r.stats.cuts);
        d.word(r.stats.neutral);
        d.word(r.explored);
        d.word(r.rechecks);
        d.word(r.rank_checks);
        d.word(r.improving);
        d.word(r.changes);
        d.word(r.close);
        d.word(pass->c.fitted);
        d.number(r.incumbent);
        d.number(r.best);
        d.word(r.winner.has_value());
        if(r.winner) d.add(*r.winner);
        transcript+=r.digest+r.trace+pass->fit_digest+sha256(pass->topology);
    }
    return sha256(d.finish()+transcript);
}

void report(const Pair& p,Window w,std::string_view dt,std::string_view scenario,bool trial,bool verify) {
    const auto& a=p.first;
    const auto& b=p.second;
    const auto& r=b.result;
    const auto& s=r.stats;
    const auto& c=b.c;
    std::cout<<"arm="<<(trial?"trial":"base")<<" scenario="<<scenario<<" alphabet="<<dt
        <<" verify="<<verify<<" workers="<<w.workers<<" offset="<<w.offset
        <<" stop="<<(w.offset+w.count==s.total_moves?"end":"count")<<" legal="<<s.total_moves
        <<" tested="<<s.tested<<" charged="<<a.result.stats.tested+s.tested
        <<" panels="<<s.panels<<" exact1="<<a.result.stats.exact<<" exact2="<<s.exact
        <<" seq_drop1="<<a.result.stats.seq_drop<<" seq_drop2="<<s.seq_drop
        <<" group_drop="<<s.group_drop<<" groups="<<s.groups<<" stored="<<a.c.stored
        <<" overflow="<<a.c.overflow<<" certified="<<a.c.certified
        <<" hit_r="<<c.hits_r<<" miss_r="<<c.miss_r<<" hit_s="<<c.hits_s<<" miss_s="<<c.miss_s
        <<" bytes="<<a.c.stored*sizeof(Stored)<<" queries="<<c.queries<<" audited_drops="<<a.c.checked+c.checked
        <<" stale_rank="<<c.stale_rank<<" fitted="<<c.fitted<<" explore="<<r.explored
        <<" near="<<r.close<<" improvements="<<r.improving<<" rechecks="<<r.rechecks<<" tie_checks="<<r.rank_checks<<" retained="<<r.shortlist.size()
        <<" winner="<<(r.winner?std::to_string(r.winner->ordinal):"incumbent")
        <<std::setprecision(17)<<" best="<<r.best<<std::setprecision(8)
        <<" record_s="<<a.c.recording<<" screen_s="<<c.lookup
        <<" first_s="<<p.first_s<<" second_s="<<p.second_s<<" total="<<p.total<<" cpu_s="<<p.cpu
        <<" peak_mib="<<double(p.rss)/1048576.<<" sha256="<<science(p,w)<<std::endl;
}

template<class Loader>
size_t verify_all(Loader loader,Window w,std::string_view dt,bool self) {
    size_t compared=0;
    for(auto scenario:cases) {
        const auto base=run_pair(loader,w,scenario,false,true);
        const auto trial=run_pair(loader,w,scenario,true,true);
        equivalent(base.first,trial.first);
        equivalent(base.second,trial.second);
        check(science(base,w)==science(trial,w),"paired science mismatch");
        const auto& c=trial.second.c;
        if(self) {
            const auto& r=trial.first.result;
            check(r.explored==4 && r.rechecks && r.improving && r.winner &&
                  trial.first.c.stored && trial.first.c.certified,"missing generated coverage");
            if(scenario=="shared")
                check(trial.second.result.stats.group_drop && c.hits_r && c.hits_s &&
                      !c.stale_rank,"no shared exclusions");
            if(scenario=="fitted") check(c.fitted==1 && trial.second.fit_digest!=trial.first.fit_digest,
                                        "stored score missing");
        }
        report(base,w,dt,scenario,false,true);
        report(trial,w,dt,scenario,true,true);
        compared+=base.first.result.stats.matched+base.second.result.stats.matched+
                  trial.first.result.stats.matched+trial.second.result.stats.matched;
    }
    return compared;
}

// Force an adverse old generation, then compare with the correct regenerated
// ranks. The shadow in Oracle never affects either live score or cutoff.
size_t stale_control(Window w) {
    constexpr auto dt=Datatype::dna;
    auto x=fixture(dt);
    SubstitutionParameters p;
    p.free_rate_rates={.001,.002,.003,10.};
    p.free_rate_weights={.3,.3,.399,.001};
    x.model=make_substitution(parse_model(dt==Datatype::dna?"GTR+R4":"LG+R4",dt),dt,p);
    x.rates={.001,0.,.5};
    const auto old=initial(std::make_shared<const Input>(std::move(x)),w);
    Cache cache{old,{}};
    Pass first;
    execute_pass(old,first,&cache,nullptr,true);
    for(auto name:{"r_changed","s_changed","both_changed"}) {
        const auto fresh=changed(old,name);
        Pass pass;
        execute_pass(fresh,pass,nullptr,&cache,true);
        check(pass.c.stale_rank && pass.c.shadow_drops,"missing stale rank counterexample");
    }
    // Exercise the small-workspace replay of a materialized exploratory
    // move at the end of a nonzero window, including de-duplication.
    const size_t last=3*w.count/4;
    const Window tail{last-warmup-37,warmup+38,w.workers};
    const auto result=run_pair([=]{return fixture(dt);},tail,"fitted",true,true);
    check(std::ranges::any_of(result.second.result.shortlist,[&](const Entry& e) {
        return e.ordinal==last && (e.flags&exploration) && !(e.flags&rank_check);
    }),"materialized exploration lost on tie replay");
    return 4*w.count+2*tail.count;
}

void guard_tests() {
    const Cutoffs f{-12.,-8.,-3.};
    check(f.loses(-5.,-10.) && !f.loses(-3.-near_band,-10.) &&
          !f.loses(-5.,-8.-margin) && !f.loses(-3.5,-8.5-margin) &&
          !f.loses(INFINITY,-10.) && !f.loses(-5.,NAN) &&
          f.floor(-5.,true)==-INFINITY && f.floor(-3.-near_band,false)==-INFINITY &&
          Cutoffs{}.floor(-5.,false)==-INFINITY,"cutoff guards");
    const auto a=initial(std::make_shared<const Input>(fixture(Datatype::dna)),{0,5000,8});
    auto reject=[&](const Generation& b) {
        const auto m=compatible(a,b);
        check(!m.r && !m.s,"accepted different input generation");
    };
    auto b=a;
    ++b.w.offset; reject(b);
    b=a; --b.w.count; reject(b);
    b=a; --b.w.workers; reject(b);
    reject(changed(a,"fitted"));
    reject(changed(a,"both_changed"));
    auto another=[&](auto edit) {
        auto copy=*a.source;
        edit(copy);
        auto fresh=a;
        fresh.source=std::make_shared<const Input>(std::move(copy));
        reject(fresh);
    };
    another([](Input&){});
    another([](Input& x){x.gene.nodes[0].length=.91;});
    another([](Input& x){std::ranges::reverse(x.gene.nodes[x.gene.root].children);});
    another([](Input& x){std::swap(x.mapping.at("g1"),x.mapping.at("g37"));});
    another([](Input& x){x.data.masks.at("g1").at(0)^=1;});
    another([](Input& x){x.quality.species.begin()->second.detection=.9;});
    const Stored record{8,11,{42,2},{-6.,-9.}};
    check(record.matches(3,{5,8,42,2}) && !record.matches(4,{5,8,42,2}) &&
          !record.matches(3,{5,7,42,2}) && !record.matches(3,{5,8,42,1}) &&
          !record.matches(3,{5,8,43,2}),"membership guard");
    Maximum m;
    m.include(-10.,-20.);
    m.include(-5.,-22.);
    m.include(-12.,-7.);
    check(m.r==-5. && m.s==-7. && !f.loses(m.r,m.s),"survivor-only bound");
    bool failed=false;
    try {m.include(-4.,NAN);} catch(const std::runtime_error&) {failed=true;}
    check(failed,"nonfinite certificate accepted");
}

void audit_line(size_t n) {
    check(n>0,"empty audit");
    std::cout<<"AUDIT compared="<<n<<" violations=0\n";
}

int driver(int argc,char** argv) {
    if(argc==2 && std::string_view(argv[1])=="--self-test") {
        guard_tests();
        size_t count=0;
        for(auto dt:{Datatype::dna,Datatype::aa}) {
            const auto make=[dt]{return fixture(dt);};
            const auto n=SprCandidates(make().gene).unrestricted_size().value();
            if(dt==Datatype::dna) count+=stale_control({0,n,8});
            count+=verify_all(make,{0,n,8},dt==Datatype::dna?"dna":"aa",true);
        }
        audit_line(count);
        return 0;
    }
    check(argc==6 || argc==7,
          "usage: probe --self-test | DIR dna|aa OFFSET COUNT verify|base|trial [WORKERS]");
    const std::string_view dt=argv[2],mode=argv[5];
    check(dt=="dna" || dt=="aa","expected dna or aa");
    check(mode=="verify" || mode=="base" || mode=="trial","unknown mode");
    const auto workers=argc==7?number(argv[6]):8;
    check(workers>=1 && workers<=8,"expected 1 to 8 workers");
    const Window w{number(argv[3]),number(argv[4]),static_cast<unsigned>(workers)};
    check(w.count,"empty window");
    const auto loader=[&]{return load(argv[1],dt);};
    if(mode=="verify") audit_line(verify_all(loader,w,dt,false));
    else {
        const char* test=std::getenv("AIOI_TEST_REPLAY_SCENARIO");
        const std::string_view scenario=test?test:"shared";
        check(std::ranges::find(cases,scenario)!=cases.end(),"invalid timing scenario");
        const bool trial=mode=="trial";
        report(run_pair(loader,w,scenario,trial,false),w,dt,scenario,trial,false);
    }
    return 0;
}
} // namespace replay

int main(int argc,char** argv) try {
    return replay::driver(argc,argv);
} catch(const aioi::Error& e) {
    std::cerr<<"probe: aioi input or evaluation error ("<<static_cast<int>(e.code())<<")\n";
    return static_cast<int>(e.code());
} catch(const std::exception& e) {
    std::cerr<<"probe: "<<e.what()<<'\n';
    return 1;
}
