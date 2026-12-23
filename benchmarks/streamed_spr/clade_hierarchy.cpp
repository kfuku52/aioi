// Isolated ranked replay. Only the choice of clade intervals varies between arms.
#include "clade_hierarchy.hpp"
#include "clade_joint.hpp" // ordered heaps and the scientific transcript
#include "../../src/search/spr_clade.hpp"
#include "aioi/detail/spr_likelihood.hpp"
#include "aioi/memory.hpp"
#include "aioi/timing.hpp"
#include <charconv>
#include <iomanip>
#include <iostream>
#include <random>

namespace {
using namespace aioi;
using namespace aioi::detail;
using namespace joint_probe;

constexpr unsigned workers=8;
constexpr size_t seed=1024, panel_size=320000;
constexpr unsigned stored_fit=64;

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
        check(!gene.unrooted && !species.unrooted && tips.size()<=10000 &&
              tips.size()==mapping.size() && tips.size()==data.masks.size(),"Invalid family");
        for(const auto& name:tips)
            check(data.masks.contains(name) && mapping.contains(name) &&
                  quality.species.contains(mapping.at(name)),"Input labels disagree");

        // Fixed X1 parameters from the production CLI receipt, including R4.
        const bool dna=data.datatype==Datatype::dna;
        SubstitutionParameters p;
        if(dna) {
            rates={1.84687,0.,1.1681};
            p.frequencies={.31052466550152047,.1903273331530583,.22989434411017098,.2692536572352502};
            p.exchangeabilities={1.2005432248255277,4.015139101409023,.6970205791165599,
                                 .7967129532125016,3.0175013126151895,1.};
            p.free_rate_rates={.14820763201446555,.4483963152962584,1.308584851521291,3.5509692814022684};
            p.free_rate_weights={.3387205763312944,.28182823445599237,.23367591484876238,.1457752743639509};
        } else {
            rates={2.20077,0.,1.564};
            p.free_rate_rates={.13731480773498894,.4126574221144735,1.207917253961966,3.277176902050291};
            p.free_rate_weights={.3182108545679704,.31347442231623485,.18368169164140388,.18463303147439086};
        }
        model=make_substitution(parse_model(dna?"GTR+R4":"LG+R4",data.datatype),data.datatype,p);
    }
};

Input load(const std::filesystem::path& dir, std::string_view type) {
    check(type=="dna" || type=="aa","Expected dna or aa");
    Input x;
    x.gene=parse_newick(read_text(dir/"start.nwk"),false);
    x.species=parse_newick(read_text(dir/"species.nwk"),true);
    x.mapping=parse_mapping(read_text(dir/"mapping.tsv"));
    x.data=parse_fasta(read_text(dir/"alignment.fa"),std::string(type));
    x.prepare();
    return x;
}

struct Window {
    size_t offset,count,nni,legal;
    std::array<size_t,4> explore{};
    std::map<size_t,double> fitted; // absolute SPR ordinal to replacement cut length
    SprCandidates start;
    explicit Window(const Tree& tree,size_t first,size_t n)
        : offset(first),count(n),nni(NniCandidates(tree).size().value()),
          legal(SprCandidates(tree).unrestricted_size().value()),start(tree) {
        check(n && first<legal && n<=legal-first,"Window outside unrestricted SPR stream");
        for(size_t j=0;j<4;++j) explore[j]=j*(nni+legal)/4;
        check(start.skip_deferred(offset)==offset,"Short seek");
    }
    bool explores(size_t ordinal) const {
        return std::ranges::find(explore,nni+ordinal)!=explore.end();
    }
};

// A window samples a fully funded scan. OG and generated small families use
// the standalone certificate as a diagnostic outside production size gates.
enum class Gate { off, large, diagnostic };

