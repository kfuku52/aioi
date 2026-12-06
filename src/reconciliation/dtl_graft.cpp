#include "aioi/detail/dtl_graft.hpp"
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/detail/tree_transfer_solve.hpp"
#include "aioi/error.hpp"
#include "aioi/likelihood.hpp"
#include "aioi/timing.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <future>
#include <limits>
#include <type_traits>

namespace aioi::detail {
namespace {
constexpr double impossible = -std::numeric_limits<double>::infinity();
unsigned graft_lanes(unsigned requested) {return std::clamp(requested,1u,4u);}

template<std::size_t Width>
class DtlGraftWorkspace final : public DtlGraftLikelihood {
public:
    DtlGraftWorkspace(const Tree&, DtlGraftModel, unsigned workers, std::size_t radius);
    std::optional<ReconciliationScore> score(NodeId cut, NodeId target, std::size_t remaining) override;

private:
    using Row = std::conditional_t<Width==0, std::vector<double>, std::array<double, Width>>;
    struct InsideRow {
        Row value{}, means{};
        double scale = 0;
    };
    struct OutsideRow {
        Row adjoint{};
        double scale = 0;
    };
    const Tree& tree_;
    DtlGraftModel model_;
    std::size_t count_;
    std::vector<double> transposed_inverse_;
    std::vector<InsideRow> inside_;
    OutsideRow root_;
    std::vector<OutsideRow> outside_;
    std::size_t radius_;
    std::vector<NodeId> order_, cuts_;
    std::vector<std::vector<double>> scores_;
    std::size_t first_cut_ = 0, ready_ = 0;
    unsigned workers_;
    double label_factor_ = 0;
    std::vector<TreeTransferSolve> factors_;
    bool disabled_ = false;
    Row row() const {
        if constexpr (Width==0) return Row(count_);
        else return {};
    }
    void incomparable(const Row&, Row&) const;
    void means(InsideRow&) const;
    void multiply(const Row&, Row&, bool transpose, unsigned lane) const;
    double normalize(Row&) const;
    void source(const InsideRow&, const InsideRow&, Row&) const;
    InsideRow join(const InsideRow&, const InsideRow&, unsigned lane) const;
    void outside_child(const OutsideRow&, const InsideRow&, OutsideRow&, unsigned lane) const;
    std::vector<double> score_cut(NodeId, unsigned lane) const;
};

template<std::size_t Width>
DtlGraftWorkspace<Width>::DtlGraftWorkspace(const Tree& tree, DtlGraftModel model, unsigned workers,
                                               std::size_t radius)
    : tree_(tree), model_(std::move(model)), count_(model_.origin.size()), inside_(tree.nodes.size()),
      radius_(radius), order_(postorder(tree)), workers_(graft_lanes(workers)) {
    if constexpr (Width==0) {
        factors_.assign(workers_,*model_.factor);
    } else {
        transposed_inverse_.resize(count_ * count_);
        for (std::size_t i = 0; i < count_; ++i)
            for (std::size_t j = 0; j < count_; ++j)
                transposed_inverse_[j * count_ + i] = model_.inverse[i * count_ + j];
    }
    std::vector<unsigned> copies(count_);
    for (auto id : order_) {
        const auto& node = tree.nodes[id];
        if (node.leaf()) {
            const auto species = model_.gene_species[id];
            ++copies[species];
            auto rhs=row();
            rhs[species] = model_.speciation[species] * model_.detection[species];
            auto& tip = inside_[id];
            tip.value=row();
            tip.means=row();
            multiply(rhs, tip.value, false, 0);
            tip.scale = normalize(tip.value);
            means(tip);
        } else
            inside_[id] = join(inside_[node.children[0]], inside_[node.children[1]], 0);
        if (node.parent && *node.parent != tree.root)
            cuts_.push_back(id);
    }
    auto origin=row();
    root_.adjoint=row();
    std::copy(model_.origin.begin(), model_.origin.end(), origin.begin());
    multiply(origin, root_.adjoint, true, 0);
    root_.scale = normalize(root_.adjoint);
    if (radius_) {
        outside_.resize(tree.nodes.size());
        outside_[tree.root] = root_;
        for (auto it = order_.rbegin(); it != order_.rend(); ++it) {
            const auto& children = tree.nodes[*it].children;
            if (children.empty())
                continue;
            const auto left = children[0], right = children[1];
            outside_child(outside_[*it], inside_[right], outside_[left], 0);
            outside_child(outside_[*it], inside_[left], outside_[right], 0);
        }
    }
    // The label factors in the joins telescope to one inverse factorial per
    // represented species. This constant is shared by every rooted candidate.
    for (auto n : copies)
        label_factor_ -= std::lgamma(n + 1.);
}
template<std::size_t Width>
double DtlGraftWorkspace<Width>::normalize(Row& row) const {
    const double peak = *std::max_element(row.begin(), row.begin() + count_);
    if (!(peak > 0) || !std::isnormal(peak))
        return impossible;
    for (std::size_t i = 0; i < count_; ++i)
        row[i] /= peak;
    return std::log(peak);
}
template<std::size_t Width>
void DtlGraftWorkspace<Width>::multiply(const Row& rhs, Row& result, bool transpose, unsigned lane) const {
    if constexpr (Width==0) {
        if (transpose) result=factors_[lane].solve_transposed(rhs);
        else {
            result=rhs;
            factors_[lane].solve_inplace(result,1e-12);
        }
        return;
    }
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
template<std::size_t Width>
void DtlGraftWorkspace<Width>::incomparable(const Row& row, Row& sums) const {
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
template<std::size_t Width>
void DtlGraftWorkspace<Width>::means(InsideRow& row) const {
    incomparable(row.value, row.means);
    for (std::size_t i = 0; i < count_; ++i)
        if (model_.recipients[i])
            row.means[i] /= double(model_.recipients[i]);
}
template<std::size_t Width>
void DtlGraftWorkspace<Width>::source(const InsideRow& a, const InsideRow& b, Row& rhs) const {
    for (std::size_t i = 0; i < count_; ++i) {
        rhs[i] = 2 * model_.duplication[i] * a.value[i] * b.value[i] +
                 model_.transfer[i] * (a.value[i] * b.means[i] + b.value[i] * a.means[i]);
        const auto l = model_.species_left[i], r = model_.species_right[i];
        if (l != i)
            rhs[i] += model_.speciation[i] * (a.value[l] * b.value[r] + a.value[r] * b.value[l]);
    }
}
template<std::size_t Width>
typename DtlGraftWorkspace<Width>::InsideRow DtlGraftWorkspace<Width>::join(const InsideRow& a, const InsideRow& b,
                                                                            unsigned lane) const {
    InsideRow result{row(),row()};
    auto rhs=row();
    source(a, b, rhs);
    multiply(rhs, result.value, false, lane);
    result.scale = a.scale + b.scale + normalize(result.value);
    means(result);
    return result;
}
template<std::size_t Width>
void DtlGraftWorkspace<Width>::outside_child(const OutsideRow& parent, const InsideRow& sibling,
                                       OutsideRow& child, unsigned lane) const {
    // For a join with inside row A^-1 b(left,right), parent.adjoint weights b.
    // Holding the sibling fixed gives a linear form in the child's inside row.
    // Apply A^-T to turn that form into weights on the child's event source.
    auto transfers=row();
    auto rhs=row();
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
    multiply(rhs, child.adjoint, true, lane);
    child.scale = parent.scale + sibling.scale + normalize(child.adjoint);
}
template<std::size_t Width>
std::vector<double> DtlGraftWorkspace<Width>::score_cut(NodeId cut, unsigned lane) const {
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
        path.push_back(join(*down[child(c[0])], *down[child(c[1])], lane));
        down[*p] = &path.back();
        if (*p == anchor)
            break;
    }
    std::vector<double> logs(tree_.nodes.size(), impossible);
    // Keep only the active outside path; gene trees may be highly unbalanced.
    std::vector<std::pair<NodeId, OutsideRow>> pending;
    pending.emplace_back(anchor, radius_ ? outside_[anchor] : root_);
    auto rhs=row();
    while (!pending.empty()) {
        auto [id, above] = std::move(pending.back());
        pending.pop_back();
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
                outside_child(above, *down[l], pending.back().second, lane);
            }
            if (!radius_ || needed[l]) {
                pending.emplace_back();
                pending.back().first = l;
                outside_child(above, *down[r], pending.back().second, lane);
            }
        }
    }
    return logs;
}
template<std::size_t Width>
std::optional<ReconciliationScore> DtlGraftWorkspace<Width>::score(NodeId cut, NodeId target,
                                                                        std::size_t remaining) {
    if (CpuBudget::expired())
        return {};
    if (disabled_) {
        ReconciliationScore result;
        result.log_likelihood = impossible;
        return result;
    }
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
        try {
            std::vector<std::future<std::vector<double>>> tasks;
            for (unsigned i = 1; i < count; ++i)
                tasks.push_back(std::async(std::launch::async, [this, i] {return score_cut(cuts_[first_cut_+i],i);}));
            scores_[0] = score_cut(cut,0);
            for (std::size_t i = 1; i < count; ++i)
                scores_[i] = tasks[i-1].get();
        } catch (const Error& error) {
            if (error.code()!=ExitCode::numerical) throw;
            // One failed factored block invalidates this optional scorer.
            // The cursor evaluates this and subsequent moves normally.
            disabled_=true;
            ReconciliationScore result;
            result.log_likelihood=impossible;
            return result;
        }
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
} // namespace

bool DtlGraftLikelihood::workspace_fits(const Tree& tree, std::size_t states, unsigned workers, std::size_t radius,
                                       const TreeTransferSolve* factor, std::size_t budget) {
    auto charge = [&](std::size_t count, std::size_t bytes) {
        if (count>budget/bytes) return false;
        budget-=count*bytes;
        return true;
    };
    const auto nodes=tree.nodes.size();
    const auto lanes=graft_lanes(workers);
    // Account for metadata, scores, solver scratch and allocator overhead
    // before considering the larger rows and the two optional dense matrices.
    if (!charge(1,1024*1024) || !charge(nodes,256+lanes*64) || !charge(states,128+lanes*64)) return false;
    if (factor && !charge(lanes,factor->working_memory_bytes())) return false;
    if (!factor && !charge(states,states*2*sizeof(double))) return false;
    const auto width=factor ? states : states<=small_max_states ? small_max_states : states<=255 ? 255 : dense_max_states;
    const auto row_bytes=width*sizeof(double)+64;
    if (!charge(nodes,(radius ? 3 : 2)*row_bytes)) return false;

    std::size_t depth=2*radius;
    if (!radius) {
        std::vector<std::size_t> heights(nodes);
        for (const auto id:postorder(tree))
            for (const auto child:tree.nodes[id].children)
                heights[id]=std::max(heights[id],heights[child]+1);
        depth=heights[tree.root];
    }
    // The changed inside path uses two rows per level. During growth the
    // DFS frontier can hold its old and new buffers at the same time.
    return charge(lanes*(5*depth+16),row_bytes);
}

std::unique_ptr<DtlGraftLikelihood> DtlGraftLikelihood::build(const Tree& tree, DtlGraftModel model,
                                                            unsigned workers, std::size_t radius) {
    if (model.factor)
        return std::make_unique<DtlGraftWorkspace<0>>(tree, std::move(model), workers, radius);
    if (model.origin.size() <= small_max_states)
        return std::make_unique<DtlGraftWorkspace<small_max_states>>(tree, std::move(model), workers, radius);
    if (model.origin.size() <= 255)
        return std::make_unique<DtlGraftWorkspace<255>>(tree, std::move(model), workers, radius);
    return std::make_unique<DtlGraftWorkspace<dense_max_states>>(tree, std::move(model), workers, radius);
}
}
