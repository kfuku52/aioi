// Standalone diagnostic. The ordered worker pool is private to nni.cpp.
#include "../../src/search/nni.cpp"
#include "aioi/sha256.hpp"
#include <charconv>
#include <fstream>
#include <iostream>

#ifdef ROOT_BUFFERS_TRACE
// Only the diagnostic undated.o redirects ordinary operator new calls here.
// All memory still comes from the system operator new. One pass per process.
struct alignas(64) Histogram {
    std::uint64_t calls=0,bytes=0;
    std::array<std::uint64_t,513> bins{};
};
static std::array<Histogram,64> hist;
static std::atomic<unsigned> slots{};
static bool trace_file=false,recording=false; // changed only outside the lifetime of all workers
extern "C" void* count_request(std::size_t n) {
    if(recording) {
        thread_local const unsigned slot=slots++;
        if(slot>=hist.size()) return ::operator new(n);
        auto& h=hist[slot];
        ++h.calls;
        h.bytes+=n;
        if(n<h.bins.size()) ++h.bins[n];
    }
    return ::operator new(n);
}
static void report_requests() {
    Histogram total;
    for(const auto& h:hist) {
        total.calls+=h.calls;
        total.bytes+=h.bytes;
        for(std::size_t i=0;i<h.bins.size();++i) total.bins[i]+=h.bins[i];
    }
    if(slots>hist.size()) throw std::runtime_error("Too many threads for trace");
    if(!total.calls) throw std::runtime_error("Missing trace object");
    std::cerr<<"requests="<<total.calls<<" bytes="<<total.bytes;
    for(std::size_t i=0;i<total.bins.size();++i)
        if(total.bins[i]>=10000) std::cerr<<" n"<<i<<"="<<total.bins[i];
    std::cerr<<'\n';
}
#endif

