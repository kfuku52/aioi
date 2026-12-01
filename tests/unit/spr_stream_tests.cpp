#include "aioi/search.hpp"
#include "aioi/timing.hpp"
#include <iostream>
#include <random>
#include <stdexcept>

namespace {
std::size_t checks=0;
void expect(bool ok,const char* text) {++checks;if(!ok) throw std::runtime_error(text);}
void identical(const aioi::Tree& a,const aioi::Tree& b) {
    expect(a.root==b.root&&a.unrooted==b.unrooted&&a.nodes.size()==b.nodes.size(),"SPR tree layout differs");
    for(std::size_t i=0;i<a.nodes.size();++i) {
        const auto& x=a.nodes[i];const auto& y=b.nodes[i];
        expect(x.parent==y.parent&&x.children==y.children&&x.label==y.label&&x.length==y.length,"SPR ordered node or branch arithmetic differs");
    }
}
void stream(const aioi::Tree& tree,std::size_t radius) {
    const auto old=aioi::spr_neighbors(tree,radius);aioi::SprCandidates candidates(tree,radius);std::size_t count=0;
    const auto scan_size=candidates.prune_scan_size();std::size_t completed=0;
    while(candidates.next()) {
        const auto next=candidates.completed_prune_entries();
        expect(next>=completed&&next<scan_size,"SPR cut progress outside traversal bounds");completed=next;
        expect(count<old.size(),"Extra streamed SPR candidate");identical(candidates.tree(),old[count++]);
        auto rebuilt=tree;aioi::apply_spr(rebuilt,candidates.move());identical(rebuilt,candidates.tree());
    }
    expect(count==old.size()&&!candidates.next(),"Missing SPR candidate or restarted exhausted stream");
    expect(candidates.completed_prune_entries()==scan_size,"Exhausted SPR scan did not complete its cut traversal");
    auto source=tree;aioi::SprCandidates owned(source,radius);source=aioi::parse_newick("single;",false);count=0;
    while(owned.next()) identical(owned.tree(),old[count++]);
}
std::string balanced(unsigned a,unsigned b) {
    if(b-a==1) return "g"+std::to_string(a);const auto mid=(a+b)/2;
    return "("+balanced(a,mid)+","+balanced(mid,b)+")";
}
}
int main() {try {
    std::mt19937 random(2026122202);auto tree=aioi::parse_newick("(((a,b),c),(d,(e,f)));",false);
    for(unsigned iteration=0;iteration<300;++iteration) {
        for(std::size_t radius:{0U,1U,2U,5U}) stream(tree,radius);
        const auto moves=iteration%2?aioi::root_candidates(tree):aioi::nni_neighbors(tree);tree=moves[random()%moves.size()];
        for(std::size_t id=0;id<tree.nodes.size();++id) if((id+iteration)%3==0) tree.nodes[id].length.reset();else tree.nodes[id].length=double(id+iteration)/79;
        if(iteration%17==0) tree=aioi::parse_newick(aioi::canonical_newick(tree),false);
    }
    for(const auto& text:{"a;","(a,b);","((a,b),c);","[&U]((a,b),(c,d),e);"}) stream(aioi::parse_newick(text,false),0);
    auto duplicate=aioi::parse_newick("(((a,b),c),(d,(e,f)));",false);for(auto& node:duplicate.nodes) if(node.leaf()) node.label="same";stream(duplicate,0);
    {
        aioi::TimingSession timer(true);aioi::SprCandidates candidates(aioi::parse_newick(balanced(0,1000)+";",false),5);
        expect(candidates.next(),"Missing 1000-tip SPR prefix");
        expect(timer.counters()[static_cast<std::size_t>(aioi::TimingCounter::spr_candidates)]==1,"Generated unvisited SPR candidates");
    }
    const auto species=aioi::parse_newick("((A,B),(C,D));",true),gene=aioi::parse_newick("((a,c),(b,d));",false);
    {
        auto zero=gene;
        for(auto& node:zero.nodes) node.length=0;
        const auto conserved=aioi::parse_fasta(">a\nA\n>b\nA\n>c\nA\n>d\nA\n","dna");
        aioi::SequenceLikelihood sequence(conserved,aioi::make_substitution(aioi::parse_model("JC",aioi::Datatype::dna),aioi::Datatype::dna));
        aioi::SearchModel fixed{sequence,nullptr,0,{},{}};
        aioi::SearchOptions options;
        options.optimize_branches=false;options.topology_moves="spr";options.root_search="fixed";
        const auto moves=aioi::nni_neighbors(zero).size()+aioi::spr_neighbors(zero).size();
        options.max_evaluations=moves+1;
        const auto r=aioi::search_joint(zero,fixed,options);
        expect(r.stop_reason=="no-improving-tested-move"&&r.evaluations==moves+1&&r.completed_neighborhoods==1,
               "A fully scored fixed neighborhood should finish without a repeated scan");
        identical(r.tree,zero);
    }
    const auto alignment=aioi::parse_fasta(">a\nACGTNRACGTAC\n>b\nACGTR?ACGTTC\n>c\nTCGTN-ACGTGC\n>d\nTCGTNYACGTGC\n","dna");
    aioi::QualityResult quality;for(const auto& label:species.leaf_labels()) quality.species[label].detection=.8;
    const std::map<std::string,std::string> mapping{{"a","A"},{"b","B"},{"c","C"},{"d","D"}};
    for(unsigned config=0;config<4;++config) for(std::size_t cap:{9U,80U,800U,4000U}) {
        const auto substitution=aioi::make_substitution(aioi::parse_model(config%2?"GTR+G4":"JC",aioi::Datatype::dna),aioi::Datatype::dna);
        aioi::SequenceLikelihood old_sequence(alignment,substitution),new_sequence(alignment,substitution);
        aioi::UndatedDtl old_dtl(species,quality,mapping,{.02,.01,.3}),new_dtl(species,quality,mapping,{.02,.01,.3});
        aioi::SearchModel a{old_sequence,&old_dtl,.3,{},{}},b{new_sequence,&new_dtl,.3,{},{}};
        aioi::SearchOptions options;options.max_evaluations=cap;options.max_rounds=3;options.topology_moves="spr";options.spr_radius=2;
        options.optimize_branches=config%2;options.root_search=config<2?"fixed":"all";options.stream_nni=options.stream_spr=false;
        const auto old=aioi::search_joint(gene,a,options);options.stream_nni=options.stream_spr=true;
        const auto fresh=aioi::search_joint(gene,b,options);identical(old.tree,fresh.tree);
        expect(old.trace==fresh.trace&&old.score.objective==fresh.score.objective,"Streamed SPR changed scientific result");
        expect(old.evaluations==fresh.evaluations&&old.accepted_moves==fresh.accepted_moves&&old.spr_moves==fresh.spr_moves&&old.root_candidates==fresh.root_candidates&&old.topology_candidates==fresh.topology_candidates&&old.branch_updates==fresh.branch_updates&&old.stop_reason==fresh.stop_reason,"Streamed SPR changed search/evaluation accounting");
    }
    std::cout<<"SPR stream checks="<<checks<<"; legacy layouts/order/dedup/lengths and search states verified\n";
}catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 1;}}
