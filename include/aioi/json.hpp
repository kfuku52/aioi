#pragma once
#include <map>
#include <string>
#include <string_view>
#include <variant>
#include <vector>
namespace aioi {
struct Json {
 using Object=std::map<std::string,Json>;using Array=std::vector<Json>;
 std::variant<std::nullptr_t,bool,double,std::string,Array,Object> value=nullptr;
 Json()=default;template<class T>Json(T x):value(std::move(x)){}
 const Json& at(const std::string&)const;bool contains(const std::string&)const;
 const Object& object()const;const Array& array()const;const std::string& string()const;double number()const;bool boolean()const;bool null()const;
 std::string dump()const;
};
Json parse_json(const std::string&);
namespace detail {
// Also recorded by best-effort sampling when a retained feature is too large.
inline constexpr char json_size_error[]="JSON exceeds 32 MiB ceiling";
// Count opening containers and separators outside strings before parsing.
std::size_t json_delimiters(std::string_view);
}
}
