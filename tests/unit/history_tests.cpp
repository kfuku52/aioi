#include "aioi/likelihood.hpp"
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

// Small differential oracle for the original exhaustive recurrence. Keep
// literal ordered event strings instead of backpointers and enumerate every
// incomparable recipient in stable clade order, including ties.
using namespace aioi;
std::string token(HistoryKind kind,NodeId state) {
    return std::string(1,"LDSsTt"[static_cast<unsigned>(kind)])+std::to_string(state)+":";
}
std::string block(NodeId target,NodeId child,unsigned resolution) {
    return "X"+std::to_string(target)+"/"+std::to_string(child)+"/"+std::to_string(resolution)+":";
}
struct Candidate {
    double weight=-std::numeric_limits<double>::infinity();
    std::string path;
    void take(double value,const std::string& text) {
        if(value>weight) {weight=value;path=text;}
    }
};
Candidate exhaustive(const Tree& s,const QualityResult& q,const std::map<std::string,std::string>& m,
                     DtlParameters p,const Tree& g,double within,double mixed,const std::string& origin) {
    const auto sid=detail::derivation_node_ids(s,"S"),gid=detail::derivation_node_ids(g,"G");
    auto order=detail::derivation_postorder(s);
    std::sort(order.begin(),order.end(),[&](auto a,auto b){return sid[a]<sid[b];});
    auto children=[](const Node& node,const auto& ids) {
        auto pair=node.children;
        if(ids[pair[1]]<ids[pair[0]]) std::swap(pair[0],pair[1]);
        return pair;
    };
    auto ancestor=[&](NodeId a,NodeId b) {
        while(b!=a && s.nodes[b].parent) b=*s.nodes[b].parent;
        return a==b;
    };
    const auto n=order.size();
    const auto extinction=UndatedDtl(s,q,m,p,origin,true,false,false).extinction();
    std::vector<std::vector<NodeId>> recipients(n);
    std::vector<double> ps(n),pd(n),pt(n);
    for(auto i:order) {
        for(auto j:order) if(!ancestor(i,j)&&!ancestor(j,i)) recipients[i].push_back(j);
        const auto t=recipients[i].empty()?0:p.transfer,den=1+p.duplication+t+p.loss;
        ps[i]=std::log(1/den);
        pd[i]=std::log(p.duplication/den);
        if(t>0) pt[i]=std::log((t/den)/static_cast<double>(recipients[i].size()));
    }
    struct Values {std::map<std::string,unsigned> counts;std::vector<Candidate> cells;};
    auto close=[&](Values& v) {
        for(std::size_t step=1;step<n;++step) {
            const auto prev=v.cells;
            for(auto i:order) {
                auto take=[&](HistoryKind kind,double factor,NodeId j) {
                    v.cells[i].take(factor+prev[j].weight,token(kind,i)+prev[j].path);
                };
                if(!s.nodes[i].leaf()) {
                    const auto c=children(s.nodes[i],sid);
                    for(unsigned j:{0U,1U}) take(HistoryKind::hidden_speciation,
                        ps[i]+std::log(extinction[c[1-j]]),c[j]);
                }
                if(p.transfer>0) for(auto j:recipients[i])
                    take(HistoryKind::hidden_transfer,pt[i]+std::log(extinction[i]),j);
            }
        }
    };
    auto join=[&](const Values& a,const Values& b) {
        Values out=a;
        out.cells.assign(n,Candidate{});
        for(const auto& [name,k]:b.counts) out.counts[name]+=k;
        double label=0;
        for(const auto& [name,x]:a.counts) if(b.counts.contains(name)) {
            const auto y=b.counts.at(name);
            label+=std::lgamma(x+1.)+std::lgamma(y+1.)-std::lgamma(x+y+1.);
        }
        for(auto i:order) {
            auto take=[&](HistoryKind kind,double factor,NodeId x,NodeId y) {
                for(bool flip:{false,true}) {
                    const auto& l=(flip?b:a).cells[x];
                    const auto& r=(flip?a:b).cells[y];
                    out.cells[i].take(factor+label+l.weight+r.weight,token(kind,i)+l.path+r.path);
                }
            };
            take(HistoryKind::duplication,pd[i],i,i);
            if(!s.nodes[i].leaf()) {
                const auto c=children(s.nodes[i],sid);
                take(HistoryKind::speciation,ps[i],c[0],c[1]);
            }
            if(p.transfer>0) for(auto j:recipients[i]) take(HistoryKind::transfer,pt[i],i,j);
        }
        close(out);
        return out;
    };
    std::vector<Values> inside(g.nodes.size());
    for(auto id:detail::derivation_postorder(g)) {
        auto& v=inside[id];
        if(g.nodes[id].leaf()) {
            const auto& name=g.nodes[id].label;
            v.counts[m.at(name)]=1;
            v.cells.resize(n);
            for(auto i:order) if(s.nodes[i].label==m.at(name))
                v.cells[i]={ps[i]+std::log(q.species.at(m.at(name)).detection),token(HistoryKind::leaf,i)+name};
            close(v);
            continue;
        }
        const auto c=children(g.nodes[id],gid);
        v=join(inside[c[0]],inside[c[1]]);
        const double eta=v.counts.size()==1 ? within : mixed;
        if(!g.nodes[c[0]].leaf()||!g.nodes[c[1]].leaf())
            for(auto& cell:v.cells) cell.weight+=eta==1?-std::numeric_limits<double>::infinity():std::log(1-eta);
        if(eta==0) continue;
        for(unsigned side:{0U,1U}) if(!g.nodes[c[side]].leaf()) {
            const auto ab=children(g.nodes[c[side]],gid);
            for(unsigned j:{0U,1U}) {
                const auto raw=join(inside[ab[j]],inside[c[1-side]]);
                const auto outer=join(raw,inside[ab[1-j]]);
                const auto factor=std::log(eta/(g.nodes[ab[1-j]].leaf()?2:4));
                for(auto i:order) v.cells[i].take(outer.cells[i].weight+factor,
                    block(id,c[side],j+1)+outer.cells[i].path);
            }
        }
    }
    Candidate result;
    for(auto i:order) if(origin=="uniform" || i==s.root) {
        const auto& cell=inside[g.root].cells[i];
        result.take(std::log(origin=="uniform"?1./static_cast<double>(n):1.)+cell.weight,cell.path);
    }
    return result;
}

