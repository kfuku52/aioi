// C++20 diagnostic for the disposable spr_revisit.patch build only.
#include "../../src/search/spr_revisit.hpp"
#include "aioi/parameters.hpp"
#include "aioi/memory.hpp"
#include <charconv>
#include <iomanip>
#include <iostream>
#include <stdexcept>

namespace {
using namespace aioi;
using detail::Revisit;
using std::size_t;

void check(bool ok,const char* msg) {
    if(!ok) throw std::runtime_error(msg);
}
struct Options {
    std::string dir,type="dna",fit="branches",trial="both",roots="fixed";
    size_t tips=0,sites=0,cap=Revisit::limit,eval=20000000,rounds=60,pairs=2,workers=8,seconds=30;
    std::optional<DtlParameters> proposal;
    bool adaptive=false,truth=false,audit=false,fail=false;
};

size_t number(std::string_view token) {
    size_t x=0;
    const auto [end,ec]=std::from_chars(token.data(),token.data()+token.size(),x);
    check(ec==std::errc{} && end==token.data()+token.size(),"Invalid integer");
    return x;
}

Options parse(int argc,char** argv) {
    Options o;
    for(int i=1;i<argc;++i) {
        const std::string arg=argv[i];
        if(arg=="--adaptive") {o.adaptive=true;continue;}
        if(arg=="--truth") {o.truth=true;continue;}
        if(arg=="--audit") {o.audit=true;continue;}
        check(++i<argc,"Missing option value");
        std::string v=argv[i];
        if(arg=="--proposal") {
            check(i+2<argc,"Expected D T L");
            o.proposal=DtlParameters{parse_number(v,"D"),parse_number(argv[i+1],"T"),parse_number(argv[i+2],"L")};
            for(auto rate:{o.proposal->duplication,o.proposal->transfer,o.proposal->loss})
                check(rate>=0 && rate<=20,"Rate outside bounds");
            i+=2;
        }
        else if(arg=="--data") o.dir=v;
        else if(arg=="--type") o.type=v;
        else if(arg=="--fit") o.fit=v;
        else if(arg=="--trial") o.trial=v;
        else if(arg=="--roots") o.roots=v;
        else if(arg=="--tips") o.tips=number(v);
        else if(arg=="--sites") o.sites=number(v);
        else if(arg=="--cap") o.cap=number(v);
        else if(arg=="--eval") o.eval=number(v);
        else if(arg=="--rounds") o.rounds=number(v);
        else if(arg=="--pairs") o.pairs=number(v);
        else if(arg=="--workers") o.workers=number(v);
        else if(arg=="--seconds") o.seconds=number(v);
        else throw std::runtime_error("Unknown argument "+arg);
    }
    check(o.trial=="both"||o.trial=="early"||o.trial=="cache","Expected early/cache/both");
    check(o.type=="dna"||o.type=="aa","Expected dna/aa");
    check(o.roots=="all"||o.roots=="fixed","Expected fixed/all");
    check(o.workers>=1 && o.workers<=8 && o.cap<=Revisit::limit && o.seconds>0 &&
          o.seconds<=3600 && o.pairs>0 && o.pairs<=50 && o.rounds>0 && o.rounds<=256 &&
          o.eval>0 && o.eval<=4'000'000'000u,"Invalid limit");
    check(o.fit=="branches"||o.fit=="ml"||o.fit=="switch","Expected branches/ml/switch");
    check((o.fit=="switch") == o.dir.empty(),"Use --data DIR or a standalone --fit switch");
    check(!o.proposal || o.fit=="branches","Use --proposal with --fit branches");
    check(o.fit!="switch" || (o.type=="dna" && !o.tips && !o.sites && !o.truth && !o.adaptive),
          "The switch fixture fixes tips, sites and model");
    return o;
}

struct Data : ValidationReport {
    std::optional<Tree> truth;
    void prepare() {
        dtl_mode="undated";
        reconciliation="DTLX";
        model=parse_model(alignment.datatype==Datatype::dna?"GTR+R4":"LG+R4",alignment.datatype);
        for(const auto& label:species_tree.leaf_labels()) quality.species[label].detection=1;
        const auto labels=gene_tree.leaf_labels();
        check(!gene_tree.unrooted && labels.size()==alignment.masks.size() &&
              labels.size()==mapping.size() && labels.size()>=4 && labels.size()<=10000 &&
              quality.species.size()>=2,"Invalid rooted fixture");
        for(const auto& label:labels)
            check(alignment.masks.contains(label) && quality.species.contains(mapping.at(label)),"Bad mapping");
    }
};

// Suppress unary paths in postorder. Original lengths are summed.
Tree induce(const Tree& tree,const std::set<std::string>& keep) {
    Tree out;
    std::vector<std::optional<NodeId>> ids(tree.nodes.size());
    for(auto id:postorder(tree)) {
        auto node=tree.nodes[id];
        if(node.leaf()) {
            if(!keep.contains(node.label)) continue;
        } else {
            node.children.clear();
            for(auto x:tree.nodes[id].children) if(ids[x]) node.children.push_back(*ids[x]);
            if(node.children.empty()) continue;
            if(node.children.size()==1) {
                const auto x=node.children[0];
                auto& l=out.nodes[x].length;
                l=l.value_or(.1)+node.length.value_or(.1);
                ids[id]=x;
                continue;
            }
        }
        node.parent.reset();
        for(auto x:node.children) out.nodes[x].parent=out.nodes.size();
        ids[id]=out.nodes.size();
        out.nodes.push_back(std::move(node));
    }
    out.root=ids[tree.root].value();
    out.nodes[out.root].length.reset();
    return out;
}

Data load(const Options& o) {
    Data d;
    const std::filesystem::path dir=o.dir;
    d.gene_tree=parse_newick(read_text(dir/"start.nwk"),false);
    check(!d.gene_tree.unrooted,"Expected rooted start");
    d.species_tree=parse_newick(read_text(dir/"species.nwk"),true);
    d.alignment=parse_fasta(read_text(dir/"alignment.fa"),o.type);
    d.mapping=parse_mapping(read_text(dir/"mapping.tsv"));
    if(o.truth) d.truth=parse_newick(read_text(dir/"truth.nwk"),false);
    if(o.tips) {
        std::set<std::string> genes,species;
        for(auto id:postorder(d.gene_tree)) {
            const auto& n=d.gene_tree.nodes[id];
            if(n.leaf() && genes.size()<o.tips) {
                genes.insert(n.label);
                species.insert(d.mapping.at(n.label));
            }
        }
        check(genes.size()==o.tips && species.size()>1,"Bad tip subset");
        d.gene_tree=induce(d.gene_tree,genes);
        d.species_tree=induce(d.species_tree,species);
        if(d.truth) d.truth=induce(*d.truth,genes);
        std::erase_if(d.alignment.masks,[&](const auto& item){return !genes.contains(item.first);});
        std::erase_if(d.mapping,[&](const auto& item){return !genes.contains(item.first);});
    }
    if(o.sites) {
        check(o.sites<=d.alignment.sites,"Bad site subset");
        d.alignment.sites=d.alignment.columns=o.sites;
        for(auto& [_,row]:d.alignment.masks) row.resize(o.sites);
    }
    d.prepare();
    return d;
}

// Nontrivial splits, oriented away from the lexicographically first leaf.
// The root edge may be visited twice. Count each split once.
using Splits=std::set<std::vector<std::uint64_t>>;
Splits splits(const Tree& t,const Data& d) {
    std::map<std::string,size_t> index;
    for(const auto& [label,_]:d.mapping) index.emplace(label,index.size());
    const size_t n=index.size();
    std::vector<std::vector<std::uint64_t>> bits(t.nodes.size(),std::vector<std::uint64_t>((n+63)/64));
    std::vector<size_t> count(t.nodes.size());
    Splits result;
    for(auto id:postorder(t)) {
        auto& b=bits[id];
        const auto& node=t.nodes[id];
        if(node.leaf()) {
            const auto k=index.at(node.label);
            b[k/64]|=std::uint64_t{1}<<(k%64);
            count[id]=1;
        }
        for(auto x:node.children) {
            for(size_t i=0;i<b.size();++i) b[i]|=bits[x][i];
            count[id]+=count[x];
        }
        if(count[id]>1 && count[id]+1<n) {
            auto key=b;
            if(key[0]&1) {
                for(auto& v:key) v=~v;
                if(n%64) key.back()&=(std::uint64_t{1}<<(n%64))-1;
            }
            result.insert(std::move(key));
        }
    }
    check(count[t.root]==n && result.size()==n-3,"Nonbinary or mismatched RF tree");
    return result;
}
size_t rf(const Splits& a,const Splits& b) {
    size_t total=a.size()+b.size();
    for(auto& s:a) if(b.contains(s)) total-=2;
    return total;
}

Data fixture() {
    Data d;
    d.gene_tree=parse_newick("((d,(c,f)),((a,b),(g,(e,h))));",false);
    for(auto& n:d.gene_tree.nodes) if(n.parent) n.length=0;
    d.species_tree=parse_newick("(((A,B),C),(D,(E,F)));",true);
    d.mapping={{"a","D"},{"b","F"},{"c","B"},{"d","C"},{"e","D"},{"f","A"},{"g","F"},{"h","D"}};
    d.alignment=parse_fasta(">a\nACGT\n>b\nACGT\n>c\nACGT\n>d\nACGT\n>e\nACGT\n>f\nACGT\n>g\nACGT\n>h\nACGT\n","dna");
    d.prepare();
    return d;
}

const char* name(Revisit::Mode m) {
    return m==Revisit::cache?"cache":m==Revisit::early?"early":"base";
}

struct Run {
    Revisit p;
    SearchResult r;
    DtlParameters rates{.1,0,1.168};
    double wall=0,cpu=0;
    Splits tree;
};

Run run(const Data& d,const Options& o,Revisit::Mode mode,int pair) {
    Run out;
    auto& [p,r,rates,wall,cpu,tree]=out;
    p.mode=mode;p.cap=o.cap;p.audit=o.audit;p.fail_allocation=o.fail;
    SearchOptions config;
    config.revisit=pair<0?nullptr:&p;
    config.root_search=o.roots;config.topology_moves="spr";
    config.max_rounds=o.rounds;config.max_evaluations=o.eval;
    config.spr_scoring_workers=static_cast<unsigned>(o.workers);
    config.spr_expand_on_stall=config.spr_adaptive_fitting=config.spr_batching=o.adaptive;
    SubstitutionParameters sub;
    initialize_free_rate(d.model,sub);
    SequenceLikelihood seq(d.alignment,make_substitution(d.model,d.alignment.datatype,sub),true,true);
    seq.set_model_fit_workers(config.spr_scoring_workers);
    auto dtl=std::make_unique<UndatedDtl>(d.species_tree,d.quality,d.mapping,rates);
    SearchModel model{seq,dtl.get()};
    ParameterEstimator ml(d,d.mapping,"uniform",true,false,sub,rates,dtl,model);
    if(o.fit!="switch")
        model.fit_sequence_parameters=[&](auto& t,auto& s,auto& n,auto max) {
            return ml.fit_sequence(t,s,n,max);
        };
    if(o.fit=="ml") model.fit_parameters=[&](auto& t,auto& s,auto& n,auto max) {
        return ml.fit(t,s,n,max);
    };
    double proposal_gain=0;
    if(o.fit=="switch" || o.proposal) {
        // One charged DTL trial at the first fit, accepted only if uphill.
        model.fit_parameters=[&,tried=false](const Tree& t,JointScore& s,size_t& n,size_t max) mutable {
            if(tried) return true;
            if(n>=max || detail::CpuBudget::expired()) return false;
            tried=true;
            const auto next=o.proposal.value_or(DtlParameters{.0025135269528254863,.1,.2});
            auto trial=dtl->with_parameters(next);
            auto proposal=score_tree(t,seq,trial.get(),0);
            ++n;
            if(proposal.objective>s.objective+1e-8) {
                proposal_gain=proposal.objective-s.objective;
                rates=next;s=proposal;dtl=std::move(trial);model.reconciliation=dtl.get();
            }
            return true;
        };
    }
    {
        detail::CpuBudget budget({},detail::process_cpu_seconds,double(o.seconds));
        r=search_joint(d.gene_tree,model,config);
        wall=budget.wall_elapsed();cpu=budget.elapsed();
    }
    check(r.evaluations<=o.eval && r.rounds<=o.rounds,"Exceeded search cap");
    if(!r.budget_exhausted && config.revisit)
        check(p.finished && p.final_round==r.rounds,"Missing final unrestricted replay");
    tree=splits(r.tree,d);
    // Independent cold verification outside both clocks and the search budget.
    SequenceLikelihood cold(d.alignment,make_substitution(d.model,d.alignment.datatype,sub),false);
    UndatedDtl fresh(d.species_tree,d.quality,d.mapping,rates,"uniform",true,true,false);
    const auto score=score_tree(r.tree,cold,&fresh,model.eta);
    const double error=std::max(std::abs(score.sequence-r.score.sequence),
                                std::abs(score.reconciliation-r.score.reconciliation));
    check(std::isfinite(score.objective) && std::isfinite(r.score.objective) &&
          error<=1e-7 && std::abs(score.objective-r.score.objective)<=1e-7,"Cold check failed");
    if(pair<0) return out;
    check(p.moves.size()==r.accepted_moves,"Missing accepted topology");
    check(p.hits<=p.replay.evaluations,"Invalid hit count");
    std::cout<<"run pair="<<pair<<" mode="<<name(mode)<<" wall="<<wall<<" cpu="<<cpu
        <<" stop="<<r.stop_reason<<" rounds="<<r.rounds<<" eval="<<r.evaluations
        <<" workers_used="<<r.spr_scoring_workers_used<<" moves="<<r.accepted_moves
        <<" spr_moves="<<r.spr_moves<<" roots="<<r.root_moves<<" actions=";
    for(const auto& m:p.moves) std::cout<<m.substr(0,m.find('@'))<<",";
    std::cout<<" first_tail="<<p.first_tail<<" first_size="<<p.first_size<<" ties="<<p.ties<<" full="<<p.full<<" prefixes="<<p.passes<<" wins="<<p.wins
        <<" proposal_gain="<<proposal_gain<<" prefix_gain="<<p.prefix_gain<<" skipped="<<p.skips<<" saved="<<p.saved<<" replayed="<<p.finished
        <<" replay_branches="<<p.changed<<" fitted="<<p.fitted<<" stores="<<p.stores
        <<" hits="<<p.hits<<" hit_rate="<<(p.replay.evaluations?double(p.hits)/double(p.replay.evaluations):0.)
        <<" invalid="<<p.invalid<<" discarded="<<p.discarded
        <<" bytes="<<p.peak<<" alloc_fail="<<p.failures;
    auto phase=[](const char* label,const Revisit::Time& t){
        std::cout<<" "<<label<<"="<<t.wall<<","<<t.cpu<<","<<t.evaluations;
    };
    phase("nni",p.nni);phase("spr",p.spr);phase("fit",p.update);phase("prefix",p.prefix);phase("tail",p.replay);
    std::cout<<" DTL="<<rates.duplication<<","<<rates.transfer<<","<<rates.loss
        <<" seq="<<r.score.sequence<<" rec="<<r.score.reconciliation<<" score="<<r.score.objective
        <<" cold_err="<<error<<" peak_rss="<<process_peak_bytes()<<" rf_start="<<rf(tree,splits(d.gene_tree,d));
    if(d.truth) std::cout<<" rf_truth="<<rf(tree,splits(*d.truth,d));
    std::cout<<std::endl;
    return out;
}

bool compare(const Run& base,const Run& test) {
    const auto& a=base.r;
    const auto& b=test.r;
    const auto distance=rf(base.tree,test.tree);
    const bool complete=!a.budget_exhausted && !b.budget_exhausted;
    const bool same=a.score.objective==b.score.objective && a.score.sequence==b.score.sequence &&
        a.score.reconciliation==b.score.reconciliation && a.score.ascertainment_correction==b.score.ascertainment_correction &&
        base.rates.duplication==test.rates.duplication && base.rates.transfer==test.rates.transfer &&
        base.rates.loss==test.rates.loss && canonical_newick(a.tree)==canonical_newick(b.tree) && base.p.moves==test.p.moves &&
        a.accepted_moves==b.accepted_moves && a.stop_reason==b.stop_reason && !distance;
    std::cout<<"compare mode="<<name(test.p.mode)<<" complete="<<complete<<" same="<<same
        <<" delta="<<b.score.objective-a.score.objective<<" rf="<<distance
        <<" same_moves="<<(base.p.moves==test.p.moves)<<" eval_saved="<<double(a.evaluations)-double(b.evaluations)
        <<" wall_ratio="<<test.wall/base.wall<<" cpu_ratio="<<test.cpu/base.cpu<<std::endl;
    if(test.p.mode==Revisit::cache && (complete ||
        (a.stop_reason=="max-evaluations" && b.stop_reason=="max-evaluations")))
        check(same && a.trace==b.trace && a.evaluations==b.evaluations && base.p.ties==test.p.ties,
              "Reconciliation reuse changed the search");
    return same;
}

void self_test() {
    Options o;
    o.fit="switch";o.workers=1;o.audit=true;
    // Pointer equality on a pinned immutable context, never raw backend identity.
    for(int change=0;change<3;++change) {
        Revisit p;
        detail::RevisitRows rows;
        auto ctx=std::make_shared<const int>(0);
        const DtlParameters rates{.1,0,1.168};
        rows.begin(p,false,1,ctx,rates,0);
        rows.rows[0]={{1,2},-10,1};
        rows.begin(p,true,1,change==1?std::make_shared<const int>(0):ctx,rates,change==2?.1:0);
        check(!rows.lookup(0,{2,1}) && !rows.lookup(1,{1,2}) &&
              bool(rows.lookup(0,{1,2}))==(change==0),"Context, eta or endpoint failure");
    }
    auto d=fixture();
    auto a=run(d,o,Revisit::base,1);
    auto b=run(d,o,Revisit::early,1);
    auto c=run(d,o,Revisit::cache,1);
    check(compare(a,b) && compare(a,c) && b.p.skips==1 && a.p.wins==1 &&
          a.p.ties && b.p.saved==a.p.first_size && a.r.evaluations==b.r.evaluations+b.p.saved &&
          a.r.accepted_moves==2 && a.r.spr_moves==0 && rf(a.tree,splits(d.gene_tree,d))==2 &&
          c.p.invalid==1 && !c.p.hits && c.p.discarded==a.p.first_size &&
          !a.r.budget_exhausted && !b.r.budget_exhausted && !c.r.budget_exhausted,"Switch failure");
    const auto native=run(d,o,Revisit::base,-1);
    check(native.r.trace==a.r.trace && native.r.evaluations==a.r.evaluations &&
          canonical_newick(native.r.tree)==canonical_newick(a.r.tree),"Native control mismatch");
    auto tight=o;
    tight.eval=a.p.first_tail+3;
    auto cut=run(d,tight,Revisit::base,2);
    auto guarded=run(d,tight,Revisit::early,2);
    check(cut.r.budget_exhausted && cut.r.evaluations==tight.eval && !guarded.p.skips &&
          guarded.r.trace==cut.r.trace && compare(cut,guarded),"Replay cap failure");
    tight=o;tight.rounds=1;
    auto last=run(d,tight,Revisit::early,3);
    check(!last.p.skips && last.p.finished==1 && last.r.stop_reason=="max-rounds","Last round failure");

    // A nonconstant, branch-refitted control. Re-evaluate every hit on
    // the live cursor in addition to the separate cold final verification.
    d.alignment=parse_fasta(
        ">a\nACGAACGTGCGTACGTACGTACGTACCTACGT\n"
        ">b\nGCGCTAGTATGTACGTACGTAAGTACGTACGT\n"
        ">c\nACGTACGTACGTACGTACTTACGTACGTACGT\n"
        ">d\nACGTTCGTACGTACGTACTTACGTACGTATGT\n"
        ">e\nACGTCCGTACGCACGTACGTACGTACGTACTT\n"
        ">f\nACGTACGTACGTACGTATGTACGAACGTACGT\n"
        ">g\nACGTACGTACGAACCGACCTACGTAAGTACGT\n"
        ">h\nACGTACGCACGTCCGTACCTACGTGAGTACGT\n","dna");
    for(auto& n:d.gene_tree.nodes) if(n.parent) n.length=.05;
    o.fit="branches";
    auto plain=run(d,o,Revisit::base,4);
    auto used=run(d,o,Revisit::cache,4);
    check(compare(plain,used) && used.p.changed && used.p.hits && used.p.fitted &&
          used.p.hits+used.p.fitted==used.p.replay.evaluations && !used.p.invalid &&
          !used.r.budget_exhausted,"Branch replay failure");
    auto no_win=run(d,o,Revisit::early,4);
    check(compare(plain,no_win) && !no_win.p.skips && no_win.r.trace==plain.r.trace,"No-win fallback");
    o.cap=31;
    auto prefix=run(d,o,Revisit::cache,5);
    check(compare(plain,prefix) && prefix.p.hits>0 && prefix.p.hits<used.p.hits &&
          prefix.p.peak<=o.cap*sizeof(detail::RevisitRows::Row),"Prefix fallback failure");
    o.fail=true;
    auto failed=run(d,o,Revisit::cache,6);
    check(failed.p.failures && !failed.p.hits && compare(plain,failed),"Allocation fallback failure");
    o.fail=false;o.eval=plain.p.first_tail+plain.p.first_size/2;
    auto partial=run(d,o,Revisit::base,7);
    auto interrupted=run(d,o,Revisit::cache,7);
    check(interrupted.r.budget_exhausted && interrupted.p.hits && compare(partial,interrupted) &&
          interrupted.r.evaluations==o.eval,"Interrupted cache failure");
}
}

int main(int argc,char** argv) try {
    std::cout<<std::setprecision(17);
    if(argc==2 && std::string_view(argv[1])=="--self-test") {
        self_test();
        std::cout<<"PASS\n";
        return 0;
    }
    auto o=parse(argc,argv);
    auto d=o.dir.empty()?fixture():load(o);
    std::cout<<"tips="<<d.mapping.size()<<" species="<<d.quality.species.size()
        <<" sites="<<d.alignment.sites<<" fit="<<o.fit<<" workers="<<o.workers<<std::endl;
    bool complete=true;
    for(auto m:{Revisit::early,Revisit::cache}) if(o.trial=="both" || o.trial==name(m)) {
        for(size_t i=0;i<=o.pairs;++i) {
            auto x=run(d,o,i%2?Revisit::base:m,int(i));
            auto y=run(d,o,i%2?m:Revisit::base,int(i));
            compare(i%2?x:y,i%2?y:x);
            complete &= !x.r.budget_exhausted && !y.r.budget_exhausted;
        }
    }
    return complete?0:2;
} catch(const std::exception& err) {
    std::cerr<<"probe failed: "<<err.what()<<"\n";
    return 1;
}
