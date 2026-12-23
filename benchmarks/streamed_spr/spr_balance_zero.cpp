// Standalone spr_balance variant for isolated zero edges. Apply spr_balance.patch.
// The CLI, scheduling, comparison and timings follow spr_balance.cpp.
#include "aioi/detail/zero_length_spr.hpp"
#include "aioi/search.hpp"
#include "aioi/detail/candidate_selection.hpp"
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/detail/spr_dtl_neighborhood.hpp"
#include "aioi/detail/spr_likelihood.hpp"
#include "aioi/memory.hpp"
#include <algorithm>
#include <atomic>
#include <bit>
#include <charconv>
#include <cmath>
#include <future>
#include <iomanip>
#include <iostream>
#include <random>
#include <set>
#include <stdexcept>
#include <string_view>
#include <system_error>

namespace {
using namespace aioi;
using namespace aioi::detail;
using std::size_t;

void check(bool ok,const char* why) {if(!ok) throw std::runtime_error(why);}
double now() {return monotonic_seconds();}
struct Watch {
    double start=now(),cpu=process_cpu_seconds();
    double wall() const {return now()-start;}
    double used() const {return process_cpu_seconds()-cpu;}
};

struct Input {
    Tree tree,species;
    Alignment data;
    std::map<std::string,std::string> mapping;
    QualityResult quality;
    Substitution model;
    DtlParameters rates;
    void prepare(double transfer) {
        const bool dna=data.datatype==Datatype::dna;
        rates=dna?DtlParameters{1.84687,transfer,1.1681}:DtlParameters{2.20077,transfer,1.564};
        model=make_substitution(parse_model(dna?"GTR+R4":"LG+R4",data.datatype),data.datatype);
        for(const auto& name:species.leaf_labels()) quality.species[name].detection=1.;
        const auto labels=tree.leaf_labels();
        check(!tree.unrooted && labels.size()>=4096 && labels.size()<=10000 &&
              quality.species.size()>=256 && quality.species.size()<=1024 &&
              labels.size()==mapping.size() && labels.size()==data.masks.size(),"Outside large SPR domain");
        for(const auto& name:labels)
            check(data.masks.contains(name) && quality.species.contains(mapping.at(name)),"Mismatched labels");
        // A single zero tip cannot conflict with another observation. Disjoint
        // zero edges exclude reassociation in one component. Check this before
        // batching, even if the native 64 MiB conflict-mask cap is exceeded.
        std::vector<bool> incident(tree.nodes.size());
        size_t tips=0;
        for(NodeId id=0;id<tree.nodes.size();++id) {
            const auto& node=tree.nodes[id];
            const double length=node.length.value_or(.1);
            check(std::isfinite(length) && length>=0 && (length==0 || .5*length>0),
                  "Invalid or collapsing branch length");
            if(length!=0 || id==tree.root) continue;
            const auto parent=node.parent.value();
            check(!incident[id] && !incident[parent],"Connected zero edges need a separate neutral-tie audit");
            incident[id]=incident[parent]=true;
            if(node.leaf()) check(++tips==1,"Multiple zero tips may create impossible placements");
        }
        check(SprCandidates(tree).unrestricted_size().has_value(),"Need unique binary unrestricted input");
#ifdef __APPLE__
        check(data.sites<=(dna?512:192),"Use a site prefix for the Mac pilot");
#endif
    }
};

Input load(std::string dir,std::string type,size_t sites,double transfer) {
    check(type=="dna" || type=="aa","Expected dna or aa");
    Input x;
    x.tree=parse_newick(read_text(dir+"/start.nwk"),false);
    x.species=parse_newick(read_text(dir+"/species.nwk"),true);
    x.data=parse_fasta(read_text(dir+"/alignment.fa"),type);
    x.mapping=parse_mapping(read_text(dir+"/mapping.tsv"));
    if(sites) {
        check(sites<=x.data.sites,"Site prefix exceeds alignment");
        x.data.columns=x.data.sites=sites;
        for(auto& [label,row]:x.data.masks) row.resize(sites);
    }
    x.prepare(transfer);
    return x;
}

Input fixture() {
    Input x;
    x.data.datatype=Datatype::dna;
    x.data.sites=x.data.columns=48;
    std::mt19937 rng(197);
    auto build=[&](auto&& self,unsigned i,unsigned n,bool gene)->std::string {
        std::string node;
        if(n>1) {
            auto left=self(self,i,n/2,gene);
            node="("+left+","+self(self,i+n/2,n/2,gene)+")";
        } else {
            node=std::string(gene?"g":"s")+std::to_string(i);
            if(gene) {
                x.mapping[node]="s"+std::to_string(i/16);
                auto& row=x.data.masks[node];
                for(size_t k=0;k<x.data.sites;++k) row.push_back(1u<<(rng()%4));
                // Make the first cut able to improve on its inherited sister.
                if(i==2) row=x.data.masks.at("g0");
            }
        }
        return node+(gene?":0.075":":1");
    };
    x.tree=parse_newick(build(build,0,4096,true)+";",false);
    for(auto& node:x.tree.nodes) {
        if(node.label=="g0") node.length=0.;
        if(node.label=="g2" || node.label=="g6" || node.label=="g12")
            x.tree.nodes[*node.parent].length=0.;
    }
    x.data.masks.at("g3")=x.data.masks.at("g2");
    x.species=parse_newick(build(build,0,256,false)+";",true);
    x.prepare(0);
    return x;
}

enum class Fault {none,launch,worker};
struct Config {
    size_t count,panel;
    unsigned workers,companions;
    Fault fault=Fault::none;
};
struct Row {
    SprMove move{},sequence_move{};
    double midpoint=0,raw_rec=0,raw_asc=0;
    JointScore score;
    bool recheck=false,cached=false;
};
struct Rank {size_t ordinal; JointScore score;};
struct Run {
    std::vector<Row> rows;
    std::array<std::vector<Rank>,3> ranks;
    size_t winner=0,rechecks=0,fast_rec=0,panels=0,fallbacks=0,joins=0,cuts=0;
    double incumbent=0,best=0,setup=0,setup_cpu=0,wall=0,cpu=0;
    double seq=0,serial_rec=0,parallel_rec=0,wait=0,verify=0;
};
bool same(SprMove a,SprMove b) {return a.pruned==b.pruned && a.target==b.target;}
struct WorkerFailure {};

// Each worker walks one contiguous range with its own edit history and LRU.
// The immutable origin stays put until every future has joined. On resource
// failure no score is published and the original cursor can take over.
bool overlap(const Config& c,const SprCandidates& origin,std::span<Row> rows,size_t remaining,
             SprSequenceLikelihood& batch,SprScoringActivity& activity,
             std::vector<std::unique_ptr<UndatedDtl>>& models,Run& result) {
    const unsigned lanes=c.companions;
    std::atomic_uint pending=lanes;
    std::vector<std::future<double>> tasks;
    std::optional<SprCandidates> ahead;
    activity.sequence_limit=c.workers-lanes;
    const auto launch=now();
    try {
        ahead.emplace(origin);
        tasks.reserve(lanes);
        for(unsigned lane=0;lane<lanes;++lane) {
            if(c.fault==Fault::launch && result.panels==1 && lane==1)
                throw std::system_error(std::make_error_code(std::errc::resource_unavailable_try_again));
            tasks.push_back(std::async(std::launch::async,[&,lane,launch] {
                const auto first=rows.size()*lane/lanes,last=rows.size()*(lane+1)/lanes;
                {
                    SprScoringActivity::Scope busy(&activity);
                    InsideCacheLimits limits;
                    limits.bytes/=lanes;
                    InsideCacheBudget budget(limits);
                    SprCandidates cursor(origin);
                    check(cursor.skip_deferred(first)==first,"Short worker seek");
                    for(size_t j=first;j<last;++j) {
                        if(c.fault==Fault::worker && lane==1 && j==first+1) throw WorkerFailure{};
                        check(cursor.next(),"Short worker range");
                        const auto r=models[lane]->evaluate(cursor.view(),0);
                        rows[j].move=cursor.move();
                        rows[j].raw_rec=r.log_likelihood;
                        rows[j].raw_asc=r.log_ascertainment_correction;
                    }
                }
                // Release the group together. Five to seven lanes would
                // still need two waves for eight comparably sized cuts.
                if(--pending==0) activity.sequence_limit=c.workers;
                return now()-launch;
            }));
        }
    } catch(const std::bad_alloc&) {
        ahead.reset();
    } catch(const std::system_error&) {
        ahead.reset();
    }
    if(!ahead) {
        for(auto& task:tasks) (void)task.get();
        activity.sequence_limit=c.workers;
        return false;
    }
    const auto start=now();
    for(size_t i=0;i<rows.size();++i) {
        check(ahead->next_deferred(),"Short sequence cursor");
        const auto m=ahead->move();
        rows[i].sequence_move=m;
        rows[i].midpoint=batch.score(m.pruned,m.target,remaining-i).value();
    }
    result.seq+=now()-start;
    const auto waiting=now();
    double longest=0;
    for(auto& task:tasks) longest=std::max(longest,task.get());
    result.wait+=now()-waiting;
    result.parallel_rec+=longest;
    ++result.panels;
    return true;
}

Run scan(const Input& x,Config c,bool trial,int pair) {
    const Watch setup;
    Run r;
    SprCandidates cursor(x.tree);
    const auto total=cursor.unrestricted_size().value();
    check(c.count<=total,"Prefix exceeds unrestricted neighborhood");
    UndatedDtl dtl(x.species,x.quality,x.mapping,x.rates);
    SequenceLikelihood sequence(x.data,x.model,true,true);
    r.incumbent=r.best=score_tree(x.tree,sequence,&dtl,0).objective;
    ZeroLengthSpr zeros(x.tree,sequence.compressed_patterns());
    check(std::isfinite(r.best) && sequence.site_block_patterns()==sequence.pattern_count() &&
          (x.model.states==4 || sequence.pattern_count()>=128),"Ineligible incumbent or site layout");
    SprScoringActivity activity;
    SprSequenceLikelihood batch(x.tree,sequence.compressed_patterns(),x.model,0,c.workers,&activity);
    std::optional<SprNeighborhoodStream> large;
    if(SprDtlNeighborhood::supports(dtl)) large.emplace(x.tree,dtl,cursor,c.workers);
    // Positive T is a control below screen_large's million-evaluation gate.
    const auto allowance=large?std::min<size_t>(total,999999):total;
    check(c.count<=allowance,"Control exceeds unscreened budget");
    bool share=trial && !large && x.rates.transfer==0 && x.rates.loss>0 && c.workers>=4 &&
        c.companions && dtl.supports_zero_transfer_root_workers() && !MemoryBudget::current() &&
        !CpuBudget::snapshot() && c.count>=x.tree.nodes.size() && c.panel>=x.tree.nodes.size();
    std::vector<std::unique_ptr<UndatedDtl>> models;
    if(share) {
        try {
            for(unsigned j=0;j<c.companions;++j) models.push_back(dtl.with_parameters(x.rates));
        } catch(const std::bad_alloc&) {share=false;models.clear();++r.fallbacks;}
    }
    r.rows.resize(c.count);
    r.setup=setup.wall();
    r.setup_cpu=setup.used();
    const Watch timed;
    for(size_t offset=0;offset<c.count;) {
        const auto width=std::min(c.panel,c.count-offset);
        if(share && width>=1024*c.companions &&
           !overlap(c,cursor,std::span(r.rows).subspan(offset,width),allowance-offset,batch,activity,models,r)) {
            share=false;
            ++r.fallbacks;
        }
        const bool staged=share && width>=1024*c.companions;
        for(size_t j=offset;j<offset+width;++j) {
            auto& row=r.rows[j];
            check(cursor.next(),"Incomplete replay");
            const auto m=cursor.move();
            check(!zeros.impossible(m) && !zeros.same_component(m),"Unresolved zero-edge shortcut");
            const auto view=cursor.view();
            bool cached=false;
            if(staged) check(same(row.move,m) && same(row.sequence_move,m),"Panel cursor mismatch");
            else {
                row.move=m;
                auto mark=now();
                row.midpoint=batch.score(m.pruned,m.target,allowance-j).value();
                r.seq+=now()-mark;
                mark=now();
                auto rec=large?large->next(m,allowance-j):std::nullopt;
                if(rec) {cached=true;++r.fast_rec;}
                else rec=dtl.evaluate(view,0);
                row.raw_rec=rec->log_likelihood;
                row.raw_asc=rec->log_ascertainment_correction;
                r.serial_rec+=now()-mark;
            }
            auto& s=row.score;
            const bool midpoint=std::isfinite(row.midpoint);
            s.sequence=midpoint?row.midpoint:sequence.evaluate(view);
            row.cached=cached;
            s.reconciliation=row.raw_rec;
            s.ascertainment_correction=row.raw_asc;
            s.parameter_prior=eta_regularization(0,0);
            s.update_objective();
            // Same incumbent band and ordered recheck as evaluate_placement.
            // T=0 workers have already evaluated the ordinary reconciliation.
            if((midpoint || cached) && s.objective>=r.incumbent-1.e-6) {
                const auto mark=now();
                if(cached) {
                    const auto exact=dtl.evaluate(view,0);
                    s.reconciliation=exact.log_likelihood;
                    s.ascertainment_correction=exact.log_ascertainment_correction;
                }
                s.sequence=sequence.evaluate(view);
                s.update_objective();
                row.recheck=true;
                ++r.rechecks;
                r.verify+=now()-mark;
            }
            check(valid_candidate_score(s) && std::isfinite(s.objective) &&
                  std::isfinite(s.ascertainment_correction),"Invalid or unresolved zero-edge score");
            if(s.objective>r.best+1.e-8) {r.best=s.objective;r.winner=j+1;}
            for(unsigned k=0;k<3;++k) keep_candidate_score_prefix(r.ranks[k],Rank{j,s},k,k?4:8);
        }
        offset+=width;
    }
    r.wall=timed.wall();
    r.cpu=timed.used();
    r.cuts=activity.batch_cuts;
    r.joins=dtl.cache_statistics().joins;
    for(const auto& model:models) r.joins+=model->cache_statistics().joins;
    check(activity.peak()<=c.workers,"Worker cap exceeded");
    std::cout<<"pair="<<pair<<" arm="<<(trial?"trial":"base")<<" setup="<<r.setup
        <<" setup_cpu="<<r.setup_cpu<<" wall="<<r.wall<<" cpu="<<r.cpu<<" cores="<<r.cpu/r.wall
        <<" seq="<<r.seq<<" serial_rec="<<r.serial_rec<<" parallel_rec="<<r.parallel_rec
        <<" wait="<<r.wait<<" recheck_s="<<r.verify
        <<" other="<<r.wall-r.seq-r.verify-r.wait-r.serial_rec
        <<" panels="<<r.panels<<" fallback="<<r.fallbacks<<" cuts="<<r.cuts
        <<" shared_blocks="<<activity.shared_blocks<<" full_blocks="<<activity.full_blocks
        <<" peak_active="<<activity.peak()<<" peak_MiB="<<process_peak_bytes()/1048576.
        <<" patterns="<<sequence.pattern_count()<<" neighborhood="<<total<<" evaluations="<<r.rows.size()
        <<" rechecks="<<r.rechecks<<" fast_rec="<<r.fast_rec<<" joins="<<r.joins
        <<" winner="<<r.winner<<" best="<<std::setprecision(17)<<r.best<<std::setprecision(7)<<std::endl;
    return r;
}

bool exact(double a,double b) {return std::bit_cast<std::uint64_t>(a)==std::bit_cast<std::uint64_t>(b);}
void compare(const Run& a,const Run& b) {
    check(a.rows.size()==b.rows.size() && a.cuts==b.cuts && a.rechecks==b.rechecks &&
          a.fast_rec==b.fast_rec && a.winner==b.winner && exact(a.best,b.best) &&
          exact(a.incumbent,b.incumbent),"Count or winner mismatch");
    for(size_t i=0;i<a.rows.size();++i) {
        const auto& x=a.rows[i];
        const auto& y=b.rows[i];
        if(!same(x.move,y.move) || !exact(x.midpoint,y.midpoint) || !exact(x.raw_rec,y.raw_rec) ||
           !exact(x.raw_asc,y.raw_asc) || x.cached!=y.cached ||
           !exact(x.score.sequence,y.score.sequence) || !exact(x.score.reconciliation,y.score.reconciliation) ||
           !exact(x.score.ascertainment_correction,y.score.ascertainment_correction) ||
           !exact(x.score.objective,y.score.objective) || x.recheck!=y.recheck)
            throw std::runtime_error("Ordered score mismatch at "+std::to_string(i));
    }
    std::cout<<"bit_exact="<<a.rows.size()<<" top1";
    std::vector<size_t> order(a.rows.size());
    for(unsigned k=0;k<3;++k) {
        const auto n=a.ranks[k].size();
        check(n==b.ranks[k].size(),"Rank size mismatch");
        for(size_t i=0;i<n;++i) check(a.ranks[k][i].ordinal==b.ranks[k][i].ordinal,"Heap mismatch");
        candidate_score_prefix(order,a.rows,k,n);
        for(size_t i=0;i<n;++i)
            check(std::ranges::any_of(b.ranks[k],[&](const auto& entry){return entry.ordinal==order[i];}),
                  "Rank prefix differs from stable order");
        std::cout<<' '<<order[0]+1;
    }
    std::cout<<" wall_ratio="<<b.wall/a.wall<<" cpu_ratio="<<b.cpu/a.cpu<<std::endl;
}

// Untimed. Rebuild the placements independently of the view and worker caches.
// Cover the first occurrence of each zero target (bounded on other inputs).
void audit(const Input& x,const Run& r,std::set<size_t> sample) {
    if(r.winner) sample.insert(r.winner-1);
    sample.insert(0);
    sample.insert(r.rows.size()-1);
    std::set<NodeId> targets;
    for(size_t i=0;i<r.rows.size() && targets.size()<8;++i) {
        const auto id=r.rows[i].move.target;
        if(x.tree.nodes[id].length==0. && targets.insert(id).second) sample.insert(i);
    }
    UndatedDtl dtl(x.species,x.quality,x.mapping,x.rates,"uniform",true,true,false);
    SequenceLikelihood seq(x.data,x.model,false,false,128);
    const auto cold=score_tree(x.tree,seq,&dtl,0);
    check(std::abs(cold.objective-r.incumbent)<1.e-7,"Fresh incumbent mismatch");
    double error=0.;
    for(auto i:sample) {
        const auto& row=r.rows.at(i);
        auto tree=x.tree;
        apply_spr(tree,row.move);
        const auto score=score_tree(tree,seq,&dtl,0);
        auto verify=[&](double a,double b) {
            if(!(std::abs(a-b)<1.e-7))
                throw std::runtime_error("Fresh score mismatch at "+std::to_string(i+1));
            error=std::max(error,std::abs(a-b));
        };
        verify(score.sequence,row.score.sequence);
        verify(score.reconciliation,row.score.reconciliation);
        verify(score.ascertainment_correction,row.score.ascertainment_correction);
        verify(score.objective,row.score.objective);
    }
    std::cerr<<"fresh="<<sample.size()<<" zero_targets="<<targets.size()<<" max_abs="<<error<<'\n';
}

// Ordinary per-view evaluations on a new cursor. The midpoint arithmetic
// can round differently. Use this only as a check, never to rank or retie.
void scalar_check(const Input& x,const Run& r) {
    UndatedDtl dtl(x.species,x.quality,x.mapping,x.rates);
    SequenceLikelihood seq(x.data,x.model,true,true);
    SprCandidates cursor(x.tree);
    double error=0.;
    for(const auto& row:r.rows) {
        check(cursor.next() && same(cursor.move(),row.move),"Wrong scalar ordinal");
        const auto view=cursor.view();
        const auto rec=dtl.evaluate(view,0);
        const auto value=seq.evaluate(view);
        const double diff=std::abs(row.score.sequence-value);
        check(diff<1.e-7 && std::abs(row.score.reconciliation-rec.log_likelihood)<1.e-7 &&
              std::abs(row.score.ascertainment_correction-rec.log_ascertainment_correction)<1.e-7 &&
              std::abs(row.score.objective-(value+rec.log_likelihood))<1.e-7,"Scalar score mismatch");
        error=std::max(error,diff);
    }
    std::cerr<<"scalar="<<r.rows.size()<<" max_seq_abs="<<error<<'\n';
}

void hazards(Input x,bool conflict) {
    for(auto& node:x.tree.nodes) {
        if(conflict && node.label=="g4") node.length=0.;
        if(!conflict && node.label=="g0") x.tree.nodes[*node.parent].length=0.;
    }
    bool refused=false;
    try {x.prepare(0);} catch(const std::runtime_error&) {refused=true;}
    check(refused,"Hazardous source admitted");
    SequenceLikelihood seq(x.data,x.model,false);
    ZeroLengthSpr zeros(x.tree,seq.compressed_patterns());
    const double source=seq.evaluate(x.tree);
    SprCandidates cursor(x.tree);
    for(unsigned i=0;i<8 && cursor.next();++i) {
        if(conflict ? !zeros.impossible(cursor.move()) : !zeros.same_component(cursor.move())) continue;
        const double value=seq.evaluate(cursor.tree());
        check(std::isfinite(source) && (conflict ? value==-INFINITY : std::abs(value-source)<1.e-7),
              "Unexpected zero-edge semantics");
        return;
    }
    throw std::runtime_error("Missing zero-edge witness");
}

void self_test() {
    const auto x=fixture();
    Config c{18323,9001,8,4};
    const auto base=scan(x,c,false,1);
    auto b=scan(x,c,true,1);
    check(b.panels==2 && !b.fallbacks && b.winner && b.rechecks,"Incomplete trial or missing recheck");
    compare(base,b);
    check(exact(b.rows[0].score.objective,b.rows[1].score.objective) && b.winner==1,"Lost first tied winner");
    audit(x,b,{0,1,2249,2250,8190,9000,9001,18322});
    scalar_check(x,b);
    hazards(x,true);
    hazards(x,false);
    c.fault=Fault::launch;
    auto retry=scan(x,c,true,2);
    check(retry.fallbacks==1 && retry.panels==1,"Missing safe fallback");
    compare(base,retry);
    c.fault=Fault::worker;
    bool failed=false;
    try {scan(x,c,true,3);} catch(const WorkerFailure&) {failed=true;}
    check(failed,"Scoring failure was swallowed");
    auto positive=x;
    positive.prepare(1.e-6);
    c.fault=Fault::none;
    const auto control=scan(positive,c,false,4);
    const auto ordinary=scan(positive,c,true,4);
    check(!ordinary.panels && ordinary.fast_rec,"Positive transfer control missed");
    compare(control,ordinary);
    std::cout<<"self-test passed\n";
}

template<class T> T number(std::string_view text,T limit) {
    T value{};
    auto end=text.data()+text.size();
    auto [ptr,err]=std::from_chars(text.data(),end,value);
    check(err==std::errc{} && ptr==end && value>=0 && value<=limit,"Invalid numeric argument");
    return value;
}
} // namespace

