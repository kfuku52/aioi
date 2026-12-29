#include "aioi/history.hpp"
#include "aioi/error.hpp"
#include "history_compact.hpp"

#include <algorithm>
#include <cmath>
#include <new>
#include <stdexcept>

namespace aioi {

std::size_t detail::checked_history_cells(const Tree& s,const Tree& g,double eta,std::size_t limit) {
    if(!(eta>=0 && eta<=1)) invalid("Invalid history eta");
    const auto n=s.nodes.size();
    if(!n || g.nodes.empty()) invalid("Empty history tree");
    // Independent caps on the dense species certificate / synchronous layers
    // and stored rows, even when max_cells is SIZE_MAX. At most 512 MB of
    // retained scores, one choice byte per cell and sparse copy counts.
    if(n>std::min(limit,std::size_t{8000000})/n)
        throw Error(ExitCode::resource,"History recipient graph exceeds configured cell ceiling");
    if(g.nodes.size()>std::min(limit,std::size_t{64000000})/n || g.nodes.size()>1000000)
        throw Error(ExitCode::resource,"History exceeds stored cell ceiling");
    // Every internal non-root node adds raw and outer joins for both
    // resolutions. The row cap above bounds this addition on 32-bit too.
    auto count=g.nodes.size();
    if(eta>0) for(NodeId id=0;id<g.nodes.size();++id)
        if(id!=g.root && !g.nodes[id].leaf()) count+=4;
    if(count>limit/n) throw Error(ExitCode::resource,"History exceeds configured cell ceiling");
    return count*n;
}

namespace detail::history {

// Long hidden paths can expand far beyond the observed tree. Bound
// the event buffer independently before building any JSON copies.
static void append(History& result,HistoryEvent event) {
    if(result.events.size()>=1000000)
        throw Error(ExitCode::resource,"History exceeds expanded event ceiling");
    result.events.push_back(event);
}

// Only the selected row needs provenance. Recompute it in bounded
// scratch, following the first attaining layer at *each* hidden step.
// A pointer to the final winner at the destination would be wrong if
// a later improvement there rounded to a tie at the source.
NodeId Engine::hidden(History& result,NodeId gene,NodeId state) const {
    for(auto step=last;step>0;--step) {
        const auto& prev=layers[step-1];
        const auto value=layers[step][state];
        if(prev[state]==value) continue;
        NodeId dest=absent_node,empty=state;
        auto kind=HistoryKind::hidden_transfer;
        if(!species.nodes[state].leaf()) {
            for(unsigned j=0;j<2;++j) {
                const auto child=sc[state][j];
                if(hidden_s[state][j]+prev[child]==value) {
                    kind=HistoryKind::hidden_speciation;
                    dest=child;
                    empty=sc[state][1-j];
                    break;
                }
            }
        }
        if(dest==absent_node) for(auto j:recipients[state])
            if(hidden_t[state]+prev[j]==value) {dest=j;break;}
        if(dest==absent_node) throw Error(ExitCode::numerical,"Missing hidden history edge");
        append(result,{kind,gene,state,{gene,absent_node},{dest,absent_node},empty});
        state=dest;
    }
    return state;
}

bool Engine::split(HistoryEvent& event,const Row& a,const Row& b,double label) const {
    const auto s=event.species;
    const auto target=layers[0][s];
    // Replay the original strict event order, including recipient before
    // orientation. Test the fully rounded sum, not just the right score.
    bool flip=false;
    auto match=[&](double event_log,HistoryKind kind,NodeId x,NodeId y) {
        for(bool swap:{false,true}) {
            const auto& left=swap?b:a;
            const auto& right=swap?a:b;
            if(event_log+label+left.score[x]+right.score[y]==target) {
                event.kind=kind;
                event.states={x,y};
                flip=swap;
                return true;
            }
        }
        return false;
    };
    if(match(log_pd[s],HistoryKind::duplication,s,s)) return flip;
    if(!species.nodes[s].leaf() && match(log_ps[s],HistoryKind::speciation,sc[s][0],sc[s][1])) return flip;
    for(auto f:recipients[s]) if(match(log_pt[s],HistoryKind::transfer,s,f)) return flip;
    throw Error(ExitCode::numerical,"Missing binary history edge");
}

void Engine::emit(History& result) {
    // A raw task denotes the synthetic first+C child of an X1 block.
    // The child's event slot is known even if the outer join flipped.
    struct Task {
        NodeId id,state,parent=absent_node;
        unsigned slot=0,raw=0;
        bool finish=false;
    };
    std::vector<Task> pending{{observed.root,result.origin}};
    auto& nodes=result.latent_tree.nodes;
    nodes.reserve(rows.size());
    result.latent_tree.root=0;
    while(!pending.empty()) {
        const auto [id,state,parent,slot,raw,finish]=pending.back();
        pending.pop_back();
        if(finish) {
            const auto x=rotation(id,raw);
            const auto source=result.events[parent].gene;
            result.blocks.push_back({source,nodes[source].children[slot],id,x.ab,
                {gc[x.ab][0],gc[x.ab][1],x.other},x.resolution});
            continue;
        }
        const NodeId gene=nodes.size();
        nodes.emplace_back();
        if(parent!=absent_node) {
            auto& ev=result.events[parent];
            ev.genes[slot]=gene;
            nodes[gene].parent=ev.gene;
            nodes[ev.gene].children.push_back(gene);
        }
        if(observed.nodes[id].leaf()) {
            const auto row=leaf(id,true);
            if(!std::isfinite(row.score[state]) || row.score[state]!=rows[id].score[state])
                throw Error(ExitCode::numerical,"History leaf reconstruction mismatch");
            const auto terminal=hidden(result,gene,state);
            append(result,{HistoryKind::leaf,gene,terminal});
            nodes[gene].label=observed.nodes[id].label;
            continue;
        }
        const unsigned k=raw?raw:(rows[id].channel.empty()?0:rows[id].channel[state]);
        Pair children=gc[id];
        Row inner;
        double factor=0;
        if(k) {
            const auto x=rotation(id,k);
            if(raw) children={x.first,x.other};
            else {
                inner=join(rows[x.first],rows[x.other]);
                children={id,x.remaining};
                factor=x.factor;
            }
        } else factor=unchanged(id);
        const auto& a=k&&!raw?inner:rows[children[0]];
        const auto& b=rows[children[1]];
        const auto row=join(a,b,true);
        if(!std::isfinite(row.score[state]) || (!raw && row.score[state]+factor!=rows[id].score[state]))
            throw Error(ExitCode::numerical,"History row reconstruction mismatch");
        const auto terminal=hidden(result,gene,state);
        const auto index=result.events.size();
        append(result,{HistoryKind::leaf,gene,terminal});
        auto& event=result.events.back();
        const unsigned first=split(event,a,b,row.label)?1:0;
        if(k&&!raw) pending.push_back({id,state,index,first,k,true});
        for(unsigned j:{1U,0U}) {
            const auto side=j^first;
            pending.push_back({children[side],event.states[j],index,j,side==0&&!raw?k:0});
        }
    }
}

} // namespace detail::history

History traceback_history(const Tree& s,const QualityResult& q,const std::map<std::string,std::string>& m,
                          DtlParameters p,const std::string& origin,bool cond,const Tree& g,double eta,
                          std::size_t max_cells) {
    return detail::traceback_history_scopes(s,q,m,p,origin,cond,g,eta,eta,max_cells);
}

History detail::traceback_history_scopes(const Tree& s,const QualityResult& q,const std::map<std::string,std::string>& m,
    DtlParameters p,const std::string& origin,bool cond,const Tree& g,double within,double mixed,std::size_t max_cells) try {
    detail::history::Engine engine(s,q,m,p,origin,cond,g,within,mixed,max_cells);
    History result;
    result.mapping=m;
    for(const auto& [name,item]:q.species) result.detection[name]=item.detection;
    result.log_unconditional=detail::history::minus_inf;
    for(auto i:engine.order) {
        const double value=engine.origin_score[i]+engine.rows[g.root].score[i];
        if(value>result.log_unconditional) {result.log_unconditional=value;result.origin=i;}
    }
    if(!std::isfinite(result.log_unconditional)) throw Error(ExitCode::numerical,"No positive representative history");
    engine.emit(result);
    result.log_correction=cond?-std::log(engine.z):0;
    result.log_weight=result.log_unconditional+result.log_correction;
    result.cells=engine.cells;
    result.hidden_bound=engine.bound;
    return result;
} catch(const std::bad_alloc&) {
    throw Error(ExitCode::resource,"History allocation failed");
} catch(const std::length_error&) {
    throw Error(ExitCode::resource,"History storage size overflow");
}

} // namespace aioi
