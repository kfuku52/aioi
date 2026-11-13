#include "aioi/input.hpp"
#include "aioi/json.hpp"
#include <bit>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <limits>
#include <locale>
#include <random>

class Punctuation : public std::numpunct<char> {
    char do_decimal_point() const override {return ',';}
    char do_thousands_sep() const override {return '.';}
    std::string do_grouping() const override {return "\3";}
};
int main(int argc,char** argv) {
    if(argc!=3) return 2;
    const std::string mode=argv[1];
    if(mode=="grouped") std::locale::global(std::locale(std::locale::classic(),new Punctuation));
    if(mode=="classic"||mode=="grouped") {
        bool check=std::string_view(argv[2])=="check";
        std::size_t errors=0;
        auto emit=[&](double x) {
            if(!std::isfinite(x)) return;
            auto number=aioi::Json(x).dump();
            if(check && std::bit_cast<std::uint64_t>(aioi::parse_json(number).number())!=std::bit_cast<std::uint64_t>(x)) ++errors;
            std::cout<<number<<'\n';
        };
        emit(0);emit(-0.);emit(std::numeric_limits<double>::denorm_min());emit(std::numeric_limits<double>::min());
        emit(std::numeric_limits<double>::max());emit(std::numeric_limits<double>::lowest());
        for(int exponent=-323;exponent<=308;++exponent) {
            double x=std::pow(10.,exponent);
            emit(x);emit(std::nextafter(x,0.));emit(std::nextafter(x,std::numeric_limits<double>::infinity()));emit(-x);
        }
        std::mt19937_64 random(1958721);
        for(int i=0;i<250000;++i) emit(std::bit_cast<double>(random()));
        return errors?4:0;
    }
    const auto tree=aioi::parse_json(aioi::read_text(argv[1]));
    const auto rounds=std::stoul(argv[2]);
    for(std::size_t i=0;i<rounds;++i) std::cout<<tree.dump()<<'\n';
}
