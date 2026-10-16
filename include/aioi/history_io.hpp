#pragma once
#include "aioi/history.hpp"
#include "aioi/json.hpp"
#include <filesystem>
namespace aioi {
Json fixed_history_state(const Tree&,const Tree&,const QualityResult&,const std::map<std::string,std::string>&,DtlParameters,const std::string&,bool,double,const std::string&,double,const std::string& species_units);
int restore_history(int argc,char** argv);
}
