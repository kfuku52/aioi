#include "aioi/likelihood.hpp"
#include <fstream>
#include <sstream>
#include <random>
#include <filesystem>
#include <iostream>
#include <functional>
#include <map>
std::string read(const std::filesystem::path& p) {std::ifstream f(p);if(!f)throw std::runtime_error("input");std::ostringstream s;s<<f.rdbuf();return s.str();}
int main(int argc,char** argv) {try {
 if(argc!=2 && argc!=4)throw std::runtime_error("expected output directory");const std::filesystem::path p=argv[1];
 if(std::filesystem::exists(p/"alignment.fasta"))throw std::runtime_error("refuse overwrite");
 auto t=aioi::parse_newick(read(p/"gene.nwk"),false);const unsigned sites=argc==4?static_cast<unsigned>(std::stoul(argv[2])):256;std::mt19937 rng(argc==4?static_cast<unsigned>(std::stoul(argv[3])):2026102302);
 auto draw=[&](const double* prob,unsigned count) {double u=(double(rng())+.5)/4294967296.;double c=0;for(unsigned j=0;j<count;++j){c+=prob[j];if(u<c)return j;}return count-1;};
 aioi::SubstitutionParameters params;params.gamma_shape=.45;params.invariant_fraction=.3;
 auto s=aioi::make_substitution(aioi::parse_model("LG+G4+I",aioi::Datatype::aa),aioi::Datatype::aa,params);
 std::vector<unsigned> cats(sites);for(auto& c:cats)c=draw(s.weights.data(),s.weights.size());
 std::vector<std::vector<unsigned>> states(t.nodes.size(),std::vector<unsigned>(sites));for(auto& v:states[t.root])v=draw(s.frequencies.data(),20);
 std::map<double,std::vector<double>> matrices;
 std::vector<aioi::NodeId> pending{t.root};while(!pending.empty()) {auto id=pending.back();pending.pop_back();for(auto child:t.nodes[id].children) {
  for(unsigned j=0;j<sites;++j) {const double length=t.nodes[child].length.value()*s.rates[cats[j]];auto it=matrices.find(length);if(it==matrices.end())it=matrices.emplace(length,s.transition(length)).first;states[child][j]=draw(it->second.data()+20*states[id][j],20);}
  pending.push_back(child);
 }}
 std::ofstream f(p/"alignment.fasta");const std::string alphabet="ARNDCQEGHILKMFPSTWYV";unsigned leaves=0;
 for(std::size_t i=0;i<t.nodes.size();++i)if(t.nodes[i].leaf()) {++leaves;f<<'>'<<t.nodes[i].label<<'\n';for(auto c:states[i])f<<alphabet[c];f<<'\n';}
 if(!f)throw std::runtime_error("write");std::cout<<"simulated "<<leaves<<" leaves, "<<sites<<" sites, LG+G4+I shape0.45 invariant0.3 seed"<<(argc==4?argv[3]:"2026102302")<<"\n";
} catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
