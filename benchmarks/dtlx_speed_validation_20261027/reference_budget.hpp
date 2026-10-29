// Development-only same-backend cache-budget contraction probe.
// Included after Fixture/emit; no production API is changed.
void budget_shrink() {
    Fixture f(128,256);auto model=f.model();
    auto report=[&](const char* stage,InsideCacheLimits limits,const ReconciliationScore& score) {
        const auto working=model->working_memory_bytes();const auto cache=model->cache_statistics();
        std::size_t buckets[2]{};bool inspected=false;
#if defined(AIOI_VFT_BUCKET_INSPECTION)
        aioi_vft_cache_bucket_probe(buckets);inspected=true;
#endif
        rusage usage{};getrusage(RUSAGE_SELF,&usage);
        std::cout<<"{\"case\":\"budget_shrink\",\"stage\":\""<<stage
            <<"\",\"budget_bytes\":"<<limits.bytes<<",\"budget_entries\":"<<limits.entries
            <<",\"entries\":"<<cache.entries<<",\"charged_bytes\":"<<cache.bytes
            <<",\"working_bytes\":"<<working<<",\"peak_rss_bytes\":"<<usage.ru_maxrss
            <<",\"bucket_inspection_available\":"<<(inspected?"true":"false")
            <<",\"compact_buckets\":"<<(inspected?std::to_string(buckets[0]):"null")
            <<",\"raw_buckets\":"<<(inspected?std::to_string(buckets[1]):"null")
            <<",\"bucket_bytes\":"<<(inspected?std::to_string((buckets[0]+buckets[1])*sizeof(void*)):"null")<<"}\n";
        emit(score,*model);
        expect(cache.entries<=limits.entries,"cache entry budget exceeded");
        expect(cache.bytes<=limits.bytes,"cache charged-byte budget exceeded");
    };
    const InsideCacheLimits large{256*1024*1024,65536},small{64*1024,8},zero{0,0};
    {
        InsideCacheBudget budget(large);NniCandidates candidates(f.gene);unsigned n=0;
        while(n<128&&candidates.next()) {for(double eta:{.37,.73})consume(model->evaluate(candidates.view(),eta));++n;}
        report("large",large,model->evaluate(f.gene,.37));
    }
    {
        InsideCacheBudget budget(small);report("small",small,model->evaluate(f.gene,.37));
    }
    {
        InsideCacheBudget budget(zero);report("zero",zero,model->evaluate(f.gene,.37));
        report("zero_repeat",zero,model->evaluate(f.gene,.73));
    }
    {
        InsideCacheBudget budget(small);report("small_after_zero",small,model->evaluate(f.gene,.37));
    }
    std::cout<<"{\"status\":\"passed\",\"checks\":"<<checks<<",\"hash\":"<<digest<<"}\n";
}
