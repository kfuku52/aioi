#include "aioi/likelihood.hpp"
#include <atomic>
#include <cmath>
#include <cstdlib>
#include <iostream>
#include <new>
#include <stdexcept>

namespace { std::atomic<long> fail_after{-1}; }
void* operator new(std::size_t size) {
    if(fail_after.load()>=0&&fail_after.fetch_sub(1)==0) {fail_after=-1;throw std::bad_alloc();}
    if(auto* value=std::malloc(size?size:1)) return value;
    throw std::bad_alloc();
}
void* operator new[](std::size_t size) {return ::operator new(size);}
void operator delete(void* value) noexcept {std::free(value);}
void operator delete[](void* value) noexcept {std::free(value);}
void operator delete(void* value,std::size_t) noexcept {std::free(value);}
void operator delete[](void* value,std::size_t) noexcept {std::free(value);}

int main() {
    std::size_t injected=0,checks=0,mismatches=0;
    try {
        const auto tree=aioi::parse_newick("(((a:0.1,b:0.2):0.1,(c:0.3,d:0.4):0.05):0.07,((e:0.1,f:0.2):0.3,(g:0.4,h:0.1):0.2):0.1);",false);
        auto changed=tree;
        for(auto id:aioi::postorder(changed)) if(id!=changed.root) changed.nodes[id].length=.17+.03*static_cast<double>(id);
        std::swap(changed.nodes[changed.nodes[changed.root].children[0]].children[0],
                  changed.nodes[changed.nodes[changed.root].children[1]].children[0]);
        for(auto& node:changed.nodes) for(auto child:node.children) changed.nodes[child].parent=&node-changed.nodes.data();
        for(const std::string name:{"GTR+G4+I","LG+G4+I"}) {
            const bool aa=name.starts_with("LG");const auto datatype=aa?aioi::Datatype::aa:aioi::Datatype::dna;
            std::string fasta;const std::string alphabet=aa?"ARNDCQEGHILKMFPSTWYV":"ACGT";
            for(unsigned taxon=0;taxon<8;++taxon) {
                fasta+='>';fasta+=static_cast<char>('a'+taxon);fasta+='\n';
                for(unsigned site=0;site<(aa?160u:64u);++site) {
                    // More than64 global patterns with repeated descendant
                    // patterns exercises repeat-map allocation failure/retry.
                    const auto code=aa?(taxon<4?(site%5+taxon)%20:taxon%2?site/20:site%20):(site*7+taxon*(site%3))%alphabet.size();
                    fasta+=alphabet[code];
                }
                fasta+='\n';
            }
            const auto alignment=aioi::parse_fasta(fasta,aa?"aa":"dna");
            aioi::SubstitutionParameters parameters;parameters.gamma_shape=.45;parameters.invariant_fraction=.2;
            const auto substitution=aioi::make_substitution(aioi::parse_model(name,datatype),datatype,parameters);
            aioi::SequenceLikelihood reference(alignment,substitution);
            const double expected_old=reference.evaluate(tree),expected_new=reference.evaluate(changed);
            const auto edge=changed.nodes[changed.root].children[0];
            for(bool preparation:{false,true}) for(long failure=0;failure<160;++failure) {
                aioi::SequenceLikelihood likelihood(alignment,substitution);
                likelihood.evaluate(tree);likelihood.edge_likelihood(tree,edge);
                fail_after=failure;bool failed=false;
                try {
                    if(preparation) likelihood.edge_likelihood(changed,edge);
                    else likelihood.evaluate(changed);
                } catch(const std::bad_alloc&) {failed=true;}
                fail_after=-1;
                if(!failed) continue;
                ++injected;
                // Retry the interrupted tree first: returning to the old tree
                // alone can hide keys committed before partials were updated.
                const auto actual=likelihood.evaluate(changed);
                const auto profile=likelihood.edge_likelihood(changed,edge);
                const auto profiled=profile.evaluate(changed.nodes[edge].length.value());
                const auto restored=likelihood.evaluate(tree);
                ++checks;
                if(!std::isfinite(actual)||!std::isfinite(profiled)||!std::isfinite(restored)||std::abs(actual-expected_new)>1e-8||std::abs(profiled-expected_new)>1e-8||std::abs(restored-expected_old)>1e-8) {
                    ++mismatches;
                    std::cerr<<name<<" preparation="<<preparation<<" failure="<<failure<<" error="<<actual-expected_new<<'\n';
                }
            }
        }
        std::cout<<"Injected failures="<<injected<<"; retry checks="<<checks<<"; incorrect recoveries="<<mismatches<<'\n';
        return mismatches||injected<20?1:0;
    } catch(const std::exception& e) {fail_after=-1;std::cerr<<e.what()<<'\n';return 1;}
}
