#pragma once
#include "aioi/likelihood.hpp"
#include <algorithm>
#include <array>
#include <limits>
#include <stdexcept>

namespace aioi::detail {

// Write canonical, branch-length-free Newick as a JSON string for every edge
// of the same unrooted tree. Small directed subtrees can be appended verbatim.
class RootTopologyText {
    using Index = std::size_t;
    static constexpr Index absent = std::numeric_limits<Index>::max();
    struct Piece {
        Index depth = 0, first = absent;
        std::array<Index, 2> children{absent, absent};
        std::string text;
    };

  public:
    explicit RootTopologyText(const Tree &original, std::size_t chunk_limit)
        : chunk_limit_(chunk_limit), parent_(original.nodes.size(), absent), down_(original.nodes.size(), absent), up_(original.nodes.size(), absent),
          labels_(original.nodes.size()) {
        const auto &root = original.nodes.at(original.root);
        if (original.unrooted || root.children.size() != 2)
            return;
        // A long caterpillar may exceed the call stack. The reverse of a
        // root-first traversal visits both children before their parent.
        std::vector<NodeId> order{original.root};
        for (Index i = 0; i < order.size(); ++i) {
            const auto &children = original.nodes[order[i]].children;
            order.insert(order.end(), children.begin(), children.end());
        }
        std::reverse(order.begin(), order.end());
        std::vector<std::string_view> unique;
        for (auto node : order) {
            const auto &value = original.nodes[node];
            parent_[node] = value.parent.value_or(absent);
            if (value.leaf()) {
                auto &key = labels_[node];
                key = "'";
                for (char c : value.label) {
                    key += c;
                    if (c == '\'')
                        key += c;
                }
                key += "',";
                unique.emplace_back(key);
            } else if (value.children.size() != 2)
                return;
        }
        std::sort(unique.begin(), unique.end());
        if (std::adjacent_find(unique.begin(), unique.end()) != unique.end())
            return;
        pieces_.reserve(2 * order.size());
        for (auto node : order) {
            if (node == original.root)
                continue;
            const auto &children = original.nodes[node].children;
            if (children.empty()) {
                auto key = std::string_view(labels_[node]);
                key.remove_suffix(1);
                auto encoded = json_string(key);
                Piece leaf;
                leaf.first = node;
                leaf.text = encoded.substr(1, encoded.size() - 2);
                down_[node] = pieces_.size();
                pieces_.push_back(std::move(leaf));
            } else
                down_[node] = join(down_[children[0]], down_[children[1]]);
        }
        const auto a = root.children[0], b = root.children[1];
        up_[a] = down_[b];
        up_[b] = down_[a];
        for (auto it = order.rbegin(); it != order.rend(); ++it) {
            const auto node = *it;
            const auto &children = original.nodes[node].children;
            if (node == original.root || children.empty())
                continue;
            up_[children[0]] = join(up_[node], down_[children[1]]);
            up_[children[1]] = join(up_[node], down_[children[0]]);
        }
        available_ = true;
    }
    bool available() const noexcept { return available_; }

    // The two endpoints use the stable node ids of the root-candidate cursor.
    std::string_view render(NodeId a, NodeId b) {
        Index left = down_.at(a), right = up_.at(a);
        if (parent_.at(b) == a) {
            left = down_[b];
            right = up_[b];
        }
        if (less(right, left))
            std::swap(left, right);
        output_ = "\"(";
        append(left);
        output_ += ',';
        append(right);
        output_ += ");\"";
        return output_;
    }

  private:
    // Between two distinct clades, the first differing token is either a
    // leaf quote versus an opening parenthesis, or the first distinct label.
    bool less(Index a, Index b) const {
        const Piece &x = pieces_[a];
        const Piece &y = pieces_[b];
        if (x.depth != y.depth)
            return x.depth < y.depth;
        auto l = std::string_view(labels_[x.first]), r = std::string_view(labels_[y.first]);
        // After the first leaf of a binary internal clade comes a comma.
        // It affects lexical order when a longer label continues with a quote.
        if (!x.depth) {
            l.remove_suffix(1);
            r.remove_suffix(1);
        }
        return l < r;
    }
    Index join(Index a, Index b) {
        if (less(b, a))
            std::swap(a, b);
        const auto &l = pieces_[a];
        const auto &r = pieces_[b];
        Piece result;
        result.depth = 1 + l.depth;
        result.first = l.first;
        result.children = {a, b};
        if (!l.text.empty() && !r.text.empty() && l.text.size() + r.text.size() + 3 <= chunk_limit_) {
            result.text.reserve(l.text.size() + r.text.size() + 3);
            result.text += '(';
            result.text += l.text;
            result.text += ',';
            result.text += r.text;
            result.text += ')';
        }
        const auto id = pieces_.size();
        pieces_.push_back(std::move(result));
        return id;
    }
    void append(Index id) {
        // Keep deep caterpillars off the process call stack.
        stack_.clear();
        stack_.push_back({id, 0});
        while (!stack_.empty()) {
            auto &frame = stack_.back();
            const auto &node = pieces_[frame.first];
            if (!node.text.empty()) {
                output_ += node.text;
                stack_.pop_back();
                continue;
            }
            if (frame.second == 2) {
                output_ += ')';
                stack_.pop_back();
                continue;
            }
            output_ += frame.second == 0 ? '(' : ',';
            const auto child = node.children[frame.second++];
            stack_.push_back({child, 0});
        }
    }
    const std::size_t chunk_limit_;
    std::vector<Index> parent_, down_, up_;
    std::vector<std::string> labels_;
    std::vector<Piece> pieces_;
    std::string output_;
    std::vector<std::pair<Index, unsigned>> stack_;
    bool available_ = false;
};
} // namespace aioi::detail
