// Generated verbatim arithmetic from the frozen round2 baseline.
#include "aioi/likelihood.hpp"
#include "aioi/error.hpp"
#include "aioi/timing.hpp"
#include <algorithm>
#include <cmath>
#include <limits>
namespace aioi { namespace {
double logadd(double a,double b) {
 if(a==-std::numeric_limits<double>::infinity()) return b;
 if(b==-std::numeric_limits<double>::infinity()) return a;
 const double m=std::max(a,b); return m+std::log(std::exp(a-m)+std::exp(b-m));
}
}
double frozen_evaluate(const EdgeLikelihood& edge,double length) {
const auto& substitution=edge.substitution;const auto& pattern_weights=edge.pattern_weights;const auto& coefficients=edge.coefficients;const auto& log_scales=edge.log_scales;const auto& inside=edge.inside;const auto& outside=edge.outside;const auto& mixture_centers=edge.mixture_centers;const auto& category_scales=edge.category_scales;

    TimingScope timing(TimingPhase::edge_evaluate);
    if(!(length>=0&&std::isfinite(length))) invalid("Edge length must be finite and nonnegative");
    const auto& s=substitution;const auto n=s.states;const auto categories=s.rates.size();std::vector<double> decay(categories*n);
    for(std::size_t cat=0;cat<categories;++cat) for(unsigned k=0;k<n;++k) decay[cat*n+k]=std::exp(s.eigenvalues[k]*length*s.rates[cat]);
    std::vector<std::vector<double>> fallback(categories);double result=0;
    const bool cached=mixture_centers.size()==pattern_weights.size()&&category_scales.size()==pattern_weights.size()*categories;
    std::vector<double> probabilities(categories);
    for(std::size_t site=0;site<pattern_weights.size();++site) {
        double mixture=-std::numeric_limits<double>::infinity(),total=0;
        for(std::size_t cat=0;cat<categories;++cat) {
            if(s.weights[cat]==0) continue;const auto offset=(site*categories+cat)*n;double probability=0;
            for(unsigned k=0;k<n;++k) probability+=coefficients[offset+k]*decay[cat*n+k];
            // Cancellation at very short edges can obscure a genuinely zero
            // probability. Recompute as a sum of positive transition products.
            if(probability<1e-9||length*s.rates[cat]==0) {
                if(fallback[cat].empty()) fallback[cat]=s.transition(length*s.rates[cat]);probability=0;
                for(unsigned i=0;i<n;++i) for(unsigned j=0;j<n;++j) probability+=outside[offset+i]*fallback[cat][i*n+j]*inside[offset+j];
            }
            probabilities[cat]=probability;
            if(cached) total+=category_scales[site*categories+cat]*probability;
            else if(probability>0) mixture=logadd(mixture,std::log(s.weights[cat])+std::log(probability)+log_scales[site*categories+cat]);
        }
        if(cached) {
            if(total>1e-200) mixture=std::log(total)+mixture_centers[site];
            else for(std::size_t cat=0;cat<categories;++cat) if(s.weights[cat]>0&&probabilities[cat]>0) mixture=logadd(mixture,std::log(s.weights[cat])+std::log(probabilities[cat])+log_scales[site*categories+cat]);
        }
        result+=pattern_weights[site]*mixture;
    }
    return result;
}

std::array<double,3> frozen_derivatives(const EdgeLikelihood& edge,double length) {
const auto& substitution=edge.substitution;const auto& pattern_weights=edge.pattern_weights;const auto& coefficients=edge.coefficients;const auto& log_scales=edge.log_scales;const auto& inside=edge.inside;const auto& outside=edge.outside;const auto& mixture_centers=edge.mixture_centers;const auto& category_scales=edge.category_scales;

    TimingScope timing(TimingPhase::edge_derivatives);
    if(!(length>=0&&std::isfinite(length))) invalid("Edge length must be finite and nonnegative");
    const auto& s=substitution;const auto n=s.states;const auto cats=s.rates.size();std::vector<double> decay(cats*n);
    for(std::size_t cat=0;cat<cats;++cat) for(unsigned k=0;k<n;++k) decay[cat*n+k]=std::exp(s.eigenvalues[k]*length*s.rates[cat]);
    std::vector<std::vector<double>> matrix(cats),first(cats),second(cats);std::array<double,3> result{};
    const bool cached=mixture_centers.size()==pattern_weights.size()&&category_scales.size()==pattern_weights.size()*cats;
    for(std::size_t site=0;site<pattern_weights.size();++site) {
        double center=-std::numeric_limits<double>::infinity();
        if(cached) center=mixture_centers[site];
        else for(std::size_t cat=0;cat<cats;++cat) if(s.weights[cat]>0) center=std::max(center,std::log(s.weights[cat])+log_scales[site*cats+cat]);
        if(!std::isfinite(center)) return {-std::numeric_limits<double>::infinity(),NAN,NAN};
        double total=0,d1=0,d2=0;
        for(std::size_t cat=0;cat<cats;++cat) {
            if(s.weights[cat]==0) continue;const auto offset=(site*cats+cat)*n;double p=0,a=0,b=0;
            for(unsigned k=0;k<n;++k) {const double v=coefficients[offset+k]*decay[cat*n+k],lambda=s.eigenvalues[k]*s.rates[cat];p+=v;a+=v*lambda;b+=v*lambda*lambda;}
            if(p<1e-9||length*s.rates[cat]==0) {
                if(matrix[cat].empty()) {
                    matrix[cat]=s.transition(length*s.rates[cat]);first[cat].assign((n*n),0);second[cat].assign((n*n),0);
                    for(unsigned i=0;i<n;++i) for(unsigned j=0;j<n;++j) for(unsigned k=0;k<n;++k) first[cat][i*n+j]+=s.rates[cat]*s.q[i*n+k]*matrix[cat][k*n+j];
                    for(unsigned i=0;i<n;++i) for(unsigned j=0;j<n;++j) for(unsigned k=0;k<n;++k) second[cat][i*n+j]+=s.rates[cat]*s.q[i*n+k]*first[cat][k*n+j];
                }
                p=a=b=0;
                for(unsigned i=0;i<n;++i) for(unsigned j=0;j<n;++j) {const double v=outside[offset+i]*inside[offset+j];p+=v*matrix[cat][i*n+j];a+=v*first[cat][i*n+j];b+=v*second[cat][i*n+j];}
            }
            const double weight=cached?category_scales[site*cats+cat]:std::exp(std::log(s.weights[cat])+log_scales[site*cats+cat]-center);total+=weight*p;d1+=weight*a;d2+=weight*b;
        }
        if(!(total>1e-200)) return {frozen_evaluate(edge,length),NAN,NAN};
        const double slope=d1/total;result[0]+=pattern_weights[site]*(std::log(total)+center);result[1]+=pattern_weights[site]*slope;result[2]+=pattern_weights[site]*(d2/total-slope*slope);
    }
    return result;
}

}
