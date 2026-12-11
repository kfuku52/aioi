#include "aioi/detail/dense_lu.hpp"
#include "aioi/detail/verification_workers.hpp"
#include "aioi/error.hpp"
#include "aioi/memory.hpp"
#include "aioi/reconciliation.hpp"
#include "aioi/search.hpp"
#include "aioi/timing.hpp"
#include <algorithm>
#include <cmath>
#include <bit>
#include <cstdint>
#include <iostream>
#include <limits>
#include <random>
#include <stdexcept>

static_assert(aioi::detail::positive_dtlx_verification_workers(8,8192,1999,true)==4);
static_assert(aioi::detail::positive_dtlx_verification_workers(4,8192,1999,true)==2);
static_assert(aioi::detail::positive_dtlx_verification_workers(1,8192,1999,true)==1);
static_assert(aioi::detail::positive_dtlx_verification_workers(7,8192,1999,true)==2);
static_assert(aioi::detail::positive_dtlx_verification_workers(16,8192,1999,true)==4);
static_assert(aioi::detail::positive_dtlx_verification_workers(8,8191,1999,true)==2);
static_assert(aioi::detail::positive_dtlx_verification_workers(8,8192,1998,true)==2);
static_assert(aioi::detail::positive_dtlx_verification_workers(8,8192,1999,false)==2);

