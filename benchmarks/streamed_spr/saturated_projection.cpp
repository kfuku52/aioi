// Development probe. Link against each Release aioi_core. The independent
// matrix census and ordered score digest are outside the timed interval.
#include "clade_joint.hpp"
#include "saturated_projection.hpp"
#include "spr_clade.hpp"
#include "aioi/memory.hpp"
#include <charconv>
#include <iomanip>
#include <iostream>
#include <sstream>

namespace {
using namespace joint_probe;
using namespace aioi::detail;
using Matrix=std::array<double,16>;

Matrix transposed(const Substitution& model,double distance) {
    const auto p=model.transition(distance);
    Matrix result;
    for(unsigned i=0;i<4;++i) for(unsigned j=0;j<4;++j) result[4*j+i]=p[4*i+j];
    return result;
}

bool identical_rows(const Matrix& m) {
    for(unsigned j=0;j<4;++j) for(unsigned i=1;i<4;++i)
        if(!same(m[4*j],m[4*j+i])) return false;
    return true;
}

Substitution fitted(SubstitutionParameters p) {
    // Same common scale and native normalization as high_rate.cpp.
    p.exchangeabilities={.6966250100239938,2.4981597364781081,.85121753300037262,
                         1.042449983557403,1.7933119971357883,1.0000000000079747};
    return make_substitution(parse_model("GTR+R4",Datatype::dna),Datatype::dna,p);
}

void self_test() {
    SubstitutionParameters p;
    p.frequencies={.28977926438657053,.19113279020713636,.23997930212147636,.2791086432848166};
    const auto model=fitted(p);
    const auto full=transposed(model,500.),half=transposed(model,250.);
    check(shared_dna_projection(full,half),"Expected a plateau");
    check(!shared_dna_projection(transposed(model,13.),transposed(model,6.5)),"Near plateau admitted");
    check(!shared_dna_projection(transposed(model,0.),transposed(model,0.)),"Identity admitted");
    for(unsigned i=0;i<16;++i) {
        auto near=half;
        near[i]=std::nextafter(near[i],1.);
        check(!shared_dna_projection(full,near),"One-ulp change missed");
    }
    // Parent-major reference. Include signed zeros and rescaling boundaries.
    const auto dense=model.transition(250.);
    for(unsigned mask=0;mask<16;++mask)
        for(double scale:{-0.,0.,std::numeric_limits<double>::denorm_min(),
                          std::nextafter(1.e-65,0.),1.e-65,std::nextafter(1.e-65,1.),1.}) {
            double row[4]{};
            for(unsigned j=0;j<4;++j) if(mask&(1u<<j)) row[j]=scale;
            for(unsigned i=0;i<4;++i) {
                double a=dense[4*i]*row[0],b=full[i]*row[0];
                for(unsigned j=1;j<4;++j) {
                    a+=dense[4*i+j]*row[j];
                    b+=full[4*j+i]*row[j];
                }
                check(same(a,positive_zero_row(row)?row[i]:b),"Projection mismatch");
            }
        }
    std::cout<<"violations=0\n";
}

void census(const Tree& tree,const Substitution& model,bool fused) {
    std::array<size_t,4> paired{},rows{},halves{};
    size_t edges=0;
    for(const auto& node:tree.nodes) {
        if(!node.parent || (fused && *node.parent==tree.root)) continue;
        ++edges;
        double length=node.length.value_or(.1);
        if(fused) length+=tree.nodes[*node.parent].length.value_or(.1);
        for(unsigned k=0;k<4;++k) {
            const auto full=transposed(model,length*model.rates[k]);
            const auto half=transposed(model,(length*.5)*model.rates[k]);
            paired[k]+=shared_dna_projection(full,half);
            rows[k]+=identical_rows(full);
            halves[k]+=identical_rows(half);
        }
    }
    for(unsigned k=0;k<4;++k)
        std::cout<<"fused="<<fused<<" edges="<<edges<<" category="<<k+1<<" full_rows="<<rows[k]
                 <<" half_rows="<<halves[k]<<" paired="<<paired[k]<<'\n';
}

void panel(const Tree& tree,const Substitution& model,const Patterns& patterns,size_t count) {
    SprCandidates cursor(tree);
    std::vector<SprMove> moves;
    check(cursor.unrestricted_size().value()==399526802 && count && count<=1024+320000 &&
          SprClade::append(cursor,moves,count),"Invalid X1 B prefix");
    CpuBudget clock({},process_cpu_seconds,2400.);
    double prep,prep_cpu;
    std::vector<double> scores;
    {
        SprSequenceLikelihood workspace(tree,patterns,model,0,8);
        prep=clock.wall_elapsed();
        prep_cpu=clock.elapsed();
        scores=workspace.score_selected(moves).value();
    }
    const auto wall=clock.wall_elapsed(),cpu=clock.elapsed();
    clock.finish_search();
    const auto peak=process_peak_bytes();
    check(scores.size()==count,"Short score vector");
    Digest d;
    for(size_t i=0;i<count;++i) {
        check(std::isfinite(scores[i]),"Nonfinite midpoint");
        d.word(moves[i].pruned);
        d.word(moves[i].target);
        d.number(scores[i]);
    }
    std::cout<<std::setprecision(17)<<"patterns="<<patterns.masks.size()<<" count="<<count
             <<" prep="<<prep<<" prep_cpu="<<prep_cpu<<" wall="<<wall<<" cpu="<<cpu
             <<" peak="<<peak<<" digest="<<d.finish()<<" violations=0\n";
}
}

int main(int argc,char** argv) try {
    if(argc==2 && std::string_view(argv[1])=="--self-test") {
        self_test();
        return 0;
    }
    check(argc==4,"Expected DIR STATE census|COUNT");
    std::istringstream in(read_text(argv[2]));
    std::string status,nwk;
    std::getline(in,status);
    std::getline(in,nwk);
    SubstitutionParameters p;
    for(auto& x:p.frequencies) in>>x;
    auto model=fitted(p);
    std::vector<double> q(16);
    for(auto* v:{&q,&model.rates,&model.weights}) for(auto& x:*v) in>>x;
    check(in && status.starts_with("root_scan 10 ") && q==model.q &&
          model.rates.back()==5197.9006925189688,"Wrong fitted state");
    const auto tree=parse_newick(nwk,false);
    const std::string_view arg=argv[3];
    if(arg=="census") {
        census(tree,model,false);
        census(tree,model,true);
        model.rates={.14820763201446555,.4483963152962584,1.308584851521291,3.5509692814022684};
        model.weights={.3387205763312944,.28182823445599237,.23367591484876238,.1457752743639509};
        std::cout<<"control\n";
        census(tree,model,false);
    } else {
        size_t count=0;
        const auto [end,ec]=std::from_chars(arg.data(),arg.data()+arg.size(),count);
        check(ec==std::errc{} && end==arg.data()+arg.size(),"Invalid count");
        const auto data=parse_fasta(read_text(std::string(argv[1])+"/alignment.fa"),"dna");
        check(data.sites==1536 && data.masks.size()==10000,"Wrong X1 B alignment");
        panel(tree,model,compress_patterns(data),count);
    }
    return 0;
} catch(const std::exception& e) {
    std::cerr<<e.what()<<'\n';
    return 1;
}
