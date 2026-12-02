#include "aioi/input.hpp"
#include "aioi/sha256.hpp"
#include "aioi/error.hpp"
#include "aioi/json.hpp"
#include <bit>
#include <chrono>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <functional>
#include <iostream>
#include <locale>
#include <stdexcept>
#include <tuple>

namespace {
struct DecimalComma : std::numpunct<char> {
    char do_decimal_point() const override { return ','; }
    char do_thousands_sep() const override { return '.'; }
    std::string do_grouping() const override { return "\3"; }
};
struct RestoreLocale {
    std::locale previous;
    ~RestoreLocale() { std::locale::global(previous); }
};
int passed = 0, failed = 0;
void require(bool condition, const std::string& message = "contract mismatch") {
    if (!condition) throw std::runtime_error(message);
}
void near(double value, double expected) { require(std::abs(value-expected) < 1e-12,"numeric contract mismatch"); }
template<typename Function> void reject(aioi::ExitCode code, Function function) {
    try { function(); }
    catch (const aioi::Error& error) { require(error.code() == code, "wrong failure classification: " + std::string(error.what())); return; }
    throw std::runtime_error("invalid input was accepted");
}
template<typename Function> void test(const std::string& name, Function function) {
    try { function(); ++passed; }
    catch (const std::exception& error) { ++failed; std::cerr << "FAIL " << name << ": " << error.what() << '\n'; }
}
struct Fixture {
    std::filesystem::path directory;
    aioi::ValidationOptions options;
    Fixture() {
        directory = std::filesystem::current_path() / ("aioi-fixture-" + std::to_string(std::chrono::steady_clock::now().time_since_epoch().count()));
        if (!std::filesystem::create_directory(directory)) throw std::runtime_error("fixture directory already exists");
        options.species_tree = write("species.nwk","(A:1,B:1)ROOT;");
        options.gene_tree = write("gene.nwk","(a:0.1,b:0.2);");
        options.alignment = write("alignment.fasta",">a\nACG\n>b\nATG\n");
        options.mapping = write("mapping.tsv","gene\tspecies\na\tA\nb\tB\n");
        options.datatype = "dna"; options.model = "GTR+G4";
    }
    std::filesystem::path write(const std::string& name, const std::string& content) {
        auto path = directory / name;
        std::ofstream file(path,std::ios::binary); file << content;
        if (!file) throw std::runtime_error("fixture write failed");
        return path;
    }
    ~Fixture() { std::error_code ec; std::filesystem::remove_all(directory,ec); }
};
aioi::QualityResult quality(const std::string& text, std::optional<double> fallback = {}, double weight=0,
    const std::map<std::string,std::size_t>& observed = {{"A",1}}) {
    return aioi::validate_quality(aioi::parse_tsv(text),{"A"},observed,fallback,weight);
}
}
int main() {
    using aioi::ExitCode;
    test("quoted labels and comments",[] {
        const auto tree = aioi::parse_newick("[&R]('A one':0,'B''two':1e-3)ROOT; [tail]",true);
        require(tree.leaf_labels() == std::vector<std::string>{"A one","B'two"});
        near(*tree.nodes[1].length,0); near(*tree.nodes[2].length,.001);
    });
    test("species binary and single leaf",[] { require(aioi::parse_newick("A;",true).nodes.size()==1); });
    test("gene unrooted trifurcation",[] { require(aioi::parse_newick("(a,b,c);",false).unrooted); });
    test("unrooted species marker rejected",[] { reject(ExitCode::input,[]{aioi::parse_newick("[&U](a,b);",true);}); });
    test("unrooted gene marker preserved",[] { require(aioi::parse_newick("[&U](a,b);",false).unrooted); });
    test("conflicting gene rooted marker",[] { reject(ExitCode::input,[]{aioi::parse_newick("[&R](a,b,c);",false);}); });
    for (const std::string tree : {"(a,a);","(a,b)","(a,b);(c,d);","(a,b):nan;","(a:-1,b);","('a,b);","(a,b); [unclosed","(,b);","(a,b);garbage"}) {
        test("invalid Newick "+tree,[tree] { reject(ExitCode::input,[&]{aioi::parse_newick(tree,true);}); });
    }
    for (const std::string tree : {"(a,b,c);","(a);","((a,b,c),d);","(a,b,c,d);"}) {
        test("species polytomy "+tree,[tree] { reject(ExitCode::unsupported,[&]{aioi::parse_newick(tree,true);}); });
    }
    test("zero and simultaneous branches",[] { near(aioi::validate_ultrametric(aioi::parse_newick("((a:0,b:0):1,c:1);",true)),1); });
    test("nonultrametric time rejected",[] { reject(ExitCode::input,[]{aioi::validate_ultrametric(aioi::parse_newick("(a:1,b:2);",true));}); });
    test("time tolerance covers all descendant paths",[] {
        const auto tree=aioi::parse_newick("(((A:0,B:9e-9):0,C:18e-9):0,D:27e-9);",true);
        reject(ExitCode::input,[&]{aioi::validate_ultrametric(tree);});
    });
    test("time validation rejects cyclic native trees",[] {
        auto tree=aioi::parse_newick("(A:1,B:1);",true);
        tree.nodes[tree.root].children.front()=tree.root;
        reject(ExitCode::input,[&]{aioi::validate_ultrametric(tree);});
    });
    test("time lengths missing",[] { reject(ExitCode::input,[]{aioi::validate_ultrametric(aioi::parse_newick("(a,b);",true));}); });
    test("depth limit",[] {
        std::string tree="x"; for (int i=0;i<520;++i) tree="("+tree+",y"+std::to_string(i)+")";
        reject(ExitCode::resource,[&]{aioi::parse_newick(tree+";",true);});
    });
    test("DNA IUPAC masks",[] {
        const auto a = aioi::parse_fasta(">g description\nacgtryswkmbdhvn-?\n","dna");
        require(a.masks.at("g")[4] == 5 && a.masks.at("g")[5] == 10 && a.sites == 17);
    });
    test("AA ambiguity masks",[] {
        const auto a = aioi::parse_fasta(">g\nABZJX-?\n","aa");
        require(std::popcount(a.masks.at("g")[1])==2 && std::popcount(a.masks.at("g")[4])==20);
    });
    test("codon ambiguity and full gap",[] {
        const auto a = aioi::parse_fasta(">g\nGCN---TAN\n","codon");
        require(a.sites==3 && std::popcount(a.masks.at("g")[0])==4 && std::popcount(a.masks.at("g")[1])==61 && std::popcount(a.masks.at("g")[2])==2);
    });
    for (const auto& [name,text,datatype] : std::vector<std::tuple<std::string,std::string,std::string>>{
        {"duplicate FASTA",">g\nAAA\n>g\nAAA\n","dna"},
        {"unequal length",">a\nAA\n>b\nA\n","dna"},
        {"sequence before header","ACG\n>g\nAAA\n","dna"},
        {"all missing DNA",">g\nN-?\n","dna"},
        {"all missing AA",">g\nXX\n","aa"},
        {"empty FASTA",">g\n","dna"},
        {"AA stop",">g\nA*\n","aa"},
        {"AA U",">g\nAU\n","aa"},
        {"DNA U",">g\nAU\n","dna"},
        {"partial codon",">g\nA--\n","codon"},
        {"codon stop",">g\nTAA\n","codon"},
        {"ambiguous stop-only codon",">g\nTAR\n","codon"},
        {"codon frame",">g\nAAAA\n","codon"},
        {"ambiguous auto",">g\nACG\n","auto"}}) {
        test(name,[text,datatype] { reject(ExitCode::input,[&]{aioi::parse_fasta(text,datatype);}); });
    }
    test("model syntax",[] {
        require(aioi::parse_model("GTR+G+I",aioi::Datatype::dna).categories==4);
        require(aioi::parse_model("LG+FO+R6",aioi::Datatype::aa).frequencies=="FO");
        require(aioi::parse_model("GY94+F61+G4",aioi::Datatype::codon).frequencies=="F61");
    });
    test("Gamma FreeRate overlap",[] { reject(ExitCode::input,[]{aioi::parse_model("GTR+G4+R4",aioi::Datatype::dna);}); });
    test("ASRV categories zero",[] { reject(ExitCode::input,[]{aioi::parse_model("GTR+G0",aioi::Datatype::dna);}); });
    test("MG94 F61 undefined",[] { reject(ExitCode::unsupported,[]{aioi::parse_model("MG94+F61",aioi::Datatype::codon);}); });
    test("wrong datatype model",[] { reject(ExitCode::unsupported,[]{aioi::parse_model("LG",aioi::Datatype::dna);}); });
    test("unknown modifier",[] { reject(ExitCode::unsupported,[]{aioi::parse_model("LG+BOGUS",aioi::Datatype::aa);}); });
    test("duplicate TSV header",[] { reject(ExitCode::input,[]{aioi::parse_tsv("a\ta\n1\t2\n");}); });
    test("TSV trailing blank preserved",[] { require(aioi::parse_tsv("a\tb\n1\t\n").rows[0].at("b").empty()); });
    test("TSV column mismatch",[] { reject(ExitCode::input,[]{aioi::parse_tsv("a\tb\n1\n");}); });
    test("mapping duplicated gene",[] { reject(ExitCode::input,[]{aioi::parse_mapping("gene\tspecies\ng\tA\ng\tB\n");}); });
    test("mapping preserves TSV line structure and error order",[] {
        const auto mapping = aioi::parse_mapping("gene\tspecies\r\n\r\n a\tA \r\nb\tB");
        require(mapping.size() == 2 && mapping.at(" a") == "A " && mapping.at("b") == "B");
        reject(ExitCode::input,[] {
            try { aioi::parse_mapping("gene\tspecies\r\na\tA\r\na\tB\r\n\r\nb\r\n"); }
            catch (const aioi::Error& error) {
                require(std::string_view(error.what()) == "TSV column count mismatch on line 5");
                throw;
            }
        });
    });
    test("BUSCO S+D includes duplicated",[] { near(quality("species\tbusco_single\tbusco_duplicated\nA\t0.7\t0.2\n").species.at("A").detection,.9); });
    test("direct detection priority",[] { near(quality("species\tdetection_prob\tcompleteness\tbusco_complete\nA\t0.6\t0.8\t0.9\n").species.at("A").detection,.6); });
    test("completeness not double-counted",[] { near(quality("species\tcompleteness\tbusco_complete\tbusco_fragmented\nA\t0.8\t0.7\t0.2\n",{},1).species.at("A").detection,.8); });
    test("fragmented weight",[] { near(quality("species\tbusco_complete\tbusco_fragmented\nA\t0.7\t0.2\n",{},.5).species.at("A").detection,.8); });
    test("missing quality fallback",[] { near(quality("species\tdetection_prob\nA\tNA\n",.4).species.at("A").detection,.4); });
    test("rho zero unobserved",[] { near(quality("species\tdetection_prob\nA\t0\n",{},0,{}).species.at("A").detection,0); });
    for (const std::string text : {
        "species\tdetection_prob\nA\t98\n", "species\tdetection_prob\nA\tnan\n",
        "species\tdetection_prob\nA\t-0.1\n", "species\tdetection_prob\nA\t0\n",
        "species\tdetection_prob\nA\tNA\n", "species\tbusco_single\nA\t0.9\n",
        "species\tdetection_prob\nA\t0.5\nA\t0.5\n", "species\tdetection_prob\nB\t0.5\n",
        "species\tbusco_complete\tbusco_single\tbusco_duplicated\nA\t0.9\t0.7\t0.1\n",
        "species\tbusco_complete\tbusco_fragmented\tbusco_missing\nA\t0.8\t0.2\t0.2\n",
        "species\tdetection_prob\tsource\nA\t0.8\tdinosaur\n",
        "species\tdetection_prob\tbusco_n\nA\t0.8\t2.5\n"}) {
        test("invalid quality "+text,[text] { reject(ExitCode::input,[&]{quality(text);}); });
    }
    test("BUSCO weighted rho not clipped",[] { reject(ExitCode::input,[]{quality("species\tbusco_complete\tbusco_fragmented\nA\t0.9\t0.2\n",{},1);}); });
    test("input set mismatch",[] { Fixture f; f.write("alignment.fasta",">a\nACG\n>c\nACG\n"); reject(ExitCode::input,[&]{aioi::validate_inputs(f.options);}); });
    test("unknown mapping species",[] { Fixture f; f.write("mapping.tsv","gene\tspecies\na\tA\nb\tC\n"); reject(ExitCode::input,[&]{aioi::validate_inputs(f.options);}); });
    test("numeric species lengths do not imply time",[] { Fixture f; const auto r=aioi::validate_inputs(f.options); require(r.dtl_mode=="undated" && !r.crown_height); });
    test("time auto and stem default",[] { Fixture f; f.options.species_units="time"; const auto r=aioi::validate_inputs(f.options); require(r.dtl_mode=="dated"); near(*r.stem_length,1); });
    test("validation numbers are independent of the numeric locale",[] {
        Fixture f;
        f.write("species.nwk","(A:.25,B:.25)ROOT;");
        f.options.species_units="time";
        f.options.default_detection=.75;
        auto report=aioi::validate_inputs(f.options);
        report.alignment.sites=1234;
        const auto expected=aioi::validation_json(report);
        const RestoreLocale locale{std::locale::global(std::locale(std::locale::classic(),new DecimalComma))};
        const auto localized=aioi::validation_json(report);
        require(localized==expected);
        const auto json=aioi::parse_json(localized);
        require(json.at("sites").number()==1234&&json.at("crown_height").number()==.25);
    });
    test("crown and default stem use the maximum path in either child order",[] {
        Fixture f;
        f.options.species_units="time";
        for(const char* tree:{"(A:5e-9,B:0)ROOT;","(B:0,A:5e-9)ROOT;"}) {
            f.write("species.nwk",tree);
            const auto report=aioi::validate_inputs(f.options);
            require(report.crown_height==5e-9 && report.stem_length==5e-9 && report.time);
            require(report.time->scale==5e-9 && report.time->ages[report.species_tree.root]==5e-9);
            require(report.time->epochs.back()==1e-8);
        }
    });
    test("species missing in alignment retained",[] { Fixture f; f.write("species.nwk","((A:1,B:1):1,C:2)ROOT;"); require(aioi::validate_inputs(f.options).quality.species.size()==3); });
    test("dated requires declared time",[] { Fixture f; f.options.dtl_mode="dated"; reject(ExitCode::input,[&]{aioi::validate_inputs(f.options);}); });
    test("coalescent auto undated",[] { Fixture f; f.options.species_units="coalescent"; require(aioi::validate_inputs(f.options).dtl_mode=="undated"); });
    test("zero height positive stem",[] { Fixture f; f.write("species.nwk","(A:0,B:0)ROOT;"); f.options.species_units="time"; reject(ExitCode::input,[&]{aioi::validate_inputs(f.options);}); f.options.stem_length=.5; near(*aioi::validate_inputs(f.options).stem_length,.5); });
    test("explicit ages override nonultrametric lengths",[] { Fixture f; f.write("species.nwk","(A:1,B:2)ROOT;"); f.options.species_units="time"; f.options.species_metadata=f.write("metadata.tsv","species_node_id\tage\nROOT\t3\n"); near(*aioi::validate_inputs(f.options).crown_height,3); });
    test("metadata unknown node",[] { Fixture f; f.options.species_metadata=f.write("metadata.tsv","species_node_id\tage\nMISSING\t3\n"); reject(ExitCode::input,[&]{aioi::validate_inputs(f.options);}); });
    test("X2 rejected",[] { Fixture f; f.options.discordance_model="X2"; reject(ExitCode::unsupported,[&]{aioi::validate_inputs(f.options);}); });
    test("x boundaries",[] { Fixture f; f.options.x_rate="fixed:0"; aioi::validate_inputs(f.options); f.options.x_rate="fixed:1"; aioi::validate_inputs(f.options); f.options.x_rate="fixed:1.1"; reject(ExitCode::input,[&]{aioi::validate_inputs(f.options);}); });
    test("parsed mapping and raw hash survive input replacement",[] {
        Fixture f;
        const std::string original="\xef\xbb\xbfgene\tspecies\r\na\tA\r\nb\tB\r\n";
        f.write("mapping.tsv",original);
        const auto report=aioi::validate_inputs(f.options,true);
        const auto& files=report.input_files;
        f.write("mapping.tsv","gene\tspecies\na\tB\nb\tA\n");
        require(report.mapping.at("a")=="A" && files.at("mapping").sha256==aioi::sha256(original));
        require(files.size()==4 && files.at("mapping").path==f.options.mapping);
    });
    test("invalid UTF8",[] { Fixture f; auto file=f.write("bad.txt",std::string("\xc0\xaf",2)); reject(ExitCode::input,[&]{aioi::read_text(file);}); });
    test("JSON escaping",[] { require(aioi::json_string("a\n\"\\") == "\"a\\u000a\\\"\\\\\""); });
    std::cout << passed << " input-contract checks passed; " << failed << " failed\n";
    return failed ? 1 : 0;
}
