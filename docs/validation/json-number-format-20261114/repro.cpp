#include "aioi/json.hpp"
#include "aioi/error.hpp"
#include <iostream>
#include <locale>
class Punctuation final : public std::numpunct<char> {
    char do_decimal_point() const override {return ',';}
    char do_thousands_sep() const override {return '.';}
    std::string do_grouping() const override {return "\3";}
};
int main() {
    const aioi::Json value(aioi::Json::Array{aioi::Json(1234.125),aioi::Json(.125)});
    std::cout<<value.dump()<<'\n';
    std::locale::global(std::locale(std::locale::classic(),new Punctuation));
    std::cout<<value.dump()<<'\n';
    try {std::cout<<aioi::parse_json(value.dump()).array().size()<<'\n';}
    catch(const aioi::Error& e) {std::cout<<e.what()<<'\n';}
}
