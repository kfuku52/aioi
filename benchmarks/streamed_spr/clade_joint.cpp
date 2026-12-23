// Standalone Release probe. See docs/validation/clade_joint-20261223.md.
#include "clade_joint.hpp"
#include "clade_rec.hpp"
#include "clade_seq.hpp"
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/detail/spr_likelihood.hpp"
#include "aioi/detail/zero_length_spr.hpp"
#include "aioi/memory.hpp"
#include <charconv>
#include <chrono>
#include <future>
#include <iomanip>
#include <iostream>
#include <random>
#include <ranges>

namespace joint_probe {
using Clock=std::chrono::steady_clock;
using detail::process_cpu_seconds;
using detail::SprScoringActivity;
using detail::SprSequenceLikelihood;

double elapsed(Clock::time_point start) {
    return std::chrono::duration<double>(Clock::now()-start).count();
}
struct Input {
    Tree gene,species;
    Alignment data;
    std::map<std::string,std::string> mapping;
    QualityResult quality;
    Substitution model;
    DtlParameters rates;
    void prepare() {
        for(const auto& label:species.leaf_labels()) quality.species[label].detection=1.;
        const auto tips=gene.leaf_labels();
        check(!gene.unrooted && !species.unrooted && tips.size()==mapping.size() &&
              tips.size()==data.masks.size(),"invalid source layout");
        for(const auto& name:tips)
            check(data.masks.contains(name) && mapping.contains(name) &&
                  quality.species.contains(mapping.at(name)),"input labels disagree");
        const bool dna=data.datatype==Datatype::dna;
        rates=dna?DtlParameters{1.84687,0,1.1681}:DtlParameters{2.20077,0,1.564};
        model=make_substitution(parse_model(dna?"GTR+R4":"LG+R4",data.datatype),data.datatype);
    }
};

Input load(const std::filesystem::path& dir,std::string_view dt) {
    Input x;
    x.gene=parse_newick(read_text(dir/"start.nwk"),false);
    x.species=parse_newick(read_text(dir/"species.nwk"),true);
    x.mapping=parse_mapping(read_text(dir/"mapping.tsv"));
    x.data=parse_fasta(read_text(dir/"alignment.fa"),std::string(dt));
    x.prepare();
    return x;
}

struct Window {size_t offset,count; unsigned workers;};
struct Stats {
    size_t tested=0,matched=0,panels=0,cuts=0,groups=0,grouped=0,max_group=0;
    size_t r_pass=0,s_pass=0,j_pass=0,protected_groups=0,finite=0,abstain=0;
    size_t groups_skipped=0,rec_protected=0;
    size_t group_drop=0,seq_drop=0,eligible=0,exact=0,rec_exact=0;
    size_t zero_edges=0,neutral=0,patterns=0,total_moves=0;
    unsigned active=0,seq_workers=0,rec_workers=0;
    bool boundary=false;
    double init=0,seek=0,r_setup=0,s_setup=0,query=0,stream=0,rec=0,seq=0;
    double readout=0,recheck=0,search=0,wall=0,cpu=0,load=0;
    double max_r=0,max_s=0,max_joint=0,min_r=INFINITY,min_s=INFINITY;
    size_t peak=0;
};
struct Result {
    Stats stats;
    std::vector<Entry> shortlist;
    std::optional<Entry> winner;
    std::string digest,trace;
    size_t close=0,rechecks=0,changes=0,improving=0,explored=0,rank_checks=0;
    double best=0,incumbent=0;
};

// Only verify retains a reference row per position. Timed scans keep a single
// panel and their compact rankings. No reference data enters a floor.
struct Expected {
    SprMove move;
    double seq,rec,asc,final_seq,final_rec;
    unsigned flags;
};
using Reference=std::vector<Expected>;
enum class Drop {none,group,sequence};
struct Row {
    double seq=NAN,rec=NAN,asc=NAN,floor=-INFINITY;
    Drop drop=Drop::none;
};

void require_at(bool ok,const char* what,size_t ordinal) {
    if(!ok) throw std::runtime_error(std::string(what)+" at ordinal "+std::to_string(ordinal));
}
void check_upper(double exact,double upper,size_t ordinal,const char* which) {
    if(exact<=upper) return;
    std::cerr<<std::setprecision(17)<<"violation="<<which<<" ordinal="<<ordinal
             <<" exact="<<exact<<" upper="<<upper<<'\n';
    throw std::runtime_error("upper bound violated");
}

class Bounds {
    const Input& x;
    const Patterns& patterns;
    unsigned workers;
    Partition layout;
    std::optional<detail::CladeRecBound> rec;
    std::optional<detail::CladeSeqBound> seq;
public:
    Bounds(const Input& input,const Patterns& p,unsigned w):
        x(input),patterns(p),workers(w),layout(x.gene) {}

