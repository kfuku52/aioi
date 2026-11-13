#include "aioi/detail/mad_rooting.hpp"
#include "aioi/search.hpp"
#include <algorithm>
#include <cmath>
#include <iostream>
#include <stdexcept>

namespace {

// Independent direct calculation for one root edge. Fit the root position
// using each pair separately, then sum residuals without expanding a quadratic.
double direct_weight(const aioi::Tree& tree) {
    const auto& children = tree.nodes[tree.root].children;
    if (children.empty()) return 1;
    auto distances = [&](aioi::NodeId start) {
        std::vector<double> tips;
        auto visit = [&](auto&& self, aioi::NodeId id, double distance) -> void {
            if (tree.nodes[id].leaf()) tips.push_back(distance);
            for (auto child : tree.nodes[id].children)
                self(self, child, distance + tree.nodes[child].length.value_or(.1));
        };
        visit(visit, start, 0);
        return tips;
    };
    const double length = tree.nodes[children[0]].length.value_or(.1)
                        + tree.nodes[children[1]].length.value_or(.1);
    const auto left = distances(children[0]);
    const auto right = distances(children[1]);
    std::vector<std::pair<double,double>> residuals;
    double numerator = 0, denominator = 0;
    for (double a : left) for (double b : right) {
        const double distance = a + length + b;
        if (distance == 0) continue;
        const double intercept = (a - b - length) / distance;
        const double slope = 2 * (length / distance);
        residuals.emplace_back(intercept, slope);
        numerator -= intercept * slope;
        denominator += slope * slope;
    }
    const double position = denominator > 0 ? std::clamp(numerator / denominator, 0., 1.) : 0.;
    double deviation = 0;
    for (const auto& [intercept, slope] : residuals) {
        const double residual = intercept + slope * position;
        deviation += residual * residual;
    }
    return 1 / std::pow(.01 + deviation, 2);
}

void close(double actual, double expected, const char* message) {
    if (!std::isfinite(actual) || std::abs(actual - expected) > 2e-10)
        throw std::runtime_error(message);
}

std::size_t check_tree(aioi::Tree tree) {
    auto roots = aioi::root_candidates(tree);
    if (tree.unrooted) tree = roots.front();
    const aioi::detail::MadRootWeights weights(tree);
    std::vector<double> reference;
    double total = 0, sum = 0;
    for (const auto& root : roots) {
        reference.push_back(direct_weight(root));
        total += reference.back();
    }
    for (std::size_t i = 0; i < roots.size(); ++i) {
        const double value = weights.log_weight(roots[i]);
        close(value, std::log(reference[i] * roots.size() / total), "MAD differs from pairwise reference");
        const aioi::detail::MadRootWeights rerooted(roots[i]);
        close(rerooted.log_weight(tree), weights.log_weight(tree), "Rerooting changed edge weights");
        sum += std::exp(value);
    }
    close(sum / roots.size(), 1, "MAD edge weights must have mean one");
    aioi::detail::MadBranchTrials workspace(tree);
    for (aioi::NodeId branch = 0; branch < tree.nodes.size(); ++branch) {
        if (branch == tree.root) continue;
        for (double length : {0., .73, 10.}) {
            const aioi::detail::MadRootWeights trial_weights(tree, std::pair{branch,length});
            if (workspace.log_weight(tree, branch, length) != trial_weights.log_weight(tree))
                throw std::runtime_error("Cached branch-trial weight differs from full recomputation");
        }
        // Simulate accepting a coordinate before trying the next one.
        tree.nodes[branch].length = .73;
    }
    return roots.size();
}

std::size_t check_derivatives(const aioi::Tree& tree) {
    aioi::detail::MadBranchTrials workspace(tree);
    std::size_t checked=0;
    for (aioi::NodeId branch=0;branch<tree.nodes.size();++branch) {
        if (branch==tree.root) continue;
        if (workspace.derivatives(tree,branch,0))
            throw std::runtime_error("MAD Newton must use the exact objective at zero");
        for (double x:{.029,.17,.71,3.7}) {
            const auto d=workspace.derivatives(tree,branch,x);
            if (!d) throw std::runtime_error("Expected a smooth MAD coordinate");
            const double h=std::min(3e-4,x/100);
            auto f=[&](double length) {
                return aioi::detail::MadRootWeights(tree,std::pair{branch,length}).log_weight(tree);
            };
            const double a=f(x-2*h),b=f(x-h),c=f(x),e=f(x+h),g=f(x+2*h);
            const double slope=(a-8*b+8*e-g)/(12*h);
            const double curvature=(-a+16*b-30*c+16*e-g)/(12*h*h);
            if (std::abs((*d)[0]-slope)>2e-6*(1+std::abs(slope)) ||
                std::abs((*d)[1]-curvature)>2e-5*(1+std::abs(curvature)))
                throw std::runtime_error("MAD derivatives differ from the full weight finite differences");
            ++checked;
        }
    }
    return checked;
}

}

int main() {
    try {
        std::size_t checked = 0;
        for (const auto* newick : {
            "a;", "(a:0,b:0);", "((a:0,b:0):0,(c:0,d:0):0);",
            "[&U](a:0,(b:0,c:0.4):0.5,d:2);",
            "(((a:0.1,b:0.1):0.4,c:0.1):0.05,d:0.05);",
            "((a:1e-120,b:2e-120):0,(c:2e120,d:1e120):0);",
            "(((a,b:0.2):0.7,c:0.02):0.1,((d:0.4,e):0.9,f:0.2):0.3);"
        }) checked += check_tree(aioi::parse_newick(newick, false));
        std::size_t differentiated=0;
        for (const auto* newick:{"(a:0,b:0.2);",
             "(((a:0.06,b:0.19):0.51,c:0.17):0.027,(d:0.51,e:0.082):0.36);",
             "(((a:0,b:0):0,c:0.21):0.07,((d:0.12,e:0):0.24,f:0.93):0.06);"})
            differentiated+=check_derivatives(aioi::parse_newick(newick,false));
        const auto kink=aioi::parse_newick("(a:0.25,(b:0.5,c:0.5):0.25);",false);
        aioi::detail::MadBranchTrials kink_workspace(kink);
        if(kink_workspace.derivatives(kink,kink.nodes[kink.root].children.front(),.25))
            throw std::runtime_error("MAD Newton must reject an active-boundary change");
        std::cout << "MAD finite differences passed for " << differentiated << " coordinates\n";
        std::cout << "MAD direct-pair comparison passed for " << checked << " roots\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
