#pragma once

#include "aioi/error.hpp"
#include "aioi/reconciliation.hpp"
#include <algorithm>
#include <bit>
#include <cfenv>
#include <cmath>
#include <cstdint>
#include <limits>
#include <map>
#include <numbers>
#include <optional>
#include <set>
#include <string>
#include <utility>
#include <vector>

namespace aioi::detail {

// One immutable source tree / rate generation per instance.
// Single-threaded scratch. A group includes v's stem and ALL edges below it.
// See docs/validation/clade_rec-20261223.md for the arithmetic contract.
class CladeRecBound {
    static constexpr double infinity = std::numeric_limits<double>::infinity();
    static constexpr double eps = std::numeric_limits<double>::epsilon();
    struct Unsafe {};
    static void require(bool ok) { if (!ok) throw Unsafe{}; }

    // x[depth(e)] * 2^power on the path from base to the species root.
    // No factorials here. Empty x denotes an exact zero (possible at D=0).
    struct Row {
        NodeId base = 0;
        std::int64_t power = 0;
        std::vector<double> x;
    };
    struct Branch {
        NodeId parent = 0;
        std::size_t depth = 0;
        double diagonal = 0, carry = 0; // carry from this branch to parent
    };
    struct Cache {
        std::optional<NodeId> cut;
        Row envelope;
    };

    const Tree& gene_;
    std::vector<NodeId> order_, first_, last_;
    std::vector<Branch> branch_;
    std::vector<Row> inside_, reduced_, stack_;
    std::vector<Cache> cache_;
    Row temporary_, ascent_;
    std::optional<NodeId> active_cut_;
    double speciation_ = 0, twice_dup_ = 0, prior_ = 0, correction_ = 0;
    double positive_log_ = 1, scale_error_ = 0, base_pad_ = 0, max_pad_ = 0;
    std::size_t hits_ = 0;
    bool ready_ = false;

    static bool arithmetic_ok() {
#ifdef __FAST_MATH__
        return false;
#else
        return std::numeric_limits<double>::is_iec559 && std::numeric_limits<double>::digits == 53 &&
               std::fegetround() == FE_TONEAREST;
#endif
    }

    // Validate links before walking them. Reverse right-first preorder gives
    // exactly the ordered postorder without relying on the node numbering.
    static std::vector<NodeId> layout(const Tree& tree) {
        const auto n = tree.nodes.size();
        require(!tree.unrooted && n <= 1000000 && tree.root < n && !tree.nodes[tree.root].parent);
        std::vector<NodeId> result, pending{tree.root};
        std::vector<bool> seen(n);
        std::set<std::string> tips;
        while (!pending.empty()) {
            const auto id = pending.back();
            pending.pop_back();
            require(!seen[id]);
            seen[id] = true;
            result.push_back(id);
            const auto& node = tree.nodes[id];
            if (node.leaf()) require(!node.label.empty() && tips.insert(node.label).second);
            else require(node.children.size() == 2);
            for (auto child : node.children) {
                require(child < n && tree.nodes[child].parent == id);
                pending.push_back(child);
            }
        }
        require(result.size() == n);
        std::reverse(result.begin(), result.end());
        return result;
    }

    static double up(double x) { return std::nextafter(x, infinity); }
    static double down(double x) { return std::nextafter(x, -infinity); }