void verify_correspondence(const Tree& s,const Tree& g,const History& r,DtlParameters p,
                           const std::string& origin,double eta) {
    const auto document=parse_json(history_document_json(s,g,r,p,origin,true,eta,"DTLX"));
    const auto& table=document.at("annotations").at("branch_correspondence");
    const auto& rows=table.at("rows").array();
    const auto& events=document.at("reconciliations").array()[0].at("events").array();
    require(rows.size()==events.size()+r.blocks.size() && table.at("support").string()=="not_evaluated",
            "Missing representative branch rows");
    const auto& h=r.latent_tree;
    const auto hi=detail::derivation_node_ids(h,"H"),gi=detail::derivation_node_ids(g,"G");
    auto descendants=[](const Tree& tree,const auto& ids) {
        std::map<std::string,std::set<std::string>> leaves;
        for(auto n:postorder(tree)) {
            if(tree.nodes[n].leaf()) leaves[ids[n]].insert(tree.nodes[n].label);
            for(auto c:tree.nodes[n].children)
                leaves[ids[n]].insert(leaves[ids[c]].begin(),leaves[ids[c]].end());
        }
        return leaves;
    };
    const auto hl=descendants(h,hi),gl=descendants(g,gi);
    std::set<std::string> lost,added;
    for(std::size_t i=0;i<rows.size();++i) {
        const auto& row=rows[i];
        require(row.at("conditional_probability").null() && !row.at("empty_observation_is_loss").boolean(),
                "Representative history asserted a probability or loss");
        if(i>=events.size()) {
            require(row.at("relation").string()=="G_only_X1" && row.at("H").null() && row.at("S").null() &&
                row.at("event_id").null() && row.at("G_position").string()=="edge","Invented event on G-only clade");
            added.insert(row.at("x1_block").string());
            continue;
        }
        const auto& event=events[i];
        require(row.at("event_id").string()==event.at("id").string() &&
                row.at("S").string()==event.at("upper_node").string() &&
                row.at("H").string()==event.at("lower_node").string(),"Broken branch/event join");
        if(row.at("G").null()) {
            require(row.at("relation").string()=="H_only_X1" && row.at("H_position").string()=="edge",
                    "Unmatched H mistaken for G");
            lost.insert(row.at("x1_block").string());
        } else {
            require(row.at("relation").string()=="exact_descendants" &&
                    hl.at(row.at("H").string())==gl.at(row.at("G").string()),"Inexact clade identity");
        }
        if(!i) {
            require(row.at("G_parent").null() && row.at("H_parent").null() &&
                row.at("G_position").string()=="root" && row.at("H_position").string()=="root","Root treated as an edge");
            continue;
        }
        const auto& e=r.events[i-1];
        const bool transfer=e.kind==HistoryKind::transfer || e.kind==HistoryKind::hidden_transfer;
        if(transfer) {
            const bool t1=e.kind==HistoryKind::hidden_transfer;
            require(row.at("event_type").string()==(t1?"T1":"T2") &&
                row.at("donor_S").string()==event.at("donor_node").string() &&
                row.at("recipient_S").string()==event.at("recipient_node").string() &&
                row.at("recipient_H").string()==event.at("recipient_lower_node").string() &&
                (t1?row.at("donor_H").null():row.at("donor_H").string()==hi[e.genes[0]]),
                "Reversed donor, recipient or observed lineage");
        }
        require(row.at("empty_S").dump()==event.at("annotations").at("marginalized_species").dump(),
                "Unobserved boundary not retained");
    }
    require(lost==added && lost.size()==r.blocks.size(),"X1 changes not paired");
}

