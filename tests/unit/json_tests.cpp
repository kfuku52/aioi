#include "aioi/json.hpp"
#include "aioi/error.hpp"
#include <iostream>
int main()try{for(auto text:{"{}","[]","true","false","null","-0.3e+2","{\"x\":[null,true,1,\"\\u65e5\\ud83d\\ude00\"]}"}){auto v=aioi::parse_json(text);if(aioi::parse_json(v.dump()).dump()!=v.dump())return 1;}
 for(auto text:{"{\"x\":1,\"x\":2}","{\"x\":1,}","[1,]","NaN","1e999","01","+1",".1","\"\\ud800\"","\"\\udfff\"","true false","{\"x\":}","\"\n\"","\"\xff\""}){try{aioi::parse_json(text);return 1;}catch(const aioi::Error& e){if(e.code()!=aioi::ExitCode::input)return 1;}}
 std::cout<<"Strict JSON transport roundtrip/rejection passed\n";return 0;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}
