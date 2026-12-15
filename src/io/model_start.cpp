#include "aioi/detail/model_start.hpp"
#include "aioi/error.hpp"
#include <bit>
#include <cmath>
#include <iomanip>
#include <limits>
#include <numeric>
#include <sstream>

namespace aioi::detail {
void check_transfer_model(const Model& model) {
    if((model.base!="GTR" && model.base!="LG") || model.invariant || !model.frequencies.empty() ||
       (model.asrv!="gamma" && model.asrv!="free-rate") || model.categories<2)
        unsupported("Model transfer supports GTR and LG with +Gk or +Rk (k >= 2)");
}

namespace {
std::vector<double> fields(std::string_view& input,std::size_t count,bool optional_last=false) {
    const auto end=input.find('}');
    if(!input.starts_with('{') || end==std::string_view::npos)
        invalid("Expected a braced initial-model parameter list");
    auto list=input.substr(1,end-1);
    input.remove_prefix(end+1);
    std::vector<double> result;
    for(;;) {
        const auto comma=list.find(',');
        const auto field=list.substr(0,comma);
        if(result.size()==count || field.empty() || field.find_first_not_of("0123456789E+-.")!=std::string_view::npos)
            invalid("Invalid initial-model parameter list");
        const auto value=parse_number(field,"initial-model");
        if(value<=0) invalid("Initial-model parameters must be positive");
        result.push_back(value);
        if(comma==std::string_view::npos) break;
        list.remove_prefix(comma+1);
    }
    if(optional_last && result.size()+1==count) result.push_back(1.);
    if(result.size()!=count) invalid("Wrong initial-model parameter count");
    return result;
}
}

SubstitutionParameters parse_model_start(std::string_view text,const Model& model,const Alignment& alignment) {
    check_transfer_model(model);
    if((model.base=="GTR" && alignment.datatype!=Datatype::dna) ||
       (model.base=="LG" && alignment.datatype!=Datatype::aa))
        invalid("Initial model does not match the alignment datatype");
    std::string upper(text);
    for(char& c:upper) if(c>='a' && c<='z') c=static_cast<char>(c-'a'+'A');
    std::string_view input(upper);
    if(!input.starts_with(model.base)) invalid("Initial model does not match the requested substitution model");
    input.remove_prefix(model.base.size());
    SubstitutionParameters start;
    if(model.base=="GTR") {
        start.exchangeabilities=fields(input,6,true);
        const double gt=start.exchangeabilities.back();
        for(double& x:start.exchangeabilities) {
            x/=gt;
            if(!(x>=1e-4 && x<=1e4)) invalid("Initial GTR exchangeabilities relative to GT must be within [0.0001,10000]");
        }
        if(input.starts_with("+F")) {
            input.remove_prefix(2);
            if(input.starts_with('{')) fields(input,4);
        }
        // GeneGalleon/NWKIT do not transfer AliSim frequencies. Count only
        // unambiguous bases, with a half count for absent states.
        auto& freq=start.frequencies;
        freq.assign(4,0.);
        for(const auto& [name,row]:alignment.masks)
            for(auto mask:row) if(std::has_single_bit(mask)) ++freq[static_cast<std::size_t>(std::countr_zero(mask))];
        for(double& x:freq) if(x==0) x=.5;
        const double sum=std::accumulate(freq.begin(),freq.end(),0.);
        for(double& x:freq) x/=sum;
    }
    const bool gamma=model.asrv=="gamma";
    const std::string suffix=std::string(gamma?"+G":"+R")+std::to_string(model.categories);
    if(!input.starts_with(suffix)) invalid("Initial model must match "+suffix);
    input.remove_prefix(suffix.size());
    if(gamma) {
        start.gamma_shape=fields(input,1).front();
        if(start.gamma_shape<.01 || start.gamma_shape>100) invalid("Initial gamma shape must be within [0.01,100]");
    } else {
        const auto pairs=fields(input,2*static_cast<std::size_t>(model.categories));
        for(std::size_t i=0;i<pairs.size();i+=2) {
            start.free_rate_weights.push_back(pairs[i]);
            start.free_rate_rates.push_back(pairs[i+1]);
        }
    }
    if(!input.empty()) invalid("Unexpected data after initial model");
    return start;
}

std::optional<std::string> format_model_start(const Model& model,const SubstitutionParameters& p,const Substitution& fitted) {
    check_transfer_model(model);
    std::ostringstream out;
    out<<std::setprecision(std::numeric_limits<double>::max_digits10)<<model.base;
    if(model.base=="GTR") {
        for(std::size_t i=0;i<5;++i) out<<(i?",":"{")<<p.exchangeabilities[i]/p.exchangeabilities.back();
        out<<"}+F";
    }
    if(model.asrv=="gamma") out<<"+G"<<model.categories<<"{"<<p.gamma_shape;
    else {
        out<<"+R"<<model.categories;
        for(std::size_t i=0;i<fitted.rates.size();++i) {
            if(fitted.rates[i]==0) return std::nullopt;
            out<<(i?",":"{")<<fitted.weights[i]<<","<<fitted.rates[i];
        }
    }
    out<<"}\n";
    return out.str();
}
}
