#pragma once

#include "aioi/detail/recipient_ranges.hpp"
#include "aioi/error.hpp"
#include "aioi/history.hpp"
#include "aioi/reconciliation.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <limits>
#include <map>
#include <string>
#include <utility>
#include <vector>

namespace aioi::detail::history {

inline constexpr double minus_inf=-std::numeric_limits<double>::infinity();
inline double logp(double x) {return x>0?std::log(x):minus_inf;}
using Scores=std::vector<double>;
using Pair=std::array<NodeId,2>;

// Counts are sparse, in species name order (the order of the lgamma sum).
using Counts=std::vector<std::pair<unsigned,unsigned>>;
struct Row {
    Scores score;
    Counts counts;
    double label=0;
    // 0 = unchanged, 1..4 = two resolutions on each eligible side.
    std::vector<unsigned char> channel;
};

inline double merge_counts(Counts& out,const Counts& a,const Counts& b) {
    double label=0;
    auto i=a.begin(),j=b.begin();
    out.reserve(a.size()+b.size());
    while(i!=a.end() && j!=b.end()) {
        if(i->first<j->first) out.push_back(*i++);
        else if(j->first<i->first) out.push_back(*j++);
        else {
            const auto x=i->second,y=j->second;
            label+=std::lgamma(x+1.0)+std::lgamma(y+1.0)-std::lgamma(x+y+1.0);
            out.emplace_back(i->first,x+y);
            ++i;
            ++j;
        }
    }
    out.insert(out.end(),i,a.end());
    out.insert(out.end(),j,b.end());
    return label;
}

// Keep the forward pass and its reusable workspace together. Reconstruction
// in history.cpp reruns only the selected joins with layer recording enabled.
struct Engine {
    const Tree& species;
    const Tree& observed;
    const std::size_t n;
    const double within,mixed;
    const bool transfers;
    std::size_t cells=0;
    double z=0,bound=0;
    std::vector<NodeId> order,forks;
    std::vector<Pair> sc,gc;
    std::vector<std::vector<NodeId>> recipients;
    Scores log_ps,log_pd,log_pt,leaf_score,hidden_t,origin_score;
    std::vector<std::array<double,2>> hidden_s;
    std::vector<unsigned> rank;
    std::vector<NodeId> mapped;
    std::vector<Row> rows;

    // Reused scratch for one join or relaxation, independent of family size.
    Scores subtree,outside,left_max,previous;
    std::vector<Scores> layers;
    std::size_t last=0;

