#pragma once
#include "aioi/error.hpp"
#include "aioi/json.hpp"
#include "aioi/memory.hpp"
#include "aioi/likelihood.hpp"
#include <algorithm>
#include <limits>
#include <string_view>

namespace aioi::detail {
// Estimates include capacity growth and allocator overhead. Use checked
// operations even for label sizes, which are controlled by the input.
inline std::size_t support_add(std::size_t a,std::size_t b) {
    if(b>std::numeric_limits<std::size_t>::max()-a)
        throw Error(ExitCode::resource,"Support size overflow");
    return a+b;
}
inline std::size_t support_mul(std::size_t a,std::size_t b) {
    if(b && a>std::numeric_limits<std::size_t>::max()/b)
        throw Error(ExitCode::resource,"Support size overflow");
    return a*b;
}
inline std::size_t path_storage(std::string_view text) {
    // Count without copying. Allow for lock/staging suffixes, string capacity
    // and libstdc++'s separately allocated components, including their names.
    const auto separators=static_cast<std::size_t>(std::count(text.begin(),text.end(),'/'));
    return support_add(support_mul(128,support_add(separators,4)),
                       support_mul(4,support_add(text.size(),64)));
}
inline std::size_t support_baseline(const MemoryBudget& budget) {
    // Without RSS, do not assume any planned memory has been released.
    return process_resident_bytes().value_or(budget.plan().planned_peak);
}

// An array of small numbers or objects can cost much more than the
// encoded stream. Charge both the decoded bytes and structural values.
inline std::size_t json_expansion(std::string_view text) {
    const auto values=support_add(1,json_delimiters(text));
    return support_add(support_mul(12,text.size()),support_mul(512,values));
}

// In addition to the decoded byte allowance, charge structural allocations
// before calling any of the parsers. Count delimiters even inside labels.
inline std::size_t input_structure(std::string_view role,std::string_view text) {
    auto count=[&](char c) {return static_cast<std::size_t>(std::count(text.begin(),text.end(),c));};
    if(role=="gene_tree" || role=="species_tree")
        return support_mul(1024,support_add(1,support_add(count('('),count(','))));
    if(role=="alignment") return support_mul(1024,count('>'));
    if(role!="mapping" && role!="species_quality" && role!="species_metadata") return 0;
    // parse_tsv copies every column name into every row map. Account for
    // that even on malformed inputs and for copies kept by quality validation.
    const auto header=text.substr(0,text.find('\n'));
    const auto rows=support_add(1,count('\n'));
    const auto cells=support_add(rows,count('\t'));
    return support_add(support_mul(512,support_add(rows,cells)),
                       support_mul(4,support_mul(rows,header.size())));
}

class SupportMemory {
    const MemoryBudget* budget_=MemoryBudget::current();
    std::size_t baseline_=0,retained_=0,root_=0,transient_=0;
    void admit() const {
        budget_->admit_support(baseline_,support_add(retained_,support_add(root_,transient_)));
        MemoryBudget::poll();
    }
public:
    explicit operator bool() const {return budget_!=nullptr;}
    void retain(std::size_t bytes) {
        retained_=support_add(retained_,bytes);
        admit();
    }
    void draw(std::size_t bytes) {
        transient_=support_add(transient_,bytes);
        admit();
    }
    void next_draw() {transient_=0;MemoryBudget::poll();}
    void release_root() {transient_=root_=0;}
    // Calls survive until publication. Per-call parsing, annotation and
    // initializer-list copies are released before the next call is built.
    void report_call(std::size_t retained,std::size_t scratch) {
        transient_=scratch;
        retain(retained);
    }
    void check() const {if(budget_) budget_->check_peak();}
    static std::size_t labels(const std::vector<std::string>& names) {
        std::size_t bytes=0;
        for(const auto& name:names) bytes=support_add(bytes,support_add(128,support_mul(2,name.size())));
        return bytes;
    }
    SupportMemory(const Tree& species,const Tree& gene,bool sampled) {
        if(!budget_) return;
        check();
        baseline_=support_baseline(*budget_);
        const auto n=species.nodes.size(),g=gene.nodes.size();
        // Native backend, dense fallback, primitive recipients, log rates,
        // candidate trees, root allocation audit, scratch and output buffers.
        retain(4*1024*1024);
        if(!sampled) return;
        retain(support_mul(128,support_mul(n,n)));
        retain(support_mul(8192,support_add(n,g)));
        retain(support_mul(64,support_mul(n,g)));
        for(const auto& node:species.nodes)
            retain(support_mul(support_add(128,support_mul(node.label.size(),2)),n));
        // One large transient feature can include repeated clades and JSON
        // escaping. Persistent clades and features are charged separately.
        for(const auto* tree:{&species,&gene})
            for(const auto& node:tree->nodes) retain(support_mul(256,node.label.size()));
    }
    void begin_root(const Tree& gene,std::size_t species,double eta) {
        if(!budget_) return;
        check();
        std::vector<std::size_t> clades(gene.nodes.size());
        for(auto id:postorder(gene)) {
            const auto& node=gene.nodes[id];
            auto& bytes=clades[id];
            // F, base B and two inner/outer pairs per eligible child.
            std::size_t rows=1;
            if(node.leaf()) bytes=support_add(128,support_mul(2,node.label.size()));
            else {
                ++rows;
                for(auto child:node.children) {
                    bytes=support_add(bytes,clades[child]);
                    if(eta>0 && !gene.nodes[child].leaf()) rows+=4;
                }
            }
            const auto row=support_add(bytes,support_add(2048,support_mul(24,species)));
            root_=support_add(root_,support_mul(rows,row));
        }
        // The allocator can retain pages after a root goes out of scope.
        // Check both current headroom and the full logical live estimate.
        budget_->admit_support(support_baseline(*budget_),root_);
        admit();
    }
};
}
