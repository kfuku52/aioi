// Development-only fixed-tree T/eta grid, D and L locally reoptimized.
// No priors, topology/branch fitting or claim of global profile maxima / CI.
#include "aioi/reconciliation.hpp"
#include "aioi/optimize.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <cmath>
#include <chrono>
#include <iomanip>
#include <iostream>
#include <limits>
int main(int argc,char** argv) {try {
    if(argc!=8) {std::cerr<<"species gene mapping fitted_D fitted_T fitted_L fitted_eta\n";return 2;}
    const auto species=aioi::parse_newick(aioi::read_text(argv[1]),true),tree=aioi::parse_newick(aioi::read_text(argv[2]),false);
    const auto mapping=aioi::parse_mapping(aioi::read_text(argv[3]));std::map<std::string,std::size_t> observed;for(const auto& [g,s]:mapping) {(void)g;++observed[s];}
    const auto quality=aioi::validate_quality(std::nullopt,species.leaf_labels(),observed);
    const double d=aioi::parse_number(argv[4],"D"),t=aioi::parse_number(argv[5],"T"),l=aioi::parse_number(argv[6],"L"),eta=aioi::parse_number(argv[7],"eta");
    std::vector<double> ts{0,.01,.1,.3,1,t},etas{0,.05,.2,.5,1,eta};
    for(auto* points:{&ts,&etas}) {std::sort(points->begin(),points->end());points->erase(std::unique(points->begin(),points->end()),points->end());}
    double fresh_sum=0,reused_sum=0;
    auto start=std::chrono::steady_clock::now();
    for(unsigned i=0;i<200;++i) {aioi::UndatedDtl backend(species,quality,mapping,{.12,.06,.2},"uniform",true);fresh_sum+=backend.evaluate(tree,i/199.).log_likelihood;}
    const double fresh_seconds=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
    start=std::chrono::steady_clock::now();aioi::UndatedDtl reused(species,quality,mapping,{.12,.06,.2},"uniform",true);
    for(unsigned i=0;i<200;++i) reused_sum+=reused.evaluate(tree,i/199.).log_likelihood;
    const double reused_seconds=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
    if(std::abs(fresh_sum-reused_sum)>1e-8) throw std::runtime_error("eta backend reuse score mismatch");
    std::cout<<std::setprecision(17)<<"{\"eta_backend_microbenchmark\":{\"trials\":200,\"fresh_seconds\":"<<fresh_seconds<<",\"reused_seconds\":"<<reused_seconds<<",\"score_sum_delta\":"<<reused_sum-fresh_sum<<"},\"kind\":\"fixed_tree_T_eta_D_L_locally_reoptimized\",\"bounds_D_L\":[0,20],\"global_optimum_certified\":false,\"confidence_intervals\":false,\"points\":[";bool comma=false;
    for(double transfer:ts) for(double e:etas) {
        double best=-std::numeric_limits<double>::infinity();std::vector<double> bestx{std::log1p(d),std::log1p(l)};std::size_t trials=0;
        auto evaluate=[&](const auto& x,double& f) {
            ++trials;try {aioi::UndatedDtl backend(species,quality,mapping,{std::expm1(x[0]),transfer,std::expm1(x[1])},"uniform",true);f=backend.evaluate(tree,e).log_likelihood;}
            catch(const aioi::Error& error) {if(error.code()!=aioi::ExitCode::input) throw;f=-std::numeric_limits<double>::infinity();}
            if(f>best) {best=f;bestx=x;}return true;
        };
        for(auto start:std::vector<std::vector<double>>{{d,l},{.01,.1},{.3,1}}) {
            for(double& x:start) x=std::log1p(x);double value=0;evaluate(start,value);
            aioi::maximize_simplex(start,value,0,std::log(21.),evaluate,180);
        }
        for(unsigned pass=0;pass<3;++pass) for(unsigned axis=0;axis<2;++axis) {
            const auto original=bestx;auto trial=[&](double value,double& f) {auto x=original;x[axis]=value;return evaluate(x,f);};
            aioi::maximize_bounded(0,std::log(21.),original[axis],best,trial,2e-5,40);
        }
        if(comma) std::cout<<',';comma=true;
        std::cout<<"{\"transfer\":"<<transfer<<",\"eta\":"<<e<<",\"duplication\":"<<std::expm1(bestx[0])<<",\"loss\":"<<std::expm1(bestx[1])<<",\"log_reconciliation\":";
        if(std::isfinite(best)) std::cout<<best;else std::cout<<"null";std::cout<<",\"trials\":"<<trials<<"}";
    }
    std::cout<<"]}\n";return 0;
} catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 1;} }
