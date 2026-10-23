from pathlib import Path
import difflib
root=Path(__file__).resolve().parents[3]
out=root/'benchmarks/results/performance-round2-20261023/10_dense_scalar'
source=root/'benchmarks/results/performance-round2-20261023/baseline-source/src/numerics/dense_lu.cpp'
a=source.read_text()
b=a.replace('for(std::size_t i=0;i<n_;++i) {double value=0;for(std::size_t j=0;j<n_;++j) value+=original_[i*n_+j]*b[j];solve_residual=std::max(solve_residual,std::abs(value-source[i]));norm=std::max(norm,std::abs(source[i]));}', '''// Independent rows share each RHS load; every dot product retains its j order.
    std::size_t i=0;
    for(;i+4<=n_;i+=4) {
        const auto* row0=original_.data()+i*n_;
        const auto* row1=row0+n_;const auto* row2=row1+n_;const auto* row3=row2+n_;
        double value0=0,value1=0,value2=0,value3=0;
        for(std::size_t j=0;j<n_;++j) {
            const double rhs=b[j];
            value0+=row0[j]*rhs;value1+=row1[j]*rhs;
            value2+=row2[j]*rhs;value3+=row3[j]*rhs;
        }
        solve_residual=std::max(solve_residual,std::abs(value0-source[i]));norm=std::max(norm,std::abs(source[i]));
        solve_residual=std::max(solve_residual,std::abs(value1-source[i+1]));norm=std::max(norm,std::abs(source[i+1]));
        solve_residual=std::max(solve_residual,std::abs(value2-source[i+2]));norm=std::max(norm,std::abs(source[i+2]));
        solve_residual=std::max(solve_residual,std::abs(value3-source[i+3]));norm=std::max(norm,std::abs(source[i+3]));
    }
    for(;i<n_;++i) {
        const auto* row=original_.data()+i*n_;double value=0;
        for(std::size_t j=0;j<n_;++j) value+=row[j]*b[j];
        solve_residual=std::max(solve_residual,std::abs(value-source[i]));norm=std::max(norm,std::abs(source[i]));
    }''')
assert a != b
assert a[:a.index("std::vector<double> DenseLu::solve(")]==b[:b.index("std::vector<double> DenseLu::solve(")]
(out/'baseline_dense_lu.cpp').write_text(a)
(out/'candidate_dense_lu.cpp').write_text(b)
(root/'benchmarks/performance_round2_20261023/10_dense_scalar/candidate.patch').write_text(''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile='a/src/numerics/dense_lu.cpp',tofile='b/src/numerics/dense_lu.cpp')))
