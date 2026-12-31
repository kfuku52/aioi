#include "aioi/memory.hpp"
#include "../../src/cli/analysis_sampling.hpp"
#include "../../src/numerics/workspace_memory.hpp"
#include "aioi/detail/support_memory.hpp"
#include "aioi/likelihood.hpp"
#include "aioi/reconciliation.hpp"
#include "aioi/search.hpp"
#include "aioi/error.hpp"
#include <array>
#include <cmath>
#include <iostream>
#include <limits>
#include <sstream>
#include <stdexcept>
#if defined(__linux__) || defined(__APPLE__)
#include <cerrno>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>
#endif

void expect(bool value,const char* message) {if(!value) throw std::runtime_error(message);}
void check_peak_field() {
    const auto parse=[](const std::string& text) {
        std::istringstream status(text);
        return aioi::detail::linux_peak_bytes(status);
    };
    expect(parse("Name:\tVmHWM:\nVmPeak:\t80000 kB\nVmHWM:\t  1340 kB\nVmRSS:\t900 kB\n")==1340*1024,
           "Wrong Linux peak field or units");
    expect(parse("VmHWM: 7\tkB  \n")==7168,"VmHWM whitespace");
    for(const auto* field:{"","VmRSS: 42 kB","VmHWM:","VmHWM: 0 kB","VmHWM: -1 kB","VmHWM: 2.5 kB",
                           "VmHWM: 42","VmHWM: 42 MB","VmHWM: 42kB","VmHWM: 42 kB extra",
                           "VmHWM: 18446744073709551616 kB"})
        expect(!parse(field),"Invalid or missing VmHWM prevented fallback");
    const auto max=std::numeric_limits<std::size_t>::max()/1024;
    expect(parse("VmHWM: "+std::to_string(max)+" kB")==max*1024 &&
           !parse("VmHWM: "+std::to_string(max+1)+" kB"),"VmHWM byte conversion overflow");
}
#if defined(__linux__) || defined(__APPLE__)
void* touch_pages(std::size_t bytes) {
    auto* pages=mmap(nullptr,bytes,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    expect(pages!=MAP_FAILED,"Cannot map peak RSS fixture");
    for(std::size_t i=0;i<bytes;i+=4096) static_cast<volatile char*>(pages)[i]=1;
    return pages;
}
std::size_t startup_overhead() {
#ifdef AIOI_TEST_SANITIZERS
    constexpr std::size_t MiB=1024*1024;
    const auto rss=aioi::process_resident_bytes().value();
    expect(rss>0 && rss<=256*MiB,"Unexpected instrumented startup RSS");
    return rss>12*MiB?rss-12*MiB:0;
#else
    return 0;
#endif
}
void check_exec_peak(std::size_t launcher_rss) {
    // Cold and warm launches can differ. Measure current RSS in this
    // address space, never the high-water mark that we are testing.
    const auto limit=40*1024*1024+startup_overhead();
    expect(launcher_rss>limit,"Launcher mapping did not exceed the child's budget");
    aioi::MemoryPlan plan;
    plan.limit=limit;
    aioi::MemoryBudget budget(plan);
    expect(aioi::process_peak_bytes()>0,"Missing peak after exec");
    budget.check_peak(); // The launcher's resident pages must not count.
    const auto bytes=48*1024*1024;
    auto* pages=touch_pages(bytes);
    expect(aioi::process_resident_bytes().value_or(0)>limit,"Child mapping did not exceed the budget");
    expect(munmap(pages,bytes)==0,"Cannot release peak RSS fixture");
    budget.check();
    expect(aioi::process_peak_bytes()>limit,"Lost the executable's own peak after munmap");
    try {budget.check_peak();}
    catch(const aioi::Error& e) {
        if(e.code()==aioi::ExitCode::resource && std::string_view(e.what())=="Observed process peak exceeded memory-limit") return;
        throw;
    }
    throw std::runtime_error("Peak budget accepted the released mapping");
}
void launch_peak_test(const char* executable) {
    constexpr std::size_t MiB=1024*1024;
    // Linux can carry the fork-time RSS through exec in ru_maxrss.
    // Back the startup adjustment with anonymous pages as file-backed
    // pages of the launcher need not remain resident across fork.
    const auto bytes=64*MiB+startup_overhead();
    auto* pages=touch_pages(bytes);
    const auto argument=std::to_string(aioi::process_resident_bytes().value());
    const auto child=fork();
    if(child==0) {
        execl(executable,"aioi_memory_budget_tests","--exec-peak",argument.c_str(),static_cast<char*>(nullptr));
        _exit(127);
    }
    expect(munmap(pages,bytes)==0 && child>0,"Cannot fork peak RSS fixture");
    int status=0;
    pid_t result;
    do {result=waitpid(child,&status,0);} while(result<0 && errno==EINTR);
    expect(result==child && WIFEXITED(status) && WEXITSTATUS(status)==0,"Peak RSS check after fork/exec failed");
}
#endif
aioi::Alignment alignment(bool aa) {
    aioi::Alignment a;a.datatype=aa?aioi::Datatype::aa:aioi::Datatype::dna;a.sites=43;
    std::size_t taxon=0;
    for(const auto* label:{"a","b","c","d"}) {
        auto& row=a.masks[label];
        for(std::size_t site=0;site<a.sites;++site) {
            const auto pattern=site%17;
            auto value=std::uint64_t{1}<<((pattern*(taxon+3)+taxon)% (aa?20:4));
            if(pattern==4) value=aa?((std::uint64_t{1}<<20)-1):15;
            if(pattern==7&&taxon==2) value|=std::uint64_t{1}<<1;
            row.push_back(value);
        }
        ++taxon;
    }
    return a;
}
int main(int argc,char** argv) {try {
#if defined(__linux__) || defined(__APPLE__)
    if(argc==3 && std::string_view(argv[1])=="--exec-peak") {check_exec_peak(aioi::parse_memory_size(argv[2]));return 0;}
#ifdef __linux__
    launch_peak_test("/proc/self/exe");
#else
    launch_peak_test(argv[0]);
#endif
#endif
    check_peak_field();
    constexpr std::size_t MiB=1024*1024,GiB=1024*MiB;
    {
        aioi::AnalysisOptions options;
        options.memory_limit=96*MiB;
        using aioi::detail::AnalysisSampling;
        expect(!AnalysisSampling(options,true).enabled(),"Budget alone requested sampling");
        options.supported_events=aioi::SupportedEvents::dtx;
        expect(AnalysisSampling(options,true).enabled(),"Native dtx request ignored without CLI arguments");
        options.supported_events=aioi::SupportedEvents::dx;
        options.mix_loss_roots=false;
        expect(AnalysisSampling(options,true).required(),"Native fixed-root request ignored");
        options.mix_loss_roots=true;
        options.loss_support_draws=4;
        expect(AnalysisSampling(options,true).required(),"Native draw count ignored");
    }
    expect(aioi::parse_memory_size("64GiB")==64*GiB,"GiB parsing");
    expect(aioi::parse_memory_size("7MiB")==7*MiB&&aioi::parse_memory_size("512")==512,"Byte parsing");
    for(const auto* value:{"0","0GiB","-1GiB","1.5GiB","2GB","nan","18446744073709551615TiB"}) {
        bool failed=false;try {(void)aioi::parse_memory_size(value);}catch(const aioi::Error& e) {failed=e.code()==aioi::ExitCode::input;}
        expect(failed,"Malformed memory size accepted");
    }
    {
        const auto max=std::numeric_limits<std::size_t>::max();
        for(unsigned op=0;op<3;++op) {
            bool rejected=false;
            try {
                aioi::MemoryPlan plan;
                plan.limit=max;
                plan.safety=1;
                aioi::MemoryBudget budget(plan);
                if(op==0) budget.admit_support(max-1,1);
                if(op==1) (void)aioi::detail::support_mul(max/2+1,2);
                if(op==2) (void)aioi::detail::support_add(max,1);
            } catch(const aioi::Error& e) {rejected=e.code()==aioi::ExitCode::resource;}
            expect(rejected,"Sampling accounting overflow");
        }
    }
    {
        const auto species=aioi::parse_newick("(A,B);",true);
        const auto gene=aioi::parse_newick("(a,b);",false);
        aioi::MemoryPlan plan;
        plan.limit=std::max(aioi::process_peak_bytes(),aioi::process_resident_bytes().value_or(0))+128*MiB;
        plan.safety=16*MiB;
        aioi::MemoryBudget budget(plan);
        aioi::detail::SupportMemory workspace(species,gene,true);
        const auto headroom=plan.limit-budget.plan().support_peak;
        workspace.begin_root(gene,species.nodes.size(),.1);
        workspace.retain(headroom/2);
        workspace.draw(headroom/4);
        workspace.next_draw();
        workspace.draw(headroom/4);
        workspace.release_root();
        workspace.begin_root(gene,species.nodes.size(),.1);
        workspace.retain(headroom/4);
        bool rejected=false;
        try {workspace.retain(headroom/4);}
        catch(const aioi::Error& e) {rejected=e.code()==aioi::ExitCode::resource;}
        expect(rejected,"Report allocation forgot votes retained from a previous root");
    }
    aioi::MemoryRequest request;request.limit=64*GiB;request.resident=16*MiB;
    request.sequences=2000;request.patterns=5000;request.states=20;request.categories=5;request.species_nodes=1999;
    request.infer=request.optimize_branches=request.root_diagnostics=true;
    const auto large=aioi::plan_memory(request);
    expect(!large.streaming&&large.planned_peak<=request.limit&&large.auto_cache_enlarged,"64GiB AA plan");
    request.limit=32*GiB;const auto limited=aioi::plan_memory(request);
    expect(limited.streaming&&limited.block_patterns>0&&limited.block_patterns<5000&&limited.planned_peak<=request.limit,"32GiB AA streaming plan");
    request.root_ceiling=7*MiB;request.inside_ceiling=5*MiB;
    const auto explicit_caps=aioi::plan_memory(request);
    expect(explicit_caps.root_cache<=7*MiB&&explicit_caps.inside_cache<=5*MiB,"Manual ceilings overridden");
    request.limit=1;bool small=false;try {(void)aioi::plan_memory(request);}catch(const aioi::Error& e) {small=e.code()==aioi::ExitCode::resource;}
    expect(small,"Impossible budget did not fail");
    request.limit=64*GiB;request.sequences=std::numeric_limits<std::size_t>::max();bool overflow=false;
    try {(void)aioi::plan_memory(request);}catch(const aioi::Error& e) {overflow=e.code()==aioi::ExitCode::resource;}
    expect(overflow,"Estimate overflow accepted");
    {
        aioi::MemoryRequest extreme;extreme.limit=std::numeric_limits<std::size_t>::max();
        extreme.sequences=extreme.patterns=extreme.states=extreme.categories=extreme.species_nodes=1;
        extreme.root_diagnostics=true;extreme.root_ceiling=extreme.limit;extreme.inside_ceiling=0;
        const auto plan=aioi::plan_memory(extreme);
        expect(plan.planned_peak<=extreme.limit&&plan.inside_cache==0,"Large proportional cache allocation overflowed");
    }
    {
        aioi::Alignment a;a.datatype=aioi::Datatype::aa;a.sites=9;
        a.masks["a"]={1,2,4,1,2,4,7,7,7};
        auto tree=aioi::parse_newick("a;",false);
        const auto s=aioi::make_substitution(aioi::parse_model("LG+G4+I",a.datatype),a.datatype);
        aioi::SequenceLikelihood full(a,s),stream(a,s,true,false,1);
        for(int i=0;i<3;++i) expect(full.evaluate(tree)==stream.evaluate(tree),"Repeated single-tip streaming changed compact root data");
    }
    {
        aioi::MemoryRequest r;r.limit=48*MiB;r.resident=2*MiB;r.sequences=8;r.patterns=256;
        r.states=20;r.categories=5;r.species_nodes=15;r.infer=r.optimize_branches=r.root_diagnostics=true;
        const auto plan=aioi::plan_memory(r);
        expect(plan.streaming&&plan.block_patterns==128&&plan.planned_peak<=r.limit,"Unequal tail prevented workspace reuse");
        r.patterns=257;const auto prime=aioi::plan_memory(r);
        expect(prime.block_patterns>1&&prime.planned_peak<=r.limit,"Prime pattern count forced tiny blocks");
    }
    std::size_t checks=0;
    for(bool aa:{false,true}) {
        const auto a=alignment(aa);const auto patterns=aioi::compress_patterns(a);
        expect(aioi::count_sequence_patterns(a)==patterns.masks.size(),"Pattern count mismatch");
        expect(aioi::count_sequence_patterns(a,0)==patterns.masks.size(),"Hash collision changed pattern count");
        // The independent final verifier streams the fitted R4 model in
        // global pattern order, including repeated sites and ambiguous tips.
        const auto rate_model=aioi::parse_model(aa?"LG+R4":"GTR+R4",a.datatype);
        aioi::SubstitutionParameters fitted;
        fitted.free_rate_rates={0.03,0.47,1.13,3.7};
        fitted.free_rate_weights={0.39,0.13,0.41,0.07};
        const auto r4=aioi::make_substitution(rate_model,a.datatype,fitted);
        const auto verified_tree=aioi::parse_newick("((a:.01,b:.02):.03,(c:.04,d:.05):.06);",false);
        aioi::SequenceLikelihood independent(a,r4,false);
        const auto expected=independent.evaluate(verified_tree);
        for(std::size_t width:{1,2,4}) {
            aioi::SequenceLikelihood verifier(a,r4,false,false,width);
            expect(verifier.evaluate(verified_tree)==expected,"Independent R4 block verification changed the log likelihood");
        }
        for(const auto* name:aa?std::array<const char*,3>{"LG","LG+G4+I","WAG+G4"}:std::array<const char*,3>{"JC","HKY+G4+I","GTR+G4"}) {
            const auto model=aioi::parse_model(name,a.datatype);
            aioi::SubstitutionParameters parameters;parameters.gamma_shape=.7;parameters.invariant_fraction=.2;
            const auto substitution=aioi::make_substitution(model,a.datatype,parameters);
            for(bool incremental:{false,true}) for(std::size_t block:{1,2,7,1000}) {
                auto tree=aioi::parse_newick("((a:0.01,b:0.02):0.03,(c:0.04,d:0.05):0.06);",false);
                aioi::SequenceLikelihood full(a,substitution,incremental,true),stream(a,substitution,incremental,true,block);
                expect(full.evaluate(tree)==stream.evaluate(tree),"Streaming root sum changed returned bits");
                for(aioi::NodeId edge=0;edge<tree.nodes.size();++edge) if(edge!=tree.root) {
                    const auto left=full.edge_likelihood(tree,edge),right=stream.edge_likelihood(tree,edge);
                    expect(left.coefficients==right.coefficients&&left.inside==right.inside&&left.outside==right.outside&&left.log_scales==right.log_scales,"Blocked edge profile changed arithmetic");
                    for(double length:{0.,1e-12,.1,2.}) {
                        expect(left.evaluate(length)==right.evaluate(length),"Blocked edge likelihood mismatch");
                        expect(left.derivatives(length)==right.derivatives(length),"Blocked edge derivatives mismatch");
                        ++checks;
                    }
                }
                aioi::NniCandidates candidates(tree);
                while(candidates.next()) expect(full.evaluate(candidates.view())==stream.evaluate(candidates.view()),"Candidate streaming mismatch");
                parameters.gamma_shape=1.1;
                const auto changed=aioi::make_substitution(model,a.datatype,parameters);
                full.set_substitution(changed);stream.set_substitution(changed);
                expect(full.evaluate(tree)==stream.evaluate(tree),"Streaming model invalidation failed");
                stream.release_workspace();expect(full.evaluate(tree)==stream.evaluate(tree),"Streaming workspace release failed");
            }
        }
    }
    {
        auto plan=large;plan.limit=std::numeric_limits<std::size_t>::max();plan.block_patterns=2;plan.inside_cache=5*MiB;
        aioi::MemoryBudget scope(plan);expect(aioi::MemoryBudget::current()==&scope,"Budget scope missing");
        expect(aioi::RootCacheBudget::current_for(nullptr).bytes==plan.root_cache,"Unscoped root policy not enlarged");
        {aioi::RootCacheBudget explicit_root(nullptr,{MiB,64});expect(aioi::RootCacheBudget::current_for(nullptr).bytes==MiB,"Explicit root ceiling lost");}
        aioi::InsideCacheBudget manual({64*MiB,4096});expect(aioi::InsideCacheBudget::current().bytes==5*MiB,"Global budget not applied to nested cache");
        auto a=alignment(false);auto s=aioi::make_substitution(aioi::parse_model("JC",a.datatype),a.datatype);
        aioi::SequenceLikelihood sequence(a,s);expect(sequence.site_block_patterns()==2,"Analysis block policy not inherited");
    }
    expect(!aioi::MemoryBudget::current(),"Memory scope leaked");
    {
        const auto a=alignment(false);const auto s=aioi::make_substitution(aioi::parse_model("JC",a.datatype),a.datatype);
        const auto tree=aioi::parse_newick("((a:.1,c:.1):.1,(b:.1,d:.1):.1);",false);
        aioi::SequenceLikelihood full(a,s),blocked(a,s,true,false,2);
        aioi::SearchOptions options;options.max_rounds=3;options.max_evaluations=5000;options.root_search="all";
        const auto before=aioi::search_nni(tree,full,nullptr,0,options),after=aioi::search_nni(tree,blocked,nullptr,0,options);
        expect(before.evaluations==after.evaluations&&before.accepted_moves==after.accepted_moves&&before.branch_updates==after.branch_updates&&before.stop_reason==after.stop_reason&&before.trace==after.trace,"Streaming changed search decisions/work");
        expect(before.score.objective==after.score.objective&&aioi::canonical_newick(before.tree)==aioi::canonical_newick(after.tree),"Streaming changed inferred tree/score");
    }
    {
        // Exercise the >=1000-tip native root/edge sharing route as well as
        // the small BEAGLE route above, without allocating a huge alignment.
        aioi::Alignment a;a.datatype=aioi::Datatype::aa;a.sites=5;
        auto balanced=[&](auto&& self,std::size_t begin,std::size_t end)->std::string {
            if(end-begin==1) return "g"+std::to_string(begin)+":.1";
            const auto middle=begin+(end-begin)/2;
            return "("+self(self,begin,middle)+","+self(self,middle,end)+"):.1";
        };
        for(std::size_t tip=0;tip<1000;++tip) for(std::size_t site=0;site<a.sites;++site)
            a.masks["g"+std::to_string(tip)].push_back(std::uint64_t{1}<<((site*(tip+1)+tip)%20));
        const auto tree=aioi::parse_newick(balanced(balanced,0,1000)+";",false);
        const auto s=aioi::make_substitution(aioi::parse_model("LG+G4+I",a.datatype),a.datatype);
        aioi::SequenceLikelihood full(a,s,true,true),stream(a,s,true,true,2);
        expect(full.evaluate(tree)==stream.evaluate(tree),"Large shared-native streaming root mismatch");
        const auto edge=tree.nodes[tree.root].children[0];
        expect(full.edge_likelihood(tree,edge).derivatives(.2)==stream.edge_likelihood(tree,edge).derivatives(.2),"Large shared-native streaming edge mismatch");
    }
    std::cout<<checks<<" exact edge/derivative cases; root, candidates, model/workspace invalidation and memory planning passed\n";
}catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 1;}}
