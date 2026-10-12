// Development-only diagnostics. Production likelihoods and binaries are unchanged.
#include "aioi/search.hpp"
#include "aioi/optimize.hpp"
#include "aioi/error.hpp"
#include <array>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <map>
#include <optional>
#include <sstream>

using namespace aioi;
namespace {
constexpr double neg=-std::numeric_limits<double>::infinity();
constexpr double scale=3.044522437723423; // log(21), propensities bounded by 20
struct Fit {DtlParameters p{0,0,0};double eta=0,ll=neg;std::size_t trials=0;};
double& rate(DtlParameters& p,unsigned i) {return i==0?p.duplication:i==1?p.transfer:p.loss;}
double rate(const DtlParameters& p,unsigned i) {return i==0?p.duplication:i==1?p.transfer:p.loss;}
void number(double x) {if(std::isfinite(x)) std::cout<<x;else std::cout<<"null";}
void emit(const Fit& f) {
    std::cout<<"{\"D\":"<<f.p.duplication<<",\"T\":"<<f.p.transfer<<",\"L\":"<<f.p.loss<<",\"eta\":"<<f.eta<<",\"log_reconciliation\":";
    number(f.ll);std::cout<<",\"evaluations\":"<<f.trials<<"}";
}
Fit fit(const Tree& s,const QualityResult& q,const std::map<std::string,std::string>& m,
        const Tree& g,std::optional<double> fixed_t,std::optional<double> fixed_eta,
        const std::vector<Fit>& incumbents={}) {
    Fit best;
    auto evaluate=[&](DtlParameters p,double eta,double& ll) {
        ++best.trials;
        try {UndatedDtl backend(s,q,m,p);ll=backend.evaluate(g,eta).log_likelihood;}
        catch(const Error& e) {if(e.code()!=ExitCode::input) throw;ll=neg;}
        if(ll>best.ll) {best.p=p;best.eta=eta;best.ll=ll;}return true;
    };
    std::vector<Fit> starts=incumbents;
    starts.push_back({{0,0,0},0});starts.push_back({{.01,.01,.1},.2});
    starts.push_back({{.3,.1,1},.5});
    std::vector<unsigned> axes{0};if(!fixed_t) axes.push_back(1);axes.push_back(2);
    if(!fixed_eta) axes.push_back(3);
    auto pack=[&](const Fit& f) {std::vector<double> v;for(auto a:axes) v.push_back(a==3?f.eta*scale:std::log1p(rate(f.p,a)));return v;};
    auto trial=[&](const std::vector<double>& v,double& ll) {
        DtlParameters p{0,fixed_t.value_or(0),0};double eta=fixed_eta.value_or(0);
        for(std::size_t i=0;i<axes.size();++i) if(axes[i]==3) eta=v[i]/scale;else rate(p,axes[i])=std::expm1(v[i]);
        return evaluate(p,eta,ll);
    };
    for(auto start:starts) {
        if(fixed_t) start.p.transfer=*fixed_t;if(fixed_eta) start.eta=*fixed_eta;
        auto v=pack(start);double ll;trial(v,ll);maximize_simplex(v,ll,0,scale,trial,200);
    }
    for(unsigned pass=0;pass<5;++pass) {
        const double before=best.ll;
        for(std::size_t axis=0;axis<axes.size();++axis) {
            const auto v=pack(best);
            maximize_bounded(0,scale,v[axis],best.ll,[&](double x,double& ll) {auto w=v;w[axis]=x;return trial(w,ll);},2e-6,56);
        }
        if(!(best.ll>before+1e-7)) break;
    }
    if(std::isfinite(best.ll)) {
        UndatedDtl dense(s,q,m,best.p,"uniform",true,false);
        if(std::abs(dense.evaluate(g,best.eta).log_likelihood-best.ll)>1e-8) throw std::runtime_error("dense profile mismatch");
    }
    return best;
}
std::pair<Tree,double> branches(Tree tree,SequenceLikelihood& seq) {
    Tree best=tree;double bestll=neg;
    for(double start:{-1.,.1,.3}) {
        auto candidate=tree;
        for(auto i:postorder(candidate)) if(i!=candidate.root&&(start>=0||!candidate.nodes[i].length)) candidate.nodes[i].length=start>=0?start:.1;
        double ll=seq.evaluate(candidate);
        for(unsigned pass=0;pass<60;++pass) {
            const double before=ll;
            for(auto i:postorder(candidate)) if(i!=candidate.root) {
                auto profile=seq.edge_likelihood(candidate,i);
                auto optimum=maximize_bounded(0,10,*candidate.nodes[i].length,ll,[&](double x,double& value) {value=profile.evaluate(x);return true;},1e-8,64);
                if(optimum.value>ll+1e-9) {candidate.nodes[i].length=optimum.x;ll=seq.evaluate(candidate);if(std::abs(ll-optimum.value)>1e-7) throw std::runtime_error("branch score mismatch");}
            }
            if(ll-before<1e-7) break;
        }
        if(ll>bestll) {best=std::move(candidate);bestll=ll;}
    }
    return {best,bestll};
}
}
int main(int argc,char** argv) {try {
    std::cout<<std::setprecision(17);
    if(argc==4&&std::string(argv[1])=="branches") {
        auto alignment=parse_fasta(read_text(argv[2]),"dna");
        SequenceLikelihood seq(alignment,make_substitution(parse_model("JC",Datatype::dna),Datatype::dna));
        std::ifstream input(argv[3]);if(!input) throw std::runtime_error("missing candidate TSV");std::string line;
        while(std::getline(input,line)) {auto tab=line.find('\t');if(tab==std::string::npos) throw std::runtime_error("candidate TSV requires id and tree");
            auto b=branches(parse_newick(line.substr(tab+1),false),seq);
            std::cout<<"{\"id\":"<<json_string(line.substr(0,tab))<<",\"tree\":"<<json_string(canonical_newick(b.first))<<",\"log_sequence\":"<<b.second<<"}\n";
        }return 0;
    }
    if(argc!=5||(std::string(argv[1])!="profiles"&&std::string(argv[1])!="surface")) return 3;
    auto s=parse_newick(read_text(argv[2]),true);auto m=parse_mapping(read_text(argv[3]));
    std::map<std::string,std::size_t> observed;for(const auto& [gene,species]:m) {(void)gene;++observed[species];}
    auto q=validate_quality(std::nullopt,s.leaf_labels(),observed);
    std::ifstream input(argv[4]);if(!input) throw std::runtime_error("missing candidate TSV");std::string line;
    while(std::getline(input,line)) {
        auto tab=line.find('\t');if(tab==std::string::npos) throw std::runtime_error("candidate TSV requires id and tree");
        auto tree=parse_newick(line.substr(tab+1),false);
        std::cout<<"{\"id\":"<<json_string(line.substr(0,tab))<<",\"roots\":[";bool comma=false;
        for(const auto& root:std::string(argv[1])=="profiles"?root_candidates(tree):std::vector<Tree>{tree}) {
            if(comma) std::cout<<',';comma=true;
            std::cout<<"{\"tree\":"<<json_string(canonical_newick(root))<<",\"profiles\":{\"DL\":";
            const auto dl=fit(s,q,m,root,0.,0.);emit(dl);
            const auto dtl=fit(s,q,m,root,std::nullopt,0.,{dl});std::cout<<",\"DTL\":";emit(dtl);
            const auto dlx=fit(s,q,m,root,0.,std::nullopt,{dl});std::cout<<",\"DLX\":";emit(dlx);
            const auto x=fit(s,q,m,root,std::nullopt,std::nullopt,{dtl,dlx});std::cout<<",\"DTLX\":";emit(x);
            if(x.ll+1e-8<std::max(dtl.ll,dlx.ll)||dtl.ll+1e-8<dl.ll||dlx.ll+1e-8<dl.ll) throw std::runtime_error("nested incumbent lost");
            std::cout<<"}";
            if(std::string(argv[1])=="surface") {
                std::cout<<",\"T_eta_profile\":[";bool pc=false;
                for(double t:{0.,.005,.02,.1,.5,2.}) for(double eta:{0.,.05,.2,.5,1.}) {
                    if(pc) std::cout<<',';pc=true;emit(fit(s,q,m,root,t,eta));
                }
                std::cout<<"]";
            }
            std::cout<<"}";
        }
        std::cout<<"]}\n";std::cout.flush();std::cerr<<"completed "<<line.substr(0,tab)<<'\n';
    }return 0;
} catch(const Error& e) {std::cerr<<e.what()<<'\n';return static_cast<int>(e.code());}
  catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;} }
