#include "aioi/input.hpp"
#include <iostream>
#include <string>

int main() {
    for (std::size_t n, root, repeats; std::cin>>n>>root>>repeats;) {
        aioi::Tree tree;
        aioi::TimeMetadata time;
        tree.nodes.resize(n);
        tree.root=root;
        time.ages.resize(n);
        std::cin>>time.scale>>time.stem;
        time.source="fixture";
        time.unit_label="million years";
        for (std::size_t id=0;id<n;++id) {
            std::size_t child_count;
            std::string hex_label;
            auto& node=tree.nodes[id];
            std::cin>>time.ages[id]>>hex_label>>child_count;
            if (hex_label!="-") {
                for (std::size_t i=0;i<hex_label.size();i+=2)
                    node.label+=static_cast<char>(std::stoi(hex_label.substr(i,2),nullptr,16));
            }
            node.children.resize(child_count);
            for (auto& child:node.children) std::cin>>child;
        }
        time.epochs={0,time.ages[root],time.ages[root]+time.stem};
        std::string result;
        for (std::size_t repeat=0;repeat<repeats;++repeat)
            result=aioi::time_metadata_json(time,tree);
        std::cout<<result<<'\n';
    }
    return std::cin.eof()?0:2;
}
