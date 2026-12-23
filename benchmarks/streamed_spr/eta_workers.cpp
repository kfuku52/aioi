// Disposable probe. Apply eta_workers.patch in a copy before building.
// The production cursor, screen, ordered worker pool and Brent fit are private.
#include "../../src/search/nni.cpp"
#include "aioi/sha256.hpp"
#include <filesystem>
#include <iostream>
#include <stdexcept>

namespace {
using namespace aioi;
using Screen = detail::RootEtaScreen;
constexpr std::size_t budget = 2000000;

void check(bool ok, const char* why) {
    if (!ok) throw std::runtime_error(why);
}

struct Time {
    double wall=0, cpu=0;
    static Time now() { return {detail::monotonic_seconds(),detail::process_cpu_seconds()}; }
    Time operator-(Time b) const { return {wall-b.wall,cpu-b.cpu}; }
    void add(Time t) { wall+=t.wall; cpu+=t.cpu; }
};

struct Input {
    Tree gene, species;
    Alignment alignment;
    std::map<std::string,std::string> mapping;
    DtlParameters rates{.1,.1,.2};
    bool scaled=false;
};

std::string balanced(unsigned i, unsigned n) {
    if (i+1==n) return "g"+std::to_string(i);
    auto m=(i+n)/2;
    return "("+balanced(i,m)+","+balanced(m,n)+")";
}

// The sparse two-depth case from inside_reuse_tests.cpp, with fixed lengths.
Input small() {
    Input in;
    in.scaled=true;
    in.species=parse_newick(balanced(0,256)+";",true);
    in.gene=parse_newick(balanced(0,68)+";",false);
    for (auto& node:in.gene.nodes) if (node.parent) node.length=.075;
    in.alignment.columns=in.alignment.sites=12;
    for (unsigned i=0;i<68;++i) {
        auto label="g"+std::to_string(i);
        unsigned j=i%8==1?i+1:i%8==2?i-1:i;
        in.mapping[label]="g"+std::to_string(j*256/68);
        for (unsigned k=0;k<12;++k)
            in.alignment.masks[label].push_back(1U<<((i+k+i/(k+1))%4));
    }
    return in;
}

Input load(const std::filesystem::path& path, std::string_view type, double transfer) {
    check((type=="dna" || type=="aa") && transfer>0 && transfer<=.3,"Expected dna|aa and 0<T<=0.3");
    Input in;
    in.rates={.1,transfer,transfer==.3?.5:.2};
    in.species=parse_newick(read_text(path/"species.nwk"),true);
    in.gene=parse_newick(read_text(path/"start.nwk"),false);
    in.mapping=parse_mapping(read_text(path/"mapping.tsv"));
    in.alignment=parse_fasta(read_text(path/"alignment.fa"),type);
    check(in.species.nodes.size()==1999 && in.gene.nodes.size()==19999 && !in.gene.unrooted &&
          in.mapping.size()==10000 && in.alignment.masks.size()==10000 &&
          in.alignment.sites==(type=="dna"?1536:768),"Expected rooted X1 B DNA or X1 A protein");
    for (const auto& label:in.gene.leaf_labels())
        check(in.mapping.contains(label) && in.alignment.masks.contains(label),"Taxa differ");
    return in;
}

enum class Mode { baseline, trial, retry, drop };
const char* name(Mode m) {
    return m==Mode::baseline?"baseline":m==Mode::trial?"trial":m==Mode::retry?"retry":"drop";
}

// Every column caller is also join lane 0. Give the remainder to the
// largest masks, breaking equal-size ties in submission order.
unsigned slots(unsigned cap, std::span<const std::size_t> sizes, unsigned lane) {
    const auto n=static_cast<unsigned>(sizes.size());
    unsigned rank=0;
    for (unsigned i=0;i<n;++i)
        if (sizes[i]>sizes[lane] || (sizes[i]==sizes[lane] && i<lane)) ++rank;
    return std::min(4u,cap/n+unsigned(rank<cap%n));
}

struct Column {
    detail::EtaJoinStats stats;
    unsigned requested=1, used=1;
    bool retried=false;
    double seconds=0, eta=0;
    std::vector<unsigned char> mask;
    std::vector<double> values;
};
struct Phase {
    Time elapsed;
    std::size_t waves=0, outer=0, peak=0;
    std::vector<Column> columns;
};

struct Trace final : Screen::Probe {
    Mode mode;
    Time wave, screened;
    std::array<Phase,3> phases;
    std::vector<unsigned char> omitted;
    unsigned depth=0;
    std::size_t first=0;

