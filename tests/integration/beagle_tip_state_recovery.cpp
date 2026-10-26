// Darwin integration: fail the real C allocation inside the next public
// beagleSetTipStates call, after SequenceLikelihood creates its instance.
#include "aioi/error.hpp"
#include "aioi/likelihood.hpp"
#include <cmath>
#include <cstddef>
#include <dlfcn.h>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <string>

namespace {
using Arm=void(*)() noexcept;
using Disarm=unsigned(*)() noexcept;
using FailureSize=std::size_t(*)() noexcept;
void require(bool ok,const char* message) {if(!ok) throw std::runtime_error(message);}
void close(double actual,double expected) {
    require(std::isfinite(actual)&&std::isfinite(expected)&&std::abs(actual-expected)<1e-8,
        "Sequence likelihood did not recover after compact-tip OOM");
}
}
int main() {try {
    const auto arm=reinterpret_cast<Arm>(dlsym(RTLD_DEFAULT,"aioi_test_beagle_allocator_arm_tip_states"));
    const auto disarm=reinterpret_cast<Disarm>(dlsym(RTLD_DEFAULT,"aioi_test_beagle_allocator_disarm"));
    const auto failure_size=reinterpret_cast<FailureSize>(dlsym(RTLD_DEFAULT,"aioi_test_beagle_allocator_failure_size"));
    require(arm&&disarm&&failure_size,"Darwin BEAGLE allocator interposer was not loaded");
    const auto tree=aioi::parse_newick("((a:0.1,b:0.2):0.3,(c:0.4,d:0.5):0.6);",false);
    std::size_t faults=0;
    for(bool aa:{false,true}) {
        const auto datatype=aa?aioi::Datatype::aa:aioi::Datatype::dna;
        const unsigned states=aa?20U:4U;
        aioi::Alignment alignment;alignment.datatype=datatype;alignment.sites=alignment.columns=32;
        for(unsigned tip=0;tip<4;++tip) {
            auto& row=alignment.masks[std::string(1,static_cast<char>('a'+tip))];
            for(unsigned site=0;site<32;++site)
                row.push_back(tip==3?(std::uint64_t{1}<<states)-1:std::uint64_t{1}<<((site+tip)%states));
        }
        const auto model=aioi::make_substitution(aioi::parse_model(aa?"LG+G4+I":"GTR+G4+I",datatype),datatype);
        const auto patterns=aioi::compress_patterns(alignment);
        const double expected=aioi::reference_sequence_log_likelihood(tree,patterns,model);
        for(bool reconstruct:{false,true}) {
            std::unique_ptr<aioi::SequenceLikelihood> likelihood;
            if(!reconstruct) {
                likelihood=std::make_unique<aioi::SequenceLikelihood>(alignment,model);
                close(likelihood->evaluate(tree),expected);
                likelihood->release_workspace();
            }
            bool caught=false;
            arm();
            try {
                if(reconstruct) likelihood=std::make_unique<aioi::SequenceLikelihood>(alignment,model);
                else (void)likelihood->evaluate(tree);
            } catch(const aioi::Error& error) {
                const auto count=disarm();
                const auto bytes=failure_size();
                require(count==1,"Sequence fault did not consume exactly one C allocation");
                require(bytes==sizeof(int)*patterns.masks.size(),"Sequence fault missed the tip-state allocation");
                require(error.code()==aioi::ExitCode::resource,"BEAGLE OOM did not become resource exit 5");
                require(std::string(error.what()).find("tip states")!=std::string::npos,
                    "An unrelated operation raised the observed resource error");
                caught=true;++faults;
            } catch(...) {disarm();throw;}
            if(!caught) {disarm();throw std::runtime_error("Expected compact-tip resource error was absent");}
            if(reconstruct) likelihood=std::make_unique<aioi::SequenceLikelihood>(alignment,model);
            close(likelihood->evaluate(tree),expected);
            const auto edge=tree.nodes[tree.root].children[0];
            close(likelihood->edge_likelihood(tree,edge).evaluate(*tree.nodes[edge].length),expected);
            likelihood->release_workspace();
            close(likelihood->evaluate(tree),expected);
        }
    }
    require(faults==4,"The registered DNA/AA construction/recreation faults were not covered");
    std::cout<<faults<<" targeted C allocator faults returned resource 5; sequence/edge/recreation recovered\n";
} catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 1;}}
