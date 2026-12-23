// Standalone adaptive screen and seeded Brent trial.
#include "../../src/search/nni.cpp"
#include "aioi/sha256.hpp"
#include <bit>
#include <iostream>
#include <semaphore>

namespace {
using namespace aioi;
using Screen = detail::RootEtaScreen;
using Budget = detail::CpuBudget;
using detail::monotonic_seconds;
using detail::process_cpu_seconds;
using Scores = std::vector<double>;
using Layout = std::vector<std::array<unsigned,2>>;
constexpr std::size_t MiB = 1 << 20;
#ifdef __APPLE__
constexpr auto limit = 6144*MiB;
#else
constexpr auto limit = 18432*MiB;
#endif

void check(bool ok, const char* message) {
    if (!ok) throw std::runtime_error(message);
}

struct Input {
    Tree species, gene;
    QualityResult quality;
    std::map<std::string,std::string> mapping;
    DtlParameters rates{.1,.1,.2};
};

// Reproduce directional_root_likelihoods' two outputs per native edge.
// (0, species) is a terminal. Otherwise store the two ordered incoming
// direction numbers, one-based. This also fixes X1 grandchild order.
Layout layout(const RootCandidates& roots, const std::map<std::string,unsigned>& species) {
    const auto& adj = roots.adjacency();
    std::vector<std::array<unsigned,3>> out(adj.size());
    unsigned n = 0;
    for (NodeId a=0; a<adj.size(); ++a) {
        check(adj[a].size()<=3,"Nonbinary adjacency");
        for (std::size_t j=0; j<adj[a].size(); ++j) {
            auto b = adj[a][j].first;
            if (b<=a) continue;
            auto k = std::ranges::find_if(adj[b],[&](auto e){return e.first==a;});
            check(k!=adj[b].end(),"Broken adjacency");
            out[a][j] = n++;
            out[b].at(k-adj[b].begin()) = n++;
        }
    }
    Layout key(n);
    for (NodeId a=0; a<adj.size(); ++a) {
        auto d = adj[a].size();
        for (unsigned j=0; j<d; ++j) {
            auto& pair = key[out[a][j]];
            if (d==1) pair = {0,species.at(roots.tree().nodes[a].label)};
            else {
                check(d==3,"Nonbinary vertex");
                unsigned i = 0;
                for (unsigned k=0; k<3; ++k) if (k!=j) pair[i++] = 1+(out[a][k]^1);
            }
        }
    }
    return key;
}

struct Column {
    double eta;
    Scores scores; // Native NaNs mark exactly the unrequested cells.
    std::size_t requested;
    bool reused;
    bool matches(double e, Screen::Mask mask) const {
        if (eta!=e) return false;
        if (mask.empty()) return requested==scores.size();
        for (std::size_t i=0; i<mask.size(); ++i)
            if (bool(mask[i])!=std::isfinite(scores[i])) return false;
        return true;
    }
};
struct Page {
    Layout key;
    std::array<std::vector<Column>,8> lanes;
};
struct Pass {
    std::size_t pruned=0;
    bool first=false;
    std::size_t requests=0, physical=0, sparse=0, retained=0, hits=0, charge=0, winner=0;
    double eta=0, best=0, screen=0, fit=0, cpu=0, fit_cpu=0;
    std::string proof, starts;
};

bool admitted(std::size_t n, unsigned width, std::size_t trials, std::size_t bytes=limit) {
    return n && n<=19997 && width && width<=8 && trials/64>=n &&
        (512+2*640+width*(1536+256))*MiB<=bytes && !MemoryBudget::current() &&
        !Budget::cpu_limited() && !Budget::expired() && Budget::wall_remaining().value_or(900)>=900 &&
        std::fegetround()==FE_TONEAREST;
}

// Pages and windows cannot outlive their immutable model generation.
class Generation {
    std::map<std::string,unsigned> species;
    const UndatedDtl backend;
    std::array<std::shared_ptr<const Page>,2> pages{};
    std::array<std::unique_ptr<UndatedDtl>,2> windows;
    const unsigned width;
    const bool reuse, hybrid;
public:
    Generation(const Input& in, unsigned w, std::string_view arm) :
        backend(in.species,in.quality,in.mapping,in.rates), width(w),
        reuse(arm!="cold"), hybrid(arm=="hybrid") {
        std::map<std::string,unsigned> ids;
        for (auto& name : in.species.leaf_labels()) ids.emplace(name,unsigned(ids.size()));
        for (auto& [gene,s] : in.mapping) species.emplace(gene,ids.at(s));
        check(backend.supports_positive_nni_workers() &&
              backend.linear_solver_statistics().contraction_bound<.8,"Ineligible solver");
    }
    Layout key(const Tree& t) const {return layout(RootCandidates(t),species);}
    Pass run(const Tree& tree, SequenceLikelihood& seq, double eta, double penalty=0,
             std::optional<double> hint={}, std::atomic_bool* cancel=nullptr,
             std::size_t remaining=std::numeric_limits<std::size_t>::max()) try {
        const auto n = 2*species.size()-3;
        check(admitted(n,width,remaining) && !tree.unrooted && tree.nodes.size()==n+2,"Ineligible screen");
        SearchModel model{seq,&backend,eta,{},{},penalty,true,nullptr,hint};
        const auto base = score_tree(tree,seq,&backend,eta,penalty);
        check(std::isfinite(base.objective),"Nonfinite incumbent");
        Pass p;
        auto page=std::make_shared<Page>();
        const auto cpu = process_cpu_seconds(), begin = monotonic_seconds();
        const RootCandidates roots(tree);
        check(roots.size()==n,"Unexpected or duplicate tips");
        const auto& adj = roots.adjacency();
        std::size_t cherries = 0;
        for (auto& v : adj) if (v.size()==3 && std::ranges::count_if(v,[&](auto e){
            return adj[e.first].size()==1;
        })==2) ++cherries;
        const auto degree = tree.nodes.size()-species.size()-(cherries?cherries-1:0);
        const Page* prior = nullptr;
        if (reuse) {
            page->key = layout(roots,species);
            for (auto& old : pages) if (old && old->key==page->key) prior=old.get();
        }

        const auto grid = Screen::large_grid();
        std::array<std::unique_ptr<UndatedDtl>,8> workers;
        for (auto& worker : workers) worker=backend.positive_nni_worker();
        std::counting_semaphore<8> slots(width);
        const auto stopped = [&]{return (cancel && cancel->load()) || Budget::expired();};
        auto sample = [&](std::size_t lane, double e, Screen::Mask mask) -> Screen::Samples {
            slots.acquire();
            struct Release {std::counting_semaphore<8>& s; ~Release(){s.release();}} release{slots};
            if (stopped()) return {};
            Screen::Samples values;
            if (prior) for (auto& group : prior->lanes) for (auto& c : group)
                if (c.matches(e,mask)) values=c.scores;
            const bool cached = bool(values);
            if (!cached) {
                if (hybrid && mask.empty() && (e==grid[0] || e==grid[4])) {
                    // A matching start always runs in a later wave.
                    auto& worker = windows[e==grid[4]];
                    if (!worker) worker=backend.positive_nni_worker();
                    values=worker->candidate_root_likelihoods(roots,e,1);
                } else values=Screen::sample(*workers[lane],roots,e,mask);
            }
            if (!values || values->size()!=n || stopped()) return {};
            std::size_t count=0;
            for (std::size_t i=0; i<n; ++i) {
                if (mask.empty() || mask[i]) {
                    if (!std::isfinite((*values)[i])) return {};
                    ++count;
                } else if (!std::isnan((*values)[i])) return {};
            }
            // Same audit copy in both arms.
            page->lanes[lane].push_back({e,*values,count,cached});
            return values;
        };
        auto screen = Screen::compute(model,base,n,degree,grid,sample);
        check(screen && !stopped(),"Incomplete or cancelled screen");
        if (reuse) {
            if (prior!=pages[0].get() || !prior) pages[1]=pages[0];
            pages[0]=page;
            for (auto& saved : pages) if (saved) {
                p.retained+=saved->key.capacity()*sizeof(Layout::value_type);
                for (auto& lane : saved->lanes) for (auto& c : lane)
                    p.retained+=c.scores.capacity()*sizeof(double);
            }
            check(p.retained<=14*MiB,"Page limit exceeded");
            for (auto& w : windows) if (w) {
                check(w->working_memory_bytes()<=640*MiB,"Window too large");
                p.retained+=w->working_memory_bytes();
                p.hits+=w->cache_statistics().subtree_hits;
            }
        }
        const auto split = monotonic_seconds();
        p.cpu=process_cpu_seconds()-cpu;
        p.screen=split-begin;
        p.first=screen->omitted.front();
        p.pruned=std::ranges::count(screen->omitted,1);
        RootCandidates cursor(tree);
        RootInsideReuse inside(workers[0].get(),tree,0.,RootInsideReuse::EtaProfile::active_incumbent);
        p.eta=eta; p.best=base.objective;
        std::string bytes;
        auto append = [&](double x) {
            auto bits=std::bit_cast<std::uint64_t>(x);
            for (int j=0;j<8;++j) bytes+=char(bits>>(8*j));
        };
        append(base.objective);
        for (std::size_t r=0; r<n; ++r) {
            check(cursor.next() && !stopped(),"Interrupted cursor");
            p.charge+=32;
            bytes+=char(screen->omitted[r]);
            if (screen->omitted[r]) {p.charge+=screen->seeds.size(); continue;}
            std::size_t trials=0;
            const auto fit=profile_root_eta_impl(cursor.view(),*workers[0],base,eta,penalty,
                trials,32,0,0,hint,nullptr,cancel,&screen->seeds,r);
            check(fit.complete && trials==fit.evaluations,"Incomplete Brent profile");
            p.charge+=trials;
            bytes+=char(trials);
            append(fit.eta); append(fit.score.reconciliation); append(fit.score.objective);
            if (fit.score.objective>p.best+1e-8) {
                p.winner=r+1; p.eta=fit.eta; p.best=fit.score.objective;
            }
        }
        p.fit=monotonic_seconds()-split;
        p.fit_cpu=process_cpu_seconds()-cpu-p.cpu;
        check(!stopped() && p.charge<=64*n && p.charge<=remaining && process_peak_bytes()<limit,"Budget exceeded");

        std::ostringstream starts;
        starts<<std::setprecision(17);
        for (auto& [e,v] : screen->seeds) {
            starts<<e<<',';
            append(e);
            for (double x : v) append(x);
        }
        p.starts=starts.str();
        for (auto& lane : page->lanes) for (auto& c : lane) {
            p.requests+=c.requested;
            if (!c.reused) p.physical+=c.requested;
            if (c.requested<n) p.sparse+=c.requested;
            append(c.eta);
            for (double x : c.scores) append(x);
        }
        p.proof=std::move(bytes);
        return p;
    } catch (...) {
        windows={}; pages={};
        throw;
    }
};

std::string balanced(int a, int b, bool triples=false) {
    const auto label=[](int i){return "g"+std::to_string(i);};
    if (b-a==1) return triples ? "(("+label(3*a)+","+label(3*a+1)+"),"+label(3*a+2)+")" : label(a);
    const int mid=(a+b)/2;
    return "("+balanced(a,mid,triples)+","+balanced(mid,b,triples)+")";
}

Input load(const std::string& path, double transfer, unsigned tips=0) {
    Input in;
    in.rates.transfer=transfer;
    if (path=="scaled" || path=="cutoff") {
        const int copies=path=="scaled"?3:1;
        in.species=parse_newick(balanced(0,256)+";",true);
        in.gene=parse_newick(balanced(0,68,copies==3)+";",false);
        for (int i=0; i<68*copies; ++i) {
            const int k=i/copies;
            const int j=k%8==1?k+1:k%8==2?k-1:k;
            in.mapping["g"+std::to_string(i)]="g"+std::to_string(j*256/68);
        }
    } else {
        in.species=parse_newick(read_text(path+"/species.nwk"),true);
        in.gene=parse_newick(read_text(path+"/start.nwk"),false);
        in.mapping=parse_mapping(read_text(path+"/mapping.tsv"));
        check(in.mapping.size()==10000 && in.species.nodes.size()==1999,"Expected 10k/1k fixture");
    }
    if (tips) {
        check(in.mapping.size()==10000,"Subsampling requires 10k");
        auto labels=in.gene.leaf_labels();
        std::ranges::sort(labels);
        auto all=std::move(in.mapping);
        in.mapping.clear();
        for (unsigned i=0; i<tips; ++i) {
            auto& g=labels.at(i*10000/tips);
            in.mapping.emplace(g,all.at(g));
        }
        auto subset=[&](auto&& self, NodeId id)->std::string {
            const auto& v=in.gene.nodes.at(id);
            if (v.leaf()) return in.mapping.contains(v.label)?v.label:"";
            auto l=self(self,v.children.at(0)),r=self(self,v.children.at(1));
            return l.empty()?r:r.empty()?l:"("+l+","+r+")";
        };
        in.gene=parse_newick(subset(subset,in.gene.root)+";",false);
    }
    for (auto& node : in.gene.nodes) if (node.parent) node.length=.075;
    for (auto& s : in.species.leaf_labels()) in.quality.species[s].detection=1.;
    check(RootCandidates(in.gene).size()==2*in.mapping.size()-3,"Wrong genealogy");
    for (auto& g : in.gene.leaf_labels()) check(in.mapping.contains(g),"Unmapped gene");
    return in;
}

SequenceLikelihood sequence(const Input& in) {
    Alignment a;
    a.sites=a.columns=12;
    unsigned i=0;
    for (auto& [label,s] : in.mapping) {
        for (unsigned j=0; j<12; ++j) a.masks[label].push_back(1u<<((i+j+i/(j+1))%4));
        ++i;
    }
    return SequenceLikelihood(a,make_substitution(parse_model("JC",a.datatype),a.datatype));
}

// Called after the preceding pass.
Tree edit(const Tree& t, int move) {
    if (move==6) {
        SprCandidates spr(t,4);
        check(spr.next(),"No SPR");
        return spr.tree();
    }
    NniCandidates nni(t);
    for (int j=0; j<=59*(move-1); ++j) check(nni.next(),"No NNI");
    return nni.tree();
}

void trial(const Input& in, unsigned width, bool walk, std::string_view mode, int repeats, int warmups) {
    const auto sep=mode.find('-');
    const bool paired=sep!=mode.npos;
    const std::array arms{mode.substr(0,sep),mode.substr(sep+1)};
    std::vector<std::string> reference;
    for (int rep=1-warmups; rep<=repeats; ++rep) for (int i=0; i<=int(paired); ++i) {
        auto arm=arms[paired && (rep%2==0) ? 1-i : i];
        auto seq=sequence(in);
        Generation g(in,width,arm);
        Tree t=in.gene;
        double eta=.35, wall=0, fit=0, cpu=0, fit_cpu=0;
        std::size_t total=0, work=0, charges=0, retained=0;
        for (int move=0; move<=(walk?7:6); ++move) {
            if (move && move<=6) t=edit(walk?t:in.gene,move);
            auto p=g.run(t,seq,eta,0.,{},nullptr,64*(2*in.mapping.size()-3));
            if (reference.size()==std::size_t(move)) reference.push_back(p.proof);
            else check(reference.at(move)==p.proof,"Screen or profile mismatch");
            wall+=p.screen; fit+=p.fit; cpu+=p.cpu; fit_cpu+=p.fit_cpu;
            total+=p.requests; work+=p.physical; charges+=p.charge;
            retained=std::max(retained,p.retained);
            std::cout<<"pass\t"<<rep<<'\t'<<arm<<'\t'<<move<<'\t'<<sha256(p.proof)<<'\t'<<p.starts
                     <<'\t'<<p.winner<<'\t'<<p.eta<<'\t'<<p.best<<'\t'<<p.charge<<'\t'<<p.requests
                     <<'\t'<<p.sparse<<'\t'<<p.physical<<'\t'<<p.hits<<'\t'<<p.retained
                     <<'\t'<<p.screen<<'\t'<<p.fit<<'\t'<<p.cpu<<'\t'<<p.fit_cpu<<'\t'<<p.pruned<<std::endl;
            if (walk) eta=p.eta;
        }
        std::cout<<"total\t"<<rep<<'\t'<<arm<<'\t'<<total<<'\t'<<work<<'\t'<<charges
                 <<'\t'<<wall<<'\t'<<fit<<'\t'<<cpu<<'\t'<<retained<<'\t'<<process_peak_bytes()<<'\t'<<fit_cpu<<std::endl;
    }
}

void self_test() {
    const auto in=load("cutoff",.1);
    auto seq=sequence(in);
    const auto& tree=in.gene;
    const std::size_t n=133, budget=64*n;
    check(admitted(n,2,budget) && !admitted(n,2,budget-1) && !admitted(n,2,budget,5376*MiB-1),
          "Resource boundary");
    {
        Budget guard({},process_cpu_seconds,899.);
        check(!admitted(n,2,budget),"Wall guard");
    }
    {
        Budget guard(10.);
        check(!admitted(n,2,budget),"CPU guard");
    }
    {
        MemoryPlan plan;
        plan.limit=limit;
        MemoryBudget guard(plan);
        check(!admitted(n,2,budget),"Memory guard");
    }
    Generation cold(in,2,"cold"), hot(in,2,"hybrid");
    auto paired=[&](const Tree& t,double eta=.35,double penalty=0.,std::optional<double> hint={}) {
        auto a=cold.run(t,seq,eta,penalty,hint);
        auto b=hot.run(t,seq,eta,penalty,hint);
        check(a.proof==b.proof && a.winner==b.winner && a.charge==b.charge,"Stale screen");
        std::cout<<"check\t"<<sha256(b.proof)<<'\t'<<b.pruned<<'\t'<<b.charge<<'\t'
                 <<b.requests<<'\t'<<b.physical<<'\t'<<b.hits<<'\n';
        return b;
    };
    auto base=paired(tree);
    check(base.sparse==12 && base.physical==14*n+12 && base.pruned==128,"Adaptive fixture");
    check(paired(tree).physical==0,"Masked reuse");
    auto low=paired(tree,.35,1.19588988), high=paired(tree,.35,1.19589008);
    check(!low.first && high.first,"Cutoff stale");
    check(paired(tree,std::nextafter(.35,1.),0.,.35).physical>=n,"Changed eta hit");
    check(paired(tree,.2,0.,.2).starts.starts_with("0.20000000000000001,0,0.5,1,"),"Duplicate start");
    auto changed=tree;
    for (auto& v : changed.nodes) if (!v.leaf()) std::swap(v.children[0],v.children[1]);
    auto other=paired(changed);
    check(other.physical==other.requests && other.hits==0,"Child order or window");
    check(paired(tree,.2,0.,.2).physical==0,"Second page missed");
    for (auto& v : changed.nodes) {
        if (v.label=="g2") v.label="g49";
        else if (v.label=="g49") v.label="g2";
    }
    auto swapped=paired(changed);
    check(swapped.physical==swapped.requests && swapped.hits>0 && swapped.proof!=other.proof,"Stale mapped tips");
    std::atomic_bool cancel=true;
    try {
        (void)hot.run(tree,seq,.35,0.,{},&cancel);
        check(false,"Published cancellation");
    } catch (const std::runtime_error& e) {
        check(std::string_view(e.what())=="Incomplete or cancelled screen","Unexpected failure");
    }
    auto retry=paired(tree);
    check(retry.physical==retry.requests && retry.proof==base.proof,"Retry not cold");
    {
        TimingSession timing(true);
        auto wall=[] {
            auto k=std::size_t(TimingCounter::root_eta_bound_scores);
            return TimingSession::current()->counters()[k]?1000.:0.;
        };
        Budget guard({},process_cpu_seconds,901.,wall);
        try {
            (void)hot.run(changed,seq,.35);
            check(false,"Published after deadline");
        } catch (const std::runtime_error& e) {
            check(Budget::expired() && std::string_view(e.what())=="Incomplete or cancelled screen","Deadline");
        }
    }
    check(paired(tree).physical==base.requests,"Timeout retained results");
    for (int i=0; i<5; ++i) {
        auto x=in;
        if (i==0) x.rates.duplication*=.8;
        if (i==1) x.rates.transfer*=.8;
        if (i==2) x.rates.loss*=.8;
        if (i==3) x.quality.species.at("g0").detection=.9;
        if (i==4) std::swap(x.mapping.at("g2"),x.mapping.at("g49"));
        auto a=Generation(x,2,"cold").run(tree,seq,.35);
        auto b=Generation(x,2,"hybrid").run(tree,seq,.35);
        check(b.requests==b.physical && a.proof==b.proof && b.proof!=base.proof,"Stale generation");
    }
    const auto scaled=load("scaled",.1);
    auto dna=sequence(scaled);
    Generation fresh(scaled,2,"cold"), tables(scaled,2,"hot");
    auto verify=[&](const Tree& t,bool same) {
        auto a=fresh.run(t,dna,.35), b=tables.run(t,dna,.35);
        check(a.proof==b.proof && b.physical==(same?0:b.requests),"Wrong edit reuse");
    };
    verify(scaled.gene,false);
    NniCandidates nni(scaled.gene);
    check(nni.next(),"Missing NNI");
    verify(nni.tree(),true);
    check(nni.next(),"Missing second NNI");
    auto a=edit(scaled.gene,6);
    verify(a,false);
    auto b=edit(nni.tree(),6);
    check(RootCandidates::topology_key(a)!=RootCandidates::topology_key(b),"Repeated SPR topology");
    verify(b,true);
}

} // namespace