    Trace(unsigned cap, bool scale, Mode m):mode(m) { width=cap; scaled=scale; }
    void begin(unsigned d, std::size_t count, std::span<const std::size_t> sizes) override {
        auto& p=phases.at(d);
        const auto n=sizes.size();
        check(n && n<=width,"Outer cap exceeded");
        depth=d;
        const bool eligible=mode!=Mode::baseline && d && count>=2 && count<=4 && n==count &&
                            !detail::CpuBudget::wall_remaining() && !detail::CpuBudget::cpu_limited();
        ++p.waves;
        p.outer=std::max(p.outer,n);
        first=p.columns.size();
        p.columns.resize(first+n);
        unsigned assigned=0;
        for (unsigned i=0;i<n;++i) {
            auto& c=p.columns[first+i];
            if (eligible) c.requested=slots(width,sizes,i);
            assigned+=c.requested;
        }
        check(assigned<=width,"Nested cap exceeded");
        wave=Time::now();
    }

    Screen::Samples column(std::size_t lane, const UndatedDtl& dtl, const RootCandidates& roots,
                           double eta, Screen::Mask mask) override {
        auto& c=phases.at(depth).columns.at(first+lane);
        c.eta=eta;
        c.mask.assign(mask.begin(),mask.end());
        check(c.requested==1 || (!mask.empty() && eta>0),"Unexpected inner dispatch");
        const auto start=detail::monotonic_seconds();
        c.stats.scaled=scaled;
        c.stats.fail_inner=mode==Mode::retry && lane==1 && c.requested>1;
        const auto before=dtl.cache_statistics().joins;
        auto result=Screen::sample(dtl,roots,eta,mask,c.requested,&c.used,&c.stats);
        if (eta==0) c.stats.joins=dtl.cache_statistics().joins-before;
        // No partial column survives a failed inner launch or computation.
        if (!result && c.requested>1 && !detail::CpuBudget::expired()) {
            c.retried=true;
            c.stats.fail_inner=false;
            result=Screen::sample(dtl,roots,eta,mask,1,&c.used,&c.stats);
        }
        c.seconds=detail::monotonic_seconds()-start;
        if (result) c.values=*result;
        if (mode==Mode::drop && depth==1 && lane==0) return {};
        return result;
    }
    void end() override {
        auto& p=phases[depth];
        p.elapsed.add(Time::now()-wave);
        std::size_t sum=0;
        for (std::size_t i=first;i<p.columns.size();++i) {
            auto& c=p.columns[i];
            check(c.used>=1 && c.used<=c.requested,"Invalid inner width");
            sum+=c.used;
        }
        p.peak=std::max(p.peak,sum);
        check(sum<=width,"Worker cap exceeded");
    }
    void accepted(const Screen& screen) override {
        omitted=screen.omitted;
        screened=Time::now();
    }
};

struct Result {
    std::string samples, rows;
    std::vector<RootEtaProfile> fits;
    std::size_t winner=0, charged=0, skipped=0, retried=0, scores=0;
    double eta=0, joint=0;
    Time total;
};

void summarize(const Trace& trace, Result& out) {
    for (unsigned d=0;d<3;++d) {
        const auto& p=trace.phases[d];
        std::size_t scores=0, joins=0, parallel=0;
        double seconds=0, kernel=0;
        std::ostringstream lanes;
        for (const auto& c:p.columns) {
            auto count=c.values.size();
            check(count==out.fits.size() && (c.mask.empty() || c.mask.size()==count),"Bad column length");
            if (!c.mask.empty()) for (std::size_t i=0;i<c.values.size();++i)
                if (!c.mask[i]) {
                    check(std::isnan(c.values[i]),"Unrequested score written");
                    --count;
                }
            scores+=count;
            out.retried+=c.retried;
            joins+=c.stats.joins;
            parallel+=c.stats.parallel;
            seconds+=c.seconds;
            kernel+=c.stats.seconds;
            lanes<<" "<<count<<"/"<<c.requested<<"/"<<c.used;
            // Compare in submission order, including mask bits and unused cells.
            auto& bytes=out.samples;
            bytes.push_back(static_cast<char>(d));
            bytes.append(reinterpret_cast<const char*>(&c.eta),sizeof(double));
            if (!c.mask.empty()) bytes.append(reinterpret_cast<const char*>(c.mask.data()),c.mask.size());
            bytes.append(reinterpret_cast<const char*>(c.values.data()),c.values.size()*sizeof(double));
        }
        out.scores+=scores;
        std::cout<<"d"<<d<<" wall="<<p.elapsed.wall<<" cpu="<<p.elapsed.cpu
                 <<" waves="<<p.waves<<" outer_max="<<p.outer<<" slots_max="<<p.peak
                 <<" scores="<<scores<<" joins="<<joins<<" parallel="<<parallel
                 <<" column_s="<<seconds<<" positive_join_s="<<kernel<<" cells/request/used"<<lanes.str()<<'\n';
    }
}

Result pass(const Input& in, const SearchModel& model, const JointScore& base, unsigned width, Mode mode) {
    SearchOptions opt;
    opt.root_search="all";
    opt.max_evaluations=budget;
    opt.spr_scoring_workers=width;
    opt.parallel_root_profiles=true;
    Trace trace(width,in.scaled,mode);
    Result out;
    out.eta=model.eta;
    out.joint=base.objective;
    std::cout<<"arm="<<name(mode)<<" cap="<<width<<" scaled="<<in.scaled<<std::endl;
    const auto begin=Time::now();
    {
        RootCandidates cursor(in.gene);
        auto n=cursor.size().value_or(0);
        check(n==2*in.mapping.size()-3 && budget/n>=64,"Invalid cursor or allowance");
        out.fits.reserve(n);
        RootCacheBudget cache(model.reconciliation,opt.root_cache);
        InsideCacheBudget inside(opt.inside_cache);
        RootInsideReuse reuse(model.reconciliation,in.gene,0.,RootInsideReuse::EtaProfile::active_incumbent);
        RootProfileWorkers pool(model,opt,in.gene,n,&trace);
        check(pool.enabled(),"Ordered pool unavailable");
        while (cursor.next()) {
            auto fit=pool.take(base,budget-out.charged);
            check(fit && fit->complete && fit->evaluations<=budget-out.charged,"Incomplete ordered fit");
            check((trace.omitted.size()==n)==(mode!=Mode::drop),"Unexpected screen availability");
            out.charged+=fit->evaluations;
            out.fits.push_back(*fit);
        }
        check(pool.workers_used()<=width,"Profile cap exceeded");
        check(out.fits.size()==n,"Incomplete cursor");
    }
    auto end=Time::now();
    out.total=end-begin;
    summarize(trace,out);
    std::ostringstream rows;
    rows<<std::setprecision(17);
    for (std::size_t i=0;i<out.fits.size();++i) {
        auto& f=out.fits[i];
        auto s=f.score;
        bool skip=!trace.omitted.empty() && trace.omitted.at(i);
        out.skipped+=skip;
        if (skip) {
            check(f.evaluations==37 && f.eta==model.eta && s.reconciliation==base.reconciliation &&
                  s.objective==-std::numeric_limits<double>::infinity(),"Incorrect omission");
        } else {
            auto exact=s;
            exact.update_objective();
            auto charge=trace.omitted.empty()?0u:32u;
            check(f.evaluations>=charge+5 && f.evaluations<=charge+32 && f.eta>=0 && f.eta<=1 &&
                  std::isfinite(s.objective) && s.objective==exact.objective,"Invalid profile");
            if (s.objective>out.joint+1e-8) { out.winner=i+1; out.eta=f.eta; out.joint=s.objective; }
        }
        rows<<i+1<<'\t'<<f.evaluations<<'\t'<<f.complete<<'\t'<<f.eta<<'\t'<<s.sequence<<'\t'
            <<s.reconciliation<<'\t'<<s.parameter_prior<<'\t'<<s.ascertainment_correction<<'\t'
            <<s.log_mad_root_weight<<'\t'<<s.objective<<'\n';
    }
    out.rows=rows.str();
    auto screen=trace.screened-begin, tail=end-trace.screened;
    std::cout<<"pass wall="<<out.total.wall<<" cpu="<<out.total.cpu;
    if (!trace.omitted.empty())
        std::cout<<" through_screen_wall="<<screen.wall<<" through_screen_cpu="<<screen.cpu
                 <<" tail_wall="<<tail.wall<<" tail_cpu="<<tail.cpu;
    std::cout<<" peak_MiB="<<process_peak_bytes()/1048576.<<" retries="<<out.retried
             <<" scores="<<out.scores<<" roots="<<out.fits.size()<<" skips="<<out.skipped
             <<" fitted="<<out.fits.size()-out.skipped<<" charged="<<out.charged
             <<" edge="<<out.winner<<std::setprecision(17)<<" eta="<<out.eta
             <<" rec="<<(out.winner?out.fits[out.winner-1].score:base).reconciliation
             <<" joint="<<out.joint<<"\nrows="<<sha256(out.rows)<<" samples="<<sha256(out.samples)
             <<std::setprecision(8)<<std::endl;
    if (in.scaled && mode!=Mode::drop) {
        check(out.skipped==128 && out.scores==14*133+8+4 && out.winner,"Scaled coverage changed");
        const auto expected=mode==Mode::baseline?std::min(width,2u):mode==Mode::retry?5u:width;
        check(trace.phases[1].peak==expected && trace.phases[2].peak==1,"Wrong inner width");
    }
    check(out.retried==std::size_t(mode==Mode::retry),"Unexpected serial retry count");
    return out;
}

void compare(const Result& a, const Result& b) {
    check(a.samples==b.samples && a.rows==b.rows && a.charged==b.charged &&
          a.winner==b.winner && a.eta==b.eta && a.joint==b.joint,"Unequal columns, order or profiles");
    std::cout<<"exact=1 rows_checked="<<a.fits.size()<<" samples_checked="<<a.scores
             <<" max_abs_eta=0 max_abs_score=0 first_over_second_wall="<<a.total.wall/b.total.wall
             <<" first_over_second_cpu="<<a.total.cpu/b.total.cpu<<std::endl;
}

void run(const Input& in, unsigned width, std::string_view mode) {
    QualityResult q;
    for (const auto& label:in.species.leaf_labels()) q.species[label].detection=1;
    const auto dt=in.alignment.datatype;
    auto sub=make_substitution(parse_model(dt==Datatype::dna?"GTR+R4":"LG+R4",dt),dt);
    // Bound initial CLV storage. Release it before timing the root-only pass.
    SequenceLikelihood seq(in.alignment,sub,true,true,128);
    UndatedDtl dtl(in.species,q,in.mapping,in.rates);
    check(dtl.supports_positive_nni_workers() && dtl.linear_solver_statistics().contraction_bound<.8 &&
          std::fegetround()==FE_TONEAREST,"Ineligible positive-transfer screen");
    SearchModel model{seq,&dtl,dt==Datatype::dna?.35:.45,{},{}};
    model.profile_root_eta=true;
    auto base=score_tree(in.gene,seq,&dtl,model.eta);
    check(std::isfinite(base.objective),"Nonfinite initial objective");
    seq.release_workspace();
    std::cout<<"datatype="<<datatype_name(dt)<<" T="<<in.rates.transfer<<" L="<<in.rates.loss
             <<" sites="<<in.alignment.sites<<" initial="<<std::setprecision(17)<<base.objective
             <<std::setprecision(8)<<std::endl;
    const bool reverse=mode=="reverse" || mode=="trial";
    auto first=pass(in,model,base,width,reverse?Mode::trial:Mode::baseline);
    if (mode=="baseline" || mode=="trial") return;
    auto second=pass(in,model,base,width,reverse?Mode::baseline:Mode::trial);
    compare(first,second);
    if (!in.scaled) return;

    for (unsigned cap:{1u,3u,7u}) compare(first,pass(in,model,base,cap,Mode::trial));
    const std::array<std::size_t,3> uneven{2,5,4};
    check(slots(8,uneven,0)==2 && slots(8,uneven,1)==3 && slots(8,uneven,2)==3,"Wrong split");
    // A helper allocation failure retries serially. A missing column must
    // discard the whole screen and leave the ordinary profiles usable.
    compare(first,pass(in,model,base,width,Mode::retry));
    auto all=pass(in,model,base,width,Mode::drop);
    auto incumbent=base.objective;
    for (std::size_t i=0;i<first.fits.size();++i) {
        const auto &f=first.fits[i], &g=all.fits[i];
        if (std::isfinite(f.score.objective))
            check(f.eta==g.eta && f.score.objective==g.score.objective &&
                  f.score.reconciliation==g.score.reconciliation && f.evaluations==32+g.evaluations,
                  "Survivor differs from ordinary fit");
        else check(g.score.objective+1<incumbent,"Competitive skipped edge");
        if (g.score.objective>incumbent+1e-8) incumbent=g.score.objective;
    }
    check(first.winner==all.winner && first.eta==all.eta && first.joint==all.joint,"Replay winner changed");
    std::cout<<"self-test passed, including serial retry and 133 unscreened fits\n";
}
}

int main(int argc, char** argv) try {
    if (argc==2 && std::string_view(argv[1])=="--self-test") {
        run(small(),8,"pair");
    } else {
        check(argc==6,"Usage: probe --self-test | DIR dna|aa T WORKERS baseline|trial|pair|reverse");
        const std::string_view width=argv[4], mode=argv[5];
        check(width.size()==1 && width[0]>='1' && width[0]<='8',"Expected 1 to 8 workers");
        check(mode=="pair" || mode=="reverse" || mode=="baseline" || mode=="trial","Unknown mode");
        run(load(argv[1],argv[2],aioi::parse_number(argv[3],"T")),unsigned(width[0]-'0'),mode);
    }
    return 0;
} catch (const std::exception& e) {
    std::cerr<<"eta_workers: "<<e.what()<<'\n';
    return 1;
}
