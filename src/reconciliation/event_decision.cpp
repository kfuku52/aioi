#include "event_counts.hpp"
#include "aioi/detail/support_memory.hpp"
#include "aioi/event_decision.hpp"
#include "aioi/detail/event_expression_limit.hpp"
#include "aioi/search.hpp"
#include "aioi/optimize.hpp"
#include "aioi/json.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <cmath>
#include <map>
#include <memory>
#include <numeric>
#include <random>
#include <set>
#include <span>
namespace aioi {
namespace {
using detail::SupportMemory;
using detail::support_add;
using detail::support_mul;
constexpr double neg=-std::numeric_limits<double>::infinity();
double lp(double p){return p>0?std::log(p):neg;}
using Labels=std::vector<std::string>;
Labels unite(Labels a,const Labels& b){a.insert(a.end(),b.begin(),b.end());std::sort(a.begin(),a.end());return a;}
Json labels(const Labels& a){Json::Array v;for(const auto& x:a)v.emplace_back(x);return v;}
std::string feature(const std::string& kind,Json::Array args){args.insert(args.begin(),Json(kind));return Json(args).dump();}
struct Primitive {
 const Tree& s;const QualityResult& quality;const std::map<std::string,std::string>& mapping;
 std::vector<Labels> sp;std::vector<std::vector<NodeId>> rec;
 std::vector<double> ps,pd,pt,e,rho,q;
 struct LogRates { double speciation, visible_duplication, per_recipient_transfer, extinction, detection; };
 std::vector<LogRates> log_rates;
 Primitive(const Tree& tree,const QualityResult& qual,const std::map<std::string,std::string>& m,DtlParameters p,const std::string& origin,const UndatedDtl& k):s(tree),quality(qual),mapping(m){
  const auto n=s.nodes.size();if(n>2048)throw Error(ExitCode::resource,"Event decision species ceiling exceeded");
  sp.resize(n);rec.resize(n);ps.resize(n);pd.resize(n);pt.resize(n);rho.resize(n);q.assign(n,origin=="uniform"?1.0/static_cast<double>(n):0);if(origin=="crown")q[s.root]=1;
  for(auto i:postorder(s)){if(s.nodes[i].leaf())sp[i]={s.nodes[i].label};else for(auto c:s.nodes[i].children)sp[i]=unite(sp[i],sp[c]);}
  auto anc=[&](NodeId a,NodeId b){for(;;){if(a==b)return true;if(!s.nodes[b].parent)return false;b=*s.nodes[b].parent;}};
  for(NodeId i=0;i<n;++i){for(NodeId j=0;j<n;++j)if(!anc(i,j)&&!anc(j,i))rec[i].push_back(j);
   const auto t=rec[i].empty()?0:p.transfer,den=1+p.duplication+t+p.loss;ps[i]=1/den;pd[i]=p.duplication/den;pt[i]=t/den;if(s.nodes[i].leaf())rho[i]=quality.species.at(s.nodes[i].label).detection;}
  e=k.extinction();
  log_rates.reserve(n);
  for(NodeId i=0;i<n;++i) {
   const double per_recipient=rec[i].empty()?0:pt[i]/static_cast<double>(rec[i].size());
   log_rates.push_back({lp(ps[i]),lp(2*pd[i]),lp(per_recipient),lp(e[i]),lp(rho[i])});
  }
 }
};
using DaughterSplit = std::pair<Labels, Labels>;
enum class SplitEvent { duplication, transfer, speciation };
using DrawSplits = std::map<DaughterSplit, SplitEvent>;
using LossBoundary = std::pair<Labels, NodeId>;
using DrawLosses = std::map<LossBoundary, unsigned>;

struct Resolution {
 std::size_t expression;
 double log_weight;
 HistoryBlock block{};
};
struct Expr {
 bool join=false; NodeId node=absent_node; std::size_t a=0,b=0;
 Inside value; Labels genes;
 std::vector<Resolution> resolutions;
 double log_label_weight=0;
};
struct Sampler {
 const Tree& g;const UndatedDtl& k;const Primitive& p;double eta;
 std::vector<Expr> expr;std::map<NodeId,std::size_t> fs;std::map<std::pair<std::size_t,std::size_t>,std::size_t> bs;
 std::mt19937_64& rng;std::size_t steps=0;
 DrawSplits* split_events=nullptr;
 DrawLosses* loss_events=nullptr;
 SupportMemory* memory=nullptr;
 detail::EventCounts* counts=nullptr;
 // One observed internal edge identifies the same boundary partition
 // for either inverse rotation. Reset the cache with each sampled root.
 std::map<NodeId,detail::XScope> scopes;
 SupportedEvents alongside_losses=SupportedEvents::off;
 struct Choice {unsigned kind;NodeId a,b;bool flip;};
 std::vector<Choice> choices;
 std::vector<double> weights_scratch;
 History* materialized=nullptr;std::vector<Labels> materialized_genes;
 Sampler(const Tree& tree,const UndatedDtl& kernel,const Primitive& primitive,double x,std::mt19937_64& random):g(tree),k(kernel),p(primitive),eta(x),rng(random){auto id=F(g.root);const auto a=k.log_probability(expr[id].value),b=k.evaluate(g,eta).log_unconditional;if(std::abs(a-b)>1e-8||!std::isfinite(a))throw Error(ExitCode::numerical,"Posterior expression sum differs from native likelihood");
  // All expressions for this root now exist. Reuse their storage for the
  // log weights needed by every draw; the scaled values are no longer used.
  for(auto& entry:expr){
   for(double& v:entry.value.values) v=lp(v)+entry.value.log_scale;
   std::vector<unsigned>().swap(entry.value.counts);
  }
  bs.clear();
 }
 void account(){MemoryBudget::poll();if(expr.size()>detail::event_expression_limit(p.s.nodes.size()))throw Error(ExitCode::resource,"Event decision expression ceiling exceeded");}
 std::size_t B(std::size_t a,std::size_t b){auto key=std::make_pair(a,b);if(auto it=bs.find(key);it!=bs.end())return it->second;
  account();Expr e;e.join=true;e.a=a;e.b=b;e.value=k.join(expr[a].value,expr[b].value);
  const auto& left=expr[a].value.counts;
  const auto& right=expr[b].value.counts;
  for(std::size_t j=0;j<left.size();++j)
   e.log_label_weight+=std::lgamma(left[j]+1.)+std::lgamma(right[j]+1.)-std::lgamma(left[j]+right[j]+1.);
  e.genes=unite(expr[a].genes,expr[b].genes);const auto id=expr.size();expr.push_back(std::move(e));bs[key]=id;return id;}
 std::size_t F(NodeId n){if(auto it=fs.find(n);it!=fs.end())return it->second;
  Expr v;v.node=n;if(g.nodes[n].leaf()){v.genes={g.nodes[n].label};v.value=k.leaf(g.nodes[n].label);}
  else {const auto& c=g.nodes[n].children;auto a=F(c[0]),b=F(c[1]);const auto base=B(a,b);v.genes=expr[base].genes;
   auto& terms=v.resolutions;
   terms.push_back({base,lp((!g.nodes[c[0]].leaf()||!g.nodes[c[1]].leaf())?1-eta:1)});
   if(eta>0)for(unsigned side=0;side<2;++side){const auto ab=c[side],other=c[1-side];if(g.nodes[ab].leaf())continue;const auto& ac=g.nodes[ab].children;
    for(unsigned r=0;r<2;++r){auto first=F(ac[r]),last=F(ac[1-r]),third=F(other);auto inner=B(first,third),outer=B(inner,last);terms.push_back({outer,lp(eta/(2*(1+static_cast<unsigned>(!g.nodes[ac[1-r]].leaf())))),
       {absent_node,absent_node,n,ab,{ac[0],ac[1],other},r+1}});}}
   v.value.counts=expr[base].value.counts;v.value.values.assign(p.s.nodes.size(),0);v.value.log_scale=neg;
   for(const auto& [id,logw,block]:terms)if(std::isfinite(logw))v.value.log_scale=std::max(v.value.log_scale,logw+expr[id].value.log_scale);
   if(std::isfinite(v.value.log_scale))for(const auto& [id,logw,block]:terms)if(std::isfinite(logw)){const double scale=std::exp(logw+expr[id].value.log_scale-v.value.log_scale);for(std::size_t i=0;i<v.value.values.size();++i)v.value.values[i]+=scale*expr[id].value.values[i];}
  }account();const auto id=expr.size();expr.push_back(std::move(v));fs[n]=id;return id;
 }
 double value(std::size_t e,NodeId i)const{return expr[e].value.values[i];}
 std::size_t choose(std::span<const double> logweights){double peak=*std::max_element(logweights.begin(),logweights.end());if(!std::isfinite(peak))throw Error(ExitCode::numerical,"Empty event posterior choice");
  double total=0;for(auto x:logweights)total+=std::exp(x-peak);double u=std::generate_canonical<double,53>(rng)*total;
  for(std::size_t j=0;j<logweights.size();++j){u-=std::exp(logweights[j]-peak);if(u<=0&&std::isfinite(logweights[j]))return j;}for(std::size_t j=logweights.size();j-->0;)if(std::isfinite(logweights[j]))return j;throw Error(ExitCode::numerical,"Invalid event posterior draw");}
 NodeId sample(std::size_t id,NodeId state,std::set<std::string>& events,NodeId gene=absent_node,std::size_t depth=0){
  if(loss_events && depth>=512) throw Error(ExitCode::resource,"Loss-support sampling recursion limit reached");
  if(++steps>100000)throw Error(ExitCode::resource,"Event posterior path ceiling exceeded; no draws discarded");
  auto record=[&](std::string key) {
   if(memory) memory->draw(support_add(256,support_mul(2,key.size())));
   events.insert(std::move(key));
  };
  const auto collect=loss_events ? alongside_losses : SupportedEvents::dtx;
  const Expr& current=expr[id];
  if(!current.resolutions.empty()){
   std::array<double,5> resolution_weights;
   for(std::size_t i=0;i<current.resolutions.size();++i){
    const auto& r=current.resolutions[i];
    resolution_weights[i]=r.log_weight+value(r.expression,state);
   }
   const auto pick=choose(std::span(resolution_weights).first(current.resolutions.size()));
   const auto& selected=current.resolutions[pick];
   if(pick!=0 && collect!=SupportedEvents::off) {
    const auto& block=selected.block;
    if(counts) {
     auto [it,inserted]=scopes.try_emplace(block.target_consumed);
     if(inserted) it->second=detail::x_scope(g,p.mapping,block);
     counts->add(it->second);
    }
    record(feature("X",{labels(current.genes),labels(expr[expr[selected.expression].a].genes),
                              labels(expr[fs.at(block.target_consumed)].genes),labels(expr[fs.at(block.boundary[2])].genes)}));
   }
   if(materialized)materialized->log_unconditional+=selected.log_weight;
   auto result=sample(selected.expression,state,events,gene,depth+1);
   if(materialized&&pick!=0){
    auto block=selected.block;block.source=result;
    for(auto child:materialized->latent_tree.nodes[result].children)if(materialized_genes[child]==expr[expr[selected.expression].a].genes)block.consumed=child;
    if(block.consumed==absent_node)throw Error(ExitCode::numerical,"Sampled X consumed clade missing");
    materialized->blocks.push_back(block);
   }return result;
  }
  // Copy the chosen transition before descent so both buffers can serve the next state.
  auto& weights=weights_scratch;
  weights.clear();
  choices.clear();
  auto add=[&](double logw,unsigned kind,NodeId a=0,NodeId b=0,bool flip=false){weights.push_back(logw);choices.push_back({kind,a,b,flip});};
  // Skip analytically integrated self loops. Renormalizing first-exit weights
  // gives the same visible-projection distribution, including hidden T1 cycles.
  const auto& rates=p.log_rates[state];
  for(auto j:p.rec[state])add(rates.per_recipient_transfer+rates.extinction+value(id,j),0,j);
  const auto& sc=p.s.nodes[state].children;if(!sc.empty())for(unsigned r=0;r<2;++r)add(rates.speciation+p.log_rates[sc[1-r]].extinction+value(id,sc[r]),0,sc[r]);
  if(!current.join){const auto& gene_label=g.nodes[current.node].label;if(p.s.nodes[state].leaf()&&p.s.nodes[state].label==p.mapping.at(gene_label))add(rates.speciation+rates.detection,1);}
  const double label=current.log_label_weight;
  if(current.join){
   const auto a=current.a,b=current.b;
   add(label+rates.visible_duplication+value(a,state)+value(b,state),2,state,state);
   for(auto j:p.rec[state])for(bool flip:{false,true})add(label+rates.per_recipient_transfer+value(flip?b:a,state)+value(flip?a:b,j),3,state,j,flip);
   if(!sc.empty())for(bool flip:{false,true})add(label+rates.speciation+value(a,sc[flip?1:0])+value(b,sc[flip?0:1]),4,sc[flip?1:0],sc[flip?0:1]);
  }
  const auto c=choices[choose(weights)];
  if(materialized&&gene==absent_node){gene=materialized->latent_tree.nodes.size();materialized->latent_tree.nodes.push_back(Node{});materialized_genes.push_back(current.genes);}
  if(c.kind==0){
   if(materialized || loss_events){
    const bool transfer=p.s.nodes[c.a].parent!=state;
    const auto empty=transfer?state:(sc[0]==c.a?sc[1]:sc[0]);
    if(counts) counts->add(transfer ? HistoryKind::hidden_transfer : HistoryKind::hidden_speciation);
    if(loss_events) {
     if(memory) memory->draw(support_add(256,SupportMemory::labels(current.genes)));
     ++(*loss_events)[{current.genes,empty}];
    }
    if(materialized){
    materialized->events.push_back({transfer?HistoryKind::hidden_transfer:HistoryKind::hidden_speciation,gene,state,{gene,absent_node},{c.a,absent_node},empty});
    materialized->log_unconditional+=lp(transfer?p.pt[state]/static_cast<double>(p.rec[state].size()):p.ps[state])+lp(p.e[empty]);
    }
   }return sample(id,c.a,events,gene,depth+1);
  }
  if(c.kind==1){if(materialized){materialized->latent_tree.nodes[gene].label=g.nodes[current.node].label;materialized->events.push_back({HistoryKind::leaf,gene,state});materialized->log_unconditional+=lp(p.ps[state])+lp(p.rho[state]);}return gene;}
  const auto a=current.a,b=current.b;
  if(counts && c.kind==2) counts->add(HistoryKind::duplication);
  if(counts && c.kind==3) counts->add(HistoryKind::transfer);
  if(split_events){
   auto daughters=std::minmax(expr[a].genes,expr[b].genes);
   const auto event=c.kind==2?SplitEvent::duplication:c.kind==3?SplitEvent::transfer:SplitEvent::speciation;
   if(!split_events->emplace(DaughterSplit{daughters.first,daughters.second},event).second)
    throw Error(ExitCode::numerical,"A daughter split occurred twice in a sampled binary history");
  }
  if(collect!=SupportedEvents::off && c.kind==2){auto aa=expr[a].genes,bb=expr[b].genes;if(bb<aa)std::swap(aa,bb);record(feature("D",{Json::Array{labels(aa),labels(bb)},labels(p.sp[state])}));}
  if(collect==SupportedEvents::dtx && c.kind==3)record(feature("T2",{labels(expr[c.flip?b:a].genes),labels(expr[c.flip?a:b].genes),labels(p.sp[c.a]),labels(p.sp[c.b])}));
  std::size_t position=0;if(materialized){position=materialized->events.size();materialized->events.push_back({c.kind==2?HistoryKind::duplication:c.kind==3?HistoryKind::transfer:HistoryKind::speciation,gene,state});materialized->log_unconditional+=label+lp(c.kind==2?p.pd[state]:c.kind==3?p.pt[state]/static_cast<double>(p.rec[state].size()):p.ps[state]);}
  NodeId left,right;
  if(c.kind==3&&c.flip){left=sample(b,c.a,events,absent_node,depth+1);right=sample(a,c.b,events,absent_node,depth+1);}else{left=sample(a,c.a,events,absent_node,depth+1);right=sample(b,c.b,events,absent_node,depth+1);}
  if(materialized){materialized->latent_tree.nodes[gene].children={left,right};materialized->latent_tree.nodes[left].parent=gene;materialized->latent_tree.nodes[right].parent=gene;materialized->events[position].genes={left,right};materialized->events[position].states={c.a,c.b};}
  return gene;
 }
 void draw(std::set<std::string>& events,History* history=nullptr,DrawSplits* splits=nullptr){steps=0;split_events=splits;materialized=history;materialized_genes.clear();auto id=fs.at(g.root);std::vector<double> weights;for(NodeId i=0;i<p.q.size();++i)weights.push_back(lp(p.q[i])+value(id,i));auto origin=choose(weights);
  if(history){history->origin=origin;history->mapping=p.mapping;for(const auto& [name,item]:p.quality.species)history->detection[name]=item.detection;history->log_unconditional=lp(p.q[origin]);}
  auto root=sample(id,origin,events);
  if(history){history->latent_tree.root=root;
   // Sampling includes hidden cycles. Erase cycles only in the legal
   // representative, after drawing; the observable sample is never discarded
   // or conditioned on an acyclic path. Visible D/T2/X features are unchanged.
   std::vector<HistoryEvent> normalized,chain;
   for(const auto& event:history->events){auto found=std::find_if(chain.begin(),chain.end(),[&](const auto& e){return e.species==event.species;});
    if(found!=chain.end()){for(auto it=found;it!=chain.end();++it)history->log_unconditional-=lp(it->kind==HistoryKind::hidden_transfer?p.pt[it->species]/static_cast<double>(p.rec[it->species].size()):p.ps[it->species])+lp(p.e[it->marginalized]);chain.erase(found,chain.end());}
    if(event.kind==HistoryKind::hidden_speciation||event.kind==HistoryKind::hidden_transfer)chain.push_back(event);
    else{normalized.insert(normalized.end(),chain.begin(),chain.end());chain.clear();normalized.push_back(event);}}
   history->events=std::move(normalized);history->log_correction=-std::log(k.ascertainment_probability());history->hidden_bound=k.finite_process_bound();history->cells=expr.size()*p.s.nodes.size();history->log_weight=history->log_unconditional+history->log_correction;
  }materialized=nullptr;split_events=nullptr;
 }
};
std::set<std::string> features(const Tree& s,const Tree& g,const History& h){
 std::vector<Labels> sp(s.nodes.size()),gs(g.nodes.size()),hs(h.latent_tree.nodes.size());
 auto fill=[](const Tree& t,std::vector<Labels>& v){for(auto n:postorder(t)){if(t.nodes[n].leaf())v[n]={t.nodes[n].label};else for(auto c:t.nodes[n].children)v[n]=unite(v[n],v[c]);}};fill(s,sp);fill(g,gs);fill(h.latent_tree,hs);
 std::set<std::string> out;for(const auto& e:h.events){if(e.kind==HistoryKind::duplication){auto a=hs[e.genes[0]],b=hs[e.genes[1]];if(b<a)std::swap(a,b);out.insert(feature("D",{Json::Array{labels(a),labels(b)},labels(sp[e.species])}));}
  if(e.kind==HistoryKind::transfer)out.insert(feature("T2",{labels(hs[e.genes[0]]),labels(hs[e.genes[1]]),labels(sp[e.species]),labels(sp[e.states[1]])}));}
 for(const auto& b:h.blocks){auto remaining=hs[b.source];for(const auto& x:gs[b.target_consumed])remaining.erase(std::remove(remaining.begin(),remaining.end(),x),remaining.end());out.insert(feature("X",{labels(hs[b.source]),labels(hs[b.consumed]),labels(gs[b.target_consumed]),labels(remaining)}));}return out;
}
std::string kind(const std::string& f){return parse_json(f).array().front().string();}

// The X feature stores U, the latent pair, the observed pair, and the
// observed sister. Partition genes before mapping so repeated species
// across boundaries remain visible, including for mixed-root calls.
void annotate_x(Json::Object& call, const std::map<std::string,std::string>& mapping) {
    const auto& f=call.at("feature").array();
    if(f.front().string()!="X") return;
    std::set<std::string_view> latent;
    for(const auto& gene:f[2].array()) latent.insert(gene.string());
    detail::BoundarySpecies boundaries;
    for(const auto& gene:f[3].array())
        boundaries.add(mapping.at(gene.string()),latent.contains(gene.string()) ? 0 : 1);
    for(const auto& gene:f[4].array()) boundaries.add(mapping.at(gene.string()),2);
    call["x1_scope"]=std::string(detail::x_scope_names[static_cast<unsigned>(boundaries.scope())]);
}

struct SupportVotes {
    std::map<LossBoundary,std::vector<unsigned>> losses;
    std::map<std::string,unsigned> events;
    SupportedEvents kinds;
    detail::EventCounts counts;
    SupportMemory& memory;
    Json::Array allocations;
};

void sample_calls(const Tree& gene, const UndatedDtl& backend, const Primitive& primitive,
                   double eta, std::mt19937_64& rng, std::size_t draws, SupportVotes& votes) {
    votes.memory.begin_root(gene,primitive.s.nodes.size(),eta);
    Sampler sampler(gene, backend, primitive, eta, rng);
    if(votes.memory) sampler.memory=&votes.memory;
    const auto root = sampler.fs.at(gene.root);
    std::vector<double> origins;
    for (NodeId i=0; i<primitive.q.size(); ++i)
        origins.push_back(lp(primitive.q[i]) + sampler.value(root,i));
    DrawLosses occurrences;
    std::set<std::string> observed;
    sampler.alongside_losses = votes.kinds;
    sampler.loss_events = &occurrences;
    sampler.counts = &votes.counts;
    for (std::size_t i=0; i<draws; ++i) {
        occurrences.clear();
        sampler.steps = 0;
        observed.clear();
        votes.memory.next_draw();
        sampler.sample(root,sampler.choose(origins),observed);
        // The votes survive both the draw and every change of root.
        for (const auto& feature : observed) {
            if(votes.memory && !votes.events.contains(feature))
                votes.memory.retain(support_add(256,support_mul(2,feature.size())));
            ++votes.events[feature];
        }
        for (const auto& [boundary,count] : occurrences) {
            if(votes.memory && !votes.losses.contains(boundary))
                votes.memory.retain(support_add(256,SupportMemory::labels(boundary.first)));
            auto& levels = votes.losses[boundary];
            if (levels.size() < count) {
                if(votes.memory) votes.memory.retain(support_mul(32,count-levels.size()));
                levels.resize(count);
            }
            for (unsigned j=0; j<count; ++j) ++levels[j];
        }
    }
}

// RootCandidates orders edges by node ID. Number the search result in its
// saved Newick traversal order so replaying a fitted state gives the same
// allocation and history draws, even after moves have permuted internal IDs.
Tree loss_sampling_tree(const Tree& gene, std::vector<NodeId>& original) {
    std::vector<NodeId> pending{gene.root}, index(gene.nodes.size());
    while (!pending.empty()) {
        const auto id=pending.back();
        pending.pop_back();
        index[id]=original.size();
        original.push_back(id);
        const auto& children=gene.nodes[id].children;
        pending.insert(pending.end(),children.rbegin(),children.rend());
    }
    Tree ordered;
    ordered.unrooted=gene.unrooted;
    ordered.nodes.reserve(original.size());
    for (auto id : original) {
        auto node=gene.nodes[id];
        if (node.parent) node.parent=index[*node.parent];
        for (auto& child : node.children) child=index[child];
        ordered.nodes.push_back(std::move(node));
    }
    return ordered;
}

// The verifier walks the same ordered edges and systematic thresholds
// as the sampler, without consuming any history-generator draws.
template<class Visit>
void allocate_roots(const Tree& gene,const LossRootWeights& weights,std::size_t draws,
                    std::uint32_t seed,Json::Array& rows,Visit visit) {
    std::size_t remaining=0;
    double total=0;
    for (const auto& [edge,weight] : weights) {
        if (!std::isfinite(weight) || weight<0) invalid("Invalid loss-support root weight");
        total+=weight;
        if (weight>0) ++remaining;
    }
    if (!std::isfinite(total) || std::abs(total-1)>1e-10) invalid("Loss-support root weights must sum to one");
    // Systematic resampling uses one uniform offset independent of history draws.
    std::mt19937_64 allocation_rng(std::uint64_t{2026112005} ^ seed);
    const double offset=std::generate_canonical<double,53>(allocation_rng);
    std::vector<NodeId> original;
    const Tree ordered=loss_sampling_tree(gene,original);
    RootCandidates roots(ordered);
    std::size_t allocated=0;
    double cumulative=0;
    if(weights.size()!=roots.size()) invalid("Incorrect loss-support root inventory");
    while (roots.next()) {
        MemoryBudget::poll();
        const auto& candidate=roots.tree();
        const auto& ends=candidate.nodes[candidate.root].children;
        const auto edge=ends.empty()?std::pair{gene.root,gene.root}:
            std::pair<NodeId,NodeId>(std::minmax(original[ends[0]],original[ends[1]]));
        const auto found=weights.find(edge);
        if (found==weights.end()) invalid("Missing loss-support root edge");
        rows.emplace_back(Json::Array{double(ends.empty()?0:ends[0]),double(ends.empty()?0:ends[1]),found->second,0.});
        if (found->second==0) continue;
        cumulative+=found->second;
        --remaining;
        const auto first=allocated;
        while (allocated<draws && (remaining==0 ||
               (static_cast<double>(allocated)+offset)/static_cast<double>(draws)<cumulative)) ++allocated;
        if (allocated>first) {
            std::get<Json::Array>(rows.back().value).back()=double(allocated-first);
            visit(candidate,allocated-first);
        }
    }
    if (remaining || allocated!=draws) invalid("Incomplete loss-support root allocation");
}

void sample_roots(const Tree& gene, const UndatedDtl& backend, const Primitive& primitive,
                       double eta, std::size_t draws, std::uint32_t seed, std::mt19937_64& rng,
                       const LossRootWeights& weights, SupportVotes& votes) {
    allocate_roots(gene,weights,draws,seed,votes.allocations,[&](const Tree& candidate,std::size_t count) {
        sample_calls(candidate,backend,primitive,eta,rng,count,votes);
        votes.memory.release_root();
    });
}

} // namespace

Json::Array detail::root_weight_rows(const Tree& gene,const LossRootWeights& weights,
                                    std::size_t draws,std::uint32_t seed) {
    if(const auto* budget=MemoryBudget::current()) {
        auto bytes=detail::support_mul(4096,gene.nodes.size());
        for(const auto& node:gene.nodes)
            bytes=detail::support_add(bytes,detail::support_mul(8,node.label.size()));
        budget->admit_support(detail::support_baseline(*budget),bytes);
    }
    Json::Array rows;
    allocate_roots(gene,weights,draws,seed,rows,[](const Tree&,std::size_t){});
    return rows;
}

SupportedCalls observable_support(const Tree& species, const QualityResult& quality,
    const std::map<std::string,std::string>& mapping, DtlParameters rates,
    const std::string& origin, bool ascertainment, const Tree& gene, double eta,
    std::size_t draws, std::uint32_t seed, const LossRootWeights* weights, bool mad_rooting, SupportedEvents kinds) {
    constexpr double threshold = 0.35;
    if (!draws || draws > 65536) invalid("Loss-support draws must be in [1,65536]");
    const bool complete = std::all_of(quality.species.begin(), quality.species.end(),
        [](const auto& item) { return item.second.detection == 1; });
    const bool exact_empty = rates.loss == 0 && complete;
    const bool sample_events=kinds!=SupportedEvents::off &&
        (rates.duplication>0 || eta>0 || (kinds==SupportedEvents::dtx && rates.transfer>0));
    Json::Array calls, event_calls;
    SupportMemory memory(species,gene,!exact_empty || sample_events);
    SupportVotes votes{{},{},sample_events ? kinds : SupportedEvents::off,{},memory,{}};
    if (!exact_empty || sample_events) {
        if (species.nodes.size() > 2048)
            throw Error(ExitCode::resource,"Loss support exceeds the 2048 species-node limit");
        // Keep compact, interned shapes for the independent likelihood check.
        // Disabling reuse_inside would instead serialize every mapped clade.
        // The sampler retains its own rows, so disable numeric caches only.
        std::optional<InsideCacheBudget> cache;
        if(memory) {
            cache.emplace(InsideCacheLimits{0,0});
            // The backend owns a copy, including repeated mapped labels.
            for(const auto& [tip,name]:mapping)
                memory.retain(support_add(256,support_mul(2,support_add(tip.size(),name.size()))));
        }
        UndatedDtl backend(species, quality, mapping, rates, origin, ascertainment);
        Primitive primitive(species, quality, mapping, rates, origin, backend);
        std::mt19937_64 rng(seed);
        if (weights) sample_roots(gene,backend,primitive,eta,draws,seed,rng,*weights,votes);
        else sample_calls(gene,backend,primitive,eta,rng,draws,votes);
        memory.release_root();
        memory.check();
        for (const auto& [feature,count] : votes.events) {
            const double support=static_cast<double>(count)/static_cast<double>(draws);
            if (support<threshold) continue;
            if(memory) {
                // Array capacity and strings retained by one feature. Its
                // fixed fields and nested arrays fit in the per-call base.
                const auto values=static_cast<std::size_t>(std::count(feature.begin(),feature.end(),','));
                const auto retained=support_add(4096,support_add(support_mul(512,values),
                                                                  support_mul(4,feature.size())));
                memory.report_call(retained,support_mul(4,retained));
            }
            Json::Object call{{"feature",parse_json(feature)},{"votes",double(count)},{"support",support}};
            annotate_x(call,mapping);
            event_calls.emplace_back(std::move(call));
        }
        for (const auto& [boundary,levels] : votes.losses) {
            for (std::size_t j=0; j<levels.size(); ++j) {
                const double support = static_cast<double>(levels[j])/static_cast<double>(draws);
                if (support < threshold) break;
                if(memory) {
                    const auto retained=support_add(4096,support_mul(2,support_add(
                        SupportMemory::labels(boundary.first),SupportMemory::labels(primitive.sp[boundary.second]))));
                    memory.report_call(retained,support_mul(4,retained));
                }
                calls.emplace_back(Json::Object{{"gene_clade",labels(boundary.first)},
                    {"species_clade",labels(primitive.sp[boundary.second])},{"occurrence",double(j+1)},
                    {"votes",double(levels[j])},{"support",support}});
            }
        }
    }
    const auto conditioning=detail::support_conditioning(weights!=nullptr,mad_rooting);
    Json loss=Json::Object{{"status",std::string("ok")},{"conditioning",conditioning},
        {"complete_detection",complete},{"threshold",threshold},{"seed",double(seed)},{"draws_requested",double(draws)},
        {"draws_completed",exact_empty?0.:double(draws)},{"calls",std::move(calls)},
        {"mean_empty_boundaries",double(votes.counts.empty)/double(draws)}};
    Json events=Json::Object{{"status",std::string("disabled")}};
    if (kinds!=SupportedEvents::off)
        events=Json::Object{{"status",std::string("ok")},{"conditioning",conditioning},
            {"kinds",std::string(kinds==SupportedEvents::dx ? "DX" : "DT2X")},{"threshold",threshold},
            {"seed",double(seed)},{"draws_requested",double(draws)},{"draws_completed",sample_events?double(draws):0.},
            {"calls",std::move(event_calls)}};
    // No sampled mean when the selected features are analytically empty
    // and the existing sampler did not draw histories.
    if(sample_events)
        std::get<Json::Object>(events.value)["sample_mean_counts"]=votes.counts.report(double(draws));
    const bool sampled=!exact_empty || sample_events;
    Json::Object sampling{{"seed",double(seed)},{"draws_requested",double(draws)},
        {"histories_drawn",sampled?double(draws):0.},
        {"loss_denominator",exact_empty?0.:double(draws)},
        {"event_denominator",sample_events?double(draws):0.},
        {"loss_method",std::string(exact_empty?"analytical_empty":"sampled")},
        {"event_method",std::string(kinds==SupportedEvents::off?"disabled":sample_events?"sampled":"analytical_empty")},
        {"roots",std::string(weights?"mixed":"fixed")},
        {"allocation",std::string(!sampled?"none":weights?"systematic_preorder_v1":"returned_root")},
        {"rng",std::string("mt19937_64")}};
    sampling["root_allocations"]=std::move(votes.allocations);
    memory.check();
    return {std::move(loss),std::move(events),std::move(sampling)};
}

Json observable_loss_support(const Tree& species, const QualityResult& quality,
    const std::map<std::string,std::string>& mapping, DtlParameters rates,
    const std::string& origin, bool ascertainment, const Tree& gene, double eta,
    std::size_t draws, std::uint32_t seed) {
    return observable_support(species,quality,mapping,rates,origin,ascertainment,gene,eta,draws,seed,nullptr,false,SupportedEvents::off).losses;
}

Json mixed_root_loss_support(const Tree& species, const QualityResult& quality,
    const std::map<std::string,std::string>& mapping, DtlParameters rates,
    const std::string& origin, bool ascertainment, const Tree& gene, double eta,
    std::size_t draws, std::uint32_t seed, const LossRootWeights& weights, bool mad_rooting) {
    return observable_support(species,quality,mapping,rates,origin,ascertainment,gene,eta,draws,seed,&weights,mad_rooting,SupportedEvents::off).losses;
}

std::string event_decision_json(const Tree& s,const QualityResult& quality,const std::map<std::string,std::string>& mapping,DtlParameters parameters,const std::string& origin,bool cond,const Tree& g,double eta,const std::string& model,double penalty,const EventDecisionOptions& options){
 if(options.mode!="conditional"&&options.mode!="marginal")unsupported("Event inference mode must be conditional or marginal");
 if(!options.draws||options.draws>65536||options.refit_rounds>4||!options.candidates||options.candidates>4096||!std::isfinite(options.x_beta)||options.x_beta<1||options.x_beta>4)invalid("Invalid event posterior controls");
 if(options.decoder!="viterbi"&&options.decoder!="sampled")unsupported("Unsupported event decoder");
 if(!std::isfinite(options.stability_margin)||options.stability_margin< -1||options.stability_margin>1)invalid("Invalid event stability margin");
 if(options.stability_margin>=0&&options.decoder!="sampled")unsupported("Event stability requires sampled decoder");
 if(g.leaf_labels().size()>128)throw Error(ExitCode::resource,"Event decision currently supports at most128 genes");
 auto roots=root_candidates(g);if(roots.empty())roots.push_back(g);
 auto backend=std::make_unique<UndatedDtl>(s,quality,mapping,parameters,origin,cond);std::size_t evaluations=0;
 auto score=[&](const UndatedDtl& k,double x){RootInsideReuse reuse(&k,g);std::vector<double> ll;double peak=neg;for(const auto& r:roots){auto v=k.evaluate(r,x).log_likelihood;ll.push_back(v);peak=std::max(peak,v);++evaluations;}double total=0;for(auto v:ll)total+=std::exp(v-peak);return std::isfinite(peak)?peak+std::log(total)-penalty*x:neg;};
 const auto initial_parameters=parameters;const auto initial_eta=eta;const double initial_score=score(*backend,eta);double objective=initial_score;
 if(options.mode=="marginal")for(std::size_t round=0;round<options.refit_rounds;++round){
  if(!options.hold_eta){
   auto eta_trial=[&](double x,double& value){value=score(*backend,x);return true;};double best_eta=eta,best=objective;
   for(double x:{0.,.2,.5,1.}){double v;eta_trial(x,v);if(v>best){best=v;best_eta=x;}}
   auto fitted=maximize_bounded(0,1,best_eta,best,eta_trial,2e-4,16);eta=fitted.x;objective=fitted.value;
  }
  for(unsigned axis=0;axis<3;++axis){if(axis==1&&!reconciliation_has_transfer(model))continue;auto current=parameters;double raw=axis==0?current.duplication:axis==1?current.transfer:current.loss;
   auto trial=[&](double x,double& value){auto p=current;auto& rate=axis==0?p.duplication:axis==1?p.transfer:p.loss;rate=std::expm1(x);try{auto k=backend->with_parameters(p);value=score(*k,eta);}catch(const Error& e){if(e.code()!=ExitCode::input)throw;value=neg;}return true;};
   auto fit=maximize_bounded(0,std::log(21.),std::log1p(raw),objective,trial,2e-4,10);
   if(fit.value>objective){auto& rate=axis==0?parameters.duplication:axis==1?parameters.transfer:parameters.loss;rate=std::expm1(fit.x);backend=backend->with_parameters(parameters);objective=fit.value;}
  }
 }
 if(objective<initial_score-1e-8)throw Error(ExitCode::numerical,"Marginal refit lost its incumbent");
 Primitive primitive(s,quality,mapping,parameters,origin,*backend);std::mt19937_64 rng(options.seed);
 std::vector<double> logweights;double peak=neg;for(const auto& r:roots){auto ll=backend->evaluate(r,eta).log_likelihood;logweights.push_back(ll);peak=std::max(peak,ll);}
 const auto objective_evaluations=evaluations;
 evaluations+=roots.size(); // The final root-weight pass also evaluates each likelihood.
 double z=0;for(auto ll:logweights)z+=std::exp(ll-peak);std::vector<double> weights;for(auto ll:logweights)weights.push_back(std::exp(ll-peak)/z);
 std::vector<std::unique_ptr<Sampler>> samplers(roots.size());std::map<std::string,std::size_t> hits;
 std::map<std::string,std::map<std::size_t,std::size_t>> count_hits;
 std::map<std::string,std::size_t> empty_draws;
 std::size_t retained_cells=0,sampler_checks=0;
 struct SplitCounts { std::size_t duplication=0, transfer=0, speciation=0; };
 std::map<DaughterSplit,SplitCounts> split_counts;
 auto draw=[&](std::set<std::string>& events,History* h=nullptr,DrawSplits* splits=nullptr){
  double u=std::generate_canonical<double,53>(rng);std::size_t i=0;for(;i+1<weights.size()&&(weights[i]==0||u>=weights[i]);++i)u-=weights[i];
  if(!samplers[i]){samplers[i]=std::make_unique<Sampler>(roots[i],*backend,primitive,eta,rng);++sampler_checks;++evaluations;retained_cells+=samplers[i]->expr.size()*s.nodes.size();if(retained_cells>8000000)throw Error(ExitCode::resource,"Event posterior retained-cell ceiling exceeded");}
  samplers[i]->draw(events,h,splits);if(h&&!cond){h->log_correction=0;h->log_weight=h->log_unconditional;}return i;
 };
 for(std::size_t n=0;n<options.draws;++n){
  std::set<std::string> events;
  DrawSplits splits;
  draw(events,nullptr,&splits);
  for(const auto& [split,event]:splits){
   auto& count=split_counts[split];
   switch(event){
    case SplitEvent::duplication: ++count.duplication; break;
    case SplitEvent::transfer: ++count.transfer; break;
    case SplitEvent::speciation: ++count.speciation; break;
   }
  }
  std::map<std::string,std::size_t> counts;
  for(const auto& event:events)++counts[kind(event)];
  for(const auto& event:events){++hits[event];++count_hits[event][counts[kind(event)]];}
  for(const std::string type:{"D","T2","X"})if(counts[type]==0)++empty_draws[type];
 }
 std::map<std::string,double> totals;for(const auto& [f,n]:hits)totals[kind(f)]+=static_cast<double>(n)/static_cast<double>(options.draws);
 std::vector<History> histories;std::vector<std::size_t> history_roots;std::size_t viterbi_count=0;
 for(std::size_t i=0;i<roots.size();++i){if(!std::isfinite(logweights[i]))continue;
  histories.push_back(traceback_history(s,quality,mapping,parameters,origin,cond,roots[i],eta));history_roots.push_back(i);++viterbi_count;
 }
 if(options.decoder=="sampled"){
  // Independent, domain-separated proposal stream. Increasing pool size does
  // not change the posterior supports or reuse proposals as utility draws.
  rng.seed(options.seed^UINT64_C(0xa7101e9b73c62d45));
  for(std::size_t n=0;n<options.candidates;++n){History h;std::set<std::string> events;const auto root=draw(events,&h);
   if(features(s,roots[root],h)!=events)throw Error(ExitCode::numerical,"Sampled history and posterior event features differ");
   histories.push_back(std::move(h));history_roots.push_back(root);
  }
 }
 auto stability=[&](const History& h,std::size_t root){auto ff=features(s,roots[root],h);std::array<double,2> out{};
  for(unsigned axis=0;axis<2;++axis){const std::string type=axis?"T2":"D";double nn=0,tp=0;for(const auto& f:ff)if(kind(f)==type){++nn;tp+=static_cast<double>(hits[f])/static_cast<double>(options.draws);}const auto den=nn+totals[type];out[axis]=den>0?2*tp/den:1;}return out;
 };
 std::size_t reference=0;auto reference_support=stability(histories[0],history_roots[0]);
 for(std::size_t i=1;i<viterbi_count;++i){auto v=stability(histories[i],history_roots[i]);const auto sum=v[0]+v[1],best=reference_support[0]+reference_support[1];
  if(sum>best+1e-12||(std::abs(sum-best)<=1e-12&&logweights[history_roots[i]]>logweights[history_roots[reference]])){reference=i;reference_support=v;}}
 std::size_t selected_candidate=0;double best_risk=neg,best_ll=neg;Json::Array candidates;
 for(std::size_t i=0;i<histories.size();++i){const auto root=history_roots[i];auto ff=features(s,roots[root],histories[i]);std::map<std::string,double> tp,nn;
  for(const auto& f:ff){auto type=kind(f);++nn[type];tp[type]+=static_cast<double>(hits[f])/static_cast<double>(options.draws);}
  double utility=0;
  for(const std::string type:{"D","T2","X"}){
   if(options.decoder=="viterbi"){const auto den=nn[type]+totals[type];utility+=den>0?2*tp[type]/den:1;}
   else{
    const double beta=type=="X"?options.x_beta:1,b2=beta*beta;
    double sum=nn[type]==0?static_cast<double>(empty_draws[type]):0.;
    for(const auto& f:ff)if(kind(f)==type)for(const auto& [count,n]:count_hits[f])sum+=(1+b2)*static_cast<double>(n)/(b2*static_cast<double>(count)+nn[type]);
    utility+=sum/static_cast<double>(options.draws);
   }
  }
  const auto stable=stability(histories[i],root);const bool feasible=options.stability_margin<0||(stable[0]+options.stability_margin+1e-12>=reference_support[0]&&stable[1]+options.stability_margin+1e-12>=reference_support[1]);
  candidates.emplace_back(Json::Object{{"candidate",double(i)},{"root",double(root)},{"source",std::string(i<viterbi_count?"viterbi":"posterior_sample")},{"utility",utility},{"root_weight",weights[root]},{"stability_feasible",feasible},{"D_T_stability",Json::Array{stable[0],stable[1]}}});
  if(feasible&&(utility>best_risk+1e-12||(std::abs(utility-best_risk)<=1e-12&&logweights[root]>best_ll))){best_risk=utility;best_ll=logweights[root];selected_candidate=i;}
 }
 const auto selected=history_roots[selected_candidate];const auto& chosen=histories[selected_candidate];auto replay=replay_history(s,quality,mapping,parameters,origin,cond,roots[selected],eta,chosen);
 if(std::abs(replay.log_weight-chosen.log_weight)>1e-8)throw Error(ExitCode::numerical,"Posterior decision history replay differs");
 Json::Array support,root_items;double entropy=0;auto selected_features=features(s,roots[selected],chosen);for(const auto& f:selected_features)hits.try_emplace(f,0);
 for(const auto& [f,n]:hits){const double v=static_cast<double>(n)/static_cast<double>(options.draws);Json::Object item{{"feature",parse_json(f)},{"count",double(n)},{"probability",v},{"mc_standard_error",std::sqrt(v*(1-v)/static_cast<double>(options.draws))},{"selected",selected_features.contains(f)}};
  annotate_x(item,mapping);
  if(options.decoder=="sampled"){Json::Array histogram;for(auto [count,occurrences]:count_hits[f])histogram.emplace_back(Json::Array{double(count),double(occurrences)});item["counts_by_event_total"]=std::move(histogram);}support.emplace_back(std::move(item));}
 for(std::size_t i=0;i<roots.size();++i){if(weights[i]>0)entropy-=weights[i]*std::log(weights[i]);root_items.emplace_back(Json::Object{{"root",double(i)},{"weight",weights[i]},{"gene_tree_newick",canonical_newick(roots[i],false)}});}
 Json::Array transfer_split_supports;
 for(const auto& [split,count]:split_counts){
  if(count.transfer==0)continue;
  const auto absent=options.draws-count.duplication-count.transfer-count.speciation;
  transfer_split_supports.emplace_back(Json::Object{
   {"daughters",Json::Array{labels(split.first),labels(split.second)}},
   {"transfer_draws",double(count.transfer)},{"duplication_draws",double(count.duplication)},
   {"speciation_draws",double(count.speciation)},{"absent_draws",double(absent)}
  });
 }
 Json::Object empty;for(const auto& [type,n]:empty_draws)empty[type]=double(n);
 const Json stability_metadata=options.stability_margin<0?Json():Json(Json::Object{{"margin",options.stability_margin},{"reference_candidate",double(reference)},{"reference_D_T",Json::Array{reference_support[0],reference_support[1]}},{"rule",std::string("each_D_T_posterior_dice_at_least_reference_minus_margin")}});
 return Json(Json::Object{{"kind",std::string("conditional_root_mixture_event_decision")},{"mode",options.mode},{"experimental",true},{"parameter_uncertainty_integrated",false},{"empty_event_draws",std::move(empty)},
  {"supports",std::move(support)},{"transfer_split_supports",std::move(transfer_split_supports)},{"stability_constraint",stability_metadata},{"draws",double(options.draws)},{"seed",double(options.seed)},{"root_entropy",entropy},{"roots",std::move(root_items)},{"selected_root",double(selected)},
  {"candidate_utilities",std::move(candidates)},{"decision_rule",std::string(options.decoder=="sampled"?"legal_sampled_pool_macro_expected_fbeta":"legal_rootwise_viterbi_pool_macro_posterior_dice_surrogate")},{"decoder",options.decoder},{"x_beta",options.x_beta},{"selected_candidate",double(selected_candidate)},{"candidate_posterior_samples",double(options.decoder=="sampled"?options.candidates:0)},{"candidate_seed_domain",std::string("seed_xor_0xa7101e9b73c62d45")},{"decoder_is_global_Bayes_optimal",false},
  {"initial_eta",initial_eta},{"eta",eta},{"initial_rates",Json::Array{initial_parameters.duplication,initial_parameters.transfer,initial_parameters.loss}},
  {"rates",Json::Object{{"duplication",parameters.duplication},{"transfer",parameters.transfer},{"loss",parameters.loss}}},{"penalty",penalty},{"initial_root_marginal_objective",initial_score},{"root_marginal_objective",objective},
  {"refit_rounds",double(options.mode=="marginal"?options.refit_rounds:0)},{"root_likelihood_evaluations",double(evaluations)},
  {"objective_root_likelihood_evaluations",double(objective_evaluations)},{"root_weight_likelihood_evaluations",double(roots.size())},
  {"sampler_likelihood_checks",double(sampler_checks)},{"candidate_viterbi_histories",double(viterbi_count)},
  {"gene_tree_newick",canonical_newick(roots[selected],false)},{"reconciliation_document",parse_json(history_document_json(s,roots[selected],chosen,parameters,origin,cond,eta,model))}}).dump();
}
}
