// Development-only Darwin filesystem fault interposer; never linked to aioi.
#include <cerrno>
#include <csignal>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <unistd.h>
#include <fcntl.h>
namespace {
bool mode(const char* name){const auto* value=std::getenv("AIOI_TEST_FS_FAULT");return value&&std::strcmp(value,name)==0;}
bool suffix(const char* path,const char* tail){auto n=std::strlen(path),k=std::strlen(tail);return n>=k&&std::strcmp(path+n-k,tail)==0;}
int injected_rename(const char* from,const char* to){
 if(suffix(to,".run.json") && (suffix(from,".new") || suffix(from,".tmp"))) {
  if(mode("analysis-install")){errno=EIO;return -1;}
  if(mode("analysis-interrupt")) ::kill(getpid(),SIGKILL);
 }
 if(mode("after-marker") && suffix(from,"/pending.json") && suffix(to,"/committed.json")) ::kill(getpid(),SIGKILL);
 if((mode("install")||mode("rollback"))&&suffix(from,".new")&&suffix(to,".history.json")){errno=EIO;return -1;}
 if(mode("rollback")&&suffix(from,".old")&&suffix(to,".events.tsv")){errno=EIO;return -1;}
 return ::rename(from,to);
}
bool cleanup_fault(const char* path){
 static unsigned old_backups=0;auto name=std::strrchr(path,'/');name=name?name+1:path;
 return mode("cleanup")&&name[0]>='0'&&name[0]<='9'&&suffix(name,".old")&&++old_backups==2;
}
int injected_unlink(const char* path){if(cleanup_fault(path)){errno=EIO;return -1;}return ::unlink(path);}
int injected_unlinkat(int fd,const char* path,int flags){if(cleanup_fault(path)){errno=EIO;return -1;}return ::unlinkat(fd,path,flags);}
struct Interpose{const void* replacement;const void* original;};
__attribute__((used,section("__DATA,__interpose"))) const Interpose replacements[]{
 {reinterpret_cast<const void*>(&injected_rename),reinterpret_cast<const void*>(&rename)},
 {reinterpret_cast<const void*>(&injected_unlink),reinterpret_cast<const void*>(&unlink)},
 {reinterpret_cast<const void*>(&injected_unlinkat),reinterpret_cast<const void*>(&unlinkat)}
};
}
