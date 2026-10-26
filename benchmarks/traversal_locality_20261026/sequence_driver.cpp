#include "aioi/likelihood.hpp"
#include <algorithm>
#include <bit>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <random>
#include <stdexcept>
#include <string>
#include <sys/resource.h>

namespace {
std::string shape(unsigned first,unsigned last,bool ladder) {
    if(last-first==1) return "g"+std::to_string(first)+":0.07";
    const auto middle=ladder?last-1:(first+last)/2;
    return "("+shape(first,middle,ladder)+","+shape(middle,last,ladder)+"):0.1";
}
struct Sink {
    std::ofstream file;
    std::uint64_t words=0;
    explicit Sink(const std::string& path) {if(!path.empty()) {file.open(path,std::ios::binary);if(!file) throw std::runtime_error("cannot open bit output");}}
    void word(std::uint64_t value) {if(file.is_open()) {file.write(reinterpret_cast<const char*>(&value),sizeof(value));if(!file) throw std::runtime_error("bit output failed");++words;}}
    void number(double value) {word(std::bit_cast<std::uint64_t>(value));}
    void values(const std::vector<double>& v) {word(v.size());for(double value:v) number(value);}
    void profile(const aioi::EdgeLikelihood& p) {
        word(p.substitution.states);values(p.substitution.frequencies);values(p.substitution.q);
        values(p.substitution.rates);values(p.substitution.weights);values(p.substitution.eigenvalues);
        values(p.substitution.eigenvectors);values(p.pattern_weights);values(p.coefficients);
        values(p.log_scales);values(p.inside);values(p.outside);values(p.mixture_centers);values(p.category_scales);
    }
};
double cpu_seconds(const rusage& usage) {
    return static_cast<double>(usage.ru_utime.tv_sec)+static_cast<double>(usage.ru_utime.tv_usec)*1e-6+
        static_cast<double>(usage.ru_stime.tv_sec)+static_cast<double>(usage.ru_stime.tv_usec)*1e-6;
}
}
int main(int argc,char** argv) {try {
    if(argc!=8&&argc!=9) throw std::runtime_error("usage: sequence_driver audit|measure MODEL TIPS SITES balanced|ladder cached|full ROUNDS [BIT_OUTPUT]");
    const bool audit=std::string(argv[1])=="audit";
    if(!audit&&std::string(argv[1])!="measure") throw std::runtime_error("invalid mode");
    const std::string model=argv[2];const auto tips=static_cast<unsigned>(std::stoul(argv[3]));
    const auto sites=static_cast<unsigned>(std::stoul(argv[4]));const bool ladder=std::string(argv[5])=="ladder";
    const bool incremental=std::string(argv[6])=="cached";const auto rounds=static_cast<unsigned>(std::stoul(argv[7]));
    if(tips<2||sites==0||rounds==0) throw std::runtime_error("empty workload");
    if(audit&&argc!=9) throw std::runtime_error("audit requires bit output");
    const bool aa=model.starts_with("LG")||model.starts_with("WAG")||model.starts_with("JTT");
    const auto datatype=aa?aioi::Datatype::aa:aioi::Datatype::dna;
    const unsigned states=aa?20U:4U;const auto all=(std::uint64_t{1}<<states)-1;
    aioi::Alignment alignment;alignment.datatype=datatype;alignment.sites=alignment.columns=sites;
    std::mt19937_64 rng(2026102607);
    for(unsigned taxon=0;taxon<tips;++taxon) {
        auto& row=alignment.masks["g"+std::to_string(taxon)];row.reserve(sites);
        for(unsigned site=0;site<sites;++site) {
            auto mask=std::uint64_t{1}<<(rng()%states);
            if(site%17==0) mask=all;else if(site%11==0) mask|=std::uint64_t{1}<<(rng()%states);
            row.push_back(mask);
        }
    }
    auto tree=aioi::parse_newick(shape(0,tips,ladder)+";",false);
    const auto order=aioi::postorder(tree);std::vector<aioi::NodeId> edges;
    for(auto id:order) if(id!=tree.root) edges.push_back(id);
    // All edges for auditing; sixteen evenly spaced edges for comparable timing.
    auto scheduled=edges;
    if(!audit&&scheduled.size()>16) {
        scheduled.clear();for(std::size_t k=0;k<16;++k) scheduled.push_back(edges[k*edges.size()/16]);
    }
    aioi::SubstitutionParameters parameters;parameters.gamma_shape=.45;parameters.invariant_fraction=.3;
    parameters.frequencies={.17,.23,.29,.31};parameters.exchangeabilities={.4,1.2,.6,1.7,.8,1};
    const auto substitution=aioi::make_substitution(aioi::parse_model(model,datatype),datatype,parameters);
    auto changed_parameters=parameters;changed_parameters.gamma_shape=.8;changed_parameters.invariant_fraction=.15;
    changed_parameters.frequencies={.31,.29,.23,.17};changed_parameters.exchangeabilities={1.3,.7,1.8,.9,1.1,.5};changed_parameters.kappa=3.7;
    // JC has no free frequency/exchangeability parameters; use another valid
    // four-state model with the same one-category layout to exercise invalidation.
    const auto changed_model=model=="JC"?std::string("HKY"):model;
    const auto changed_substitution=aioi::make_substitution(aioi::parse_model(changed_model,datatype),datatype,changed_parameters);
    aioi::SequenceLikelihood likelihood(alignment,substitution,incremental);aioi::EdgeLikelihood profile;
    Sink sink(audit?argv[8]:"");std::uint64_t checksum=0,profiles=0;std::vector<double> samples;
    const auto consume=[&](double v) {checksum=(checksum*1099511628211ULL)^std::bit_cast<std::uint64_t>(v);};
    const auto run=[&](unsigned count,bool record) {
        for(unsigned round=0;round<count;++round) {
            const auto sample_start=std::chrono::steady_clock::now();
            if(audit&&record&&round==1) likelihood.release_workspace();
            if(audit&&record&&round==2) likelihood.set_substitution(changed_substitution);
            for(std::size_t step=0;step<scheduled.size();++step) {
                const auto changed=edges[(step*7+round*11)%edges.size()];
                tree.nodes[changed].length=(audit&&step%13==0)?0.:.02+.001*static_cast<double>((step+round*3)%29);
                const auto edge=scheduled[step];likelihood.prepare_edge_likelihood(tree,edge,profile);++profiles;
                if(record&&audit) {
                    sink.word(round);sink.word(step);sink.word(edge);sink.profile(profile);
                    for(double length:{0.,1e-12,.13,.5}) {
                        sink.number(profile.evaluate(length));for(double v:profile.derivatives(length)) sink.number(v);
                    }
                    sink.number(likelihood.evaluate(tree));
                }
                const auto gradient=profile.derivatives(.13);for(double v:gradient) consume(v);
                consume(profile.evaluate(.13));
            }
            if(record&&!audit) samples.push_back(std::chrono::duration<double>(std::chrono::steady_clock::now()-sample_start).count());
        }
    };
    if(!audit) run(1,false);
    profiles=0;rusage kernel_before{},kernel_after{};getrusage(RUSAGE_SELF,&kernel_before);
    const auto start=std::chrono::steady_clock::now();run(rounds,true);
    const auto stop=std::chrono::steady_clock::now();getrusage(RUSAGE_SELF,&kernel_after);
    rusage usage{};getrusage(RUSAGE_SELF,&usage);
    std::cout<<std::setprecision(17)<<"{\"status\":\"success\",\"mode\":\""<<(audit?"audit":"measure")<<"\",\"model\":\""<<model
        <<"\",\"tips\":"<<tips<<",\"sites\":"<<sites<<",\"patterns\":"<<likelihood.pattern_count()
        <<",\"shape\":\""<<(ladder?"ladder":"balanced")<<"\",\"incremental\":"<<(incremental?"true":"false")
        <<",\"rounds\":"<<rounds<<",\"profiles\":"<<profiles<<",\"seconds\":"<<std::chrono::duration<double>(stop-start).count()
        <<",\"checksum\":\""<<checksum<<"\",\"bit_words\":"<<sink.words<<",\"peak_rss_bytes\":"<<usage.ru_maxrss
        <<",\"cpu_seconds\":"<<cpu_seconds(usage)<<",\"cpu_seconds_scope\":\"process_total\",\"process_cpu_seconds\":"<<cpu_seconds(usage)
        <<",\"kernel_cpu_seconds\":"<<cpu_seconds(kernel_after)-cpu_seconds(kernel_before)
        <<",\"samples_seconds\":[";
    for(std::size_t i=0;i<samples.size();++i) {if(i) std::cout<<',';std::cout<<samples[i];}std::cout<<"]}\n";
}catch(const std::exception& e) {std::cerr<<e.what()<<'\n';return 1;}}
