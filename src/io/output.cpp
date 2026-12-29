#include "aioi/detail/streamed_output.hpp"
#include "aioi/detail/gzip.hpp"
#include "aioi/output.hpp"
#include "aioi/sha256.hpp"
#include "aioi/error.hpp"
#include "aioi/json.hpp"
#include <algorithm>
#include <fstream>
#include <type_traits>
#include <unistd.h>

namespace aioi {
namespace fs = std::filesystem;

std::vector<fs::path> detail::OutputPrefix::opposite_paths() const {
    const OutputPrefix other{base,!gzip};
    std::vector<fs::path> paths{marker()+".gz"};
    for(const auto* suffix:analysis_suffixes) paths.emplace_back(other.data(suffix));
    for(const auto* suffix:history_suffixes) paths.emplace_back(other.data(suffix));
    return paths;
}

namespace {
void put(std::ostream& stream, std::string_view text) { stream << text; }
void put(std::ostream& stream, const detail::FileWriter& write) { write(stream); }
template<class Contents>
void write_file(const fs::path& path,const Contents& contents,bool gzip=false) {
    if(gzip) return detail::write_gzip(path,[&](std::ostream& stream){put(stream,contents);});
    std::ofstream stream(path,std::ios::binary);
    put(stream,contents);
    stream.close();
    if (!stream) throw Error(ExitCode::resource,"Cannot stage output: "+path.string());
}
}

void check_output_path(const fs::path& path, bool force, const std::vector<fs::path>& protected_paths) {
    if (path.empty()) invalid("Empty output path");
    const auto status=fs::symlink_status(path);
    if (fs::exists(status) && (!force || !fs::is_regular_file(status)))
        invalid("Output exists or is not a regular file: "+path.string());
    const auto target=fs::weakly_canonical(fs::absolute(path));
    for (const auto& input : protected_paths) {
        const auto other=fs::weakly_canonical(fs::absolute(input));
        // An explicit log must not create a reserved filename as a directory
        // or write inside a live writer's lock or recovery inventory.
        const auto [a,b]=std::mismatch(target.begin(),target.end(),other.begin(),other.end());
        if (a==target.end() || b==other.end() ||
            (fs::exists(status) && fs::exists(input) && fs::equivalent(path,input)))
            invalid("Output aliases an input or another output: "+path.string());
    }
}

namespace {
template<class File>
void publish_bundle(const std::vector<File>& files, const fs::path& lock, bool force,
                    const std::vector<fs::path>& inputs, const std::vector<fs::path>& reserved,
                    detail::OutputHashes* hashes=nullptr) try {
    if (files.empty() || !files.back().contents) throw std::logic_error("Missing output publication marker");
    const auto parent=fs::absolute(lock).parent_path();
    fs::create_directories(parent);
    if (!fs::create_directory(lock))
        throw Error(ExitCode::resource,"Output prefix is locked; inspect "+lock.string());

    const auto stage=lock/"files", pending=lock/"pending.json", committed=lock/"committed.json";
    auto slot=[&](std::size_t i, const char* ext) { return stage/(std::to_string(i)+ext); };
    bool prepared=false;
    std::size_t installed=0;
    try {
        auto protected_paths=inputs;
        for (const auto& path : reserved) {
            if (fs::exists(fs::symlink_status(path))) invalid("Reserved output exists: "+path.string());
            protected_paths.push_back(path);
        }
        fs::create_directory(stage);
        Json::Array inventory;
        for (std::size_t i=0; i<files.size(); ++i) {
            const auto& file=files[i];
            check_output_path(file.path,force,protected_paths);
            protected_paths.push_back(file.path);
            if (file.contents) {
                const auto staged=slot(i,".new");
                const auto gzip=detail::gzip_path(file.path);
                if constexpr(std::is_same_v<File,detail::StreamedOutputFile>) {
                    if(const auto* copy=std::get_if<detail::StagedCopy>(&*file.contents)) {
                        if(copy->index>=i || !files[copy->index].contents ||
                           detail::gzip_path(files[copy->index].path)!=gzip)
                            throw std::logic_error("Invalid staged output copy");
                        fs::copy_file(slot(copy->index,".new"),staged);
                    } else write_file(staged,std::get<detail::FileWriter>(*file.contents),gzip);
                } else write_file(staged,*file.contents,gzip);
                if(hashes && i+1<files.size()) {
                    try {
                        (*hashes)[file.path.filename().string()]=sha256_file(staged);
                    } catch(const Error&) {
                        throw Error(ExitCode::resource,"Cannot hash staged output: "+file.path.string());
                    }
                }
            }
            inventory.emplace_back(Json::Object{{"name",file.path.filename().string()},
                {"had_original",fs::exists(file.path)},{"write",file.contents.has_value()}});
        }
        write_file(lock/"preparing.json",Json(Json::Object{{"files",std::move(inventory)},
                   {"pid",static_cast<double>(getpid())}}).dump());
        fs::rename(lock/"preparing.json",pending);
        prepared=true;

        // Withdraw the old record first. A killed writer cannot leave an old
        // record advertising new sidecars. Publish the new record last.
        for (std::size_t i=files.size(); i-- > 0;)
            if (fs::exists(files[i].path)) fs::rename(files[i].path,slot(i,".old"));
        for (; installed<files.size(); ++installed)
            if (files[installed].contents) fs::rename(slot(installed,".new"),files[installed].path);
    } catch (...) {
        if (prepared) {
            std::error_code error;
            bool failed=false;
            while (installed) {
                const auto& file=files[--installed];
                if (file.contents) {
                    fs::remove(file.path,error);
                    failed |= bool(error);
                }
            }
            for (std::size_t i=0; i<files.size(); ++i) {
                // Keep the old marker private when a member could not be restored.
                if (failed && i+1==files.size()) break;
                if (fs::exists(slot(i,".old"),error)) fs::rename(slot(i,".old"),files[i].path,error);
                failed |= bool(error);
            }
            if (failed) throw Error(ExitCode::resource,"Output rollback incomplete; backups retained in "+lock.string());
            // Once the old generation is restored, everything remaining is scratch.
            fs::remove(pending);
        }
        fs::remove_all(lock);
        throw;
    }

    // The last .new has moved into place. Never roll back after this point.
    // Keep the receipt until backup cleanup has succeeded.
    try {
        fs::rename(pending,committed);
        fs::remove_all(stage);
        fs::remove(committed);
        fs::remove(lock);
    } catch (const fs::filesystem_error& error) {
        throw Error(ExitCode::resource,"Output bundle committed; cleanup failed at "+lock.string()+": "+error.what());
    }
} catch (const fs::filesystem_error& error) {
    throw Error(ExitCode::resource,error.what());
}
}
void write_output_bundle(const std::vector<OutputFile>& files,const fs::path& lock,bool force,
                         const std::vector<fs::path>& inputs,const std::vector<fs::path>& reserved) {
    publish_bundle(files,lock,force,inputs,reserved);
}
void detail::write_streamed_output_bundle(const std::vector<StreamedOutputFile>& files,const fs::path& lock,
        bool force,const std::vector<fs::path>& inputs,const std::vector<fs::path>& reserved,OutputHashes* hashes) {
    publish_bundle(files,lock,force,inputs,reserved,hashes);
}

}