    // Enclose both the production iterate and the minimal fixed point. For
    // T=0 each equation is a scalar quadratic once its children are known.
    std::size_t coefficients(const Tree& species, const std::vector<NodeId>& order,
                             const UndatedDtl& model, DtlParameters rates) {
        const auto n = order.size();
        branch_.resize(n);
        std::size_t height = 0;
        for (auto it = order.rbegin(); it != order.rend(); ++it) {
            if (*it == species.root) continue;
            auto& b = branch_[*it];
            b.parent = *species.nodes[*it].parent;
            b.depth = branch_[b.parent].depth + 1;
            height = std::max(height, b.depth);
        }
        const double den = down(down(1 + rates.duplication) + rates.loss);
        speciation_ = up(1 / den);
        twice_dup_ = rates.duplication == 0 ? 0 : 2 * up(rates.duplication / den);
        const double loss = up(rates.loss / den);
        require(den > 0 && speciation_ >= 0x1p-50 && speciation_ <= 2 &&
                loss >= 0x1p-50 && loss <= 2 && twice_dup_ < 1 &&
                (twice_dup_ == 0 || twice_dup_ >= 0x1p-50));
        const double q = 1. / static_cast<double>(n);
        prior_ = up(q);
        double z = 0;
        std::vector<double> e(n), ceiling(n);
        for (auto i : order) {
            const auto& c = species.nodes[i].children;
            double source = loss, children = 0;
            if (!c.empty()) {
                source = up(source + up(speciation_ * up(e[c[0]] * e[c[1]])));
                branch_[c[0]].carry = up(speciation_ * e[c[1]]);
                branch_[c[1]].carry = up(speciation_ * e[c[0]]);
                children = std::max(branch_[c[0]].carry * ceiling[c[0]],
                                    branch_[c[1]].carry * ceiling[c[1]]);
            }
            const double disc = down(1 - up(2 * twice_dup_ * source));
            require(disc > 0);
            // Rationalized smaller root, avoiding subtraction near zero.
            const double fixed = up(2 * source / down(1 + down(std::sqrt(disc))));
            const double iterate = model.extinction()[i];
            require(iterate > 0 && iterate <= 1 && fixed > 0);
            e[i] = std::max(iterate, std::min(1., fixed));
            const double diag = down(1 - up(twice_dup_ * e[i]));
            require(diag >= 0x1p-40);
            branch_[i].diagonal = diag;
            // A normalized production solve has at most one live child.
            ceiling[i] = ((4 + children) / diag) * (1 + 32 * eps);
            require(ceiling[i] <= 0x1p256);
            positive_log_ = std::max(positive_log_, 1. + std::ilogb(ceiling[i]));
            if (e[i] < 1) z = down(z + down(down(q) * down(1 - e[i])));
        }
        require(model.ascertainment_probability() > 0 && model.ascertainment_probability() <= 2);
        z = std::min(z, model.ascertainment_probability());
        require(z >= 0x1p-50);
        correction_ = -std::log(z);
        return height;
    }

    void corrections(const std::vector<std::size_t>& copies, std::size_t height,
                     std::size_t species_height) {
        // Use the very same log-factorial table as the optimized evaluator.
        // Check convexity so the local log ratios all have the same sign.
        const auto tips = (order_.size() + 1) / 2;
        const auto max_count = *std::max_element(copies.begin(), copies.end());
        const double bits = static_cast<double>(std::bit_width(max_count));
        std::vector<double> lg(max_count + 1);
        for (std::size_t i = 1; i <= max_count; ++i) {
            lg[i] = std::lgamma(static_cast<double>(i) + 1);
            require(lg[i] >= 0 && lg[i] <= static_cast<double>(i) * bits);
            if (i > 1) require(down(lg[i] - lg[i-1]) >= up(lg[i-1] - lg[i-2]));
        }
        require(lg[1] == 0);
        double labels = 0, via_logs = 0;
        double repeated = 0;
        for (auto count : copies) if (count > 1) {
            ++repeated;
            labels = down(labels + lg[count]);
            for (std::size_t i = 2; i <= count; ++i) {
                const auto term = down(std::log(static_cast<double>(i)) * (1 - 64 * eps));
                via_logs = down(via_logs + term);
            }
        }
        correction_ -= std::min(labels, via_logs);
        // Log-domain error budget, including the production arithmetic.
        // h bounds the number of levels after a cut and regraft. a bounds
        // the whole family label correction. See the validation note.
        const double h = 2 * static_cast<double>(height) + 3;
        const double a = static_cast<double>(tips) * bits;
        const double g = static_cast<double>(order_.size());
        const double s = static_cast<double>(branch_.size());
        // Sum |log M| = 2 sum (log M)+ - sum log M. Bound the positive
        // part at setup. The final exponent covers the signed sum at query.
        scale_error_ = eps * (2 * h + 96);
        base_pad_ = eps * (64 * (static_cast<double>(species_height) + 1) * g + 8 * (s + 1)
                          + (12 * h + 2 * repeated + 128) * a)
                    + scale_error_ * (2 * positive_log_ * g + g + 256);
        require(std::isfinite(correction_) && base_pad_ < .01);
    }

    NodeId lca(NodeId a, NodeId b) const {
        while (branch_[a].depth > branch_[b].depth) a = branch_[a].parent;
        while (branch_[b].depth > branch_[a].depth) b = branch_[b].parent;
        while (a != b) {
            a = branch_[a].parent;
            b = branch_[b].parent;
        }
        return a;
    }

