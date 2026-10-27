std::vector<std::vector<double>> TreeTransferSolve::solve_many(const std::vector<std::vector<double>>& sources,double tolerance) const {
    const auto width=sources.size();
    if(width>8||!(tolerance>0&&std::isfinite(tolerance)))
        throw Error(ExitCode::numerical,"Tree-transfer RHS size or tolerance mismatch");
    for(const auto& source:sources) if(source.size()!=size_)
        throw Error(ExitCode::numerical,"Tree-transfer RHS size or tolerance mismatch");
    if(!width) return {};
    // Independent RHS lanes share the factorized tree traversal. No reduction
    // crosses lanes and every returned-double residual retains its own norm.
    auto result=sources;
    auto& node=batch_workspace_[0];auto& total=batch_workspace_[1];
    auto& left=batch_workspace_[2];auto& right=batch_workspace_[3];auto& incoming=batch_workspace_[4];
    for(auto& vector:batch_workspace_) vector.resize(size_);
    std::array<double,8> norms{};std::array<bool,8> valid;valid.fill(true);
    for(std::size_t k=0;k<width;++k) incoming[root_][k]=0;
    for(auto id:leaves_) for(std::size_t k=0;k<width;++k) {
        valid[k]&=std::isfinite(sources[k][id]);norms[k]=std::max(norms[k],std::abs(sources[k][id]));
        node[id][k]=total[id][k]=sources[k][id]/static_cast<long double>(diagonal_[id]);
        valid[k]&=std::isfinite(total[id][k]);
    }
    for(const auto& fork:forks_) {
        const auto id=fork.id,l=fork.left,r=fork.right;
        for(std::size_t k=0;k<width;++k) {
            valid[k]&=std::isfinite(sources[k][id]);norms[k]=std::max(norms[k],std::abs(sources[k][id]));
            left[id][k]=(total[l][k]+total_gain_[l]*total[r][k])/denominator_[id];
            right[id][k]=(total[r][k]+total_gain_[r]*total[l][k])/denominator_[id];
            node[id][k]=(sources[k][id]+left_[id]*(node_gain_[l]*right[id][k]+node[l][k])+
                right_[id]*(node_gain_[r]*left[id][k]+node[r][k]))/diagonal_[id];
            total[id][k]=node[id][k]+left[id][k]+right[id][k];
            valid[k]&=std::isfinite(total[id][k]);
        }
    }
    for(std::size_t k=0;k<width;++k) if(!valid[k]) throw Error(ExitCode::numerical,"Nonfinite tree-transfer RHS elimination value");
    for(auto it=forks_.rbegin();it!=forks_.rend();++it) for(std::size_t k=0;k<width;++k) {
        const auto id=it->id;
        result[k][id]=static_cast<double>(node_gain_[id]*incoming[id][k]+node[id][k]);valid[k]&=std::isfinite(result[k][id]);
        incoming[it->left][k]=right_gain_[id]*incoming[id][k]+right[id][k];
        incoming[it->right][k]=left_gain_[id]*incoming[id][k]+left[id][k];
    }
    for(auto id:leaves_) for(std::size_t k=0;k<width;++k) {
        result[k][id]=static_cast<double>(node_gain_[id]*incoming[id][k]+node[id][k]);valid[k]&=std::isfinite(result[k][id]);
    }
    for(std::size_t k=0;k<width;++k) if(!valid[k]) throw Error(ExitCode::numerical,"Nonfinite tree-transfer solution value");
    // Independent reconstruction from returned doubles, just as in scalar solve.
    auto& subtree=node;auto& incomparable=left;
    for(std::size_t id=0;id<size_;++id) for(std::size_t k=0;k<width;++k) subtree[id][k]=result[k][id];
    for(std::size_t k=0;k<width;++k) incomparable[root_][k]=0;
    for(const auto& fork:forks_) for(std::size_t k=0;k<width;++k) {
        subtree[fork.id][k]+=subtree[fork.left][k];subtree[fork.id][k]+=subtree[fork.right][k];
    }
    for(auto it=forks_.rbegin();it!=forks_.rend();++it) for(std::size_t k=0;k<width;++k) {
        incomparable[it->left][k]=incomparable[it->id][k]+subtree[it->right][k];
        incomparable[it->right][k]=incomparable[it->id][k]+subtree[it->left][k];
    }
    std::array<long double,8> residuals{};
    for(auto id:leaves_) for(std::size_t k=0;k<width;++k) {
        const long double value=static_cast<long double>(diagonal_[id])*result[k][id]-recipient_[id]*incomparable[id][k];
        valid[k]&=std::isfinite(value);residuals[k]=std::max(residuals[k],std::abs(value-sources[k][id]));
    }
    for(const auto& fork:forks_) for(std::size_t k=0;k<width;++k) {
        const auto id=fork.id;
        long double value=static_cast<long double>(diagonal_[id])*result[k][id]-recipient_[id]*incomparable[id][k];
        value-=static_cast<long double>(left_[id])*result[k][fork.left];value-=static_cast<long double>(right_[id])*result[k][fork.right];
        valid[k]&=std::isfinite(value);residuals[k]=std::max(residuals[k],std::abs(value-sources[k][id]));
    }
    for(std::size_t k=0;k<width;++k) {
        if(!valid[k]) throw Error(ExitCode::numerical,"Nonfinite tree-transfer residual value");
        if(residuals[k]>tolerance*std::max(norms[k],1e-100))
            throw Error(ExitCode::numerical,"Tree-transfer linear solve residual exceeds tolerance");
    }
    return result;
}