Gate admission(const Input& x,const Window& w,const SequenceLikelihood& seq,const UndatedDtl& dtl) {
    if(CpuBudget::cpu_limited() || MemoryBudget::current() || seq.site_block_patterns()!=seq.pattern_count() ||
       (x.model.states==20 && seq.pattern_count()<128)) return Gate::off;
    // Production can protect isolated zeros. Neither standalone arm applies that mask.
    if(std::ranges::any_of(x.gene.nodes,[](const auto& node){return node.parent && node.length==0.;}))
        return Gate::off;
    if(x.gene.nodes.size()>=2*8192-1)
        return SprClade::supported(x.gene,x.model,w.legal) && dtl.supports_zero_transfer_root_workers()
            ? Gate::large : Gate::off;
    if(x.gene.nodes.size()<999 || std::fegetround()!=FE_TONEAREST) return Gate::off;
    const double slowest=std::ranges::min(x.model.rates);
    for(const auto& node:x.gene.nodes) if(node.parent) {
        const double length=node.length.value_or(.1);
        if(!(length<=10. && .5*length*slowest>=1.e-10)) return Gate::off;
    }
    return Gate::diagnostic;
}

struct Row {
    Entry entry;
    double midpoint,rec,asc;
};
struct Result {
    CladeHierarchy hierarchy;
    size_t dropped=0,finite=0,rechecks=0,explored=0,fitted=0,improved=0,patterns=0,checked=0;
    unsigned used=0;
    double total=0,group=0,filter=0,read=0,cpu=0,min_gap=INFINITY;
    Gate gate=Gate::off;
    std::string digest;
};

void require_at(bool ok,size_t ordinal,const char* why) {
    if(!ok) throw std::runtime_error(std::string(why)+" at SPR ordinal "+std::to_string(ordinal));
}

void check_drop(const Row& row,const SprClade& frozen,double floor,Result& r) {
    const auto& e=row.entry;
    const auto& s=e.score;
    require_at(frozen.ranks && !e.flags && std::isfinite(floor) && s.sequence<floor &&
               s.objective<frozen.incumbent-near_band,e.ordinal,"Unsafe rejection");
    for(unsigned k=0;k<3;++k) {
        const auto value=candidate_component(s,k);
        require_at(value<(*frozen.ranks)[k]-near_band,e.ordinal,"Lost candidate or tie");
        r.min_gap=std::min(r.min_gap,(*frozen.ranks)[k]-value);
    }
}

void check_survivor(const Row& a,const Row& b) {
    const auto& x=a.entry.score;
    const auto& y=b.entry.score;
    require_at(same(a.midpoint,b.midpoint) &&
               ((a.entry.flags&stored_fit) || (same(a.rec,b.rec) && same(a.asc,b.asc))) &&
               a.entry.flags==b.entry.flags && same(x.sequence,y.sequence) &&
               same(x.reconciliation,y.reconciliation) && same(x.objective,y.objective) &&
               same(x.ascertainment_correction,y.ascertainment_correction),
               a.entry.ordinal,"Survivor mismatch");
}

// Independent successive stable sorts on all placements, including binding ties.
void check_ranks(const Ranking& ranks,const std::vector<Row>& rows) {
    std::vector<size_t> order(rows.size());
    std::iota(order.begin(),order.end(),0);
    for(unsigned k=0;k<3;++k) {
        std::stable_sort(order.begin(),order.end(),[&](size_t a,size_t b) {
            return candidate_component(rows[a].entry.score,k)>candidate_component(rows[b].entry.score,k);
        });
        const auto& heap=ranks.heaps[k];
        check(heap.size()==std::min(rows.size(),limits[k]),"Wrong ranking size");
        for(size_t j=0;j<heap.size();++j)
            check(heap[j].ordinal==rows[order[j]].entry.ordinal,"Wrong stable ranking");
    }
}

enum class Arm { base, trial, exact };

