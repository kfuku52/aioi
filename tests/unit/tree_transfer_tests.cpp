#include "aioi/detail/tree_transfer_solve.hpp"
#include "aioi/detail/dense_lu.hpp"
#include "aioi/reconciliation.hpp"
#include "aioi/search.hpp"
#include "aioi/error.hpp"
#include "aioi/timing.hpp"
#include "aioi/memory.hpp"
#include <algorithm>
#include <cfenv>
#include <cmath>
#include <cstring>
#include <future>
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

void forward_graft_equations() {
    for(bool ladder:{false,true}) {
        const auto tree=aioi::parse_newick("("+species(0,500,ladder)+","+species(500,1000,ladder)+");",true);
        const auto n=tree.nodes.size();
        // Explicit ancestry, independent of the elimination and residual sweeps.
        // All terms in A*x below are dyadic and their sums fit in binary64.
        std::vector<unsigned char> related(n*n);
        std::vector<double> d(n),l(n),r(n),c(n),expected(n),rhs(n);
        for(std::size_t i=0;i<n;++i) {
            related[i*n+i]=1;
            for(auto p=tree.nodes[i].parent;p;p=tree.nodes[*p].parent)
                related[i*n+*p]=related[*p*n+i]=1;
            d[i]=1.+(i%31)*0x1p-5;
            l[i]=(1+i%5)*0x1p-6;
            r[i]=(1+i%3)*0x1p-5;
            c[i]=(1+i%7)*0x1p-18;
            expected[i]=1.+(i*73%127)*0x1p-7;
        }
        const auto row=[&](std::size_t i,const std::vector<double>& x) {
            long double sum=0.;
            for(std::size_t j=0;j<n;++j) if(!related[i*n+j]) sum+=x[j];
            long double value=static_cast<long double>(d[i])*x[i]-c[i]*sum;
            const auto& children=tree.nodes[i].children;
            if(!children.empty()) {
                value-=static_cast<long double>(l[i])*x[children[0]];
                value-=static_cast<long double>(r[i])*x[children[1]];
            }
            return value;
        };
        for(std::size_t i=0;i<n;++i) rhs[i]=static_cast<double>(row(i,expected));
        const aioi::detail::TreeTransferSolve system(tree,d,l,r,c);
        auto result=rhs;
        system.solve_graft_inplace(result);
        compare(result,expected,1.e-12);
        const double threshold=1.e-12 * *std::max_element(rhs.begin(),rhs.end());
        for(std::size_t i=0;i<n;++i)
            expect(std::abs(row(i,result)-rhs[i])<=threshold,"Graft residual exceeds original threshold");

        // The scorer copies one warmed factor into independent worker lanes.
        std::vector<std::future<std::vector<double>>> lanes;
        for(unsigned k=0;k<8;++k) {
            lanes.push_back(std::async(std::launch::async,[copy=system,rhs,k]() mutable {
                for(double& x:rhs) x*=k+1;
                copy.solve_graft_inplace(rhs);
                return rhs;
            }));
        }
        for(unsigned k=0;k<lanes.size();++k) {
            auto scaled=expected;
            for(double& x:scaled) x*=k+1;
            compare(lanes[k].get(),scaled,1.e-12);
        }
    }
}

void check_inside_normalization() {
    // Full observation with neither transfer nor loss gives zero
    // extinction. Two operands supported on one branch then have a
    // single duplication term and no hidden propagation.
    for(unsigned tips:{2u,3u,4u,5u,16u,17u}) {
        const auto tree=aioi::parse_newick(species(0,tips)+";",true);
        aioi::QualityResult quality;
        for(const auto& label:tree.leaf_labels()) quality.species[label].detection=1.;
        aioi::UndatedDtl model(tree,quality,{{"x","S0"},{"y","S1"}},{.125,0.,0.});
        auto x=model.leaf("x"),y=model.leaf("y");
        for(std::size_t i=0;i<tree.nodes.size();++i) {
            std::fill(y.values.begin(),y.values.end(),0.);
            y.values[i]=1.;
            x.values=y.values;
            x.values[i]=-1.;
            bool rejected=false;
            try {model.join(x,y);}
            catch(const aioi::Error& error) {rejected=error.code()==aioi::ExitCode::numerical;}
            expect(rejected,"Negative inside entry escaped validation");
            x.values[i]=-1.e-12;
            const auto zero=model.join(x,y);
            expect(zero.log_scale==-std::numeric_limits<double>::infinity() &&
                   std::all_of(zero.values.begin(),zero.values.end(),[](double v){return v==0. && !std::signbit(v);}),
                   "Negative roundoff did not normalize to positive zero");
            x.values[i]=0x1p-900;
            const auto scaled=model.join(x,y);
            expect(std::isfinite(scaled.log_scale) && scaled.values==y.values,
                   "Inside normalization missed a tiny maximum");
        }
    }
}

