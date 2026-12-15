#include "aioi/detail/model_start.hpp"
#include "aioi/error.hpp"
#include <cmath>
#include <stdexcept>

using namespace aioi;

void require(bool condition) {
    if(!condition) throw std::runtime_error("model transfer mismatch");
}

int main() {
    const Alignment dna{Datatype::dna,6,6,{{"a",{1,2,2,4,8,15}}}};
    const auto gtr=parse_model("GTR+R2",dna.datatype);
    auto p=detail::parse_model_start("gtr{2,4,6,8,10,2}+f{1,1,1,1}+r2{1,4,3,2}",gtr,dna);
    require(p.exchangeabilities==std::vector<double>({1,2,3,4,5,1}));
    require(p.frequencies==std::vector<double>({.2,.4,.2,.2}));
    const auto fitted=make_substitution(gtr,dna.datatype,p);
    require(fitted.weights==std::vector<double>({.75,.25}));
    require(fitted.rates==std::vector<double>({.8,1.6}));
    auto line=detail::format_model_start(gtr,p,fitted).value();
    require(line.starts_with("GTR{1,2,3,4,5}+F+R2{") && line.back()=='\n');
    line.pop_back();
    const auto roundtrip=detail::parse_model_start(line,gtr,dna);
    require(roundtrip.free_rate_weights==fitted.weights && roundtrip.free_rate_rates==fitted.rates);
    p.free_rate_rates[0]=0;
    require(!detail::format_model_start(gtr,p,make_substitution(gtr,dna.datatype,p)));
    const auto lg=parse_model("LG+G6",Datatype::aa);
    const auto gamma=detail::parse_model_start("LG+G6{+5e-1}",lg,Alignment{Datatype::aa,0,0,{}});
    require(detail::format_model_start(lg,gamma,make_substitution(lg,Datatype::aa,gamma))=="LG+G6{0.5}\n");
    for(const auto* text:{"LG+R2{1,1,1,1}","GTR{1,2,3,4}+R2{1,1,1,1}",
                         "GTR{1,2,3,4,5}+G2{1}","GTR{1,2,3,4,5}+R3{1,1,1,1,1,1}",
                         "GTR{1,2,3,4,5}+F{1,1,1}+R2{1,1,1,1}","GTR{1,2,3,4,5}+R2{1,1,1,1}x",
                         "GTR{1,2,3,4,5}+R2{1,2,3}","GTR{1,2,3,4,5}+R2{1,2,3,0}",
                         "GTR{1,2,3,4,5}+R2{1,2,3,1e999}","GTR{1,2,3,4,5}+R2{1,2,3,NaN}",
                         "GTR{1,2,3,4,5}+R2{1, 2,3,4}","GTR{1,2,3,4,5}+R2{1,2,3,-4}"}) {
        try { detail::parse_model_start(text,gtr,dna); }
        catch(const Error& e) { require(e.code()==ExitCode::input);continue; }
        throw std::runtime_error(text);
    }
}
