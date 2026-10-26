// Development-only replay. Same public API, input, edits and work in each variant.
#include "aioi/likelihood.hpp"
#include "aioi/error.hpp"
#include <algorithm>
#include <array>
#include <bit>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
std::uint64_t rng=2026102637ULL;
std::uint64_t random64() {rng^=rng<<13;rng^=rng>>7;rng^=rng<<17;return rng;}
aioi::Tree make_tree(unsigned tips,bool ladder) {
    aioi::Tree tree;
    auto build=[&](auto&& self,unsigned begin,unsigned end)->aioi::NodeId {
        const auto id=tree.nodes.size();tree.nodes.push_back({});
        tree.nodes[id].length=.04+.013*(id%13);
        if(end-begin==1) tree.nodes[id].label="g"+std::to_string(begin);
        else {const auto mid=ladder?begin+1:(begin+end)/2;const auto a=self(self,begin,mid),b=self(self,mid,end);tree.nodes[id].children={a,b};tree.nodes[a].parent=id;tree.nodes[b].parent=id;}
        return id;
    };
    tree.root=build(build,0,tips);tree.nodes[tree.root].length.reset();return tree;
}
aioi::Alignment alignment(unsigned tips,unsigned sites,bool aa) {
    const std::string alphabet=aa?"ARNDCQEGHILKMFPSTWYV":"ACGT";
    std::vector<std::string> sequences(tips);rng=2026102637ULL;
    for(unsigned site=0;site<sites;++site) {
        const auto ancestor=random64()%alphabet.size();
        for(unsigned taxon=0;taxon<tips;++taxon) {
            auto r=random64();char state=alphabet[(r%7<2)?(r>>12)%alphabet.size():ancestor];
            if((site+17*taxon)%113==0) state=aa?'X':'N';
            if((site+11*taxon)%251==0) state='-';
            sequences[taxon]+=state;
        }
    }
    std::string fasta;for(unsigned taxon=0;taxon<tips;++taxon)fasta+=">g"+std::to_string(taxon)+"\n"+sequences[taxon]+"\n";
    return aioi::parse_fasta(fasta,aa?"aa":"dna");
}
struct Digest {
    std::uint64_t value=1469598103934665603ULL,count=0;
    bool transcript=false;
    void add(double v) {
        const auto b=std::bit_cast<std::uint64_t>(v);value^=b;value*=1099511628211ULL;++count;
        if(transcript)std::cout<<' '<<b;
    }
    void add(const std::vector<double>& v) {for(auto x:v)add(x);}
    void profile(const aioi::EdgeLikelihood& p) {add(p.pattern_weights);add(p.coefficients);add(p.log_scales);add(p.inside);add(p.outside);add(p.mixture_centers);add(p.category_scales);}
};
void close(double a,double b,double atol,const char* context) {
    if(!std::isfinite(a)||!std::isfinite(b)||std::abs(a-b)>atol+1e-11*std::abs(a))throw std::runtime_error(context);
}
}
int main(int argc,char** argv) {try {
    if(argc!=8&&argc!=9)throw std::runtime_error("usage: contraction_replay verify|measure datatype model tips sites rounds edits [balanced|ladder]");
    const bool verify=std::string(argv[1])=="verify",aa=std::string(argv[2])=="aa";
    const unsigned tips=std::stoul(argv[4]),sites=std::stoul(argv[5]),rounds=std::stoul(argv[6]),edits=std::stoul(argv[7]);
    if(tips<2||!sites||!rounds||!edits)throw std::runtime_error("positive sizes and at least two tips required");
    const bool ladder=argc==9&&std::string(argv[8])=="ladder";
    auto tree=make_tree(tips,ladder);const auto data=alignment(tips,sites,aa);const auto dt=aa?aioi::Datatype::aa:aioi::Datatype::dna;
    aioi::SubstitutionParameters parameters;parameters.frequencies={.17,.23,.29,.31};parameters.exchangeabilities={.4,1.2,.6,1.7,.8,1};parameters.gamma_shape=.45;parameters.invariant_fraction=.3;
    auto substitution=aioi::make_substitution(aioi::parse_model(argv[3],dt),dt,parameters);
    aioi::SequenceLikelihood backend(data,substitution);auto ids=aioi::postorder(tree);ids.pop_back();
    Digest all;all.transcript=verify;
    if(verify) {
        auto patterns=aioi::compress_patterns(data);
        close(backend.evaluate(tree),aioi::reference_sequence_log_likelihood(tree,patterns,substitution),1e-8,"BEAGLE/reference root likelihood");
        for(bool incremental:{true,false}) {
            tree=make_tree(tips,ladder);
            aioi::SequenceLikelihood checked(data,substitution,incremental);
            aioi::EdgeLikelihood profile;
            for(unsigned phase=0;phase<3;++phase) {
                if(phase==1) {
                    checked.release_workspace();
                    for(auto edge:ids)if(!tree.nodes[edge].leaf())tree.nodes[edge].length=edge%2?0.:std::numeric_limits<double>::denorm_min();
                }
                if(phase==2) {auto changed=substitution;for(auto& x:changed.rates)x*=1.125;checked.set_substitution(std::move(changed));}
                for(const auto edge:ids) {
                    checked.prepare_edge_likelihood(tree,edge,profile);all.profile(profile);
                    for(double trial:{0.,std::numeric_limits<double>::denorm_min(),1e-12,.01,.3,10.}) {
                        all.add(profile.evaluate(trial));for(auto d:profile.derivatives(trial))all.add(d);
                    }
                    const double x=.3,h=1e-4;auto d=profile.derivatives(x);
                    close(d[0],profile.evaluate(x),1e-8,"derivative likelihood");
                    close(d[1],(profile.evaluate(x+h)-profile.evaluate(x-h))/(2*h),.002,"first derivative finite difference");
                    close(d[2],(profile.evaluate(x+h)-2*profile.evaluate(x)+profile.evaluate(x-h))/(h*h),.02,"second derivative finite difference");
                }
            }
        }
        for(double invalid:{-1.,std::numeric_limits<double>::infinity(),std::numeric_limits<double>::quiet_NaN()}) {
            auto profile=backend.edge_likelihood(tree,ids.front());
            for(bool derivative:{false,true}) {bool failed=false;try {if(derivative)profile.derivatives(invalid);else profile.evaluate(invalid);}catch(const aioi::Error& e) {failed=e.code()==aioi::ExitCode::input;}if(!failed)throw std::runtime_error("invalid edge length accepted");}
        }
        std::cout<<"\n{\"mode\":\"verify\",\"shape\":\""<<(ladder?"ladder":"balanced")<<"\",\"count\":"<<all.count<<",\"digest\":"<<all.value<<"}\n";
        return 0;
    }
    // One untimed warmup uses the same schedule; retained storage is intentional.
    std::vector<double> seconds;std::vector<std::uint64_t> digests;
    for(int round=-1;round<static_cast<int>(rounds);++round) {
        auto working=tree;aioi::EdgeLikelihood profile;Digest digest;
        const auto start=std::chrono::steady_clock::now();
        for(unsigned step=0;step<edits;++step) {
            const auto edge=ids[(step*17+step/ids.size())%ids.size()];
            working.nodes[edge].length=.02+.017*(step%11);
            backend.prepare_edge_likelihood(working,edge,profile);
            // Full profile transcripts are verified outside timing.
            for(double trial:{.03,.3}) {digest.add(profile.evaluate(trial));for(auto d:profile.derivatives(trial))digest.add(d);}
        }
        const double elapsed=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
        if(round>=0){seconds.push_back(elapsed);digests.push_back(digest.value);all.value^=digest.value;all.count+=digest.count;}
    }
    std::cout<<std::setprecision(17)<<"{\"mode\":\"measure\",\"tips\":"<<tips<<",\"sites\":"<<sites<<",\"patterns\":"<<backend.pattern_count()<<",\"edits\":"<<edits<<",\"count\":"<<all.count<<",\"digest\":"<<all.value<<",\"seconds\":[";
    for(std::size_t i=0;i<seconds.size();++i){if(i)std::cout<<',';std::cout<<seconds[i];}std::cout<<"],\"digests\":[";for(std::size_t i=0;i<digests.size();++i){if(i)std::cout<<',';std::cout<<digests[i];}std::cout<<"]}\n";
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
