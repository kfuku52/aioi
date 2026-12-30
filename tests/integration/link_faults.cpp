// Exercise the fallback even on hosts that implement exclusive rename.
// This library is loaded only by the publication tests.
#include <cerrno>
#include <csignal>
#include <cstdio>
#include <cstdlib>
#include <string_view>
#include <unistd.h>
#ifdef __APPLE__
#define HOOK(name) static int injected_##name
#define REAL(name) ::name
#else
#include <dlfcn.h>
#define HOOK(name) extern "C" int name
#define REAL(name) reinterpret_cast<decltype(&::name)>(dlsym(RTLD_NEXT,#name))
#endif

namespace {
bool published=false;
std::string_view setting(const char* name) {
    const auto* value=std::getenv(name);
    return value?value:"";
}
bool cleanup(const char* path) {
    if(!published || setting("AIOI_LINK_FAULT")!="cleanup") return false;
    const std::string_view file(path);
    if(file.substr(file.rfind('/')+1)!=setting("AIOI_LINK_SLOT")) return false;
    errno=EIO;
    return true;
}
}

#ifdef __APPLE__
HOOK(renamex_np)(const char*,const char*,unsigned) {
#else
HOOK(renameat2)(int,const char*,int,const char*,unsigned) noexcept {
#endif
    errno=EOPNOTSUPP;
    return -1;
}
HOOK(rename)(const char* from,const char* to) noexcept {
    // Deliver one late signal while staging the ordinary fit. Its verified
    // incumbent must then use the fresh, separate recovery transaction.
    if(setting("AIOI_LINK_SIGNAL")==to) ::kill(getpid(),SIGTERM);
    return REAL(rename)(from,to);
}
HOOK(link)(const char* from,const char* to) noexcept {
    const auto fault=setting("AIOI_LINK_FAULT");
    const bool marker=setting("AIOI_LINK_MARKER")==to;
    if(marker && fault=="install") {errno=EIO;return -1;}
    if(marker && fault=="collision") {
        if(auto* file=std::fopen(to,"wx")) {
            std::fputs("other writer",file);
            std::fclose(file);
        }
    }
    const int status=REAL(link)(from,to);
    if(!status && marker) published=true;
    if(!status && marker && fault=="crash") ::kill(getpid(),SIGKILL);
    return status;
}
HOOK(unlink)(const char* path) noexcept {
    return cleanup(path)?-1:REAL(unlink)(path);
}
HOOK(unlinkat)(int fd,const char* path,int flags) noexcept {
    return cleanup(path)?-1:REAL(unlinkat)(fd,path,flags);
}
HOOK(remove)(const char* path) noexcept {
    return cleanup(path)?-1:REAL(remove)(path);
}
#ifdef __APPLE__
struct Interpose {const void* replacement;const void* original;};
#define INTERPOSE(name) {reinterpret_cast<const void*>(&injected_##name),reinterpret_cast<const void*>(&name)}
__attribute__((used,section("__DATA,__interpose"))) static const Interpose replacements[]{
    INTERPOSE(renamex_np),INTERPOSE(rename),INTERPOSE(link),
    INTERPOSE(unlink),INTERPOSE(unlinkat),INTERPOSE(remove)
};
#endif
