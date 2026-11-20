// Time the existing research readout from a normal aioi output file to a calls file.
#define main loss_probe_stream_main
#include "probe.cpp"
#undef main
#include <fstream>

int main(int argc, char** argv) {
    if (argc != 5) return 2;
    try {
        const auto run = aioi::parse_json(aioi::read_text(argv[1]));
        const auto draws = std::stoul(argv[2]);
        if (draws != 256 && draws != 1024) return 2;
        auto result = aioi::diagnose(aioi::Json::Object{
            {"state",run.at("reconciliation_state")}, {"draws",double(draws)},
            {"seed",double(std::stoull(argv[3]))}});
        aioi::Json::Array calls;
        for (const auto& [key, levels] : result.at("votes").object()) {
            for (const auto& n : levels.array())
                if (n.number()/draws >= 0.35) calls.emplace_back(key);
        }
        std::ofstream out(argv[4]);
        out.exceptions(std::ios::badbit | std::ios::failbit);
        out << aioi::Json(aioi::Json::Object{{"votes",result.at("votes")},{"calls",calls}}).dump();
        out.close();
        return 0;
    } catch (const std::exception& e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
}
