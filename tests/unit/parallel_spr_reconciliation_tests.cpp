#include <spr_dtl_scores.hpp>
#include <spr_boundary.hpp>
#include "aioi/detail/cpu_budget.hpp"
#include <algorithm>
#include <atomic>
#include <cstdlib>
#include <new>
#include <cmath>
#include <limits>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <string>

namespace allocation {
thread_local bool owner=false;
thread_local bool counting=false;
thread_local std::size_t count=0;
// A value of -1 disables injection. Only the selected thread class counts.
std::atomic<long> remaining{-1};
std::atomic<bool> on_owner{false};
}
void* operator new(std::size_t bytes) {
    if(allocation::counting) ++allocation::count;
    if(allocation::remaining.load(std::memory_order_relaxed)>=0 &&
       allocation::on_owner.load(std::memory_order_relaxed)==allocation::owner &&
       allocation::remaining.fetch_sub(1,std::memory_order_relaxed)==0)
        throw std::bad_alloc();
    if(void* p=std::malloc(bytes?bytes:1)) return p;
    throw std::bad_alloc();
}
void* operator new[](std::size_t bytes) {return ::operator new(bytes);}
void operator delete(void* p) noexcept {std::free(p);}
void operator delete[](void* p) noexcept {std::free(p);}
void operator delete(void* p,std::size_t) noexcept {std::free(p);}
void operator delete[](void* p,std::size_t) noexcept {std::free(p);}