void differential() {
    const auto s=parse_newick("(((A,B),C),(D,(E,F)));",true);
    const auto g=parse_newick("(((a,b),(c,d)),((e,f),(g,h)));",false);
    QualityResult q;
    unsigned t=0,x=0,hidden=0;
    for(const auto& placement:{"AFBEADCC","FFBBCCAA","ACDEBFAB","BCFAAAAF","AAAABAAA"}) {
        std::map<std::string,std::string> m;
        for(unsigned j=0;j<8;++j) m[std::string(1,static_cast<char>('a'+j))]=std::string(1,placement[j]);
        for(auto name:s.leaf_labels()) q.species[name].detection=1.;
        for(double transfer:{0.,.09}) for(auto origin:{"uniform","crown"})
        for(auto [within,mixed]:{std::pair{0.,0.},{.3,.3},{.84,.84},{1.,1.},{0.,1.},{1.,0.},{.3,.84},{.84,.3}}) {
            const DtlParameters rates{.08,transfer,.04};
            const auto expected=exhaustive(s,q,m,rates,g,within,mixed,origin);
            const auto r=within==mixed ? traceback_history(s,q,m,rates,origin,true,g,mixed) :
                detail::traceback_history_scopes(s,q,m,rates,origin,true,g,within,mixed);
            std::map<NodeId,std::string> starts;
            for(const auto& b:r.blocks) starts.emplace(b.source,block(b.target,b.target_consumed,b.resolution));
            std::string path;
            for(const auto& e:r.events) {
                if(starts.contains(e.gene)) {path+=starts.at(e.gene);starts.erase(e.gene);}
                path+=token(e.kind,e.species);
                if(e.kind==HistoryKind::leaf) path+=r.latent_tree.nodes[e.gene].label;
                if(mixed>0 && transfer>0) {
                    t+=e.kind==HistoryKind::transfer;
                    hidden+=e.kind==HistoryKind::hidden_transfer;
                }
            }
            if(transfer>0 && mixed>0) x+=static_cast<unsigned>(r.blocks.size());
            if(within==mixed) verify_correspondence(s,g,r,rates,origin,mixed);
            require(path==expected.path && expected.weight==r.log_unconditional,"Ordered exhaustive winner mismatch");
            require(detail::traceback_history_scopes(s,q,m,rates,origin,true,g,within,mixed,r.cells).log_weight==r.log_weight,
                    "Exact logical cell limit did not admit history");
            const auto replay=within==mixed ? replay_history(s,q,m,rates,origin,true,g,mixed,r) :
                detail::replay_history_scopes(s,q,m,rates,origin,true,g,within,mixed,r);
            require(std::abs(replay.log_weight-r.log_weight)<1e-10,"Differential replay mismatch");
            if(!r.blocks.empty()) {
                auto bad=r;
                bad.blocks[0].boundary[2]=bad.blocks[0].target_consumed;
                try {
                    detail::replay_history_scopes(s,q,m,rates,origin,true,g,within,mixed,bad);
                    throw std::runtime_error("Replay accepted wrong X1 boundary");
                } catch(const Error& e) {require(e.code()==ExitCode::numerical,"Wrong X1 error");}
            }
        }
    }
    require(t && x && hidden,"Differential fixtures missed T, hidden T or X");
}

