#include "aioi/likelihood.hpp"
#include "aioi/error.hpp"
#include <atomic>
#include <cstdlib>
#include <iostream>
#include <new>
#include <stdexcept>

namespace {std::atomic<long> fail_after{-1},allocations{0},fault_events{0};}
void* operator new(std::size_t n) {
    ++allocations;
    if(fail_after.load()>=0&&fail_after.fetch_sub(1)==0) {++fault_events;fail_after=-1;throw std::bad_alloc();}
    if(void* p=std::malloc(n?n:1)) return p;throw std::bad_alloc();
}
void* operator new[](std::size_t n) {return ::operator new(n);}
void operator delete(void* p) noexcept {std::free(p);}
void operator delete[](void* p) noexcept {std::free(p);}
void operator delete(void* p,std::size_t) noexcept {std::free(p);}
void operator delete[](void* p,std::size_t) noexcept {std::free(p);}
int main() {try {
    const auto tree=aioi::parse_newick("((a:.1,b:.2):.3,(c:.4,d:.5):.6);",false);
    aioi::Alignment alignment;alignment.datatype=aioi::Datatype::aa;alignment.sites=9;
    std::size_t taxon=0;
    for(const auto* name:{"a","b","c","d"}) {
        auto& row=alignment.masks[name];
        for(std::size_t site=0;site<alignment.sites;++site) row.push_back(std::uint64_t{1}<<((site*(taxon+1)+taxon)%20));
        ++taxon;
    }
    const auto substitution=aioi::make_substitution(aioi::parse_model("LG+G4+I",alignment.datatype),alignment.datatype);
    aioi::SequenceLikelihood full(alignment,substitution);const double expected=full.evaluate(tree);
    const auto edge=tree.nodes[tree.root].children[0];const auto profile=full.edge_likelihood(tree,edge);
    std::size_t recovered=0,propagated=0,controls=0;
    for(bool edge_work:{false,true}) {
        aioi::SequenceLikelihood probe(alignment,substitution,true,false,2);probe.evaluate(tree);
        const auto before=allocations.load();
        if(edge_work) (void)probe.edge_likelihood(tree,edge);else (void)probe.evaluate(tree);
        const auto count=allocations.load()-before;
        probe.release_workspace();
        // The BEAGLE instance registry can reuse storage after the probe.
        // Sweep past its observed allocation stream and distinguish actual
        // injected faults from successful control positions beyond its end.
        for(long failure=0;failure<count+8;++failure) {
            aioi::SequenceLikelihood stream(alignment,substitution,true,false,2);stream.evaluate(tree);
            const auto events=fault_events.load();fail_after=failure;bool caught=false;
            try {if(edge_work) (void)stream.edge_likelihood(tree,edge);else (void)stream.evaluate(tree);}
            catch(const std::bad_alloc&) {caught=true;}
            catch(const aioi::Error& error) {if(error.code()!=aioi::ExitCode::resource&&error.code()!=aioi::ExitCode::numerical) throw;caught=true;}
            fail_after=-1;
            const bool fired=fault_events.load()==events+1;
            if(fault_events.load()>events+1||(caught&&!fired)) throw std::runtime_error("Invalid allocation-fault accounting");
            if(caught) ++propagated;
            if(stream.evaluate(tree)!=expected) throw std::runtime_error("Root score corrupted after block allocation failure");
            const auto after=stream.edge_likelihood(tree,edge);
            if(after.derivatives(.2)!=profile.derivatives(.2)) throw std::runtime_error("Edge profile corrupted after allocation failure");
            stream.release_workspace();if(stream.evaluate(tree)!=expected) throw std::runtime_error("Workspace release recovery failed");
            if(fired) ++recovered;else ++controls;
        }
    }
    if(!recovered||!propagated) throw std::runtime_error("Allocation faults were not exercised");
    std::cout<<recovered<<" block/root/edge allocation faults recovered with exact scores; "<<propagated<<" propagated exceptions, "<<recovered-propagated<<" internally handled; "<<controls<<" non-fault controls\n";
}catch(const std::exception& error) {fail_after=-1;std::cerr<<error.what()<<'\n';return 1;}}
