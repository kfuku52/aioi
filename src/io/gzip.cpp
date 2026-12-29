#include "aioi/detail/gzip.hpp"
#include "aioi/error.hpp"
#include "aioi/sha256.hpp"
#include <algorithm>
#include <array>
#include <fstream>
#include <memory>
#include <zlib.h>

namespace aioi::detail {
namespace {
constexpr std::size_t chunk_size=65536;
void check_inflate(int code,const std::filesystem::path& path) {
    if(code==Z_OK || code==Z_STREAM_END) return;
    if(code==Z_DATA_ERROR || code==Z_NEED_DICT || code==Z_BUF_ERROR)
        invalid("Invalid gzip stream: "+path.string());
    throw Error(ExitCode::resource,"Cannot decompress input: "+path.string());
}

// zlib buffers the writes. Bound each call even when a writer inserts a
// single string larger than the range of gzwrite's int return value.
class GzipBuffer final : public std::streambuf {
public:
    explicit GzipBuffer(gzFile file):file_(file) {}
private:
    gzFile file_;
    std::streamsize xsputn(const char* data,std::streamsize size) override {
        std::streamsize written=0;
        while(written<size) {
            const auto n=std::min<std::streamsize>(size-written,chunk_size);
            if(gzwrite(file_,data+written,static_cast<unsigned>(n))!=n) break;
            written+=n;
        }
        return written;
    }
    int_type overflow(int_type c) override {
        if(traits_type::eq_int_type(c,traits_type::eof())) return traits_type::not_eof(c);
        const char byte=traits_type::to_char_type(c);
        return xsputn(&byte,1)==1?c:traits_type::eof();
    }
};
}

void write_gzip(const std::filesystem::path& path,const std::function<void(std::ostream&)>& write) {
    std::unique_ptr<gzFile_s,decltype(&gzclose)> file(gzopen(path.c_str(),"wb"),gzclose);
    if(!file) throw Error(ExitCode::resource,"Cannot create gzip output: "+path.string());
    GzipBuffer buffer(file.get());
    std::ostream stream(&buffer);
    write(stream);
    if(gzclose(file.release())!=Z_OK || !stream)
        throw Error(ExitCode::resource,"Cannot finish gzip output: "+path.string());
}

std::string read_bytes(const std::filesystem::path& path,std::string* digest,std::size_t limit) {
    std::ifstream input(path,std::ios::binary);
    if(!input) invalid("Cannot open input: "+path.string());
    std::string text;
    const bool gzip=gzip_path(path);
    z_stream stream{};
    std::unique_ptr<z_stream,decltype(&inflateEnd)> cleanup(nullptr,inflateEnd);
    if(gzip) {
        // Gzip framing only. gzread also accepts plain files and ignores junk
        // after the last member, both of which would hide damaged inputs.
        check_inflate(inflateInit2(&stream,MAX_WBITS+16),path);
        cleanup.reset(&stream);
    } else {
        std::error_code error;
        const auto size=std::filesystem::file_size(path,error);
        if(!error && size<=16*1024*1024 && size<=limit)
            text.reserve(static_cast<std::size_t>(size));
    }
    auto append=[&](const char* data,std::size_t size) {
        if(size>limit-text.size())
            throw Error(ExitCode::resource,"Decoded input exceeds "+std::to_string(limit)+" bytes: "+path.string());
        text.append(data,size);
    };
    Sha256 hash;
    std::array<char,chunk_size> raw,decoded;
    bool member_complete=false;
    while(!input.eof()) {
        input.read(raw.data(),static_cast<std::streamsize>(raw.size()));
        if(input.bad() || (input.fail() && !input.eof())) invalid("Cannot read input: "+path.string());
        const auto count=static_cast<std::size_t>(input.gcount());
        if(digest) hash.update({raw.data(),count});
        if(!gzip) {
            append(raw.data(),count);
            continue;
        }
        stream.next_in=reinterpret_cast<Bytef*>(raw.data());
        stream.avail_in=static_cast<uInt>(count);
        while(stream.avail_in) {
            // Reset only when another byte arrives, even across read boundaries.
            // inflateReset preserves next_in and avail_in.
            if(member_complete) check_inflate(inflateReset(&stream),path);
            stream.next_out=reinterpret_cast<Bytef*>(decoded.data());
            stream.avail_out=static_cast<uInt>(decoded.size());
            const int code=inflate(&stream,Z_NO_FLUSH);
            check_inflate(code,path);
            append(decoded.data(),decoded.size()-stream.avail_out);
            member_complete=code==Z_STREAM_END;
        }
    }
    if(gzip && !member_complete) invalid("Empty or truncated gzip stream: "+path.string());
    if(digest) *digest=hash.digest();
    return text;
}
}