    void screen(std::span<const SprMove> moves,std::span<Row> rows,size_t offset,size_t done,
                Cutoffs floors,Stats& st,const Reference* audit) {
        // Verify additionally covers the warmup, exploratory groups and
        // groups that cannot beat the first gate. Never prune the warmup.
        if(!audit && !floors.ready()) return;
        const auto start=Clock::now();
        const double old_setup=st.r_setup+st.s_setup;
        for(const auto& g:layout.groups(moves)) {
            const size_t n=g.end-g.first;
            ++st.groups;
            st.grouped+=n;
            st.max_group=std::max(st.max_group,n);
            bool required=false;
            for(auto i=g.first;i<g.end;++i) required|=explore(offset+done+i,st.total_moves);
            st.protected_groups+=required;
            if(!audit && required) continue;
            if(!rec) {
                const auto mark=Clock::now();
                rec.emplace(x.gene,x.species,x.quality,x.mapping,x.rates);
                st.r_setup+=elapsed(mark);
            }
            const double r=rec->upper(g.cut,g.root);
            const bool r_ok=floors.loses_rec(r);
            st.r_pass+=r_ok;
            if(!audit && !r_ok) continue;
            if(!seq) {
                const auto mark=Clock::now();
                seq.emplace(x.gene,patterns,x.model,workers);
                st.s_setup+=elapsed(mark);
            }
            const double s=seq->upper(g.cut,g.root);
            check((std::isfinite(r) || r==INFINITY) && (std::isfinite(s) || s==INFINITY),
                  "invalid bound return");
            if(std::isfinite(s) && std::isfinite(r)) st.finite+=n;
            else st.abstain+=n;
            st.s_pass+=floors.ready() && s<floors.seq-margin;
            st.j_pass+=floors.ready() && r+s<floors.joint-margin;
            const bool drop=!required && floors.loses(r,s);
            st.groups_skipped+=drop;
            for(auto i=g.first;i<g.end;++i) {
                if(drop) {
                    rows[i].drop=Drop::group;
                    ++st.group_drop;
                }
                if(!audit) continue;
                const auto& a=audit->at(done+i);
                const auto ordinal=offset+done+i;
                require_at(same(a.move,moves[i]),"bound identity mismatch",ordinal);
                if(std::isfinite(r)) {
                    check_upper(a.rec,r,ordinal,"R");
                    check_upper(a.final_rec,r,ordinal,"ordinary_R");
                    st.max_r=std::max(st.max_r,r-a.rec);
                    st.min_r=std::min(st.min_r,r-a.rec);
                }
                if(std::isfinite(s)) {
                    check_upper(a.seq,s,ordinal,"S");
                    check_upper(a.final_seq,s,ordinal,"ordinary_S");
                    st.max_s=std::max(st.max_s,s-a.seq);
                    st.min_s=std::min(st.min_s,s-a.seq);
                }
                if(std::isfinite(r+s)) {
                    check_upper(a.rec+a.seq,r+s,ordinal,"joint");
                    check_upper(a.final_rec+a.final_seq,r+s,ordinal,"ordinary_joint");
                    st.max_joint=std::max(st.max_joint,(r+s)-(a.rec+a.seq));
                }
            }
        }
        st.query+=elapsed(start)-(st.r_setup+st.s_setup-old_setup);
    }
};

// Like SprBoundary, every lane owns its DTL cache and a contiguous copy of
// the source cursor. Unlike prepare/take, a lane may skip an entire clade.
// A lane never materializes or evaluates a rejected placement.
class Team {
    std::vector<std::unique_ptr<UndatedDtl>> models;
    SprScoringActivity& activity;
public:
    Team(const UndatedDtl& model,unsigned lanes,SprScoringActivity& a):activity(a) {
        for(unsigned i=0;i<lanes;++i) models.push_back(model.positive_nni_worker());
    }
    template<class SequenceWork>
    void score(const SprCandidates& origin,std::span<const SprMove> moves,std::span<Row> rows,
               bool overlap,SequenceWork sequence,Stats& st) {
        const size_t lanes=std::min(models.size(),rows.size());
        const auto start=Clock::now();
        auto work=[&](size_t id) {
            SprScoringActivity::Scope busy(&activity);
            InsideCacheLimits limits;
            limits.bytes/=lanes;
            InsideCacheBudget cache(limits);
            const size_t first=id*rows.size()/lanes,last=(id+1)*rows.size()/lanes;
            SprCandidates cursor(origin);
            check(cursor.skip_deferred(first)==first,"short lane seek");
            for(auto i=first;i<last;) {
                if(rows[i].drop==Drop::group) {
                    const size_t begin=i++;
                    while(i<last && rows[i].drop==Drop::group) ++i;
                    check(cursor.skip_deferred(i-begin)==i-begin,"short clade skip");
                    continue;
                }
                check(cursor.next() && same(cursor.move(),moves[i]),"DTL lane mismatch");
                const auto r=models[id]->evaluate(cursor.view(),0.);
                rows[i].rec=r.log_likelihood;
                rows[i].asc=r.log_ascertainment_correction;
                ++i;
            }
            return elapsed(start);
        };
        std::vector<std::future<double>> pending;
        for(size_t i=overlap?0:1;i<lanes;++i)
            pending.emplace_back(std::async(std::launch::async,work,i));
        double longest=0;
        if(overlap) sequence();
        else longest=work(0);
        for(auto& task:pending) longest=std::max(longest,task.get());
        st.rec+=longest;
        if(!overlap) sequence();
    }
};

void selected(SprSequenceLikelihood& batch,std::span<const SprMove> moves,std::span<Row> rows,
              size_t start,Cutoffs floors,bool filter,bool sparse,Stats& st) {
    const auto mark=Clock::now();
    std::vector<SprMove> survivors;
    std::vector<double> thresholds;
    if(sparse) survivors.reserve(rows.size());
    filter=filter && floors.ready();
    if(filter) thresholds.reserve(rows.size());
    if(sparse || filter) for(size_t i=0;i<rows.size();++i) {
        auto& row=rows[i];
        if(row.drop==Drop::group) continue;
        if(sparse) survivors.push_back(moves[i]);
        if(filter) {
            st.rec_protected+=!floors.loses_rec(row.rec);
            row.floor=floors.floor(row.rec,explore(start+i,st.total_moves));
            st.eligible+=std::isfinite(row.floor);
            thresholds.push_back(row.floor);
        }
    }
    const auto requested=sparse?std::span<const SprMove>(survivors):moves;
    size_t j=0;
    if(filter) {
        const auto scores=batch.filter(requested,thresholds);
        check(scores && scores->size()==requested.size(),"short filtered batch");
        for(auto& row:rows) if(row.drop!=Drop::group) {
            if(const auto& value=(*scores)[j++]) row.seq=*value;
            else {
                check(std::isfinite(row.floor),"obligatory sequence dropped");
                row.drop=Drop::sequence;
                ++st.seq_drop;
            }
        }
    } else {
        const auto scores=batch.score_selected(requested);
        check(scores && scores->size()==requested.size(),"short selected batch");
        for(auto& row:rows) if(row.drop!=Drop::group) row.seq=(*scores)[j++];
    }
    check(j==requested.size(),"bad selected count");
    st.seq+=elapsed(mark);
}

void compare_position(const Expected& a,const Row& row,SprMove m,size_t ordinal,
                      Cutoffs floors,const Entry* retained) {
    require_at(same(m,a.move),"candidate mismatch",ordinal);
    if(row.drop!=Drop::group)
        require_at(same(a.rec,row.rec) && same(a.asc,row.asc),"raw R mismatch",ordinal);
    if(!retained) {
        require_at(a.flags==0 && floors.loses(a.rec,a.seq) &&
                   (row.drop==Drop::group || (std::isfinite(row.floor) && a.seq<row.floor)),
                   "false drop",ordinal);
        return;
    }
    require_at(same(a.seq,row.seq),"raw S mismatch",ordinal);
    require_at(same(a.final_seq,retained->score.sequence) &&
               same(a.final_rec,retained->score.reconciliation) &&
               same(a.asc,retained->score.ascertainment_correction) &&
               same(a.final_rec+a.final_seq,retained->score.objective) &&
               a.flags==retained->flags,"ordered readout mismatch",ordinal);
}

class Readout {
    SequenceLikelihood& ordinary;
    UndatedDtl& dtl;
    detail::ZeroLengthSpr zero;
    Ranking& ranks;
    Stats& st;
    void recheck(Entry& e,const CandidateTreeView& view,bool allow_neutral) {
        auto& s=e.score;
        const auto r=dtl.evaluate(view,0.);
        s.reconciliation=r.log_likelihood;
        s.ascertainment_correction=r.log_ascertainment_correction;
        if(allow_neutral && initial.sequence+s.reconciliation<=initial.objective+5.e-9 &&
           std::abs(s.sequence-initial.sequence)<5.e-9 && zero.same_component(e.move)) {
            s.sequence=initial.sequence;
            ++st.neutral;
        } else s.sequence=ordinary.evaluate(view);
        s.update_objective();
        check(std::isfinite(s.objective),"invalid ordinary recheck");
    }
    const JointScore& initial;
public:
    Readout(const Tree& gene,SequenceLikelihood& seq,UndatedDtl& model,Ranking& r,Stats& stats,
            const JointScore& source):
        ordinary(seq),dtl(model),zero(gene,seq.compressed_patterns()),ranks(r),st(stats),initial(source) {}