    // Solve the triangular hidden system from the LCA up. At the LCA
    // the extra source is either the tip observation or the unique live
    // assignment of children to opposite species branches. Above it only
    // duplication and propagation with an extinct sibling can contribute.
    void solve(Row& out, double source, const Row* a = nullptr, const Row* b = nullptr) const {
        auto i = out.base;
        out.x.resize(branch_[i].depth + 1);
        double largest = 0, smallest = infinity;
        for (;;) {
            const auto& edge = branch_[i];
            const auto k = edge.depth;
            if (a) source += twice_dup_ * a->x[k] * b->x[k];
            const double value = source / edge.diagonal;
            require(value >= 0x1p-880 && value <= 0x1p256);
            out.x[k] = value;
            smallest = std::min(smallest, value);
            largest = std::max(largest, value);
            if (!k) break;
            source = edge.carry * value;
            i = edge.parent;
        }
        int shift = 0;
        std::frexp(largest, &shift);
        const double scale = std::ldexp(1., -shift);
        require(smallest * scale >= 0x1p-400);
        for (auto& x : out.x) x *= scale;
        out.power += shift;
    }

    void join(Row& out, const Row& a, const Row& b) const {
        out.base = lca(a.base, b.base);
        const bool split = out.base != a.base && out.base != b.base;
        if (a.x.empty() || b.x.empty() || (!split && twice_dup_ == 0)) {
            out.x.clear();
            out.power = 0;
            return;
        }
        const auto k = branch_[out.base].depth + 1;
        const double source = split ? speciation_ * (a.x[k] * b.x[k]) : 0.;
        out.power = a.power + b.power;
        solve(out, source, &a, &b);
    }

    static void maximize(Row& best, Row& other) {
        if (other.x.empty()) return;
        if (best.x.empty() || best.power < other.power) std::swap(best, other);
        if (other.x.empty()) return;
        require(best.base == other.base && best.x.size() == other.x.size());
        const auto gap = best.power - other.power;
        if (gap >= 400) return; // other.x < 1, best.x >= 2^-400, strict dominance
        const double scale = std::ldexp(1., -static_cast<int>(gap));
        for (std::size_t j = 0; j < best.x.size(); ++j)
            best.x[j] = std::max(best.x[j], scale * other.x[j]);
    }

    bool contains(NodeId ancestor, NodeId node) const {
        return first_[ancestor] <= last_[node] && last_[node] <= last_[ancestor];
    }
    NodeId parent(NodeId node) const { return *gene_.nodes[node].parent; }
    NodeId sibling(NodeId node) const {
        const auto& c = gene_.nodes[parent(node)].children;
        return c[c[0] == node ? 1 : 0];
    }

    // Only ancestors of the suppressed parent need new inside messages.
    void prepare_cut(NodeId cut) {
        if (active_cut_ == cut) return;
        active_cut_.reset();
        auto i = parent(cut);
        reduced_[i] = inside_[sibling(cut)];
        while (parent(i) != gene_.root) {
            join(reduced_[parent(i)], reduced_[i], inside_[sibling(i)]);
            i = parent(i);
        }
        active_cut_ = cut;
    }

    // Fixed-size (one per target) lazy cache across cuts. Homogeneity lets
    // identical dyadic profiles share an envelope even at different powers.
    void envelope(NodeId cut, NodeId v) {
        auto& entry = cache_[v];
        const auto& graft = inside_[cut];
        if (entry.cut) {
            const auto& old = inside_[*entry.cut];
            if (graft.base == old.base && graft.x == old.x) {
                ascent_ = entry.envelope;
                ascent_.power += graft.power - old.power;
                ++hits_;
                return;
            }
        }
        std::size_t top = 0;
        for (auto j = first_[v]; j <= last_[v]; ++j) {
            const auto id = order_[j];
            const auto& c = gene_.nodes[id].children;
            if (c.empty()) {
                join(stack_[top++], graft, inside_[id]);
                continue;
            }
            top -= 2;
            join(ascent_, graft, inside_[id]);
            join(temporary_, stack_[top], inside_[c[1]]);
            maximize(ascent_, temporary_);
            join(temporary_, stack_[top+1], inside_[c[0]]);
            maximize(ascent_, temporary_);
            std::swap(stack_[top++], ascent_);
        }
        std::swap(ascent_, stack_[0]);
        entry.envelope = ascent_;
        entry.cut = cut;
    }

