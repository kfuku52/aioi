#include "aioi/history.hpp"
#include "aioi/reconciliation.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <cmath>
#include <set>
namespace aioi {
namespace {
void check(bool value,const char* message){if(!value)throw Error(ExitCode::numerical,message);}
long double logarithm(long double x){check(x>0&&std::isfinite(x),"Replay zero/nonfinite factor");return std::log(x);}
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
// Each transformed H clade must identify exactly one G node. Match leaves
// by name, then require the exact sibling pair at each unchanged join and
// both exact sibling pairs at each rotation. This proves reconstruction
// without hashes, materialized descendant sets or a search of H per block.
long double check_channel(const Tree& g,const History& r,const std::vector<NodeId>& ho,
                          double within,double mixed,const std::map<std::string,std::string>& mapping,
                          std::vector<long double>& labels) {
    const auto& h=r.latent_tree;
    const auto n=h.nodes.size();
    check(n==g.nodes.size(),"Replay H/G size mismatch");
    std::map<std::string,NodeId> leaves;
    for(NodeId i=0;i<n;++i) if(g.nodes[i].leaf()) leaves.emplace(g.nodes[i].label,i);
    std::vector<const HistoryBlock*> blocks(n);
    std::vector<bool> raw(n);
    for(const auto& b:r.blocks) {
        check(b.source<n && b.consumed<n && b.target<n && b.target_consumed<n,"Replay unknown X1 node");
        check(b.source!=b.consumed && !blocks[b.source] && !blocks[b.consumed] &&
              !raw[b.source] && !raw[b.consumed],"Replay overlapping X1 blocks");
        check(h.nodes[b.consumed].parent==b.source && !h.nodes[b.consumed].leaf(),
              "Replay nonadjacent consumed H node");
        check(g.nodes[b.target_consumed].parent==b.target && !g.nodes[b.target_consumed].leaf(),
              "Replay nonadjacent consumed G node");
        check(b.resolution==1 || b.resolution==2,"Replay unknown X1 resolution");
        blocks[b.source]=&b;
        raw[b.consumed]=true;
    }
    auto pair=[](NodeId a,NodeId b,NodeId x,NodeId y) {
        return (a==x && b==y) || (a==y && b==x);
    };
    std::vector<NodeId> target(n,absent_node);
    std::vector<Counts> counts(n);
    long double channel=0;
    for(auto id:ho) {
        const auto& node=h.nodes[id];
        check(!node.length,"H inherited substitution lengths");
        if(node.leaf()) {
            auto found=leaves.find(node.label);
            check(found!=leaves.end(),"Replay H/G leaf identity mismatch");
            target[id]=found->second;
            counts[id][mapping.at(node.label)]=1;
            continue;
        }
        auto a=node.children[0],b=node.children[1];
        labels[id]=label(counts[a],counts[b]);
        if(counts[a].size()<counts[b].size()) std::swap(a,b);
        counts[id]=std::move(counts[a]);
        for(const auto& [name,k]:counts[b]) counts[id][name]+=k;
        counts[b].clear();
        if(raw[id]) continue;
        // Recover the parent scope on H after merging both subtrees, even
        // when one child was consumed. Unchanged channels use it too.
        const double eta=counts[id].size()==1 ? within : mixed;
        const unsigned eligible=static_cast<unsigned>(!h.nodes[a].leaf())+!h.nodes[b].leaf();
        if(!blocks[id]) {
            if(eligible) channel+=logarithm(1-eta);
            check(target[a]<n && target[b]<n && target[a]!=target[b],"Replay missing G child");
            const auto parent=g.nodes[target[a]].parent;
            check(parent && g.nodes[target[b]].parent==parent,"Replay X1 does not reconstruct G");
            target[id]=*parent;
            continue;
        }
        const auto& x=*blocks[id];
        const auto& ab=g.nodes[x.target_consumed].children;
        const auto& tc=g.nodes[x.target].children;
        const auto [left,right,other]=x.boundary;
        check(pair(ab[0],ab[1],left,right),"Replay X1 A/B boundary mismatch");
        check(pair(tc[0],tc[1],x.target_consumed,other),"Replay X1 C boundary mismatch");
        const auto& c=h.nodes[x.consumed].children;
        check(pair(target[c[0]],target[c[1]],x.boundary[x.resolution-1],other),
              "Replay wrong X1 latent resolution");
        check(target[a==x.consumed?b:a]==x.boundary[2-x.resolution],"Replay wrong X1 remaining clade");
        channel+=logarithm(eta/(2*static_cast<long double>(eligible)));
        target[id]=x.target;
    }
    check(target[h.root]==g.root,"Replay X1 does not reconstruct G");
    return channel;
}
}
DlReplayScore replay_history(const Tree& s,const QualityResult& quality,const std::map<std::string,std::string>& mapping,DtlParameters p,const std::string& origin,bool cond,const Tree& g,double eta,const History& r) {
 return detail::replay_history_scopes(s,quality,mapping,p,origin,cond,g,eta,eta,r);
}
DlReplayScore detail::replay_history_scopes(const Tree& s,const QualityResult& quality,const std::map<std::string,std::string>& mapping,
 DtlParameters p,const std::string& origin,bool cond,const Tree& g,double within,double mixed,const History& r) try {
 const auto so=detail::derivation_postorder(s),ho=detail::derivation_postorder(r.latent_tree);detail::derivation_postorder(g);const auto n=s.nodes.size();
 if(n>8000000/n)throw Error(ExitCode::resource,"Replay certificate exceeds cell ceiling");
 for(auto name:s.leaf_labels())check(quality.species.contains(name),"Replay missing species detection");for(auto name:r.latent_tree.leaf_labels())check(mapping.contains(name)&&quality.species.contains(mapping.at(name)),"Replay invalid leaf mapping");
 check(r.origin<n,"Replay unknown origin");for(auto x:{p.duplication,p.transfer,p.loss})check(x>=0&&std::isfinite(x),"Replay invalid propensity");check(within>=0&&within<=1&&mixed>=0&&mixed<=1,"Replay invalid eta");
 // Build ancestry independently in postorder, where descendants of i
 // occupy one interval ending at i. With T=0 no recipient list is needed.
 std::vector<NodeId> first(n),end(n);
 for(NodeId k=0;k<n;++k) {
  const auto id=so[k];
  end[id]=first[id]=k;
  for(auto c:s.nodes[id].children) first[id]=std::min(first[id],first[c]);
 }
 auto ancestor=[&](NodeId a,NodeId b){return first[a]<=end[b] && end[b]<=end[a];};
 std::vector<std::vector<NodeId>> recipients(n);std::vector<long double> ps(n),pd(n),pt(n),pl(n),rho(n),q(n),empty(n),next(n),witness(n,1);
 for(std::size_t i=0;i<n;++i){if(p.transfer>0)for(std::size_t j=0;j<n;++j)if(!ancestor(i,j)&&!ancestor(j,i))recipients[i].push_back(j);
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
  // In species postorder the mean offspring matrix is triangular:
  // only duplications stay on the diagonal. Check its spectral radius
  // directly. Solving (I-M)h=1 can round Mh/h to one on deep trees.
  for(auto i:so)
   check(2*pd[i]<1-1e-12L,"Replay critical DL process");
  for(auto i:so){const auto& children=s.nodes[i].children;long double observed=children.empty()?rho[i]:(1-empty[children[0]])+empty[children[0]]*(1-empty[children[1]]);
   long double constant=pl[i]+ps[i]*(1-observed);long double gap=ps[i]+pl[i]-pd[i];long double discriminant=gap*gap+4*pd[i]*ps[i]*observed;
   empty[i]=2*constant/(1+std::sqrt(discriminant));check(empty[i]>=0&&empty[i]<=1+1e-15L,"Replay invalid DL extinction");empty[i]=std::min(1.0L,empty[i]);
  }
 }else{
 long double contraction=1;bool certified=false;
 for(unsigned iteration=0;iteration<1000;++iteration){long double bound=0;for(auto i:so){long double mh=(2*pd[i]+pt[i])*witness[i];for(auto j:recipients[i])mh+=pt[i]*witness[j]/static_cast<long double>(recipients[i].size());if(!s.nodes[i].leaf())for(auto c:s.nodes[i].children)mh+=ps[i]*witness[c];next[i]=1+mh;bound=std::max(bound,mh/witness[i]);}if(bound<1-1e-12L){contraction=bound;certified=true;break;}witness.swap(next);}
 if(!certified){witness=mean_witness(s,ps,pd,pt,recipients);contraction=0;for(auto i:so){long double mh=(2*pd[i]+pt[i])*witness[i];for(auto j:recipients[i])mh+=pt[i]*witness[j]/static_cast<long double>(recipients[i].size());for(auto j:s.nodes[i].children)mh+=ps[i]*witness[j];contraction=std::max(contraction,mh/witness[i]);}certified=contraction<1-1e-12L;}
 check(certified,"Independent replay finite-process witness failed");bool converged=false;
 for(unsigned iteration=0;iteration<1000000;++iteration){long double residual=0;for(auto i:so){long double mean=0;for(auto j:recipients[i])mean+=empty[j];if(!recipients[i].empty())mean/=static_cast<long double>(recipients[i].size());long double terminal=s.nodes[i].leaf()?1-rho[i]:empty[s.nodes[i].children[0]]*empty[s.nodes[i].children[1]];next[i]=pl[i]+pd[i]*empty[i]*empty[i]+pt[i]*empty[i]*mean+ps[i]*terminal;residual=std::max(residual,std::abs(next[i]-empty[i])/witness[i]);}empty.swap(next);if(residual/(1-contraction)*(*std::max_element(witness.begin(),witness.end()))<2e-15L){converged=true;break;}}
 check(converged,"Independent replay extinction did not reach certified tolerance");
 }
 std::vector<long double> labels(ho.size());
 const auto channel=check_channel(g,r,ho,within,mixed,mapping,labels);
 long double weight=logarithm(q[r.origin])+channel;std::size_t index=0,terminals=0;std::vector<std::pair<NodeId,NodeId>> pending{{r.latent_tree.root,r.origin}};
 while(!pending.empty()){auto [gene,state]=pending.back();pending.pop_back();std::set<NodeId> visited;
  while(true){check(state<n&&visited.insert(state).second,"Replay repeated hidden state/cycle");check(index<r.events.size(),"Replay missing event");const auto& ev=r.events[index++];check(ev.gene==gene&&ev.species==state,"Replay event order mismatch");const auto& sn=s.nodes[state];const auto& hn=r.latent_tree.nodes[gene];
   if(ev.kind==HistoryKind::hidden_speciation||ev.kind==HistoryKind::hidden_transfer){check(ev.genes==std::array<NodeId,2>{gene,absent_node}&&ev.states[1]==absent_node,"Replay invalid hidden arity");auto dest=ev.states[0];check(dest<n,"Replay invalid hidden destination");
    if(ev.kind==HistoryKind::hidden_speciation){check(!sn.leaf()&&(sn.children[0]==dest||sn.children[1]==dest),"Replay invalid hidden S");auto sibling=sn.children[0]==dest?sn.children[1]:sn.children[0];check(ev.marginalized==sibling,"Replay hidden S side mismatch");weight+=logarithm(ps[state])+logarithm(empty[sibling]);}
    else{check(std::find(recipients[state].begin(),recipients[state].end(),dest)!=recipients[state].end()&&ev.marginalized==state,"Replay hidden T donor/recipient mismatch");weight+=logarithm(pt[state]/static_cast<long double>(recipients[state].size()))+logarithm(empty[state]);}state=dest;continue;
   }
   ++terminals;check(ev.marginalized==absent_node,"Replay binary/leaf empty side");
   if(ev.kind==HistoryKind::leaf){check(hn.leaf()&&sn.leaf()&&mapping.at(hn.label)==sn.label,"Replay leaf placement mismatch");check(ev.genes==std::array<NodeId,2>{absent_node,absent_node}&&ev.states==std::array<NodeId,2>{absent_node,absent_node},"Replay leaf children");weight+=logarithm(ps[state])+logarithm(rho[state]);}
   else{auto a=ev.genes[0],b=ev.genes[1];check(!hn.leaf()&&((hn.children[0]==a&&hn.children[1]==b)||(hn.children[0]==b&&hn.children[1]==a)),"Replay binary child mismatch");auto sa=ev.states[0],sb=ev.states[1];
    if(ev.kind==HistoryKind::duplication){check(sa==state&&sb==state,"Replay duplication states");weight+=logarithm(pd[state]);}
    else if(ev.kind==HistoryKind::speciation){check(!sn.leaf()&&((sn.children[0]==sa&&sn.children[1]==sb)||(sn.children[0]==sb&&sn.children[1]==sa)),"Replay speciation states");weight+=logarithm(ps[state]);}
    else{check(ev.kind==HistoryKind::transfer&&sa==state&&std::find(recipients[state].begin(),recipients[state].end(),sb)!=recipients[state].end(),"Replay transfer donor/recipient mismatch");weight+=logarithm(pt[state]/static_cast<long double>(recipients[state].size()));}
    weight+=labels[gene];pending.emplace_back(b,sb);pending.emplace_back(a,sa);
   }break;
  }
 }
 check(index==r.events.size()&&terminals==r.latent_tree.nodes.size(),"Replay extra events");long double z=0;for(std::size_t i=0;i<n;++i)z+=q[i]*(1-empty[i]);if(p.duplication==0&&no_transfers&&p.loss==0){std::vector<long double> observed(n);for(auto i:so){const auto& c=s.nodes[i].children;observed[i]=c.empty()?rho[i]:observed[c[0]]+observed[c[1]]*(1-observed[c[0]]);}z=0;for(std::size_t i=0;i<n;++i)z+=q[i]*observed[i];}auto correction=cond?-logarithm(z):0;return {static_cast<double>(weight),static_cast<double>(correction),static_cast<double>(weight+correction)};
 } catch(const std::bad_alloc&) {
 throw Error(ExitCode::resource,"History replay allocation failed");
} catch(const std::length_error&) {
 throw Error(ExitCode::resource,"History replay storage size overflow");
}
}