namespace {
std::size_t checks=0;double max_score_difference=0;
void expect(bool value,const char* message) {++checks;if(!value) throw std::runtime_error(message);}
void close(double a,double b,double tolerance) {expect(a==b||(std::isfinite(a)&&std::isfinite(b)&&std::abs(a-b)<=tolerance),"Batched dense oracle differs from scalar");}
// Frozen pre-optimization scalar loops: independent factorization/storage and
// the original coefficient order, including sequential pivot exchanges.
std::vector<double> legacy_solve(std::vector<double> a,std::vector<double> b) {
    const auto n=b.size();std::vector<std::size_t> pivots(n);
    for(std::size_t k=0;k<n;++k) {
        std::size_t pivot=k;for(std::size_t i=k+1;i<n;++i) if(std::abs(a[i*n+k])>std::abs(a[pivot*n+k])) pivot=i;
        pivots[k]=pivot;if(pivot!=k) for(std::size_t j=0;j<n;++j) std::swap(a[k*n+j],a[pivot*n+j]);
        for(std::size_t i=k+1;i<n;++i) {a[i*n+k]/=a[k*n+k];for(std::size_t j=k+1;j<n;++j) a[i*n+j]-=a[i*n+k]*a[k*n+j];}
    }
    for(std::size_t k=0;k<n;++k) if(pivots[k]!=k) std::swap(b[k],b[pivots[k]]);
    for(std::size_t i=0;i<n;++i) for(std::size_t j=0;j<i;++j) b[i]-=a[i*n+j]*b[j];
    for(std::size_t i=n;i-->0;) {for(std::size_t j=i+1;j<n;++j) b[i]-=a[i*n+j]*b[j];b[i]/=a[i*n+i];}
    return b;
}
std::string balanced(const char* prefix,unsigned a,unsigned b) {
    if(b-a==1) return std::string(prefix)+std::to_string(a);const auto m=(a+b)/2;
    return "("+balanced(prefix,a,m)+","+balanced(prefix,m,b)+")";
}
std::string ladder(unsigned n) {std::string value="g0";for(unsigned i=1;i<n;++i) value="("+value+",g"+std::to_string(i)+")";return value;}
void check_dense_pivot_panels() {
    constexpr std::size_t n=541;
    std::mt19937 rng(589);
    std::vector<double> matrix(n*n),rhs(n);
    for(std::size_t i=0;i<n;++i) {
        rhs[i]=static_cast<double>(rng()%101)/101.;
        for(std::size_t j=0;j<n;++j)
            matrix[i*n+j]=i==j ? 1. : static_cast<double>(rng()%11)/8192.;
    }
    // Pivot both across panel boundaries and within the final short panel.
    for(const auto [a,b]:{std::pair{0u,508u},std::pair{31u,32u},std::pair{33u,510u},std::pair{520u,540u}})
        std::swap_ranges(matrix.begin()+a*n,matrix.begin()+(a+1)*n,matrix.begin()+b*n);
    expect(aioi::detail::DenseLu(matrix).solve(rhs)==legacy_solve(matrix,rhs),
           "Panel factorization changed the ordered dense solution");
}
void check_sparse_factor_substitution() {
    using Lu = aioi::detail::DenseLu;
    constexpr std::size_t n=511;
    std::vector<double> matrix(n*n,0.);
    for(std::size_t i=0;i<n;++i) {
        matrix[i*n+i]=1.+std::ldexp(static_cast<double>(i%7),-6);
        if(i>0) matrix[i*n+i-1]=-.125;
        if(i+1<n) matrix[i*n+i+1]=-.0625;
    }
    // Force a pivot while keeping the final factors sparse.
    std::swap_ranges(matrix.begin(),matrix.begin()+n,matrix.begin()+n);
    const Lu indexed(matrix,true);
    Lu::Columns rhs(17,std::vector<double>(n));
    for(std::size_t k=0;k<rhs.size();++k)
        for(std::size_t i=0;i<n;++i)
            rhs[k][i]=std::ldexp(static_cast<double>((i+2*k)%19)-9.,-9);
    const auto batch=indexed.solve_many(rhs);
    {
        // An explicit memory plan uses the dense factors without the index.
        aioi::MemoryPlan plan;
        plan.limit=1024ULL*1024*1024;
        const aioi::MemoryBudget budget(plan);
        const Lu unindexed(matrix,true);
        const auto expected=unindexed.solve_many(rhs);
        for(std::size_t k=0;k<batch.size();++k)
            for(std::size_t i=0;i<n;++i) close(batch[k][i],expected[k][i],2e-16);
    }
    rhs.pop_back();
    Lu::Columns products;
    const auto captured=indexed.solve_leaf_columns(rhs,products);
    for(std::size_t k=0;k<captured.size();++k) {
        expect(captured[k]==batch[k],"Sparse LU leaf capture changed an ordered RHS");
        Lu::check_leaf_residual(rhs[k],products[k]);
    }
}
void check_large_signed_rhs() {
    using Lu=aioi::detail::DenseLu;
    constexpr std::size_t size=1027;
    std::vector<double> matrix(size*size);
    for(std::size_t i=0;i<size;++i) {
        for(std::size_t j=0;j<size;++j)
            matrix[i*size+j]=std::ldexp(static_cast<double>(static_cast<int>((13*i+7*j)%31)-15),-18);
        matrix[i*size+i]+=1.;
    }
    std::swap_ranges(matrix.begin(),matrix.begin()+size,matrix.end()-size);
    const Lu lu(matrix,true);
    Lu::Columns rhs(18,std::vector<double>(size)),products;
    for(std::size_t col=0;col<rhs.size();++col)
        for(std::size_t i=0;i<size;++i)
            rhs[col][i]=std::ldexp(static_cast<double>(static_cast<int>((i+3*col)%19)-9),
                                   col%3==0?-450:static_cast<int>(col)-9);
    const auto captured=lu.solve_leaf_columns(rhs,products);
    for(std::size_t col=0;col<rhs.size();++col) lu.check_leaf_residual(rhs[col],products[col]);
    for(unsigned workers:{1u,4u}) {
        const aioi::detail::VerificationWorkers scope(workers);
        expect(lu.solve_many(rhs)==captured,"Signed dense RHS changed with worker count");
    }
}
void check_repeated_coefficient_residuals() {
    using Lu = aioi::detail::DenseLu;
    constexpr std::size_t n = 257;
    std::vector<double> matrix(n * n, -0x1p-13);
    for (std::size_t i = 0; i < n; ++i) {
        matrix[i * n + i] = 1.;
        matrix[i * n + (i + 5) % n] = -.03;
        if (i % 16 == 0)
            for (std::size_t j = 1; j < n / 3; ++j)
                matrix[i * n + (i + j) % n] = .00001 * static_cast<double>(j);
    }
    Lu lu(matrix, true);
    Lu::Columns rhs(10, std::vector<double>(n)), products;
    for (std::size_t col = 0; col < rhs.size(); ++col)
        for (std::size_t i = 0; i < n; ++i)
            rhs[col][i] = std::ldexp(static_cast<double>(static_cast<int>((i + col) % 19) - 9),
                                     col == 0 ? -480 : static_cast<int>(col) - 7);
    const auto exact = lu.solve_leaf_columns(rhs, products);
    for (std::size_t col = 0; col < rhs.size(); ++col)
        Lu::check_leaf_residual(rhs[col], products[col]);
    for (unsigned workers : {1u, 2u}) {
        const aioi::detail::VerificationWorkers scope(workers);
        expect(lu.solve_many(rhs) == exact, "Residual screening changed a solved column");
    }

    // A Wilkinson block grows during elimination. A nonsymmetric RHS loses enough
    // accuracy to fail the original residual check, even with many identity rows.
    std::fill(matrix.begin(), matrix.end(), 0.);
    constexpr std::size_t block = 60;
    for (std::size_t i = 0; i < n; ++i) {
        matrix[i * n + i] = 1.;
        if (i < block) {
            for (std::size_t j = 0; j < i; ++j)
                matrix[i * n + j] = -1.;
            matrix[i * n + block - 1] = 1.;
        }
    }
    Lu unstable(matrix, true);
    for (auto& column : rhs)
        for (std::size_t i = 0; i < n; ++i)
            column[i] = static_cast<double>((13 * i + 7) % 23) / 7.;
    for (bool capture : {true, false}) {
        bool rejected = false;
        try {
            if (capture)
                static_cast<void>(unstable.solve_leaf_columns(rhs, products));
            else
                static_cast<void>(unstable.solve_many(rhs));
        } catch (const aioi::Error& error) {
            rejected = std::string(error.what()).find("residual exceeds tolerance") != std::string::npos;
        }
        expect(rejected, "A batched solve accepted a failed ordered residual");
    }
}

void check_leaf_verification_columns() {
    // A binary-exact pivoting system lets us check the original A*x separately
    // from the stored factors, including the placement of each output column.
    const aioi::detail::DenseLu lu({0., 2., 4., 0.},true);
    using Columns=aioi::detail::DenseLu::Columns;
    for(unsigned workers:{1u,4u}) {
        aioi::detail::VerificationWorkers pool(workers);
        for(unsigned n:{2u,8u,10u,16u,24u,32u,34u}) {
            Columns rhs,products;
            for(unsigned col=0;col<n;++col) rhs.push_back({double(col+1),-double(2*col)});
            const auto solved=lu.solve_leaf_columns(rhs,products);
            expect(solved==lu.solve_many(rhs),"Leaf verification changed batched solve order");
            expect(products.size()==rhs.size(),"Missing original leaf products");
            for(unsigned col=0;col<n;++col) {
                expect(products[col]==std::vector<double>{2*solved[col][1],4*solved[col][0]},
                       "Leaf verification product differs from original matrix times solution");
                lu.check_leaf_residual(rhs[col],products[col]);
                bool rejected=false;
                try { lu.check_leaf_residual(rhs[(col+1)%n],products[col]); }
                catch(const aioi::Error&) { rejected=true; }
                expect(rejected,"Unrelated mapped leaf RHS passed verification");
            }
        }
        Columns retained{{17.,29.}};
        for(unsigned n:{0u,1u,9u,17u,25u}) {
            bool rejected=false;
            try { lu.solve_leaf_columns(Columns(n,{1.,2.}),retained); }
            catch(const aioi::Error&) { rejected=true; }
            expect(rejected && retained==Columns{{17.,29.}},"Invalid leaf batch published products");
        }
        bool rejected=false;
        try { lu.solve_leaf_columns({{1.,0.},{0.,std::nan("")}},retained); }
        catch(const aioi::Error&) { rejected=true; }
        expect(rejected && retained==Columns{{17.,29.}},"Nonfinite leaf solve published products");
        const Columns clean{{1.,0.},{0.,2.}};
        lu.solve_leaf_columns(clean,retained);
        expect(retained==clean,"Failed leaf solve contaminated a later successful verification");
    }
}
void check_dense_root_directions() {
    using namespace aioi;
    const auto species=parse_newick("((A,B),C);",true);
    QualityResult quality;
    for(const auto& label:species.leaf_labels()) quality.species[label].detection=.83;
    const std::map<std::string,std::string> mapping{{"a","A"},{"a2","A"},{"b","B"},{"c","C"}};
    for(const auto rates:{DtlParameters{.25,0,.1},DtlParameters{.25,.02,.1},DtlParameters{0,0,0}})
    for(const std::string origin:{"uniform","crown"}) for(const bool condition:{false,true}) {
        UndatedDtl dense(species,quality,mapping,rates,origin,condition,false,false,
                         RecipientAggregation::positive_subtrees,ReferenceSolve::batched);
        for(const auto text:{"(((b,c),a),a2);","((a,b),c);","(c,a2);","a;"}) {
            const auto tree=parse_newick(text,false);
            RootCandidates roots(tree);
            const auto scores=dense.independent_root_likelihoods(roots);
            expect(scores.has_value(),"Missing independent conditional root scores");
            if (tree.nodes.size() > 1) {
                MemoryPlan plan;
                plan.limit = std::numeric_limits<std::size_t>::max();
                plan.planned_peak = plan.limit;
                {
                    MemoryBudget budget(plan);
                    expect(!dense.independent_root_likelihoods(roots), "Full memory plan admitted extra messages");
                }
                plan.planned_peak = 0;
                plan.safety = plan.limit;
                {
                    MemoryBudget budget(plan);
                    expect(!dense.independent_root_likelihoods(roots), "Root messages used the safety reserve");
                }
                if (process_resident_bytes()) {
                    plan.safety = 1024;
                    MemoryBudget budget(plan);
                    expect(dense.independent_root_likelihoods(roots) == scores,
                           "Planned root messages changed conditional likelihoods");
                    expect(!dense.independent_root_likelihoods(roots, 1),
                           "An ample memory limit overrode the caller's smaller workspace cap");
                }
            }
            if(tree.nodes.size()>1)
                expect(!dense.independent_root_likelihoods(roots,1),"Oversize directional workspace was admitted");
            std::size_t count=0,returned=0;
            const auto& chosen=tree.nodes[tree.root].children;
            while(roots.next()) {
                const auto& candidate=roots.tree();
                const auto& ends=candidate.nodes[candidate.root].children;
                if(ends==chosen || (ends.size()==2 && chosen.size()==2 && ends[0]==chosen[1] && ends[1]==chosen[0]))
                    ++returned;
                close(scores->at(count++),dense.evaluate(candidate,0.).log_likelihood,1e-9);
            }
            expect(count==scores->size() && returned==1,"Conditional-root coverage or returned flag differs");
        }
    }
    RootCandidates roots(parse_newick("(((b,c),a),a2);",false));
    UndatedDtl optimized(species,quality,mapping,{.25,.02,.1});
    expect(!optimized.independent_root_likelihoods(roots),"Search state used by independent root report");
    UndatedDtl reference(species,quality,mapping,{.25,.02,.1},"uniform",true,false,false,
                         RecipientAggregation::positive_subtrees,ReferenceSolve::batched);
    auto duplicate_tree=parse_newick("((a,a2),b);",false);
    for(auto& node:duplicate_tree.nodes) if(node.label=="a2") node.label="a";
    RootCandidates duplicates(duplicate_tree);
    expect(!reference.independent_root_likelihoods(duplicates),"Duplicate-tip native enumeration changed");
}
void check_parallel_tiles() {
    aioi::TimingSession session(true);
    aioi::TimingScope run(aioi::TimingPhase::run);
    aioi::detail::DenseLu lu({4.,1.,-.25,1.,3.,.5,-.25,.5,2.},true);
    for(unsigned columns:{9u,19u,32u,35u}) {
        std::vector<std::vector<double>> rhs;
        for(unsigned c=0;c<columns;++c) rhs.push_back({double(c),double(c%5)-1.,-double(c+1)});
        const auto serial=lu.solve_many(rhs);
        aioi::detail::VerificationWorkers workers(4);
        expect(lu.solve_many(rhs)==serial,"Parallel dense tiles changed solutions or order");
    }
    run.finish();
    expect(session.json().find("\"exclusive_sum_includes_overlapping_workers\":true")!=std::string::npos,
           "Parallel timing must report overlapping worker scopes");
}

void check_grouped_tiles() {
    using Lu = aioi::detail::DenseLu;
    const Lu lu({4.,1.,-.25,1.,3.,.5,-.25,.5,2.},true);
    Lu::Columns rhs;
    for(unsigned c=0;c<35;++c) rhs.push_back({double(c),double(c%5)-1.,-double(c+1)});
    // Three uneven segments, each with a final scalar column.
    constexpr std::array<std::size_t,3> ends{9,26,35};
    Lu::Columns separate;
    for(std::size_t start=0;auto end:ends) {
        auto solved=lu.solve_many(Lu::Columns(rhs.begin()+static_cast<std::ptrdiff_t>(start),
                                             rhs.begin()+static_cast<std::ptrdiff_t>(end)));
        separate.insert(separate.end(),solved.begin(),solved.end());
        start=end;
    }
    for(unsigned width:{1u,8u}) {
        const aioi::detail::VerificationWorkers workers(width);
        expect(lu.solve_many(rhs,ends)==separate,"Grouped dense tiles changed a segment's arithmetic or order");
    }
}

}
int main() {try {
    check_parallel_tiles();
    check_grouped_tiles();
    check_dense_root_directions();
    check_dense_pivot_panels();
    check_repeated_coefficient_residuals();
    check_large_signed_rhs();
    check_sparse_factor_substitution();
    check_leaf_verification_columns();
    std::uint64_t matrix_digest=14695981039346656037ULL;
    std::mt19937 rng(2026101601);aioi::TimingSession session(true);aioi::TimingScope run(aioi::TimingPhase::run);
    for(unsigned n:{1u,2u,3u,4u,5u,7u,31u,65u,129u,257u}) {
        std::vector<double> matrix(n*n);
        for(unsigned i=0;i<n;++i) for(unsigned j=0;j<n;++j) matrix[i*n+j]=i==j?2.:static_cast<double>(static_cast<int>(rng()%21)-10)/static_cast<double>(40*n);
        // Force nontrivial sequential pivot swaps without making the system ill-conditioned.
        if(n>1) for(unsigned j=0;j<n;++j) std::swap(matrix[j],matrix[(n-1)*n+j]);
        aioi::detail::DenseLu lu(matrix,true);
        for(unsigned columns:{0u,1u,2u,3u,7u,8u,9u,16u,19u}) {
            std::vector<std::vector<double>> rhs(columns,std::vector<double>(n)),known=rhs;
            for(unsigned r=0;r<columns;++r) for(unsigned i=0;i<n;++i) {
                const double scale=r%4==0?0:r%4==1?1e-280:r%4==2?1e100:1;
                known[r][i]=scale*(static_cast<int>(rng()%101)-50)/51.;
            }
            for(unsigned r=0;r<columns;++r) for(unsigned i=0;i<n;++i) for(unsigned j=0;j<n;++j) rhs[r][i]+=matrix[i*n+j]*known[r][j];
            const auto actual=lu.solve_many(rhs),retained=actual;
            for(unsigned r=0;r<columns;++r) {
                const auto scalar=lu.solve(rhs[r]);
                for(double value:actual[r]) {matrix_digest^=std::bit_cast<std::uint64_t>(value);matrix_digest*=1099511628211ULL;}
                if(columns==9) {
                    const auto legacy=legacy_solve(matrix,rhs[r]);
                    expect(scalar==legacy,"Scalar result changed from frozen legacy factorization");
                }
                double norm=0;for(double x:rhs[r]) norm=std::max(norm,std::abs(x));
                for(unsigned i=0;i<n;++i) {
                    close(actual[r][i],scalar[i],2e-13*std::max(norm,1e-300));
                    close(actual[r][i],known[r][i],2e-12*std::max(norm,1e-300));
                    long double residual=-static_cast<long double>(rhs[r][i]);
                    for(unsigned j=0;j<n;++j) residual+=static_cast<long double>(matrix[i*n+j])*actual[r][j];
                    expect(std::abs(residual)<=1e-10L*std::max(norm,1e-100),"Independent per-RHS residual failed");
                }
            }
            lu.solve_many(std::vector<std::vector<double>>(5,std::vector<double>(n)));expect(actual==retained,"Later batch modified returned vectors");
            expect(lu.solve_many(rhs)==actual,"Batch scratch leaked between calls");
        }
    }
    std::cout<<"matrix solution bit digest="<<matrix_digest<<'\n';
    bool singular=false;try {aioi::detail::DenseLu lu({1,1,1,1},true);}catch(const aioi::Error&) {singular=true;}expect(singular,"Singular matrix accepted");
    for(unsigned ns:{4u,16u}) for(unsigned ng:{1u,2u,6u,17u}) for(bool comb:{false,true}) {
        const auto s=aioi::parse_newick(balanced("S",0,ns)+";",true),g=aioi::parse_newick((comb?ladder(ng):balanced("g",0,ng))+";",false);
        std::map<std::string,std::string> mapping;for(unsigned i=0;i<ng;++i) mapping["g"+std::to_string(i)]="S"+std::to_string(i%ns);
        for(double rho:{.7,1.}) for(auto rates:{aioi::DtlParameters{.02,0,.3},aioi::DtlParameters{.08,.04,.3},aioi::DtlParameters{0,0,.3}})
        for(auto origin:{"uniform","crown"}) for(bool condition:{false,true}) {
            aioi::QualityResult q;for(auto label:s.leaf_labels()) q.species[label].detection=rho;
            aioi::UndatedDtl scalar(s,q,mapping,rates,origin,condition,false,false,aioi::RecipientAggregation::positive_subtrees);
            auto batch=std::make_unique<aioi::UndatedDtl>(s,q,mapping,rates,origin,condition,false,false,aioi::RecipientAggregation::positive_subtrees,aioi::ReferenceSolve::batched);
            batch=batch->with_parameters(rates);
            expect(scalar.extinction()==batch->extinction()&&scalar.biological_extinction()==batch->biological_extinction(),"Batch changed extinction setup");
            for(double eta:{0.,.3,1.,0.}) {
                const auto before=scalar.linear_solver_statistics().dense,old=batch->linear_solver_statistics().dense;
                const auto a=scalar.evaluate(g,eta),b=batch->evaluate(g,eta);
                close(a.log_likelihood,b.log_likelihood,1e-8);close(a.log_unconditional,b.log_unconditional,1e-8);close(a.log_ascertainment_correction,b.log_ascertainment_correction,0);
                if(std::isfinite(a.log_likelihood)) max_score_difference=std::max(max_score_difference,std::abs(a.log_likelihood-b.log_likelihood));
                expect(a.bilinear_operations==b.bilinear_operations,"Batch changed logical X1 join count");
                expect(scalar.linear_solver_statistics().dense-before==batch->linear_solver_statistics().dense-old,"Batch changed logical solve count");
            }
            expect(batch->cache_statistics().subtree_hits==0&&batch->cache_statistics().entries==0&&batch->linear_solver_statistics().iterative==0,"Batch used optimized numeric state");
        }
    }
    run.finish();const auto& counters=session.counters();
    expect(counters[static_cast<std::size_t>(aioi::TimingCounter::reference_lu_batches)]>0,"No actual LU batches");
    std::uint64_t total=0;for(const auto& phase:session.phases()) total+=phase.exclusive_ns;
    expect(total==session.phases()[static_cast<std::size_t>(aioi::TimingPhase::run)].inclusive_ns,"Batch timing partition failed");
    std::cout<<checks<<" LU batch checks; maximum scalar score difference="<<max_score_difference<<"; legacy exact/pivots/empty/single/RHS and row tails/zeros/extreme RHS/independent residual/scratch/X1/counts/independence verified\n";
}catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 1;}}
