#include "aioi/history.hpp"
#include "aioi/reconciliation.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <cmath>
#include <functional>
#include <set>
namespace aioi {
namespace {
void check(bool value,const char* message){if(!value)throw Error(ExitCode::numerical,message);}
long double logarithm(long double x){check(x>0&&std::isfinite(x),"Replay zero/nonfinite factor");return std::log(x);}
std::string shape(const std::string& a,const std::string& b){return a<b?"("+a+","+b+")":"("+b+","+a+")";}
// Independent elimination for a positive M witness only. This matrix is
// rebuilt from primitive probabilities/ancestry, never from a backend factor.
std::vector<long double> mean_witness(const Tree& tree,const std::vector<long double>& ps,const std::vector<long double>& pd,const std::vector<long double>& pt,const std::vector<std::vector<NodeId>>& recipients){
 const auto n=tree.nodes.size();if(n&&n>8000000/n)throw Error(ExitCode::resource,"Replay certificate exceeds cell ceiling");
 std::vector<std::vector<long double>> a(n,std::vector<long double>(n+1,0));
 for(std::size_t i=0;i<n;++i){a[i][i]=1-2*pd[i]-pt[i];a[i][n]=1;for(auto j:recipients[i])a[i][j]-=pt[i]/static_cast<long double>(recipients[i].size());for(auto j:tree.nodes[i].children)a[i][j]-=ps[i];}
 for(std::size_t k=0;k<n;++k){std::size_t pivot=k;for(std::size_t i=k+1;i<n;++i)if(std::abs(a[i][k])>std::abs(a[pivot][k]))pivot=i;check(a[pivot][k]!=0&&std::isfinite(a[pivot][k]),"Replay singular mean system");std::swap(a[k],a[pivot]);for(std::size_t i=k+1;i<n;++i){auto factor=a[i][k]/a[k][k];a[i][k]=0;for(std::size_t j=k+1;j<=n;++j)a[i][j]-=factor*a[k][j];}}
 std::vector<long double> result(n);for(std::size_t i=n;i-->0;){auto value=a[i][n];for(std::size_t j=i+1;j<n;++j)value-=a[i][j]*result[j];result[i]=value/a[i][i];check(result[i]>0&&std::isfinite(result[i]),"Replay nonpositive mean witness");}return result;
}
using Counts=std::map<std::string,unsigned>;
long double label(const Counts& a,const Counts& b){long double out=0;for(auto [name,k]:a){auto j=b.contains(name)?b.at(name):0;for(unsigned i=1;i<=std::min(k,j);++i)out-=std::log(static_cast<long double>(k+j-i+1))-std::log(static_cast<long double>(i));}return out;}
}
DlReplayScore replay_history(const Tree& s,const QualityResult& quality,const std::map<std::string,std::string>& mapping,DtlParameters p,const std::string& origin,bool cond,const Tree& g,double eta,const History& r){
 const auto so=detail::derivation_postorder(s),ho=detail::derivation_postorder(r.latent_tree),go=detail::derivation_postorder(g);const auto n=s.nodes.size();
 for(auto name:s.leaf_labels())check(quality.species.contains(name),"Replay missing species detection");for(auto name:r.latent_tree.leaf_labels())check(mapping.contains(name)&&quality.species.contains(mapping.at(name)),"Replay invalid leaf mapping");
 check(r.origin<n,"Replay unknown origin");for(auto x:{p.duplication,p.transfer,p.loss})check(x>=0&&std::isfinite(x),"Replay invalid propensity");check(eta>=0&&eta<=1,"Replay invalid eta");
 std::vector<std::set<NodeId>> ancestors(n);for(auto i:so){auto j=i;while(true){ancestors[i].insert(j);if(!s.nodes[j].parent)break;j=*s.nodes[j].parent;}}
 std::vector<std::vector<NodeId>> recipients(n);std::vector<long double> ps(n),pd(n),pt(n),pl(n),rho(n),q(n),empty(n),next(n),witness(n,1);
 for(std::size_t i=0;i<n;++i){for(std::size_t j=0;j<n;++j)if(!ancestors[i].contains(j)&&!ancestors[j].contains(i))recipients[i].push_back(j);
  const long double t=recipients[i].empty()?0:p.transfer,den=1+static_cast<long double>(p.duplication)+t+p.loss;ps[i]=1/den;pd[i]=p.duplication/den;pt[i]=t/den;pl[i]=p.loss/den;
  if(s.nodes[i].leaf()){rho[i]=quality.species.at(s.nodes[i].label).detection;check(rho[i]>=0&&rho[i]<=1,"Replay invalid detection");}
  q[i]=origin=="uniform"?1/static_cast<long double>(n):(origin=="crown"&&i==s.root?1:0);
 }
 check(origin=="uniform"||origin=="crown","Replay undefined origin");
 // A separate polynomial fixed-point iteration from zero. A separately
 // calculated M witness gives a residual error bound, rather than assuming
 // convergence from a small last step. No native backend is constructed.
 const bool no_transfers=std::all_of(pt.begin(),pt.end(),[](auto value){return value==0;});
 if(no_transfers){
  // The independent M certificate and extinction equations are triangular
  // quadratics when no transfer recipient has positive weight. Solve them
  // in postorder rather than imposing a Neumann iteration count near criticality.
  long double bound=0;
  for(auto i:so){long double rhs=1;for(auto child:s.nodes[i].children)rhs+=ps[i]*witness[child];check(1-2*pd[i]>0,"Replay critical DL process");witness[i]=rhs/(1-2*pd[i]);}
  for(auto i:so){long double mh=2*pd[i]*witness[i];for(auto child:s.nodes[i].children)mh+=ps[i]*witness[child];bound=std::max(bound,mh/witness[i]);}
  check(bound<1-1e-12L,"Independent replay DL finite-process witness failed");
  for(auto i:so){const auto& children=s.nodes[i].children;long double observed=children.empty()?rho[i]:(1-empty[children[0]])+empty[children[0]]*(1-empty[children[1]]);
   long double constant=pl[i]+ps[i]*(1-observed);long double gap=ps[i]+pl[i]-pd[i];long double discriminant=gap*gap+4*pd[i]*ps[i]*observed;
   empty[i]=2*constant/(1+std::sqrt(discriminant));check(empty[i]>=0&&empty[i]<=1+1e-15L,"Replay invalid DL extinction");empty[i]=std::min(1.0L,empty[i]);
  }
 }else{
 long double contraction=1;bool certified=false;
 for(unsigned iteration=0;iteration<1000;++iteration){long double bound=0;for(auto i:so){long double mh=(2*pd[i]+pt[i])*witness[i];for(auto j:recipients[i])mh+=pt[i]*witness[j]/recipients[i].size();if(!s.nodes[i].leaf())for(auto c:s.nodes[i].children)mh+=ps[i]*witness[c];next[i]=1+mh;bound=std::max(bound,mh/witness[i]);}if(bound<1-1e-12L){contraction=bound;certified=true;break;}witness.swap(next);}
 if(!certified){witness=mean_witness(s,ps,pd,pt,recipients);contraction=0;for(auto i:so){long double mh=(2*pd[i]+pt[i])*witness[i];for(auto j:recipients[i])mh+=pt[i]*witness[j]/static_cast<long double>(recipients[i].size());for(auto j:s.nodes[i].children)mh+=ps[i]*witness[j];contraction=std::max(contraction,mh/witness[i]);}certified=contraction<1-1e-12L;}
 check(certified,"Independent replay finite-process witness failed");bool converged=false;
 for(unsigned iteration=0;iteration<1000000;++iteration){long double residual=0;for(auto i:so){long double mean=0;for(auto j:recipients[i])mean+=empty[j];if(!recipients[i].empty())mean/=recipients[i].size();long double terminal=s.nodes[i].leaf()?1-rho[i]:empty[s.nodes[i].children[0]]*empty[s.nodes[i].children[1]];next[i]=pl[i]+pd[i]*empty[i]*empty[i]+pt[i]*empty[i]*mean+ps[i]*terminal;residual=std::max(residual,std::abs(next[i]-empty[i])/witness[i]);}empty.swap(next);if(residual/(1-contraction)*(*std::max_element(witness.begin(),witness.end()))<2e-15L){converged=true;break;}}
 check(converged,"Independent replay extinction did not reach certified tolerance");
 }
 std::vector<Counts> counts(r.latent_tree.nodes.size());std::vector<std::set<std::string>> hl(counts.size()),gl(g.nodes.size());std::vector<std::string> gs(g.nodes.size());
 for(auto id:go){if(g.nodes[id].leaf()){gl[id].insert(g.nodes[id].label);gs[id]=json_string(g.nodes[id].label);}else{auto a=g.nodes[id].children[0],b=g.nodes[id].children[1];gl[id]=gl[a];gl[id].insert(gl[b].begin(),gl[b].end());gs[id]=shape(gs[a],gs[b]);}}
 for(auto id:ho){check(!r.latent_tree.nodes[id].length,"H inherited substitution lengths");if(r.latent_tree.nodes[id].leaf()){auto name=r.latent_tree.nodes[id].label;check(mapping.contains(name),"Replay unmapped leaf");counts[id][mapping.at(name)]=1;hl[id].insert(name);}else for(auto c:r.latent_tree.nodes[id].children){for(auto [name,k]:counts[c])counts[id][name]+=k;hl[id].insert(hl[c].begin(),hl[c].end());}}
 check(hl[r.latent_tree.root]==gl[g.root],"Replay H/G leaf identity mismatch");
 std::map<NodeId,const HistoryBlock*> blocks;std::set<NodeId> consumed;for(const auto& b:r.blocks){check(b.source<hl.size()&&b.consumed<hl.size()&&b.target<gl.size()&&b.target_consumed<gl.size(),"Replay unknown X1 node");check(blocks.emplace(b.source,&b).second&&consumed.insert(b.source).second&&consumed.insert(b.consumed).second,"Replay overlapping X1 blocks");}
 std::size_t used=0;long double channel=0;
 std::function<std::string(NodeId)> transform=[&](NodeId id)->std::string{const auto& node=r.latent_tree.nodes[id];if(node.leaf())return json_string(node.label);auto found=blocks.find(id);unsigned eligible=0;for(auto c:node.children)eligible+=!r.latent_tree.nodes[c].leaf();
  if(found==blocks.end()){if(eligible)channel+=logarithm(1-eta);return shape(transform(node.children[0]),transform(node.children[1]));}
  ++used;const auto& b=*found->second;check(b.resolution==1||b.resolution==2,"Replay unknown X1 resolution");check(hl[id]==gl[b.target],"Replay X1 root clade mismatch");check(std::find(node.children.begin(),node.children.end(),b.consumed)!=node.children.end(),"Replay nonadjacent consumed H node");
  const auto& tc=g.nodes[b.target].children;check(std::find(tc.begin(),tc.end(),b.target_consumed)!=tc.end(),"Replay nonadjacent consumed G node");const auto& ab=g.nodes[b.target_consumed].children;check(ab.size()==2,"Replay consumed G leaf");
  check(b.boundary[0]<gl.size()&&b.boundary[1]<gl.size()&&b.boundary[2]<gl.size(),"Replay unknown X1 boundary");check((ab[0]==b.boundary[0]&&ab[1]==b.boundary[1])||(ab[1]==b.boundary[0]&&ab[0]==b.boundary[1]),"Replay X1 A/B boundary mismatch");check(tc[0]==b.boundary[2]||tc[1]==b.boundary[2],"Replay X1 C boundary mismatch");
  std::array<NodeId,3> boundary;for(unsigned k=0;k<3;++k){boundary[k]=absent_node;for(auto h:ho)if(hl[h]==gl[b.boundary[k]])boundary[k]=h;check(boundary[k]!=absent_node,"Replay X1 boundary absent from H");}
  auto first=boundary[b.resolution==1?0:1],remaining=boundary[b.resolution==1?1:0];const auto& raw=r.latent_tree.nodes[b.consumed].children;
  check(raw.size()==2&&((raw[0]==first&&raw[1]==boundary[2])||(raw[1]==first&&raw[0]==boundary[2])),"Replay wrong X1 latent resolution");check(node.children[0]==remaining||node.children[1]==remaining,"Replay wrong X1 remaining clade");channel+=logarithm(eta/(2*static_cast<long double>(eligible)));return shape(shape(transform(boundary[0]),transform(boundary[1])),transform(boundary[2]));
 };
 check(transform(r.latent_tree.root)==gs[g.root]&&used==blocks.size(),"Replay X1 does not reconstruct G");
 long double weight=logarithm(q[r.origin])+channel;std::size_t index=0,terminals=0;std::vector<std::pair<NodeId,NodeId>> pending{{r.latent_tree.root,r.origin}};
 while(!pending.empty()){auto [gene,state]=pending.back();pending.pop_back();std::set<NodeId> visited;
  while(true){check(state<n&&visited.insert(state).second,"Replay repeated hidden state/cycle");check(index<r.events.size(),"Replay missing event");const auto& ev=r.events[index++];check(ev.gene==gene&&ev.species==state,"Replay event order mismatch");const auto& sn=s.nodes[state];const auto& hn=r.latent_tree.nodes[gene];
   if(ev.kind==HistoryKind::hidden_speciation||ev.kind==HistoryKind::hidden_transfer){check(ev.genes==std::array<NodeId,2>{gene,absent_node}&&ev.states[1]==absent_node,"Replay invalid hidden arity");auto dest=ev.states[0];check(dest<n,"Replay invalid hidden destination");
    if(ev.kind==HistoryKind::hidden_speciation){check(!sn.leaf()&&(sn.children[0]==dest||sn.children[1]==dest),"Replay invalid hidden S");auto sibling=sn.children[0]==dest?sn.children[1]:sn.children[0];check(ev.marginalized==sibling,"Replay hidden S side mismatch");weight+=logarithm(ps[state])+logarithm(empty[sibling]);}
    else{check(std::find(recipients[state].begin(),recipients[state].end(),dest)!=recipients[state].end()&&ev.marginalized==state,"Replay hidden T donor/recipient mismatch");weight+=logarithm(pt[state]/recipients[state].size())+logarithm(empty[state]);}state=dest;continue;
   }
   ++terminals;check(ev.marginalized==absent_node,"Replay binary/leaf empty side");
   if(ev.kind==HistoryKind::leaf){check(hn.leaf()&&sn.leaf()&&mapping.at(hn.label)==sn.label,"Replay leaf placement mismatch");check(ev.genes==std::array<NodeId,2>{absent_node,absent_node}&&ev.states==std::array<NodeId,2>{absent_node,absent_node},"Replay leaf children");weight+=logarithm(ps[state])+logarithm(rho[state]);}
   else{auto a=ev.genes[0],b=ev.genes[1];check(!hn.leaf()&&((hn.children[0]==a&&hn.children[1]==b)||(hn.children[0]==b&&hn.children[1]==a)),"Replay binary child mismatch");auto sa=ev.states[0],sb=ev.states[1];
    if(ev.kind==HistoryKind::duplication){check(sa==state&&sb==state,"Replay duplication states");weight+=logarithm(pd[state]);}
    else if(ev.kind==HistoryKind::speciation){check(!sn.leaf()&&((sn.children[0]==sa&&sn.children[1]==sb)||(sn.children[0]==sb&&sn.children[1]==sa)),"Replay speciation states");weight+=logarithm(ps[state]);}
    else{check(ev.kind==HistoryKind::transfer&&sa==state&&std::find(recipients[state].begin(),recipients[state].end(),sb)!=recipients[state].end(),"Replay transfer donor/recipient mismatch");weight+=logarithm(pt[state]/recipients[state].size());}
    weight+=label(counts[a],counts[b]);pending.emplace_back(b,sb);pending.emplace_back(a,sa);
   }break;
  }
 }
 check(index==r.events.size()&&terminals==r.latent_tree.nodes.size(),"Replay extra events");long double z=0;for(std::size_t i=0;i<n;++i)z+=q[i]*(1-empty[i]);if(p.duplication==0&&no_transfers&&p.loss==0){std::vector<long double> observed(n);for(auto i:so){const auto& c=s.nodes[i].children;observed[i]=c.empty()?rho[i]:observed[c[0]]+observed[c[1]]*(1-observed[c[0]]);}z=0;for(std::size_t i=0;i<n;++i)z+=q[i]*observed[i];}auto correction=cond?-logarithm(z):0;return {static_cast<double>(weight),static_cast<double>(correction),static_cast<double>(weight+correction)};
}
}
