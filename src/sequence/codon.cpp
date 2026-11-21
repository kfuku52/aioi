#include "aioi/detail/codon.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <array>
#include <bit>
#include <cmath>
#include <numeric>

namespace aioi::detail {
const std::vector<std::string>& sense_codons() {
    static const auto codons = [] {
        std::vector<std::string> out;
        for (char a : std::string_view("ACGT")) for (char b : std::string_view("ACGT")) for (char c : std::string_view("ACGT")) {
            std::string codon{a,b,c};
            if (codon != "TAA" && codon != "TAG" && codon != "TGA") out.push_back(codon);
        }
        return out;
    }();
    return codons;
}
namespace {
constexpr std::string_view bases="ACGT";
// Standard code, lexicographic A,C,G,T, including the three stops.
constexpr std::string_view translation="KNKNTTTTRSRSIIMIQHQHPPPPRRRRLLLLEDEDAAAAGGGGVVVV*Y*YSSSS*CWCLFLF";
size_t composition_size(const Model& m) {
    if(m.frequencies=="F61" && m.base=="GY94") return 61;
    if(m.frequencies=="F1X4") return 4;
    if(m.frequencies=="F3X4" || m.frequencies.empty()) return 12;
    unsupported("Undefined codon frequency model");
}
}
const std::vector<std::array<size_t,4>>& fourfold_codon_boxes() {
    static const auto boxes=[] {
        std::vector<std::array<size_t,4>> result;
        const auto& codons=sense_codons();
        for(size_t block=0;block<16;++block) {
            const auto aa=translation.substr(4*block,4);
            if(aa.front()=='*' || aa.find_first_not_of(aa.front())!=aa.npos) continue;
            std::string first{bases[block/4],bases[block%4],'A'};
            const auto i=static_cast<size_t>(std::lower_bound(codons.begin(),codons.end(),first)-codons.begin());
            result.push_back({i,i+1,i+2,i+3});
        }
        return result;
    }();
    return boxes;
}
std::vector<double> empirical_codon_composition(const Alignment& alignment,const Model& model) {
    const auto n=composition_size(model);
    std::vector<double> counts(n,.5);
    for(const auto& entry:alignment.masks) for(auto mask:entry.second) {
        if(!std::has_single_bit(mask)) continue;
        auto state=static_cast<size_t>(std::countr_zero(mask));
        if(n==61) {++counts.at(state);continue;}
        const auto& codon=sense_codons().at(state);
        for(size_t p=0;p<3;++p) ++counts[(n==4?0:p*4)+bases.find(codon[p])];
    }
    const auto group=n==61?61u:4u;
    for(size_t start=0;start<n;start+=group) {
        double total=std::accumulate(counts.begin()+start,counts.begin()+start+group,0.);
        for(size_t i=start;i<start+group;++i) counts[i]/=total;
    }
    return counts;
}
void build_codon_generator(Substitution& s,const Model& m,const SubstitutionParameters& p) {
    if(m.base!="GY94" && m.base!="MG94") unsupported("Undefined codon substitution model");
    if(!(p.kappa>0 && std::isfinite(p.kappa) && p.omega>0 && std::isfinite(p.omega)))
        invalid("Codon kappa and omega must be finite and positive");
    const auto n=composition_size(m);const size_t group=n==61?61:4;
    auto f=p.codon_composition;
    if(f.empty()) f.assign(n,1./group);
    if(f.size()!=n) invalid("Wrong number of codon frequencies");
    for(size_t start=0;start<n;start+=group) {
        double sum=0;
        for(size_t i=start;i<start+group;++i) {
            if(!(f[i]>0 && std::isfinite(f[i]))) invalid("Codon frequencies must be positive and finite");
            sum+=f[i];
        }
        if(std::abs(sum-1)>1e-10) invalid("Codon frequency groups must sum to one");
    }
    s.states=61;s.frequencies.resize(61);s.q.assign(61*61,0);
    std::array<char,61> aa;
    const auto& codons=sense_codons();
    auto target=[&](size_t pos,char base){return f[(n==4?0:4*pos)+bases.find(base)];};
    for(size_t i=0;i<61;++i) {
        const auto& c=codons[i];
        aa[i]=translation[16*bases.find(c[0])+4*bases.find(c[1])+bases.find(c[2])];
        s.frequencies[i]=n==61?f[i]:target(0,c[0])*target(1,c[1])*target(2,c[2]);
    }
    double total=std::accumulate(s.frequencies.begin(),s.frequencies.end(),0.);
    for(auto& pi:s.frequencies) {
        pi/=total;
        if(!(pi>0 && std::isfinite(pi))) invalid("Codon composition exceeds numeric range");
    }
    for(size_t i=0;i<61;++i) for(size_t j=0;j<61;++j) {
        size_t diff=0,pos=0;
        for(size_t k=0;k<3;++k) if(codons[i][k]!=codons[j][k]) {++diff;pos=k;}
        if(diff!=1) continue;
        auto a=bases.find(codons[i][pos]),b=bases.find(codons[j][pos]);
        double rate=m.base=="GY94"?s.frequencies[j]:target(pos,codons[j][pos]);
        if((a^b)==2) rate*=p.kappa;
        if(aa[i]!=aa[j]) rate*=p.omega;
        if(!(rate>0 && std::isfinite(rate))) invalid("Codon rate exceeds numeric range");
        s.q[i*61+j]=rate;
    }
}
}
