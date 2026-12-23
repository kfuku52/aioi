// Standalone study. See docs/validation/clade-positive-20261224.md.
#include "clade_positive.hpp"
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/detail/dtl_graft.hpp"
#include "aioi/detail/spr_likelihood.hpp"
#include "aioi/error.hpp"
#include <charconv>
#include <future>
#include <iomanip>
#include <iostream>
#include <numeric>
#include <random>
#include <sys/resource.h>

namespace positive_probe {
using detail::monotonic_seconds;
using detail::process_cpu_seconds;
constexpr unsigned workers=8;
constexpr size_t seed_size=64, panel_size=160000;
constexpr double tolerance=1.e-6;

struct Input {
    Tree gene,species;
    Alignment data;
    std::map<std::string,std::string> mapping;
    QualityResult quality;
    Substitution model;
    DtlParameters rates;
    double eta=0;
    void prepare(double t,double x) {
        if(!(t>=0 && t<=.3 && (t==0 || t>=1.e-8) && x>=0 && x<=1 && (x==0 || x>=1.e-8)))
            unsupported("Unsupported rate range");
        // Same high-transfer control as transfer-screen-20261223.
        rates={.1,t,t==.3?.5:.2};
        eta=x;
        for(const auto& name:species.leaf_labels()) quality.species[name].detection=1.;
        check(!gene.unrooted && !species.unrooted && mapping.size()==gene.leaf_labels().size() &&
              data.masks.size()==mapping.size() && mapping.size()<=10000 && species.nodes.size()<=2047,
              "Invalid family layout");
        for(const auto& name:gene.leaf_labels())
            check(data.masks.contains(name) && quality.species.contains(mapping.at(name)),"Label mismatch");
        for(const auto* tree:{&gene,&species})
            for(const auto& n:tree->nodes)
                if(!n.leaf() && n.children.size()!=2) unsupported("Rooted binary trees required");
        for(const auto& n:gene.nodes) if(n.parent)
            if(!(n.length.value_or(.1)>=1.e-8 && n.length.value_or(.1)<=10))
                unsupported("Unsafe inherited length");
        const bool dna=data.datatype==Datatype::dna;
        SubstitutionParameters p;
        if(dna) {
            p.free_rate_rates={.14820763201446555,.4483963152962584,1.308584851521291,3.5509692814022684};
            p.free_rate_weights={.3387205763312944,.28182823445599237,.23367591484876238,.1457752743639509};
            p.frequencies={.31052466550152047,.1903273331530583,.22989434411017098,.2692536572352502};
            p.exchangeabilities={1.2005432248255277,4.015139101409023,.6970205791165599,
                                 .7967129532125016,3.0175013126151895,1};
        } else {
            p.free_rate_rates={.13731480773498894,.4126574221144735,1.207917253961966,3.277176902050291};
            p.free_rate_weights={.3182108545679704,.31347442231623485,.18368169164140388,.18463303147439086};
        }
        model=make_substitution(parse_model(dna?"GTR+R4":"LG+R4",data.datatype),data.datatype,p);
    }
};

struct Window { size_t offset,count; };
struct Record {
    SprMove move;
    double r=NAN,s=NAN,asc=NAN,upper=INFINITY,floor=-INFINITY;
    JointScore final;
    unsigned flags=0;
    bool dropped=false;
    Cutoffs cutoffs;
};
struct Result {
    JointScore initial;
    std::string engine,digest,trace;
    double best=0,setup=0,bound_setup=0,query=0,rec=0,seq=0,total=0,cpu=0,initial_slack=0;
    double z=0,residual=0,process=0,pivot=0;
    size_t patterns=0,legal=0,groups=0,finite=0,floors=0,dropped=0,requested=0;
    size_t cuts=0,rec_cuts=0,recipients=0,improvements=0,rechecks=0,near_count=0;
    unsigned seq_workers=0;
    std::optional<size_t> winner;
    Heaps heaps;
};

void bounds(const Bound& bound,const Partition& partition,std::span<Record> rows,
            std::span<const SprMove> moves,Result& r) {
    const auto start=monotonic_seconds();
    const auto groups=partition.groups(moves);
    r.groups+=groups.size();
    const auto lanes=std::min<size_t>(workers,groups.size());
    const auto work=[&](size_t lane) {
        Bound::Lane local(bound);
        for(size_t k=lane*groups.size()/lanes;k<(lane+1)*groups.size()/lanes;++k) {
            const auto& g=groups[k];
            const auto upper=local.upper(g.cut,g.root);
            for(size_t i=g.first;i<g.end;++i) rows[i].upper=upper;
        }
    };
    std::vector<std::future<void>> tasks;
    for(size_t i=1;i<lanes;++i) tasks.push_back(std::async(std::launch::async,work,i));
    if(lanes) work(0);
    for(auto& task:tasks) task.get();
    r.query+=monotonic_seconds()-start;
}

// Whole-cut grafts can avoid a cut only when no target needs a score.
// The large DTL neighborhood accepts sparse targets directly.
class Scorer {
    const Input& x;
    UndatedDtl& model;
    std::unique_ptr<detail::SprDtlNeighborhood> sparse;
    std::unique_ptr<detail::DtlGraftLikelihood> graft;
    NodeId last=SIZE_MAX;
public:
    Scorer(const Input& in,UndatedDtl& dtl,Result& r):x(in),model(dtl) {
        if(x.rates.transfer && !x.eta && x.species.nodes.size()>=511)
            sparse=detail::SprDtlNeighborhood::make(x.gene,model,workers);
        if(!sparse && (x.rates.transfer || x.species.nodes.size()<=63))
            graft=detail::DtlGraftLikelihood::make(model,x.gene,workers,0,size_t{4}<<30,x.eta);
        r.engine=sparse?"neighborhood":graft?"graft":"ordinary";
    }
    void score(const SprCandidates& origin,std::span<Record> rows,size_t remaining,Result& r) {
        const auto start=monotonic_seconds();
        std::vector<SprMove> moves;
        std::vector<size_t> positions;
        for(size_t i=0;i<rows.size();++i) if(!rows[i].dropped) {
            auto m=rows[i].move;
            if(m.pruned!=last) { ++r.rec_cuts; last=m.pruned; }
            moves.push_back(m);
            positions.push_back(i);
        }
        r.requested+=moves.size();
        if(sparse && !moves.empty()) {
            const auto block=sparse->score(moves);
            check(block.values.size()==moves.size(),"Incomplete neighborhood");
            for(size_t i=0;i<moves.size();++i) {
                auto& row=rows[positions[i]];
                row.r=block.values[i];
                row.asc=block.ascertainment;
            }
        } else if(graft) {
            for(size_t i:positions) {
                auto& row=rows[i];
                const auto v=graft->score(row.move.pruned,row.move.target,remaining-i);
                check(v.has_value(),"Incomplete graft");
                row.r=v->log_likelihood;
                row.asc=v->log_ascertainment_correction;
            }
        } else if(!moves.empty()) {
            SprCandidates cursor(origin);
            for(auto& row:rows) {
                check(cursor.next_deferred() && same(cursor.move(),row.move),"R cursor mismatch");
                if(row.dropped) continue;
                const auto v=model.evaluate(cursor.view(),x.eta);
                row.r=v.log_likelihood;
                row.asc=v.log_ascertainment_correction;
            }
        }
        r.rec+=monotonic_seconds()-start;
    }
};

// base uses unfiltered production components. post uses the native filter
// after R. trial supplies clade ceilings to the same filter before R.
Result run(const Input& x,Window w,std::string_view arm,std::vector<Record>* records=nullptr) {
    const double start=monotonic_seconds(),cpu=process_cpu_seconds();
    Result r;
    SprCandidates cursor(x.gene);
    r.legal=cursor.unrestricted_size().value_or(0);
    check(w.count && w.offset<r.legal && w.count<=r.legal-w.offset,"Window outside SPR stream");
    check(cursor.skip_deferred(w.offset)==w.offset,"Short initial seek");
    SprCandidates ahead(cursor);
    UndatedDtl dtl(x.species,x.quality,x.mapping,x.rates);
    r.z=dtl.ascertainment_probability();
    r.residual=dtl.extinction_residual();
    r.process=dtl.finite_process_bound();
    SequenceLikelihood ordinary(x.data,x.model,true,true,0,nullptr,workers);
    ordinary.set_model_fit_workers(workers);
    r.initial=score_tree(x.gene,ordinary,&dtl,x.eta);
    check(std::isfinite(r.initial.objective),"Nonfinite incumbent");
    r.patterns=ordinary.pattern_count();
    check(ordinary.site_block_patterns()==r.patterns,"Full pattern workspace required");
    Ranking ranks(r.initial,false);
    detail::SprSequenceLikelihood batch(x.gene,ordinary.compressed_patterns(),x.model,0,workers);
    Scorer scorer(x,dtl,r);
    std::optional<Bound> bound;
    std::optional<Partition> partition;
    if(arm=="trial") {
        const double t=monotonic_seconds();
        partition.emplace(x.gene);
        bound.emplace(x.gene,x.species,x.mapping,x.rates,x.eta,dtl);
        r.initial_slack=bound->original()-r.initial.reconciliation;
        check(r.initial_slack>=0 && r.initial_slack<.01,"Initial bound mismatch");
        r.pivot=bound->op.min_pivot;
        r.recipients=bound->op.recipients;
        r.bound_setup=monotonic_seconds()-t;
    }
    r.setup=monotonic_seconds()-start;
    NodeId previous=SIZE_MAX;
    for(size_t done=0;done<w.count;) {
        const auto n=std::min(w.count-done,done?panel_size:seed_size);
        const auto cuts=ranks.snapshot();
        std::vector<SprMove> moves;
        check(ahead.append_deferred(n,{},moves)==n,"Short panel");
        std::vector<Record> rows(n);
        for(size_t i=0;i<n;++i) {
            rows[i].move=moves[i];
            rows[i].cutoffs=cuts;
            r.cuts+=moves[i].pruned!=previous;
            previous=moves[i].pruned;
        }
        if(bound) bounds(*bound,*partition,rows,moves,r);
        else scorer.score(cursor,rows,w.count-done,r);
        const auto seq_start=monotonic_seconds();
        std::vector<double> floors;
        floors.reserve(n);
        for(size_t i=0;i<n;++i) {
            auto& a=rows[i];
            if(arm=="post") a.upper=a.r;
            r.finite+=std::isfinite(a.upper);
            a.floor=cuts.floor(a.upper,explore(w.offset+done+i,r.legal));
            if(!cuts.loses_rec(a.upper) || !(a.floor+a.upper<cuts.joint-near_band &&
                                            a.floor<cuts.seq-near_band)) a.floor=-INFINITY;
            floors.push_back(a.floor);
            r.floors+=std::isfinite(a.floor);
        }
        const auto scores=batch.filter(moves,floors);
        check(scores && scores->size()==n,"Short sequence panel");
        for(size_t i=0;i<n;++i) {
            if(auto value=(*scores)[i]) rows[i].s=*value;
            else {
                check(std::isfinite(rows[i].floor),"Dropped a protected placement");
                rows[i].dropped=true;
                ++r.dropped;
            }
        }
        r.seq+=monotonic_seconds()-seq_start;
        r.seq_workers=std::max(r.seq_workers,batch.workers_used());
        if(bound) scorer.score(cursor,rows,w.count-done,r);
        for(size_t i=0;i<n;++i) {
            auto& a=rows[i];
            check(cursor.next_deferred() && same(cursor.move(),a.move),"Readout cursor mismatch");
            if(a.dropped) continue;
            Entry e{w.offset+done+i,a.move,{a.s,a.r,a.asc,a.s+a.r}};
            check(std::isfinite(e.score.objective) && std::isfinite(a.asc),"Invalid midpoint");
            if(e.score.objective>=r.initial.objective-near_band) {
                const auto v=cursor.view();
                const auto rec=dtl.evaluate(v,x.eta);
                e.score.sequence=ordinary.evaluate(v);
                e.score.reconciliation=rec.log_likelihood;
                e.score.ascertainment_correction=rec.log_ascertainment_correction;
                e.score.update_objective();
                e.flags|=rechecked;
                check(std::isfinite(e.score.objective),"Invalid ordinary recheck");
            }
            if(explore(e.ordinal,r.legal)) e.flags|=exploration;
            ranks.add(e,a.s,a.r);
            a.flags=e.flags;
            a.final=e.score;
        }
        if(records) records->insert(records->end(),rows.begin(),rows.end());
        done+=n;
    }
    Digest digest;
    ranks.finish(digest);
    r.trace=ranks.trace.finish();
    r.digest=sha256(digest.finish()+r.trace);
    r.heaps=std::move(ranks.heaps);
    r.best=ranks.best;
    if(ranks.winner) r.winner=ranks.winner->ordinal;
    r.improvements=ranks.improvements;
    r.rechecks=ranks.rechecks;
    r.near_count=ranks.close;
    check(r.requested+(bound?r.dropped:0)==w.count,"Incomplete R accounting");
    r.total=monotonic_seconds()-start;
    r.cpu=process_cpu_seconds()-cpu;
    return r;
}

struct Audit {
    size_t compared=0,cold=0,cold_drops=0,raw_diff=0,exact_ties=0;
    double min_slack=INFINITY,max_slack=0,min_joint=INFINITY,min_floor=INFINITY,min_r=INFINITY;
    double max_r=0,max_s=0,max_j=0,max_asc=0;
};

Audit verify(const Input& x,Window w,const Result& base,const Result& trial,
             const std::vector<Record>& ref,const std::vector<Record>& rows,bool exhaustive) {
    check(ref.size()==w.count && rows.size()==w.count,"Missing verification records");
    Audit a;
    SprCandidates cursor(x.gene);
    check(cursor.skip_deferred(w.offset)==w.offset,"Short oracle seek");
    UndatedDtl ordinary(x.species,x.quality,x.mapping,x.rates);
    // Independent dense LU and explicit recipients on small trees. At large
    // scale disable inside reuse and use the full structured solver instead.
    UndatedDtl cold(x.species,x.quality,x.mapping,x.rates,"uniform",true,x.species.nodes.size()>63,false);
    SequenceLikelihood full(x.data,x.model,false,false,64);
    bool cold_kept=false;
    for(size_t i=0;i<w.count;++i) {
        const auto& b=ref[i];
        const auto& y=rows[i];
        check(cursor.next() && same(cursor.move(),b.move) && same(y.move,b.move),"Oracle stream mismatch");
        auto require=[&](bool ok,const char* msg) {
            if(!ok) throw std::runtime_error(std::string(msg)+" at ordinal "+std::to_string(w.offset+i));
        };
        const auto rec=ordinary.evaluate(cursor.view(),x.eta);
        const bool direct=exhaustive || i+1==w.count || (y.dropped?!a.cold_drops:!cold_kept);
        double s=b.s,r=rec.log_likelihood;
        auto compare=[&](const ReconciliationScore& v,double seq) {
            require(std::isfinite(v.log_likelihood+seq) && std::isfinite(v.log_ascertainment_correction) &&
                    v.log_likelihood==v.log_unconditional+v.log_ascertainment_correction,"Nonfinite or inconsistent oracle");
            a.max_r=std::max(a.max_r,std::abs(v.log_likelihood-b.r));
            a.max_s=std::max(a.max_s,std::abs(seq-b.s));
            a.max_j=std::max(a.max_j,std::abs(v.log_likelihood+seq-b.final.objective));
            a.max_asc=std::max(a.max_asc,std::abs(v.log_ascertainment_correction-b.asc));
            require(v.log_likelihood<=y.upper,"R ceiling violated");
        };
        compare(rec,s);
        if(direct) {
            InsideCacheBudget no_cache({0,0});
            Tree tree=x.gene;
            apply_spr(tree,b.move);
            for(size_t j=0;j<tree.nodes.size();++j) {
                const auto& u=tree.nodes[j];
                const auto& v=cursor.tree().nodes[j];
                require(u.children==v.children && u.parent==v.parent && u.label==v.label &&
                        u.length==v.length,"Materialized tree mismatch");
            }
            const auto v=cold.evaluate(tree,x.eta);
            s=full.evaluate(tree);
            r=std::max(r,v.log_likelihood);
            compare(v,s);
            ++a.cold;
            a.cold_drops+=y.dropped;
            cold_kept|=!y.dropped;
        }
        require(a.max_r<tolerance && a.max_s<tolerance && a.max_j<tolerance && a.max_asc<1.e-12,
                "Oracle delta exceeds tolerance");
        require(b.r<=y.upper && b.final.reconciliation<=y.upper,"Fast R ceiling violated");
        if(std::isfinite(y.upper)) {
            ++a.compared;
            a.min_slack=std::min(a.min_slack,y.upper-std::max(r,b.r));
            a.max_slack=std::max(a.max_slack,y.upper-b.r);
        }
        if(y.dropped) {
            const auto& c=y.cutoffs;
            r=std::max(r,b.r);
            s=std::max(s,b.s);
            require(!b.flags && !explore(w.offset+i,base.legal) && std::isfinite(y.floor) &&
                    s<y.floor && c.loses(r,s),"Unsafe drop");
            a.min_floor=std::min(a.min_floor,y.floor-s);
            a.min_joint=std::min(a.min_joint,c.joint-(s+r));
            a.min_r=std::min(a.min_r,c.rec-r);
        } else {
            a.raw_diff+=!same(b.r,y.r);
            require(same(b.s,y.s) && same(b.asc,y.asc) && same(b.r,y.r) &&
                    b.flags==y.flags && same(b.final.objective,y.final.objective),"Survivor mismatch");
        }
    }
    // Independent successive stable sorts, including all cutoff ties.
    std::vector<size_t> order(w.count);
    std::iota(order.begin(),order.end(),0);
    for(unsigned k=0;k<3;++k) {
        auto value=[&](size_t i){return detail::candidate_component(ref[i].final,k);};
        std::stable_sort(order.begin(),order.end(),[&](size_t i,size_t j){return value(i)>value(j);});
        for(size_t j=0;j<std::min(limits[k],w.count);++j) {
            check(trial.heaps[k].at(j).ordinal==w.offset+order[j],"Incorrect ranked ordinal");
            a.exact_ties+=j && value(order[j])==value(order[j-1]);
        }
    }
    check(base.digest==trial.digest && base.trace==trial.trace && same(base.best,trial.best) &&
          base.winner==trial.winner && base.improvements==trial.improvements &&
          base.rechecks==trial.rechecks && base.near_count==trial.near_count &&
          a.compared==trial.finite,"Ranking or diagnostics changed");
    return a;
}

double peak_mib() {
    rusage usage{};
    check(getrusage(RUSAGE_SELF,&usage)==0,"getrusage failed");
#ifdef __APPLE__
    return double(usage.ru_maxrss)/1048576.;
#else
    return double(usage.ru_maxrss)/1024.;
#endif
}

Result execute(const Input& x,Window w,std::string_view arm,bool exhaustive=false) {
    const double start=monotonic_seconds();
    Result r;
    Audit a;
    if(arm=="verify") {
        std::vector<Record> ref,rows;
        const auto base=run(x,w,"base",&ref);
        r=run(x,w,"trial",&rows);
        a=verify(x,w,base,r,ref,rows,exhaustive || (x.mapping.size()<=512 && w.count<=64));
    } else r=run(x,w,arm);
    std::cout<<std::setprecision(17)<<"mode="<<arm<<" engine="<<r.engine
        <<" tips="<<x.mapping.size()<<" species="<<x.quality.species.size()
        <<" sites="<<x.data.sites<<" patterns="<<r.patterns<<" states="<<x.model.states
        <<" D="<<x.rates.duplication<<" L="<<x.rates.loss<<" T="<<x.rates.transfer<<" eta="<<x.eta
        <<" offset="<<w.offset<<" legal="<<r.legal<<" tested="<<w.count
        <<" audited="<<(arm=="verify"?w.count:0)
        <<" cuts="<<r.cuts<<" groups="<<r.groups<<" finite="<<r.finite
        <<" floors="<<r.floors<<" dropped="<<r.dropped<<" retained="<<w.count-r.dropped
        <<" r_requests="<<r.requested<<" r_cuts="<<r.rec_cuts
        <<" winner="<<(r.winner?std::to_string(*r.winner):"incumbent")
        <<" rechecks="<<r.rechecks<<" improvements="<<r.improvements<<" near="<<r.near_count
        <<" initial_s="<<r.initial.sequence<<" initial_r="<<r.initial.reconciliation
        <<" correction="<<r.initial.ascertainment_correction<<" initial_j="<<r.initial.objective
        <<" best="<<r.best<<" Z="<<r.z<<" extinction_residual="<<r.residual
        <<" process_bound="<<r.process<<" min_pivot="<<r.pivot<<" recipient_pairs="<<r.recipients
        <<" initial_slack="<<r.initial_slack<<" digest="<<r.digest<<" trace="<<r.trace;
    if(arm=="verify") std::cout<<" compared="<<a.compared<<" full="<<a.cold
        <<" full_drops="<<a.cold_drops<<" ties="<<a.exact_ties<<" survivor_r_diff="<<a.raw_diff
        <<" slack_min="<<a.min_slack<<" slack_max="<<a.max_slack<<" min_joint_gap="<<a.min_joint
        <<" min_floor_gap="<<a.min_floor<<" min_r_gap="<<a.min_r
        <<" delta_r="<<a.max_r<<" delta_s="<<a.max_s<<" delta_j="<<a.max_j<<" delta_asc="<<a.max_asc;
    std::cout<<" workers="<<workers<<" seq_workers="<<r.seq_workers
        <<" setup="<<r.setup<<" bound_setup="<<r.bound_setup<<" query="<<r.query<<" rec="<<r.rec<<" seq="<<r.seq
        <<" total="<<r.total<<" cpu="<<r.cpu<<" elapsed="<<monotonic_seconds()-start
        <<" peak_mib="<<peak_mib()<<" violations=0\n"<<std::flush;
    return r;
}

Input fixture(double t,double eta,bool mixed) {
    Input x;
    std::mt19937 gen(41);
    x.data.columns=x.data.sites=137;
    auto tree=[&](auto&& self,unsigned i,unsigned n,std::string s)->std::string {
        for(auto& c:s) if(gen()%25==0) c="ACGT"[gen()%4];
        if(n==1) {
            const auto name="g"+std::to_string(i);
            x.mapping[name]="s"+std::to_string(mixed?(3*i+1)%7:i/3);
            for(char c:s) x.data.masks[name].push_back(1u<<std::string_view("ACGT").find(c));
            return name+":0.04";
        }
        auto l=self(self,i,n/2,s);
        auto r=self(self,i+n/2,n-n/2,s);
        return "("+l+","+r+"):0.04";
    };
    std::string sites(137,'A');
    for(auto& c:sites) c="ACGT"[gen()%4];
    x.gene=parse_newick(tree(tree,0,18,sites)+";",false);
    x.species=parse_newick("(((s0,s1),s2),((s3,s4),(s5,(s6,s7))));",true);
    x.prepare(t,eta);
    return x;
}

void self_test() {
    Cutoffs c{-10,-6,-4};
    check(!std::isfinite(c.floor(-4,false)) && !std::isfinite(c.floor(-5,true)) &&
          !std::isfinite(c.floor(INFINITY,false)) && !c.loses(-5,-6) &&
          !c.loses(-4,-7) && !c.loses(-4-near_band,-7),"Cutoff tie failed");
    size_t drops=0;
    for(auto [t,eta,mixed]:{std::tuple{.1,0.,false},{.1,.35,false},{.01,.45,true},
                            {.1,1.,true},{0.,.35,false},{.0001,0.,true}}) {
        const auto x=fixture(t,eta,mixed);
        const auto count=SprCandidates(x.gene).unrestricted_size().value();
        const auto r=execute(x,{0,count},"verify",true);
        check(r.finite && r.finite<count && r.recipients>0,"Clade coverage failed");
        drops+=r.dropped;
    }
    check(drops,"No rejection exercised");
    std::cout<<"self_test=passed dropped="<<drops<<" violations=0\n";
}

template<class T> T number(std::string_view s) {
    T value{};
    const auto [end,ec]=std::from_chars(s.data(),s.data()+s.size(),value);
    check(ec==std::errc{} && end==s.data()+s.size(),"Expected number");
    return value;
}
}

