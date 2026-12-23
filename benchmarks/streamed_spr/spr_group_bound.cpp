// Standalone, fixed-model SPR prefix diagnostic. Requires spr_group_bound.patch.
#include "aioi/search.hpp"
#include "aioi/detail/candidate_selection.hpp"
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/detail/dtl_graft.hpp"
#include "aioi/detail/spr_likelihood.hpp"
#include "../../src/sequence/spr_group_probe.hpp"
#include <algorithm>
#include <charconv>
#include <chrono>
#include <iomanip>
#include <iostream>
#include <random>
#include <stdexcept>
#include <sys/resource.h>

namespace {
using namespace aioi;
using Probe=detail::SprGroupProbe;
using Clock=std::chrono::steady_clock;
using std::size_t;

void check(bool ok,const char* message) {
    if(!ok) throw std::runtime_error(message);
}
double elapsed(Clock::time_point start) {
    return std::chrono::duration<double>(Clock::now()-start).count();
}
double peak_mib() {
    rusage usage{};
    check(getrusage(RUSAGE_SELF,&usage)==0,"getrusage failed");
#ifdef __APPLE__
    return usage.ru_maxrss/1048576.;
#else
    return usage.ru_maxrss/1024.;
#endif
}
size_t number(std::string_view token) {
    size_t x=0;
    auto [end,err]=std::from_chars(token.data(),token.data()+token.size(),x);
    check(err==std::errc{} && end==token.data()+token.size(),"Bad integer");
    return x;
}

struct Input {
    Tree gene,species;
    Alignment data;
    std::map<std::string,std::string> mapping;
    QualityResult quality;
    Substitution model;
    void prepare() {
        for(const auto& label:species.leaf_labels()) quality.species[label].detection=1.;
        check(gene.leaf_labels().size()==mapping.size() && data.masks.size()==mapping.size(),"Wrong tip counts");
        const auto name=data.datatype==Datatype::dna?"GTR+R4":"LG+R4";
        model=make_substitution(parse_model(name,data.datatype),data.datatype);
    }
};

// Optional scale reduction for controlled local pairs. Keep the first n
// postorder tips and the induced species topology. Preserve path lengths.
Tree restrict_tree(const Tree& tree,const std::set<std::string>& labels) {
    Tree result;
    const auto visit=[&](auto&& self,NodeId id)->std::optional<NodeId> {
        Node node=tree.nodes[id];
        if(node.leaf() && !labels.contains(node.label)) return {};
        if(!node.leaf()) {
            node.children.clear();
            for(auto child:tree.nodes[id].children)
                if(auto v=self(self,child)) node.children.push_back(*v);
            if(node.children.empty()) return {};
            if(node.children.size()==1) {
                auto v=node.children.front();
                auto& length=result.nodes[v].length;
                length=length.value_or(.1)+node.length.value_or(.1);
                return v;
            }
        }
        node.parent.reset();
        for(auto v:node.children) result.nodes[v].parent=result.nodes.size();
        result.nodes.push_back(std::move(node));
        return result.nodes.size()-1;
    };
    result.root=visit(visit,tree.root).value();
    result.nodes[result.root].length.reset();
    return result;
}
Input load(std::string dir,std::string dt,size_t tips,size_t sites) {
    dir+="/";
    Input x{parse_newick(read_text(dir+"start.nwk"),false),
            parse_newick(read_text(dir+"species.nwk"),true),
            parse_fasta(read_text(dir+"alignment.fa"),dt),
            parse_mapping(read_text(dir+"mapping.tsv"))};
    if(tips) {
        std::set<std::string> keep,species;
        for(auto id:postorder(x.gene)) if(x.gene.nodes[id].leaf() && keep.size()<tips) {
            const auto& name=x.gene.nodes[id].label;
            keep.insert(name);
            species.insert(x.mapping.at(name));
        }
        check(keep.size()==tips && species.size()>1,"Invalid tip subset");
        x.gene=restrict_tree(x.gene,keep);
        x.species=restrict_tree(x.species,species);
        std::erase_if(x.data.masks,[&](auto& e){return !keep.contains(e.first);});
        std::erase_if(x.mapping,[&](auto& e){return !keep.contains(e.first);});
    }
    if(sites) {
        check(sites<=x.data.sites,"Invalid site subset");
        x.data.columns=x.data.sites=sites;
        for(auto& [name,row]:x.data.masks) row.resize(sites);
    }
    x.prepare();
    return x;
}

Input fixture() {
    Input x;
    std::mt19937 rng(412);
    const auto tree=[&](auto&& self,int first,int span,bool gene,std::string bases)->std::string {
        const auto suffix=gene?(first%3?":0.038":":0.064"):":1";
        if(gene) for(auto& base:bases) if(rng()%20==0) base="ACGT"[rng()%4];
        if(span==1) {
            auto name=std::string(gene?"g":"s")+std::to_string(first);
            if(gene) {
                x.mapping[name]="s"+std::to_string(first/8);
                if(first%7==0) bases[first]='N';
                for(auto b:bases) x.data.masks[name].push_back(b=='N'?15:1u<<std::string_view("ACGT").find(b));
            }
            return name+suffix;
        }
        const auto a=self(self,first,span/2,gene,bases);
        const auto b=self(self,first+span/2,span/2,gene,bases);
        return "("+a+","+b+")"+suffix;
    };
    x.data.columns=x.data.sites=201;
    std::string bases(201,'A');
    for(auto& b:bases) b="ACGT"[rng()%4];
    x.gene=parse_newick(tree(tree,0,64,true,bases)+";",false);
    x.species=parse_newick(tree(tree,0,8,false,{})+";",true);
    x.prepare();
    return x;
}

struct Config {
    double transfer;
    unsigned workers;
    size_t limit,panel;
    bool rank;
};
struct Entry {size_t ordinal;JointScore score;};
struct Ranks {
    std::array<std::vector<Entry>,3> heap;
    static constexpr size_t limit[]={8,4,4};
    double floor(double original,double rec,bool rank,bool explore) const {
        if(!std::isfinite(rec) || explore) return -INFINITY;
        if(!rank) return original-rec-1.e-5;
        for(unsigned k=0;k<3;++k)
            if(heap[k].size()<limit[k] ||
               !std::isfinite(detail::candidate_component(heap[k].front().score,k))) return -INFINITY;
        if(rec>=heap[2].front().score.reconciliation-1.e-6) return -INFINITY;
        const auto joint=std::min(original,heap[0].front().score.objective);
        return std::min(heap[1].front().score.sequence,joint-rec)-1.e-5;
    }
    bool insert(const Entry& entry) {
        bool near=false;
        for(unsigned k=0;k<3;++k) {
            detail::keep_candidate_score_prefix(heap[k],entry,k,limit[k]);
            near|=detail::near_candidate_prefix(heap[k],entry.score,k,limit[k],1.e-6);
        }
        return near;
    }
};

struct Row {
    SprMove move;
    double floor,rec,sequence=NAN,joint=NAN,upper=NAN;
    unsigned flags=0;
    bool grouped=false;
};
struct Run {
    std::vector<Row> rows;
    size_t dropped=0,groups=0;
    double original;
};

Run run(const Input& x,Config c,std::string arm,size_t rep,bool output,bool ordinary=false) {
    const bool full=arm=="full",candidate=arm=="group";
    const auto start=Clock::now();
    const double cpu=detail::process_cpu_seconds();
    const double eta=x.data.datatype==Datatype::dna?.35:.45;
    UndatedDtl dtl(x.species,x.quality,x.mapping,{.1,c.transfer,.2});
    SequenceLikelihood sequence(x.data,x.model,true,true);
    const auto initial=score_tree(x.gene,sequence,&dtl,eta);
    check(std::isfinite(initial.objective),"Nonfinite incumbent");
    auto graft=c.transfer>0 ? detail::DtlGraftLikelihood::make(dtl,x.gene,c.workers,0,size_t{4}<<30,eta) : nullptr;
    Probe probe{candidate};
    Probe::current=&probe;
    detail::SprSequenceLikelihood batch(x.gene,sequence.compressed_patterns(),x.model,0,c.workers);
    Probe::current=nullptr;
    SprCandidates ahead(x.gene),read(x.gene);
    const auto size=ahead.unrestricted_size().value(),count=std::min(c.limit,size);
    check(count>0,"No SPR moves");
    Ranks ranks;
    Run result;
    result.rows.reserve(count);
    result.original=initial.objective;
    double prep=elapsed(start),rec_s=0,seq_s=0,read_s=0,max_seq=0,max_rec=0;
    size_t finite=0,fallback=0,rechecks=0;
    for(size_t first=0;first<count;) {
        auto begin=Clock::now();
        const auto width=std::min(count-first,c.panel);
        std::vector<SprMove> moves;
        std::vector<double> floors;
        moves.reserve(width);
        floors.reserve(width);
        for(size_t i=first;i<first+width;++i) {
            check(ahead.next_deferred(),"Short stream");
            const auto m=ahead.move();
            auto r=graft?graft->score(m.pruned,m.target,count-i):std::nullopt;
            const bool scalar=!r || !std::isfinite(r->log_likelihood);
            if(scalar) {
                ++fallback;
                r=dtl.evaluate(ahead.view(),eta);
            }
            const double rec=r->log_likelihood;
            check(!std::isnan(rec),"NaN reconciliation");
            const bool explore=c.rank && (i==0 || i==size/4 || i==size/2 || i==3*size/4);
            // A failed graft must leave its original floor open even if
            // ordinary readout recovers. T=0 starts on the scalar backend.
            const double f=graft && scalar ? -INFINITY : ranks.floor(initial.objective,rec,c.rank,explore);
            finite+=std::isfinite(f);
            moves.push_back(m);
            floors.push_back(f);
            result.rows.push_back({m,f,rec});
            if(explore) result.rows.back().flags|=8;
        }
        rec_s+=elapsed(begin);
        begin=Clock::now();
        if(full) std::fill(floors.begin(),floors.end(),-INFINITY);
        auto scores=batch.filter(moves,floors);
        check(scores && scores->size()==width,"Incomplete sequence panel");
        seq_s+=elapsed(begin);
        begin=Clock::now();
        for(size_t i=first;i<first+width;++i) {
            auto& row=result.rows[i];
            check(read.next_deferred() && read.move().pruned==row.move.pruned &&
                  read.move().target==row.move.target,"Readout order changed");
            const auto value=(*scores)[i-first];
            if(!value) {
                check(std::isfinite(row.floor) && !full,"Protected position dropped");
                ++result.dropped;
                continue;
            }
            JointScore s;
            s.sequence=*value;
            s.reconciliation=row.rec;
            s.update_objective();
            const bool recheck=s.objective>=initial.objective-1.e-6;
            if(ordinary || recheck) {
                const auto view=read.view();
                const double seq=sequence.evaluate(view),rec=dtl.evaluate(view,eta).log_likelihood;
                check(std::isfinite(seq) && std::isfinite(s.sequence) &&
                      (rec==s.reconciliation || std::abs(rec-s.reconciliation)<1.e-7) &&
                      std::abs(seq-s.sequence)<1.e-7,"Ordinary scorer discrepancy");
                max_seq=std::max(max_seq,std::abs(seq-s.sequence));
                max_rec=std::max(max_rec,std::abs(rec-s.reconciliation));
                if(recheck) {
                    ++rechecks;
                    s.sequence=seq;
                    s.reconciliation=rec;
                    s.update_objective();
                    row.flags|=16;
                }
            }
            check(detail::valid_candidate_score(s) && std::isfinite(s.sequence),"Invalid score");
            row.sequence=s.sequence;
            row.rec=s.reconciliation;
            row.joint=s.objective;
            if(s.objective>initial.objective+1.e-8) row.flags|=32;
            if(c.rank && ranks.insert({i,s})) row.flags|=64;
        }
        read_s+=elapsed(begin);
        first+=width;
    }
    const auto seconds=elapsed(start),used=detail::process_cpu_seconds()-cpu;
    for(unsigned k=0;k<3;++k)
        for(auto& e:ranks.heap[k]) result.rows[e.ordinal].flags|=1u<<k;
    // Attach worker certificates after timing. Per-panel pairs are in cut
    // order, but the traversal within a cut is parent-first, not postorder.
    std::vector<size_t> index(x.gene.nodes.size(),count);
    size_t pos=0;
    for(const auto& pair:probe.pairs) {
        while(pos<count && (pos==0 || result.rows[pos-1].move.pruned!=pair.cut)) {
            auto m=result.rows[pos].move;
            index[m.target]=pos++;
        }
        while(pos<count && result.rows[pos].move.pruned==pair.cut) {
            index[result.rows[pos].move.target]=pos;
            ++pos;
        }
        for(auto v:{pair.left,pair.right}) {
            auto& row=result.rows.at(index[v]);
            check(row.move.pruned==pair.cut && !std::isfinite(row.upper),"Certificate mismatch");
            row.upper=pair.upper;
            row.grouped=pair.dropped;
            check(!pair.dropped || (std::isnan(row.sequence) && pair.upper<row.floor),"Invalid group removal");
        }
        result.groups+=pair.dropped;
    }
    std::cerr<<std::setprecision(9)<<"rep="<<rep<<" arm="<<arm<<" T="<<c.transfer
        <<" tips="<<x.mapping.size()<<" species="<<x.quality.species.size()<<" sites="<<x.data.sites
        <<" workers="<<c.workers<<" seq_workers="<<batch.workers_used()<<" scalar_rec="<<fallback
        <<" moves="<<count<<"/"<<size<<" finite_floors="<<finite<<" hints="<<probe.hints
        <<" pairs="<<probe.pairs.size()<<" pair_drops="<<result.groups
        <<" hinted_pairs="<<probe.hinted_pairs<<" hinted_pair_drops="<<probe.hinted_drops
        <<" drops="<<result.dropped
        <<" visits="<<probe.visits<<" midpoints="<<probe.midpoints<<" rechecks="<<rechecks
        <<" prep_s="<<prep<<" rec_s="<<rec_s<<" seq_s="<<seq_s<<" pair_setup_s="<<probe.setup_s
        <<" read_s="<<read_s
        <<" wall_s="<<seconds<<" cpu_s="<<used<<" peak_MiB="<<peak_mib()
        <<" ordinary_checks="<<(ordinary?count:rechecks)<<" ordinary_seq_error="<<max_seq<<" ordinary_rec_error="<<max_rec
        <<" initial="<<std::setprecision(17)<<initial.objective<<'\n';
    if(output) {
        std::cout<<std::setprecision(17);
        size_t i=0;
        for(auto& r:result.rows)
            std::cout<<rep<<'\t'<<arm<<'\t'<<i++<<'\t'<<r.move.pruned<<'\t'<<r.move.target<<'\t'
                     <<r.floor<<'\t'<<r.rec<<'\t'<<r.sequence<<'\t'<<r.joint<<'\t'<<r.flags<<'\t'
                     <<r.upper<<'\t'<<r.grouped<<'\n';
        std::cout.flush();
        check(bool(std::cout),"Score write failed");
    }
    return result;
}

void compare(const Run& base,const Run& group,const Run* full) {
    check(base.rows.size()==group.rows.size() && base.original==group.original,"Input changed");
    size_t extra=0,failures=0,bounds=0;
    double margin=INFINITY;
    for(size_t i=0;i<base.rows.size();++i) {
        auto& b=base.rows[i];
        auto& g=group.rows[i];
        const auto verify=[&](const Row& a,const Row& test) {
            check(a.move.pruned==test.move.pruned && a.move.target==test.move.target &&
                  a.floor==test.floor && a.rec==test.rec && a.flags==test.flags,"Stream or selection changed");
            if(std::isnan(test.sequence)) {
                if(!std::isnan(a.sequence))
                    failures+=!(a.sequence<test.floor && a.joint<base.original-1.e-6 && !a.flags);
            } else check(a.sequence==test.sequence && a.joint==test.joint,"Survivor changed");
        };
        verify(b,g);
        if(!std::isnan(b.sequence) && std::isnan(g.sequence)) {
            check(g.grouped,"Unexplained exclusion");
            ++extra;
        }
        if(full) {
            auto& f=full->rows.at(i);
            verify(f,b);
            verify(f,g);
            if(std::isfinite(g.upper)) {
                ++bounds;
                margin=std::min(margin,g.upper-f.sequence);
                failures+=!(g.upper>=f.sequence);
            }
        }
    }
    std::cerr<<"paired=1 incremental_drops="<<extra<<" audited="<<(full?base.rows.size():0)
             <<" bounds_checked="<<bounds<<" min_slack="<<margin<<" failures="<<failures<<'\n';
    check(failures==0,"Exclusion or bound violated");
}

void self_test() {
    const auto x=fixture();
    for(double t:{.1,0.}) {
        Config c{t,4,20000,503,true};
        auto full=run(x,c,"full",0,false,true);
        auto base=run(x,c,"base",0,false);
        auto group=run(x,c,"group",0,false);
        compare(base,group,&full);
        check(group.groups && group.dropped && group.dropped<group.rows.size(),"Vacuous bound");
        check(std::ranges::count_if(group.rows,[](auto& r){return r.flags&8;})==4,"Exploration lost");
    }
    // A single block leaves no later block for the old filter to save.
    auto short_input=x;
    short_input.data.columns=short_input.data.sites=47;
    for(auto& [name,row]:short_input.data.masks) row.resize(47);
    Config c{.04,1,729,223,false};
    auto raw=run(short_input,c,"full",0,false,true);
    auto old=run(short_input,c,"base",0,false);
    auto added=run(short_input,c,"group",0,false);
    compare(old,added,&raw);
    check(added.dropped>old.dropped,"No incremental pruning");
    // A partial last panel and deliberately open / tied floors.
    auto full=run(x,c,"full",0,false,true);
    auto base=run(x,c,"base",0,false);
    auto group=run(x,c,"group",0,false);
    compare(base,group,&full);
    check(group.rows.size()==729,"Budget changed");
    Probe trial{true};
    Probe::current=&trial;
    auto p=compress_patterns(x.data);
    detail::SprSequenceLikelihood batch(x.gene,p,x.model);
    Probe::current=nullptr;
    std::vector<SprMove> moves;
    std::vector<double> floor;
    for(auto& r:full.rows) {
        moves.push_back(r.move);
        floor.push_back(moves.size()%3==0?-INFINITY:r.sequence+(moves.size()%2?0.:1.e-9));
    }
    const auto ties=batch.filter(moves,floor).value();
    check(!trial.pairs.empty(),"Ties did not exercise bound");
    for(size_t i=0;i<ties.size();++i)
        check(ties[i] && std::abs(*ties[i]-full.rows[i].sequence)<1.e-7,"Tie or protected move lost");
    std::fill(floor.begin(),floor.end(),INFINITY);
    trial.pairs.clear();
    const auto open=batch.filter(moves,floor).value();
    check(trial.pairs.empty() && open==ties,"Nonfinite floors pruned");
    detail::CpuBudget budget(30.);
    std::fill(floor.begin(),floor.end(),full.original);
    check(batch.filter(moves,floor).has_value() && trial.pairs.empty(),"CPU guard failed");
    std::cerr<<"self-test passed\n";
}
}

