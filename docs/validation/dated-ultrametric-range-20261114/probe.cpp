#include "aioi/tree.hpp"
#include "aioi/error.hpp"
#include <iomanip>
#include <iostream>
#include <string>

int main() {
    std::cout<<std::setprecision(17);
    for(std::string line;std::getline(std::cin,line);) {
        try {
            const auto tree=aioi::parse_newick(line,true);
            const double height=aioi::validate_ultrametric(tree);
            std::cout<<"OK "<<height<<'\n';
        } catch(const aioi::Error& e) {
            std::cout<<"ERROR "<<static_cast<int>(e.code())<<' '<<e.what()<<'\n';
        }
    }
}
