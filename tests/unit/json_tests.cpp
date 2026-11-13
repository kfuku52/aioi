#include "aioi/json.hpp"
#include "aioi/error.hpp"
#include <iostream>
#include <limits>
#include <locale>
namespace {
class NumericPunctuation : public std::numpunct<char> {
    char do_decimal_point() const override {return ',';}
    char do_thousands_sep() const override {return '.';}
    std::string do_grouping() const override {return "\3";}
};
struct RestoreLocale {
    std::locale previous;
    ~RestoreLocale() {std::locale::global(previous);}
};
}
int main()try{for(auto text:{"{}","[]","true","false","null","-0.3e+2","{\"x\":[null,true,1,\"\\u65e5\\ud83d\\ude00\"]}"}){auto v=aioi::parse_json(text);if(aioi::parse_json(v.dump()).dump()!=v.dump())return 1;}
 for(auto text:{"{\"x\":1,\"x\":2}","{\"x\":1,}","[1,]","NaN","1e999","01","+1",".1","\"\\ud800\"","\"\\udfff\"","true false","{\"x\":}","\"\n\"","\"\xff\""}){try{aioi::parse_json(text);return 1;}catch(const aioi::Error& e){if(e.code()!=aioi::ExitCode::input)return 1;}}
 for(double x:{std::numeric_limits<double>::infinity(),std::numeric_limits<double>::quiet_NaN()}){try{aioi::Json(x).dump();return 1;}catch(const aioi::Error& e){if(e.code()!=aioi::ExitCode::numerical)return 1;}}
 {
    const RestoreLocale locale{std::locale::global(std::locale(std::locale::classic(),new NumericPunctuation))};
    const std::string input="[1234.125,0.125,-0]";
    if(aioi::parse_json(input).dump()!=input) return 1;
 }
 try{aioi::parse_json(std::string(32*1024*1024+1,'x'));return 1;}catch(const aioi::Error& e){if(e.code()!=aioi::ExitCode::resource)return 1;}
 std::cout<<"Strict JSON transport roundtrip/rejection passed\n";return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