int main(int argc,char** argv) try {
    if(argc==2 && std::string_view(argv[1])=="--self-test") {self_test();return 0;}
    check(argc>=7 && argc<=12,"usage: probe DIR dna|aa T WORKERS PREFIX base|group|full|ab|ba|verify|audit [REPS [PANEL [rank|joint [TIPS [SITES]]]]]");
    std::string dt=argv[2],mode=argv[6],policy=argc>9?argv[9]:"joint";
    const auto workers=number(argv[4]),reps=argc>7?number(argv[7]):1;
    check(workers>=1 && workers<=8 && reps && (dt=="dna" || dt=="aa"),"Invalid workers/repeats/type");
    Config c{aioi::parse_number(argv[3],"transfer"),static_cast<unsigned>(workers),number(argv[5]),
             argc>8?number(argv[8]):160000,policy=="rank"};
    check(c.transfer>=0 && std::isfinite(c.transfer) && c.limit && c.panel && c.panel<=160000 &&
          (policy=="joint" || c.rank),"Invalid T, prefix, panel or policy");
    const bool audit=mode=="audit";
    const bool paired=mode=="ab" || mode=="ba" || mode=="verify" || audit;
    check(paired || mode=="base" || mode=="group" || mode=="full","Invalid mode");
    const auto x=load(argv[1],dt,argc>10?number(argv[10]):0,argc>11?number(argv[11]):0);
    std::cout<<"rep\tarm\tordinal\tcut\ttarget\tfloor\trec\tseq\tjoint\tflags\tupper\tgroup_drop\n";
    for(size_t r=0;r<reps;++r) {
        if(!paired) {run(x,c,mode,r,true);continue;}
        std::optional<Run> full;
        if(audit || mode=="verify") full=run(x,c,"full",r,true,audit);
        bool reverse=(mode=="ba")!=(r%2==1);
        auto a=run(x,c,reverse?"group":"base",r,true);
        auto b=run(x,c,reverse?"base":"group",r,true);
        compare(reverse?b:a,reverse?a:b,full?&*full:nullptr);
    }
    return 0;
} catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}
