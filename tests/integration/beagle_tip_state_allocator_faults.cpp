// Development-only Darwin allocator interposer; never linked into aioi.
// Covers both raw and aligned allocations. The driver arms this
// after instance construction and all probe-symbol lookups have completed.
#include <cerrno>
#include <cstddef>
#include <cstdlib>

extern "C" int beagleSetTipStates(int,int,const int*);
extern "C" int beagleSetTipPartials(int,int,const double*);

namespace {
thread_local bool armed=false;
thread_local bool arm_at_tip_states=false;
thread_local bool arm_at_tip_partials=false;
thread_local unsigned failures=0;
thread_local std::size_t failure_size=0;
void* injected_malloc(std::size_t size) {
    if(armed) {
        armed=false;
        ++failures;
        failure_size=size;
        errno=ENOMEM;
        return nullptr;
    }
    return ::malloc(size);
}
int injected_posix_memalign(void** pointer,std::size_t alignment,std::size_t size) {
    if(armed) {
        armed=false;++failures;failure_size=size;
        return ENOMEM;
    }
    return ::posix_memalign(pointer,alignment,size);
}
int injected_tip_states(int instance,int tip,const int* states) {
    if(arm_at_tip_states) {
        arm_at_tip_states=false;
        armed=true;
    }
    const int code=::beagleSetTipStates(instance,tip,states);
    armed=false;
    return code;
}
int injected_tip_partials(int instance,int tip,const double* partials) {
    if(arm_at_tip_partials) {
        arm_at_tip_partials=false;
        armed=true;
    }
    const int code=::beagleSetTipPartials(instance,tip,partials);
    armed=false;
    return code;
}
struct Interpose {const void* replacement;const void* original;};
__attribute__((used,section("__DATA,__interpose"))) const Interpose replacements[]{
    {reinterpret_cast<const void*>(&injected_malloc),reinterpret_cast<const void*>(&malloc)},
    {reinterpret_cast<const void*>(&injected_posix_memalign),reinterpret_cast<const void*>(&posix_memalign)},
    {reinterpret_cast<const void*>(&injected_tip_states),reinterpret_cast<const void*>(&beagleSetTipStates)},
    {reinterpret_cast<const void*>(&injected_tip_partials),reinterpret_cast<const void*>(&beagleSetTipPartials)}
};
}
extern "C" void aioi_test_beagle_allocator_arm() noexcept {
    failures=0;
    failure_size=0;
    arm_at_tip_states=false;
    arm_at_tip_partials=false;
    armed=true;
}
extern "C" void aioi_test_beagle_allocator_arm_tip_states() noexcept {
    failures=0;
    failure_size=0;
    armed=false;
    arm_at_tip_partials=false;
    arm_at_tip_states=true;
}
extern "C" void aioi_test_beagle_allocator_arm_tip_partials() noexcept {
    failures=0;
    failure_size=0;
    armed=false;
    arm_at_tip_states=false;
    arm_at_tip_partials=true;
}
extern "C" unsigned aioi_test_beagle_allocator_disarm() noexcept {
    armed=false;
    arm_at_tip_states=false;
    arm_at_tip_partials=false;
    return failures;
}
extern "C" std::size_t aioi_test_beagle_allocator_failure_size() noexcept {
    return failure_size;
}