void forward_graft_replay() {
    const auto tree=aioi::parse_newick(species(0,1000)+";",true);
    const auto n=tree.nodes.size(),root=tree.root,child=tree.nodes[root].children.front();
    std::vector<double> d(n,1.),l(n),zero(n),b(n);
    d[root]=49.;
    b[child]=1.;
    // Multiplication by the rounded reciprocal misses by one ulp here.
    // Amplification makes the proposal fail, while division gives 2^20 exactly.
    l[root]=49.*0x1p20;
    const aioi::detail::TreeTransferSolve amplified(tree,d,l,zero,zero);
    auto result=b;
    amplified.solve_graft_inplace(result);
    expect(result[root]==0x1p20 && result==amplified.solve(b,1.e-12),"Uncertified forward graft escaped replay");

    l[root]=0x1p20;
    const aioi::detail::TreeTransferSolve failing(tree,d,l,zero,zero);
    const auto reject=[&](std::vector<double> rhs) {
        const auto original=rhs;
        bool rejected=false;
        try {failing.solve_graft_inplace(rhs);}
        catch(const aioi::Error& e) {rejected=e.code()==aioi::ExitCode::numerical;}
        expect(rejected && rhs.size()==original.size() &&
               !std::memcmp(rhs.data(),original.data(),rhs.size()*sizeof(double)),
               "Failed forward graft did not preserve the original RHS");
    };
    reject(b); // Even the rounded extended solution violates the threshold.
    reject(std::vector<double>(n-1,1.));
    reject(std::vector<double>(n+1,1.));
    b[child]=std::numeric_limits<double>::max();
    reject(b);
    b[child]=0.;
    b[root]=49.;
    failing.solve_graft_inplace(b);
    expect(b[root]==1.,"Forward graft retry used stale workspace");

    if constexpr(std::numeric_limits<long double>::max_exponent>std::numeric_limits<double>::max_exponent) {
        // Only the extended replay can hold these finite subtree totals.
        const std::vector<double> ones(n,1.),huge(n,std::numeric_limits<double>::max()/2.);
        const aioi::detail::TreeTransferSolve identity(tree,ones,zero,zero,zero);
        result=huge;
        identity.solve_graft_inplace(result);
        expect(result==huge,"Overflowing graft totals escaped the extended solver");

        // A gain outside binary64 must disable compact work, even on a retry.
        auto c=zero;
        d[child]=.125;
        c[child]=std::numeric_limits<double>::max();
        const aioi::detail::TreeTransferSolve wide(tree,d,zero,zero,c);
        for(int k=0;k<2;++k) {
            result=zero;
            result[root]=49.;
            wide.solve_graft_inplace(result);
            expect(result==b,"Unrepresentable graft gain contaminated the solution");
        }
    }
}

void x86_forward_dispatch() {
    // A distinguishable, certifiable result exercises dispatch without counters.
    const double proposed=49.*(1./49.);
    expect(proposed!=1.,"Invalid graft dispatch probe");
    for(unsigned tips:{511u,512u,1000u,2048u,2049u}) {
        const auto tree=aioi::parse_newick("(S0,"+species(1,tips)+");",true);
        const auto n=tree.nodes.size();
        const std::vector<double> d(n,49.),zero(n);
        auto c=zero;
        const auto& children=tree.nodes[tree.root].children;
        c[children[1]]=.125; // Only the single tip is incomparable to this entire clade.
        const aioi::detail::TreeTransferSolve system(tree,d,zero,zero,c);
        const auto solve=[&](double peak,double tail) {
            auto b=zero;
            b[tree.root]=b[children[0]]=peak;
            b.back()=tail;
            system.solve_graft_inplace(b);
            return b[tree.root];
        };
        expect(solve(49.,0.)==(n>=1023 && n<=4095?proposed:1.),"Wrong x86 forward graft size dispatch");
        if(tips!=1000) continue;
        const auto retained=system.working_memory_bytes();
        auto adjoint=zero;
        adjoint[tree.root]=49.;
        (void)system.solve_graft_transposed(adjoint);
        expect(system.working_memory_bytes()==retained,"Forward and adjoint scratch were not shared");
        expect(solve(49.,-1.)==1. && solve(49.,-0.)==1.,"Signed graft input used the positive proposal");
        expect(solve(49.*0x1p-338,0.)==0x1p-338 && solve(49.*0x1p-337,0.)==proposed*0x1p-337,
               "Wrong x86 forward graft norm cutoff");
        {
            aioi::MemoryPlan plan;
            plan.limit=std::numeric_limits<std::size_t>::max();
            aioi::MemoryBudget budget(plan);
            expect(solve(49.,0.)==1.,"Memory-planned forward graft used optional scratch");
        }
        const int prior=std::fegetround();
        expect(prior==FE_TONEAREST && !std::fesetround(FE_DOWNWARD),"Could not select directed rounding");
        const double directed=solve(49.,0.);
        expect(!std::fesetround(prior) && directed==1.,"Directed rounding used the forward proposal");
        expect(solve(49.,0.)==proposed,"Forward graft did not resume after fallback");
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
                const auto original=b;
                bool rejected=false;
                try {
                    if(transpose) (void)system.solve_graft_transposed(b);
                    else system.solve_graft_inplace(b);
                } catch(const aioi::Error& e) {
                    rejected=e.code()==aioi::ExitCode::numerical;
                }
                expect(rejected && !std::memcmp(b.data(),original.data(),n*sizeof(double)),
                       "Nonfinite graft RHS escaped validation or changed on failure");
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
    if(before) x86_forward_dispatch();
}
}
int main() {try {
    check_inside_normalization();
    transposed_row_thresholds();
    transposed_known_solution();
    forward_graft_equations();
    forward_graft_replay();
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
