#include "aioi/sha256.hpp"

#include <fstream>
#include <iostream>
#include <iterator>
#include <locale>
#include <string_view>
#include <vector>

class Grouping : public std::numpunct<char> {
    char do_thousands_sep() const override {return ':';}
    std::string do_grouping() const override {return "\3";}
};

int main(int argc,char** argv) {
    if(argc<3) return 2;
    const std::string_view mode=argv[1];
    if(mode=="grouped") std::locale::global(std::locale(std::locale::classic(),new Grouping));
    if(mode=="classic" || mode=="grouped") {
        for(int i=2;i<argc;++i) {
            std::ifstream file(argv[i],std::ios::binary);
            const std::string bytes(std::istreambuf_iterator<char>{file},{});
            std::cout<<aioi::sha256(bytes)<<' '<<aioi::sha256_file(argv[i])<<'\n';
        }
        return 0;
    }
    const std::size_t repeats=std::stoul(argv[2]);
    const std::size_t count=mode=="large"?1:256;
    std::vector<std::string> samples;
    for(std::size_t i=0;i<count;++i) {
        const auto bytes=mode=="large" ? (4u<<20) : mode=="mixed" ? 25+(37*i)%196 : 15+(13*i)%66;
        samples.emplace_back(bytes,'\0');
        for(std::size_t j=0;j<bytes;++j) samples.back()[j]=static_cast<char>((73*i+23*j+(j>>3))&255);
    }
    std::size_t digest_sum=0;
    for(std::size_t i=0;i<repeats;++i)
        for(const auto& sample:samples) {
            const auto digest=aioi::sha256(sample);
            digest_sum+=static_cast<unsigned char>(digest[i%digest.size()]);
        }
    std::cout<<digest_sum<<'\n';
}
