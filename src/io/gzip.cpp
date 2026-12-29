#include "aioi/detail/gzip.hpp"
#include "aioi/error.hpp"
#include "aioi/sha256.hpp"
#include <algorithm>
#include <array>
#include <cerrno>
#include <fcntl.h>
#include <memory>
#include <ostream>
#include <span>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
#include <vector>
#include <zlib.h>

namespace aioi::detail {
namespace {
constexpr std::size_t chunk_size=65536;
// Anonymous blocks can be returned to the OS as the final string is
// assembled. Heap allocators can retain almost a second full copy in RSS.
constexpr std::size_t block_size=2*1024*1024;
struct Unmap {
    void operator()(char* block) const noexcept { ::munmap(block,block_size); }
};
using Block=std::unique_ptr<char[],Unmap>;
Block allocate_block() {
    void* p=::mmap(nullptr,block_size,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    if(p==MAP_FAILED) throw std::bad_alloc();
    return Block(static_cast<char*>(p));
}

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
    // Level 4 retains zlib's longer match search on repetitive root arrays
    // while reducing compression time on large history documents.
    std::unique_ptr<gzFile_s,decltype(&gzclose)> file(gzopen(path.c_str(),"wb4"),gzclose);
    if(!file) throw Error(ExitCode::resource,"Cannot create gzip output: "+path.string());
    GzipBuffer buffer(file.get());
    std::ostream stream(&buffer);
    write(stream);
    if(gzclose(file.release())!=Z_OK || !stream)
        throw Error(ExitCode::resource,"Cannot finish gzip output: "+path.string());
}

namespace {
// A null text destination counts decoded bytes, reusing the first buffer.
std::size_t stream_bytes(const std::filesystem::path& path,std::string* text,std::string* digest,
                         std::size_t limit,std::string_view limit_context) {
    int flags=O_RDONLY|O_CLOEXEC;
    if(!text) {
        std::error_code error;
        if(!std::filesystem::is_regular_file(path,error)) return 0;
        flags|=O_NONBLOCK|O_NOCTTY;
    }
    struct Descriptor {
        int fd;
        ~Descriptor() {if(fd>=0) ::close(fd);}
    } input{::open(path.c_str(),flags)};
    if(input.fd<0) invalid("Cannot open input: "+path.string());
    if(!text) {
        // A path can be replaced after the regular-file check. Never wait
        // for a writer or consume a substituted stream during preflight.
        struct stat status{};
        if(::fstat(input.fd,&status)<0) invalid("Cannot stat input: "+path.string());
        if(!S_ISREG(status.st_mode)) return 0;
    }
    const bool gzip=gzip_path(path);
    z_stream stream{};
    std::unique_ptr<z_stream,decltype(&inflateEnd)> cleanup(nullptr,inflateEnd);
    if(gzip) {
        // Gzip framing only. gzread also accepts plain files and ignores junk
        // after the last member, both of which would hide damaged inputs.
        check_inflate(inflateInit2(&stream,MAX_WBITS+16),path);
        cleanup.reset(&stream);
    }
    // Decode directly into non-growing blocks. A rejected stream never
    // needs a contiguous copy. On success release each block as we join it.
    std::array<char,chunk_size> raw,first;
    std::vector<Block> blocks;
    std::span<char> space(first);
    std::size_t total=0;
    if(text) limit=std::min(limit,text->max_size());
    auto destination=[&] {
        // Allow a one-byte probe, even at the exact limit. Empty members
        // and trailers must still be consumed and verified.
        const auto left=limit-total;
        if(!text) space=first;
        if(space.empty()) {
            auto& block=blocks.emplace_back(allocate_block());
            space={block.get(),block_size};
        }
        return space.size()>left?space.first(left+1):space;
    };
    auto commit=[&](std::size_t size) {
        if(size>limit-total)
            throw Error(ExitCode::resource,"Decoded input exceeds "+std::to_string(limit)+" bytes"+
                        std::string(limit_context)+": "+path.string());
        total+=size;
        space=space.subspan(size);
    };
    Sha256 hash;
    bool member_complete=false;
    // A short pipe read can already contain more than the entire allowance.
    // Process it immediately instead of waiting to fill a std::istream read.
    for(;;) {
        const auto buffer=gzip?std::span<char>(raw):destination();
        const auto n=::read(input.fd,buffer.data(),buffer.size());
        if(n<0 && errno==EINTR) continue;
        if(n<0) invalid("Cannot read input: "+path.string());
        if(!n) break;
        const auto count=static_cast<std::size_t>(n);
        if(digest) hash.update({buffer.data(),count});
        if(!gzip) {
            commit(count);
            continue;
        }
        stream.next_in=reinterpret_cast<Bytef*>(raw.data());
        stream.avail_in=static_cast<uInt>(count);
        while(stream.avail_in) {
            // Reset only when another byte arrives, even across read boundaries.
            // inflateReset preserves next_in and avail_in.
            if(member_complete) check_inflate(inflateReset(&stream),path);
            const auto output=destination();
            stream.next_out=reinterpret_cast<Bytef*>(output.data());
            stream.avail_out=static_cast<uInt>(output.size());
            const int code=inflate(&stream,Z_NO_FLUSH);
            check_inflate(code,path);
            commit(output.size()-stream.avail_out);
            member_complete=code==Z_STREAM_END;
        }
    }
    if(gzip && !member_complete) invalid("Empty or truncated gzip stream: "+path.string());
    if(digest) *digest=hash.digest();
    if(!text) return total;
    text->reserve(total);
    text->append(first.data(),std::min(total,first.size()));
    for(auto& block:blocks) {
        text->append(block.get(),std::min(total-text->size(),block_size));
        block.reset();
    }
    return total;
}
}

std::string read_bytes(const std::filesystem::path& path,std::string* digest,std::size_t limit,
                       std::string_view limit_context) {
    std::string text;
    stream_bytes(path,&text,digest,limit,limit_context);
    return text;
}

std::size_t count_regular_gzip(const std::filesystem::path& path,std::size_t limit) {
    return stream_bytes(path,nullptr,nullptr,limit," remaining under --memory-limit");
}
}
