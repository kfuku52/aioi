#include "aioi/history.hpp"
#include "aioi/json.hpp"
#include "aioi/reconciliation.hpp"
#include <iostream>
#include <locale>

struct DecimalComma : std::numpunct<char> {
    char do_decimal_point() const override { return ','; }
};
int main() {
    const auto tree = aioi::parse_newick("(a:0.25,b:0.5);",false);
    aioi::History history;
    history.latent_tree = tree;
    history.origin = tree.root;
    history.detection = {{"a",.75},{"b",.8}};
    history.mapping = {{"a","a"},{"b","b"}};
    std::locale::global(std::locale(std::locale::classic(),new DecimalComma));
    const auto document = aioi::history_document_json(tree,tree,history,{.1,.2,.3},"uniform",true,.4,"DTLX");
    std::cout << document << '\n';
    try { aioi::parse_json(document); }
    catch(const std::exception& error) { std::cerr << error.what() << '\n'; return 2; }
}