// Only verify allocates one row per placement. No exact value sets a floor.
Result scan(const Input& x,const Window& w,Arm arm,std::vector<Row>* audit=nullptr) {
    Result r;
    UndatedDtl dtl(x.species,x.quality,x.mapping,x.rates);
    SequenceLikelihood seq(x.data,x.model,true,true,0,nullptr,workers);
    seq.set_model_fit_workers(workers);
    const auto initial=score_tree(x.gene,seq,&dtl,0.);
    check(std::isfinite(initial.objective),"Nonfinite source");
    r.patterns=seq.pattern_count();
    r.gate=admission(x,w,seq,dtl);
    Ranking ranks(initial,false);
    const bool exact=arm==Arm::exact;
    if(exact) audit->reserve(w.count);
    SprCandidates cursor(w.start),ahead(w.start);
    auto fitted=w.fitted.lower_bound(w.offset);
    const double cpu=process_cpu_seconds(),start=monotonic_seconds();
    SprSequenceLikelihood batch(x.gene,seq.compressed_patterns(),x.model,0,workers);
    std::unique_ptr<CladeRecBound> bound;
    if(!exact && r.gate!=Gate::off) {
        if(r.gate==Gate::large) bound=CladeRecBound::make(x.gene,dtl);
        else bound=std::make_unique<CladeRecBound>(x.gene,x.species,x.quality,x.mapping,x.rates);
        check(bound && !bound->subtree(x.gene.root).empty(),"Missing clade certificate");
    }
    std::vector<SprMove> panel;
    std::vector<double> floors;
    for(size_t done=0;done<w.count;) {
        const auto first=w.offset+done;
        const auto n=std::min(w.count-done,done?panel_size:seed);
        SprClade frozen{std::min(initial.objective,ranks.best),0.};
        SprSequenceLikelihood::Filtered values;
        if(!exact) {
            const double group_start=monotonic_seconds();
            panel.clear();
            check(SprClade::append(ahead,panel,n),"Interrupted panel");
            if(done && bound) {
                auto& cutoffs=frozen.ranks.emplace();
                for(unsigned k=0;k<3;++k) {
                    check(ranks.heaps[k].size()==limits[k],"Unfilled seed");
                    cutoffs[k]=candidate_component(ranks.heaps[k].front().score,k);
                }
                if(arm==Arm::base)
                    check(frozen.floors(*bound,panel,floors),"Interrupted fixed grouping");
                else if(!audit)
                    check(r.hierarchy.floors(frozen,*bound,panel,floors),"Interrupted hierarchy");
                else {
                    // Check all overlapping bounds against inherited R, even
                    // for open groups. Match the fixed walk to production.
                    std::vector<double> roots(n,-INFINITY),fixed;
                    auto observe=[&](size_t lo,size_t hi,double upper) {
                        for(auto j=lo;j<hi;++j) {
                            require_at(audit->at(done+j).rec<=upper,first+j,"R bound violation");
                            ++r.checked;
                        }
                    };
                    check(r.hierarchy.floors(frozen,*bound,panel,floors,observe),"Interrupted audit");
                    check(CladeHierarchy{}.floors(frozen,*bound,panel,roots,observe,true) &&
                          frozen.floors(*bound,panel,fixed) && fixed==roots,"Fixed partition mismatch");
                    for(size_t j=0;j<n;++j)
                        check(floors[j]>=fixed[j],"Weakened fixed floor");
                }
                SprClade::protect(floors,first,w.nni,w.explore,fitted,w.fitted.end());
            } else floors.assign(n,-INFINITY);
            const double filter_start=monotonic_seconds();
            r.group+=filter_start-group_start;
            auto filtered=batch.filter(panel,floors);
            check(filtered && filtered->size()==n,"Short native filter");
            values=std::move(*filtered);
            for(size_t j=0;j<n;++j) {
                const bool finite=std::isfinite(floors[j]);
                r.finite+=finite;
                require_at(values[j]?std::isfinite(*values[j]):finite,first+j,"Invalid speculative result");
                if(w.explores(first+j) || w.fitted.contains(first+j))
                    require_at(!finite && values[j],first+j,"Lost protected placement");
            }
            r.filter+=monotonic_seconds()-filter_start;
        }
        const double read_start=monotonic_seconds();
        for(size_t j=0;j<n;) {
            const auto id=first+j;
            check(exact?cursor.next():cursor.next_deferred(),"Short canonical cursor");
            const auto m=cursor.move();
            if(!exact) {
                require_at(same(m,panel[j]),id,"Panel cursor mismatch");
                if(audit) require_at(same(m,audit->at(done+j).entry.move),id,"Oracle cursor mismatch");
                check(!CpuBudget::expired(),"Interrupted readout");
                if(!values[j]) {
                    auto limit=std::min(seed,n-j);
                    if(fitted!=w.fitted.end()) limit=std::min(limit,fitted->first-id);
                    size_t count=1;
                    while(count<limit && !values[j+count]) ++count;
                    if(audit) for(size_t p=j;p<j+count;++p) {
                        const auto& row=audit->at(done+p);
                        require_at(same(panel[p],row.entry.move),first+p,"Skipped endpoint mismatch");
                        check_drop(row,frozen,floors[p],r);
                    }
                    if(count>1) check(cursor.skip_deferred(count-1)==count-1,"Short rejected run");
                    r.dropped+=count;
                    j+=count;
                    continue;
                }
            }
            const double midpoint=exact?batch.score(m.pruned,m.target,w.count-done-j).value():*values[j];
            const bool replace=fitted!=w.fitted.end() && fitted->first==id;
            // Fitted trees bypass the inherited R in normal replay. Audit
            // still computes it on the oracle to check the inherited bound.
            ReconciliationScore rec{};
            if(!replace || exact) rec=dtl.evaluate(cursor.view(),0.);
            Entry e{id,m,{}};
            auto& s=e.score;
            if(replace) {
                auto tree=cursor.tree();
                tree.nodes[m.pruned].length=fitted->second;
                s=score_tree(tree,seq,&dtl,0.);
                ++fitted;
                ++r.fitted;
                e.flags|=stored_fit;
            } else {
                s.sequence=midpoint;
                s.reconciliation=rec.log_likelihood;
                s.ascertainment_correction=rec.log_ascertainment_correction;
                s.update_objective();
                if(s.objective>=initial.objective-near_band) {
                    s.sequence=seq.evaluate(cursor.view());
                    s.update_objective();
                    e.flags|=rechecked;
                }
            }
            require_at(std::isfinite(midpoint) && std::isfinite(s.objective) &&
                       std::isfinite(s.ascertainment_correction),id,"Nonfinite placement");
            if(w.explores(id)) e.flags|=exploration;
            ranks.add(e,midpoint,replace?s.reconciliation:rec.log_likelihood);
            if(audit) {
                Row row{e,midpoint,rec.log_likelihood,rec.log_ascertainment_correction};
                if(exact) audit->push_back(row);
                else check_survivor(row,audit->at(done+j));
            }
            ++j;
        }
        r.read+=monotonic_seconds()-read_start;
        done+=n;
    }
    r.total=monotonic_seconds()-start;
    r.cpu=process_cpu_seconds()-cpu;
    r.used=batch.workers_used();
    r.rechecks=ranks.rechecks;
    r.explored=ranks.exploratory.size();
    r.improved=ranks.improvements;
    check(r.used<=workers && (fitted==w.fitted.end() || fitted->first>=w.offset+w.count),"Incomplete replay");
    Digest digest;
    digest.word(w.offset);digest.word(w.count);digest.word(w.legal);
    digest.number(ranks.best);
    if(ranks.winner) digest.add(*ranks.winner);
    ranks.finish(digest);
    if(audit) check_ranks(ranks,*audit);
    r.digest=sha256(digest.finish()+ranks.trace.finish());
    return r;
}