namespace {
using namespace aioi;
using detail::monotonic_seconds;
using detail::process_cpu_seconds;
void check(bool ok,const char* message) {
    if(!ok) throw std::runtime_error(message);
}
std::string read_file(const std::string& path) {
    std::ifstream in(path,std::ios::binary);
    if(!in) throw std::runtime_error("Cannot read "+path);
    return {std::istreambuf_iterator<char>(in),{}};
}
std::size_t number(std::string_view arg) {
    std::size_t n=0;
    const auto end=arg.data()+arg.size();
    auto result=std::from_chars(arg.data(),end,n);
    check(result.ec==std::errc{} && result.ptr==end && n,"Expected a positive integer");
    return n;
}

struct Input {
    Tree species,gene;
    Alignment alignment;
    std::map<std::string,std::string> mapping;
    DtlParameters rates{.1,.1,.2};
};
struct Pass {
    std::vector<RootEtaProfile> rows;
    JointScore start;
    std::size_t charged=0,pooled=0,best=0,skips=0;
    unsigned workers=1;
    bool complete=false;
    double wall=0,cpu=0,setup=0,first=0,teardown=0;
    std::size_t peak=0;
    TimingSession::WorkerMetrics metrics;
};

// Independent all-fits control. The ordinary pool caps OG42 at four lanes.
// Pre-fund every trial, including endpoints and all Brent steps. No screening.
void all_fits(Pass& p,const Tree& tree,const UndatedDtl& dtl,double eta,std::size_t budget) {
    constexpr unsigned width=8;
    constexpr auto trials=8+root_eta_brent_steps;
    const auto count=tree.nodes.size()-2;
    check(count>=128 && count<=1995 && budget/trials>=count,"fits8 needs a fully funded small tree");
    p.rows.resize(count);
    std::array<std::future<void>,width> jobs;
    for(unsigned lane=0;lane<width;++lane) {
        auto backend=dtl.root_profile_worker();
        check(bool(backend),"Unsupported fits8 backend");
        jobs[lane]=std::async(std::launch::async,[&,lane,worker=std::move(backend)] {
            RootCandidates cursor(tree);
            RootCacheBudget cache(worker.get(),{});
            InsideCacheBudget inside({});
            RootInsideReuse reuse(worker.get(),tree,0.,RootInsideReuse::EtaProfile::active_incumbent);
            for(std::size_t i=0;i<count;++i) {
                check(cursor.next(),"Missing root");
                if(i%width!=lane) continue;
                std::size_t used=0;
                auto fit=profile_root_eta(cursor.view(),*worker,p.start,eta,0.,used,trials);
                check(fit.complete && fit.evaluations==used && used<=trials,"Unfinished fit");
                p.rows[i]=fit;
            }
        });
    }
    for(auto& job:jobs) job.get();
    p.workers=width;
    for(const auto& f:p.rows) p.charged+=f.evaluations;
}

Pass scan(const Input& in,unsigned width,std::size_t budget,bool timed,bool fits8=false) {
    const bool dna=in.alignment.datatype==Datatype::dna;
    auto sub=make_substitution(parse_model(dna?"GTR+R4":"LG+R4",in.alignment.datatype),in.alignment.datatype);
    SequenceLikelihood sequence(in.alignment,sub,true,true);
    QualityResult quality;
    for(const auto& s:in.species.leaf_labels()) quality.species[s].detection=1.;
    UndatedDtl dtl(in.species,quality,in.mapping,in.rates);
    SearchModel model{sequence,&dtl,dna?.35:.45,{},{}};
    model.profile_root_eta=true;
    SearchOptions opt;
    opt.root_search="all";
    opt.spr_scoring_workers=width;
    opt.parallel_root_profiles=width>1;
    opt.max_evaluations=budget;
    Pass p;
    p.start=score_tree(in.gene,sequence,&dtl,model.eta);
    check(std::isfinite(p.start.objective),"Infeasible input");
    const auto count=in.gene.nodes.size()-2;
    p.rows.reserve(count);
    TimingSession timing(timed);
    double setup,collection;
#ifdef ROOT_BUFFERS_TRACE
    recording=trace_file;
#endif
    const double cpu=process_cpu_seconds(),begin=monotonic_seconds();
    if(fits8) {
        setup=begin;
        all_fits(p,in.gene,dtl,model.eta,budget);
        collection=monotonic_seconds();
    } else {
        RootCandidates roots(in.gene);
        check(roots.size()==count,"Unexpected root count");
        RootCacheBudget cache(&dtl,opt.root_cache);
        InsideCacheBudget inside(opt.inside_cache);
        RootInsideReuse reuse(&dtl,in.gene,0.,RootInsideReuse::EtaProfile::active_incumbent);
        RootProfileWorkers profiles(model,opt,in.gene,roots.size());
        setup=monotonic_seconds();
        while(p.charged<budget && roots.next()) {
            auto fit=profiles.take(p.start,budget-p.charged);
            if(fit) {
                ++p.pooled;
                p.charged+=fit->evaluations;
            } else fit=profile_root_eta(roots.view(),dtl,p.start,model.eta,0.,p.charged,budget);
            p.rows.push_back(*fit);
            if(p.rows.size()==1) p.first=monotonic_seconds()-setup;
            if(!fit->complete) break;
        }
        p.workers=profiles.workers_used();
        collection=monotonic_seconds();
    }
    const double end=monotonic_seconds();
#ifdef ROOT_BUFFERS_TRACE
    recording=false;
#endif
    p.cpu=process_cpu_seconds()-cpu;
    p.wall=end-begin;
    p.setup=setup-begin;
    p.teardown=end-collection;
    p.peak=process_peak_bytes();
    p.metrics=timing.worker_metrics();
    p.complete=p.rows.size()==count && p.rows.back().complete;
    check(!p.rows.empty() && p.rows.size()<=count && p.charged<=budget &&
          (p.charged==budget || p.complete),"Incomplete pass");
    double incumbent=p.start.objective;
    std::size_t charges=0;
    for(std::size_t i=0;i<p.rows.size();++i) {
        const auto& fit=p.rows[i];
        auto score=fit.score;
        charges+=fit.evaluations;
        check(fit.evaluations && (fit.complete || i+1==p.rows.size()) &&
              fit.eta>=0 && fit.eta<=1 && score.sequence==p.start.sequence,"Invalid profile");
        if(score.objective==-std::numeric_limits<double>::infinity()) {
            check(fit.complete && fit.eta==model.eta && score.reconciliation==p.start.reconciliation &&
                  score.ascertainment_correction==p.start.ascertainment_correction &&
                  score.parameter_prior==p.start.parameter_prior && score.log_mad_root_weight==p.start.log_mad_root_weight &&
                  fit.evaluations==(count<2000?9:37),"Invalid screen skip");
            ++p.skips;
        } else {
            score.update_objective();
            check(std::isfinite(score.objective) && score.objective==fit.score.objective,"Invalid objective");
            if(fit.complete && score.objective>incumbent+1e-8) {incumbent=score.objective;p.best=i+1;}
        }
    }
    check(charges==p.charged,"Charge mismatch");
    if(timed && p.complete && p.pooled==count)
        check(p.skips==p.metrics.counters[std::size_t(TimingCounter::root_eta_bound_pruned)],"Skip mismatch");
    return p;
}

std::string table(const Pass& p) {
    std::ostringstream out;
    out<<std::setprecision(17);
    std::size_t index=0;
    for(const auto& f:p.rows) {
        const auto& v=f.score;
        out<<++index<<'\t'<<f.evaluations<<'\t'<<f.complete<<'\t'<<f.eta<<'\t'<<v.sequence<<'\t'
           <<v.reconciliation<<'\t'<<v.parameter_prior<<'\t'<<v.ascertainment_correction<<'\t'
           <<v.log_mad_root_weight<<'\t'<<v.objective<<'\n';
    }
    return out.str();
}

void report(const Pass& p,bool timed) {
    std::cerr<<std::setprecision(10)<<"workers="<<p.workers<<" rows="<<p.rows.size()<<" pooled="<<p.pooled
             <<" charged="<<p.charged<<" skips="<<p.skips<<" complete="<<p.complete
             <<" wall="<<p.wall<<" cpu="<<p.cpu<<" peak_MiB="<<p.peak/1048576.;
    if(p.first) std::cerr<<" setup="<<p.setup<<" first="<<p.first<<" rest="<<p.wall-p.setup-p.first-p.teardown
             <<" teardown="<<p.teardown;
    if(timed) {
        auto seconds=[&](TimingPhase phase){return p.metrics.phases[std::size_t(phase)].inclusive_ns*1e-9;};
        auto calls=[&](TimingCounter counter){return p.metrics.counters[std::size_t(counter)];};
        std::cerr<<" screen="<<seconds(TimingPhase::root_eta_bound)<<" wait="<<seconds(TimingPhase::root_profile_wait)
                 <<" profiles_sum="<<seconds(TimingPhase::root_eta_profile)<<" solve_sum="<<seconds(TimingPhase::dtl_linear_solve)
                 <<" grid="<<calls(TimingCounter::root_eta_bound_scores)<<" joins="<<calls(TimingCounter::dtl_joins)
                 <<" raw_hits="<<calls(TimingCounter::dtl_raw_hits)<<" subtree_hits="<<calls(TimingCounter::dtl_subtree_hits);
    }
    std::cerr<<std::setprecision(17)<<" initial="<<p.start.objective<<" edge="<<p.best;
    if(p.best) std::cerr<<" eta="<<p.rows[p.best-1].eta<<" joint="<<p.rows[p.best-1].score.objective;
    std::cerr<<'\n';
}

// Balanced, non-identical subtrees. Even the smallest case reaches the
// ordinary four-lane gate and turns over the 3,840-entry inside/raw LRU.
std::string balanced(unsigned begin,unsigned end) {
    if(end-begin==1) return "g"+std::to_string(begin)+":0.1";
    const auto mid=(begin+end)/2;
    return "("+balanced(begin,mid)+","+balanced(mid,end)+"):0.1";
}
Input scaled(unsigned species,bool dna) {
    constexpr unsigned tips=72;
    const std::string letters=dna?"ACGT":"ARNDCQEGHILKMFPSTWYV";
    Input in;
    in.species=parse_newick(balanced(0,species)+";",true);
    in.gene=parse_newick(balanced(0,tips)+";",false);
    std::string fasta;
    for(unsigned i=0;i<tips;++i) {
        const auto label="g"+std::to_string(i);
        in.mapping[label]="g"+std::to_string((i*5+i/species)%species);
        fasta+=">"+label+"\n";
        for(unsigned j=0;j<24;++j) fasta+=letters[(i+j+i/(j+1))%letters.size()];
        fasta+='\n';
    }
    in.alignment=parse_fasta(fasta,dna?"dna":"aa");
    if(!dna) in.rates={.12,.07,.15};
    return in;
}

// The original backend never recycles, even in an active scan. Match its
// operations, byte charges and evictions before and after changing limits.
void check_lane(const Input& in) {
    QualityResult quality;
    for(const auto& label:in.species.leaf_labels()) quality.species[label].detection=1.;
    UndatedDtl reference(in.species,quality,in.mapping,in.rates);
    auto lane=reference.root_profile_worker();
    check(bool(lane),"Missing lane");
    for(unsigned pass=0;pass<3;++pass) {
        InsideCacheLimits limits;
        if(pass==1) limits.entries=64;
        InsideCacheBudget cache(limits);
        RootCandidates cursor(in.gene);
        RootInsideReuse a(&reference,in.gene,0.,RootInsideReuse::EtaProfile::active_incumbent);
        RootInsideReuse b(lane.get(),in.gene,0.,RootInsideReuse::EtaProfile::active_incumbent);
        for(unsigned i=0;i<24;++i) {
            check(cursor.next(),"Missing test edge");
            for(double eta:{.2,1.,0.,.35+.01*i,.73-.01*i}) {
                auto x=reference.evaluate(cursor.view(),eta),y=lane->evaluate(cursor.view(),eta);
                auto r=reference.cache_statistics(),s=lane->cache_statistics();
                check(x.log_likelihood==y.log_likelihood && x.bilinear_operations==y.bilinear_operations &&
                      r.joins==s.joins && r.raw_join_hits==s.raw_join_hits && r.lru_evictions==s.lru_evictions &&
                      r.bytes==s.bytes && r.entries==s.entries && s.entries<=limits.entries && s.bytes<=limits.bytes,
                      "Lane score, work or cache mismatch");
            }
        }
        bool rejected=false;
        try { (void)lane->evaluate(cursor.view(),-1.); }
        catch(const Error& e) {rejected=e.code()==ExitCode::input;}
        check(rejected,"Invalid eta accepted");
        const auto stats=lane->cache_statistics();
        check(stats.lru_evictions>0,"Expected eviction");
        std::cout<<"limit="<<limits.entries<<" evictions="<<stats.lru_evictions<<" bytes="<<stats.bytes<<'\n';
    }
}

void self_test() {
    for(unsigned species:{16,24,32}) {
        const auto in=scaled(species,species!=24);
        auto parallel=scan(in,8,2000000,true);
        const auto serial=scan(in,1,2000000,false);
        const auto n=serial.rows.size();
        check(n==141 && parallel.rows.size()==n && parallel.pooled==n && !serial.pooled &&
              parallel.workers==(species==32?8:4),"Wrong worker dispatch");
        check(parallel.metrics.counters[std::size_t(TimingCounter::root_eta_bound_scores)]==9*n &&
              parallel.metrics.counters[std::size_t(TimingCounter::dtl_joins)]>parallel.workers*4096,
              "Missing screen or insufficient cache turnover");
        // Remove only the documented grid charges before direct scalar replay.
        double incumbent=serial.start.objective;
        for(std::size_t i=0;i<n;++i) {
            auto& f=parallel.rows[i];
            const auto& ref=serial.rows[i];
            if(!std::isfinite(f.score.objective)) {
                check(ref.score.objective<=incumbent+1e-8,"Competitive skip");
                f=ref;
            } else {
                check(f.evaluations==ref.evaluations+9,"Screen charge");
                f.evaluations-=9;
            }
            if(ref.score.objective>incumbent+1e-8) incumbent=ref.score.objective;
        }
        check(parallel.best==serial.best && table(parallel)==table(serial),"Scalar profile mismatch");
        std::cout<<"species="<<species<<" workers="<<parallel.workers<<" exact_fits="<<n-parallel.skips<<" checked_skips="<<parallel.skips<<'\n';
    }
    auto in=scaled(24,true);
    check_lane(in);
    check(table(scan(in,8,2000000,false,true))==table(scan(in,1,2000000,false)),"Eight-lane replay");
    for(unsigned cap:{1,421}) {
        const auto p=scan(in,8,cap,false);
        check(p.charged==cap && (cap==1?!p.pooled:p.pooled && p.pooled<p.rows.size()) &&
              table(p)==table(scan(in,1,cap,false)),"Budget or scalar tail mismatch");
    }
    in.rates.transfer=0;
    auto fallback=scan(in,8,421,false);
    check(!fallback.pooled && table(fallback)==table(scan(in,1,421,false)),"Ineligible solver mismatch");
    std::cout<<"short budgets and fallback passed\n";
}
} // namespace

