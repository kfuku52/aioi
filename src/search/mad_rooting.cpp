#include "aioi/detail/mad_rooting.hpp"
#include "aioi/error.hpp"
#include "aioi/progress.hpp"
#include "aioi/search.hpp"
#include "aioi/timing.hpp"
#include <algorithm>
#include <cmath>

namespace aioi::detail {
namespace {

struct Edge {
    NodeId first, second;
    long double length;
    // Sum of squared relative deviations as a quadratic in the fractional
    // root position measured from first: square*x*x + 2*linear*x + constant.
    long double square = 0, linear = 0, constant = 0;
};

struct DistanceMoments {
    // Keep reciprocal moments relative to the smallest positive distance in
    // the group. All ratios used to accumulate them are bounded by one.
    long double scale = 0, inverse = 0, inverse_square = 0, count = 0;

    void add(const DistanceMoments& other) {
        if (other.count == 0) return;
        if (count == 0) {
            *this = other;
            return;
        }
        const auto common = std::min(scale, other.scale);
        const auto own_ratio = common / scale;
        const auto other_ratio = common / other.scale;
        inverse = inverse * own_ratio + other.inverse * other_ratio;
        inverse_square = inverse_square * own_ratio * own_ratio
                       + other.inverse_square * other_ratio * other_ratio;
        count += other.count;
        scale = common;
    }
};

struct Jet {
    long double value, slope=0, curvature=0;

    Jet operator+(const Jet& b) const {
        return {value+b.value,slope+b.slope,curvature+b.curvature};
    }
    Jet operator-(const Jet& b) const {
        return {value-b.value,slope-b.slope,curvature-b.curvature};
    }
    Jet operator*(const Jet& b) const {
        return {value*b.value,slope*b.value+value*b.slope,
                curvature*b.value+2*slope*b.slope+value*b.curvature};
    }
    Jet operator*(long double scale) const {
        return {value*scale,slope*scale,curvature*scale};
    }
};

struct MomentDerivatives {
    long double scale=0, count=0;
    Jet inverse{}, inverse_square{};

    void add(const MomentDerivatives& other) {
        if (count==0) {*this=other;return;}
        // Treat the scale at this coordinate as constant. Scaling changes
        // the units of the moments, and cancels from the final residuals.
        const auto common=std::min(scale,other.scale);
        const auto a=common/scale, b=common/other.scale;
        inverse=inverse*a+other.inverse*b;
        inverse_square=inverse_square*a*a+other.inverse_square*b*b;
        scale=common;
        count+=other.count;
    }
};

struct QuadraticDerivatives {
    Jet square{}, linear{}, constant{};

