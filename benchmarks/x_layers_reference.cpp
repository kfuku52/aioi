// Small-tree research only: matched optimizer for one or two X1 layers.
#include "aioi/reconciliation.hpp"
#include "aioi/optimize.hpp"
#include "aioi/likelihood.hpp"
#include "aioi/error.hpp"
#include <array>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <sstream>

using namespace aioi;
namespace aioi::research {
struct Target {std::string id;Tree tree;DtlParameters seed;double eta;};
struct Fit {DtlParameters p{0,0,0};double eta=0,ll=-std::numeric_limits<double>::infinity();std::size_t trials=0;bool complete=true;};
struct Kernel {
    std::size_t size=0,degree=0;std::vector<double> coefficients;
    explicit Kernel(const std::string& path) {
        std::ifstream file(path);if(!(file>>size>>degree)||size>105||size<3||degree>4) unsupported("small X2 reference kernel supports 3..5 leaves");
        coefficients.resize(size*size*(degree+1));
        for(auto& x:coefficients) if(!(file>>x)||!std::isfinite(x)) invalid("invalid X2 polynomial kernel");
    }
    std::vector<double> matrix(double eta) const {
        std::vector<double> out(size*size);
        for(std::size_t i=0;i<out.size();++i) {
            double value=0;for(std::size_t k=degree+1;k-->0;) value=value*eta+coefficients[i*(degree+1)+k];
            if(value< -1e-12) throw std::runtime_error("negative X1 kernel entry");out[i]=std::max(0.,value);
        }
        for(std::size_t i=0;i<size;++i) {double sum=0;for(std::size_t j=0;j<size;++j) sum+=out[i*size+j];if(std::abs(sum-1)>1e-12) throw std::runtime_error("X1 kernel row does not normalize");}
        return out;
    }
};
class Likelihood {
    const Tree& species_;const QualityResult& quality_;const std::map<std::string,std::string>& mapping_;
    const std::vector<Target>& targets_;const Kernel& kernel_;
    DtlParameters cached_{-1,-1,-1};std::vector<double> weights_;double scale_=0;
public:
    Likelihood(const Tree& s,const QualityResult& q,const std::map<std::string,std::string>& m,const std::vector<Target>& t,const Kernel& k):species_(s),quality_(q),mapping_(m),targets_(t),kernel_(k) {}
    double evaluate(std::size_t target,DtlParameters p,double eta,unsigned layers) {
        if(p.duplication!=cached_.duplication||p.transfer!=cached_.transfer||p.loss!=cached_.loss) {
            UndatedDtl backend(species_,quality_,mapping_,p);weights_.clear();scale_=-std::numeric_limits<double>::infinity();
            for(const auto& t:targets_) {const auto ll=backend.evaluate(t.tree,0).log_likelihood;weights_.push_back(ll);scale_=std::max(scale_,ll);}
            for(auto& w:weights_) w=std::isfinite(scale_)?std::exp(w-scale_):0;
            cached_=p;
        }
        auto weights=weights_;const auto matrix=kernel_.matrix(eta);
        for(unsigned layer=0;layer<layers;++layer) {
            std::vector<double> next(kernel_.size,0);
            for(std::size_t i=0;i<kernel_.size;++i) for(std::size_t j=0;j<kernel_.size;++j) next[j]+=weights[i]*matrix[i*kernel_.size+j];
            weights=std::move(next);
        }
        return weights[target]>0?std::log(weights[target])+scale_:-std::numeric_limits<double>::infinity();
    }
};
Fit profile(Likelihood& likelihood,std::size_t target,const Target& seed,unsigned layers) {
    Fit best;const double bound=std::log(21.);
    auto evaluate=[&](const std::vector<double>& v,double& ll) {
        if(best.trials>=15000) {best.complete=false;return false;}
        ++best.trials;DtlParameters p{std::expm1(v[0]),std::expm1(v[1]),std::expm1(v[2])};const double eta=v[3]/bound;
        try {ll=likelihood.evaluate(target,p,eta,layers);}catch(const Error& e) {if(e.code()!=ExitCode::input) throw;ll=-std::numeric_limits<double>::infinity();}
        if(ll>best.ll) {best.p=p;best.eta=eta;best.ll=ll;}return true;
    };
    auto pack=[&](const Fit& f) {return std::vector<double>{std::log1p(f.p.duplication),std::log1p(f.p.transfer),std::log1p(f.p.loss),f.eta*bound};};
    for(const auto& start:std::vector<Fit>{{seed.seed,0},{{.01,.01,.1},.2},{{.3,.1,1},.5},{{.01,.01,.1},1}}) {
        auto v=pack(start);double ll;evaluate(v,ll);maximize_simplex(v,ll,0,bound,evaluate,240);
        if(!best.complete) break;
    }
    for(unsigned pass=0;pass<5;++pass) {
        const double before=best.ll;
        for(unsigned axis=0;axis<4;++axis) {const auto v=pack(best);maximize_bounded(0,bound,v[axis],best.ll,[&](double x,double& ll) {auto w=v;w[axis]=x;return evaluate(w,ll);},2e-6,56);}
        if(!best.complete) break;
        if(!(best.ll>before+1e-7)) break;
    }return best;
}
}

