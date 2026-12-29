#include "aioi/detail/gzip.hpp"
#include "aioi/detail/streamed_output.hpp"
#include "aioi/error.hpp"
#include "aioi/input.hpp"
#include "aioi/progress.hpp"
#include "aioi/sha256.hpp"
#include <algorithm>
#include <array>
#include <csignal>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <random>
#include <stdexcept>
#include <sys/resource.h>
#include <sys/stat.h>
#include <thread>
#include <unistd.h>
#include <zlib.h>

namespace {
using namespace aioi;
namespace fs=std::filesystem;

void require(bool value,const char* message) {
    if(!value) throw std::runtime_error(message);
}
template<class F> void reject(ExitCode code,F run) {
    try {run();}
    catch(const Error& e) {if(e.code()==code) return;throw;}
    throw std::runtime_error("Expected an error");
}
std::string raw(const fs::path& path) {
    std::ifstream file(path,std::ios::binary);
    require(file.good(),"Cannot read fixture");
    return {std::istreambuf_iterator<char>(file),{}};
}
void save(const fs::path& path,std::string_view bytes) {
    std::ofstream file(path,std::ios::binary);
    file<<bytes;
    file.close();
    require(file.good(),"Cannot write fixture");
}
void member(const fs::path& path,std::string_view text,bool append=false) {
    auto file=gzopen(path.c_str(),append?"ab":"wb");
    require(file!=nullptr,"Cannot create fixture");
    const int n=gzwrite(file,text.data(),static_cast<unsigned>(text.size()));
    require(gzclose(file)==Z_OK && n==static_cast<int>(text.size()),"Cannot encode fixture");
}
// Integration fixtures and an independent decoder use zlib's file API.
void pack(const std::string& path) {
    const auto data=raw(path);
    const auto split=data.size()/2;
    member(path+".gz",std::string_view(data).substr(0,split));
    member(path+".gz",std::string_view(data).substr(split),true);
}
void unpack(const fs::path& path) {
    auto file=gzopen(path.c_str(),"rb");
    require(file && !gzdirect(file),"Expected gzip framing");
    std::array<char,16384> buffer;
    int n=0;
    while((n=gzread(file,buffer.data(),buffer.size()))>0) std::cout.write(buffer.data(),n);
    require(gzclose(file)==Z_OK && n==0 && std::cout.good(),"Cannot decode output");
}
void damage(const std::string& path) {
    auto bytes=raw(path);
    require(bytes.size()>=20,"Missing gzip trailer");
    save(path+".truncated.gz",std::string_view(bytes).substr(0,bytes.size()-1));
    save(path+".trailing.gz",bytes+"junk");
    bytes[bytes.size()-8]^=1;
    save(path+".crc.gz",bytes);
}

void exercise(const fs::path& dir) {
    const auto input=dir/"data.gz";
    member(input,"abc");
    auto frame=raw(input);
    // End the first member exactly at a raw read boundary using FEXTRA.
    const auto extra=65536-frame.size()-2;
    frame[3]|=4;
    frame.insert(10,std::string(extra+2,'\0'));
    frame[10]=static_cast<char>(extra&255);
    frame[11]=static_cast<char>(extra>>8);
    save(input,frame);
    require(read_text(input)=="abc","Exact boundary rejected");
    // Replace the pathname while the reader still has the original stream.
    const auto fifo=dir/"once.gz",replacement=dir/"replacement.gz";
    save(replacement,frame);
    require(::mkfifo(fifo.c_str(),0600)==0,"Cannot create FIFO");
    std::thread replace([&] {
        std::ofstream pipe(fifo,std::ios::binary);
        fs::rename(replacement,fifo);
        pipe<<frame<<frame;
    });
    std::string digest;
    const auto data=detail::read_bytes(fifo,&digest);
    replace.join();
    require(data=="abcabc" && digest==sha256(frame+frame),"Reopened a changed input to hash it");
    member(input,"",true);
    member(input,"de",true);
    InputFiles files;
    require(read_text(input,"role",&files)=="abcde","Lost a concatenated member");
    require(files.at("role").sha256==sha256_file(input),"Wrong physical digest");
    require(detail::read_bytes(input,nullptr,5)=="abcde","Limit was not inclusive");
    reject(ExitCode::resource,[&]{detail::read_bytes(input,nullptr,4);});
    for(const auto& suffix:{std::string(1,'\0'),std::string("\x1f\x8b"),std::string("abc")}) {
        save(input,frame+suffix);
        reject(ExitCode::input,[&]{read_text(input);});
    }
    std::mt19937 rng(123);
    std::string text(1024*1024,' ');
    for(char& c:text) c=static_cast<char>(32+rng()%95);
    detail::Sha256 hash;
    for(std::size_t pos=0;pos<text.size();) {
        const auto n=std::min<std::size_t>(1+rng()%257,text.size()-pos);
        hash.update(std::string_view(text).substr(pos,n));
        pos+=n;
    }
    require(hash.digest()==sha256(text),"Incremental hash differs");
    const auto lock=dir/"lock",record=dir/"record.json.gz";
    auto writer=[&](std::ostream& out){out<<text<<'!'<<text;};
    detail::write_streamed_output_bundle({{input,writer},{record,writer}},lock,true,{});
    require(read_text(input,"role",&files)==text+"!"+text && files.at("role").sha256==sha256_file(input),
            "Multibuffer round trip or input provenance failed");
    const auto before=sha256_file(record);
    auto fail=[](std::ostream& out){out<<"partial";out.setstate(std::ios::badbit);};
    reject(ExitCode::resource,[&] {
        detail::write_streamed_output_bundle({{input,writer},{record,fail}},lock,true,{});
    });
    require(!fs::exists(lock) && sha256_file(input)==before && sha256_file(record)==before,
            "Failed gzip writer affected the published generation");
    // Fail installation after one new file has been published.
    auto interrupt=[&](std::ostream& out) {
        out<<"replacement";
        require(fs::remove(lock/"files/1.new"),"Cannot inject install failure");
    };
    reject(ExitCode::resource,[&] {
        detail::write_streamed_output_bundle({{input,[](std::ostream& out){out<<"new";}},
            {dir/"missing.gz",writer},{record,interrupt}},lock,true,{});
    });
    require(!fs::exists(lock) && sha256_file(input)==before && sha256_file(record)==before,
            "Failed gzip installation did not restore both files");
    // A small buffered write can succeed even when its trailer cannot be saved.
    rlimit saved{};
    require(getrlimit(RLIMIT_FSIZE,&saved)==0,"Cannot read file size limit");
    auto limited=saved;
    limited.rlim_cur=0;
    const auto handler=std::signal(SIGXFSZ,SIG_IGN);
    require(setrlimit(RLIMIT_FSIZE,&limited)==0,"Cannot limit fixture size");
    reject(ExitCode::resource,[&] {
        detail::write_gzip(dir/"full.gz",[](std::ostream& out){out<<"short";});
    });
    require(setrlimit(RLIMIT_FSIZE,&saved)==0,"Cannot restore file size limit");
    std::signal(SIGXFSZ,handler);
    const auto log=dir/"progress.gz";
    {
        ProgressSession session(log,3600,10);
        require(read_text(log).find("\"event\":\"analysis_start\"")!=std::string::npos,"Unreadable live log");
        progress_mark("test");
        require(read_text(log).find("\"action\":\"test\"")!=std::string::npos,"Unreadable live update");
    }
    require(read_text(log).find("\"event\":\"aborted\"")!=std::string::npos,"Missing aborted record");
}
}

int main(int argc,char** argv) try {
    if(argc==3) {
        const std::string mode=argv[1];
        if(mode=="pack") pack(argv[2]);
        else if(mode=="unpack") unpack(argv[2]);
        else if(mode=="damage") damage(argv[2]);
        else throw std::runtime_error("Unknown fixture operation");
    } else {
        const auto dir=fs::temp_directory_path()/("aioi-gzip-"+std::to_string(getpid()));
        require(fs::create_directory(dir),"Cannot create test directory");
        exercise(dir);
        fs::remove_all(dir);
    }
    return 0;
} catch(const std::exception& e) {
    std::cerr<<e.what()<<'\n';
    return 1;
}
