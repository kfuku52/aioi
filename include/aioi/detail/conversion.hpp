#pragma once
#include "aioi/json.hpp"
#include "aioi/likelihood.hpp"

namespace aioi::detail {
// Conditional on the returned rooted gene tree and fitted model. The
// conversion process acts on DNA emissions and leaves copy counts unchanged.
Json recurrent_conversion_profile(const Tree&,const Tree& species,const Alignment&,const Substitution&,
                        const std::map<std::string,std::string>& mapping,
                        double log_sequence,double mean_length,double distance);
Json ancestral_conversion_profile(const Tree&,const Tree& species,const Alignment&,const Substitution&,
                        const std::map<std::string,std::string>& mapping,
                        double log_sequence,double mean_length,double distance);
double terminal_log_ratio(const Tree&,const Alignment&,const Substitution&,
                          const std::map<std::string,std::string>& mapping,
                          double log_sequence,double mean_length,double distance);
Json conversion_profile(const Tree&,const Alignment&,const Substitution&,
                        const std::map<std::string,std::string>& mapping,
                        double log_sequence,double log_reconciliation,
                        double mean_length,double distance);
}
