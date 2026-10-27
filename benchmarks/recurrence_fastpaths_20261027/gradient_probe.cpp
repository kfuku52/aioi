#include "aioi/reconciliation.hpp"
#include <iomanip>
#include <iostream>
int main(){using namespace aioi;const auto s=parse_newick("((A,B),(C,D));",true),g=parse_newick("(((a,c),e),(b,d));",false);
 const std::map<std::string,std::string> m{{"a","A"},{"b","B"},{"c","C"},{"d","D"},{"e","A"}};
 for(double rho:{1.,.7}){QualityResult q;for(const auto& x:s.leaf_labels())q.species[x].detection=rho;UndatedDtl model(s,q,m,{.02,0,.3});
  const auto grad=model.evaluate_gradient(g,.37,true);const double f0=model.evaluate(g,.37).log_likelihood;std::cout<<std::setprecision(17)<<"rho="<<rho<<" analytic="<<grad.gradient[1]<<'\n';
  for(double h:{1e-3,1e-4,1e-5,1e-6,1e-7,1e-8}){auto one=model.with_parameters({.02,h,.3}),two=model.with_parameters({.02,2*h,.3});const auto f1=one->evaluate(g,.37).log_likelihood,f2=two->evaluate(g,.37).log_likelihood;
   std::cout<<"h="<<h<<" first="<<(f1-f0)/h<<" second="<<(-3*f0+4*f1-f2)/(2*h)<<'\n';}
 }}