int main(int argc,char** argv) try {
    if(argc==2 && std::string_view(argv[1])=="--self-test") {self_test();return 0;}
    check(argc==6 || argc==7,"usage: probe --self-test | DIR dna|aa 1|4|8 BUDGET plain|timed|fits8 [compare.tsv]");
    const std::string path=std::string(argv[1])+"/",dt=argv[2],mode=argv[5];
    const auto width=number(argv[3]),budget=number(argv[4]);
    check((dt=="dna" || dt=="aa") && (width==1 || width==4 || width==8) &&
          (mode=="plain" || mode=="timed" || (mode=="fits8" && width==8)),"Invalid options");
    Input in{parse_newick(read_file(path+"species.nwk"),true),parse_newick(read_file(path+"start.nwk"),false),
             parse_fasta(read_file(path+"alignment.fa"),dt),parse_mapping(read_file(path+"mapping.tsv"))};
    check(in.mapping.size()==in.gene.leaf_labels().size() && in.mapping.size()==in.alignment.masks.size() &&
          in.mapping.size()>=3 && !in.gene.unrooted,"Invalid fixture");
#ifdef ROOT_BUFFERS_TRACE
    trace_file=true;
#endif
    std::cerr<<"mode="<<mode<<" requested="<<width<<" budget="<<budget<<" sites="<<in.alignment.sites<<' ';
    auto p=scan(in,static_cast<unsigned>(width),budget,mode=="timed",mode=="fits8");
#ifdef ROOT_BUFFERS_TRACE
    report_requests();
#endif
    report(p,mode=="timed");
    const auto rows=table(p);
    if(argc==7) check(rows==read_file(argv[6]),"Ordered profiles differ");
    std::cerr<<"sha256="<<sha256(rows)<<" compared="<<(argc==7?p.rows.size():0)<<'\n';
    std::cout<<rows;
    check(bool(std::cout.flush()),"Write failed");
    return 0;
} catch(const std::exception& e) {
    std::cerr<<e.what()<<'\n';
    return 1;
}