int main(int argc,char** argv) {try {
    if(argc!=7||(std::string(argv[1])!="profile"&&std::string(argv[1])!="verify")) return 3;
    const unsigned layers=std::stoul(argv[6]);if(layers!=1&&layers!=2) return 3;
    const auto s=parse_newick(read_text(argv[2]),true);const auto mapping=parse_mapping(read_text(argv[3]));
    std::map<std::string,std::size_t> observed;for(const auto& [g,t]:mapping) {(void)g;++observed[t];}
    const auto q=validate_quality(std::nullopt,s.leaf_labels(),observed);
    research::Kernel kernel(argv[4]);std::ifstream input(argv[5]);std::string line;std::vector<research::Target> targets;
    while(std::getline(input,line)) {
        std::istringstream fields(line);research::Target t;std::string text;
        if(!(fields>>t.id>>text>>t.seed.duplication>>t.seed.transfer>>t.seed.loss>>t.eta)) invalid("X2 TSV requires id tree D T L eta");
        t.tree=parse_newick(text,false);if(t.tree.leaf_labels().size()<3||t.tree.leaf_labels().size()>5) unsupported("X2 enumeration is limited to 3..5 leaves");
        targets.push_back(std::move(t));
    }
    if(targets.size()!=kernel.size) invalid("X2 kernel and complete rooted-tree list disagree");
    research::Likelihood likelihood(s,q,mapping,targets,kernel);std::cout<<std::setprecision(17);
    if(std::string(argv[1])=="verify") {
        double maximum=0,mass_max=0;
        for(const DtlParameters p:std::vector<DtlParameters>{{0,0,0},{.03,.01,.1},{.12,.06,.2}}) for(double eta:{0.,.2,.5,1.}) {
            UndatedDtl backend(s,q,mapping,p,"uniform",true,false);double base_mass=0,one_mass=0,two_mass=0;
            for(std::size_t j=0;j<targets.size();++j) {
                const double native=backend.evaluate(targets[j].tree,eta).log_likelihood;
                const double explicit_one=likelihood.evaluate(j,p,eta,1),explicit_two=likelihood.evaluate(j,p,eta,2);
                if(std::isfinite(native)!=std::isfinite(explicit_one)) throw std::runtime_error("X1 support mismatch");
                if(std::isfinite(native)) maximum=std::max(maximum,std::abs(native-explicit_one));
                base_mass+=std::exp(backend.evaluate(targets[j].tree,0).log_likelihood);one_mass+=std::exp(explicit_one);two_mass+=std::exp(explicit_two);
            }
            mass_max=std::max(mass_max,std::abs(base_mass-two_mass));
            if(std::abs(base_mass-one_mass)>1e-10||std::abs(base_mass-two_mass)>1e-10) throw std::runtime_error("X2 does not preserve DTL labelled copy-count mass");
        }
        if(maximum>1e-10) throw std::runtime_error("X1 exact convolution differs from native inverse recurrence");
        std::cout<<"{\"status\":\"passed\",\"rooted_topologies\":"<<targets.size()<<",\"native_X1_log_max_delta\":"<<maximum<<",\"copy_count_mass_max_delta\":"<<mass_max<<"}\n";return 0;
    }
    for(std::size_t j=0;j<targets.size();++j) {
        const auto fit=research::profile(likelihood,j,targets[j],layers);
        std::cout<<"{\"id\":"<<json_string(targets[j].id)<<",\"tree\":"<<json_string(canonical_newick(targets[j].tree))<<",\"model\":\"experimental_DTL_X_layers\",\"layers\":"<<layers<<",\"D\":"<<fit.p.duplication<<",\"T\":"<<fit.p.transfer<<",\"L\":"<<fit.p.loss<<",\"eta\":"<<fit.eta<<",\"log_reconciliation\":";
        if(std::isfinite(fit.ll)) std::cout<<fit.ll;else std::cout<<"null";
        std::cout<<",\"evaluations\":"<<fit.trials<<",\"complete\":"<<(fit.complete?"true":"false")<<"}\n";
    }return 0;
} catch(const Error& e) {std::cerr<<e.what()<<'\n';return static_cast<int>(e.code());}
  catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;} }