    Entry accept(const SprCandidates& cursor,const Row& row,size_t ordinal) {
        Entry e{ordinal,cursor.move(),{}};
        auto& s=e.score;
        s.sequence=row.seq;
        s.reconciliation=row.rec;
        s.ascertainment_correction=row.asc;
        s.update_objective();
        require_at(std::isfinite(s.objective) && std::isfinite(row.asc),"nonfinite exact score",ordinal);
        if(s.objective>=initial.objective-near_band) {
            const auto mark=Clock::now();
            recheck(e,cursor.view(),true);
            e.flags|=rechecked;
            st.recheck+=elapsed(mark);
        }
        if(explore(ordinal,st.total_moves)) e.flags|=exploration;
        ranks.add(e,row.seq,row.rec);
        return e;
    }

    // The production small-workspace path resolves close attachment ties
    // again before choosing refinements. It cannot change the scan winner.
    void shortlist_recheck(const Tree& gene) {
        if(!ranks.small) return;
        const auto start=Clock::now();
        SprCandidates cursor(gene);
        size_t next=0;
        Heaps refreshed;
        ranks.exploratory.clear();
        for(auto& e:ranks.small_retained) {
            bool needed=e.flags&exploration;
            for(unsigned k=0;k<3;++k)
                needed|=detail::near_candidate_prefix(ranks.heaps[k],e.score,k,limits[k],near_band);
            if(needed) {
                const size_t skip=e.ordinal-next;
                check(cursor.skip_deferred(skip)==skip && cursor.next() && same(cursor.move(),e.move),
                      "shortlist replay mismatch");
                next=e.ordinal+1;
                recheck(e,cursor.view(),false);
                e.flags|=rank_check;
                ++ranks.rank_checks;
                ranks.trace.add(e);
            }
            insert(refreshed,e);
            if(e.flags&exploration) ranks.exploratory.push_back(e);
        }
        ranks.heaps=std::move(refreshed);
        st.recheck+=elapsed(start);
    }
};

bool same_entry(const Entry& a,const Entry& b) {
    return a.ordinal==b.ordinal && same(a.move,b.move) && a.flags==b.flags &&
        same(a.score.sequence,b.score.sequence) && same(a.score.reconciliation,b.score.reconciliation) &&
        same(a.score.ascertainment_correction,b.score.ascertainment_correction) &&
        same(a.score.objective,b.score.objective);
}

// The oracle walks next(), evaluates every view on the owner and uses the
// ordinary unrestricted midpoint API. Independently reconstruct the ordered
// prefixes from all scores, without consulting the streamed heap cutoffs.
void verify_prefixes(const Ranking& ranks,const Reference& reference,size_t offset) {
    for(unsigned k=0;k<3;++k) {
        const auto score=[&](size_t i) {
            const auto& a=reference[i];
            return JointScore{a.final_seq,a.final_rec,a.asc,a.final_seq+a.final_rec};
        };
        const auto indices=std::views::iota(size_t{0},reference.size());
        const auto n=std::min(limits[k],reference.size());
        std::vector<size_t> order(n);
        std::partial_sort_copy(indices.begin(),indices.end(),order.begin(),order.end(),
            [&](size_t i,size_t j) {
                return detail::candidate_score_precedes(score(i),i,score(j),j,k);
            });
        check(n==ranks.heaps[k].size(),"oracle heap size");
        for(size_t j=0;j<n;++j) {
            const auto i=order[j];
            const auto& a=reference[i];
            check(std::ranges::any_of(ranks.heaps[k],[&](const Entry& e) {
                return same_entry(e,{offset+i,a.move,score(i),a.flags});
            }),"oracle rank mismatch");
        }
    }
}

void oracle_scan(Window w,SprCandidates& cursor,SprSequenceLikelihood& batch,UndatedDtl& model,
                 Readout& read,Reference& reference,Stats& st) {
    reference.reserve(w.count);
    NodeId previous=SIZE_MAX;
    for(size_t i=0;i<w.count;++i) {
        check(cursor.next(),"short oracle stream");
        const auto m=cursor.move();
        st.cuts+=previous!=m.pruned;
        previous=m.pruned;
        auto start=Clock::now();
        const auto s=batch.score(m.pruned,m.target,w.count-i);
        check(s.has_value(),"missing oracle midpoint");
        st.seq+=elapsed(start);
        start=Clock::now();
        const auto r=model.evaluate(cursor.view(),0.);
        st.rec+=elapsed(start);
        Row row{*s,r.log_likelihood,r.log_ascertainment_correction};
        start=Clock::now();
        const auto e=read.accept(cursor,row,w.offset+i);
        st.readout+=elapsed(start);
        reference.push_back({m,row.seq,row.rec,row.asc,e.score.sequence,e.score.reconciliation,e.flags});
    }
    st.tested=st.rec_exact=st.exact=reference.size();
}

// A copy positioned before the panel is the origin for all DTL lanes and
// ordered readout. Only readout changes ranks, once both teams have joined.
void live_scan(Window w,SprCandidates& cursor,SprSequenceLikelihood& batch,Team& team,
               Bounds* bounds,bool filter,Readout& read,Ranking& ranks,Stats& st,const Reference* audit) {
    SprCandidates ahead(cursor);
    NodeId previous=SIZE_MAX;
    while(st.tested<w.count) {
        const size_t done=st.tested,start=w.offset+done;
        const size_t n=std::min(w.count-done,done?panel_limit:warmup);
        const auto floors=ranks.snapshot();
        auto mark=Clock::now();
        ++st.panels;
        std::vector<SprMove> moves;
        std::vector<Row> rows(n);
        check(ahead.append_deferred(n,{},moves)==n,"short production stream");
        for(auto move:moves) {
            st.cuts+=previous!=move.pruned;
            previous=move.pruned;
        }
        st.stream+=elapsed(mark);
        const auto before=st.group_drop;
        if(bounds) bounds->screen(moves,rows,w.offset,done,floors,st,audit);
        if(st.group_drop-before<n)
            team.score(cursor,moves,rows,!filter && w.workers>1,[&] {
                selected(batch,moves,rows,start,floors,filter,before!=st.group_drop,st);
            },st);
        mark=Clock::now();
        for(size_t i=0;i<n;++i) {
            check(cursor.next_deferred() && same(cursor.move(),moves[i]),"readout stream mismatch");
            const Row& row=rows[i];
            if(row.drop!=Drop::group) ++st.rec_exact;
            std::optional<Entry> entry;
            if(row.drop==Drop::none) {
                entry=read.accept(cursor,row,start+i);
                ++st.exact;
            } else {
                check(done>=warmup && floors.ready() && !explore(start+i,st.total_moves),
                      "dropped protected ordinal");
            }
            if(audit) {
                compare_position(audit->at(done+i),row,moves[i],start+i,floors,entry?&*entry:nullptr);
                ++st.matched;
            }
            ++st.tested;
        }
        st.readout+=elapsed(mark);
    }
}

void execute(const Input& x,Window w,std::string_view arm,Result& result,
             Reference* output,const Reference* audit) {
    auto& st=result.stats;
    const bool oracle=arm=="oracle",filter=arm=="filter" || arm=="hybrid";
    const bool group=arm=="group" || arm=="hybrid";
    auto start=Clock::now();
    SprCandidates cursor(x.gene);
    st.total_moves=cursor.unrestricted_size().value_or(0);
    check(w.count && w.offset<st.total_moves && w.count<=st.total_moves-w.offset,
          "window outside unrestricted stream");
    st.zero_edges=static_cast<size_t>(std::ranges::count_if(x.gene.nodes,
        [](const auto& n){return n.parent && n.length==0.;}));
    UndatedDtl model(x.species,x.quality,x.mapping,x.rates);
    SequenceLikelihood ordinary(x.data,x.model,true,true,0,nullptr,w.workers);
    ordinary.set_model_fit_workers(w.workers);
    const auto initial=score_tree(x.gene,ordinary,&model,0.);
    check(std::isfinite(initial.objective),"invalid incumbent");
    st.patterns=ordinary.pattern_count();
    const size_t tips=x.mapping.size();
    const bool small=tips<500 && (x.model.states==4 || tips>=250) && w.workers>=4 && w.count>=2048;
    Ranking ranks(initial,small);
    Readout read(x.gene,ordinary,model,ranks,st,initial);
    // Record the production boundary eligibility separately. This controlled
    // selected-panel replay also exercises smaller sources and short tails.
    st.boundary=w.workers==8 && x.gene.nodes.size()>=8191 && w.count>=x.gene.nodes.size() &&
        model.supports_zero_transfer_root_workers() &&
        std::ranges::any_of(model.biological_extinction(),[](double e){return e>0.;}) &&
        (x.model.states==4 || st.patterns>=128);
    const unsigned lanes=filter?w.workers:std::max(1u,w.workers/2);
    const unsigned seq_lanes=oracle || filter || w.workers==1?w.workers:w.workers-lanes;
    SprScoringActivity activity;
    SprSequenceLikelihood batch(x.gene,ordinary.compressed_patterns(),x.model,0,seq_lanes,&activity);
    std::optional<Bounds> bounds;
    if(group && (audit || w.count>warmup)) bounds.emplace(x,ordinary.compressed_patterns(),w.workers);
    std::optional<Team> team;
    if(!oracle) team.emplace(model,lanes,activity);
    st.rec_workers=oracle?1:lanes;
    st.init=elapsed(start);
    start=Clock::now();
    check(cursor.skip_deferred(w.offset)==w.offset,"short initial seek");
    st.seek=elapsed(start);
    start=Clock::now();
    if(oracle) {
        oracle_scan(w,cursor,batch,model,read,*output,st);
        verify_prefixes(ranks,*output,w.offset);
    } else live_scan(w,cursor,batch,*team,bounds?&*bounds:nullptr,filter,read,ranks,st,audit);
    const auto final_read=Clock::now();
    read.shortlist_recheck(x.gene);
    Digest ranking;
    result.shortlist=ranks.finish(ranking);
    result.winner=ranks.winner;
    result.digest=ranking.finish();
    result.trace=ranks.trace.finish();
    result.close=ranks.close;
    result.rechecks=ranks.rechecks;
    result.rank_checks=ranks.rank_checks;
    result.changes=ranks.changes;
    result.improving=ranks.improvements;
    result.explored=ranks.exploratory.size();
    result.incumbent=ranks.incumbent;
    result.best=ranks.best;
    st.readout+=elapsed(final_read);
    st.search=elapsed(start);
    st.active=activity.peak();
    st.seq_workers=batch.workers_used();
    check(st.active<=w.workers && st.seq_workers<=seq_lanes,"worker cap exceeded");
    check(st.tested==w.count && st.rec_exact+st.group_drop==w.count &&
          st.exact+st.seq_drop==st.rec_exact && (!audit || st.matched==w.count),
          "position accounting error");
    if(audit && group) check(st.finite>0,"no jointly finite clade");
}

void compare(const Result& expected,const Result& actual) {
    check(same(expected.incumbent,actual.incumbent) && same(expected.best,actual.best) &&
          expected.winner.has_value()==actual.winner.has_value() &&
          (!actual.winner || same_entry(*expected.winner,*actual.winner)) &&
          expected.stats.cuts==actual.stats.cuts && expected.stats.total_moves==actual.stats.total_moves &&
          expected.explored==actual.explored && expected.improving==actual.improving &&
          expected.rechecks==actual.rechecks && expected.rank_checks==actual.rank_checks &&
          expected.close==actual.close && expected.changes==actual.changes &&
          expected.trace==actual.trace && expected.digest==actual.digest &&
          std::ranges::equal(expected.shortlist,actual.shortlist,same_entry),"retained trace mismatch");
}

void print(const Input& x,Window w,std::string_view arm,const Result& r,bool audit) {
    const auto& s=r.stats;
    std::cout<<std::setprecision(9)<<"arm="<<arm<<" alphabet="<<(x.model.states==4?"dna":"aa")
        <<" tips="<<x.mapping.size()<<" species="<<x.quality.species.size()
        <<" sites="<<x.data.sites<<" patterns="<<s.patterns<<" zero_edges="<<s.zero_edges
        <<" offset="<<w.offset<<" legal="<<s.total_moves<<" tested="<<s.tested
        <<" audited="<<audit<<" matched="<<s.matched<<" cuts="<<s.cuts<<" panels="<<s.panels
        <<" workers="<<w.workers<<" r_lanes="<<s.rec_workers<<" s_used="<<s.seq_workers
        <<" peak_active="<<s.active<<" boundary_eligible="<<s.boundary
        <<" groups="<<s.groups<<" grouped="<<s.grouped<<" max_group="<<s.max_group
        <<" protected_groups="<<s.protected_groups<<" finite="<<s.finite<<" abstain="<<s.abstain
        <<" r_pass="<<s.r_pass<<" s_pass="<<s.s_pass<<" j_pass="<<s.j_pass
        <<" groups_skipped="<<s.groups_skipped<<" group_drop="<<s.group_drop
        <<" r_protected="<<s.rec_protected<<" finite_floors="<<s.eligible<<" seq_drop="<<s.seq_drop
        <<" skipped="<<s.group_drop+s.seq_drop<<" rec_exact="<<s.rec_exact<<" exact="<<s.exact
        <<" near="<<r.close<<" explore="<<r.explored<<" rechecks="<<r.rechecks
        <<" neutral="<<s.neutral<<" rank_checks="<<r.rank_checks<<" improving="<<r.improving
        <<" changes="<<r.changes<<" retained="<<r.shortlist.size()
        <<" winner="<<(r.winner?std::to_string(r.winner->ordinal):"incumbent")
        <<std::setprecision(17)<<" incumbent="<<r.incumbent<<" best="<<r.best
        <<" digest="<<r.digest<<" trace="<<r.trace<<std::setprecision(9);
    if(audit && s.finite)
        std::cout<<" min_r="<<s.min_r<<" min_s="<<s.min_s<<" max_r="<<s.max_r
                 <<" max_s="<<s.max_s<<" max_joint="<<s.max_joint;
    std::cout<<" load_s="<<s.load<<" init_s="<<s.init<<" seek_s="<<s.seek
        <<" r_setup_s="<<s.r_setup<<" s_setup_s="<<s.s_setup<<" query_s="<<s.query
        <<" stream_s="<<s.stream<<" rec_s="<<s.rec<<" seq_s="<<s.seq
        <<" readout_s="<<s.readout<<" recheck_s="<<s.recheck<<" search_s="<<s.search
        <<" total="<<s.wall<<" cpu_s="<<s.cpu<<" peak_mib="<<static_cast<double>(s.peak)/1048576.<<std::endl;
}

struct Audit {
    size_t compared=0,finite=0;
    void report() const {
        check(compared && finite && finite<=compared,"empty audit");
        std::cout<<"AUDIT compared="<<compared<<" finite="<<finite<<" violations=0\n";
    }
};

template<class Loader>
Audit run(Loader load_input,Window w,std::string_view mode,bool self=false) {
    const bool verify=mode=="verify";
    Reference reference;
    Result oracle;
    Audit audit;
    size_t grouped=0,filtered=0;
    for(std::string_view arm:{"oracle","base","group","filter","hybrid"}) {
        if(!verify && arm!=mode) continue;
        const auto start=Clock::now();
        const double cpu=process_cpu_seconds();
        const Input x=load_input();
        Result result;
        auto& st=result.stats;
        st.load=elapsed(start);
        execute(x,w,arm,result,arm=="oracle"?&reference:nullptr,
                verify && arm!="oracle"?&reference:nullptr);
        st.wall=elapsed(start);
        st.cpu=process_cpu_seconds()-cpu;
        st.peak=process_peak_bytes();
        if(verify) {
            if(arm=="oracle") {
                oracle=result;
                audit.compared=reference.size();
            } else compare(oracle,result);
            if(arm=="group") {
                audit.finite=st.finite;
                grouped=st.group_drop;
            }
            if(arm=="filter") filtered=st.seq_drop;
            if(arm=="hybrid")
                check(audit.finite==st.finite && grouped==st.group_drop,"clade decisions changed");
            if(self) check(result.explored==4 && result.close && result.rechecks &&
                           result.improving && result.winner,"missing generated contender");
        }
        print(x,w,arm,result,verify);
    }
    if(self) check(grouped && filtered>grouped,"missing generated exclusions");
    return audit;
}

// A generated family similar to spr_group_bound.cpp. The swapped tips
// create real ordinary contenders, including some after the exact prefix.
Input fixture(Datatype dt) {
    Input x;
    std::mt19937 rng(412);
    x.data.datatype=dt;
    x.data.columns=x.data.sites=201;
    const unsigned states=dt==Datatype::dna?4:20;
    using Column=std::vector<std::uint64_t>;
    const auto grow=[&](auto&& visit,unsigned first,unsigned n,bool gene,Column row)->std::string {
        const auto suffix=gene?(first%3?":0.038":":0.064"):":1";
        if(gene) for(auto& b:row) if(rng()%20==0) b=1ull<<(rng()%states);
        if(n==1) {
            const auto label=std::string(gene?"g":"s")+std::to_string(first);
            if(gene) {
                x.mapping[label]="s"+std::to_string(first/8);
                if(first%7==0) row[first]=(1ull<<states)-1;
                x.data.masks[label]=std::move(row);
            }
            return label+suffix;
        }
        auto left=visit(visit,first,n/2,gene,row);
        auto right=visit(visit,first+n/2,n/2,gene,row);
        return "("+left+","+right+")"+suffix;
    };
    Column row(x.data.sites);
    for(auto& b:row) b=1ull<<(rng()%states);
    x.gene=parse_newick(grow(grow,0,64,true,row)+";",false);
    x.species=parse_newick(grow(grow,0,8,false,{})+";",true);
    std::swap(x.data.masks.at("g1"),x.data.masks.at("g37"));
    x.prepare();
    return x;
}

void self_test() {
    const Cutoffs f{-12.,-8.,-3.};
    check(f.loses(-5.,-10.) && !f.loses(-3.-near_band,-10.) &&
          !f.loses(-5.,-8.-margin) && !f.loses(-3.5,-8.5-margin) &&
          !f.loses(INFINITY,-10.) && !f.loses(-5.,NAN) &&
          f.floor(-5.,true)==-INFINITY && f.floor(-3.-near_band,false)==-INFINITY &&
          f.floor(-5.,false)==-8.-margin && f.floor(-3.5,false)==-8.5-margin &&
          Cutoffs{}.floor(-5.,false)==-INFINITY,"cutoff guards");
    Audit total;
    for(auto dt:{Datatype::dna,Datatype::aa}) {
        const auto make=[dt]{return fixture(dt);};
        const auto count=SprCandidates(make().gene).unrestricted_size().value();
        const auto a=run(make,{0,count,8},"verify",true);
        total.compared+=a.compared;
        total.finite+=a.finite;
    }
    total.report();
}

size_t number(std::string_view token) {
    size_t n=0;
    auto [end,error]=std::from_chars(token.data(),token.data()+token.size(),n);
    check(error==std::errc{} && end==token.data()+token.size(),"invalid unsigned integer");
    return n;
}
}