int main(int argc, char** argv) try {
    std::cout<<std::setprecision(17);
    if (argc==2 && std::string_view(argv[1])=="--self-test") self_test();
    else if (argc==3 && std::string_view(argv[1])=="--layouts") {
        auto in=load(argv[2],.1);
        Generation g(in,1,"hot");
        auto start=g.key(in.gene);
        for (bool walk : {false,true}) {
            Tree t=in.gene;
            Layout a=start,b;
            for (int i=1; i<=6; ++i) {
                t=edit(walk?t:in.gene,i);
                auto k=g.key(t);
                std::cout<<walk<<'\t'<<i<<'\t'<<(k==start)<<'\t'<<(k==a || k==b)<<'\n';
                if (k!=a) {b=std::move(a); a=std::move(k);}
            }
        }
    } else {
        if ((argc!=8 && argc!=9) || std::string_view(argv[1]).starts_with("--")) {
            std::cerr<<"probe --self-test | --layouts DATA | scaled|DATA T workers walk|neighbors MODE repeats warmups [tips]\n";
            return 3;
        }
        const std::string_view mode=argv[5], path=argv[4];
        if ((path!="walk" && path!="neighbors") ||
            (mode!="cold" && mode!="hot" && mode!="hybrid" && mode!="cold-hot" &&
             mode!="hot-cold" && mode!="cold-hybrid" && mode!="hybrid-cold")) return 3;
        const auto t=parse_number(argv[2],"transfer");
        auto number=[](const char* arg, int lo, int hi) {
            auto v=parse_number(arg,"argument");
            check(v>=lo && v<=hi && v==std::floor(v),"Invalid integer");
            return int(v);
        };
        const unsigned width=number(argv[3],1,8);
        check(t>0 && admitted(19997,width,19997*64),"Invalid transfer or insufficient memory");
        const auto in=load(argv[1],t,argc==9?number(argv[8],121,10000):0);
        trial(in,width,path=="walk",mode,number(argv[6],1,100),number(argv[7],0,100));
    }
    std::cout<<"PASS\n";
    return 0;
} catch (const std::exception& e) {
    std::cerr<<e.what()<<'\n';
    return 1;
}