    CladeRecBound(const Tree& gene, const Tree& species,
                  const std::map<std::string,std::string>& mapping, DtlParameters rates,
                  const UndatedDtl* model, const QualityResult* quality)
        : gene_(gene) {
        try {
            require(arithmetic_ok() && rates.transfer == 0 && rates.duplication >= 0 &&
                    rates.loss > 0 && std::isfinite(rates.duplication + rates.loss));
            order_ = layout(gene);
            const auto species_order = layout(species);
            const auto n = order_.size();
            std::map<std::string, NodeId> tips;
            for (auto i : species_order) if (species.nodes[i].leaf()) {
                const auto& label = species.nodes[i].label;
                if (quality) {
                    auto it = quality->species.find(label);
                    require(it != quality->species.end() && it->second.detection == 1);
                }
                tips.emplace(label, i);
            }
            require(mapping.size() == (n + 1) / 2);
            // Standalone callers need a certificate. Search already has one
            // for this exact generation, including its extinction iterate.
            std::optional<UndatedDtl> certificate;
            if (!model) model = &certificate.emplace(species, *quality, mapping, rates);
            const auto species_height = coefficients(species, species_order, *model, rates);
            std::vector<std::size_t> copies(species_order.size()), depth(n);
            first_.resize(n);
            last_.resize(n);
            inside_.resize(n);
            std::size_t cells = 0, height = 0;
            for (std::size_t j = 0; j < n; ++j) {
                const auto i = order_[j];
                const auto& node = gene.nodes[i];
                auto& row = inside_[i];
                last_[i] = j;
                if (node.leaf()) {
                    first_[i] = j;
                    auto it = mapping.find(node.label);
                    require(it != mapping.end() && tips.contains(it->second));
                    row.base = tips.at(it->second);
                    ++copies[row.base];
                    solve(row, speciation_);
                } else {
                    const auto a = node.children[0], b = node.children[1];
                    first_[i] = first_[a];
                    depth[i] = 1 + std::max(depth[a], depth[b]);
                    height = std::max(height, depth[i]);
                    join(row, inside_[a], inside_[b]);
                }
                cells += branch_[row.base].depth + 1;
                require(cells <= 8000000);
            }
            corrections(copies, height, species_height);
            reduced_.resize(n);
            stack_.resize(height + 1);
            cache_.resize(n);
            ready_ = true;
        } catch (const Unsafe&) {
            // Keep ready_ false. No queries can consume partial setup.
        } catch (const aioi::Error&) {
            // Invalid process or a failed production certificate/solver.
        }
    }

public:
    CladeRecBound(const Tree& gene, const Tree& species, const QualityResult& quality,
                  const std::map<std::string,std::string>& mapping, DtlParameters rates)
        : CladeRecBound(gene, species, mapping, rates, nullptr, &quality) {}

    static std::unique_ptr<CladeRecBound> make(const Tree&, const UndatedDtl&);

    std::span<const NodeId> subtree(NodeId v) const {
        if (!ready_ || v >= order_.size()) return {};
        return {order_.data() + first_[v], last_[v] - first_[v] + 1};
    }

    bool eligible(NodeId cut, NodeId v) const {
        if (!ready_ || cut >= order_.size() || v >= order_.size() ||
            cut == gene_.root || v == gene_.root || parent(cut) == gene_.root ||
            contains(cut, v) || contains(v, cut)) return false;
        const auto s = sibling(cut);
        return v != s && parent(v) != s && parent(v) != parent(parent(cut));
    }
    std::size_t cache_hits() const { return hits_; }
    double rounding_pad() const { return max_pad_; }

    double upper(NodeId cut, NodeId v) { return evaluate_upper(cut, v, false); }
    double stem_upper(NodeId cut, NodeId v) { return evaluate_upper(cut, v, true); }

private:
    double evaluate_upper(NodeId cut, NodeId v, bool stem_only) {
        if (!eligible(cut, v) || !arithmetic_ok()) return infinity;
        try {
            prepare_cut(cut);
            // The stem alone is the first alternative in envelope(). It
            // needs the same reduced outside path and numerical allowance.
            if (stem_only) join(ascent_, inside_[cut], inside_[v]);
            else envelope(cut, v);
            // Apply the outside functional by ascending in the reduced tree.
            for (auto i = v; i != gene_.root; i = parent(i)) {
                if (parent(i) == parent(cut)) continue;
                const auto s = sibling(i);
                join(temporary_, ascent_, contains(s, cut) ? reduced_[s] : inside_[s]);
                std::swap(temporary_, ascent_);
            }
            if (ascent_.x.empty()) return infinity;
            double mass = 0;
            for (double value : ascent_.x) mass += prior_ * value;
            require(mass > 0 && std::isfinite(mass));
            const double power = static_cast<double>(ascent_.power);
            const double pad = base_pad_ + scale_error_ * std::abs(power);
            require(pad < .01);
            const double score = std::log(mass) + power * std::numbers::ln2 + correction_;
            require(std::isfinite(score));
            max_pad_ = std::max(max_pad_, pad);
            return up(score + pad);
        } catch (const Unsafe&) {
            return infinity;
        }
    }
};

} // namespace aioi::detail