struct Comparison {
    Result base,trial,exact;
};

Comparison verify(const Input& x,const Window& w) {
    std::vector<Row> rows;
    Comparison run;
    run.exact=scan(x,w,Arm::exact,&rows);
    check(rows.size()==w.count,"Short oracle");
    run.base=scan(x,w,Arm::base,&rows);
    run.trial=scan(x,w,Arm::trial,&rows);
    check(run.base.digest==run.exact.digest && run.trial.digest==run.exact.digest,"Science digest mismatch");
    return run;
}

Input fixture(unsigned tips=512,unsigned copies=4) {
    Input x;
    x.data.datatype=Datatype::dna;
    x.data.columns=x.data.sites=256;
    std::mt19937 rng(197);
    auto build=[&](auto&& self,unsigned i,unsigned n)->std::string {
        if(n==1) return "g"+std::to_string(i)+":0.075";
        return "("+self(self,i,n/2)+","+self(self,i+n/2,n-n/2)+"):0.075";
    };
    x.gene=parse_newick(build(build,0,tips)+";",false);
    x.species=parse_newick(build(build,0,tips/copies)+";",true);
    for(unsigned i=0;i<tips;++i) {
        const auto gene="g"+std::to_string(i);
        x.mapping[gene]="g"+std::to_string(i/copies);
        auto& row=x.data.masks[gene];
        if(i%copies) row=x.data.masks.at("g"+std::to_string(i-i%copies));
        else for(size_t j=0;j<x.data.sites;++j) row.push_back(1u<<(rng()%4));
    }
    x.prepare();
    return x;
}

