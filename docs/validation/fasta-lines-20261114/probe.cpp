#include "aioi/input.hpp"
#include "aioi/sha256.hpp"

#include <chrono>
#include <iostream>
#include <string>

int main(int argc,char** argv) {
    if(argc!=4) return 2;
    const auto raw=aioi::read_text(argv[1]);
    const auto repeat=std::stoi(argv[3]);
    const auto start=std::chrono::steady_clock::now();
    std::uint64_t hash=0;
    for(int i=0;i<repeat;++i) {
        const auto a=aioi::parse_fasta(raw,argv[2]);
        for(const auto& [id,masks]:a.masks) {
            for(char c:id) hash=31*hash+static_cast<unsigned char>(c);
            for(auto mask:masks) hash=31*hash+mask;
        }
        hash=31*hash+a.sites;
    }
    std::cout<<hash<<' '<<std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()<<'\n';
}