    std::optional<Jet> minimum() const {
        const auto x=square.value>0 ? -linear.value/square.value : 0.L;
        const auto position=std::clamp(x,0.L,1.L);
        auto minimum=(square*position+linear*2)*position+constant;
        if (square.value>0) {
            const auto cross=2*(square.slope*position+linear.slope);
            const auto correction=cross*cross/(2*square.value);
            // The clipped minimum has different one-sided curvatures when
            // the optimum meets a bound. Only use Newton away from a kink.
            if ((std::abs(x)<1e-8L||std::abs(x-1)<1e-8L)&&correction>1e-8L)
                return std::nullopt;
            if (x>0&&x<1) minimum.curvature-=correction;
        }
        minimum.value=std::max(0.L,minimum.value);
        return minimum;
    }
};

void add_quadratic(Edge& edge, long double distance, bool forward,
                   const DistanceMoments& group) {
    const auto x = (forward ? distance - edge.length : distance) / group.scale;
    const auto step = (forward ? edge.length : -edge.length) / group.scale;
    // Expand sum_j (2 * (distance + step_length * f) / d_j - 1)^2.
    edge.square += 4 * step * step * group.inverse_square;
    edge.linear += 2 * step * (2 * x * group.inverse_square - group.inverse);
    edge.constant += 4 * x * (x * group.inverse_square - group.inverse) + group.count;
}

double raw_weight(const Edge& edge) {
    // A zero-length edge has a constant quadratic.
    const auto position = edge.square > 0
        ? std::clamp(-edge.linear / edge.square, 0.L, 1.L) : 0.L;
    const auto deviation = std::max(0.L, (edge.square * position + 2 * edge.linear)
                                        * position + edge.constant);
    const double shifted = static_cast<double>(deviation) + .01;
    return 1 / (shifted * shifted);
}

long double checked_distance(long double distance, long double length) {
    const auto sum = distance + length;
    if (!std::isfinite(sum)) invalid("Gene path length overflows MAD distances");
    return sum;
}

}

MadRootWeights::MadRootWeights(const Tree& tree,
                               std::optional<std::pair<NodeId,double>> branch_trial) {
    TimingScope timing(TimingPhase::mad_root_weights);
    const auto& root = tree.nodes.at(tree.root);
    if (root.leaf()) return;
    if (tree.unrooted || root.children.size() != 2)
        unsupported("MAD weights require a binary rooted gene-tree view");

    std::vector<Edge> edges;
    std::vector<std::vector<std::size_t>> adjacency(tree.nodes.size());
    auto length = [&](NodeId id) {
        return branch_trial && branch_trial->first == id
            ? branch_trial->second : tree.nodes[id].length.value_or(.1);
    };
    auto add_edge = [&](NodeId a, NodeId b, double value) {
        if (!std::isfinite(value) || value < 0)
            invalid("MAD requires finite nonnegative gene branch lengths");
        adjacency[a].push_back(edges.size());
        adjacency[b].push_back(edges.size());
        if (a > b) std::swap(a, b);
        edges.push_back({a, b, value});
    };
    const auto a = root.children[0], b = root.children[1];
    add_edge(a, b, length(a) + length(b));
    std::vector<NodeId> leaves;
    for (NodeId id = 0; id < tree.nodes.size(); ++id) {
        const auto& node = tree.nodes[id];
        if (node.leaf()) leaves.push_back(id);
        if (node.parent && *node.parent != tree.root)
            add_edge(id, *node.parent, length(id));
    }

    // For each leaf, group the distances to all later leaves on each side of
    // an edge. This visits each unordered pair once per edge on its path in
    // aggregate, with two linear traversals per source leaf.
    struct Visit {NodeId node, parent; std::size_t edge; long double distance;};
    std::vector<Visit> order;
    order.reserve(tree.nodes.size());
    std::vector<DistanceMoments> moments(tree.nodes.size());
    for (auto source : leaves) {
        progress_poll();
        order.clear();
        order.push_back({source, source, 0, 0});
        for (std::size_t i = 0; i < order.size(); ++i) {
            const auto visit = order[i];
            auto& group = moments[visit.node];
            group = {};
            // A zero-distance pair supplies no relative-distance information.
            if (visit.node > source && tree.nodes[visit.node].leaf() && visit.distance > 0)
                group = {visit.distance, 1, 1, 1};
            for (auto index : adjacency[visit.node]) {
                const auto& edge = edges[index];
                const auto next = edge.first == visit.node ? edge.second : edge.first;
                if (next == visit.parent) continue;
                const auto distance = checked_distance(visit.distance, edge.length);
                order.push_back({next, visit.node, index, distance});
            }
        }
        for (std::size_t i = order.size() - 1; i > 0; --i) {
            const auto& visit = order[i];
            const auto& group = moments[visit.node];
            if (group.count == 0) continue;
            auto& edge = edges[visit.edge];
            add_quadratic(edge, visit.distance, edge.first == visit.parent, group);
            moments[visit.parent].add(group);
        }
    }

    // Match the mean-one weighting rule in GeneRax 2.1.3.
    double total = 0;
    for (const auto& edge : edges) {
        const double weight = raw_weight(edge);
        log_weights_.emplace(std::pair(edge.first, edge.second), weight);
        total += weight;
    }
    const double mean = total / static_cast<double>(edges.size());
    for (auto& [edge, weight] : log_weights_) weight = std::log(weight / mean);
}

double MadRootWeights::log_weight(const Tree& rooted_view) const {
    const auto& children = rooted_view.nodes[rooted_view.root].children;
    if (children.empty()) return 0;
    const auto [a, b] = std::minmax(children[0], children[1]);
    return log_weights_.at({a, b});
}

struct MadBranchTrials::Workspace {
    struct Visit {
        NodeId node, parent;
        std::size_t edge;
        bool target, forward;
    };

    std::vector<Edge> edges;
    std::vector<NodeId> length_nodes;
    std::vector<std::vector<Visit>> traversals;
    std::vector<DistanceMoments> moments;
    std::vector<long double> distances;
    std::vector<unsigned char> varies;
    std::vector<MomentDerivatives> moment_derivatives;
    std::vector<QuadraticDerivatives> quadratic_derivatives;

