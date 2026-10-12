// Independent event-only count simulation for validating diagnostic PGF.
#include "aioi/input.hpp"
#include <iostream>
#include <random>
#include <functional>
#include <map>
int main(int argc,char** argv) {
 if(argc!=3) return 2;const auto s=aioi::parse_newick(aioi::read_text(argv[1]),true);const auto n=s.nodes.size();std::vector<std::vector<std::size_t>> recipients(n);
 auto ancestor=[&](std::size_t a,std::size_t b) {while(s.nodes[b].parent) {b=*s.nodes[b].parent;if(a==b) return true;}return false;};
 for(std::size_t i=0;i<n;++i) for(std::size_t j=0;j<n;++j) if(i!=j&&!ancestor(i,j)&&!ancestor(j,i)) recipients[i].push_back(j);
 std::mt19937_64 rng(20261072);std::uniform_real_distribution<double> uniform(0,1);std::map<unsigned,unsigned> counts;const unsigned draws=std::stoul(argv[2]);
 std::function<unsigned(std::size_t)> sample=[&](std::size_t i) {
  const double transfer=recipients[i].empty()?0:.06,den=1+.12+transfer+.2,u=uniform(rng)*den;
  if(u<1) {const auto& c=s.nodes[i].children;return c.empty()?1U:sample(c[0])+sample(c[1]);}
  if(u<1+.12) return sample(i)+sample(i);
  if(u<1+.12+transfer) {const auto j=recipients[i][std::uniform_int_distribution<std::size_t>(0,recipients[i].size()-1)(rng)];return sample(i)+sample(j);}
  return 0U;
 };
 for(unsigned d=0;d<draws;++d) ++counts[sample(std::uniform_int_distribution<std::size_t>(0,n-1)(rng))];
 std::cout<<"{\"draws\":"<<draws<<",\"counts\":{";bool comma=false;for(auto [k,v]:counts) {if(comma) std::cout<<',';comma=true;std::cout<<'"'<<k<<"\":"<<v;}std::cout<<"}}\n";
}
