#include "clade_seq.hpp"
#include "aioi/search.hpp"
#include "aioi/detail/spr_likelihood.hpp"
#include <charconv>
#include <chrono>
#include <iomanip>
#include <iostream>
#include <numeric>
#include <random>
#include <stdexcept>
#include <sys/resource.h>

namespace {
using namespace aioi;
using Clock=std::chrono::steady_clock;
using std::size_t;
using detail::CladeSeqBound;
constexpr unsigned workers=3;

void check(bool ok,const char* why) {
    if(!ok) throw std::runtime_error(why);
}
double seconds(Clock::time_point start) {
    return std::chrono::duration<double>(Clock::now()-start).count();
}
double peak_mib() {
    rusage r{};
    check(getrusage(RUSAGE_SELF,&r)==0,"getrusage");
#ifdef __APPLE__
    return static_cast<double>(r.ru_maxrss)/1048576.;
#else
    return static_cast<double>(r.ru_maxrss)/1024.;
#endif
}
size_t number(std::string_view s) {
    size_t v=0;
    auto [end,error]=std::from_chars(s.data(),s.data()+s.size(),v);
    check(error==std::errc{} && end==s.data()+s.size(),"invalid index");
    return v;
}
struct Input {
    Tree tree;
    Patterns patterns;
    Substitution model;
};
Substitution fixed(Datatype dt) {
    return make_substitution(parse_model(dt==Datatype::dna?"GTR+R4":"LG+R4",dt),dt);
}

struct Group {
    size_t begin,end;
    NodeId cut,root;
    double upper=INFINITY;
};

// Independently identify complete postorder intervals. Walking backwards
// takes the largest available interval before considering its descendants.
struct Partition {
    const Tree& tree;
    std::vector<NodeId> order;
    std::vector<size_t> rank,size;
    explicit Partition(const Tree& t):tree(t),order(postorder(t)),rank(order.size()),size(order.size(),1) {
        for(size_t i=0;i<order.size();++i) {
            rank[order[i]]=i;
            for(auto v:tree.nodes[order[i]].children) size[order[i]]+=size[v];
        }
    }
    bool eligible(NodeId u,NodeId v) const {
        const auto p=*tree.nodes[u].parent;
        const auto& children=tree.nodes[p].children;
        const auto sibling=children[children.front()==u?1:0];
        const auto parent=tree.nodes[v].parent;
        return v!=tree.root && v!=sibling && parent!=sibling && parent!=tree.nodes[p].parent &&
            (rank[v]+size[u]<=rank[u] || rank[u]+size[v]<=rank[v]);
    }
    std::vector<Group> groups(std::span<const SprMove> moves) const {
        std::vector<Group> out;
        for(size_t end=moves.size();end;) {
            const auto [cut,v]=moves[end-1];
            const auto n=size[v];
            if(n>=3 && n<=64 && end>=n && eligible(cut,v) &&
               moves[end-n].pruned==cut && rank[moves[end-n].target]+n-1==rank[v]) {
                for(size_t j=1;j<=n;++j)
                    check(moves[end-j].pruned==cut && moves[end-j].target==order[rank[v]+1-j],
                          "incomplete clade interval");
                out.push_back({end-n,end,cut,v});
                end-=n;
            } else --end;
        }
        std::reverse(out.begin(),out.end());
        return out;
    }
};

struct Stats {
    size_t compared=0,finite=0,violations=0,groups=0,tighter=0,singletons=0;
    double min_slack=INFINITY,max_slack=0.,slack=0.,gain=0.,best_slack=0.;
    void compare(size_t index,SprMove move,double exact,double upper) {
        if(exact<=upper) return;
        if(++violations<=8)
            std::cerr<<std::setprecision(17)<<"violation position="<<index<<" cut="<<move.pruned
                     <<" target="<<move.target<<" exact="<<exact<<" upper="<<upper<<'\n';
    }
    void add(const Stats& s) {
        compared+=s.compared;
        finite+=s.finite;
        violations+=s.violations;
    }
};

// Keep complete cut runs together across panels. No exact panel or endpoint
// vector grows with the size of an unrestricted scan.
Stats audit(const Input& in,size_t offset,size_t count,bool self=false) {
    const auto& [t,p,m]=in;
    SprCandidates stream(t);
    const auto total=stream.unrestricted_size();
    check(total && offset<*total && count>0 && count<=*total-offset,"window outside candidate stream");
    check(stream.skip_deferred(offset)==offset,"short skip");
    const Partition partition(t);
    auto start=Clock::now();
    CladeSeqBound bound(t,p,m,workers);
    const double setup=seconds(start);
    start=Clock::now();
    detail::SprSequenceLikelihood scorer(t,p,m,0,workers);
    const double exact_setup=seconds(start);
    double query=0.,exact_time=0.;
    Stats stats;
    size_t cuts=0,panels=0;
    std::vector<SprMove> moves;
    // Keep every nonfinal panel over the production sparse-cache
    // threshold even after withholding the last (possibly partial) cut.
    const size_t limit=65537+t.nodes.size();
    moves.reserve(limit);
    for(size_t done=0;done<count;) {
        const auto take=std::min(limit-moves.size(),count-done-moves.size());
        check(stream.append_deferred(take,{},moves)==take,"short legal stream");
        auto n=moves.size();
        if(n<count-done)
            while(n && moves[n-1].pruned==moves.back().pruned) --n;
        check(n>0,"empty panel");
        const std::span<const SprMove> panel(moves.data(),n);
        ++panels;
        for(size_t i=0;i<n;++i)
            if(!i || panel[i-1].pruned!=panel[i].pruned) ++cuts;
        auto groups=partition.groups(panel);
        start=Clock::now();
        for(auto& g:groups) g.upper=bound.upper(g.cut,g.root);
        query+=seconds(start);

        start=Clock::now();
        auto values=scorer.score_selected(panel);
        exact_time+=seconds(start);
        check(values && values->size()==n,"incomplete production scoring");
        for(size_t i=0;i<n;++i) {
            const auto [u,v]=panel[i];
            const double score=(*values)[i];
            check(std::isfinite(score),"nonfinite production score");
            if(self) {
                // Exhaust every enclosing source clade, including leaves.
                for(auto x=v;x!=t.root;x=*t.nodes[x].parent) {
                    const double ub=bound.upper(u,x);
                    if(!partition.eligible(u,x)) check(ub==INFINITY,"unsafe context accepted");
                    else {
                        check(std::isfinite(ub),"eligible clade abstained");
                        stats.compare(offset+done+i,panel[i],score,ub);
                        if(t.nodes[x].leaf()) ++stats.singletons;
                    }
                }
                check(bound.upper(u,t.root)==INFINITY && bound.upper(u,u)==INFINITY &&
                      bound.upper(t.root,v)==INFINITY && bound.upper(u,t.nodes.size())==INFINITY,
                      "bad root or ID accepted");
            }
        }
        stats.groups+=groups.size();
        for(const auto& g:groups) {
            const auto width=g.end-g.begin;
            stats.compared+=width;
            if(g.upper==INFINITY) continue;
            const auto base=bound.cut_upper(g.cut);
            check(std::isfinite(g.upper) && std::isfinite(base) && g.upper<=base,"invalid ceiling");
            if(g.upper<base) ++stats.tighter;
            stats.gain+=static_cast<double>(width)*(base-g.upper);
            stats.finite+=width;
            double best=INFINITY;
            for(auto i=g.begin;i<g.end;++i) {
                const double score=(*values)[i];
                stats.compare(offset+done+i,panel[i],score,g.upper);
                const double slack=g.upper-score;
                stats.min_slack=std::min(stats.min_slack,slack);
                stats.max_slack=std::max(stats.max_slack,slack);
                stats.slack+=slack;
                best=std::min(best,slack);
            }
            stats.best_slack+=static_cast<double>(width)*best;
        }
        done+=n;
        moves.erase(moves.begin(),moves.begin()+static_cast<std::ptrdiff_t>(n));
    }
    const auto sites=std::accumulate(p.weights.begin(),p.weights.end(),0.);
    std::cout<<std::setprecision(9)<<"states="<<m.states<<" tips="<<p.taxa.size()
             <<" sites="<<sites<<" patterns="<<p.masks.size()<<" workers="<<workers
             <<" offset="<<offset<<" exact="<<count<<" legal="<<*total
             <<" panels="<<panels<<" cuts="<<cuts<<" groups="<<stats.groups
             <<" tighter="<<stats.tighter<<" singletons="<<stats.singletons<<"\n"
             <<"setup_s="<<setup<<" query_s="<<query<<" exact_setup_s="<<exact_setup
             <<" exact_s="<<exact_time<<" peak_mib="<<peak_mib()<<"\n";
    const auto denom=static_cast<double>(stats.finite);
    if(stats.finite) std::cout<<"slack_min="<<stats.min_slack<<" slack_mean="<<stats.slack/denom
             <<" slack_max="<<stats.max_slack<<" best_slack_mean="<<stats.best_slack/denom
             <<" reduction_mean="<<stats.gain/denom<<"\n";
    if(self) check(stats.tighter && stats.singletons && stats.finite==stats.compared,
                   "generated audit did not exercise tightening and singletons");
    return stats;
}

// A non-power-of-two tree with scrambled IDs, uneven stems, exact zero
// edges, repeated columns and ambiguous observations.
Input generated(Datatype dt) {
    Tree t;
    Alignment a;
    a.datatype=dt;
    a.sites=a.columns=83;
    const unsigned states=dt==Datatype::dna?4:20;
    std::mt19937 rng(9321);
    const auto grow=[&](auto&& self,unsigned first,unsigned n)->NodeId {
        const NodeId v=t.nodes.size();
        Node node;
        node.length=n>1 && first%5==0 ? 0. : (.003+.002*(rng()%80));
        t.nodes.emplace_back();
        if(n==1) {
            node.label="t"+std::to_string(first);
            auto& row=a.masks[node.label];
            for(unsigned j=0;j<79;++j) {
                auto s=(j+first/4)%states;
                if(rng()%6==0) s=rng()%states;
                row.push_back((first+j)%37==0?(1ull<<states)-1:1ull<<s);
            }
            for(unsigned j=0;j<4;++j) row.push_back(row[j]);
        } else {
            const unsigned left=n/2;
            node.children={self(self,first,left),self(self,first+left,n-left)};
            for(auto c:node.children) t.nodes[c].parent=v;
        }
        t.nodes[v]=node;
        return v;
    };
    t.root=grow(grow,0,37);
    t.nodes[t.root].length.reset();
    std::vector<NodeId> ids(t.nodes.size());
    std::iota(ids.begin(),ids.end(),0);
    std::shuffle(ids.begin(),ids.end(),rng);
    Tree permuted;
    permuted.nodes.resize(ids.size());
    permuted.root=ids[t.root];
    for(NodeId v=0;v<ids.size();++v) {
        auto& node=permuted.nodes[ids[v]];
        node=t.nodes[v];
        if(node.parent) node.parent=ids[*node.parent];
        for(auto& child:node.children) child=ids[child];
    }
    return {std::move(permuted),compress_patterns(a),fixed(dt)};
}
Stats self_test() {
    Stats result;
    for(auto dt:{Datatype::dna,Datatype::aa}) {
        auto in=generated(dt);
        const auto total=SprCandidates(in.tree).unrestricted_size().value();
        result.add(audit(in,0,total,true));
        // Recheck the same moves under fitted-like parameters, including
        // nonuniform weights, and a window broken at both ends.
        SubstitutionParameters parameters;
        parameters.free_rate_rates={.02,.4,1.2,2.};
        parameters.free_rate_weights={.17,.4,.11,.32};
        if(dt==Datatype::dna) {
            parameters.frequencies={.1,.32,.14,.44};
            parameters.exchangeabilities={.6,3.,.75,.5,4.,.3};
        }
        in.model=make_substitution(parse_model(dt==Datatype::dna?"GTR+R4":"LG+R4",dt),dt,parameters);
        result.add(audit(in,113,total-135,true));
        auto bad=in.model;
        bad.weights.front()=0.;
        const CladeSeqBound disabled(in.tree,in.patterns,bad,1);
        const auto move=postorder(in.tree);
        const auto u=move.front(),v=move[30];
        check(Partition(in.tree).eligible(u,v),"test clade unavailable");
        check(disabled.upper(u,v)==INFINITY,"invalid model accepted");
        // Exactly tied placements. All observations agree and every edge
        // is identity, so the best-stem inequality may attain equality.
        for(auto& node:in.tree.nodes) if(node.parent) node.length=0.;
        auto& p=in.patterns;
        p.masks.assign(1,std::vector<std::uint64_t>(p.taxa.size(),1));
        p.weights={359.};
        {
            const CladeSeqBound flat(in.tree,p,in.model,1);
            detail::SprSequenceLikelihood exact(in.tree,p,in.model);
            const auto score=exact.score(u,v);
            const auto upper=flat.upper(u,v);
            check(score && std::isfinite(*score) && std::isfinite(upper) && upper>=*score &&
                  upper-*score<1.e-4,"zero-length tie failed");
        }
        p.masks[0][0]=2;
        const CladeSeqBound impossible(in.tree,p,in.model,1);
        check(impossible.upper(u,v)==INFINITY,"conflicting identity component accepted");
    }
    return result;
}
}
int main(int argc,char** argv) {
    try {
        Stats result;
        if(argc==2 && std::string_view(argv[1])=="--self-test") result=self_test();
        else {
            check(argc==5,"usage: probe --self-test | DIR dna|aa OFFSET COUNT");
            const std::filesystem::path dir=argv[1];
            const std::string_view dt=argv[2];
            check(dt=="dna" || dt=="aa","expected dna or aa");
            const Input in{parse_newick(read_text(dir/"start.nwk"),false),
                           compress_patterns(parse_fasta(read_text(dir/"alignment.fa"),dt)),
                           fixed(dt=="dna"?Datatype::dna:Datatype::aa)};
            result=audit(in,number(argv[3]),number(argv[4]));
        }
        std::cout<<"AUDIT compared="<<result.compared<<" finite="<<result.finite
                 <<" violations="<<result.violations<<'\n';
        check(result.finite && result.compared>=result.finite && !result.violations,"audit failed");
        return 0;
    } catch(const std::exception& e) {
        std::cerr<<"probe: "<<e.what()<<'\n';
        return 1;
    }
}
