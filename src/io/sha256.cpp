#include "aioi/sha256.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <array>
#include <bit>
#include <cstdint>
#include <fstream>
namespace aioi {
namespace {
using State=std::array<std::uint32_t,8>;
constexpr State initial_state={0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19};
constexpr std::size_t block_size=64;

void compress(State& h,const char* bytes) {
    constexpr std::array<std::uint32_t,64> k={
        0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
        0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
        0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
        0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
        0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
        0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
        0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
        0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2};
    std::array<std::uint32_t,64> w{};
    for(std::size_t i=0;i<16;++i) {
        for(std::size_t j=0;j<4;++j) w[i]=(w[i]<<8)|static_cast<unsigned char>(bytes[4*i+j]);
    }
    for(std::size_t i=16;i<64;++i) {
        const auto a=w[i-15],b=w[i-2];
        w[i]=w[i-16]+(std::rotr(a,7)^std::rotr(a,18)^(a>>3))
            +w[i-7]+(std::rotr(b,17)^std::rotr(b,19)^(b>>10));
    }
    auto [a,b,c,d,e,f,g,z]=h;
    for(std::size_t i=0;i<64;++i) {
        const auto t1=z+(std::rotr(e,6)^std::rotr(e,11)^std::rotr(e,25))+((e&f)^(~e&g))+k[i]+w[i];
        const auto t2=(std::rotr(a,2)^std::rotr(a,13)^std::rotr(a,22))+((a&b)^(a&c)^(b&c));
        z=g;g=f;f=e;e=d+t1;d=c;c=b;b=a;a=t1+t2;
    }
    h[0]+=a;h[1]+=b;h[2]+=c;h[3]+=d;h[4]+=e;h[5]+=f;h[6]+=g;h[7]+=z;
}

std::string finish(State& h,std::string_view tail,std::uint64_t bytes) {
    std::array<char,2*block_size> padding{};
    std::copy(tail.begin(),tail.end(),padding.begin());
    padding[tail.size()]=static_cast<char>(0x80);
    const std::size_t size=tail.size()<block_size-8?block_size:2*block_size;
    const auto bits=bytes*8;
    for(std::size_t i=0;i<8;++i) padding[size-1-i]=static_cast<char>((bits>>(i*8))&0xff);
    compress(h,padding.data());
    if(size==2*block_size) compress(h,padding.data()+block_size);
    constexpr char hex[]="0123456789abcdef";
    std::string out(8*h.size(),'0');
    std::size_t index=0;
    for(auto word:h)
        for(int shift=28;shift>=0;shift-=4)
            out[index++]=hex[(word>>shift)&0xf];
    return out;
}
}

detail::Sha256::Sha256():state_(initial_state) {}

void detail::Sha256::update(std::string_view text) {
    const auto pending=static_cast<std::size_t>(bytes_%block_size);
    bytes_+=text.size();
    if(pending) {
        const auto count=std::min(block_size-pending,text.size());
        std::copy_n(text.begin(),count,tail_.data()+pending);
        if(pending+count<block_size) return;
        compress(state_,tail_.data());
        text.remove_prefix(count);
    }
    while(text.size()>=block_size) {
        compress(state_,text.data());
        text.remove_prefix(block_size);
    }
    std::copy(text.begin(),text.end(),tail_.begin());
}

std::string detail::Sha256::digest() const {
    auto state=state_;
    return finish(state,{tail_.data(),static_cast<std::size_t>(bytes_%block_size)},bytes_);
}

std::string sha256(std::string_view text) {
    detail::Sha256 hash;
    hash.update(text);
    return hash.digest();
}

std::string sha256_file(const std::filesystem::path& path) {
    std::ifstream stream(path, std::ios::binary);
    if(!stream) invalid("Cannot hash input: "+path.string());
    detail::Sha256 hash;
    std::array<char,65536> chunk;
    while(true) {
        stream.read(chunk.data(),static_cast<std::streamsize>(chunk.size()));
        if(stream.bad() || (stream.fail() && !stream.eof())) invalid("Cannot read input for hashing: "+path.string());
        hash.update({chunk.data(),static_cast<std::size_t>(stream.gcount())});
        if(stream.eof()) return hash.digest();
    }
}
}
