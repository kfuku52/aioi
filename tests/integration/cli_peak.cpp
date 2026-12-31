// Measure the whole CLI lifetime, including serialization, publication and
// failure cleanup after its last JSON or diagnostic RSS sample. Fork here so
// Linux ru_maxrss cannot include the CMake driver's large fixture buffers.
#include <cerrno>
#include <cstdio>
#include <cstdint>
#include <sys/resource.h>
#include <sys/wait.h>
#include <unistd.h>

int main(int argc,char** argv) {
    if(argc<3) return 125;
    const auto child=fork();
    if(child<0) { std::perror("fork"); return 125; }
    if(child==0) {
        execv(argv[2],argv+2);
        std::perror("execv");
        _exit(127);
    }
    rusage usage{};
    int status=0;
    pid_t result;
    do { result=wait4(child,&status,0,&usage); } while(result<0 && errno==EINTR);
    if(result!=child) { std::perror("wait4"); return 125; }
    if(!WIFEXITED(status) || usage.ru_maxrss<=0) {
        std::fprintf(stderr,"Invalid CLI exit or peak RSS (wait status %d)\n",status);
        return 125;
    }
    auto bytes=static_cast<std::uint64_t>(usage.ru_maxrss);
#ifdef __linux__
    bytes*=1024;
#endif
    auto* file=std::fopen(argv[1],"w");
    if(!file) { std::perror("peak report"); return 125; }
    const int written=std::fprintf(file,"%llu",static_cast<unsigned long long>(bytes));
    if(std::fclose(file)!=0 || written<1) return 125;
    return WEXITSTATUS(status);
}
