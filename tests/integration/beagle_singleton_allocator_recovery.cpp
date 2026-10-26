// Darwin regression: fail the C allocation of a lazy partial buffer for a
// compact tip used as a leaf root, then recover both leaf/full cache paths.
#include "aioi/error.hpp"
#include "aioi/likelihood.hpp"
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <dlfcn.h>
#include <iostream>
#include <stdexcept>
#include <string>

namespace {
using Arm=void(*)() noexcept;
using Disarm=unsigned(*)() noexcept;
using FailureSize=std::size_t(*)() noexcept;
void require(bool ok,const char* message) {if(!ok) throw std::runtime_error(message);}
void close(double actual,double expected) {
    require(std::isfinite(actual)&&std::isfinite(expected)&&std::abs(actual-expected)<1e-8,
        "Lazy singleton-root recovery differs from independent pruning");
}
}

int main() {try {
    const auto arm=reinterpret_cast<Arm>(dlsym(RTLD_DEFAULT,"aioi_test_beagle_allocator_arm_tip_partials"));
    const auto disarm=reinterpret_cast<Disarm>(dlsym(RTLD_DEFAULT,"aioi_test_beagle_allocator_disarm"));
    const auto failure_size=reinterpret_cast<FailureSize>(dlsym(RTLD_DEFAULT,"aioi_test_beagle_allocator_failure_size"));
    require(arm&&disarm&&failure_size,"Darwin tip-partials allocator interposer was not loaded");
    const auto full=aioi::parse_newick("((a:0.1,b:0.2):0.3,(c:0.4,d:0.5):0.6);",false);
    auto singleton=full;
    for(aioi::NodeId id=0;id<singleton.nodes.size();++id)
        if(singleton.nodes[id].leaf()&&singleton.nodes[id].label=="a") singleton.root=id;
    require(singleton.root!=full.root&&singleton.nodes[singleton.root].leaf(),
        "Singleton fixture did not retain a nonzero leaf root in the full node array");

    std::size_t faults=0,checks=0;
    for(bool aa:{false,true}) for(bool mixed:{false,true}) for(bool cached:{false,true})
    for(bool full_first:{false,true}) {
        const auto datatype=aa?aioi::Datatype::aa:aioi::Datatype::dna;
        const unsigned states=aa?20U:4U;
        aioi::Alignment alignment;alignment.datatype=datatype;alignment.sites=alignment.columns=24;
        for(unsigned tip=0;tip<4;++tip) {
            auto& row=alignment.masks[std::string(1,static_cast<char>('a'+tip))];
            for(unsigned site=0;site<24;++site) {
                auto mask=std::uint64_t{1}<<((site+tip)%states);
                if(mixed&&tip==3&&site%3==0) mask=(std::uint64_t{1}<<states)-1;
                row.push_back(mask);
            }
        }
        const auto patterns=aioi::compress_patterns(alignment);
        aioi::SubstitutionParameters initial;
        initial.gamma_shape=.45;initial.invariant_fraction=.2;
        if(!aa) initial.frequencies={.17,.23,.29,.31};
        const auto spec=aioi::parse_model(aa?"LG+G4+I":"GTR+G4+I",datatype);
        auto model=aioi::make_substitution(spec,datatype,initial);
        aioi::SequenceLikelihood likelihood(alignment,model,cached);
        auto verify=[&](const aioi::Tree& tree) {
            close(likelihood.evaluate(tree),aioi::reference_sequence_log_likelihood(tree,patterns,model));
            ++checks;
        };
        verify(full);
        // Arm at the API entry, after all setup. The compact 'a' tip has not
        // needed a partial buffer until this leaf-root evaluation.
        bool caught=false;
        arm();
        try {(void)likelihood.evaluate(singleton);}
        catch(const aioi::Error& error) {
            const auto count=disarm();
            const auto bytes=failure_size();
            require(count==1,"The singleton-root C allocation fault was not consumed exactly once");
            const auto expected_bytes=sizeof(double)*patterns.masks.size()*states*model.rates.size();
            require(bytes==expected_bytes,"The singleton-root fault missed its partial-buffer allocation");
            require(error.code()==aioi::ExitCode::resource,"Singleton-root OOM did not become resource exit 5");
            require(std::string(error.what()).find("root tip partials")!=std::string::npos,
                "The singleton-root resource failure came from an unrelated operation");
            caught=true;++faults;
        } catch(...) {disarm();throw;}
        if(!caught) {disarm();throw std::runtime_error("Expected singleton-root allocation error was absent");}
        if(full_first) {verify(full);verify(singleton);}
        else {verify(singleton);verify(full);}
        verify(singleton);verify(full);

        auto updated=initial;updated.gamma_shape=.9;updated.invariant_fraction=.1;
        if(!aa) updated.frequencies={.31,.29,.23,.17};
        model=aioi::make_substitution(spec,datatype,updated);
        likelihood.set_substitution(model);
        verify(singleton);verify(full);verify(singleton);verify(full);
        likelihood.release_workspace();
        verify(full);verify(singleton);verify(full);
    }
    require(faults==16,"The registered DNA/AA, clean/mixed, cache and retry-order cells were not covered");
    std::cout<<faults<<" lazy singleton-root C allocator faults returned resource 5; "
        <<checks<<" leaf/full/model/recreation oracle checks passed\n";
} catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 1;}}
