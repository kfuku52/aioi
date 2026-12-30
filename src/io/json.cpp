#include "aioi/json.hpp"
#include "aioi/input.hpp"
#include "aioi/error.hpp"
#include <array>
#include <charconv>
#include <cmath>
#include <limits>
namespace aioi {
std::size_t detail::json_delimiters(std::string_view text) {
    std::size_t count=0;
    bool quoted=false,escaped=false;
    for(char c:text) {
        if(escaped) escaped=false;
        else if(quoted && c=='\\') escaped=true;
        else if(c=='"') quoted=!quoted;
        else if(!quoted && (c=='[' || c=='{' || c==',')) ++count;
    }
    return count; // At most one per input byte.
}

const Json::Object& Json::object()const{if(auto p=std::get_if<Object>(&value))return *p;invalid("Expected JSON object");}
const Json::Array& Json::array()const{if(auto p=std::get_if<Array>(&value))return *p;invalid("Expected JSON array");}
const std::string& Json::string()const{if(auto p=std::get_if<std::string>(&value))return *p;invalid("Expected JSON string");}
double Json::number()const{if(auto p=std::get_if<double>(&value))return *p;invalid("Expected JSON number");}
bool Json::boolean()const{if(auto p=std::get_if<bool>(&value))return *p;invalid("Expected JSON boolean");}
bool Json::null()const{return std::holds_alternative<std::nullptr_t>(value);}
const Json& Json::at(const std::string& key)const{auto found=object().find(key);if(found==object().end())invalid("Missing JSON field: "+key);return found->second;}
bool Json::contains(const std::string& key)const{return object().contains(key);}
std::string Json::dump()const{if(null())return "null";if(auto p=std::get_if<bool>(&value))return *p?"true":"false";
 if(auto p=std::get_if<double>(&value)) {
  if(!std::isfinite(*p))throw Error(ExitCode::numerical,"Cannot serialize a nonfinite JSON number");
  std::array<char,32> buffer;
  const auto [end,error]=std::to_chars(buffer.data(),buffer.data()+buffer.size(),*p,
      std::chars_format::general,std::numeric_limits<double>::max_digits10);
  if(error!=std::errc{}) throw Error(ExitCode::numerical,"Cannot serialize JSON number");
  return {buffer.data(),end};
 }
 if(auto p=std::get_if<std::string>(&value))return json_string(*p);std::string out;if(auto p=std::get_if<Array>(&value)){out="[";for(const auto& item:*p){if(out.size()>1)out+=",";out+=item.dump();}return out+"]";}out="{";for(const auto& [key,item]:object()){if(out.size()>1)out+=",";out+=json_string(key)+":"+item.dump();}return out+"}";}
namespace {
struct Reader{const std::string& text;std::size_t pos=0;
 void ws(){while(pos<text.size()&&(text[pos]==' '||text[pos]=='\n'||text[pos]=='\r'||text[pos]=='\t'))++pos;}
 char get(){if(pos==text.size())invalid("Truncated JSON");return text[pos++];}
 unsigned hex(){unsigned x=0;for(unsigned i=0;i<4;++i){char c=get();x*=16;if(c>='0'&&c<='9')x+=static_cast<unsigned>(c-'0');else if(c>='a'&&c<='f')x+=static_cast<unsigned>(c-'a'+10);else if(c>='A'&&c<='F')x+=static_cast<unsigned>(c-'A'+10);else invalid("Invalid JSON unicode escape");}return x;}
 static void utf8(std::string& s,unsigned c){if(c<128)s+=static_cast<char>(c);else if(c<2048){s+=static_cast<char>(192|(c>>6));s+=static_cast<char>(128|(c&63));}else if(c<65536){s+=static_cast<char>(224|(c>>12));s+=static_cast<char>(128|((c>>6)&63));s+=static_cast<char>(128|(c&63));}else{s+=static_cast<char>(240|(c>>18));s+=static_cast<char>(128|((c>>12)&63));s+=static_cast<char>(128|((c>>6)&63));s+=static_cast<char>(128|(c&63));}}
 std::string str(){if(get()!='"')invalid("Expected JSON string");std::string out;while(true){char c=get();if(c=='"')return out;if(static_cast<unsigned char>(c)<32)invalid("JSON control character");if(c!='\\'){out+=c;continue;}c=get();switch(c){case '"':case '\\':case '/':out+=c;break;case 'b':out+='\b';break;case 'f':out+='\f';break;case 'n':out+='\n';break;case 'r':out+='\r';break;case 't':out+='\t';break;case 'u':{unsigned u=hex();if(u>=0xd800&&u<=0xdbff){if(get()!='\\'||get()!='u')invalid("Unpaired JSON surrogate");unsigned low=hex();if(low<0xdc00||low>0xdfff)invalid("Invalid JSON surrogate pair");u=0x10000+((u-0xd800)<<10)+(low-0xdc00);}else if(u>=0xdc00&&u<=0xdfff)invalid("Unpaired JSON surrogate");utf8(out,u);break;}default:invalid("Invalid JSON escape");}}}
 Json read(unsigned depth=0){if(depth>128)throw Error(ExitCode::resource,"JSON exceeds depth ceiling");ws();if(pos==text.size())invalid("Empty JSON");char c=text[pos];
  if(c=='"')return Json(str());
  if(c=='{'||c=='['){++pos;bool obj=c=='{';Json::Object o;Json::Array a;ws();if(pos<text.size()&&text[pos]==(obj?'}':']')){++pos;return obj?Json(o):Json(a);}while(true){ws();std::string key;if(obj){key=str();ws();if(get()!=':')invalid("Missing JSON colon");}auto v=read(depth+1);if(obj){if(!o.emplace(key,std::move(v)).second)invalid("Duplicate JSON key: "+key);}else a.push_back(std::move(v));ws();c=get();if(c==(obj?'}':']'))break;if(c!=',')invalid("Invalid JSON delimiter");}return obj?Json(o):Json(a);}
  if(c=='t'&&text.compare(pos,4,"true")==0){pos+=4;return Json(true);}
  if(c=='f'&&text.compare(pos,5,"false")==0){pos+=5;return Json(false);}
  if(c=='n'&&text.compare(pos,4,"null")==0){pos+=4;return Json();}
  auto start=pos;if(text[pos]=='-')++pos;if(pos==text.size())invalid("Invalid JSON number");if(text[pos]=='0')++pos;else{if(text[pos]<'1'||text[pos]>'9')invalid("Invalid JSON token");while(pos<text.size()&&text[pos]>='0'&&text[pos]<='9')++pos;}
  auto digits=[&](){auto begin=pos;while(pos<text.size()&&text[pos]>='0'&&text[pos]<='9')++pos;if(begin==pos)invalid("Invalid JSON number digits");};
  if(pos<text.size()&&text[pos]=='.'){++pos;digits();}if(pos<text.size()&&(text[pos]=='e'||text[pos]=='E')){++pos;if(pos<text.size()&&(text[pos]=='+'||text[pos]=='-'))++pos;digits();}
  double result=0;auto conversion=std::from_chars(text.data()+start,text.data()+pos,result);if(conversion.ec!=std::errc{}||!std::isfinite(result))invalid("Nonfinite/unrepresentable JSON number");return Json(result);
 }
};
}
Json parse_json(const std::string& text){
 if(text.size()>32*1024*1024)throw Error(ExitCode::resource,detail::json_size_error);
 for(std::size_t i=0;i<text.size();){unsigned char lead=static_cast<unsigned char>(text[i++]);if(lead<128)continue;unsigned count=0,code=0,minimum=0;if(lead>=0xc2&&lead<=0xdf){count=1;code=lead&31;minimum=128;}else if(lead>=0xe0&&lead<=0xef){count=2;code=lead&15;minimum=2048;}else if(lead>=0xf0&&lead<=0xf4){count=3;code=lead&7;minimum=65536;}else invalid("Invalid UTF-8 JSON");for(unsigned k=0;k<count;++k){if(i==text.size())invalid("Truncated UTF-8 JSON");unsigned char c=static_cast<unsigned char>(text[i++]);if((c&0xc0)!=0x80)invalid("Invalid UTF-8 continuation");code=(code<<6)|(c&63);}if(code<minimum||code>0x10ffff||(code>=0xd800&&code<=0xdfff))invalid("Invalid UTF-8 code point");}
Reader r{text};auto value=r.read();r.ws();if(r.pos!=text.size())invalid("Trailing JSON content");return value;}
}