void self_test() {
    auto x=fixture();
    Window w(x.gene,0,6007);
    w.fitted={{1027,.03},{3031,.003},{6006,.03}};
    w.explore={0,w.nni+1024,w.nni+2403,w.nni+6005};
    TimingSession timing(true);
    const auto runs=verify(x,w);
    check(runs.trial.explored==3 && runs.trial.fitted==3 && runs.trial.checked>0 &&
          runs.trial.dropped && runs.trial.dropped<w.count-seed,"Missing protected replay or native drops");
    check(timing.counters()[static_cast<size_t>(TimingCounter::spr_candidates)]==3*w.count,
          "Lookahead charged or dropped positions lost");
    const UndatedDtl model(x.species,x.quality,x.mapping,x.rates);
    CladeRecBound bound(x.gene,x.species,x.quality,x.mapping,x.rates);
    SprCandidates cursor(x.gene);
    std::vector<SprMove> moves;
    std::vector<double> exact;
    for(size_t i=0;i<3000;++i) {
        check(cursor.next(),"Short sparse source");
        if(i<9 || i%157==51 || (i>=710 && i<899)) continue;
        moves.push_back(cursor.move());
        exact.push_back(model.evaluate(cursor.view()).log_likelihood);
    }
    std::vector<double> floors,fixed;
    CladeHierarchy trial;
    auto levels=exact;
    std::sort(levels.begin(),levels.end());
    const double cutoff=levels[levels.size()*3/4];
    SprClade screen{-100.,-.125};
    screen.ranks=std::array{-101.,-110.,cutoff};
    size_t visits=0;
    auto inspect=[&](size_t lo,size_t hi,double upper) {
        const auto root=moves[hi-1];
        const auto group=bound.subtree(root.target);
        check(group.size()==hi-lo,"Bad sparse interval");
        for(auto i=lo;i<hi;++i) {
            check(moves[i].pruned==root.pruned && moves[i].target==group[i-lo] &&
                  bound.eligible(root.pruned,moves[i].target) && exact[i]<=upper,"Invalid sparse bound");
            ++visits;
        }
    };
    check(trial.floors(screen,bound,moves,floors,inspect) && visits && trial.opened && trial.probes &&
          trial.broad,"Sparse hierarchy inactive");
    for(size_t i=0;i<moves.size();++i) if(std::isfinite(floors[i]))
        check(exact[i]<cutoff-near_band && floors[i]+exact[i]+screen.prior<screen.incumbent-near_band,
              "Unsafe sparse floor");
    const auto lo=std::ranges::min(exact);
    (*screen.ranks)[2]=lo;
    CladeHierarchy guard;
    check(guard.floors(screen,bound,moves,floors,inspect) && guard.stopped && !guard.opened &&
          std::ranges::all_of(floors,[](double f){return f==-INFINITY;}),"Ineffective probing continued");
    (*screen.ranks)[2]=cutoff;
    check(screen.floor(cutoff)==-INFINITY && screen.floor(cutoff-near_band)==-INFINITY &&
          screen.floor(INFINITY)==-INFINITY && screen.floor(NAN)==-INFINITY,"Lost binding tie");
    (*screen.ranks)[1]=NAN;
    check(screen.floor(lo-1.)==-INFINITY,"Nonfinite sequence cutoff admitted");
    screen.ranks.reset();
    check(screen.floors(bound,moves,fixed) && trial.floors(screen,bound,moves,floors) && floors==fixed,
          "Joint-only path changed");
    {
        static unsigned ticks;
        CpuBudget wall({},process_cpu_seconds,1.,[](){return ++ticks>3?2.:0.;});
        check(!trial.floors(screen,bound,moves,floors),"Deadline ignored");
    }
    {
        SequenceLikelihood seq(x.data,x.model,true,true);
        {
            CpuBudget budget(600.);
            check(admission(x,w,seq,model)==Gate::off,"CPU budget admitted");
        }
        x.gene.nodes[moves.front().pruned].length=0.;
        check(admission(x,w,seq,model)==Gate::off,"Zero edge admitted");
    }
    {
        auto large=fixture(10000,10);
        Window prefix(large.gene,0,seed+1);
        SequenceLikelihood seq(large.data,large.model,true,true);
        UndatedDtl dtl(large.species,large.quality,large.mapping,large.rates);
        check(admission(large,prefix,seq,dtl)==Gate::large,"Large positive control inactive");
        std::ranges::find_if(large.gene.nodes,[](const auto& node){return node.leaf();})->length=0.;
        check(SprClade::supported(large.gene,large.model,prefix.legal) &&
              !SprClade::protected_edges(large.gene).empty(),"Expected isolated zero with production mask");
        check(admission(large,prefix,seq,dtl)==Gate::off,"Unmasked large replay admitted a zero edge");
    }
    std::cout<<"self_test=pass tested="<<w.count<<" sparse="<<moves.size()<<" checked="<<visits
             <<" gained="<<trial.opened<<" probes="<<trial.probes<<" dropped="<<runs.trial.dropped<<" violations=0 digest="<<runs.trial.digest<<'\n';
}

