#include "aioi/detail/dtl_graft.hpp"
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/error.hpp"
#include "aioi/likelihood.hpp"
#include "aioi/timing.hpp"
#include <algorithm>
#include <cmath>
#include <future>
#include <limits>

namespace aioi::detail {
namespace {
constexpr double impossible = -std::numeric_limits<double>::infinity();
}
DtlGraftLikelihood::DtlGraftLikelihood(const Tree& tree, DtlGraftModel model, unsigned workers,
                                       std::size_t radius)
    : tree_(tree), model_(std::move(model)), count_(model_.origin.size()), inside_(tree.nodes.size()),
      radius_(radius), order_(postorder(tree)), workers_(std::clamp(workers, 1u, 4u)) {
    if (count_ > max_states)
        throw std::logic_error("Ineligible species layout for DTL graft scoring");
    transposed_inverse_.resize(count_ * count_);
    for (std::size_t i = 0; i < count_; ++i)
        for (std::size_t j = 0; j < count_; ++j)
            transposed_inverse_[j * count_ + i] = model_.inverse[i * count_ + j];
    std::vector<unsigned> copies(count_);
    for (auto id : order_) {
        const auto& node = tree.nodes[id];
        if (node.leaf()) {
            const auto species = model_.gene_species[id];
            ++copies[species];
            Row rhs{};
            rhs[species] = model_.speciation[species] * model_.detection[species];
            auto& tip = inside_[id];
            multiply(rhs, tip.value, false);
            tip.scale = normalize(tip.value);
            means(tip);
        } else
            inside_[id] = join(inside_[node.children[0]], inside_[node.children[1]]);
        if (node.parent && *node.parent != tree.root)
            cuts_.push_back(id);
    }
    Row origin{};
    std::copy(model_.origin.begin(), model_.origin.end(), origin.begin());
    multiply(origin, root_.adjoint, true);
    root_.scale = normalize(root_.adjoint);
    if (radius_) {
        outside_.resize(tree.nodes.size());
        outside_[tree.root] = root_;
        for (auto it = order_.rbegin(); it != order_.rend(); ++it) {
            const auto& children = tree.nodes[*it].children;
            if (children.empty())
                continue;
            const auto left = children[0], right = children[1];
            outside_child(outside_[*it], inside_[right], outside_[left]);
            outside_child(outside_[*it], inside_[left], outside_[right]);
        }
    }
    // The label factors in the joins telescope to one inverse factorial per
    // represented species. This constant is shared by every rooted candidate.
    for (auto n : copies)
        label_factor_ -= std::lgamma(n + 1.);
}
double DtlGraftLikelihood::normalize(Row& row) const {
    const double peak = *std::max_element(row.begin(), row.begin() + count_);
    if (!(peak > 0) || !std::isnormal(peak))
        return impossible;
    for (std::size_t i = 0; i < count_; ++i)
        row[i] /= peak;
    return std::log(peak);
}
void DtlGraftLikelihood::multiply(const Row& rhs, Row& result, bool transpose) const {
    const auto& matrix = transpose ? transposed_inverse_ : model_.inverse;
    std::fill_n(result.begin(), count_, 0.);
    for (std::size_t i = 0; i < count_; ++i) {
        const double value = rhs[i];
        if (value == 0)
            continue;
        const auto* column = matrix.data() + i * count_;
        for (std::size_t j = 0; j < count_; ++j)
            result[j] += column[j] * value;
    }
}
void DtlGraftLikelihood::incomparable(const Row& row, Row& sums) const {
    for (auto id : model_.species_order) {
        const auto l = model_.species_left[id], r = model_.species_right[id];
        sums[id] = l == id ? row[id] : row[id] + sums[l] + sums[r];
    }
    sums[model_.species_root] = 0;
    for (auto it = model_.species_order.rbegin(); it != model_.species_order.rend(); ++it) {
        const auto id = *it, l = model_.species_left[id], r = model_.species_right[id];
        if (l == id)
            continue;
        const auto left = sums[id] + sums[r], right = sums[id] + sums[l];
        sums[l] = left;
        sums[r] = right;
    }
}
void DtlGraftLikelihood::means(InsideRow& row) const {
    incomparable(row.value, row.means);
    for (std::size_t i = 0; i < count_; ++i)
        if (model_.recipients[i])
            row.means[i] /= double(model_.recipients[i]);
}
void DtlGraftLikelihood::source(const InsideRow& a, const InsideRow& b, Row& rhs) const {
    for (std::size_t i = 0; i < count_; ++i) {
        rhs[i] = 2 * model_.duplication[i] * a.value[i] * b.value[i] +
                 model_.transfer[i] * (a.value[i] * b.means[i] + b.value[i] * a.means[i]);
        const auto l = model_.species_left[i], r = model_.species_right[i];
        if (l != i)
            rhs[i] += model_.speciation[i] * (a.value[l] * b.value[r] + a.value[r] * b.value[l]);
    }
}
DtlGraftLikelihood::InsideRow DtlGraftLikelihood::join(const InsideRow& a, const InsideRow& b) const {
    InsideRow result;
    Row rhs;
    source(a, b, rhs);
    multiply(rhs, result.value, false);
    result.scale = a.scale + b.scale + normalize(result.value);
    means(result);
    return result;
}
void DtlGraftLikelihood::outside_child(const OutsideRow& parent, const InsideRow& sibling,
                                       OutsideRow& child) const {
    // For a join with inside row A^-1 b(left,right), parent.adjoint weights b.
    // Holding the sibling fixed gives a linear form in the child's inside row.
    // Apply A^-T to turn that form into weights on the child's event source.
    Row transfers{}, rhs;
    for (std::size_t i = 0; i < count_; ++i) {
        if (model_.recipients[i])
            transfers[i] =
                parent.adjoint[i] * model_.transfer[i] * sibling.value[i] / double(model_.recipients[i]);
    }
    incomparable(transfers, rhs);
    for (std::size_t i = 0; i < count_; ++i) {
        const auto w = parent.adjoint[i];
        rhs[i] += w * (2 * model_.duplication[i] * sibling.value[i] + model_.transfer[i] * sibling.means[i]);
        const auto l = model_.species_left[i], r = model_.species_right[i];
        if (l != i) {
            rhs[l] += w * model_.speciation[i] * sibling.value[r];
            rhs[r] += w * model_.speciation[i] * sibling.value[l];
        }
    }
    multiply(rhs, child.adjoint, true);
    child.scale = parent.scale + sibling.scale + normalize(child.adjoint);
}
std::vector<double> DtlGraftLikelihood::score_cut(NodeId cut) const {
    const auto parent = *tree_.nodes[cut].parent;
    const auto& arms = tree_.nodes[parent].children;
    const auto sibling = arms[arms[0] == cut ? 1 : 0];
    auto child = [&](NodeId id) { return id == parent ? sibling : id; };
    NodeId anchor = tree_.root;
    std::vector<unsigned char> needed;
    if (radius_) {
        // All legal targets lie within this many edges of the old cut parent.
        // The original outside row at their common ancestor remains valid.
        anchor = parent;
        for (std::size_t step = 0; step < radius_ && tree_.nodes[anchor].parent; ++step)
            anchor = *tree_.nodes[anchor].parent;
        needed.resize(tree_.nodes.size());
        auto visit = [&](auto&& self, NodeId id, NodeId from, std::size_t distance) -> void {
            needed[id] = 1;
            if (distance == radius_)
                return;
            const auto& n = tree_.nodes[id];
            if (n.parent && *n.parent != from)
                self(self, *n.parent, id, distance + 1);
            for (auto c : n.children)
                if (c != from && c != cut)
                    self(self, c, id, distance + 1);
        };
        visit(visit, parent, parent, 0);
    }
    // Only ancestors of the suppressed cut parent need new inside rows.
    std::vector<const InsideRow*> down;
    down.reserve(inside_.size());
    for (const auto& row : inside_)
        down.push_back(&row);
    std::vector<InsideRow> path;
    std::size_t depth = 0;
    for (auto p = parent; p != anchor; p = *tree_.nodes[p].parent)
        ++depth;
    path.reserve(depth);
    for (auto p = tree_.nodes[parent].parent; p; p = tree_.nodes[*p].parent) {
        const auto& c = tree_.nodes[*p].children;
        path.push_back(join(*down[child(c[0])], *down[child(c[1])]));
        down[*p] = &path.back();
        if (*p == anchor)
            break;
    }
    std::vector<double> logs(tree_.nodes.size(), impossible);
    // Keep only the active outside path; gene trees may be highly unbalanced.
    std::vector<std::pair<NodeId, OutsideRow>> pending;
    pending.emplace_back(anchor, radius_ ? outside_[anchor] : root_);
    while (!pending.empty()) {
        auto [id, above] = std::move(pending.back());
        pending.pop_back();
        Row rhs;
        source(inside_[cut], *down[id], rhs);
        // The outside weights already include the solve at the graft node.
        double dot = 0;
        for (std::size_t i = 0; i < count_; ++i)
            dot += above.adjoint[i] * rhs[i];
        if (dot > 0 && std::isnormal(dot))
            logs[id] = above.scale + inside_[cut].scale + down[id]->scale + std::log(dot) + label_factor_;
        const auto& c = tree_.nodes[id].children;
        if (!c.empty()) {
            const auto l = child(c[0]), r = child(c[1]);
            if (!radius_ || needed[r]) {
                pending.emplace_back();
                pending.back().first = r;
                outside_child(above, *down[l], pending.back().second);
            }
            if (!radius_ || needed[l]) {
                pending.emplace_back();
                pending.back().first = l;
                outside_child(above, *down[r], pending.back().second);
            }
        }
    }
    return logs;
}
std::optional<ReconciliationScore> DtlGraftLikelihood::score(NodeId cut, NodeId target,
                                                             std::size_t remaining) {
    if (CpuBudget::expired())
        return {};
    auto found = std::find(cuts_.begin() + first_cut_, cuts_.begin() + first_cut_ + ready_, cut);
    if (found == cuts_.begin() + first_cut_ + ready_) {
        TimingScope phase(TimingPhase::dtl_graft_scoring);
        found = std::find(cuts_.begin(), cuts_.end(), cut);
        if (found == cuts_.end())
            throw std::logic_error("Ineligible DTL cut");
        first_cut_ = static_cast<std::size_t>(found - cuts_.begin());
        ready_ = 0;
        const auto count = std::min({std::size_t(workers_), cuts_.size() - first_cut_,
                           std::max(std::size_t(1), remaining / tree_.nodes.size())});
        timing_count(TimingCounter::dtl_graft_cuts, count);
        if (auto* session = TimingSession::current())
            session->note_concurrency(static_cast<unsigned>(count));
        scores_.resize(count);
        std::vector<std::future<std::vector<double>>> tasks;
        for (std::size_t i = 1; i < count; ++i) {
            tasks.push_back(
                std::async(std::launch::async, [this, i] { return score_cut(cuts_[first_cut_ + i]); }));
        }
        scores_[0] = score_cut(cut);
        for (std::size_t i = 1; i < count; ++i)
            scores_[i] = tasks[i - 1].get();
        // Publish only fully populated cuts. A retry rebuilds an interrupted batch.
        ready_ = count;
    }
    timing_count(TimingCounter::dtl_graft_scores);
    ReconciliationScore result;
    result.log_unconditional = scores_[found - cuts_.begin() - first_cut_][target];
    result.log_ascertainment_correction = model_.ascertainment;
    result.log_likelihood = result.log_unconditional + model_.ascertainment;
    return result;
}
}