int main(int argc,char** argv) {
    try {
        std::cout<<std::setprecision(7);
        if(argc==2 && std::string_view(argv[1])=="--self-test") {self_test();return 0;}
        if(argc<6 || argc>10) {
            std::cerr<<"usage: probe --self-test | DIR dna|aa COUNT WORKERS PAIRS [SITES [T [REC_LANES [PANEL]]]]\n";
            return 2;
        }
        Config c{number(argv[3],1000000u),320000,number(argv[4],8u),0};
        const int pairs=number(argv[5],20);
        const auto sites=argc>6?number(argv[6],100000u):0;
        const auto transfer=argc>7?number(argv[7],1.):0.;
        c.companions=argc>8?number(argv[8],4u):c.workers/2;
        if(argc>9) c.panel=number(argv[9],320000u);
        check(c.count && c.panel && c.workers && c.companions<c.workers && pairs,"Invalid run limits");
        const Watch input;
        const auto x=load(argv[1],argv[2],sites,transfer);
        std::cout<<"load="<<input.wall()<<" tips="<<x.mapping.size()<<" species="<<x.quality.species.size()
            <<" sites="<<x.data.sites<<" D="<<x.rates.duplication<<" T="<<transfer<<" L="<<x.rates.loss
            <<" eta=0 workers="<<c.workers<<" requested_rec="<<c.companions<<" panel="<<c.panel<<std::endl;
        for(int i=0;i<=pairs;++i) {
            const bool reverse=i%2==0;
            const auto first=scan(x,c,reverse,i);
            const auto second=scan(x,c,!reverse,i);
            compare(reverse?second:first,reverse?first:second);
            if(i==0) {
                audit(x,second,{});
#ifdef AIOI_SPR_SCALAR_AUDIT
                scalar_check(x,second);
#endif
            }
        }
    } catch(const std::exception& e) {
        std::cerr<<"probe failed: "<<e.what()<<'\n';
        return 1;
    }
}
