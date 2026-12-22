#include "aioi/event_decision.hpp"
#include "aioi/detail/event_expression_limit.hpp"
#include "aioi/json.hpp"
#include "aioi/search.hpp"
#include <algorithm>
#include <cmath>
#include <iostream>
#include <set>
#include <stdexcept>
using namespace aioi;
namespace {
constexpr std::size_t boundary_species_nodes=1999;
constexpr std::size_t expression_cap=detail::event_expression_limit(boundary_species_nodes);
static_assert(expression_cap==4002);
static_assert(!detail::event_expression_limit_unavoidable(boundary_species_nodes,expression_cap));
static_assert(!detail::event_expression_limit_unavoidable(boundary_species_nodes,expression_cap+1));
static_assert(detail::event_expression_limit_unavoidable(boundary_species_nodes,expression_cap+2));
static_assert(!detail::event_expression_limit_unavoidable(0,expression_cap+2));

void require(bool v,const char* m){if(!v)throw std::runtime_error(m);}
std::set<std::string> names(const Json& v){std::set<std::string> out;for(const auto& x:v.array())out.insert(x.string());return out;}
}
int main()try{
 auto s=parse_newick("((A,B),C);",true),g=parse_newick("((a,b),c);",false);
 QualityResult q;for(auto n:s.leaf_labels())q.species[n].detection=.4;
 std::map<std::string,std::string> mapping{{"a","A"},{"b","B"},{"c","C"}};
 EventDecisionOptions options;options.mode="conditional";options.draws=1024;options.seed=13;
 std::size_t positive_x=0,sampled=0;
 for(auto decoder:{"viterbi","sampled"})for(bool conditioned:{false,true})for(auto origin:{"uniform","crown"}){
  options.decoder=decoder;options.candidates=64;options.x_beta=2;
  auto result=parse_json(event_decision_json(s,q,mapping,{.12,.04,.2},origin,conditioned,g,.3,"DTLX",0,options));
  double utility=0;
  for(const std::string type:{"D","T2","X"}){
   std::size_t predicted=0;for(const auto& x:result.at("supports").array())if(x.at("selected").boolean()&&x.at("feature").array()[0].string()==type)++predicted;
   double sum=predicted?0:(result.at("empty_event_draws").contains(type)?result.at("empty_event_draws").at(type).number():0);
   const double b2=type=="X"?4:1;
   for(const auto& x:result.at("supports").array()){
    const auto& f=x.at("feature").array();
    if(f[0].string()=="X"){
     auto remaining=names(f[1]);for(const auto& n:names(f[3]))remaining.erase(n);
     require(remaining==names(f[4]),"X remainder does not equal outer H minus target G join");
     if(x.at("count").number()>0)++positive_x;
    }
    if(options.decoder=="sampled"&&x.at("selected").boolean()&&f[0].string()==type)
     for(const auto& bin:x.at("counts_by_event_total").array())sum+=(1+b2)*bin.array()[1].number()/(b2*bin.array()[0].number()+static_cast<double>(predicted));
   }
   utility+=sum/static_cast<double>(options.draws);
  }
  if(options.decoder=="sampled"){
   const auto& candidates=result.at("candidate_utilities").array();const auto selected=static_cast<std::size_t>(result.at("selected_candidate").number());
   require(std::abs(candidates[selected].at("utility").number()-utility)<1e-12,"Expected sample F_beta disagrees");
   for(const auto& c:candidates)require(c.at("utility").number()<=utility+1e-12,"Selected candidate does not maximize expected F_beta");
   sampled+=static_cast<std::size_t>(result.at("candidate_posterior_samples").number());
  }
 }
 require(positive_x>0,"X signature test vacuous");require(sampled==256,"Missing sampled histories");
 options.decoder="sampled";
 for(double margin:{0.,.03}){
  options.stability_margin=margin;
  auto result=parse_json(event_decision_json(s,q,mapping,{.12,.04,.2},"uniform",true,g,.3,"DTLX",0,options));
  const auto& constraint=result.at("stability_constraint");const auto& candidates=result.at("candidate_utilities").array();
  const auto selected=static_cast<std::size_t>(result.at("selected_candidate").number());
  const auto reference=static_cast<std::size_t>(constraint.at("reference_candidate").number());
  require(reference<result.at("candidate_viterbi_histories").number(),"Reference is not a rootwise Viterbi history");
  require(candidates[reference].at("stability_feasible").boolean(),"Constraint excluded its reference");
  require(candidates[selected].at("stability_feasible").boolean(),"Selected infeasible candidate");
  for(unsigned axis=0;axis<2;++axis)require(candidates[selected].at("D_T_stability").array()[axis].number()+margin+1e-12>=constraint.at("reference_D_T").array()[axis].number(),"D/T protection violated");
  for(const auto& candidate:candidates)if(candidate.at("stability_feasible").boolean())require(candidate.at("utility").number()<=candidates[selected].at("utility").number()+1e-12,"Constrained utility is not maximal");
 }
 // With no D/T/L and only A observable, either the root splits with B
 // undetected or the single gene starts at A. Uniform origins give equal mass.
 const Tree pair=parse_newick("(A,B);",true), tip=parse_newick("a;",false);
 QualityResult detection;
 detection.species["A"].detection=1;
 detection.species["B"].detection=0;
 const std::map<std::string,std::string> single{{"a","A"}};
 const auto half=observable_loss_support(pair,detection,single,{0,0,0},"uniform",true,tip,0,8192,17);
 const auto& calls=half.at("calls").array();
 require(!half.at("complete_detection").boolean() && calls.size()==1,"Missing undetected-side boundary");
 const auto& boundary=calls.front();
 require(names(boundary.at("gene_clade"))==std::set<std::string>{"a"} &&
         names(boundary.at("species_clade"))==std::set<std::string>{"B"} &&
         boundary.at("occurrence").number()==1,"Wrong loss signature");
 require(std::abs(boundary.at("support").number()-.5)<.025 &&
         boundary.at("support").number()==boundary.at("votes").number()/8192,"Analytic boundary support disagrees");
 const auto single_mixture=mixed_root_loss_support(pair,detection,single,{0,0,0},"uniform",true,tip,0,8192,17,
     {{{tip.root,tip.root},1.0}},false);
 require(single_mixture.at("calls").dump()==half.at("calls").dump(),"Singleton mixture changed the analytic posterior");
 // A point mass on an alternative root must draw exactly its fixed-root histories.
 const auto alternatives=root_candidates(g);
 for(const auto& selected : alternatives) {
     LossRootWeights weights;
     for(const auto& candidate : alternatives) {
         const auto& ends=candidate.nodes[candidate.root].children;
         weights[std::minmax(ends[0],ends[1])]=ends==selected.nodes[selected.root].children ? 1.0 : 0.0;
     }
     for(const std::size_t budget : {1,137}) {
         const auto mixture=mixed_root_loss_support(s,q,mapping,{.12,.04,.2},"uniform",true,g,.3,budget,32,weights,false);
         const auto fixed=observable_loss_support(s,q,mapping,{.12,.04,.2},"uniform",true,selected,.3,budget,32);
         require(mixture.at("calls").dump()==fixed.at("calls").dump(),"Mixture changed votes at a deterministic root");
         require(mixture.at("draws_completed").number()==static_cast<double>(budget),"Mixture used wrong total budget");
     }
 }
 detection.species["B"].detection=1;
 const auto empty=observable_loss_support(pair,detection,single,{0,0,0},"uniform",true,tip,0,256,17);
 require(empty.at("draws_completed").number()==0 && empty.at("calls").array().empty(),"Complete detection zero-loss shortcut");
 // With two sampled copies in one species every observed split is a duplication,
 // even with complete detection and exactly zero loss. The two readouts have
 // different analytic shortcuts while sharing the sampled histories.
 const auto both=parse_newick("(a1,a2);",false);
 const auto only_a=parse_newick("A;",true);
 QualityResult full; full.species["A"].detection=1;
 const auto certain=observable_support(only_a,full,{{"a1","A"},{"a2","A"}},{.1,0,0},
     "uniform",true,both,0,37,19,nullptr,false,SupportedEvents::dx);
 require(certain.losses.at("draws_completed").number()==0,"Zero loss should be exact");
 const auto& dc=certain.events.at("calls").array();
 require(dc.size()==1 && dc[0].at("feature").array()[0].string()=="D" &&
         dc[0].at("votes").number()==37 && dc[0].at("support").number()==1,
         "Zero loss suppressed an obligatory duplication");
 require(certain.events.at("sample_mean_counts").at("D").number()==1,"Wrong sampled duplication count");
 require(half.at("mean_empty_boundaries").number()==boundary.at("support").number(),
         "An empty side under incomplete detection must survive in the draw mean");
 // Eta one forces exactly one rotation at the root of this comb. The
 // boundaries (a,b), c, d distinguish repeated copies inside a clade
 // from repeated species across clades. Test both resolutions together.
 {
  auto species=parse_newick("((A,B),C);",true), copies=parse_newick("(((a,b),c),d);",false);
  QualityResult quality;
  for(const auto& label:species.leaf_labels()) quality.species[label].detection=1;
  for(auto [assignment,scope]:std::map<std::string,std::string>{
          {"AAAA","within_species"},{"AABB","two_species"},
          {"ABAC","overlapping_species"},{"AABC","disjoint_species"}}){
   std::map<std::string,std::string> map;
   for(unsigned i=0;i<4;++i) map[std::string(1,"abcd"[i])]=std::string(1,assignment[i]);
   DtlParameters rates{.2,.1,.3};
   auto rep=traceback_history(species,quality,map,rates,"uniform",true,copies,1.);
   const auto doc=parse_json(history_document_json(species,copies,rep,rates,"uniform",true,1.,"DTLX"));
   const auto& summary=doc.at("reconciliations").array()[0].at("summary").at("representative_counts");
   require(summary.at("X").number()==1 && summary.at("X_by_scope").at(scope).number()==1,
           "Representative X scope mismatch");
   auto samples=observable_support(species,quality,map,rates,"uniform",true,copies,1.,128,7,
                                    nullptr,false,SupportedEvents::dtx);
   const auto& means=samples.events.at("sample_mean_counts");
   require(means.at("X").number()==1 && means.at("X_by_scope").at(scope).number()==1,
           "Posterior X scope mismatch");
   require(means.at("T").number()==means.at("T1").number()+means.at("T2").number() &&
           means.at("empty_boundaries").number()==samples.losses.at("mean_empty_boundaries").number() &&
           means.at("empty_boundaries").number()>=means.at("T1").number(),"Wrong transfer projection");
   bool seen=false;
   for(const auto& call:samples.events.at("calls").array()) if(call.at("feature").array()[0].string()=="X"){
    require(call.at("x1_scope").string()==scope,"X support scope mismatch");
    seen=true;
   }
   require(seen,"Missing forced X call");
  }
 }
 const auto missing=observable_support(pair,detection,single,{0,0,.1},"uniform",true,
     tip,0,17,32,nullptr,false,SupportedEvents::dtx);
 require(missing.events.at("calls").array().empty() && missing.events.at("draws_completed").number()==0 &&
         missing.losses.at("draws_completed").number()==17,"Zero event rates suppressed loss sampling");
 std::cout<<"X signature / expected utility cases=8; sampled histories="<<sampled<<"\n";
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
