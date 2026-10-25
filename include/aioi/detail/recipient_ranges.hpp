#pragma once
#include "aioi/tree.hpp"
#include <iterator>
#include <utility>

namespace aioi::detail {
// Exact uniform-incomparable membership, stored in O(species nodes) space.
// Iteration preserves ascending original NodeId order, including for trees
// whose node indices are not DFS ordered. No likelihood sums are reordered.
class RecipientRanges {
    struct Entry {std::size_t begin=0,end=0,count=0;};
    std::vector<Entry> entries_;
    bool contains(NodeId donor,NodeId target) const noexcept {
        const auto& a=entries_[donor];const auto& b=entries_[target];
        return !(a.begin<=b.begin&&b.begin<a.end)&&!(b.begin<=a.begin&&a.begin<b.end);
    }
public:
    explicit RecipientRanges(const Tree& tree):entries_(tree.nodes.size()) {
        struct Frame {NodeId id;std::size_t depth;bool closing;};
        std::vector<Frame> stack{{tree.root,0,false}};std::size_t tick=0;
        while(!stack.empty()) {
            const auto frame=stack.back();stack.pop_back();auto& entry=entries_.at(frame.id);
            if(frame.closing) {
                entry.end=tick;entry.count=entries_.size()-(entry.end-entry.begin)-frame.depth;
                continue;
            }
            entry.begin=tick++;stack.push_back({frame.id,frame.depth,true});
            const auto& children=tree.nodes.at(frame.id).children;
            for(auto it=children.rbegin();it!=children.rend();++it) stack.push_back({*it,frame.depth+1,false});
        }
    }
    class Range {
        const RecipientRanges* owner_;NodeId donor_;
    public:
        Range(const RecipientRanges* owner,NodeId donor):owner_(owner),donor_(donor) {}
        std::size_t size() const noexcept {return owner_->entries_[donor_].count;}
        bool empty() const noexcept {return size()==0;}
        class Iterator {
            const RecipientRanges* owner_=nullptr;NodeId donor_=0,current_=0;
            void seek() noexcept {
                while(current_<owner_->entries_.size()&&!owner_->contains(donor_,current_)) ++current_;
            }
        public:
            using value_type=NodeId;
            using difference_type=std::ptrdiff_t;
            using iterator_category=std::forward_iterator_tag;
            using pointer=void;
            using reference=NodeId;
            Iterator()=default;
            Iterator(const RecipientRanges* owner,NodeId donor,NodeId current):owner_(owner),donor_(donor),current_(current) {seek();}
            NodeId operator*() const noexcept {return current_;}
            Iterator& operator++() noexcept {++current_;seek();return *this;}
            Iterator operator++(int) noexcept {auto previous=*this;++*this;return previous;}
            bool operator==(const Iterator&) const = default;
        };
        Iterator begin() const noexcept {return {owner_,donor_,empty()?owner_->entries_.size():0};}
        Iterator end() const noexcept {return {owner_,donor_,owner_->entries_.size()};}
    };
    Range operator[](NodeId donor) const noexcept {return {this,donor};}
};
}
