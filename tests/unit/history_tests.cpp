#include "aioi/history.hpp"
#include "aioi/history_io.hpp"
#include <random>
#include "aioi/reconciliation.hpp"
#include "aioi/error.hpp"
#include <cmath>
#include <iostream>
#include <functional>
#include <set>
#include <algorithm>
#include <iomanip>
#include <locale>
namespace {
void require(bool b,const char* m){if(!b)throw std::runtime_error(m);}
struct DecimalComma : std::numpunct<char> {
    char do_decimal_point() const override {return ',';}
};
struct RestoreLocale {
    std::locale previous;
    ~RestoreLocale() {std::locale::global(previous);}
};
std::map<unsigned,std::vector<std::string>> cache;
std::vector<std::string> trees(unsigned mask){if(cache.contains(mask))return cache[mask];std::vector<std::string> out;if((mask&(mask-1))==0){unsigned i=0;while((1U<<i)!=mask)++i;out.push_back("g"+std::to_string(i));}else{auto first=mask&(~mask+1);for(unsigned left=(mask-1)&mask;left;left=(left-1)&mask){auto right=mask^left;if(!right||!(left&first))continue;for(auto a:trees(left))for(auto b:trees(right))out.push_back("("+a+","+b+")");}}return cache[mask]=out;}
}
int main(int argc,char**)try{
 if(argc>1){std::cout<<std::setprecision(17);unsigned config=0;for(auto st:{"A;","(A,B);","(A,B);"}){auto s=aioi::parse_newick(st,true);aioi::DtlParameters p=config==0?aioi::DtlParameters{16.0/105,0,13.0/35}:config==1?aioi::DtlParameters{1.0/9,0,0}:aioi::DtlParameters{0,.25,0};aioi::QualityResult q;for(auto name:s.leaf_labels())q.species[name].detection=config==2?7.0/16:1;std::map<std::string,std::string> m;for(unsigned i=0;i<5;++i)m["g"+std::to_string(i)]=config==0?"A":(i==0||i==1||i==4?"A":"B");aioi::UndatedDtl backend(s,q,m,p);
 for(unsigned n=1;n<=5;++n)for(auto text:trees((1U<<n)-1))for(double eta:{0.0,.25,2.0/3,1.0}){auto g=aioi::parse_newick(text+";",false);if(!std::isfinite(backend.evaluate(g,eta).log_likelihood)){try{aioi::traceback_history(s,q,m,p,"uniform",true,g,eta);throw std::runtime_error("fabricated impossible history");}catch(const aioi::Error& e){require(e.code()==aioi::ExitCode::numerical,"wrong impossible exit");}std::cout<<"{\"config\":"<<config<<",\"tree\":\""<<text<<"\",\"eta\":"<<eta<<",\"maximum\":null,\"sum\":null,\"document\":null}\n";continue;}auto r=aioi::traceback_history(s,q,m,p,"uniform",true,g,eta);std::cout<<"{\"config\":"<<config<<",\"tree\":\""<<text<<"\",\"eta\":"<<eta<<",\"maximum\":"<<r.log_weight<<",\"sum\":"<<backend.evaluate(g,eta).log_likelihood<<",\"document\":"<<aioi::history_document_json(s,g,r,p,"uniform",true,eta,"DTLX")<<"}\n";}++config;}return 0;
 }
std::size_t cases=0,blocks=0,transfers=0;double max_error=0;
 for(auto st:{"(A,B);","((A,B),C);"}){auto s=aioi::parse_newick(st,true);auto labels=s.leaf_labels();std::map<std::string,std::string> m;for(unsigned i=0;i<5;++i)m["g"+std::to_string(i)]=labels[i%labels.size()];
 for(auto p:{aioi::DtlParameters{.05,.1,.2},aioi::DtlParameters{.3,.2,.5},aioi::DtlParameters{0,0,0}})for(double rho:{.3,1.0})for(auto origin:{"uniform","crown"})for(bool cond:{false,true}){
 aioi::QualityResult q;for(auto name:labels)q.species[name].detection=rho;aioi::UndatedDtl backend(s,q,m,p,origin,cond);
 for(unsigned size=1;size<=5;++size)for(auto text:trees((1U<<size)-1))for(double eta:{0.0,.25,.67,1.0}){
 auto g=aioi::parse_newick(text+";",false);auto before=backend.evaluate(g,eta);if(!std::isfinite(before.log_likelihood))continue;
 auto r=aioi::traceback_history(s,q,m,p,origin,cond,g,eta);auto v=aioi::replay_history(s,q,m,p,origin,cond,g,eta,r);auto after=backend.evaluate(g,eta);
 require(before.log_likelihood==after.log_likelihood,"summed likelihood changed");double error=std::abs(v.log_weight-r.log_weight);max_error=std::max(max_error,error);require(error<1e-10*std::max(1.0,std::abs(r.log_weight)),"independent replay mismatch");require(r.log_weight<=before.log_likelihood+1e-10,"maximum exceeds sum");
 blocks+=r.blocks.size();for(auto e:r.events)transfers+=e.kind==aioi::HistoryKind::transfer||e.kind==aioi::HistoryKind::hidden_transfer;
 auto poisoned=r;poisoned.log_weight=999;require(aioi::replay_history(s,q,m,p,origin,cond,g,eta,poisoned).log_weight==v.log_weight,"stored weights used");
 if(size>1&&p.transfer==0&&eta==0){auto dl=backend.traceback_dl(g);require(std::abs(dl.log_weight-r.log_weight)<1e-10,"DL compatibility mismatch");}
 ++cases;
 }
 }
 }
 // Deep DL families with near-critical duplications used to lose the
 // unit-RHS certificate gap even though the diagonal is subcritical.
 {
  auto species=aioi::parse_newick("(((((((A,B),C),D),E),F),G),H);",true);
  auto gene=aioi::parse_newick("((x,y),z);",false);
  aioi::QualityResult quality;
  for(const auto& name:species.leaf_labels()) quality.species[name].detection=1;
  const std::map<std::string,std::string> map{{"x","A"},{"y","A"},{"z","A"}};
  const aioi::DtlParameters rates{20,0,19.013};
  auto history=aioi::traceback_history(species,quality,map,rates,"uniform",true,gene,1.);
  auto replay=aioi::replay_history(species,quality,map,rates,"uniform",true,gene,1.,history);
  require(std::abs(replay.log_weight-history.log_weight)<1e-9,"Deep DL replay mismatch");
  for(double loss:{19.,18.}) {
   try {
    aioi::replay_history(species,quality,map,{20,0,loss},"uniform",true,gene,1.,history);
    throw std::runtime_error("Replay accepted critical or supercritical DL");
   } catch(const aioi::Error& e) {
    require(std::string(e.what()).find("critical DL")!=std::string::npos,"Wrong DL rejection");
   }
  }
 }
 // Independent boundary checks: nearly critical but finite DL, heterogeneous
 // detection, zero-detection branches, uneven trees, and X channel endpoints.
 std::mt19937_64 rng(2026101502);unsigned diverse=0;double boundary_error=0;
 for(auto text:{"(A,B);","((A,B),(C,D));","(((A,B),C),D);"})for(unsigned trial=0;trial<100;++trial){
  auto species=aioi::parse_newick(text,true);auto names=species.leaf_labels();aioi::QualityResult quality;for(auto name:names)quality.species[name].detection=trial%5==0?1.0:(.1+static_cast<double>(rng()%800)/1000);
  if(trial%7==0)quality.species[names[0]].detection=0;
  std::map<std::string,std::string> map{{"x",names.back()},{"y",names[1]},{"z",names.back()}};auto gene=aioi::parse_newick("((x,y),z);",false);
  double d=trial%3==0?.999:static_cast<double>(rng()%200)/1000;double t=trial%2==0?0:.01+static_cast<double>(rng()%100)/1000;double l=(t>0?1.5:.25)+static_cast<double>(rng()%600)/1000;double x=trial%4==0?0:trial%4==1?1:static_cast<double>(rng()%1000)/1000;
  aioi::DtlParameters rates{d,t,l};aioi::UndatedDtl backend(species,quality,map,rates);auto before=backend.evaluate(gene,x);auto history=aioi::traceback_history(species,quality,map,rates,"uniform",true,gene,x);auto replay=aioi::replay_history(species,quality,map,rates,"uniform",true,gene,x,history);double error=std::abs(replay.log_weight-history.log_weight);boundary_error=std::max(boundary_error,error);require(error<1e-10,"heterogeneous boundary replay mismatch");require(before.log_likelihood==backend.evaluate(gene,x).log_likelihood,"boundary summed score changed");++diverse;
 }
 {auto species=aioi::parse_newick("(A,B);",true),gene=aioi::parse_newick("(a,b);",false);aioi::QualityResult quality;quality.species["A"].detection=1;quality.species["B"].detection=1;std::map<std::string,std::string> map{{"a","A"},{"b","B"}};for(auto rates:{aioi::DtlParameters{.99999,0,0},aioi::DtlParameters{0,.99999,0}}){auto history=aioi::traceback_history(species,quality,map,rates,"uniform",true,gene);auto replay=aioi::replay_history(species,quality,map,rates,"uniform",true,gene,0,history);require(std::abs(replay.log_weight-history.log_weight)<1e-12,"near-critical replay failed");}
  aioi::DtlParameters rates{.99999,0,0};
  auto bad_tree=species;bad_tree.root=aioi::absent_node;try{aioi::fixed_history_state(bad_tree,gene,quality,map,rates,"uniform",true,0,"DL",-1,"topology");throw std::runtime_error("serialized invalid state tree");}catch(const aioi::Error& e){require(e.code()==aioi::ExitCode::input,"wrong invalid tree exit");}}
 std::cout<<"Diverse boundary cases="<<diverse<<" max replay error="<<boundary_error<<'\n';
 // A conditioned pure-observation single lineage has probability one even
 // below machine epsilon. Nontrivial unresolved normalizers must fail explicitly.
 {auto species=aioi::parse_newick("A;",true),gene=aioi::parse_newick("a;",false);aioi::QualityResult quality;std::map<std::string,std::string> map{{"a","A"}};
  for(double detection:{1e-6,1e-14,1e-20}){quality.species["A"].detection=detection;aioi::DtlParameters rates{0,0,0};aioi::UndatedDtl backend(species,quality,map,rates);require(std::abs(backend.evaluate(gene).log_likelihood)<1e-12,"pure observation probability exceeded one");auto history=aioi::traceback_history(species,quality,map,rates,"uniform",true,gene);require(std::abs(aioi::replay_history(species,quality,map,rates,"uniform",true,gene,0,history).log_weight)<1e-12,"small observation replay unstable");auto dl=backend.traceback_dl(gene);require(std::abs(aioi::replay_dl_derivation(species,quality,map,rates,"uniform",true,gene,dl).log_weight)<1e-12,"small observation A1 replay unstable");}
  quality.species["A"].detection=0;try{aioi::UndatedDtl undefined(species,quality,map,{.1,0,.2});throw std::runtime_error("accepted zero-probability conditioning");}catch(const aioi::Error& e){require(e.code()==aioi::ExitCode::input,"wrong zero conditioning exit");}
  quality.species["A"].detection=1e-14;try{aioi::UndatedDtl unsafe(species,quality,map,{.9,0,0});throw std::runtime_error("accepted unresolved ascertainment precision");}catch(const aioi::Error& e){require(e.code()==aioi::ExitCode::numerical,"wrong precision exit");}}
 // Emit one native wire fixture for independent exact development reference.
 auto s=aioi::parse_newick("(A,B);",true),g=aioi::parse_newick("((g0,g1),g2);",false);aioi::QualityResult q;q.species["A"].detection=.3;q.species["B"].detection=.7;std::map<std::string,std::string> m{{"g0","A"},{"g1","B"},{"g2","A"}};aioi::DtlParameters p{.1,.2,.3};auto r=aioi::traceback_history(s,q,m,p,"uniform",true,g,.67);
 {
  const auto expected=aioi::history_document_json(s,g,r,p,"uniform",true,.67,"DTLX");
  const RestoreLocale locale{std::locale::global(std::locale(std::locale::classic(),new DecimalComma))};
  const auto localized=aioi::history_document_json(s,g,r,p,"uniform",true,.67,"DTLX");
  require(localized==expected,"History document depends on the numeric locale");
  require(aioi::parse_json(localized).at("kind").string()=="reconciliation_document",
          "Localized history document is invalid JSON");
 }
 auto bad=r;bad.events.pop_back();try{aioi::replay_history(s,q,m,p,"uniform",true,g,.67,bad);throw std::runtime_error("accepted missing event");}catch(const aioi::Error&){}
 // Malformed public wire payloads must reject before indexed access.
 for(unsigned mutation=0;mutation<4;++mutation){auto malformed=r;if(mutation==0)malformed.origin=aioi::absent_node;else if(mutation==1)malformed.events[0].gene=aioi::absent_node;else if(mutation==2){aioi::HistoryBlock b;b.source=aioi::absent_node;malformed.blocks.push_back(b);}else malformed.events[0].kind=static_cast<aioi::HistoryKind>(999);
 try{aioi::history_document_json(s,g,malformed,p,"uniform",true,.67,"DTLX");throw std::runtime_error("serialized malformed history");}catch(const aioi::Error& e){require(e.code()==aioi::ExitCode::input,"wrong malformed document exit");}}
 auto missing_quality=q;missing_quality.species.erase("A");try{aioi::replay_history(s,missing_quality,m,p,"uniform",true,g,.67,r);throw std::runtime_error("accepted missing replay quality");}catch(const aioi::Error&){}
 try{aioi::traceback_history(s,q,m,p,"uniform",true,g,.67,1);throw std::runtime_error("ignored ceiling");}catch(const aioi::Error& e){require(e.code()==aioi::ExitCode::resource,"wrong ceiling exit");}
 std::cout<<"{\"cases\":"<<cases<<",\"selected_X1_blocks\":"<<blocks<<",\"transfers\":"<<transfers<<",\"max_replay_error\":"<<max_error<<"}\n";
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
