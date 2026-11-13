#include "aioi/input.hpp"

#include <chrono>
#include <iostream>
#include <string>

int main(int argc,char** argv) {
    if(argc!=3) return 2;
    try {
        const auto start=std::chrono::steady_clock::now();
        std::uint64_t checksum=0;
        for(int i=0;i<std::stoi(argv[2]);++i) {
            const auto text=aioi::read_text(argv[1]);
            checksum=checksum*31+text.size();
            for(std::size_t j=0;j<text.size();j+=1024)
                checksum=checksum*31+static_cast<unsigned char>(text[j]);
        }
        std::cout<<checksum<<' '<<std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()<<'\n';
    } catch(const std::exception& error) {
        std::cerr<<error.what()<<'\n';
        return 1;
    }
}