std::string balanced(char name,unsigned start,unsigned end) {
    if(start+1==end) return name+std::to_string(start);
    const auto mid=(start+end)/2;
    return "("+balanced(name,start,mid)+","+balanced(name,mid,end)+")";
}

void large_history() {
    constexpr unsigned species=512,genes=1400;
    constexpr std::size_t cells=(species*2-1)*(genes*2-1+4*(genes-2));
    static_assert(cells>8000000);
    const auto s=parse_newick(balanced('S',0,species)+";",true);
    const auto g=parse_newick(balanced('g',0,genes)+";",false);
    QualityResult q;
    std::map<std::string,std::string> m;
    for(const auto& name:s.leaf_labels()) q.species[name].detection=.7;
    for(unsigned j=0;j<genes;++j) m["g"+std::to_string(j)]="S"+std::to_string((j*7)%species);
    for(double t:{0.,.04}) {
        const DtlParameters p{.08,t,.15};
        for(auto limit:{std::size_t{8000000},cells-1}) {
            try {
                traceback_history(s,q,m,p,"uniform",true,g,.67,limit);
                throw std::runtime_error("Ignored explicit X1 work ceiling");
            } catch(const Error& e) {require(e.code()==ExitCode::resource,"Wrong X1 work limit error");}
        }
        const auto h=traceback_history(s,q,m,p,"uniform",true,g,.67);
        require(h.cells==cells && h.hidden_bound<1-1e-12 && !h.blocks.empty(),"Large history accounting");
        const auto v=replay_history(s,q,m,p,"uniform",true,g,.67,h);
        require(std::abs(h.log_weight-v.log_weight)<1e-10*std::abs(h.log_weight),"Large history replay");
        const auto doc=parse_json(history_document_json(s,g,h,p,"uniform",true,.67,"DTLX"));
        require(doc.at("reconciliations").array()[0].at("events").array().size()==1+h.events.size(),
                "Missing large document events");
        require(doc.at("transformations").array()[0].at("blocks").array().size()==h.blocks.size(),
                "Missing large document X1 blocks");
    }
    auto large_species=parse_newick(balanced('S',0,1500)+";",true);
    try {
        traceback_history(large_species,q,m,{.08,0,.15},"uniform",true,g,.67,
                          std::numeric_limits<std::size_t>::max());
        throw std::runtime_error("Bypassed species workspace safeguard");
    } catch(const Error& e) {require(e.code()==ExitCode::resource,"Wrong workspace limit error");}
}

