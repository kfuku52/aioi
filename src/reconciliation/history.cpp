#include "aioi/history.hpp"
#include "aioi/reconciliation.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <cmath>
#include <memory>
#include <set>
#include <functional>
namespace aioi {
namespace {
constexpr double minus_inf=-std::numeric_limits<double>::infinity();
double logp(double x) {return x>0?std::log(x):minus_inf;}
using Counts=std::map<std::string,unsigned>;
struct Trace;
using Ptr=std::shared_ptr<const Trace>;
struct Trace {HistoryKind kind;NodeId species=absent_node;std::string leaf;Ptr left,right;bool channel=false;NodeId target=absent_node,target_consumed=absent_node;unsigned resolution=0;};
struct Cell {double weight=minus_inf;Ptr trace;};
struct Values {Counts counts;std::vector<Cell> cells;};
struct Engine {
 const Tree& species;const std::map<std::string,std::string>& mapping;const Tree& observed;
 std::vector<double> ps,pd,pt,e,rho,q;std::vector<std::vector<NodeId>> recipients;
 std::vector<double> log_ps,log_pd,log_pt,log_e,log_rho;
 std::vector<std::array<NodeId,2>> species_children;
 std::vector<NodeId> order;std::vector<std::string> sid,gid;double eta,z,bound=0;bool conditioned;
 std::size_t used=0,ceiling;std::map<NodeId,Values> cache;
 Engine(const Tree& s,const QualityResult& quality,const std::map<std::string,std::string>& m,DtlParameters p,const std::string& origin,bool cond,const Tree& g,double x,std::size_t limit):species(s),mapping(m),observed(g),eta(x),conditioned(cond),ceiling(limit) {
  if(!(eta>=0&&eta<=1&&std::isfinite(eta))) invalid("Invalid history eta");
  order=detail::derivation_postorder(s);detail::derivation_postorder(g);sid=detail::derivation_node_ids(s,"S");gid=detail::derivation_node_ids(g,"G");
  std::sort(order.begin(),order.end(),[&](auto a,auto b){return sid[a]<sid[b];});
  const auto n=s.nodes.size();if(n&&n>ceiling/n)throw Error(ExitCode::resource,"History recipient graph exceeds configured cell ceiling");recipients.resize(n);ps.resize(n);pd.resize(n);pt.resize(n);rho.resize(n);q.assign(n,origin=="uniform"?1.0/n:0);
  if(origin=="crown") q[s.root]=1;else if(origin!="uniform") unsupported("Undefined history origin");
  auto ancestor=[&](NodeId a,NodeId b){while(true){if(a==b)return true;if(!s.nodes[b].parent)return false;b=*s.nodes[b].parent;}};
  for(auto i:order) {for(auto j:order)if(!ancestor(i,j)&&!ancestor(j,i))recipients[i].push_back(j);
   double t=recipients[i].empty()?0:p.transfer,den=1+p.duplication+t+p.loss;ps[i]=1/den;pd[i]=p.duplication/den;pt[i]=t/den;
   if(s.nodes[i].leaf())rho[i]=quality.species.at(s.nodes[i].label).detection;}
  // A fresh native summed backend supplies E. The independent replay below
  // instead solves its own equations and never reads these values.
  UndatedDtl native(s,quality,m,p,origin,cond,false,false);e=native.extinction();z=native.ascertainment_probability();
  if(!(native.finite_process_bound()<1-1e-12))throw Error(ExitCode::numerical,"History lacks a finite-process certificate");
  // These primitive probabilities are fixed for this complete traceback. Cache
  // libm's same log values; keep every score addition in its original order.
  log_ps.resize(n);log_pd.resize(n);log_pt.resize(n);log_e.resize(n);log_rho.resize(n);species_children.resize(n);
  std::vector<double> empty_mean(n);
  for(auto i:order){log_ps[i]=logp(ps[i]);log_pd[i]=logp(pd[i]);log_pt[i]=recipients[i].empty()?minus_inf:logp(pt[i]/static_cast<double>(recipients[i].size()));log_e[i]=logp(e[i]);log_rho[i]=logp(rho[i]);
   if(!s.nodes[i].leaf())species_children[i]=children(s,sid,i);
   for(auto j:recipients[i])empty_mean[i]+=e[j];if(!recipients[i].empty())empty_mean[i]/=static_cast<double>(recipients[i].size());}
  // Independent positive witness h for A_E, from Neumann iteration. A_E h<h
  // proves every event-expanded cycle contracts; optimal paths are simple.
  std::vector<double> h(n,1),next(n);bool certified=false;
  for(unsigned iteration=0;iteration<100000;++iteration) {
   double largest=0;for(auto i:order){
    double ah=(2*pd[i]*e[i]+pt[i]*empty_mean[i])*h[i];for(auto j:recipients[i])ah+=pt[i]*e[i]*h[j]/recipients[i].size();
    const auto& c=s.nodes[i].children;if(!c.empty())ah+=ps[i]*(e[c[1]]*h[c[0]]+e[c[0]]*h[c[1]]);next[i]=1+ah;largest=std::max(largest,ah/h[i]);}
   if(largest<1-1e-12){bound=largest;certified=true;break;}h.swap(next);
  }
  if(!certified)throw Error(ExitCode::numerical,"History hidden paths lack a contraction witness");
 }
 void account() {const auto n=species.nodes.size();if(n>ceiling-used)throw Error(ExitCode::resource,"History exceeds configured cell ceiling");used+=n;}
 std::array<NodeId,2> children(const Tree& t,const std::vector<std::string>& ids,NodeId id)const {auto a=t.nodes[id].children[0],b=t.nodes[id].children[1];if(ids[b]<ids[a])std::swap(a,b);return {a,b};}
 void close(Values& v) {
  // Synchronous max relaxation retains immutable path provenance. No inverse
  // matrix or aggregated transfer coefficient is maximized.
  std::vector<Cell> previous(v.cells.size());
  for(std::size_t step=1;step<species.nodes.size();++step){previous=v.cells;bool changed=false;
   for(auto i:order){auto take=[&](double score,HistoryKind kind,NodeId next){if(score>v.cells[i].weight){v.cells[i]={score,std::make_shared<Trace>(Trace{kind,i,"",previous[next].trace,{}})};changed=true;}};
    if(!species.nodes[i].leaf()){auto c=species_children[i];for(unsigned j=0;j<2;++j)take(log_ps[i]+log_e[c[1-j]]+previous[c[j]].weight,HistoryKind::hidden_speciation,c[j]);}
    for(auto j:recipients[i])take(log_pt[i]+log_e[i]+previous[j].weight,HistoryKind::hidden_transfer,j);
    // Hidden D and donor-surviving T are self loops, each <1 under the
    // certificate; including them would strictly decrease a positive path.
   }if(!changed)break;
  }
 }
 Values leaf(NodeId id) {account();Values v;v.counts[mapping.at(observed.nodes[id].label)]=1;v.cells.resize(species.nodes.size());for(auto s:order)if(species.nodes[s].leaf()&&species.nodes[s].label==mapping.at(observed.nodes[id].label))v.cells[s]={log_ps[s]+log_rho[s],std::make_shared<Trace>(Trace{HistoryKind::leaf,s,observed.nodes[id].label,{},{}})};close(v);return v;}
 Values join(const Values& u,const Values& v) {account();Values r;r.counts=u.counts;for(auto [name,k]:v.counts)r.counts[name]+=k;r.cells.resize(species.nodes.size());double label=0;
  for(auto [name,a]:u.counts){auto b=v.counts.contains(name)?v.counts.at(name):0;if(b)label+=std::lgamma(a+1.0)+std::lgamma(b+1.0)-std::lgamma(a+b+1.0);}
  for(auto s:order){auto take=[&](double event_log,HistoryKind kind,NodeId a,NodeId b,bool swap){const auto& l=swap?v.cells[a]:u.cells[a];const auto& rr=swap?u.cells[b]:v.cells[b];double score=event_log+label+l.weight+rr.weight;if(score>r.cells[s].weight)r.cells[s]={score,std::make_shared<Trace>(Trace{kind,s,"",l.trace,rr.trace})};};
   for(bool flip:{false,true})take(log_pd[s],HistoryKind::duplication,s,s,flip);
   if(!species.nodes[s].leaf()){auto c=species_children[s];for(bool flip:{false,true})take(log_ps[s],HistoryKind::speciation,c[0],c[1],flip);}
   for(auto f:recipients[s])for(bool flip:{false,true})take(log_pt[s],HistoryKind::transfer,s,f,flip);
  }close(r);return r;
 }
 void channel(Values& v,double factor,NodeId target,NodeId consumed=absent_node,unsigned resolution=0){const auto log_factor=logp(factor);for(auto& cell:v.cells){cell.weight+=log_factor;if(cell.trace)cell.trace=std::make_shared<Trace>(Trace{HistoryKind::leaf,absent_node,"",cell.trace,{},true,target,consumed,resolution});}}
 // Cached values are immutable; map insertion keeps existing references valid
 // while recursive X1 alternatives request more children.
 const Values& inside(NodeId id){auto found=cache.find(id);if(found!=cache.end())return found->second;auto result=compute(id);return cache.emplace(id,std::move(result)).first->second;}
 Values compute(NodeId id){if(observed.nodes[id].leaf())return leaf(id);auto c=children(observed,gid,id);const auto& l=inside(c[0]);const auto& r=inside(c[1]);auto best=join(l,r);const bool eligible=!observed.nodes[c[0]].leaf()||!observed.nodes[c[1]].leaf();channel(best,eligible?1-eta:1,id);
  if(eta==0)return best;
  for(unsigned side=0;side<2;++side){auto ab=c[side];if(observed.nodes[ab].leaf())continue;auto a=children(observed,gid,ab);const auto& va=inside(a[0]);const auto& vb=inside(a[1]);const auto& vc=side?l:r;
   for(unsigned resolution=1;resolution<=2;++resolution){const auto& first=resolution==1?va:vb;const auto& remaining=resolution==1?vb:va;auto raw=join(first,vc);auto outer=join(raw,remaining);unsigned latent_eligible=1+(!observed.nodes[a[resolution==1?1:0]].leaf());channel(outer,eta/(2*latent_eligible),id,ab,resolution);
    for(std::size_t s=0;s<best.cells.size();++s)if(outer.cells[s].weight>best.cells[s].weight)best.cells[s]=outer.cells[s];
   }
  }return best;
 }
 NodeId emit(const Ptr& ptr,History& r,NodeId gene=absent_node)const {
  if(!ptr)throw Error(ExitCode::numerical,"Missing history backpointer");
  if(ptr->channel){auto g=emit(ptr->left,r,gene);if(ptr->resolution){const auto& outer=r.latent_tree.nodes[g];NodeId raw=outer.children[0];if(r.latent_tree.nodes[raw].leaf())raw=outer.children[1];
    // The selected reconciliation may swap event slots. Identify consumed
    // raw clade by the union of first and C observed boundary leaf sets.
    auto tc=children(observed,gid,ptr->target),ac=children(observed,gid,ptr->target_consumed);auto cc=tc[0]==ptr->target_consumed?tc[1]:tc[0];
    std::function<std::set<std::string>(const Tree&,NodeId)> leaves=[&](const Tree& tree,NodeId node){std::set<std::string> out;if(tree.nodes[node].leaf())out.insert(tree.nodes[node].label);else for(auto child:tree.nodes[node].children){auto part=leaves(tree,child);out.insert(part.begin(),part.end());}return out;};
    auto expected=leaves(observed,ac[ptr->resolution==1?0:1]);auto other=leaves(observed,cc);expected.insert(other.begin(),other.end());
    bool located=false;for(auto child:outer.children)if(leaves(r.latent_tree,child)==expected){raw=child;located=true;}
    if(!located)throw Error(ExitCode::numerical,"X1 consumed clade missing from selected H");
    r.blocks.push_back({g,raw,ptr->target,ptr->target_consumed,{ac[0],ac[1],cc},ptr->resolution});}
   return g;}
  if(gene==absent_node){gene=r.latent_tree.nodes.size();r.latent_tree.nodes.push_back(Node{});}
  if(ptr->kind==HistoryKind::hidden_speciation||ptr->kind==HistoryKind::hidden_transfer){auto next=ptr->left;while(next->channel)next=next->left;NodeId destination=next->species;NodeId empty=ptr->species;
   if(ptr->kind==HistoryKind::hidden_speciation){const auto& c=species.nodes[ptr->species].children;empty=c[0]==destination?c[1]:c[0];}
   r.events.push_back({ptr->kind,gene,ptr->species,{gene,absent_node},{destination,absent_node},empty});return emit(ptr->left,r,gene);}
  auto position=r.events.size();r.events.push_back({ptr->kind,gene,ptr->species});
  if(ptr->kind==HistoryKind::leaf){r.latent_tree.nodes[gene].label=ptr->leaf;return gene;}
  auto a=emit(ptr->left,r),b=emit(ptr->right,r);r.latent_tree.nodes[gene].children={a,b};r.latent_tree.nodes[a].parent=gene;r.latent_tree.nodes[b].parent=gene;
  auto state=[](Ptr p){while(p->channel)p=p->left;return p->species;};r.events[position].genes={a,b};r.events[position].states={state(ptr->left),state(ptr->right)};return gene;
 }
};
}
History traceback_history(const Tree& s,const QualityResult& q,const std::map<std::string,std::string>& m,DtlParameters p,const std::string& origin,bool cond,const Tree& g,double eta,std::size_t max_cells)try {
 Engine engine(s,q,m,p,origin,cond,g,eta,max_cells);const auto& values=engine.inside(g.root);History result;result.mapping=m;for(const auto& [name,item]:q.species)result.detection[name]=item.detection;result.log_unconditional=minus_inf;
 Ptr selected;for(auto i:engine.order){double value=logp(engine.q[i])+values.cells[i].weight;if(value>result.log_unconditional){result.log_unconditional=value;result.origin=i;selected=values.cells[i].trace;}}
 if(!std::isfinite(result.log_unconditional))throw Error(ExitCode::numerical,"No positive representative history");
 result.latent_tree.root=engine.emit(selected,result);result.log_correction=cond?-std::log(engine.z):0;result.log_weight=result.log_unconditional+result.log_correction;result.cells=engine.used;result.hidden_bound=engine.bound;return result;
}catch(const std::bad_alloc&){throw Error(ExitCode::resource,"History allocation failed");}
}
