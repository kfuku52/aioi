// Development-only fixed-topology diagnosis, linked to unchanged native core.
#include "aioi/parameters.hpp"
#include "aioi/optimize.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <sstream>
using namespace aioi;
namespace {
constexpr double neg=-std::numeric_limits<double>::infinity();
struct Fit {DtlParameters p;double eta=0,ll=neg;std::size_t trials=0;};
void number(double x) {if(std::isfinite(x)) std::cout<<x;else std::cout<<"null";}
void output(const Fit& f) {std::cout<<"{\"D\":"<<f.p.duplication<<",\"T\":"<<f.p.transfer<<",\"L\":"<<f.p.loss<<",\"eta\":"<<f.eta<<",\"log_reconciliation\":";number(f.ll);std::cout<<",\"trials\":"<<f.trials<<"}";}
// Coefficients of the multitype copy-count PGF. The zero-copy coefficient is
// native E; positive coefficients solve the same hidden linear equations.
std::vector<double> counts(const Tree& s,const UndatedDtl& backend,DtlParameters p,unsigned maximum) {
    const auto n=s.nodes.size();const auto& e=backend.extinction();
    std::vector<std::vector<std::size_t>> rec(n);auto desc=[&](std::size_t a,std::size_t b) {while(s.nodes[b].parent) {b=*s.nodes[b].parent;if(a==b) return true;}return false;};
    std::vector<double> ps(n),pd(n),pt(n),matrix(n*n,0);
    for(std::size_t i=0;i<n;++i) {
        for(std::size_t j=0;j<n;++j) if(i!=j&&!desc(i,j)&&!desc(j,i)) rec[i].push_back(j);
        const double transfer=rec[i].empty()?0:p.transfer,den=1+p.duplication+transfer+p.loss;
        ps[i]=1/den;pd[i]=p.duplication/den;pt[i]=transfer/den;
        double mean=0;for(auto j:rec[i]) mean+=e[j];if(!rec[i].empty()) mean/=rec[i].size();
        matrix[i*n+i]=1-2*pd[i]*e[i]-pt[i]*mean;
        for(auto j:rec[i]) matrix[i*n+j]-=pt[i]*e[i]/rec[i].size();
        const auto& c=s.nodes[i].children;if(!c.empty()) {matrix[i*n+c[0]]-=ps[i]*e[c[1]];matrix[i*n+c[1]]-=ps[i]*e[c[0]];}
    }
    auto lu=matrix;std::vector<std::size_t> pivots(n);
    for(std::size_t k=0;k<n;++k) {
        auto pivot=k;for(std::size_t i=k+1;i<n;++i) if(std::abs(lu[i*n+k])>std::abs(lu[pivot*n+k])) pivot=i;
        if(std::abs(lu[pivot*n+k])<1e-14) throw std::runtime_error("count PGF singular solve");pivots[k]=pivot;
        if(k!=pivot) for(std::size_t j=0;j<n;++j) std::swap(lu[k*n+j],lu[pivot*n+j]);
        for(std::size_t i=k+1;i<n;++i) {lu[i*n+k]/=lu[k*n+k];for(std::size_t j=k+1;j<n;++j) lu[i*n+j]-=lu[i*n+k]*lu[k*n+j];}
    }
    std::vector<std::vector<double>> f(maximum+1,std::vector<double>(n,0));f[0]=e;std::vector<double> mass(maximum+1);for(double v:e) mass[0]+=v/n;
    for(unsigned k=1;k<=maximum;++k) {
        std::vector<double> source(n,0);
        for(unsigned a=1;a<k;++a) for(std::size_t i=0;i<n;++i) {
            double mean=0;for(auto j:rec[i]) mean+=f[k-a][j];if(!rec[i].empty()) mean/=rec[i].size();
            source[i]+=pd[i]*f[a][i]*f[k-a][i]+pt[i]*f[a][i]*mean;
            const auto& c=s.nodes[i].children;if(!c.empty()) source[i]+=ps[i]*f[a][c[0]]*f[k-a][c[1]];
        }
        if(k==1) for(std::size_t i=0;i<n;++i) if(s.nodes[i].leaf()) source[i]+=ps[i]; // rho=1
        auto x=source;
        for(std::size_t i=0;i<n;++i) {if(pivots[i]!=i) std::swap(x[i],x[pivots[i]]);for(std::size_t j=i+1;j<n;++j) x[j]-=lu[j*n+i]*x[i];}
        for(std::size_t i=n;i-->0;) {for(std::size_t j=i+1;j<n;++j) x[i]-=lu[i*n+j]*x[j];x[i]/=lu[i*n+i];}
        double norm=0,residual=0;for(std::size_t i=0;i<n;++i) {double value=0;for(std::size_t j=0;j<n;++j) value+=matrix[i*n+j]*x[j];residual=std::max(residual,std::abs(value-source[i]));norm=std::max(norm,std::abs(source[i]));if(x[i]<-1e-12) throw std::runtime_error("negative copy-count mass");mass[k]+=x[i]/n;}
        if(residual>1e-10*std::max(norm,1e-100)) throw std::runtime_error("count PGF residual");f[k]=std::move(x);
    }
    return mass;
}
QualityResult quality(const Tree& s,const std::map<std::string,std::string>& m) {std::map<std::string,std::size_t> observed;for(const auto& [g,t]:m) {(void)g;++observed[t];}return validate_quality(std::nullopt,s.leaf_labels(),observed);}
Fit standard(ValidationReport r,const std::map<std::string,std::string>& mapping,const Tree& tree,SequenceLikelihood& seq,bool x,bool automatic,double eta) {
    Fit best;for(double start:automatic?std::vector<double>{eta,.5}:std::vector<double>{eta}) {
        r.reconciliation=x?"DTLX":"DTL";SubstitutionParameters sp;DtlParameters p{.1,.1,.2};auto backend=std::make_unique<UndatedDtl>(r.species_tree,r.quality,mapping,p);
        SearchModel model{seq,backend.get(),start,{}};auto score=score_tree(tree,seq,backend.get(),start);ParameterEstimator fit(r,mapping,"uniform",true,automatic,sp,p,backend,model);std::size_t used=1;
        for(unsigned pass=0;pass<6;++pass) {const double before=score.objective;if(!fit.fit(tree,score,used,30000)) throw std::runtime_error("diagnostic parameter budget exhausted");if(score.objective-before<1e-7) break;}
        UndatedDtl dense(r.species_tree,r.quality,mapping,p,"uniform",true,false);const double ll=dense.evaluate(tree,model.eta).log_likelihood;
        if(std::abs(ll-score.reconciliation)>1e-8) throw std::runtime_error("profile dense mismatch");if(ll>best.ll) best={p,model.eta,ll,used};
    }return best;
}
Fit selected(const ValidationReport& r,const std::map<std::string,std::string>& mapping,const Tree& tree,bool x,unsigned maximum) {
    Fit best;const double scale=std::log(21.);
    auto evaluate=[&](const std::vector<double>& v,double& ll) {++best.trials;DtlParameters p{std::expm1(v[0]),std::expm1(v[1]),std::expm1(v[2])};double eta=x?v[3]/scale:0;
        try {UndatedDtl backend(r.species_tree,r.quality,mapping,p);const auto score=backend.evaluate(tree,eta);if(!std::isfinite(score.log_unconditional)) {ll=neg;return true;}
            const auto mass=counts(r.species_tree,backend,p,maximum);double z=0;for(unsigned k=6;k<=maximum;++k) z+=mass[k];ll=z>0?score.log_unconditional-std::log(z):neg;
            if(ll>best.ll) {best.p=p;best.eta=eta;best.ll=ll;}
        } catch(const Error& e) {if(e.code()!=ExitCode::input) throw;ll=neg;}return true;};
    for(const auto& s:std::vector<std::vector<double>>{{.1,.1,.2,0},{.01,.01,.1,.2},{.3,.1,1,.5}}) {
        std::vector<double> v{std::log1p(s[0]),std::log1p(s[1]),std::log1p(s[2])};if(x) v.push_back(s[3]*scale);double ll=0;evaluate(v,ll);maximize_simplex(v,ll,0,scale,evaluate,240);
    }
    for(unsigned pass=0;pass<4;++pass) {
        const double before=best.ll;
        for(unsigned axis=0;axis<(x?4U:3U);++axis) {std::vector<double> v{std::log1p(best.p.duplication),std::log1p(best.p.transfer),std::log1p(best.p.loss)};if(x) v.push_back(best.eta*scale);
            maximize_bounded(0,scale,v[axis],best.ll,[&](double value,double& ll) {auto w=v;w[axis]=value;return evaluate(w,ll);},2e-5,60);}
        if(best.ll-before<1e-6) break;
    }return best;
}
std::pair<Tree,double> branches(const Tree& tree,SequenceLikelihood& seq) {
    Tree best=tree;double bestll=neg;
    for(double start:{.1,.3}) {
        Tree candidate=tree;for(auto i:postorder(candidate)) if(i!=candidate.root) candidate.nodes[i].length=start;double ll=seq.evaluate(candidate);
        for(unsigned pass=0;pass<50;++pass) {
            const double before=ll;
            for(auto i:postorder(candidate)) if(i!=candidate.root) {
                const auto profile=seq.edge_likelihood(candidate,i);const auto fit=maximize_bounded(0,10,candidate.nodes[i].length.value_or(.1),ll,[&](double length,double& value) {value=profile.evaluate(length);return true;},1e-8,64);
                if(fit.value>ll+1e-9) {candidate.nodes[i].length=fit.x;const double actual=seq.evaluate(candidate);if(std::abs(actual-fit.value)>1e-7) throw std::runtime_error("branch profile mismatch");ll=actual;}
            }
            if(ll-before<1e-7) break;
        }
        if(ll>bestll) {bestll=ll;best=std::move(candidate);}
    }
    return {best,bestll};
}
}
int main(int argc,char** argv) {try {
    if(argc<2) return 2;const std::string mode=argv[1];std::cout<<std::setprecision(17);
    if(mode=="counts") {
        if(argc!=6) return 2;const auto s=parse_newick(read_text(argv[2]),true);const auto m=parse_mapping(read_text(argv[3]));const auto q=quality(s,m);std::istringstream input(read_text(argv[4]));std::string id;double d,t,l;unsigned maximum=std::stoul(argv[5]);
        while(input>>id>>d>>t>>l) {UndatedDtl backend(s,q,m,{d,t,l});const auto p=counts(s,backend,{d,t,l},maximum);std::cout<<"{\"id\":"<<json_string(id)<<",\"mass\":[";for(std::size_t i=0;i<p.size();++i) {if(i) std::cout<<',';std::cout<<p[i];}std::cout<<"]}\n";}return 0;
    }
    if(mode!="scan"||argc!=8) return 2;
    ValidationReport r;r.species_tree=parse_newick(read_text(argv[2]),true);const auto mapping=parse_mapping(read_text(argv[3]));r.quality=quality(r.species_tree,mapping);r.model=parse_model("JC",Datatype::dna);
    std::vector<std::pair<std::string,Alignment>> alignments;std::ifstream af(argv[4]);std::string label,path;while(af>>label>>path) alignments.push_back({label,parse_fasta(read_text(path),"dna")});if(alignments.empty()) return 2;
    const bool range=std::string(argv[6])=="range";const unsigned maximum=std::stoul(argv[7]);r.alignment=alignments[0].second;SequenceLikelihood parameter_seq(r.alignment,make_substitution(r.model,Datatype::dna));
    std::ifstream tf(argv[5]);std::string line;unsigned total=0;
    while(std::getline(tf,line)) {
        const auto split=line.find('\t');if(split==std::string::npos) continue;label=line.substr(0,split);auto tree=parse_newick(line.substr(split+1),false);for(auto i:postorder(tree)) if(i!=tree.root&&!tree.nodes[i].length) tree.nodes[i].length=.1;
        std::vector<std::pair<std::string,std::pair<Tree,double>>> seqs;
        for(const auto& [a,alignment]:alignments) {SequenceLikelihood seq(alignment,make_substitution(r.model,Datatype::dna));seqs.push_back({a,branches(tree,seq)});}
        const auto roots=root_candidates(seqs[0].second.first);
        std::cout<<"{\"id\":"<<json_string(label)<<",\"sequences\":[";bool comma=false;for(const auto& [a,b]:seqs) {if(comma) std::cout<<',';comma=true;std::cout<<"{\"alignment\":"<<json_string(a)<<",\"log_sequence\":"<<b.second<<",\"tree\":"<<json_string(canonical_newick(b.first))<<"}";}
        std::cout<<"],\"roots\":[";comma=false;
        for(const auto& rooted:roots) {
            if(comma) std::cout<<',';comma=true;std::cout<<"{\"tree\":"<<json_string(canonical_newick(rooted,false))<<",\"profiles\":{\"DTL_ml\":";output(standard(r,mapping,rooted,parameter_seq,false,false,0));std::cout<<",\"X_ml\":";output(standard(r,mapping,rooted,parameter_seq,true,true,0));
            for(double eta:{.05,.2,.5}) {std::cout<<",\"X_fixed_eta_"<<eta<<"\":";output(standard(r,mapping,rooted,parameter_seq,true,false,eta));}
            UndatedDtl gen(r.species_tree,r.quality,mapping,{.12,.06,.2});for(double eta:{0.,.05,.2,.5}) {std::cout<<",\"known_rates_eta_"<<eta<<"\":";output({{.12,.06,.2},eta,gen.evaluate(rooted,eta).log_likelihood,1});}
            if(range) {std::cout<<",\"DTL_size_selected\":";output(selected(r,mapping,rooted,false,maximum));std::cout<<",\"X_size_selected\":";output(selected(r,mapping,rooted,true,maximum));}
            std::cout<<"}}";
        }
        std::cout<<"]}\n";std::cout.flush();if(++total%5==0) std::cerr<<"completed topologies "<<total<<'\n';
    }
    return 0;
} catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;} }
