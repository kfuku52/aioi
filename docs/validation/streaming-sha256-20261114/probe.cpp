#include "aioi/sha256.hpp"

#include <exception>
#include <iostream>

int main(int argc, char** argv) {
    if(argc!=2) return 2;
    try {
        std::cout<<aioi::sha256_file(argv[1])<<'\n';
    } catch(const std::exception& error) {
        std::cerr<<error.what()<<'\n';
        return 1;
    }
}
