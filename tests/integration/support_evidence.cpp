// Rebind deliberate mutations so allocation checks are independent of
// checksum verification. Only used by support_contract in the build tree.
#include "../../src/cli/support.hpp"
#include <iostream>
#include <stdexcept>

int main(int argc,char** argv) try {
    using namespace aioi;
    if(argc!=2) throw std::runtime_error("Expected a run fixture");
    auto record=parse_json(read_text(argv[1]));
    std::cout<<detail::fit_digest(record);
    return 0;
} catch(const std::exception& error) {
    std::cerr<<error.what()<<'\n';
    return 1;
}
