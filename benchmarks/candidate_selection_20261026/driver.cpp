// Independent old/new selection transcript and fixed-work ranking benchmark.
#include "aioi/detail/candidate_selection.hpp"
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <limits>
#include <random>
#include <stdexcept>
#include <string>
#include <sys/resource.h>

namespace {
struct Score {double sequence=0,reconciliation=0,objective=0;};
struct Candidate {Score score;};
using Candidates=std::vector<Candidate>;
using Indices=std::vector<std::size_t>;
using Prefixes=std::array<Indices,3>;

void old_sort(Indices& ids,const Candidates& candidates,unsigned criterion) {
    std::stable_sort(ids.begin(),ids.end(),[&](auto a,auto b) {
        const auto& x=candidates[a].score;const auto& y=candidates[b].score;
        return criterion==0?x.objective>y.objective:criterion==1?x.sequence>y.sequence:x.reconciliation>y.reconciliation;
    });
}
void add(Indices& selected,std::size_t id) {
    if(std::find(selected.begin(),selected.end(),id)==selected.end()) selected.push_back(id);
}
void selection(Indices& ids,Indices& selected,const Candidates& candidates,
               std::array<std::size_t,3> counts,bool candidate,Prefixes* prefixes=nullptr) {
    std::iota(ids.begin(),ids.end(),std::size_t{0});selected.clear();
    for(unsigned criterion=0;criterion<3;++criterion) {
        if(candidate) aioi::detail::candidate_score_prefix(ids,candidates,criterion,counts[criterion]);
        else old_sort(ids,candidates,criterion);
        const auto count=std::min(counts[criterion],ids.size());
        if(prefixes) (*prefixes)[criterion].assign(ids.begin(),ids.begin()+count);
        for(std::size_t i=0;i<count;++i) add(selected,ids[i]);
    }
}

std::size_t checks=0;
std::size_t nan_checks=0;
void check_nan_rejection() {
    const auto nan=std::numeric_limits<double>::quiet_NaN();
    for(unsigned component=0;component<3;++component) for(unsigned criterion=0;criterion<3;++criterion)
        for(std::size_t count:{0ul,1ul,5ul,6ul}) for(std::size_t position=0;position<5;++position) {
            Candidates scores(5);
            if(component==0) scores[position].score.objective=nan;
            else if(component==1) scores[position].score.sequence=nan;
            else scores[position].score.reconciliation=nan;
            Indices ids{4,3,2,1,0};const auto before=ids;bool rejected=false;
            try {aioi::detail::candidate_score_prefix(ids,scores,criterion,count);}
            catch(const aioi::Error& error) {
                if(error.code()!=aioi::ExitCode::numerical) throw std::runtime_error("NaN rejected with wrong exit code");
                rejected=true;
            }
            if(!rejected||ids!=before) throw std::runtime_error("NaN was not rejected before ordering");
            ++nan_checks;
        }
}
void check(const Candidates& scores) {
    Indices old_ids(scores.size()),new_ids(scores.size()),old_selected,new_selected;
    const std::array<std::size_t,9> ks{0,1,4,8,24,32,scores.size()/2,scores.size(),scores.size()+1};
    for(auto k:ks) for(bool rescue:{false,true}) {
        const auto counts=rescue?std::array<std::size_t,3>{32,8,8}:std::array<std::size_t,3>{k,std::min<std::size_t>(4,k),std::min<std::size_t>(4,k)};
        Prefixes old_prefix,new_prefix;
        selection(old_ids,old_selected,scores,counts,false,&old_prefix);
        selection(new_ids,new_selected,scores,counts,true,&new_prefix);
        if(old_prefix!=new_prefix||old_selected!=new_selected) throw std::runtime_error("Ordered prefix/union mismatch");
        // The unchanged exploratory candidates are appended from original IDs.
        if(k&&!rescue) for(std::size_t i=0;i<4&&i<scores.size();++i) {
            add(old_selected,i*scores.size()/4);add(new_selected,i*scores.size()/4);
        }
        if(old_selected!=new_selected) throw std::runtime_error("Exploration union mismatch");
        ++checks;
    }
}
Candidates make_scores(std::size_t n,std::uint64_t seed,unsigned mode) {
    Candidates values(n);std::mt19937_64 rng(seed);
    const double inf=std::numeric_limits<double>::infinity();
    const std::array<double,9> ties{-inf,-100,-1,-0.0,0.0,1,2,100,inf};
    for(std::size_t i=0;i<n;++i) {
        if(mode==0) values[i].score={ties[rng()%ties.size()],ties[rng()%ties.size()],ties[rng()%ties.size()]};
        else if(mode==1) values[i].score={0,-0.0,0};
        else if(mode==2) values[i].score={static_cast<double>(i),static_cast<double>(n-i),static_cast<double>((i*17)%std::max<std::size_t>(1,n))};
        else values[i].score={-static_cast<double>(rng()%1000000)/17.,-static_cast<double>(rng()%1000000)/13.,-static_cast<double>(rng()%1000000)/7.};
    }
    return values;
}
void correctness() {
    check_nan_rejection();
    for(auto n:{std::size_t{0},1ul,2ul,3ul,4ul,8ul,24ul,32ul,33ul,64ul,100ul,1000ul,10000ul})
        for(unsigned mode=0;mode<4;++mode) for(std::uint64_t seed=1;seed<=8;++seed) check(make_scores(n,seed,mode));
    // Exhaustive all ordered triples of 27 small three-component score vectors.
    Candidates atoms;
    for(double a:{-1.,0.,1.}) for(double b:{-1.,0.,1.}) for(double c:{-1.,0.,1.}) atoms.push_back({{a,b,c}});
    for(const auto& a:atoms) for(const auto& b:atoms) for(const auto& c:atoms) check({a,b,c});
    std::cout<<"{\"status\":\"pass\",\"ordered_prefix_union_checks\":"<<checks<<",\"nan_rejection_checks\":"<<nan_checks<<",\"scope\":\"exact nonNaN order; signed zero, infinities, ties, counts, rescue, exploration and explicit numerical NaN rejection\"}\n";
}
void benchmark(bool candidate,std::size_t n,std::size_t k,std::size_t loops,std::uint64_t seed,unsigned mode) {
    const auto scores=make_scores(n,seed,mode);Indices ids(n),selected;
    selected.reserve(std::min<std::size_t>(n,k+8));
    const std::array<std::size_t,3> counts{k,std::min<std::size_t>(4,k),std::min<std::size_t>(4,k)};
    // One untimed process-local warmup. Outer harness retains external warmups.
    selection(ids,selected,scores,counts,candidate);
    std::uint64_t checksum=0;const auto begin=std::chrono::steady_clock::now();
    for(std::size_t i=0;i<loops;++i) {
        selection(ids,selected,scores,counts,candidate);
        for(auto id:selected) checksum=(checksum^static_cast<std::uint64_t>(id+1))*1099511628211ULL;
    }
    const auto seconds=std::chrono::duration<double>(std::chrono::steady_clock::now()-begin).count();
    rusage usage{};getrusage(RUSAGE_SELF,&usage);
    const auto rss=static_cast<std::uint64_t>(usage.ru_maxrss);
    std::cout<<std::setprecision(17)<<"{\"variant\":\""<<(candidate?"candidate":"baseline")<<"\",\"N\":"<<n<<",\"K\":"<<k<<",\"loops\":"<<loops<<",\"seed\":"<<seed<<",\"score_mode\":"<<mode<<",\"seconds\":"<<seconds<<",\"checksum\":"<<checksum<<",\"peak_rss_native_units\":"<<rss<<"}\n";
}
}
int main(int argc,char** argv) {
    try {
        if(argc==2&&std::string(argv[1])=="correctness") {correctness();return 0;}
        if(argc==7&&(std::string(argv[1])=="baseline"||std::string(argv[1])=="candidate")) {
            benchmark(std::string(argv[1])=="candidate",std::stoull(argv[2]),std::stoull(argv[3]),std::stoull(argv[4]),std::stoull(argv[5]),static_cast<unsigned>(std::stoul(argv[6])));
            return 0;
        }
        throw std::runtime_error("usage: driver correctness | driver baseline|candidate N K LOOPS SEED MODE");
    } catch(const std::exception& error) {std::cerr<<error.what()<<'\n';return 1;}
}