size_t number(std::string_view text) {
    size_t n=0;
    const auto [end,ec]=std::from_chars(text.data(),text.data()+text.size(),n);
    check(ec==std::errc{} && end==text.data()+text.size(),"Invalid unsigned number");
    return n;
}
} // namespace

int main(int argc,char** argv) try {
    if(argc==2 && std::string_view(argv[1])=="--self-test") {self_test();return 0;}
    if(argc!=7 || number(argv[6])!=workers ||
       (std::string_view(argv[2])!="dna" && std::string_view(argv[2])!="aa")) {
        std::cerr<<"Usage clade_hierarchy DIR dna|aa OFFSET COUNT base|trial|verify 8\n";
        return 3;
    }
    const std::string_view mode=argv[5];
    if(mode!="base" && mode!="trial" && mode!="verify") return 3;
    const auto x=load(argv[1],argv[2]);
    const double start=monotonic_seconds();
    const Window w(x.gene,number(argv[3]),number(argv[4]));
    const double seek=monotonic_seconds()-start;
    Result r;
    Comparison comparison;
    if(mode=="verify") {
        comparison=verify(x,w);
        r=comparison.trial;
    } else r=scan(x,w,mode=="base"?Arm::base:Arm::trial);
    std::cout<<std::setprecision(12)<<"arm="<<mode<<" type="<<argv[2]<<" tips="<<x.mapping.size()
             <<" sites="<<x.data.sites<<" patterns="<<r.patterns<<" threads="<<workers<<" used="<<r.used
             <<" gate="<<(r.gate==Gate::large?"large":r.gate==Gate::diagnostic?"diagnostic":"off")
             <<" offset="<<w.offset<<" legal="<<w.legal<<" tested="<<w.count
             <<" audited="<<(mode=="verify"?w.count:0)<<" violations=0 digest="<<r.digest
             <<" total="<<r.total<<" cpu="<<r.cpu<<" seek="<<seek<<" group="<<r.group
             <<" filter="<<r.filter<<" read="<<r.read<<" peak_bytes="<<process_peak_bytes()
             <<" finite="<<r.finite<<" probes="<<r.hierarchy.probes<<" gained="<<r.hierarchy.opened
             <<" broad="<<r.hierarchy.broad<<" capped="<<r.hierarchy.capped
             <<" stopped="<<r.hierarchy.stopped<<" dropped="<<r.dropped<<" survivors="<<w.count-r.dropped
             <<" rechecks="<<r.rechecks<<" explored="<<r.explored<<" fitted="<<r.fitted<<" improving="<<r.improved;
    if(mode=="verify") {
        std::cout<<" base_dropped="<<comparison.base.dropped<<" trial_dropped="<<r.dropped
                 <<" bound_checks="<<r.checked<<" base_total="<<comparison.base.total
                 <<" oracle_total="<<comparison.exact.total;
        if(r.dropped) std::cout<<" min_rank_gap="<<r.min_gap;
    }
    std::cout<<'\n';
    return 0;
} catch(const std::exception& e) {
    std::cerr<<"violations=1 "<<e.what()<<'\n';
    return 1;
}
