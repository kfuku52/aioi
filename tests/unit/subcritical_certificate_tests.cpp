#include "aioi/detail/dense_lu.hpp"
#include "aioi/detail/tree_transfer_solve.hpp"
#include "aioi/reconciliation.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <cmath>
#include <iostream>
#include <limits>
#include <stdexcept>

namespace {
unsigned checks=0;
void expect(bool value,const char* message) {++checks;if(!value) throw std::runtime_error(message);}
bool ancestor(const aioi::Tree& tree,aioi::NodeId a,aioi::NodeId b) {
    while(tree.nodes[b].parent) {b=*tree.nodes[b].parent;if(a==b) return true;}
    return false;
}
void check_dense_margin() {
    constexpr std::size_t n=1025;
    constexpr double margin=1e-12,diagonal=.5;
    for(double gap:{1.1e-12,1.012e-12,.9e-12}) {
        const double coupling=std::ldexp(diagonal-gap,-10);
        // With exactly 1024 equal off-diagonal entries, every row sum of
        // the nonnegative mean matrix is the known spectral radius.
        const double represented_gap=diagonal-std::ldexp(coupling,10);
        std::vector<double> matrix(n*n,-coupling);
        for(std::size_t i=0;i<n;++i) matrix[i*n+i]=diagonal;
        const aioi::detail::DenseLu dense(std::move(matrix),true);
        bool certified=false;
        try {
            const auto witness=dense.positive_witness(margin);
            certified=std::all_of(witness.begin(),witness.end(),[](double v) {return v>0&&std::isfinite(v);});
        } catch(const aioi::Error& error) {
            if(error.code()!=aioi::ExitCode::numerical) throw;
        }
        expect(certified==(represented_gap>margin),"Dense row certification disagrees with the known spectral margin");
        bool uniform_certified=false;
        try {
            dense.certify_positive_witness(std::vector<double>(n,1.),margin);
            uniform_certified=true;
        } catch(const aioi::Error& error) {
            if(error.code()!=aioi::ExitCode::numerical) throw;
        }
        expect(uniform_certified==(represented_gap>margin),"Supplied witness disagrees with the known spectral margin");
    }
}
void check_tree_witness_margin() {
    const auto species=aioi::parse_newick("(s0,s1);",true);
    constexpr double margin=1e-12;
    for(double gap:{1.1e-12,.9e-12}) {
        std::vector<double> diagonal(3,.5),zero(3,0.),recipient(3,.5-gap);
        recipient[species.root]=0.;
        const aioi::detail::TreeTransferSolve factor(species,diagonal,zero,zero,recipient,true);
        bool certified=false;
        try {
            const auto h=factor.positive_witness(margin);
            certified=std::all_of(h.begin(),h.end(),[](double v) {return v>0 && std::isfinite(v);});
        } catch(const aioi::Error& error) {
            if(error.code()!=aioi::ExitCode::numerical) throw;
        }
        expect(certified==(gap>margin),"Tree witness disagrees with the known spectral margin");
    }
}
void check_zero_transfer_deep_species_tree() {
    std::string text="s0";
    for(unsigned i=1;i<32;++i)
        text="("+text+",s"+std::to_string(i)+")";
    const auto species=aioi::parse_newick(text+";",true);
    text.replace(text.find("s0"),2,"(s0,duplicate)");
    const auto gene=aioi::parse_newick(text+";",false);
    std::map<std::string,std::string> mapping{{"duplicate","s0"}};
    aioi::QualityResult quality;
    for(const auto& label:species.leaf_labels()) {
        quality.species[label].detection=1.;
        mapping[label]=label;
    }
    const aioi::DtlParameters rates{0.72532763166669845,0.,0.};
    const aioi::UndatedDtl search(species,quality,mapping,rates);
    const aioi::UndatedDtl reference(species,quality,mapping,rates,"uniform",true,false,false,
                                    aioi::RecipientAggregation::positive_subtrees,aioi::ReferenceSolve::batched);
    expect(search.finite_process_bound()<1-1e-12 && reference.finite_process_bound()<1-1e-12,
           "Zero-transfer contraction witness failed on a deep tree");
    const auto score=search.evaluate(gene).log_likelihood;
    expect(std::isfinite(score)&&std::abs(score-reference.evaluate(gene).log_likelihood)<1e-9,
           "Zero-transfer optimization and independent dense verification disagree");
    for(bool optimized:{false,true}) {
        bool rejected=false;
        try {aioi::UndatedDtl critical(species,quality,mapping,{1.,0.,0.},"uniform",true,optimized);}
        catch(const aioi::Error& error) {rejected=error.code()==aioi::ExitCode::input;}
        expect(rejected,"Critical zero-transfer rate accepted");
    }
}
}
int main() {try {
    // Relabelled topology of HBG512335_sim, the two Fig.5 final-verifier failures.
    // Branch lengths are irrelevant for constant undated propensities.
    const auto species=aioi::parse_newick("((((((S0,S1),S2),S3),((((S4,S5),(S6,S7)),S8),S9)),((S10,S11),S12)),(((S13,(((S14,S15),((S16,S17),((S18,S19),((S20,(S21,(S22,S23))),(S24,S25))))),((S26,S27),(S28,(S29,S30))))),(S31,S32)),((S33,S34),S35)));",true);
    const auto gene=aioi::parse_newick("(((g0,g1),(g2,g3)),((g4,g5),(g6,g7)));",false);
    const auto n=species.nodes.size();aioi::QualityResult quality;std::map<std::string,std::string> mapping;
    for(const auto& name:species.leaf_labels()) quality.species[name].detection=1;
    for(unsigned i=0;i<8;++i) mapping["g"+std::to_string(i)]="S"+std::to_string(i*4);
    double largest_witness=0,largest_score_difference=0;
    unsigned strict_unit_rhs_rejections=0;
    for(auto rates:{aioi::DtlParameters{0,.23027626472498691,0},
                    aioi::DtlParameters{4.3438615818252658e-9,.2994137494212098,.087581334804353733}}) {
        std::vector<double> mean(n*n,0),matrix(n*n,0),diagonal(n),left(n),right(n),coefficient(n);
        for(std::size_t i=0;i<n;++i) {
            std::vector<std::size_t> recipients;
            for(std::size_t j=0;j<n;++j) if(i!=j&&!ancestor(species,i,j)&&!ancestor(species,j,i)) recipients.push_back(j);
            const auto transfer=recipients.empty()?0:rates.transfer;
            const auto denominator=1+rates.duplication+transfer+rates.loss;
            mean[i*n+i]=(2*rates.duplication+transfer)/denominator;
            diagonal[i]=1-mean[i*n+i];
            if(!recipients.empty()) coefficient[i]=transfer/denominator/static_cast<double>(recipients.size());
            for(auto j:recipients) mean[i*n+j]+=coefficient[i];
            if(!species.nodes[i].leaf()) left[i]=right[i]=1/denominator;
            for(auto j:species.nodes[i].children) mean[i*n+j]+=1/denominator;
        }
        for(std::size_t i=0;i<n;++i) for(std::size_t j=0;j<n;++j) matrix[i*n+j]=(i==j?1.:0)-mean[i*n+j];
        const aioi::detail::DenseLu factor(matrix,true);
        try {factor.solve(std::vector<double>(n,1));}
        catch(const aioi::Error& error) {if(error.code()!=aioi::ExitCode::numerical) throw;++strict_unit_rhs_rejections;}
        const auto h=factor.positive_witness(1e-12);
        const aioi::detail::TreeTransferSolve tree_factor(species,diagonal,left,right,coefficient,true);
        const auto tree_h=tree_factor.positive_witness(1e-12);
        for(std::size_t i=0;i<n;++i) {
            expect(h[i]>0&&std::isfinite(h[i]),"Certificate has a nonpositive/nonfinite component");
            long double mh=0;
            for(std::size_t j=0;j<n;++j) mh+=static_cast<long double>(mean[i*n+j])*h[j];
            expect(mh/h[i]<1-1e-12L,"Independent positive-witness inequality fails");
            long double tree_mh=0;
            for(std::size_t j=0;j<n;++j) tree_mh+=static_cast<long double>(mean[i*n+j])*tree_h[j];
            expect(tree_mh/tree_h[i]<1-1e-12L,"Structured witness disagrees with the dense inequality");
            largest_witness=std::max(largest_witness,h[i]);
        }
        // Both independent dense policies must now construct and agree with
        // structured search at the formerly rejected fitted rates.
        aioi::UndatedDtl fast(species,quality,mapping,rates),
            scalar(species,quality,mapping,rates,"uniform",true,false,false,aioi::RecipientAggregation::positive_subtrees),
            batch(species,quality,mapping,rates,"uniform",true,false,false,aioi::RecipientAggregation::positive_subtrees,aioi::ReferenceSolve::batched);
        for(double eta:{0.,.3,1.}) {
            const auto a=fast.evaluate(gene,eta).log_likelihood,b=scalar.evaluate(gene,eta).log_likelihood,
                c=batch.evaluate(gene,eta).log_likelihood;
            expect(std::isfinite(a)&&std::isfinite(b)&&std::isfinite(c),"Regression likelihood is nonfinite");
            const double difference=std::max(std::abs(a-b),std::abs(a-c));
            expect(difference<1e-8,"Final dense score differs from structured search");
            largest_score_difference=std::max(largest_score_difference,difference);
        }
    }
    // Actual critical/supercritical processes and an insufficient numerical
    // margin remain rejected, regardless of an algebraic LU solution.
    for(const auto& matrix:std::vector<std::vector<double>>{{.6,-.6,-.6,.6},{.6,-.61,-.61,.6},{5e-13},{1,.1,.1,1},{std::numeric_limits<double>::quiet_NaN()}}) {
        bool rejected=false;
        try {aioi::detail::DenseLu(matrix).positive_witness(1e-12);}
        catch(const aioi::Error& error) {rejected=error.code()==aioi::ExitCode::numerical;}
        expect(rejected,"Invalid/uncertified mean-progeny system accepted");
    }
    for(bool optimized:{false,true}) {
        bool rejected=false;
        try {aioi::UndatedDtl invalid(species,quality,mapping,{0,1,0},"uniform",true,optimized);}
        catch(const aioi::Error& error) {rejected=error.code()==aioi::ExitCode::input;}
        expect(rejected,"Supercritical DTL rate accepted");
    }
    for(double margin:{0.,-1.,1.,std::numeric_limits<double>::quiet_NaN()}) {
        bool rejected=false;
        try {aioi::detail::DenseLu({.5}).positive_witness(margin);}
        catch(const aioi::Error&) {rejected=true;}
        expect(rejected,"Invalid certificate margin accepted");
    }
    check_dense_margin();
    check_tree_witness_margin();
    check_zero_transfer_deep_species_tree();
    std::cout<<"Subcritical certificate checks="<<checks<<"; largest witness="<<largest_witness
        <<"; strict unit-RHS rejections="<<strict_unit_rhs_rejections<<"; maximum score difference="<<largest_score_difference<<'\n';
}catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 1;}}