    Engine(const Tree& s,const QualityResult& quality,const std::map<std::string,std::string>& mapping,
           DtlParameters p,const std::string& origin,bool cond,const Tree& g,double w,double m,std::size_t limit)
        :species(s),observed(g),n(s.nodes.size()),within(w),mixed(m),transfers(p.transfer!=0) {
        if(!(within>=0 && within<=1 && mixed>=0 && mixed<=1)) invalid("Invalid history eta");
        // Budget the full channel whenever either scope is active.
        cells=detail::checked_history_cells(s,g,std::max(within,mixed),limit);
        const auto postorder=detail::derivation_postorder(s);
        const auto genes=detail::derivation_postorder(g);
        const auto sid=detail::derivation_node_ids(s,"S"),gid=detail::derivation_node_ids(g,"G");
        order=postorder;
        std::sort(order.begin(),order.end(),[&](auto a,auto b){return sid[a]<sid[b];});
        auto children=[](const Node& node,const auto& ids) {
            Pair c{node.children[0],node.children[1]};
            if(ids[c[1]]<ids[c[0]]) std::swap(c[0],c[1]);
            return c;
        };
        sc.resize(n);
        std::map<std::string,NodeId> leaves;
        for(auto i:postorder) {
            if(s.nodes[i].leaf()) leaves.emplace(s.nodes[i].label,i);
            else {sc[i]=children(s.nodes[i],sid);forks.push_back(i);}
        }
        rank.resize(n);
        unsigned k=0;
        for(const auto& item:leaves) rank[item.second]=k++;
        gc.resize(genes.size());
        mapped.resize(genes.size());
        for(auto i:genes) {
            if(g.nodes[i].leaf()) {
                auto it=mapping.find(g.nodes[i].label);
                if(it==mapping.end() || !leaves.contains(it->second)) invalid("Missing history leaf mapping");
                mapped[i]=leaves.at(it->second);
            } else gc[i]=children(g.nodes[i],gid);
        }

        // Keep explicit clade-ordered lists for the certificate and the one
        // selected event per state visited during reconstruction only.
        recipients.resize(n);
        if(transfers) {
            const detail::RecipientRanges ranges(s);
            for(auto j:order) for(auto i:ranges[j]) recipients[i].push_back(j);
        }
        Scores ps(n),pd(n),pt(n),rho(n);
        origin_score.assign(n,origin=="uniform"?logp(1.0/static_cast<double>(n)):minus_inf);
        if(origin=="crown") origin_score[s.root]=0;
        else if(origin!="uniform") unsupported("Undefined history origin");
        for(auto i:order) {
            const double t=recipients[i].empty()?0:p.transfer,den=1+p.duplication+t+p.loss;
            ps[i]=1/den;pd[i]=p.duplication/den;pt[i]=t/den;
            if(s.nodes[i].leaf()) {
                if(!quality.species.contains(s.nodes[i].label)) invalid("Missing history species detection");
                rho[i]=quality.species.at(s.nodes[i].label).detection;
            }
        }
        // A fresh native summed backend supplies E. Independent replay solves
        // its own equations and never reads these values.
        UndatedDtl native(s,quality,mapping,p,origin,cond,!transfers,false);
        const auto& e=native.extinction();
        z=native.ascertainment_probability();
        if(!(native.finite_process_bound()<1-1e-12))
            throw Error(ExitCode::numerical,"History lacks a finite-process certificate");
        log_ps.resize(n);log_pd.resize(n);log_pt.resize(n);leaf_score.resize(n);
        hidden_t.resize(n);hidden_s.resize(n);
        Scores empty_mean(n);
        for(auto i:order) {
            const double size=static_cast<double>(recipients[i].size());
            log_ps[i]=logp(ps[i]);log_pd[i]=logp(pd[i]);
            log_pt[i]=size>0?logp(pt[i]/size):minus_inf;
            leaf_score[i]=log_ps[i]+logp(rho[i]);
            hidden_t[i]=log_pt[i]+logp(e[i]);
            if(!s.nodes[i].leaf()) for(unsigned j=0;j<2;++j)
                hidden_s[i][j]=log_ps[i]+logp(e[sc[i][1-j]]);
            for(auto j:recipients[i]) empty_mean[i]+=e[j];
            if(size>0) empty_mean[i]/=size;
        }
        // Independent positive witness h for A_E. A_E h<h proves every
        // event-expanded cycle contracts, hence optimal paths are simple.
        Scores h(n,1),next(n);
        bool certified=false;
        for(unsigned iteration=0;iteration<100000;++iteration) {
            double largest=0;
            for(auto i:order) {
                double ah=(2*pd[i]*e[i]+pt[i]*empty_mean[i])*h[i];
                for(auto j:recipients[i]) ah+=pt[i]*e[i]*h[j]/static_cast<double>(recipients[i].size());
                const auto& c=s.nodes[i].children;
                if(!c.empty()) ah+=ps[i]*(e[c[1]]*h[c[0]]+e[c[0]]*h[c[1]]);
                if(!std::isfinite(ah)) throw Error(ExitCode::numerical,"Nonfinite history contraction witness");
                next[i]=1+ah;
                largest=std::max(largest,ah/h[i]);
            }
            if(largest<1-1e-12) {bound=largest;certified=true;break;}
            h.swap(next);
        }
        if(!certified) throw Error(ExitCode::numerical,"History hidden paths lack a contraction witness");

        subtree.resize(n);outside.resize(n);left_max.resize(n);previous.resize(n);
        rows.resize(genes.size());
        for(auto id:genes) compute(id);
    }

    void emit(History& result);

private:
    NodeId hidden(History& result,NodeId gene,NodeId state) const;
    bool split(HistoryEvent& event,const Row& a,const Row& b,double label) const;

    // Incomparable nodes are the disjoint sibling subtrees on the path
    // to the root. Maximize values only. Addition of the donor prefix is
    // monotone, but can round distinct recipient values to the same score.
    void maxima(const Scores& score,Scores& result) {
        subtree=score;
        for(auto i:forks) {
            const auto [a,b]=sc[i];
            subtree[i]=std::max(subtree[i],std::max(subtree[a],subtree[b]));
        }
        result[species.root]=minus_inf;
        for(auto it=forks.rbegin();it!=forks.rend();++it) {
            const auto i=*it;
            const auto [a,b]=sc[i];
            result[a]=std::max(result[i],subtree[b]);
            result[b]=std::max(result[i],subtree[a]);
        }
    }

