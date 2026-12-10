#include "aioi/optimize.hpp"
#include "aioi/timing.hpp"
#include <stdexcept>
#include <algorithm>
#include <cmath>
#include <limits>

namespace aioi {
VectorMaximum maximize_simplex(std::vector<double> initial,double value,double lower,double upper,
    const std::function<bool(const std::vector<double>&,double&)>& evaluate,std::size_t iterations) {
    VectorMaximum best{initial,value};const auto n=initial.size();if(!n) return best;
    struct Vertex {std::vector<double> x;double value;};std::vector<Vertex> simplex{{initial,value}};
    auto trial=[&](std::vector<double> x,Vertex& v) {
        for(double& y:x) y=std::clamp(y,lower,upper);double f=0;
        if(!evaluate(x,f)) {best.complete=false;return false;}
        v={std::move(x),f};if(f>best.value) {best.x=v.x;best.value=f;}return true;
    };
    for(std::size_t i=0;i<n;++i) {auto x=initial;x[i]+=x[i]<upper-.15?.15:-.15;Vertex v;if(!trial(x,v)) return best;simplex.push_back(std::move(v));}
    for(std::size_t iteration=0;iteration<iterations;++iteration) {
        std::stable_sort(simplex.begin(),simplex.end(),[](const auto& a,const auto& b) {return a.value>b.value;});
        double diameter=0;for(const auto& v:simplex) for(std::size_t i=0;i<n;++i) diameter=std::max(diameter,std::abs(v.x[i]-simplex[0].x[i]));
        if(diameter<2e-4&&simplex[0].value-simplex[n].value<1e-6) break;
        std::vector<double> center(n,0);for(std::size_t j=0;j<n;++j) for(std::size_t i=0;i<n;++i) center[i]+=simplex[j].x[i]/static_cast<double>(n);
        auto point=[&](double scale) {auto x=center;for(std::size_t i=0;i<n;++i) x[i]+=scale*(center[i]-simplex[n].x[i]);return x;};
        Vertex reflected;if(!trial(point(1),reflected)) break;
        if(reflected.value>simplex[0].value) {Vertex expanded;if(!trial(point(2),expanded)) break;simplex[n]=expanded.value>reflected.value?std::move(expanded):std::move(reflected);}
        else if(reflected.value>simplex[n-1].value) simplex[n]=std::move(reflected);
        else {
            const bool outside=reflected.value>simplex[n].value;Vertex contracted;
            if(!trial(point(outside?.5:-.5),contracted)) break;
            if(contracted.value>(outside?reflected.value:simplex[n].value)) simplex[n]=std::move(contracted);
            else for(std::size_t j=1;j<=n;++j) {auto x=simplex[j].x;for(std::size_t i=0;i<n;++i) x[i]=(x[i]+simplex[0].x[i])*.5;Vertex v;if(!trial(x,v)) return best;simplex[j]=std::move(v);}
        }
    }
    return best;
}
ScalarMaximum maximize_bounded(double a,double b,double initial,double value,
    const std::function<bool(double,double&)>& evaluate,double tolerance,std::size_t iterations) {
    ScalarMaximum best{initial,value};
    auto trial=[&](double x,double& f) {
        ++best.trials;
        if(!evaluate(x,f)) {best.complete=false;return false;}
        if(f>best.value) {best.x=x;best.value=f;}return true;
    };
    double edge=0;if(!trial(a,edge)||!trial(b,edge)) return best;
    double x=best.x,fx=best.value;
    if(x<a||x>b) {x=(a+b)*.5;if(!trial(x,fx)) return best;}
    double w=x,v=x,fw=fx,fv=fx;
    double movement=0,previous=0;
    constexpr double golden=.3819660112501051;
    for(std::size_t i=0;i<iterations;++i) {
        const double midpoint=(a+b)*.5,tol=tolerance*(1+std::abs(x));
        if(std::abs(x-midpoint)<=2*tol-(b-a)*.5) break;
        bool parabola=false;double step=0;
        if(std::abs(previous)>tol&&std::isfinite(fx)&&std::isfinite(fw)&&std::isfinite(fv)) {
            const double r=(x-w)*(fx-fv),q0=(x-v)*(fx-fw);
            double p=(x-v)*q0-(x-w)*r,q=2*(q0-r);
            if(q>0) p=-p;else q=-q;
            const double old=previous;previous=movement;
            if(q>0&&std::abs(p)<std::abs(.5*q*old)&&p>q*(a-x)&&p<q*(b-x)) {
                step=p/q;parabola=true;
                const double u=x+step;if(u-a<2*tol||b-u<2*tol) step=std::copysign(tol,midpoint-x);
            }
        }
        if(!parabola) {previous=x<midpoint?b-x:a-x;step=golden*previous;}
        movement=step;const double u=x+(std::abs(step)>=tol?step:std::copysign(tol,step));double fu=0;
        if(!trial(u,fu)) break;
        if(fu>=fx) {if(u<x) b=x;else a=x;v=w;fv=fw;w=x;fw=fx;x=u;fx=fu;}
        else {if(u<x) a=u;else b=u;if(fu>=fw||w==x) {v=w;fv=fw;w=u;fw=fu;}else if(fu>=fv||v==x||v==w) {v=u;fv=fu;}}
    }
    return best;
}
VectorMaximum maximize_quasi_newton(std::vector<double> x,double value,
    const std::vector<double>& lower,const std::vector<double>& upper,
    const std::function<bool(const std::vector<double>&,double&)>& evaluate,std::size_t iterations,
    const std::function<bool(const std::vector<double>&,double&,std::vector<double>&)>& analytic_gradient,const DifferenceBatch& differences) {
    VectorMaximum best{x,value};const auto n=x.size();if(!n) return best;
    auto dot=[](const auto& a,const auto& b) {double sum=0;for(std::size_t i=0;i<a.size();++i) sum+=a[i]*b[i];return sum;};
    auto record=[&](const auto& point,double f) {
        if(std::isfinite(f)&&f>best.value) {best.x=point;best.value=f;}
    };
    auto trial=[&](const auto& point,double& f) {
        if(!evaluate(point,f)) {best.complete=false;return false;}
        record(point,f);
        return true;
    };
    auto gradient=[&](const auto& point,std::vector<double>& g) {
        if(analytic_gradient) {
            double f=0;if(!analytic_gradient(point,f,g)) {best.complete=false;return false;}
            if(std::isfinite(f)&&f>best.value) {best.x=point;best.value=f;}
            return g.size()==n&&std::isfinite(f)&&std::all_of(g.begin(),g.end(),[](double v) {return std::isfinite(v);});
        }
        TimingScope timing(TimingPhase::fit_gradient);
        g.resize(n);
        std::vector<std::vector<double>> stencil;
        if(differences) {
            stencil.reserve(2*n);
            for(std::size_t i=0;i<n;++i) {
                const double step=1e-4*(1+std::abs(point[i]));
                stencil.push_back(point);
                stencil.back()[i]=std::max(lower[i],point[i]-step);
                stencil.push_back(point);
                stencil.back()[i]=std::min(upper[i],point[i]+step);
            }
        }
        std::vector<double> batch;
        auto a=point,b=point;
        for(std::size_t i=0;i<n;++i) {
            const double step=1e-4*(1+std::abs(point[i]));
            a[i]=std::max(lower[i],point[i]-step);b[i]=std::min(upper[i],point[i]+step);
            double fa=0,fb=0;
            if(differences && 2*i>=batch.size()) {
                auto scores=differences(stencil,2*i);
                if(!scores.empty()) {
                    if(scores.size()%2 || scores.size()>stencil.size()-2*i)
                        throw std::logic_error("Invalid finite-difference batch");
                    batch.resize(2*i);
                    batch.insert(batch.end(),scores.begin(),scores.end());
                }
            }
            if(2*i<batch.size()) {
                fa=batch[2*i]; fb=batch[2*i+1];
                record(a,fa); record(b,fb);
            } else if(!trial(a,fa)||!trial(b,fb)) return false;
            if(!std::isfinite(fa)||!std::isfinite(fb)) return false;
            g[i]=(fb-fa)/(b[i]-a[i]);
            a[i]=point[i];b[i]=point[i];
        }
        return true;
    };
    std::vector<double> g;if(!gradient(x,g)) return best;
    std::vector<double> h(n*n,0);auto reset=[&]() {std::fill(h.begin(),h.end(),0);for(std::size_t i=0;i<n;++i) h[i*n+i]=1;};reset();
    std::vector<double> projected,direction,next,step,next_g,y,hy;
    for(std::size_t iteration=0;iteration<iterations;++iteration) {
        projected=g;for(std::size_t i=0;i<n;++i) if((x[i]<=lower[i]&&g[i]<0)||(x[i]>=upper[i]&&g[i]>0)) projected[i]=0;
        double norm=0;for(double v:projected) norm=std::max(norm,std::abs(v));if(norm<1e-4) break;
        direction.assign(n,0);for(std::size_t i=0;i<n;++i) for(std::size_t j=0;j<n;++j) direction[i]+=h[i*n+j]*projected[j];
        if(dot(direction,projected)<=0) {direction=projected;reset();}
        double magnitude=0;for(double v:direction) magnitude=std::max(magnitude,std::abs(v));if(magnitude>1) for(double& v:direction) v/=magnitude;
        next.resize(n);step.resize(n);double f=0;bool accepted=false;
        TimingScope line_timing(TimingPhase::fit_line_search);
        for(unsigned line=0;line<24;++line) {
            const double t=std::ldexp(1.,-static_cast<int>(line));
            for(std::size_t i=0;i<n;++i) {next[i]=std::clamp(x[i]+t*direction[i],lower[i],upper[i]);step[i]=next[i]-x[i];}
            const double slope=dot(g,step);if(slope<=0) continue;
            if(!trial(next,f)) return best;
            if(std::isfinite(f)&&f>=value+1e-4*slope) {accepted=true;break;}
        }
        line_timing.finish();
        if(!accepted) break;
        next_g.clear();if(!gradient(next,next_g)) return best;
        y.resize(n);hy.assign(n,0);for(std::size_t i=0;i<n;++i) y[i]=g[i]-next_g[i];
        const double sy=dot(step,y);
        if(sy>1e-12) {
            for(std::size_t i=0;i<n;++i) for(std::size_t j=0;j<n;++j) hy[i]+=h[i*n+j]*y[j];
            const double factor=(sy+dot(y,hy))/(sy*sy);
            for(std::size_t i=0;i<n;++i) for(std::size_t j=0;j<n;++j) h[i*n+j]+=factor*step[i]*step[j]-(hy[i]*step[j]+step[i]*hy[j])/sy;
        } else reset();
        x.swap(next);g.swap(next_g);value=f;
    }
    return best;
}

}
