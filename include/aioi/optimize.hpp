#pragma once
#include <functional>
#include <cstddef>
#include <vector>

namespace aioi {
struct ScalarMaximum { double x, value; bool complete=true; std::size_t trials=0; };
// Safeguarded parabolic interpolation with golden-section fallback. The caller
// retains the incumbent, including on a budget interruption or infeasible trial.
ScalarMaximum maximize_bounded(double lower,double upper,double initial,double value,
    const std::function<bool(double,double&)>& evaluate,double tolerance=1e-6,
    std::size_t iterations=48);
// Score complete lower/upper pairs from the supplied offset in stencil order.
// An empty result delegates the next pair to the ordinary trial callback.
using DifferenceBatch = std::function<std::vector<double>(const std::vector<std::vector<double>>&, std::size_t)>;
struct VectorMaximum {std::vector<double> x;double value;bool complete=true;};
VectorMaximum maximize_simplex(std::vector<double> initial,double value,double lower,double upper,
    const std::function<bool(const std::vector<double>&,double&)>& evaluate,std::size_t iterations=160);
// Projected inverse-BFGS with central finite differences and Armijo search.
// Only finite, evaluated points can replace the incumbent.
VectorMaximum maximize_quasi_newton(std::vector<double> initial,double value,
    const std::vector<double>& lower,const std::vector<double>& upper,
    const std::function<bool(const std::vector<double>&,double&)>& evaluate,std::size_t iterations=60,
    const std::function<bool(const std::vector<double>&,double&,std::vector<double>&)>& analytic_gradient={},
    const DifferenceBatch& differences={});
}