    explicit Workspace(const Tree& tree) : moments(tree.nodes.size()), distances(tree.nodes.size()) {
        const auto& children = tree.nodes.at(tree.root).children;
        if (tree.unrooted || children.size() != 2)
            unsupported("MAD weights require a binary rooted gene-tree view");
        std::vector<std::vector<std::size_t>> adjacency(tree.nodes.size());
        auto connect = [&](NodeId a, NodeId b) {
            adjacency[a].push_back(edges.size());
            adjacency[b].push_back(edges.size());
            const auto [first, second] = std::minmax(a,b);
            edges.push_back({first,second,0});
        };
        // Preserve the edge order of the full recomputation, including the
        // collapsed root edge in slot zero, for the mean-one normalization.
        connect(children[0], children[1]);
        for (NodeId id = 0; id < tree.nodes.size(); ++id) {
            const auto parent = tree.nodes[id].parent;
            if (!parent || *parent == tree.root) continue;
            connect(id, *parent);
            length_nodes.push_back(id);
        }

        std::vector<bool> needed(tree.nodes.size());
        for (NodeId source = 0; source < tree.nodes.size(); ++source) {
            if (!tree.nodes[source].leaf()) continue;
            std::vector<Visit> order{{source,source,0,false,false}};
            order.reserve(tree.nodes.size());
            for (std::size_t i = 0; i < order.size(); ++i) {
                const auto visit = order[i];
                for (auto index : adjacency[visit.node]) {
                    const auto& edge = edges[index];
                    const bool forward = edge.first == visit.node;
                    const auto next = forward ? edge.second : edge.first;
                    if (next != visit.parent)
                        order.push_back({next,visit.node,index,next > source && tree.nodes[next].leaf(),forward});
                }
            }
            // Retain the paths to later tips in the original traversal order.
            // Every unordered tip pair still contributes once on its path.
            std::fill(needed.begin(), needed.end(), false);
            for (auto it = order.rbegin(); it != order.rend(); ++it)
                if (it->target || needed[it->node]) needed[it->node] = needed[it->parent] = true;
            std::erase_if(order, [&](const Visit& visit) {return !needed[visit.node];});
            if (!order.empty()) traversals.push_back(std::move(order));
        }
    }

    void set_lengths(const Tree& tree, NodeId trial_branch, double trial_length) {
        auto length = [&](NodeId id) {
            return id == trial_branch ? trial_length : tree.nodes[id].length.value_or(.1);
        };
        const auto& children = tree.nodes[tree.root].children;
        for (std::size_t i = 0; i < edges.size(); ++i) {
            const double value = i == 0 ? length(children[0]) + length(children[1])
                                        : length(length_nodes[i - 1]);
            if (!std::isfinite(value) || value < 0)
                invalid("MAD requires finite nonnegative gene branch lengths");
            edges[i].length = value;
            edges[i].square = edges[i].linear = edges[i].constant = 0;
        }
    }

    double evaluate(const Tree& tree, NodeId trial_branch, double trial_length) {
        set_lengths(tree,trial_branch,trial_length);
        for (const auto& order : traversals) {
            progress_poll();
            distances[order.front().node] = 0;
            moments[order.front().node] = {};
            for (std::size_t i = 1; i < order.size(); ++i) {
                const auto& visit = order[i];
                const auto distance = checked_distance(distances[visit.parent], edges[visit.edge].length);
                distances[visit.node] = distance;
                moments[visit.node] = visit.target && distance > 0 ? DistanceMoments{distance,1,1,1}
                                                                  : DistanceMoments{};
            }
            for (std::size_t i = order.size() - 1; i > 0; --i) {
                const auto& visit = order[i];
                const auto& group = moments[visit.node];
                if (group.count == 0) continue;
                add_quadratic(edges[visit.edge], distances[visit.node], visit.forward, group);
                moments[visit.parent].add(group);
            }
        }
        const double root_weight = raw_weight(edges.front());
        double total = root_weight;
        for (std::size_t i = 1; i < edges.size(); ++i) total += raw_weight(edges[i]);
        return std::log(root_weight / (total / static_cast<double>(edges.size())));
    }

