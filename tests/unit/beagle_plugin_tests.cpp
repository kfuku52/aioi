#include "libhmsbeagle/plugin/Plugin.h"
#include <iostream>

int main() {
    auto& manager = beagle::plugin::PluginManager::instance();
    for (unsigned attempt = 0; attempt < 32; ++attempt) {
        bool rejected = false;
        try { manager.findPlugin("aioi-deliberately-absent-regression-plugin"); }
        catch (const beagle::plugin::SharedLibraryException&) { rejected = true; }
        if (!rejected) { std::cerr << "Missing plugin unexpectedly loaded\n"; return 1; }
    }
    // LeakSanitizer checks that every failed probe released its PluginInfo.
    std::cout << "32 missing-plugin errors propagated; allocation ownership is checked by LeakSanitizer\n";
}
