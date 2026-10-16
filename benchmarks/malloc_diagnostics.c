/* Darwin-only development interposer. Sampling changes timing; never use for
 * primary performance results. malloc_zone_statistics includes all zones and
 * no allocation bookkeeping table changes the target's allocation sizes. */
#include <malloc/malloc.h>
#include <mach/mach.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <fcntl.h>
#include <sys/resource.h>
#include <time.h>
static int output=-1;
static _Atomic uint64_t calls;
static _Thread_local int inside;
static uint64_t pause_at;static useconds_t pause_us;
static void snapshot(const char* label) {
    if(output<0||inside) return;
    inside=1;
    malloc_statistics_t s={0};malloc_zone_statistics(NULL,&s);
    struct rusage usage={0};getrusage(RUSAGE_SELF,&usage);
    task_vm_info_data_t vm={0};mach_msg_type_number_t count=TASK_VM_INFO_COUNT;
    kern_return_t ok=task_info(mach_task_self(),TASK_VM_INFO,(task_info_t)&vm,&count);
    struct timespec now;clock_gettime(CLOCK_MONOTONIC,&now);
    char line[768];int n=snprintf(line,sizeof(line),"{\"label\":\"%s\",\"seconds\":%.9f,\"calls\":%llu,\"blocks\":%u,\"live_bytes\":%llu,\"reserved_bytes\":%llu,\"zone_max_touched\":%llu,\"peak_rss_bytes\":%llu,\"resident_bytes\":%llu,\"physical_footprint_bytes\":%llu,\"task_info_ok\":%s}\n",label,(double)now.tv_sec+now.tv_nsec*1e-9,(unsigned long long)atomic_load(&calls),s.blocks_in_use,(unsigned long long)s.size_in_use,(unsigned long long)s.size_allocated,(unsigned long long)s.max_size_in_use,(unsigned long long)usage.ru_maxrss,(unsigned long long)(ok==KERN_SUCCESS?vm.resident_size:0),(unsigned long long)(ok==KERN_SUCCESS?vm.phys_footprint:0),ok==KERN_SUCCESS?"true":"false");
    if(n>0&&(size_t)n<sizeof(line)) (void)write(output,line,(size_t)n);
    inside=0;
}
static void tick(void) {
    if(inside) return;
    uint64_t n=atomic_fetch_add(&calls,1)+1;
    if(pause_at&&n==pause_at) {snapshot("before_age_control");usleep(pause_us);snapshot("after_age_control");}
    if(n%32768==0) snapshot("sample");
}
static void* diagnostic_malloc(size_t size) {void* p=malloc(size);tick();return p;}
static void* diagnostic_calloc(size_t count,size_t size) {void* p=calloc(count,size);tick();return p;}
static void* diagnostic_realloc(void* old,size_t size) {void* p=realloc(old,size);tick();return p;}
static void diagnostic_free(void* p) {free(p);tick();}
#define INTERPOSE(replacement,replacee) __attribute__((used)) static struct {const void* a;const void* b;} interpose_##replacee __attribute__((section("__DATA,__interpose")))={(const void*)(uintptr_t)&replacement,(const void*)(uintptr_t)&replacee}
INTERPOSE(diagnostic_malloc,malloc);
INTERPOSE(diagnostic_calloc,calloc);
INTERPOSE(diagnostic_realloc,realloc);
INTERPOSE(diagnostic_free,free);
__attribute__((constructor)) static void start(void) {const char* p=getenv("AIOI_MALLOC_DIAG");if(p) output=open(p,O_WRONLY|O_CREAT|O_EXCL,0600);const char* a=getenv("AIOI_MALLOC_PAUSE_AT");const char* u=getenv("AIOI_MALLOC_PAUSE_US");if(a&&u) {pause_at=strtoull(a,0,10);pause_us=(useconds_t)strtoul(u,0,10);}snapshot("start");}
__attribute__((destructor)) static void finish(void) {snapshot("finish");if(output>=0) close(output);output=-1;}
