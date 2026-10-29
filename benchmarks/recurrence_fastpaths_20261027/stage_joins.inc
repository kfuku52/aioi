    struct PendingJoin {
        std::pair<std::uint64_t,std::uint64_t> key;
        Inside inside;bool ready=false;
    };
    std::array<PendingJoin,5> pending;
    std::size_t pending_count=0;
    auto stage_joins=[&](NodeId l,NodeId r) {
        pending_count=0;
        if(!(eta>0)||!impl_->tree_solver) return;
        std::array<std::pair<const Impl::Value*,const Impl::Value*>,5> operands;
        std::array<std::pair<std::uint64_t,std::uint64_t>,5> keys;
        std::size_t count=1;operands[0]={&f[l],&f[r]};
        for(unsigned side=0;side<2;++side) {
            const auto child=side?r:l,c=side?l:r;
            if(tree.nodes[child].leaf()) continue;
            const auto a=tree.nodes[child].children[0],d=tree.nodes[child].children[1];
            operands[count++]={&f[a],&f[c]};operands[count++]={&f[d],&f[c]};
        }
        std::array<std::size_t,5> misses;std::size_t missing=0;
        for(std::size_t i=0;i<count;++i) {
            keys[i]={(*operands[i].first)->token,(*operands[i].second)->token};
            // A duplicate can become a hit, or be evicted between uses. Keep
            // the exact scalar chronology for that case rather than speculate.
            for(std::size_t j=0;j<i;++j) if(keys[j]==keys[i]) return;
            if(impl_->compact_raw.find(keys[i])==impl_->compact_raw.end()) misses[missing++]=i;
        }
        if(missing<2) return;
        std::vector<std::vector<double>> rhs;rhs.reserve(missing);
        for(std::size_t k=0;k<missing;++k) {
            const auto i=misses[k];auto& item=pending[k];item.key=keys[i];item.ready=false;
            item.inside=join_source((*operands[i].first)->inside,(*operands[i].second)->inside);
            rhs.push_back(std::move(item.inside.values));
        }
        std::vector<std::vector<double>> solved;
        try {
            TimingScope timing(TimingPhase::dtl_linear_solve);TimingScope phase(TimingPhase::dtl_tree_solve);
            solved=impl_->tree_solver->solve_many(rhs,1e-12);
            impl_->statistics.structured+=missing;timing_count(TimingCounter::dtl_tree_solves,missing);
        } catch(const Error& error) {
            if(error.code()!=ExitCode::numerical) throw;
            timing_count(TimingCounter::dtl_tree_fallbacks);
            // Retry the original RHS with the original residual checks and
            // numerical solver chain. No biological parameter/model changes.
            solved.reserve(missing);for(auto& source:rhs) solved.push_back(impl_->solve(std::move(source)));
        }
        for(std::size_t k=0;k<missing;++k) {
            pending[k].inside.values=std::move(solved[k]);normalize(pending[k].inside);pending[k].ready=true;
        }
        pending_count=missing;
        // The b() calls below still perform all hits, inserts, LRU touches,
        // evictions, token assignments and join counters in their old order.
    };
