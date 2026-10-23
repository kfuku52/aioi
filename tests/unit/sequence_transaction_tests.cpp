#include "aioi/likelihood.hpp"
#include <atomic>
#include <cmath>
#include <cstdlib>
#include <iostream>
#include <new>
#include <stdexcept>
#include <string>
#include <utility>

namespace {
std::atomic<long> fail_after{-1};
}

void* operator new(std::size_t size) {
    if(fail_after.load()>=0&&fail_after.fetch_sub(1)==0) throw std::bad_alloc();
    if(auto* result=std::malloc(size?size:1)) return result;
    throw std::bad_alloc();
}
void* operator new[](std::size_t size) {return ::operator new(size);}
void operator delete(void* value) noexcept {std::free(value);}
void operator delete[](void* value) noexcept {std::free(value);}
void operator delete(void* value,std::size_t) noexcept {std::free(value);}
void operator delete[](void* value,std::size_t) noexcept {std::free(value);}

namespace {
void close(double actual,double expected) {
    if(!std::isfinite(actual)||!std::isfinite(expected)||std::abs(actual-expected)>1e-9)
        throw std::runtime_error("Interrupted sequence update left stale cached likelihoods");
}

void run() {
    const auto original=aioi::parse_newick("(((a:0.1,b:0.2):0.1,(c:0.3,d:0.4):0.05):0.07,((e:0.1,f:0.2):0.3,(g:0.4,h:0.1):0.2):0.1);",false);
    auto changed=original;
    for(auto id:aioi::postorder(changed)) if(id!=changed.root) changed.nodes[id].length=.07+.01*static_cast<double>(id);
    std::swap(changed.nodes[changed.nodes[changed.root].children[0]].children[0],
              changed.nodes[changed.nodes[changed.root].children[1]].children[0]);
    for(aioi::NodeId id=0;id<changed.nodes.size();++id)
        for(auto child:changed.nodes[id].children) changed.nodes[child].parent=id;
    std::string fasta;
    const std::string alphabet="ACGTRYSWKMBDHVN";
    for(unsigned tip=0;tip<8;++tip) {
        fasta+='>';fasta+=static_cast<char>('a'+tip);fasta+='\n';
        for(unsigned site=0;site<64;++site) fasta+=alphabet[(site*7+tip*(site%5+1))%alphabet.size()];
        fasta+='\n';
    }
    const auto alignment=aioi::parse_fasta(fasta,"dna");
    const auto patterns=aioi::compress_patterns(alignment);
    std::size_t injected=0;
    for(const std::string name:{"JC","GTR+G4+I","HKY+G8+I"}) {
        aioi::SubstitutionParameters parameters;
        parameters.gamma_shape=.45;parameters.invariant_fraction=.2;
        parameters.frequencies={.17,.23,.29,.31};
        const auto substitution=aioi::make_substitution(aioi::parse_model(name,aioi::Datatype::dna),aioi::Datatype::dna,parameters);
        const double old_score=aioi::reference_sequence_log_likelihood(original,patterns,substitution);
        const double new_score=aioi::reference_sequence_log_likelihood(changed,patterns,substitution);
        const auto edge=changed.nodes[changed.root].children[0];
        for(bool native_preparation:{false,true}) for(long failure=0;failure<192;++failure) {
            aioi::SequenceLikelihood likelihood(alignment,substitution);
            close(likelihood.evaluate(original),old_score);
            likelihood.edge_likelihood(original,edge);
            bool caught=false;
            fail_after=failure;
            try {
                if(native_preparation) likelihood.edge_likelihood(changed,edge);
                else likelihood.evaluate(changed);
            } catch(const std::bad_alloc&) {caught=true;}
            fail_after=-1;
            if(!caught) continue;
            ++injected;
            // Retry the interrupted input before rollback: rollback alone can
            // hide a token published before its BEAGLE partial was updated.
            try {
                close(likelihood.evaluate(changed),new_score);
                const auto profile=likelihood.edge_likelihood(changed,edge);
                close(profile.evaluate(changed.nodes[edge].length.value()),new_score);
                close(likelihood.evaluate(original),old_score);
                close(likelihood.evaluate(changed),new_score);
            } catch(const std::exception& error) {
                throw std::runtime_error(name+" preparation="+std::to_string(native_preparation)+
                    " allocation="+std::to_string(failure)+": "+error.what());
            }
        }
    }
    if(injected<20) throw std::runtime_error("Allocation fault coverage did not execute");
    std::cout<<injected<<" interrupted updates recovered against independent pruning\n";
}
}

int main() {
    try {run();return 0;}
    catch(const std::exception& error) {fail_after=-1;std::cerr<<error.what()<<'\n';return 1;}
}