void large_json() {
    require(detail::json_delimiters(R"({"a":[",[{\"","\\",0]})")==4,
            "Miscounted escaped JSON string delimiters");
    // Exercise the large-container path without constructing millions of
    // nodes. Delimiters and escaped quotes inside strings are not separators.
    const std::string pad(16*1024*1024,' ');
    std::string text=R"({"a":[{"name":"x\",{}]"},)"+pad+"1,"+pad+"2]}";
    const auto run=detail::parse_history_json(text);
    require(run.at("a").array().size()==3 && run.at("a").array()[0].at("name").string()=="x\",{}]",
            "Large JSON lost a member");
    text.pop_back();
    text+=R"(,"a":3})";
    try {
        detail::parse_history_json(text);
        throw std::runtime_error("Accepted duplicate key in large saved run");
    } catch(const Error& e) {require(e.code()==ExitCode::input,"Wrong large JSON error");}
    // Keep the real container ceiling ahead of parsing or allocating rows.
    text="[\"\\\"\"";
    for(unsigned i=0;i<16000000;++i) text+=",0";
    text+=pad+"]";
    try {
        detail::parse_history_json(text);
        throw std::runtime_error("Large JSON bypassed the value ceiling");
    } catch(const Error& e) {require(e.code()==ExitCode::resource,"Wrong large array error");}
}
}
int main(int argc,char**)try{
 if(argc>1){std::cout<<std::setprecision(17);unsigned config=0;for(auto st:{"A;","(A,B);","(A,B);"}){auto s=aioi::parse_newick(st,true);aioi::DtlParameters p=config==0?aioi::DtlParameters{16.0/105,0,13.0/35}:config==1?aioi::DtlParameters{1.0/9,0,0}:aioi::DtlParameters{0,.25,0};aioi::QualityResult q;for(auto name:s.leaf_labels())q.species[name].detection=config==2?7.0/16:1;std::map<std::string,std::string> m;for(unsigned i=0;i<5;++i)m["g"+std::to_string(i)]=config==0?"A":(i==0||i==1||i==4?"A":"B");aioi::UndatedDtl backend(s,q,m,p);
 for(unsigned n=1;n<=5;++n)for(auto text:trees((1U<<n)-1))for(double eta:{0.0,.25,2.0/3,1.0}){auto g=aioi::parse_newick(text+";",false);if(!std::isfinite(backend.evaluate(g,eta).log_likelihood)){try{aioi::traceback_history(s,q,m,p,"uniform",true,g,eta);throw std::runtime_error("fabricated impossible history");}catch(const aioi::Error& e){require(e.code()==aioi::ExitCode::numerical,"wrong impossible exit");}std::cout<<"{\"config\":"<<config<<",\"tree\":\""<<text<<"\",\"eta\":"<<eta<<",\"maximum\":null,\"sum\":null,\"document\":null}\n";continue;}auto r=aioi::traceback_history(s,q,m,p,"uniform",true,g,eta);std::cout<<"{\"config\":"<<config<<",\"tree\":\""<<text<<"\",\"eta\":"<<eta<<",\"maximum\":"<<r.log_weight<<",\"sum\":"<<backend.evaluate(g,eta).log_likelihood<<",\"document\":"<<aioi::history_document_json(s,g,r,p,"uniform",true,eta,"DTLX")<<"}\n";}++config;}return 0;
 }
 differential();
 large_history();
 large_json();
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
 auto reject_document=[&](const aioi::Tree& species,const aioi::Tree& observed,const aioi::History& history,const char* reason) {
  try {aioi::history_document_json(species,observed,history,p,"uniform",true,.67,"DTLX");}
  catch(const aioi::Error& e){require(e.code()==aioi::ExitCode::input,"wrong document reference error");return;}
  throw std::runtime_error(reason);
 };
 for(auto id:{s.root,static_cast<aioi::NodeId>(s.nodes.size())}) {
  auto altered=r;
  auto leaf=std::find_if(altered.events.begin(),altered.events.end(),[](const auto& e){return e.kind==aioi::HistoryKind::leaf;});
  require(leaf!=altered.events.end(),"Missing leaf fixture");
  leaf->marginalized=id;
  reject_document(s,g,altered,"Leaf accepted a marginalized branch");
  leaf->marginalized=aioi::absent_node;
  leaf->states[0]=id;
  reject_document(s,g,altered,"Leaf accepted a species child");
  leaf->states[0]=aioi::absent_node;
  leaf->genes[1]=g.root;
  reject_document(s,g,altered,"Leaf accepted a gene child");
 }
 {
  auto species=s,observed=g;
  auto altered=r;
  species.root=aioi::absent_node;
  reject_document(species,g,r,"Invalid species root");
  observed.nodes[observed.root].children[0]=aioi::absent_node;
  reject_document(s,observed,r,"Invalid observed child");
  auto& h=altered.latent_tree;
  h.nodes[h.nodes[h.root].children[0]].parent=h.nodes.size();
  reject_document(s,g,altered,"Invalid latent parent");
 }
 for(unsigned mutation=0;mutation<4;++mutation){auto malformed=r;if(mutation==0)malformed.origin=aioi::absent_node;else if(mutation==1)malformed.events[0].gene=aioi::absent_node;else if(mutation==2){aioi::HistoryBlock b;b.source=aioi::absent_node;malformed.blocks.push_back(b);}else malformed.events[0].kind=static_cast<aioi::HistoryKind>(999);
 try{aioi::history_document_json(s,g,malformed,p,"uniform",true,.67,"DTLX");throw std::runtime_error("serialized malformed history");}catch(const aioi::Error& e){require(e.code()==aioi::ExitCode::input,"wrong malformed document exit");}}
 auto missing_quality=q;missing_quality.species.erase("A");try{aioi::replay_history(s,missing_quality,m,p,"uniform",true,g,.67,r);throw std::runtime_error("accepted missing replay quality");}catch(const aioi::Error&){}
 try{aioi::traceback_history(s,q,m,p,"uniform",true,g,.67,1);throw std::runtime_error("ignored ceiling");}catch(const aioi::Error& e){require(e.code()==aioi::ExitCode::resource,"wrong ceiling exit");}
 std::cout<<"{\"cases\":"<<cases<<",\"selected_X1_blocks\":"<<blocks<<",\"transfers\":"<<transfers<<",\"max_replay_error\":"<<max_error<<"}\n";
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
