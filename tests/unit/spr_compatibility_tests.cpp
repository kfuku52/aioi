#include "aioi/search.hpp"
#include "aioi/detail/tip_spr.hpp"
#include "aioi/error.hpp"
#include "aioi/local_msc.hpp"
#include "aioi/timing.hpp"
#include <algorithm>
#include <iostream>
#include <numeric>
#include <random>
#include <stdexcept>

namespace {
std::size_t checks=0,proposals=0;
void expect(bool ok,const char* message) {++checks;if(!ok) throw std::runtime_error(message);}
void tip_distance_proposals() {
    const auto tree=aioi::parse_newick("(((a:2,b:1):.1,c:.5):.1,(d:.4,(e:.3,f:.2):.1):.1);",false);
    const auto alignment=aioi::parse_fasta(">a\nAAAACCCC\n>b\nAA??????\n>c\nAAAACCGG\n>d\nAAAACCGG\n>e\nGGGGGGGG\n>f\nGGGGGGGG\n","dna");
    const auto patterns=aioi::compress_patterns(alignment);
    const auto candidates=aioi::detail::propose_tip_spr(tree,patterns);
    expect(candidates.size()==3,"The sparse query must be omitted");
    const auto& first=candidates.front();
    expect(tree.nodes[first.move.pruned].label=="a","Longest pendant branch must be tried first");
    expect(tree.nodes[first.move.target].label=="c","Nearest taxon must meet overlap and use deterministic ties");
    expect(first.stem_length==.125,"SPR distance must count weighted sites");
}
void clade_distance_proposals() {
    auto tree=aioi::parse_newick("((((a:.03125,b:.03125):2,(c:.1,d:.1):.1):.1,(e:.1,f:.1):.1):.1,((g:.1,h:.1):.1,(i:.1,j:.1):.1):.1);",false);
    const auto alignment=aioi::parse_fasta(
        ">a\nAAAACCCC\n>b\nAAAGCCCC\n>c\nAA??????\n>d\nGGGGGGGG\n"
        ">e\nAAAACCGG\n>f\nGGGGGGGG\n>g\nAAAACCGG\n>h\nGGGGGGGG\n"
        ">i\nGGGGGGGG\n>j\nGGGGGGGG\n","dna");
    auto patterns=aioi::compress_patterns(alignment);
    const auto candidates=aioi::detail::propose_clade_spr(tree,patterns);
    expect(candidates.size()==2,"Expected the nearest sufficiently observed tip and its parent");
    const auto first=candidates[0].move,second=candidates[1].move;
    expect(tree.nodes[first.target].label=="e" && tree.nodes[first.target].parent==second.target,
           "Resolve equal clade distances by taxon label and omit sparse observations");
    expect(first.pruned==second.pruned && tree.nodes[first.pruned].children.size()==2 &&
           tree.nodes[first.pruned].length==2,"Only the unusually long internal stem qualifies");
    expect(candidates[0].stem_length==.125 && candidates[1].stem_length==.125,
           "Seed the clade stem from weighted mismatch minus average within-clade depth");
    tree.nodes[first.pruned].length=.1;
    expect(aioi::detail::propose_clade_spr(tree,patterns).empty(),"Ordinary stems should need no clade probes");
    tree.nodes[first.pruned].length=2;
    for(auto& site:patterns.masks) for(auto& mask:site) mask=15;
    expect(aioi::detail::propose_clade_spr(tree,patterns).empty(),"An unobserved clade cannot select an external tip");
}
void identical(const aioi::Tree& a,const aioi::Tree& b) {
    expect(a.root==b.root&&a.unrooted==b.unrooted&&a.nodes.size()==b.nodes.size(),"SPR layout differs");
    for(std::size_t i=0;i<a.nodes.size();++i) {const auto& x=a.nodes[i];const auto& y=b.nodes[i];expect(x.label==y.label&&x.children==y.children&&x.parent==y.parent&&x.length==y.length,"SPR ordered node/optional length differs");}
}
void stream(const aioi::Tree& tree,std::size_t radius,bool collisions=false) {
    const auto old=aioi::spr_neighbors(tree,radius);
    aioi::SprCandidates next(tree,radius,collisions?0:~std::uint64_t{0});std::size_t i=0;
    const auto size=next.unrestricted_size();
    if(size) expect(*size==old.size(),"Computed SPR size disagreed with the exact neighborhood");
    expect(next.has_remaining(old.size())&&!next.has_remaining(old.size()+1),"SPR prefix count differs");
    identical(next.tree(),tree);
    while(next.next()) {
        expect(i<old.size(),"Extra SPR proposal");identical(next.tree(),old[i++]);++proposals;
        auto replay=tree;aioi::apply_spr(replay,next.move());identical(replay,next.tree());
    }
    expect(i==old.size()&&!next.next(),"Missing SPR proposal/restarted exhausted stream");identical(next.tree(),tree);
    expect(next.unrestricted_size()==size,"SPR size changed with the cursor");
    auto source=tree;aioi::SprCandidates owned(source,radius);source=aioi::parse_newick("(x,y);",false);
    if(owned.next()) {
        auto copied=owned;aioi::SprCandidates assigned(tree);assigned=owned;
        auto moved=std::move(copied);expect(!copied.next(),"Moved-from iterator restarted");
        identical(owned.tree(),old.front());
        expect(owned.has_remaining(old.size()-1)&&!owned.has_remaining(old.size()),"SPR prefix ignored cursor");
        identical(owned.tree(),old.front());
        for(i=1;owned.next();++i) {expect(moved.next()&&assigned.next(),"Copied SPR iterator ended early");identical(owned.tree(),old[i]);identical(moved.tree(),old[i]);identical(assigned.tree(),old[i]);}
        expect(i==old.size()&&!moved.next()&&!assigned.next(),"Copied iterator has extra proposals");
    }
}
aioi::Tree permute(const aioi::Tree& t,std::mt19937& rng) {
    std::vector<aioi::NodeId> ids(t.nodes.size());std::iota(ids.begin(),ids.end(),0);std::shuffle(ids.begin(),ids.end(),rng);
    auto out=t;out.root=ids[t.root];
    for(std::size_t i=0;i<t.nodes.size();++i) {auto n=t.nodes[i];if(n.parent) n.parent=ids[*n.parent];for(auto& c:n.children) c=ids[c];out.nodes[ids[i]]=std::move(n);}
    return out;
}
void results(const aioi::SearchResult& a,const aioi::SearchResult& b) {
    identical(a.tree,b.tree);expect(a.trace==b.trace,"SPR changed search trace");
    expect(a.score.sequence==b.score.sequence&&a.score.reconciliation==b.score.reconciliation&&a.score.ascertainment_correction==b.score.ascertainment_correction&&a.score.parameter_prior==b.score.parameter_prior&&a.score.objective==b.score.objective,"SPR changed exact score");
    expect(a.evaluations==b.evaluations&&a.accepted_moves==b.accepted_moves&&a.branch_updates==b.branch_updates&&a.rounds==b.rounds&&a.budget_exhausted==b.budget_exhausted&&a.stop_reason==b.stop_reason&&a.rescue_candidates==b.rescue_candidates&&a.root_moves==b.root_moves&&a.spr_moves==b.spr_moves&&a.root_candidates==b.root_candidates&&a.topology_candidates==b.topology_candidates&&a.root_eta_evaluations==b.root_eta_evaluations&&a.local_msc_selected==b.local_msc_selected&&a.local_msc_selection_rounds==b.local_msc_selection_rounds,"SPR changed search accounting");
}
}
int main() {try {
    tip_distance_proposals();
    clade_distance_proposals();
    std::mt19937 rng(2026101503);
    for(const auto& text:{"a;","(a:0,b:10);","((a,b),c);","(((a,b)named,c),(d,e));","[&U] ((a,b),(c,d),e);"}) {
        const auto t=aioi::parse_newick(text,false);for(std::size_t radius:{0U,1U,2U,3U,5U,100U}) stream(t,radius,true);
    }
    // All 105 rooted labelled binary topologies on five tips, independently
    // traversed through the unchanged legacy NNI graph and canonical keys.
    std::vector<aioi::Tree> shapes{aioi::parse_newick("((((a,b),c),d),e);",false)};std::set<std::string> keys{aioi::canonical_newick(shapes.front(),false)};
    for(std::size_t i=0;i<shapes.size();++i) for(auto& t:aioi::nni_neighbors(shapes[i])) if(keys.insert(aioi::canonical_newick(t,false)).second) shapes.push_back(std::move(t));
    expect(shapes.size()==105,"Five-tip topology enumeration incomplete");
    for(const auto& t:shapes) for(std::size_t radius:{0U,1U,2U,3U,5U,100U}) stream(t,radius);
    auto t=aioi::parse_newick("(((a,b),c),(d,(e,f)));",false);
    for(unsigned i=0;i<1000;++i) {
        if(i%7==0) t=permute(t,rng);
        for(std::size_t j=0;j<t.nodes.size();++j) if((i+j)%3==0) t.nodes[j].length.reset();else t.nodes[j].length=(i+j)%5==0?0:double(i+j)/123;
        stream(t,i%7,i%53==0);
        const auto old=i%2?aioi::spr_neighbors(t,3):aioi::root_candidates(t);if(!old.empty()) t=old[rng()%old.size()];
        if(i%19==0) t=aioi::parse_newick(aioi::canonical_newick(t),false);
    }
    for(unsigned mode=0;mode<3;++mode) {
        auto aliases=t;unsigned i=0;for(auto& n:aliases.nodes) if(n.leaf()) {if(mode==0||i++%2==0) n.label="same'(),";}
        for(std::size_t radius:{0U,1U,2U,5U}) stream(aliases,radius,true);
    }
    expect(proposals>10000,"Too few SPR apply/rollback comparisons");
    auto balanced=[&](auto&& self,unsigned a,unsigned b)->std::string {if(b-a==1) return "g"+std::to_string(a);const auto m=(a+b)/2;return "("+self(self,a,m)+","+self(self,m,b)+")";};
    const auto big=aioi::parse_newick(balanced(balanced,0,1000)+";",false);
    expect(aioi::SprCandidates(big,0).unrestricted_size().value_or(0)>1000000,"Large unrestricted size missing");
    expect(!aioi::SprCandidates(big,4).unrestricted_size(),"Unrestricted size applied to a radius-limited scan");
    {aioi::TimingSession timing(true);aioi::SprCandidates first(big,5);expect(first.next(),"Missing large SPR prefix");expect(timing.counters()[static_cast<std::size_t>(aioi::TimingCounter::spr_candidates)]==1,"Generated an unvisited SPR suffix");}
    const auto species=aioi::parse_newick("((A,B),(C,D));",true),gene=aioi::parse_newick("((a,c),(b,d));",false);
    const auto alignment=aioi::parse_fasta(">a\nACGTNRACGTAC\n>b\nACGTR?ACGTTC\n>c\nTCGTN-ACGTGC\n>d\nTCGTNYACGTGC\n","dna");
    aioi::QualityResult quality;for(const auto& label:species.leaf_labels()) quality.species[label].detection=.8;
    const std::map<std::string,std::string> mapping{{"a","A"},{"b","B"},{"c","C"},{"d","D"}};
    aioi::LocalMscOptions guide_options;guide_options.max_windows=1;guide_options.profile_budget=50;guide_options.evaluation_budget=150;
    aioi::LocalMscGuide old_guide(species,mapping,alignment,guide_options),new_guide(species,mapping,alignment,guide_options);
    std::size_t fits=0,roots=0,rescues=0,msc_rounds=0;
    for(unsigned config=0;config<8;++config) for(std::size_t cap:{1U,9U,40U,120U,600U,2500U}) {
        const auto substitution=aioi::make_substitution(aioi::parse_model(config%2?"GTR+G4":"JC",aioi::Datatype::dna),aioi::Datatype::dna);
        const aioi::DtlParameters rates{.02,config%3==1?0:.01,.3};const double eta=config%2?0:.3;
        aioi::SequenceLikelihood before(alignment,substitution),after(alignment,substitution);aioi::UndatedDtl old_dtl(species,quality,mapping,rates),new_dtl(species,quality,mapping,rates);
        aioi::SearchModel a{before,config%3?&old_dtl:nullptr,eta,{},{}},b{after,config%3?&new_dtl:nullptr,eta,{},{}};
        std::size_t old_fits=0,new_fits=0;
        if(config>=4) {
            a.fit_parameters=[&](const auto& tree,auto& score,auto& evaluations,auto budget) {if(evaluations>=budget) return false;++evaluations;++old_fits;score=aioi::score_tree(tree,before,a.reconciliation,a.eta);return true;};
            b.fit_parameters=[&](const auto& tree,auto& score,auto& evaluations,auto budget) {if(evaluations>=budget) return false;++evaluations;++new_fits;score=aioi::score_tree(tree,after,b.reconciliation,b.eta);return true;};
        }
        if(config>=6) {a.local_msc=&old_guide;b.local_msc=&new_guide;}
        aioi::SearchOptions options;options.topology_moves="spr";options.spr_radius=config%3==0?0:config%3==1?2:5;options.max_evaluations=cap;options.max_rounds=4;options.optimize_branches=config%2;options.root_search=config%4<2?"fixed":"all";options.candidate_refinements=config%3?2:0;
        options.stream_spr=false;const auto x=aioi::search_joint(gene,a,options);options.stream_spr=true;const auto y=aioi::search_joint(gene,b,options);results(x,y);expect(old_fits==new_fits,"SPR changed parameter-fit schedule");fits+=new_fits;
        if(config>=6) expect(old_guide.diagnostics(x.tree,"select")==new_guide.diagnostics(y.tree,"select"),"SPR changed MSC ranking diagnostics/cache accounting");
        roots+=y.root_candidates;rescues+=y.rescue_candidates;msc_rounds+=y.local_msc_selection_rounds;
    }
    expect(fits>0&&roots>0&&rescues>0&&msc_rounds>0,"Fit/root/rescue/MSC paths not exercised");
    std::cout<<"SPR stream checks="<<checks<<", ordered proposals="<<proposals<<", fit calls="<<fits<<", root candidates="<<roots<<", rescue candidates="<<rescues<<", MSC rounds="<<msc_rounds<<"; exhaustive five-tip trees, forced hash collisions, duplicate labels, rollback/copies, budgets, roots, refinement/rescue and MSC ranking verified\n";
}catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
