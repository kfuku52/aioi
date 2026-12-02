#include "root_topology_text.hpp"
#include "aioi/detail/streamed_output.hpp"
#include "aioi/search.hpp"
#include <chrono>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <random>
#include <stdexcept>
#include <unistd.h>

namespace {
using namespace aioi;
namespace fs = std::filesystem;

void expect(bool value, const char* message) {
    if (!value) throw std::runtime_error(message);
}

std::size_t compare(const Tree& input, std::size_t chunk_limit, bool duplicate = false) {
    RootCandidates cursor(input);
    expect(cursor.next(), "Missing first root");
    detail::RootTopologyText text(cursor.tree(), chunk_limit);
    if (input.nodes.size() == 1 || duplicate) {
        expect(!text.available(), "Expected canonical fallback");
        return 1;
    }
    expect(text.available(), "Missing writer for binary tree");
    std::size_t count = 0;
    do {
        const auto& tree = cursor.tree();
        const auto& children = tree.nodes[tree.root].children;
        expect(text.render(children[0], children[1]) == json_string(canonical_newick(tree, false)),
               "Canonical JSON differs at a root edge");
        expect(text.render(children[1], children[0]) == json_string(canonical_newick(tree, false)),
               "Canonical JSON depends on endpoint order");
        ++count;
    } while (cursor.next());
    return count;
}

void publication() {
    const auto dir = fs::temp_directory_path() /
        ("aioi-root-output-" + std::to_string(getpid()) + "-" +
         std::to_string(std::chrono::steady_clock::now().time_since_epoch().count()));
    fs::create_directory(dir);
    struct Cleanup {
        fs::path path;
        ~Cleanup() { std::error_code error; fs::remove_all(path, error); }
    } cleanup{dir};
    const auto first = dir / "first", marker = dir / "marker", lock = dir / "lock";
    write_output_bundle({{first,"old member"}, {marker,"old marker"}}, lock, false, {});
    auto writer = [](std::ostream& out) { out << "new " << "generation"; };
    const auto fail = [](std::ostream& out) { out << "partial"; throw std::runtime_error("interrupted"); };
    bool interrupted = false;
    try {
        detail::write_streamed_output_bundle({{first,writer}, {marker,fail}}, lock, true, {});
    } catch (const std::runtime_error& error) {
        interrupted = std::string_view(error.what()) == "interrupted";
    }
    expect(interrupted && !fs::exists(lock), "Writer exception was not cleaned up");
    expect(read_text(first) == "old member" && read_text(marker) == "old marker",
           "Partial generation published after writer exception");
    detail::write_streamed_output_bundle({{first,writer},{marker,writer}}, lock, true, {});
    expect(read_text(first) == "new generation" && read_text(first) == read_text(marker),
           "Two destinations of the same streamed record differ");
    detail::write_streamed_output_bundle({{first,std::nullopt},{marker,writer}}, lock, true, {});
    expect(!fs::exists(first) && read_text(marker) == "new generation", "Obsolete output not withdrawn");
}
}

int main() try {
    using namespace aioi;
    std::size_t roots = 0;
    for (const auto* sample : {"a;", "(a,b);", "((a,'a'''),('a''''','b'));",
                              "[&U](('a,b','x''y'),c,(d,e));"}) {
        const auto tree = parse_newick(sample, false);
        for (auto limit : {0U, 8U, 512U}) roots += compare(tree, limit);
    }
    Tree same = parse_newick("((a,b),(c,d));", false);
    for (auto& n : same.nodes) if (n.leaf()) n.label = "same";
    roots += compare(same, 512, true);
    std::mt19937 random(931263);
    for (unsigned trial = 0; trial < 48; ++trial) {
        std::vector<std::string> clades;
        const unsigned tips = 5 + random() % 45;
        for (unsigned i = 0; i < tips; ++i) clades.push_back("t" + std::to_string(i));
        while (clades.size() > 1) {
            auto pick = [&] {
                std::swap(clades[random() % clades.size()], clades.back());
                auto s = std::move(clades.back()); clades.pop_back(); return s;
            };
            auto a = pick(); auto b = pick();
            clades.push_back("(" + a + "," + b + ")");
        }
        auto tree = parse_newick(clades.front() + ";", false);
        const std::string prefix = "'\",()\\\n\t";
        for (auto& node : tree.nodes) {
            if (node.leaf()) node.label = prefix.substr(0, random() % (prefix.size() + 1)) + node.label;
        }
        for (auto limit : {0U, 512U}) roots += compare(tree, limit);
    }
    std::string ladder = "t0";
    for (unsigned i = 1; i < 280; ++i) ladder = "(" + ladder + ",t" + std::to_string(i) + ")";
    roots += compare(parse_newick(ladder + ";",false), 512);
    publication();
    std::cout << roots << " root positions, both edge orders, exact escaped JSON and atomic publication\n";
    return 0;
} catch (const std::exception& error) {
    std::cerr << error.what() << '\n'; return 1;
}
