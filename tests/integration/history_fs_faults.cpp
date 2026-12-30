// Development-only Darwin filesystem fault interposer; never linked to aioi.
#include <cerrno>
#include <csignal>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <unistd.h>
#include <fcntl.h>
#include <atomic>
#include <string_view>
#include <time.h>
namespace {
bool mode(const char* name){const auto* value=std::getenv("AIOI_TEST_FS_FAULT");return value&&std::strcmp(value,name)==0;}
bool suffix(const char* path,const char* tail){auto n=std::strlen(path),k=std::strlen(tail);return n>=k&&std::strcmp(path+n-k,tail)==0;}
bool support_failure(const char* from,const char* to){
 if(!suffix(to,".support.json") || !suffix(from,".new")) return false;
 if(mode("support-interrupt")) ::kill(getpid(),SIGKILL);
 if(mode("support-install")){errno=EIO;return true;}
 return false;
}
int injected_exclusive(const char* from,const char* to,unsigned flags) {
 if(support_failure(from,to)) return -1;
 if(mode("appear") && suffix(to,".run.json")) {
    const auto fd=::open(to,O_WRONLY|O_CREAT|O_EXCL,0600);
    if(fd>=0) { ::write(fd,"appeared",8); ::close(fd); }
 }
 return ::renamex_np(from,to,flags);
}
int injected_rename(const char* from,const char* to){
 if(mode("pause-staged") && suffix(to,"/pending.json")) ::kill(getpid(),SIGSTOP);
 if(mode("late-signal") && suffix(to,"/pending.json")) ::kill(getpid(),SIGTERM);
 if(support_failure(from,to)) return -1;
 if(suffix(to,".run.json") && (suffix(from,".new") || suffix(from,".tmp"))) {
  if(mode("analysis-install")){errno=EIO;return -1;}
  if(mode("analysis-interrupt")) ::kill(getpid(),SIGKILL);
 }
 if(mode("after-marker") && suffix(from,"/pending.json") && suffix(to,"/committed.json")) ::kill(getpid(),SIGKILL);
 if((mode("install")||mode("rollback"))&&suffix(from,".new")&&suffix(to,".history.json")){errno=EIO;return -1;}
 if(mode("rollback")&&suffix(from,".old")&&suffix(to,".events.tsv")){errno=EIO;return -1;}
 return ::rename(from,to);
}
std::atomic<bool> expire_cpu=false;
std::atomic<bool> delayed=false;
size_t injected_fwrite(const void* data,size_t size,size_t n,FILE* stream) {
 const std::string_view line(static_cast<const char*>(data),size*n);
 if(mode("wall-probe") && line.find(R"("stage":"sequence_seed_probe")")!=line.npos && !delayed.exchange(true))
    ::sleep(3);
 if((mode("sequence_seed") && line.find(R"("stage":"sequence_seed")")!=line.npos) ||
    (mode("sequence_seed_probe") && line.find(R"("stage":"sequence_seed_probe")")!=line.npos))
    expire_cpu=true;
 return std::fwrite(data,size,n,stream);
}
int injected_clock(clockid_t clock,timespec* value) {
 const auto code=::clock_gettime(clock,value);
 if(!code && clock==CLOCK_PROCESS_CPUTIME_ID && expire_cpu) value->tv_sec+=60;
 return code;
}
bool cleanup_fault(const char* path){
 static unsigned old_backups=0;auto name=std::strrchr(path,'/');name=name?name+1:path;
 return mode("cleanup")&&name[0]>='0'&&name[0]<='9'&&suffix(name,".old")&&++old_backups==2;
}
int injected_unlink(const char* path){if(cleanup_fault(path)){errno=EIO;return -1;}return ::unlink(path);}
int injected_unlinkat(int fd,const char* path,int flags){if(cleanup_fault(path)){errno=EIO;return -1;}return ::unlinkat(fd,path,flags);}
struct Interpose{const void* replacement;const void* original;};
__attribute__((used,section("__DATA,__interpose"))) const Interpose replacements[]{
 {reinterpret_cast<const void*>(&injected_exclusive),reinterpret_cast<const void*>(&renamex_np)},
 {reinterpret_cast<const void*>(&injected_clock),reinterpret_cast<const void*>(&clock_gettime)},
 {reinterpret_cast<const void*>(&injected_fwrite),reinterpret_cast<const void*>(&fwrite)},
 {reinterpret_cast<const void*>(&injected_rename),reinterpret_cast<const void*>(&rename)},
 {reinterpret_cast<const void*>(&injected_unlink),reinterpret_cast<const void*>(&unlink)},
 {reinterpret_cast<const void*>(&injected_unlinkat),reinterpret_cast<const void*>(&unlinkat)}
};
}
