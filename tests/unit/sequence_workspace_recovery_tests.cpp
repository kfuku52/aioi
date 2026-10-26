#include "aioi/likelihood.hpp"
#include "aioi/error.hpp"
#include <atomic>
#include <cmath>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <new>
#include <stdexcept>
#include <string>

namespace {std::atomic<long> fail_after{-1};}
void* operator new(std::size_t n) {
    if(fail_after.load()>=0&&fail_after.fetch_sub(1)==0) {fail_after=-1;throw std::bad_alloc();}
    if(auto* p=std::malloc(n?n:1)) return p;
    throw std::bad_alloc();
}
void* operator new[](std::size_t n) {return ::operator new(n);}
void operator delete(void* p) noexcept {std::free(p);}
void operator delete[](void* p) noexcept {std::free(p);}
void operator delete(void* p,std::size_t) noexcept {std::free(p);}
void operator delete[](void* p,std::size_t) noexcept {std::free(p);}

namespace {
std::size_t checks=0;
void close(double a,double b) {
    ++checks;if(a==b) return;
    if(!(std::isfinite(a)&&std::isfinite(b)&&std::abs(a-b)<1e-8))
        throw std::runtime_error("Compact/mixed tip likelihood differs from independent pruning");
}
void single_tip_checks() {
    const auto tree=aioi::parse_newick("a;",false);
    for(bool aa:{false,true}) for(bool ambiguous:{false,true}) {
        const auto datatype=aa?aioi::Datatype::aa:aioi::Datatype::dna;
        const unsigned states=aa?20U:4U;
        aioi::Alignment alignment;alignment.datatype=datatype;alignment.sites=alignment.columns=24;
        auto& row=alignment.masks["a"];
        for(unsigned site=0;site<24;++site) {
            auto mask=std::uint64_t{1}<<(site%states);
            if(ambiguous&&site%5==0) mask=(std::uint64_t{1}<<states)-1;
            else if(ambiguous&&site%7==0) mask=3;
            row.push_back(mask);
        }
        const auto substitution=aioi::make_substitution(aioi::parse_model(aa?"LG+G4+I":"GTR+G4+I",datatype),datatype);
        const auto expected=aioi::reference_sequence_log_likelihood(tree,aioi::compress_patterns(alignment),substitution);
        aioi::SequenceLikelihood likelihood(alignment,substitution);
        close(likelihood.evaluate(tree),expected);
        likelihood.release_workspace();close(likelihood.evaluate(tree),expected);
        likelihood.set_substitution(substitution);close(likelihood.evaluate(tree),expected);
    }
}
void subset_root_checks() {
    const auto full=aioi::parse_newick("(((a:0.1,b:0.2):0.3,(c:0.4,d:0.5):0.6):0.2,((e:0.2,f:0.3):0.4,(g:0.5,h:0.6):0.7):0.3);",false);
    for(bool aa:{false,true}) for(unsigned kind:{0U,1U,2U}) {
        const auto datatype=aa?aioi::Datatype::aa:aioi::Datatype::dna;
        const unsigned states=aa?20U:4U;
        aioi::Alignment alignment;alignment.datatype=datatype;alignment.sites=alignment.columns=24;
        for(unsigned tip=0;tip<8;++tip) {
            auto& row=alignment.masks[std::string(1,static_cast<char>('a'+tip))];
            for(unsigned site=0;site<24;++site) {
                auto mask=std::uint64_t{1}<<((site+tip)%states);
                if(kind==2||(kind==1&&tip%2)) {
                    if(site%5==0) mask=(std::uint64_t{1}<<states)-1;
                    else if(site%7==0) mask=3;
                }
                row.push_back(mask);
            }
        }
        const auto substitution=aioi::make_substitution(aioi::parse_model(aa?"LG+G4+I":"GTR+G4+I",datatype),datatype);
        const auto patterns=aioi::compress_patterns(alignment);
        const auto expected_full=aioi::reference_sequence_log_likelihood(full,patterns,substitution);
        aioi::SequenceLikelihood likelihood(alignment,substitution);
        close(likelihood.evaluate(full),expected_full);
        for(const std::string name:{"a","h"}) {
            const auto subset=aioi::parse_newick(name+";",false);
            const auto expected_subset=aioi::reference_sequence_log_likelihood(subset,patterns,substitution);
            close(likelihood.evaluate(subset),expected_subset);
            close(likelihood.evaluate(full),expected_full);
            auto retained=full;
            for(aioi::NodeId id=0;id<retained.nodes.size();++id)
                if(retained.nodes[id].leaf()&&retained.nodes[id].label==name) retained.root=id;
            close(likelihood.evaluate(retained),expected_subset);
            close(likelihood.evaluate(full),expected_full);
            likelihood.set_substitution(substitution);
            close(likelihood.evaluate(retained),expected_subset);
            close(likelihood.evaluate(full),expected_full);
            likelihood.release_workspace();close(likelihood.evaluate(retained),expected_subset);
            close(likelihood.evaluate(full),expected_full);
        }
    }
}
}
int main(int argc,char** argv) {try {
    const bool legacy_numerical_oom=argc==2&&std::string(argv[1])=="--legacy-numerical-errors";
    if(argc==2&&std::string(argv[1])=="--subset-root-only") {
        subset_root_checks();std::cout<<checks<<" subset/root-switch checks against independent pruning\n";return 0;
    }
    single_tip_checks();
    if(argc==2&&std::string(argv[1])=="--single-tip-only") {
        std::cout<<checks<<" singleton-root checks against independent pruning\n";
        return 0;
    }
    subset_root_checks();
    std::size_t injected=0;
    const auto tree=aioi::parse_newick("((a:0.1,b:0.2):0.3,(c:0.4,d:0.5):0.6);",false);
    const auto edge=tree.nodes[tree.root].children[0];
    for(bool aa:{false,true}) for(unsigned kind:{0U,1U,2U}) {
        const auto datatype=aa?aioi::Datatype::aa:aioi::Datatype::dna;
        aioi::Alignment alignment;alignment.datatype=datatype;alignment.sites=alignment.columns=24;
        const unsigned states=aa?20U:4U;
        for(unsigned tip=0;tip<4;++tip) {
            auto& row=alignment.masks[std::string(1,static_cast<char>('a'+tip))];
            for(unsigned site=0;site<24;++site) {
                auto mask=std::uint64_t{1}<<((site+tip)%states);
                if(kind==2||(kind==1&&tip%2)) {
                    if(site%5==0) mask=(std::uint64_t{1}<<states)-1;
                    else if(site%7==0) mask|=std::uint64_t{1}<<((site+tip+1)%states);
                }
                row.push_back(mask);
            }
        }
        auto substitution=aioi::make_substitution(aioi::parse_model(aa?"LG+G4+I":"GTR+G4+I",datatype),datatype);
        const auto patterns=aioi::compress_patterns(alignment);
        const auto expected=aioi::reference_sequence_log_likelihood(tree,patterns,substitution);
        aioi::SequenceLikelihood likelihood(alignment,substitution);
        close(likelihood.evaluate(tree),expected);
        auto changed=tree;changed.nodes[edge].length=0;
        close(likelihood.evaluate(changed),aioi::reference_sequence_log_likelihood(changed,patterns,substitution));
        likelihood.set_substitution(substitution);close(likelihood.evaluate(tree),expected);
        for(long failure=0;failure<160;++failure) {
            likelihood.release_workspace();fail_after=failure;
            try {likelihood.evaluate(tree);} catch(const std::bad_alloc&) {++injected;}
            catch(const aioi::Error& error) {
                const auto expected_code=legacy_numerical_oom?aioi::ExitCode::numerical:aioi::ExitCode::resource;
                if(error.code()!=expected_code||!std::string(error.what()).ends_with(": -2")) throw;
                ++injected;
            }
            fail_after=-1;close(likelihood.evaluate(tree),expected);
            close(likelihood.edge_likelihood(tree,edge).evaluate(*tree.nodes[edge].length),expected);
        }
        alignment.masks.begin()->second[0]=0;
        aioi::SequenceLikelihood empty(alignment,substitution);
        close(empty.edge_likelihood(tree,edge).evaluate(*tree.nodes[edge].length),-std::numeric_limits<double>::infinity());
    }
    if(injected<10) throw std::runtime_error("Backend recreation faults were not covered");
    std::cout<<checks<<" compact/mixed/ambiguous checks; "<<injected<<" backend recreation faults recovered\n";
} catch(const std::exception& e) {fail_after=-1;std::cerr<<e.what()<<'\n';return 1;}}
