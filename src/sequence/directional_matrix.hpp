#pragma once
#include "aioi/error.hpp"
#include "aioi/detail/nq_pfam.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <numeric>
#include <vector>

namespace aioi::detail::directional {
template<size_t N> using Row=std::array<double,N>;
template<size_t N> using Matrix=std::array<Row<N>,N>;

template<size_t N> struct Generator {Matrix<N> q{};Row<N> pi{};};
template<size_t N> Generator<N> normalize(Matrix<N> q) {
    Matrix<N> system{};Row<N> rhs{};
    for(size_t i=0;i<N;++i) {
        q[i][i]=0;q[i][i]=-std::accumulate(q[i].begin(),q[i].end(),0.);
        for(size_t j=0;j<N-1;++j) system[j][i]=q[i][j];
        system[N-1][i]=1;
    }
    rhs.back()=1;
    for(size_t k=0;k<N;++k) {
        size_t pivot=k;
        for(size_t i=k+1;i<N;++i) if(std::abs(system[i][k])>std::abs(system[pivot][k])) pivot=i;
        if(system[pivot][k]==0) throw Error(ExitCode::numerical,"Singular stationary equations");
        std::swap(system[k],system[pivot]);std::swap(rhs[k],rhs[pivot]);
        for(size_t i=k+1;i<N;++i) {
            const double r=system[i][k]/system[k][k];
            for(size_t j=k+1;j<N;++j) system[i][j]-=r*system[k][j];
            rhs[i]-=r*rhs[k];
        }
    }
    for(size_t i=N;i-->0;) {
        for(size_t j=i+1;j<N;++j) rhs[i]-=system[i][j]*rhs[j];
        rhs[i]/=system[i][i];
        if(!(rhs[i]>0)) throw Error(ExitCode::numerical,"Invalid stationary frequency");
    }
    double mean=0;for(size_t i=0;i<N;++i) mean-=rhs[i]*q[i][i];
    for(auto& row:q) for(double& x:row) x/=mean;
    return {q,rhs};
}
template<size_t N> Matrix<N> multiply(const Matrix<N>& a,const Matrix<N>& b) {
    Matrix<N> c{};
    for(size_t i=0;i<N;++i) for(size_t k=0;k<N;++k)
        for(size_t j=0;j<N;++j) c[i][j]+=a[i][k]*b[k][j];
    return c;
}
template<size_t N> double jump_rate(const Matrix<N>& q) {
    double rate=0;
    for(size_t i=0;i<N;++i) rate=std::max(rate,-q[i][i]);
    return rate;
}
template<size_t N> Matrix<N> jump_matrix(const Matrix<N>& q,double rate) {
    Matrix<N> jump{};
    for(size_t i=0;i<N;++i) {
        for(size_t j=0;j<N;++j) jump[i][j]=q[i][j]/rate;
        jump[i][i]+=1;
    }
    return jump;
}
// Uniformize on a small interval and square to reach the requested distance.
template<size_t N,class Power> Matrix<N> transition_series(double x,Power power) {
    if(!std::isfinite(x)) throw Error(ExitCode::numerical,"Nonfinite directional branch distance");
    int squares=0;
    while(x>.5) {x*=.5;++squares;}
    Matrix<N> out{};
    double weight=std::exp(-x);
    for(size_t i=0;i<N;++i) out[i][i]=weight;
    for(unsigned k=1;k<=18 && x>0;++k) {
        const auto& term=power(k);
        weight*=x/k;
        for(size_t i=0;i<N;++i) for(size_t j=0;j<N;++j) out[i][j]+=weight*term[i][j];
        if(weight<1e-18 && k>=N-1) break;
    }
    for(int k=0;k<squares;++k) {
        out=multiply(out,out);
        for(auto& row:out) {
            double sum=std::accumulate(row.begin(),row.end(),0.);
            for(double& v:row) v/=sum;
        }
    }
    return out;
}

template<size_t N> Matrix<N> transition(const Matrix<N>& q,double length) {
    const auto rate=jump_rate(q);
    const auto jump=jump_matrix(q,rate);
    Matrix<N> term=jump;
    return transition_series<N>(rate*length,[&](unsigned k)->const Matrix<N>& {
        if(k>1) term=multiply(term,jump);
        return term;
    });
}

// Every category and branch of a fixed generator uses the same powers of
// I + Q/lambda. Only the scalar Poisson weights and the squaring depth change.
template<size_t N> class SharedTransitionSeries {
    double rate_;
    std::vector<Matrix<N>> powers_;
public:
    explicit SharedTransitionSeries(const Matrix<N>& q):rate_(jump_rate(q)) {
        powers_.reserve(18);
        powers_.push_back(jump_matrix(q,rate_));
    }
    Matrix<N> at(double length) {
        return transition_series<N>(rate_*length,[&](unsigned k)->const Matrix<N>& {
            if(k>powers_.size()) powers_.push_back(multiply(powers_.back(),powers_.front()));
            return powers_[k-1];
        });
    }
};

inline const Generator<20>& nq_generator() {
    static const auto model=[] {
        Matrix<20> q{};
        for(size_t i=0;i<20;++i) std::copy_n(nq_pfam.data()+i*20,20,q[i].begin());
        return normalize(q);
    }();
    return model;
}
}
