#include "aioi/tree.hpp"
#include "aioi/input.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <array>
#include <cctype>
#include <cmath>
#include <limits>
#include <set>

namespace aioi {
namespace {
class Parser {
public:
    explicit Parser(std::string_view text) : text_(text) {}
    Tree parse(bool species) {
        skip();
        if (species && explicitly_unrooted_ == true) invalid("Species tree is explicitly marked unrooted ([&U])");
        tree_.unrooted = explicitly_unrooted_.value_or(false);
        if (pos_ == text_.size()) invalid("Empty Newick input");
        tree_.root = subtree(0);
        skip();
        if (pos_ == text_.size() || text_[pos_] != ';') invalid("Newick must end with a semicolon");
        ++pos_; skip();
        if (pos_ != text_.size()) invalid("Expected exactly one Newick tree");
        std::set<std::string> labels;
        for (NodeId i = 0; i < tree_.nodes.size(); ++i) {
            const auto& node = tree_.nodes[i];
            if (node.leaf() && node.label.empty()) invalid("Newick leaf has an empty ID");
            if (!node.label.empty() && !labels.insert(node.label).second) invalid("Duplicate Newick node ID: " + node.label);
            if (!node.leaf() && node.children.size() != 2) {
                if (!species && i == tree_.root && node.children.size() == 3) tree_.unrooted = true;
                else unsupported("Only binary trees are supported (gene root may have three children)");
            }
        }
        if (explicitly_unrooted_ == false && tree_.unrooted) invalid("Rooted marker [&R] conflicts with a trifurcating gene root");
        return std::move(tree_);
    }
private:
    std::string_view text_;
    std::size_t pos_ = 0;
    Tree tree_;
    std::optional<bool> explicitly_unrooted_;
    void skip() {
        while (pos_ < text_.size()) {
            if (std::isspace(static_cast<unsigned char>(text_[pos_]))) { ++pos_; continue; }
            if (text_[pos_] != '[') break;
            const auto start = pos_;
            std::size_t depth = 1; ++pos_;
            while (pos_ < text_.size() && depth) {
                if (text_[pos_] == '[') ++depth;
                else if (text_[pos_] == ']') --depth;
                ++pos_;
            }
            if (depth) invalid("Unclosed Newick comment");
            if (tree_.nodes.empty()) {
                const auto comment = text_.substr(start,pos_-start);
                if (comment == "[&U]" || comment == "[&R]") {
                    const bool unrooted = comment == "[&U]";
                    if (explicitly_unrooted_ && *explicitly_unrooted_ != unrooted) invalid("Conflicting Newick rooting markers");
                    explicitly_unrooted_ = unrooted;
                }
            }
        }
    }
    std::string label() {
        skip(); std::string out;
        if (pos_ == text_.size()) return out;
        if (text_[pos_] == '\'') {
            ++pos_;
            while (pos_ < text_.size()) {
                const char c = text_[pos_++];
                if (c != '\'') { out += c; continue; }
                if (pos_ < text_.size() && text_[pos_] == '\'') { out += '\''; ++pos_; continue; }
                return out;
            }
            invalid("Unclosed quoted Newick label");
        }
        while (pos_ < text_.size()) {
            char c = text_[pos_];
            if (std::isspace(static_cast<unsigned char>(c)) || std::string_view("(),:;[]").find(c) != std::string_view::npos) break;
            out += c; ++pos_;
        }
        return out;
    }
    NodeId subtree(std::size_t depth) {
        if (depth > 512) throw Error(ExitCode::resource, "Newick nesting exceeds the M0 parser limit of 512");
        skip();
        const NodeId id = tree_.nodes.size();
        tree_.nodes.emplace_back();
        if (pos_ < text_.size() && text_[pos_] == '(') {
            ++pos_;
            for (;;) {
                const auto child = subtree(depth + 1);
                tree_.nodes[id].children.push_back(child);
                tree_.nodes[child].parent = id;
                skip();
                if (pos_ == text_.size()) invalid("Unclosed Newick group");
                const char c = text_[pos_++];
                if (c == ')') break;
                if (c != ',') invalid("Expected comma or closing parenthesis in Newick");
            }
        }
        tree_.nodes[id].label = label(); skip();
        if (pos_ < text_.size() && text_[pos_] == ':') {
            ++pos_; skip();
            const auto start = pos_;
            while (pos_ < text_.size() && !std::isspace(static_cast<unsigned char>(text_[pos_])) &&
                   std::string_view(",);[").find(text_[pos_]) == std::string_view::npos) ++pos_;
            const double length = parse_number(text_.substr(start, pos_ - start), "Newick branch length");
            if (length < 0) invalid("Negative Newick branch length");
            tree_.nodes[id].length = length;
        }
        return id;
    }
};
}
std::vector<std::string> Tree::leaf_labels() const {
    std::vector<std::string> labels;
    for (const auto& node : nodes) if (node.leaf()) labels.push_back(node.label);
    std::sort(labels.begin(), labels.end());
    return labels;
}
Tree parse_newick(std::string_view text, bool species_tree) { return Parser(text).parse(species_tree); }
double validate_ultrametric(const Tree& tree, double tolerance) {
    std::vector<NodeId> order{tree.root};
    order.reserve(tree.nodes.size());
    for (std::size_t i = 0; i < order.size(); ++i) {
        if (order[i] >= tree.nodes.size()) invalid("Invalid species tree node");
        const auto& children = tree.nodes[order[i]].children;
        if (children.size() > tree.nodes.size() - order.size())
            invalid("Invalid species tree topology");
        order.insert(order.end(),children.begin(),children.end());
    }
    std::vector<std::array<double,2>> ranges(tree.nodes.size());
    for (auto i = order.rbegin(); i != order.rend(); ++i) {
        const auto& node = tree.nodes[*i];
        if (node.leaf()) continue;
        double youngest = std::numeric_limits<double>::infinity(), oldest = 0;
        for (const auto child : node.children) {
            const auto length = tree.nodes[child].length;
            if (!length) invalid("Time units require every non-root species branch length");
            const auto [minimum,maximum] = ranges[child];
            const auto longest = maximum + *length;
            if (!std::isfinite(longest)) invalid("Species tree height overflow");
            youngest = std::min(youngest,minimum + *length);
            oldest = std::max(oldest,longest);
        }
        if (oldest - youngest > tolerance * std::max(1.0,oldest))
            invalid("Time-unit species tree is not ultrametric; provide explicit node ages or correct lengths");
        ranges[*i] = {youngest,oldest};
    }
    return ranges[tree.root][1];
}
}
