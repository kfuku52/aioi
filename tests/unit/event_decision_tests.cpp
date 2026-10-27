#include "aioi/event_decision.hpp"
#include "aioi/json.hpp"
#include <cmath>
#include <iostream>
#include <set>
#include <stdexcept>
using namespace aioi;
namespace {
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
 std::cout<<"X signature / expected utility cases=8; sampled histories="<<sampled<<"\n";
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
