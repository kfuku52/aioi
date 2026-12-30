#include "aioi/detail/tree_transfer_solve.hpp"
#include "aioi/detail/dense_lu.hpp"
#include "aioi/reconciliation.hpp"
#include "aioi/search.hpp"
#include "aioi/error.hpp"
#include "aioi/timing.hpp"
#include "aioi/memory.hpp"
#include <algorithm>
#include <cmath>
#include <iostream>
#include <limits>
#include <random>
#include <stdexcept>

namespace {
std::size_t checks=0;double maximum_scaled_error=0,maximum_score_error=0;
void expect(bool ok,const char* text) {++checks;if(!ok) throw std::runtime_error(text);}
std::string species(unsigned a,unsigned b,bool ladder=false,const char* prefix="S") {
    if(b-a==1) return std::string(prefix)+std::to_string(a);
    const auto m=ladder?b-1:(a+b)/2;
    return "("+species(a,m,ladder,prefix)+","+species(m,b,ladder,prefix)+")";
}
bool ancestor(const aioi::Tree& tree,aioi::NodeId a,aioi::NodeId b) {
    while(tree.nodes[b].parent) {b=*tree.nodes[b].parent;if(a==b) return true;}
    return false;
}
void compare(const std::vector<double>& a,const std::vector<double>& b,double tolerance=1e-10) {
    expect(a.size()==b.size(),"Solver shape differs");double scale=1e-300;
    for(auto x:b) scale=std::max(scale,std::abs(x));
    for(std::size_t i=0;i<a.size();++i) {
        const auto error=std::abs(a[i]-b[i])/scale;maximum_scaled_error=std::max(maximum_scaled_error,error);
        expect(error<tolerance,"Structured solve differs from explicit dense oracle");
    }
}
void certified_positive_rounding() {
    aioi::TimingSession timing(true);
    for(unsigned tips:{16u,24u,512u}) for(bool ladder:{false,true}) {
        const auto tree=aioi::parse_newick(species(0,tips,ladder)+";",true);
        const auto n=tree.nodes.size();
        std::vector<std::size_t> sizes(n,1),depths(n);
        const auto order=aioi::postorder(tree);
        for(auto id:order) for(auto child:tree.nodes[id].children) sizes[id]+=sizes[child];
        for(auto it=order.rbegin();it!=order.rend();++it)
            if(const auto parent=tree.nodes[*it].parent) depths[*it]=1+depths[*parent];
        for(double row_mass:{.25,.875,.999}) {
            std::vector<double> diag(n,1.),left(n),right(n),remote(n),rhs(n,1.);
            for(std::size_t id=0;id<n;++id) {
                const auto incomparable=n-sizes[id]-depths[id];
                if(incomparable) remote[id]=(tree.nodes[id].leaf()?row_mass:.25*row_mass)/incomparable;
                if(!tree.nodes[id].leaf()) left[id]=right[id]=.5*(row_mass-remote[id]*incomparable);
                rhs[id]=static_cast<double>(1.L-left[id]-right[id]-static_cast<long double>(remote[id])*incomparable);
            }
            aioi::detail::TreeTransferSolve system(tree,diag,left,right,remote);
            const auto fitted=system.solve(rhs,1e-7);
            compare(fitted,std::vector<double>(n,1.),1e-9);
            // A row can contain a positive signed RHS below the certified
            // exponent interval. Its solution still follows the ordinary solve.
            auto probe=rhs;
            probe[order.front()]=0x1p-520;
            const auto small=system.solve(probe,1e-7);
            expect(std::all_of(small.begin(),small.end(),[](double x){return x>=0. && std::isfinite(x);}),
                   "Small positive RHS was not solved");
        }
        std::vector<double> diag(n,1.),left(n),zero(n),rhs(n,1.);
        left[tree.root]=0x1p-53;
        aioi::detail::TreeTransferSolve halfway(tree,diag,left,zero,zero);
        const auto result=halfway.solve(rhs);
        expect(result[tree.root]==1.,"Halfway value failed round-to-nearest even");
    }
    const auto count=timing.counters();
    const auto attempted=count[static_cast<std::size_t>(aioi::TimingCounter::arm_dd_attempts)];
    const auto certified=count[static_cast<std::size_t>(aioi::TimingCounter::arm_dd_certified)];
    if(attempted) expect(certified>0 && certified<attempted,
        "Arm rounding test must exercise both certification and replay");
}

void transposed_row_thresholds() {
    // Nonrepresentable 1/49 must trip a strict residual check in each
    // position, even when its sibling and all other rows are exact.
    const auto tree=aioi::parse_newick("((A,B),(C,D));",true);
    const auto n=tree.nodes.size();
    const std::vector<double> zero(n);
    for(auto id:aioi::postorder(tree)) {
        std::vector<double> diagonal(n,1.),rhs(n);
        diagonal[id]=49.;
        rhs[id]=1.;
        const aioi::detail::TreeTransferSolve system(tree,diagonal,zero,zero,zero);
        const auto answer=system.solve_transposed(rhs);
        expect(answer[id]==1./49.,"Unexpected diagonal solution");
        bool rejected=false;
        try {(void)system.solve_transposed(rhs,1e-19);}
        catch(const aioi::Error& e) {rejected=e.code()==aioi::ExitCode::numerical;}
        expect(rejected,"Missed a transposed residual violation");
        expect(system.solve_transposed(rhs)==answer,"Early return corrupted the next solve");
    }
}

void transposed_known_solution() {
    aioi::TimingSession timing(true);
    const auto tree=aioi::parse_newick(species(0,512,false)+";",true);
    const auto n=tree.nodes.size();
    std::vector<std::size_t> starts(n),ends(n);
    std::size_t next=0;
    auto index=[&](auto&& self,aioi::NodeId id)->void {
        starts[id]=next++;
        for(auto child:tree.nodes[id].children) self(self,child);
        ends[id]=next;
    };
    index(index,tree.root);
    const auto ancestor=[&](auto a,auto b) {return starts[a]<=starts[b] && starts[b]<ends[a];};
    std::vector<double> diagonal(n,1.),left(n,0.125),right(n,0.0625),recipient(n,0x1p-13);
    const aioi::detail::TreeTransferSolve system(tree,diagonal,left,right,recipient);
    for(bool signed_values:{false,true}) {
        std::vector<double> expected(n,1.);
        if(signed_values)
            for(std::size_t i=0;i<n;i+=2) expected[i]=-0.5;
        auto rhs=expected;
        for(std::size_t i=0;i<n;++i) {
            if(auto parent=tree.nodes[i].parent)
                rhs[i]-=(tree.nodes[*parent].children.front()==i?left[*parent]:right[*parent])*expected[*parent];
            for(std::size_t j=0;j<n;++j)
                if(!ancestor(i,j) && !ancestor(j,i)) rhs[i]-=recipient[j]*expected[j];
        }
        compare(system.solve_transposed(rhs),expected,1e-12);
        compare(system.solve_transposed(rhs,1e-18),expected,1e-12);
    }
    const auto counts=timing.counters();
    const auto attempted=counts[static_cast<std::size_t>(aioi::TimingCounter::arm_transpose_checks)];
    const auto accepted=counts[static_cast<std::size_t>(aioi::TimingCounter::arm_transpose_certified)];
    if(attempted) expect(attempted==4 && accepted==2,"Transposed residual test must exercise both numerical checks");
    // Exercise both vector pairs and the scalar tail of the graft
    // maximum. Invalid proposals must reach the checked solve.
    for(auto index : {std::size_t{0},std::size_t{3},n-1}) {
        for(double value : {std::numeric_limits<double>::quiet_NaN(),
                            std::numeric_limits<double>::infinity()}) {
            for(bool transpose : {false,true}) {
                auto b=std::vector<double>(n,1.);
                b[index]=value;
                bool rejected=false;
                try {
                    if(transpose) (void)system.solve_graft_transposed(b);
                    else system.solve_graft_inplace(b);
                } catch(const aioi::Error& e) {
                    rejected=e.code()==aioi::ExitCode::numerical;
                }
                expect(rejected,"Nonfinite graft RHS escaped numerical validation");
            }
        }
    }
    for(double scale : {1., -0.125, 1.e-125, 0., 5., 1.e-76}) {
        std::vector<double> b(n);
        for(std::size_t i=0;i<n;++i) b[i]=scale*static_cast<double>((i*139)%101)/101.;
        auto tmp=b;
        system.solve_graft_inplace(tmp);
        compare(tmp,system.solve(b,1.e-12),1.e-12);
        const auto ref=system.solve_transposed(b);
        const auto proposal=system.solve_graft_transposed(b);
        compare(proposal,ref,1.e-12);
        const auto copy=system;
        compare(copy.solve_graft_transposed(b),ref,1.e-12);
        compare(system.solve_transposed(b),ref,1.e-12);
    }
    const auto attempts=[&] {
        return timing.counters()[static_cast<std::size_t>(aioi::TimingCounter::spr_x86_adjoint_checks)];
    };
    const auto accepted_proposals=[&] {
        return timing.counters()[static_cast<std::size_t>(aioi::TimingCounter::spr_x86_adjoint_certified)];
    };
    const auto before=attempts();
    if(before) expect(before==6 && accepted_proposals()==6,"Unexpected graft adjoint eligibility");
    {
        aioi::MemoryPlan plan;
        plan.limit=std::numeric_limits<std::size_t>::max();
        aioi::MemoryBudget budget(plan);
        std::vector<double> b(n,1.);
        expect(system.solve_graft_transposed(b)==system.solve_transposed(b),
               "Explicit memory plan changed the checked adjoint");
        expect(attempts()==before,"Explicit memory plan used the optional adjoint");
    }
    // The rounded reciprocal of 49 makes this exact power of two
    // miss by one ulp. Its residual requires a fresh extended solve.
    std::vector<double> d(n,1.),l(n),zero(n),b(n);
    const auto child=tree.nodes[tree.root].children.front();
    d[child]=49.;
    b[tree.root]=1.;
    l[tree.root]=49.*0x1p20;
    const aioi::detail::TreeTransferSolve amplified(tree,d,l,zero,zero);
    const auto result=amplified.solve_graft_transposed(b);
    expect(result[child]==0x1p20 && result==amplified.solve_transposed(b),
           "Uncertified graft adjoint escaped residual replay");
    if(before) expect(attempts()==before+1 && accepted_proposals()==before,
                      "The amplified adjoint did not exercise residual replay");
}
}
int main() {try {
    transposed_row_thresholds();
    transposed_known_solution();
    certified_positive_rounding();
    std::mt19937_64 rng(2026122201);std::uniform_real_distribution<double> uniform(0,1);
    for(unsigned leaves:{1U,2U,4U,8U,16U,32U,64U}) for(bool ladder:{false,true}) for(unsigned trial=0;trial<3;++trial) {
        const auto tree=aioi::parse_newick(species(0,leaves,ladder)+";",true);const auto n=tree.nodes.size();
        std::vector<double> a(n),l(n),r(n),c(n),matrix(n*n,0);
        for(std::size_t i=0;i<n;++i) {
            a[i]=1+uniform(rng);c[i]=.2*uniform(rng)/static_cast<double>(n);matrix[i*n+i]=a[i];
            if(!tree.nodes[i].leaf()) {
                l[i]=.2*uniform(rng);r[i]=.2*uniform(rng);
                matrix[i*n+tree.nodes[i].children[0]]-=l[i];matrix[i*n+tree.nodes[i].children[1]]-=r[i];
            }
            for(std::size_t j=0;j<n;++j) if(i!=j&&!ancestor(tree,i,j)&&!ancestor(tree,j,i)) matrix[i*n+j]-=c[i];
        }
        aioi::detail::TreeTransferSolve fast(tree,a,l,r,c);aioi::detail::DenseLu dense(matrix);
        for(unsigned rhs=0;rhs<8;++rhs) {
            std::vector<double> source(n);
            for(auto& x:source) x=rhs==0?0:rhs==1?1:uniform(rng)*(rhs==2?1e-200:rhs==3?1e100:1)*(rhs>=4&&uniform(rng)<.5?-1:1);
            compare(fast.solve(source),dense.solve(source));
        }
        expect(fast.working_memory_bytes()<n*1024+4096,"Tree-transfer working memory is not linear");
    }
    {
        const auto tree=aioi::parse_newick("(A,B);",true);
        for(auto diagonal:std::vector<std::vector<double>>{{0,1,1},{1,1,1}}) {
            bool caught=false;
            try {aioi::detail::TreeTransferSolve singular(tree,diagonal,{0,0,0},{0,0,0},{0,1,1});}
            catch(const aioi::Error& error) {caught=error.code()==aioi::ExitCode::numerical;}
            expect(caught,"Nonpositive elimination pivot accepted");
        }
    }
    for(unsigned ns:{8U,15U,16U,24U,32U,64U}) for(bool ladder:{false,true}) {
        const auto tree=aioi::parse_newick(species(0,ns,ladder)+";",true);
        const auto gene=aioi::parse_newick(species(0,8,false,"g")+";",false);
        aioi::QualityResult quality;std::map<std::string,std::string> mapping;
        for(unsigned i=0;i<ns;++i) quality.species["S"+std::to_string(i)].detection=.2+.1*(i%8);
        for(unsigned i=0;i<8;++i) mapping["g"+std::to_string(i)]="S"+std::to_string((i*7)%ns);
        for(auto rates:std::vector<aioi::DtlParameters>{{.02,.01,.3},{.1,.05,.2},{.02,0,.3}}) {
            aioi::UndatedDtl fast(tree,quality,mapping,rates),
                old(tree,quality,mapping,rates,"uniform",true,true,true,aioi::RecipientAggregation::explicit_sum,
                    aioi::ReferenceSolve::scalar,aioi::OptimizedRecipients::positive_exceptions,aioi::OptimizedSolve::legacy),
                dense(tree,quality,mapping,rates,"uniform",true,false);
            compare(fast.extinction(),old.extinction());compare(fast.biological_extinction(),old.biological_extinction());
            expect(std::abs(fast.finite_process_bound()-old.finite_process_bound())<1e-10,"Finite-process certification differs");
            for(double eta:{0.,.2,.5,1.}) {
                const auto x=fast.evaluate(gene,eta),y=old.evaluate(gene,eta),z=dense.evaluate(gene,eta);
                expect(std::abs(x.log_likelihood-y.log_likelihood)<1e-9&&std::abs(x.log_likelihood-z.log_likelihood)<1e-9,"DTLX structured/dense score differs");
            }
            expect((fast.linear_solver_statistics().structured>0)==(ns>=16&&rates.transfer>0),
                   "Unexpected structured solve dispatch");
            auto changed=fast.with_parameters({.03,.02,.2});
            aioi::UndatedDtl fresh(tree,quality,mapping,{.03,.02,.2},"uniform",true,false);
            expect(std::abs(changed->evaluate(gene,.3).log_likelihood-fresh.evaluate(gene,.3).log_likelihood)<1e-9,"Rate generation reused stale factor");
        }
    }
    {
        const auto gene=aioi::parse_newick(species(0,8,false,"g")+";",false);
        for(bool ladder:{false,true}) {
            const auto tree=aioi::parse_newick(species(0,32,ladder)+";",true);
            aioi::QualityResult quality;std::map<std::string,std::string> mapping;
            for(unsigned i=0;i<32;++i) quality.species["S"+std::to_string(i)].detection=.7;
            for(unsigned i=0;i<8;++i) mapping["g"+std::to_string(i)]="S"+std::to_string(i*3);
            for(double d:{.02,.3,1.,5.}) for(double t:{.01,.1,1.,5.}) for(double loss:{.2,1.}) {
                bool accepted[2]{};double likelihood[2]{};
                for(unsigned policy=0;policy<2;++policy) {
                    try {
                        aioi::UndatedDtl model(tree,quality,mapping,{d,t,loss},"uniform",true,true,true,
                            aioi::RecipientAggregation::explicit_sum,aioi::ReferenceSolve::scalar,
                            aioi::OptimizedRecipients::positive_exceptions,policy?aioi::OptimizedSolve::tree_elimination:aioi::OptimizedSolve::legacy);
                        accepted[policy]=true;likelihood[policy]=model.evaluate(gene,.3).log_likelihood;
                    } catch(const aioi::Error& error) {if(error.code()!=aioi::ExitCode::input) throw;}
                }
                expect(accepted[0]==accepted[1],"Structured subcritical classification differs from dense oracle");
                if(accepted[0]) expect(std::abs(likelihood[0]-likelihood[1])<1e-9,"Structured rate-grid score differs");
            }
        }
    }
    {
        const auto tree=aioi::parse_newick(species(0,64)+";",true);
        const auto gene=aioi::parse_newick(species(0,64,false,"g")+";",false);
        aioi::QualityResult quality;std::map<std::string,std::string> mapping;
        for(unsigned i=0;i<64;++i) {quality.species["S"+std::to_string(i)].detection=.7;mapping["g"+std::to_string(i)]="S"+std::to_string((i*7)%64);}
        aioi::UndatedDtl fast(tree,quality,mapping,{.02,.01,.3}),
            eager(tree,quality,mapping,{.02,.01,.3},"uniform",true,true,true,aioi::RecipientAggregation::explicit_sum,
                aioi::ReferenceSolve::scalar,aioi::OptimizedRecipients::positive_exceptions,aioi::OptimizedSolve::legacy),
            dense(tree,quality,mapping,{.02,.01,.3},"uniform",true,false);
        auto check_score=[&](const aioi::Tree& candidate,double eta) {
            const auto a=fast.evaluate(candidate,eta).log_likelihood,b=eager.evaluate(candidate,eta).log_likelihood,
                c=dense.evaluate(candidate,eta).log_likelihood;
            maximum_score_error=std::max({maximum_score_error,std::abs(a-b),std::abs(a-c)});
            expect(std::abs(a-b)<1e-9&&std::abs(a-c)<1e-9,"Lazy X1 dependencies differ from eager/dense oracle");
        };
        for(double eta:{0.,.3,1.}) {
            {
                aioi::RootInsideReuse fast_scope(&fast,gene),eager_scope(&eager,gene);
                aioi::RootCandidates roots(gene);while(roots.next()) check_score(roots.tree(),eta);
            }
            aioi::NniCandidates nni(gene);while(nni.next()) check_score(nni.tree(),eta);
            aioi::SprCandidates spr(gene,5);unsigned count=0;while(count++<30&&spr.next()) check_score(spr.tree(),eta);
            check_score(gene,eta);
        }
    }
    std::cout<<"Tree transfer checks="<<checks<<"; maximum scaled matrix error="<<maximum_scaled_error
        <<"; maximum score error="<<maximum_score_error<<"\n";
}catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 1;}}