int main(int argc,char** argv) try {
    using namespace joint_probe;
    if(argc==2 && std::string_view(argv[1])=="--self-test") {
        self_test();
        return 0;
    }
    check(argc==6 || argc==7,
          "usage: probe --self-test | DIR dna|aa OFFSET COUNT verify|base|group|filter|hybrid [WORKERS]");
    const std::string_view dt=argv[2],mode=argv[5];
    check(dt=="dna" || dt=="aa","expected dna or aa");
    check(mode=="verify" || mode=="base" || mode=="group" || mode=="filter" || mode=="hybrid",
          "unknown arm");
    const auto workers=argc==7?number(argv[6]):8;
    check(workers>=1 && workers<=8,"expected 1 to 8 workers");
    const Window w{number(argv[3]),number(argv[4]),static_cast<unsigned>(workers)};
    check(w.count,"empty window");
    auto audit=run([&]{return load(argv[1],dt);},w,mode);
    if(mode=="verify") audit.report();
    return 0;
} catch(const aioi::Error& e) {
    // Input exceptions can embed full file names.
    std::cerr<<"probe: aioi input or evaluation error ("<<static_cast<int>(e.code())<<")\n";
    return static_cast<int>(e.code());
} catch(const std::exception& e) {
    std::cerr<<"probe: "<<e.what()<<'\n';
    return 1;
}