    std::optional<std::array<double,2>> derivatives(const Tree& tree, NodeId branch, double length) {
        set_lengths(tree,branch,length);
        const auto& root=tree.nodes[tree.root].children;
        const auto changing=branch==root[0]||branch==root[1] ? std::size_t{0}
            : static_cast<std::size_t>(std::find(length_nodes.begin(),length_nodes.end(),branch)-length_nodes.begin())+1;
        varies.resize(tree.nodes.size());
        moment_derivatives.resize(tree.nodes.size());
        quadratic_derivatives.assign(edges.size(),{});
        for (const auto& order:traversals) {
            progress_poll();
            const auto source=order.front().node;
            distances[source]=0;
            varies[source]=0;
            moment_derivatives[source]={};
            for (std::size_t i=1;i<order.size();++i) {
                const auto& v=order[i];
                const auto distance=checked_distance(distances[v.parent],edges[v.edge].length);
                const bool affected=varies[v.parent]||v.edge==changing;
                distances[v.node]=distance;
                varies[v.node]=affected;
                auto& m=moment_derivatives[v.node];
                m={};
                if (v.target&&distance>0) {
                    const auto inv=affected ? 1/distance : 0.L;
                    m={distance,1,{1,-inv,2*inv*inv},{1,-2*inv,6*inv*inv}};
                }
            }
            for (std::size_t i=order.size()-1;i>0;--i) {
                const auto& v=order[i];
                const auto& m=moment_derivatives[v.node];
                if (m.count==0) continue;
                const auto sign=v.forward ? 1.L : -1.L;
                const auto edge_slope=v.edge==changing ? 1.L : 0.L;
                const auto edge_length=edges[v.edge].length;
                const Jet x{(distances[v.node]-(v.forward?edge_length:0.L))/m.scale,
                            (varies[v.node]-(v.forward?edge_slope:0.L))/m.scale};
                const Jet step{sign*edge_length/m.scale,sign*edge_slope/m.scale};
                auto& q=quadratic_derivatives[v.edge];
                q.square=q.square+step*step*m.inverse_square*4;
                q.linear=q.linear+step*(x*m.inverse_square*2-m.inverse)*2;
                q.constant=q.constant+x*(x*m.inverse_square-m.inverse)*4+Jet{m.count};
                moment_derivatives[v.parent].add(m);
            }
        }
        long double sum=0, sum_slope=0, sum_curvature=0, root_slope=0, root_curvature=0;
        for (std::size_t i=0;i<edges.size();++i) {
            const auto minimum=quadratic_derivatives[i].minimum();
            if (!minimum) return std::nullopt;
            const auto shifted=minimum->value+.01L;
            const auto ratio=minimum->slope/shifted;
            const auto weight=1/(shifted*shifted);
            const auto slope=-2*ratio;
            const auto curvature=2*(ratio*ratio-minimum->curvature/shifted);
            if (i==0) {root_slope=slope;root_curvature=curvature;}
            sum+=weight;
            sum_slope+=weight*slope;
            sum_curvature+=weight*(curvature+slope*slope);
        }
        const auto normalized_slope=sum_slope/sum;
        const double slope=static_cast<double>(root_slope-normalized_slope);
        const double curvature=static_cast<double>(root_curvature-sum_curvature/sum+normalized_slope*normalized_slope);
        if (!std::isfinite(slope)||!std::isfinite(curvature)) return std::nullopt;
        return std::array{slope,curvature};
    }
};

MadBranchTrials::MadBranchTrials(const Tree& tree) {
    // Bound the cached traversals to rooted binary trees with at most 64 tips.
    constexpr std::size_t max_cached_nodes = 127;
    if (tree.nodes.size() > 1 && tree.nodes.size() <= max_cached_nodes)
        workspace_ = std::make_unique<Workspace>(tree);
}

MadBranchTrials::~MadBranchTrials() = default;

double MadBranchTrials::log_weight(const Tree& tree, NodeId branch, double length) {
    if (!workspace_) return MadRootWeights(tree,std::pair{branch,length}).log_weight(tree);
    TimingScope timing(TimingPhase::mad_root_weights);
    return workspace_->evaluate(tree,branch,length);
}

std::optional<std::array<double,2>> MadBranchTrials::derivatives(const Tree& tree, NodeId branch, double length) {
    if (!workspace_||!(length>0)) return std::nullopt;
    TimingScope timing(TimingPhase::mad_root_weights);
    return workspace_->derivatives(tree,branch,length);
}

void apply_mad_root_weight(JointScore& score, const Tree& tree) {
    score.log_mad_root_weight = MadRootWeights(tree).log_weight(tree);
    score.update_objective();
}

}
