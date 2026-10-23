// Development-only fixed operation replay: identical input/model/edit schedule.
#include "aioi/likelihood.hpp"
#include <filesystem>
#include <fstream>
#include <sstream>
#include <iostream>
#include <iomanip>
#include <chrono>
#include <cmath>
#include <memory>
#include <type_traits>
template<class Likelihood>
std::unique_ptr<Likelihood> branch_workspace(const aioi::Alignment& alignment,const aioi::Substitution& model) {
 if constexpr(std::is_constructible_v<Likelihood,const aioi::Alignment&,aioi::Substitution,bool,bool>)
  return std::make_unique<Likelihood>(alignment,model,true,true);
 else return std::make_unique<Likelihood>(alignment,model);
}
std::string read(const std::filesystem::path& p){std::ifstream f(p);if(!f)throw std::runtime_error("input");std::ostringstream s;s<<f.rdbuf();return s.str();}
int main(int argc,char** argv){try{
 if(argc!=4)throw std::runtime_error("data datatype model");std::filesystem::path data=argv[1];const bool aa=std::string(argv[2])=="aa";auto dt=aa?aioi::Datatype::aa:aioi::Datatype::dna;
 auto frozen=aioi::parse_newick(read(data/"gene.nwk"),false);auto alignment=aioi::parse_fasta(read(data/"alignment.fasta"),argv[2]);aioi::SubstitutionParameters parameters;parameters.gamma_shape=.45;parameters.invariant_fraction=.3;
 auto substitution=aioi::make_substitution(aioi::parse_model(argv[3],dt),dt,parameters);auto likelihood=branch_workspace<aioi::SequenceLikelihood>(alignment,substitution);auto ids=aioi::postorder(frozen);ids.pop_back();
 std::cout<<std::setprecision(17)<<"{\"backend\":\""<<likelihood->backend()<<"\",\"rounds\":[";
 for(int rep=-1;rep<3;++rep){auto tree=frozen;likelihood->release_workspace();std::vector<std::array<double,5>> results;const auto start=std::chrono::steady_clock::now();
  for(unsigned step=0;step<16;++step){const auto edge=ids[(step*ids.size())/16];tree.nodes[edge].length=.02+.017*(step%7);const double score=likelihood->evaluate(tree);auto profile=likelihood->edge_likelihood(tree,edge);const double check=profile.evaluate(*tree.nodes[edge].length);auto derivatives=profile.derivatives(*tree.nodes[edge].length);if(!std::isfinite(score)||!std::isfinite(check)||std::abs(score-check)>1e-8+1e-12*std::abs(score))throw std::runtime_error("edge/root disagreement");results.push_back({score,check,derivatives[0],derivatives[1],derivatives[2]});}
  const double seconds=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();if(rep>=0)std::cout<<',';std::cout<<"{\"rep\":"<<rep<<",\"seconds\":"<<seconds<<",\"operations\":[";for(std::size_t i=0;i<results.size();++i){if(i)std::cout<<',';std::cout<<'[';for(unsigned j=0;j<5;++j){if(j)std::cout<<',';std::cout<<results[i][j];}std::cout<<']';}std::cout<<"]}";
 }
 std::cout<<"]}\n";
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