    double speciation(NodeId i,const Scores& score) const {
        const auto [a,b]=sc[i];
        return std::max(hidden_s[i][0]+score[a],hidden_s[i][1]+score[b]);
    }

    void close(Scores& score,bool record) {
        if(!transfers && !record) {
            // Acyclic hidden S closure. During reconstruction we still use
            // synchronous layers to recover the original shortest winner.
            for(auto i:forks) score[i]=std::max(score[i],speciation(i,score));
            return;
        }
        last=0;
        auto save=[&] {
            if(layers.size()<=last) layers.emplace_back();
            layers[last]=score;
        };
        if(record) save();
        // Hidden D and donor-surviving T are strictly contracting self
        // loops. Each remaining edge consumes one synchronous layer.
        for(std::size_t step=1;step<n;++step) {
            previous=score;
            bool changed=false;
            if(transfers) {
                maxima(previous,outside);
                for(NodeId i=0;i<n;++i) {
                    const auto value=hidden_t[i]+outside[i];
                    if(value>score[i]) {score[i]=value;changed=true;}
                }
            }
            for(auto i:forks) {
                const auto value=speciation(i,previous);
                if(value>score[i]) {score[i]=value;changed=true;}
            }
            if(!changed) break;
            if(record) {++last;save();}
        }
    }

    Row leaf(NodeId id,bool record) {
        Row row;
        const auto s=mapped[id];
        row.counts.emplace_back(rank[s],1);
        row.score.assign(n,minus_inf);
        row.score[s]=leaf_score[s];
        close(row.score,record);
        return row;
    }

    Row join(const Row& u,const Row& v,bool record=false) {
        Row row;
        const auto label=merge_counts(row.counts,u.counts,v.counts);
        row.label=label;
        const auto& a=u.score;
        const auto& b=v.score;
        auto& out=row.score;
        out.resize(n);
        for(NodeId i=0;i<n;++i) {
            const auto d=log_pd[i]+label;
            out[i]=std::max(d+a[i]+b[i],d+b[i]+a[i]);
        }
        for(auto i:forks) {
            const auto [x,y]=sc[i];
            const auto s=log_ps[i]+label;
            out[i]=std::max(out[i],std::max(s+a[x]+b[y],s+b[x]+a[y]));
        }
        if(transfers) {
            maxima(a,left_max);
            maxima(b,outside);
            for(NodeId i=0;i<n;++i) {
                const auto t=log_pt[i]+label;
                out[i]=std::max(out[i],std::max(t+a[i]+outside[i],t+b[i]+left_max[i]));
            }
        }
        close(out,record);
        return row;
    }

    // All inverse resolutions have the direct parent's species union.
    // The synthetic inner join is raw and never gets its own channel.
    double eta(NodeId id) const {return rows[id].counts.size()==1 ? within : mixed;}
    struct Rotation {
        NodeId ab,first,remaining,other;
        unsigned resolution;
        double factor;
    };
    Rotation rotation(NodeId id,unsigned channel) const {
        const auto side=(channel-1)/2,slot=(channel-1)%2;
        const auto ab=gc[id][side],remaining=gc[ab][1-slot];
        const unsigned eligible=1+!observed.nodes[remaining].leaf();
        return {ab,gc[ab][slot],remaining,gc[id][1-side],slot+1,logp(eta(id)/(2*eligible))};
    }
    double unchanged(NodeId id) const {
        const auto [a,b]=gc[id];
        return logp(observed.nodes[a].leaf()&&observed.nodes[b].leaf()?1:1-eta(id));
    }
    // Retain the scores needed to reconstruct a selected join and a single
    // channel byte per observed state. Discard each pair of temporary X1
    // rows immediately. No event objects survive for unselected paths.
    void compute(NodeId id) {
        auto& best=rows[id];
        if(observed.nodes[id].leaf()) {best=leaf(id,false);return;}
        const auto [a,b]=gc[id];
        best=join(rows[a],rows[b]);
        if(eta(id)==0) return;
        const auto factor=unchanged(id);
        for(auto& score:best.score) score+=factor;
        best.channel.resize(n);
        for(unsigned char k=1;k<=4;++k) {
            if(observed.nodes[gc[id][(k-1)/2]].leaf()) continue;
            const auto x=rotation(id,k);
            const auto raw=join(rows[x.first],rows[x.other]);
            const auto outer=join(raw,rows[x.remaining]);
            for(NodeId i=0;i<n;++i) {
                const double value=outer.score[i]+x.factor;
                if(value>best.score[i]) {best.score[i]=value;best.channel[i]=k;}
            }
        }
    }
};

} // namespace aioi::detail::history
