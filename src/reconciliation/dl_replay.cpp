#include "aioi/derivation.hpp"
#include "aioi/reconciliation.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <cmath>
#include <set>

namespace aioi {
namespace {
void require(bool condition,const char* message) {if(!condition) throw Error(ExitCode::numerical,message);}
long double positive_log(long double value) {
    require(value>0&&std::isfinite(value),"DL replay encountered a zero/nonfinite event weight");return std::log(value);
}
using Counts=std::map<std::string,unsigned>;
long double label_weight(const Counts& left,const Counts& right) {
    long double value=0;
    for(const auto& [name,a]:left) {
        const auto found=right.find(name);if(found==right.end()) continue;
        const auto b=found->second,total=a+b;
        for(unsigned j=1;j<=std::min(a,b);++j)
            value-=std::log(static_cast<long double>(total-j+1))-std::log(static_cast<long double>(j));
    }
    return value;
}
}
DlReplayScore replay_dl_derivation(const Tree& species,const QualityResult& quality,
    const std::map<std::string,std::string>& mapping,DtlParameters parameters,
    const std::string& origin,bool ascertainment,const Tree& observed,const DlDerivation& r) {
    if(parameters.transfer!=0) unsupported("Independent A1 replay requires explicit DL (transfer=0)");
    for(double p:{parameters.duplication,parameters.loss}) if(!(p>=0&&std::isfinite(p))) invalid("Invalid DL replay propensity");
    if(origin!="uniform"&&origin!="crown") unsupported("Undefined DL replay origin");
    const auto so=detail::derivation_postorder(species),go=detail::derivation_postorder(r.latent_tree);
    const auto observed_ids=detail::derivation_node_ids(observed,"H");
    const auto latent_ids=detail::derivation_node_ids(r.latent_tree,"H");
    require(std::set<std::string>(observed_ids.begin(),observed_ids.end())==std::set<std::string>(latent_ids.begin(),latent_ids.end()),"DL latent topology differs from observed topology");
    for(const auto& node:r.latent_tree.nodes) require(!node.length,"Latent DL tree must not inherit substitution lengths");
    const auto n=species.nodes.size();require(r.origin<n,"Unknown DL derivation origin");
    // Independent closed-form minimal DL extinction with long double (its
    // precision is platform-dependent).
    // No (I-A)^-1, inside values, native fixed-point iterate or backpointer
    // weights participate in replay.
    const long double denominator=1+static_cast<long double>(parameters.duplication)+parameters.loss;
    const long double ps=1/denominator,pd=parameters.duplication/denominator,pl=parameters.loss/denominator;
    require(2*pd<1,"DL replay process is not subcritical");
    std::vector<long double> empty(n),rho(n),q(n,origin=="uniform"?1/static_cast<long double>(n):0);
    if(origin=="crown") q[species.root]=1;
    std::set<std::string> species_labels;
    for(auto s:so) {
        const auto& node=species.nodes[s];long double terminal;
        if(node.leaf()) {
            const auto found=quality.species.find(node.label);
            if(found==quality.species.end()) invalid("Missing DL replay detection probability");
            rho[s]=found->second.detection;
            if(!(rho[s]>=0&&rho[s]<=1&&std::isfinite(rho[s]))) invalid("Invalid DL replay detection probability");
            species_labels.insert(node.label);terminal=1-rho[s];
        } else terminal=empty[node.children[0]]*empty[node.children[1]];
        const long double c=pl+ps*terminal,discriminant=1-4*pd*c;
        require(discriminant>=0,"Invalid analytic DL extinction discriminant");
        empty[s]=2*c/(1+std::sqrt(discriminant));
        require(empty[s]>=0&&empty[s]<=1+1e-15L,"Invalid analytic DL extinction probability");
    }
    std::vector<Counts> counts(r.latent_tree.nodes.size());
    for(auto g:go) {
        const auto& node=r.latent_tree.nodes[g];
        if(node.leaf()) {
            const auto found=mapping.find(node.label);
            if(found==mapping.end()||!species_labels.contains(found->second)) invalid("Invalid gene mapping in DL replay");
            counts[g][found->second]=1;
        } else for(auto c:node.children) for(const auto& [name,count]:counts[c]) counts[g][name]+=count;
    }
    long double log_weight=positive_log(q[r.origin]);std::size_t position=0,terminals=0;
    std::vector<std::pair<NodeId,NodeId>> pending{{r.latent_tree.root,r.origin}};
    while(!pending.empty()) {
        auto [g,s]=pending.back();pending.pop_back();
        while(true) {
            require(position<r.events.size(),"Missing DL derivation event");
            const auto& event=r.events[position++];
            require(event.gene==g&&event.species==s,"DL derivation event order/state mismatch");
            const auto& sn=species.nodes[s];const auto& gn=r.latent_tree.nodes[g];
            if(event.kind==DlEventKind::hidden_speciation) {
                require(!sn.leaf(),"Hidden speciation on terminal species");
                const auto next=event.species_children[0];
                require(next==sn.children[0]||next==sn.children[1],"Invalid hidden speciation destination");
                const auto sibling=sn.children[0]==next?sn.children[1]:sn.children[0];
                require(event.gene_children==std::array<NodeId,2>{g,absent_node}&&event.species_children[1]==absent_node&&event.marginalized_species==sibling,"Invalid marginalized DL side lineage");
                log_weight+=positive_log(ps)+positive_log(empty[sibling]);s=next;continue;
            }
            require(event.marginalized_species==absent_node,"Terminal DL source cannot have a marginalized side lineage");
            ++terminals;
            if(event.kind==DlEventKind::leaf) {
                require(gn.leaf()&&sn.leaf()&&mapping.at(gn.label)==sn.label,"Invalid DL leaf placement");
                require(event.gene_children==std::array<NodeId,2>{absent_node,absent_node}&&event.species_children==std::array<NodeId,2>{absent_node,absent_node},"Leaf event has children");
                log_weight+=positive_log(ps)+positive_log(rho[s]);
            } else {
                require(!gn.leaf(),"Binary DL source on gene leaf");
                const auto gc=event.gene_children,sc=event.species_children;
                require((gc[0]==gn.children[0]&&gc[1]==gn.children[1])||(gc[1]==gn.children[0]&&gc[0]==gn.children[1]),"Invalid ordered DL gene assignment");
                if(event.kind==DlEventKind::duplication) {
                    require(sc==std::array<NodeId,2>{s,s},"Invalid duplication state assignment");log_weight+=positive_log(pd);
                } else {
                    require(event.kind==DlEventKind::speciation&&!sn.leaf(),"Unknown DL source or speciation on terminal species");
                    require((sc[0]==sn.children[0]&&sc[1]==sn.children[1])||(sc[1]==sn.children[0]&&sc[0]==sn.children[1]),"Invalid ordered speciation assignment");
                    log_weight+=positive_log(ps);
                }
                log_weight+=label_weight(counts[gc[0]],counts[gc[1]]);
                pending.emplace_back(gc[1],sc[1]);pending.emplace_back(gc[0],sc[0]);
            }
            break;
        }
    }
    require(position==r.events.size()&&terminals==r.latent_tree.nodes.size(),"Extraneous DL derivation events");
    long double z=0;for(std::size_t s=0;s<n;++s) z+=q[s]*(1-empty[s]);
    if(parameters.duplication==0&&parameters.loss==0){std::vector<long double> observed_probability(n);for(auto id:so){const auto& c=species.nodes[id].children;observed_probability[id]=c.empty()?rho[id]:observed_probability[c[0]]+observed_probability[c[1]]*(1-observed_probability[c[0]]);}z=0;for(std::size_t i=0;i<n;++i)z+=q[i]*observed_probability[i];}

    const long double correction=ascertainment?-positive_log(z):0;
    return {static_cast<double>(log_weight),static_cast<double>(correction),static_cast<double>(log_weight+correction)};
}
}