int main(int argc,char** argv) {
    using namespace positive_probe;
    try {
        if(argc==2 && std::string_view(argv[1])=="--self-test") { self_test(); return 0; }
        if(argc!=9) unsupported("Usage clade_positive DIR dna|aa OFFSET COUNT base|trial|post|verify 8 T ETA");
        const std::filesystem::path dir=argv[1];
        const std::string type=argv[2],arm=argv[5];
        if((type!="dna" && type!="aa") || number<unsigned>(argv[6])!=workers ||
           (arm!="base" && arm!="trial" && arm!="verify" && arm!="post"))
            unsupported("Unsupported type, worker count or mode");
        Input x;
        x.gene=parse_newick(read_text(dir/"start.nwk"),false);
        x.species=parse_newick(read_text(dir/"species.nwk"),true);
        x.data=parse_fasta(read_text(dir/"alignment.fa"),type);
        x.mapping=parse_mapping(read_text(dir/"mapping.tsv"));
        x.prepare(number<double>(argv[7]),number<double>(argv[8]));
        execute(x,{number<size_t>(argv[3]),number<size_t>(argv[4])},arm);
        return 0;
    } catch(const aioi::Error& e) {
        std::cerr<<"error="<<e.what()<<'\n';
        return static_cast<int>(e.code());
    } catch(const std::exception& e) {
        std::cerr<<"violations=1 error="<<e.what()<<'\n';
        return 1;
    }
}