namespace {
void require(bool value,const char* message) {if(!value) throw std::runtime_error(message);}
std::string tree_text(unsigned first,unsigned last) {
    if(last-first==1) return "g"+std::to_string(first);
    const unsigned middle=(first+last)/2;
    return "("+tree_text(first,middle)+","+tree_text(middle,last)+")";
}
bool same_log_value(double measured,double reference) {
    return std::isfinite(measured) && std::isfinite(reference) &&
        std::abs(measured-reference)<=4*std::numeric_limits<double>::epsilon()*std::max(1.,std::abs(reference));
}
void check_retry(const aioi::Tree& genes,const aioi::UndatedDtl& dtl,bool owner_failure) {
    using namespace aioi;
    constexpr std::size_t block=48;
    SprCandidates source(genes,0);
    for(std::size_t move=0;move<17;++move) require(source.next(),"Missing initial cursor prefix");
    constexpr std::size_t prefix=7;
    auto advance_prefix=[&](SprCandidates& cursor,detail::SprDtlScores& scores) {
        for(std::size_t i=0;i<prefix;++i) {
            require(cursor.next(),"Missing published SPR prefix");
            const auto got=scores.next(cursor.move(),prefix-i);
            require(got && same_log_value(got->log_likelihood,dtl.evaluate(cursor.tree(),.2).log_likelihood),
                    "Previously published prefix differs from ordinary DTLX");
        }
    };
    std::size_t fail_after=0;
    if(owner_failure) {
        // Count the owner's complete refill on an identical cursor. Its last
        // allocation occurs after the producer has advanced the whole block.
        SprCandidates probe(source);
        auto measuring=detail::SprDtlScores::make(source,dtl,2,{},.2);
        advance_prefix(probe,*measuring);
        require(probe.next(),"Missing calibration placement");
        allocation::count=0;
        allocation::counting=true;
        const auto measured=measuring->next(probe.move(),block);
        allocation::counting=false;
        require(measured && allocation::count,"Refill made no owner allocations");
        fail_after=allocation::count-1;
    }
    SprCandidates cursor(source);
    auto scores=detail::SprDtlScores::make(source,dtl,2,{},.2);
    advance_prefix(cursor,*scores);
    require(cursor.next(),"Missing failed SPR placement");
    allocation::on_owner.store(owner_failure);
    allocation::remaining.store(static_cast<long>(fail_after));
    bool failed=false;
    try {static_cast<void>(scores->next(cursor.move(),block));}
    catch(const std::bad_alloc&) {failed=true;}
    allocation::remaining.store(-1);
    require(failed,"Expected allocation failure was not reported");
    require(!scores->next(cursor.move(),0),"Zero budget changed the failed SPR position");
    // Recovery itself can run out of memory. It must still leave the original
    // failed move available to the next caller.
    allocation::on_owner.store(true);
    allocation::remaining.store(0);
    failed=false;
    try {static_cast<void>(scores->next(cursor.move(),block));}
    catch(const std::bad_alloc&) {failed=true;}
    allocation::remaining.store(-1);
    require(failed,"Second allocation failure was not reported");
    for(std::size_t k=0;k<block;++k) {
        if(k) require(cursor.next(),"Missing later recovery fixture placement");
        const auto y=scores->next(cursor.move(),block-k);
        const auto expected=dtl.evaluate(cursor.tree(),.2);
        require(y && same_log_value(y->log_likelihood,expected.log_likelihood) &&
                     same_log_value(y->log_unconditional,expected.log_unconditional) &&
                     y->log_ascertainment_correction==expected.log_ascertainment_correction,
                "Retry skipped a placement or changed its DTLX likelihood");
    }
}

void check_partial_boundary_launch() {
    using namespace aioi;
    const auto species=parse_newick(tree_text(0,256)+";",true);
    const auto genes=parse_newick(tree_text(0,4096)+";",false);
    QualityResult quality;
    for(const auto& label:species.leaf_labels()) quality.species[label].detection=1.;
    std::map<std::string,std::string> mapping;
    for(unsigned i=0;i<4096;++i) mapping["g"+std::to_string(i)]="g"+std::to_string(i/16);
    UndatedDtl dtl(species,quality,mapping,{.1,0.,.2});
    SearchOptions options;
    options.spr_scoring_workers=8;
    constexpr std::size_t count=9001;
    SprCandidates cursor(genes);
    require(cursor.next(),"Missing boundary launch fixture");
    const auto expected=dtl.evaluate(cursor.view());
    auto make=[&] {return detail::SprBoundary::make(dtl,options,0.,genes.nodes.size(),count);};
    auto team=make();
    require(bool(team),"Boundary team not admitted");
    // Fail halfway through copying the second private cursor. The first
    // thread has been launched and may still own a borrowed view.
    allocation::count=0;
    allocation::counting=true;
    auto copy=cursor;
    allocation::counting=false;
    require(allocation::count>4096,"Missing cursor allocation calibration");
    allocation::on_owner=true;
    allocation::remaining=static_cast<long>(allocation::count+allocation::count/2);
    const auto started=team->prepare(cursor,count);
    const bool failed=allocation::remaining<0;
    allocation::remaining=-1;
    require(failed && !started && team->activity().sequence_limit()==8 &&
            !team->prepare(cursor,count),"Partial launch did not retire the team");
    require(cursor.move().target==copy.move().target && cursor.move().pruned==copy.move().pruned &&
            dtl.evaluate(cursor.view()).log_likelihood==expected.log_likelihood,"Launch failure advanced cursor");
    team=make();
    require(team && team->prepare(cursor,count) && team->take(cursor.move()).value().log_likelihood==expected.log_likelihood,
            "Fresh boundary scan lost the failed placement");
    // Abandon the suffix. A scoring error on another scan must surface at
    // its ordinal, rather than being treated as a resource fallback.
    team.reset();
    mapping.erase("g3");
    UndatedDtl incomplete(species,quality,mapping,{.1,0.,.2});
    team=detail::SprBoundary::make(incomplete,options,0.,genes.nodes.size(),count);
    require(team && team->prepare(cursor,count),"Missing worker failure fixture");
    bool reported=false;
    try {(void)team->take(cursor.move());}
    catch(const std::out_of_range&) {reported=true;}
    require(reported,"Boundary reconciliation failure was swallowed");
}

void check_medium_cache() {
    using namespace aioi;
    constexpr unsigned species_count=125, gene_count=253;
    const auto species=parse_newick(tree_text(0,species_count)+";",true);
    const auto genes=parse_newick(tree_text(0,gene_count)+";",false);
    QualityResult quality;
    std::map<std::string,std::string> mapping;
    for(const auto& name:species.leaf_labels()) quality.species[name].detection=.97;
    for(unsigned i=0;i<gene_count;++i)
        mapping["g"+std::to_string(i)]="g"+std::to_string((7*i)%species_count);
    UndatedDtl dtl(species,quality,mapping,{.19,.11,.23});
    require(!dtl.root_eta_worker(),"Medium SPR workers changed the small root-seed gate");
    constexpr std::size_t placements=1100;
    for(const std::size_t radius:{0,4}) {
        SprCandidates cursor(genes,radius);
        const auto workers=radius==4?16u:2u;
        auto parallel=detail::SprDtlScores::make(cursor,dtl,workers,{},.2);
        require(bool(parallel),"Eligible medium DTLX model did not start a parallel scan");
        for(std::size_t i=0;i<placements;++i) {
            require(cursor.next(),"Missing medium SPR placement");
            const auto score=parallel->next(cursor.move(),placements-i);
            const auto expected=dtl.evaluate(cursor.view(),.2);
            require(score && same_log_value(score->log_likelihood,expected.log_likelihood) &&
                    same_log_value(score->log_unconditional,expected.log_unconditional) &&
                    score->log_ascertainment_correction==expected.log_ascertainment_correction,
                    "Medium parallel SPR score differs from ordinary DTLX");
        }
    }
}

double fake_time=0.;
double tick() {return fake_time++;}
}
int main() try {
    using namespace aioi;
    const auto species=parse_newick(tree_text(0,18)+";",true);
    const auto genes=parse_newick(tree_text(0,80)+";",false);
    QualityResult quality;std::map<std::string,std::string> mapping;
    for(const auto& name:species.leaf_labels()) quality.species[name].detection=.97;
    for(unsigned i=0;i<80;++i) mapping["g"+std::to_string(i)]="g"+std::to_string((7*i)%18);
    UndatedDtl dtl(species,quality,mapping,{.19,.11,.23});
    allocation::owner=true;
    check_retry(genes,dtl,false);
    check_retry(genes,dtl,true);
    check_medium_cache();
    check_partial_boundary_launch();
    SprCandidates cursor(genes,0);
    require(!detail::SprDtlScores::make(cursor,dtl,2,{},0.),"Zero eta must take the existing path");
    require(!detail::SprDtlScores::make(cursor,dtl,1,{},.2),"Single worker must take the ordinary path");
    auto parallel=detail::SprDtlScores::make(cursor,dtl,2,{},.2);
    require(bool(parallel),"Eligible DTLX model did not start a parallel scan");
    // Vary the remaining budget to cross both partial and full worker blocks.
    for(std::size_t i=0;i<2341;++i) {
        require(cursor.next(),"Unexpected end of registered neighborhood");
        const auto value=parallel->next(cursor.move(),i<7?1:(i<34?13:2341-i));
        require(value.has_value(),"Missing ordered result");
        const auto reference=dtl.evaluate(cursor.view(),.2);
        // Different cache histories may select the opposite operand order
        // for a symmetric species clade. Bound its roundoff at each move.
        require(same_log_value(value->log_likelihood,reference.log_likelihood) &&
                same_log_value(value->log_unconditional,reference.log_unconditional) &&
                value->log_ascertainment_correction==reference.log_ascertainment_correction,
                "Parallel likelihood differs from ordinary rooted DTLX");
    }
    require(parallel->workers_used()>0 && parallel->workers_used()<=2,"Reported worker count outside its budget");
    require(cursor.next(),"Missing interruption placement");
    require(!parallel->next(cursor.move(),0),"An exhausted evaluation budget produced a row");
    {
        detail::CpuBudget deadline({},tick,.5,tick);
        require(!parallel->next(cursor.move(),1),"An expired wall clock produced a row");
    }
    // Destroy a batch while later work is still speculative. Starting another
    // scan must not depend on that batch's caches, cursors or worker lifetime.
    {
        SprCandidates shorter(genes,2);
        auto pending=detail::SprDtlScores::make(shorter,dtl,3,{},.4);
        require(shorter.next() && pending->next(shorter.move(),3000).has_value(),"Could not start abandoned batch");
    }
    SprCandidates mismatch(genes,2);auto checked=detail::SprDtlScores::make(mismatch,dtl,2,{},.2);
    require(mismatch.next(),"Missing mismatch placement");
    auto wrong=mismatch.move();wrong.target=wrong.pruned;
    try {static_cast<void>(checked->next(wrong,4));}
    catch(const std::logic_error&) {
        const auto retry=checked->next(mismatch.move(),4);
        require(bool(retry) && same_log_value(retry->log_likelihood,dtl.evaluate(mismatch.view(),.2).log_likelihood),
                "Rejected move consumed the subsequent valid result");
        std::cout<<"2341 ordered likelihoods, independent cursors, budgets and cancellation verified\n";return 0;}
    throw std::runtime_error("Diverging cursors went undetected");
} catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 1;}
