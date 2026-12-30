#include "aioi/input.hpp"
#include "aioi/detail/gzip.hpp"
#include "aioi/detail/codon.hpp"
#include "aioi/error.hpp"
#include "aioi/memory.hpp"
#include <algorithm>
#include <array>
#include <charconv>
#include <cctype>
#include <cmath>
#include <limits>
#include <set>
#include <sstream>
#include <sys/stat.h>

namespace aioi {
namespace {
std::string trim(std::string_view text) {
    const auto first = text.find_first_not_of(" \t\r\n");
    if (first == std::string_view::npos) return {};
    return std::string(text.substr(first, text.find_last_not_of(" \t\r\n") - first + 1));
}
void utf8(std::string_view text) {
    for (std::size_t i = 0; i < text.size();) {
        auto c = static_cast<unsigned char>(text[i++]);
        if (c == 0) invalid("NUL byte in text input");
        if (c < 0x80) continue;
        unsigned int value = 0, min = 0;
        int count = 0;
        if (c >= 0xc2 && c <= 0xdf) { count = 1; value = c & 0x1fU; min = 0x80; }
        else if (c >= 0xe0 && c <= 0xef) { count = 2; value = c & 0xfU; min = 0x800; }
        else if (c >= 0xf0 && c <= 0xf4) { count = 3; value = c & 7U; min = 0x10000; }
        else invalid("Invalid UTF-8 text");
        for (int k = 0; k < count; ++k) {
            if (i == text.size()) invalid("Truncated UTF-8 text");
            auto next = static_cast<unsigned char>(text[i++]);
            if ((next & 0xc0U) != 0x80U) invalid("Invalid UTF-8 continuation");
            value = (value << 6U) | (next & 0x3fU);
        }
        if (value < min || value > 0x10ffff || (value >= 0xd800 && value <= 0xdfff)) invalid("Invalid UTF-8 code point");
    }
}
std::vector<std::string> split(std::string_view text, char separator) {
    std::vector<std::string> out;
    std::size_t start = 0;
    for (;;) {
        const auto end = text.find(separator, start);
        out.push_back(std::string(text.substr(start, end == std::string_view::npos ? end : end - start)));
        if (end == std::string_view::npos) break;
        start = end + 1;
    }
    return out;
}
std::uint64_t dna_mask(char c) {
    switch (c) {
    case 'A': return 1; case 'C': return 2; case 'G': return 4; case 'T': return 8;
    case 'R': return 5; case 'Y': return 10; case 'S': return 6; case 'W': return 9;
    case 'K': return 12; case 'M': return 3; case 'B': return 14; case 'D': return 13;
    case 'H': return 11; case 'V': return 7; case 'N': case '?': case '-': return 15;
    default: invalid(std::string("Invalid DNA character: ") + c);
    }
}
constexpr std::string_view aa_order = "ARNDCQEGHILKMFPSTWYV";
constexpr std::uint64_t aa_all = (1ULL << 20) - 1;
std::uint64_t aa_mask(char c) {
    const auto pos = aa_order.find(c);
    if (pos != std::string_view::npos) return 1ULL << pos;
    switch (c) {
    case 'B': return aa_mask('D') | aa_mask('N');
    case 'Z': return aa_mask('E') | aa_mask('Q');
    case 'J': return aa_mask('I') | aa_mask('L');
    case 'X': case '?': case '-': return aa_all;
    default: invalid(std::string("Invalid AA character (standard 20-state model): ") + c);
    }
}
std::uint64_t codon_mask(std::string_view codon) {
    constexpr std::uint64_t all = (1ULL << 61) - 1;
    if (codon == "---") return all;
    if (codon.find('-') != std::string_view::npos) invalid("Partial codon gap is unsupported input");
    const std::array<std::uint64_t,3> masks{dna_mask(codon[0]), dna_mask(codon[1]), dna_mask(codon[2])};
    std::uint64_t result = 0;
    const auto& states = detail::sense_codons();
    for (std::size_t i = 0; i < states.size(); ++i) {
        bool fits = true;
        for (std::size_t j = 0; j < 3; ++j) if (!(masks[j] & dna_mask(states[i][j]))) fits = false;
        if (fits) result |= 1ULL << i;
    }
    if (!result) invalid("Codon has no compatible sense state (stop codon)");
    return result;
}
}
std::vector<std::filesystem::path> detail::validation_input_paths(const ValidationOptions& options) {
    std::vector<std::filesystem::path> paths{options.species_tree,options.gene_tree,options.alignment,options.mapping};
    if(options.species_quality) paths.push_back(*options.species_quality);
    if(options.species_metadata) paths.push_back(*options.species_metadata);
    return paths;
}
std::size_t detail::input_byte_limit(std::size_t limit,std::size_t resident) {
    // Compute the decoded allowance without multiplying untrusted sizes.
    constexpr std::size_t reserve=16*1024*1024;
    if(resident>limit || limit-resident<reserve)
        throw Error(ExitCode::resource,"memory-limit is below the conservative input-loading estimate");
    return (limit-resident-reserve)/24;
}
std::size_t detail::remaining_after_plain_inputs(std::size_t remaining,const std::vector<std::filesystem::path>& paths) {
    for(const auto& path:paths) {
        if(gzip_path(path)) continue;
        struct stat status{};
        if(::stat(path.c_str(),&status)!=0 || !S_ISREG(status.st_mode)) continue;
        const auto size=static_cast<std::uintmax_t>(status.st_size);
        if(size>remaining)
            throw Error(ExitCode::resource,"memory-limit is below the conservative input-loading estimate: "+path.string());
        remaining-=static_cast<std::size_t>(size);
    }
    return remaining;
}
std::string read_text(const std::filesystem::path& path) {
    return read_text(path,"",nullptr);
}
std::string read_text(const std::filesystem::path& path, const std::string& role, InputFiles* files) {
    auto remaining=std::numeric_limits<std::size_t>::max();
    // The scoped plan supplies the initial RSS snapshot. Only this analysis's
    // provenance records count against it, including earlier optional files.
    const auto* budget=files?MemoryBudget::current():nullptr;
    if(budget) {
        const auto& plan=budget->plan();
        remaining=detail::input_byte_limit(plan.limit,plan.resident);
        for(const auto& [role_name,file]:*files) {
            if(file.decoded_bytes>remaining)
                throw Error(ExitCode::resource,"memory-limit is below the conservative input-loading estimate");
            remaining-=file.decoded_bytes;
        }
    }
    std::string digest;
    auto text=detail::read_bytes(path,files?&digest:nullptr,remaining,
                                 budget?" remaining under --memory-limit":"");
    if (files) (*files)[role]={std::filesystem::absolute(path),std::move(digest),text.size()};
    if (text.starts_with("\xef\xbb\xbf")) text.erase(0,3);
    utf8(text);
    return text;
}
double parse_number(std::string_view text, const std::string& context) {
    auto clean = trim(text);
    double value = 0;
    auto parse = std::string_view(clean);
    if (!parse.empty() && parse.front() == '+') parse.remove_prefix(1);
    const auto [ptr, error] = std::from_chars(parse.data(), parse.data() + parse.size(), value);
    if (error != std::errc{} || ptr != parse.data() + parse.size() || !std::isfinite(value)) invalid("Expected finite number for " + context + ": " + clean);
    return value;
}
bool missing(std::string_view text) { return text.empty() || text == "NA"; }
Table parse_tsv(std::string_view text) {
    Table table;
    std::istringstream stream{std::string(text)};
    std::string line;
    if (!std::getline(stream, line)) invalid("Empty TSV input");
    if (!line.empty() && line.back() == '\r') line.pop_back();
    table.header = split(line, '\t');
    std::set<std::string> columns;
    for (const auto& column : table.header) if (column.empty() || !columns.insert(column).second) invalid("Empty or duplicate TSV column name");
    std::size_t line_number = 1;
    while (std::getline(stream, line)) {
        ++line_number;
        if (!line.empty() && line.back() == '\r') line.pop_back();
        if (line.empty()) continue;
        const auto cells = split(line, '\t');
        if (cells.size() != table.header.size()) invalid("TSV column count mismatch on line " + std::to_string(line_number));
        std::map<std::string,std::string> row;
        for (std::size_t i = 0; i < cells.size(); ++i) row.emplace(table.header[i], cells[i]);
        table.rows.push_back(std::move(row));
    }
    return table;
}
std::map<std::string, std::string> parse_mapping(std::string_view text) {
    const auto header_end = text.find('\n');
    auto header = text.substr(0, header_end);
    if (!header.empty() && header.back() == '\r') header.remove_suffix(1);
    if (header == "gene\tspecies") {
        std::map<std::string, std::string> mapping;
        auto rows = header_end == std::string_view::npos ? std::string_view{} : text.substr(header_end + 1);
        while (!rows.empty()) {
            const auto newline = rows.find('\n');
            auto line = rows.substr(0, newline);
            if (!line.empty() && line.back() == '\r') line.remove_suffix(1);
            if (!line.empty()) {
                const auto tab = line.find('\t');
                if (tab == std::string_view::npos || line.find('\t', tab + 1) != std::string_view::npos) break;
                const auto gene = line.substr(0, tab), species = line.substr(tab + 1);
                if (missing(gene) || missing(species) || !mapping.try_emplace(std::string(gene), species).second) break;
            }
            rows.remove_prefix(newline == std::string_view::npos ? rows.size() : newline + 1);
        }
        if (rows.empty()) {
            if (mapping.empty()) invalid("Empty mapping");
            return mapping;
        }
    }
    // Report malformed inputs in the original order: TSV structure is
    // checked across the whole file before mapping-specific IDs.
    const auto table = parse_tsv(text);
    if (table.header != std::vector<std::string>{"gene","species"}) invalid("Mapping header must be gene<TAB>species");
    std::map<std::string,std::string> mapping;
    for (const auto& row : table.rows) {
        const auto& gene = row.at("gene"); const auto& species = row.at("species");
        if (missing(gene) || missing(species)) invalid("Mapping contains an empty gene/species ID");
        if (!mapping.emplace(gene,species).second) invalid("Duplicate mapping gene: " + gene);
    }
    if (mapping.empty()) invalid("Empty mapping");
    return mapping;
}
std::string datatype_name(Datatype datatype) {
    switch (datatype) { case Datatype::dna: return "dna"; case Datatype::aa: return "aa"; case Datatype::codon: return "codon"; }
    unsupported("Unknown datatype");
}
Alignment parse_fasta(std::string_view text, std::string_view datatype) {
    std::map<std::string, std::string> sequences;
    std::string* current=nullptr;
    while (!text.empty()) {
        // Skip runs of blank lines without parsing one empty record per byte.
        if(text.front()=='\n') {
            const auto next=text.find_first_not_of('\n');
            if(next==text.npos) break;
            text.remove_prefix(next);
        }
        const auto newline=text.find('\n');
        auto line=text.substr(0,newline);
        text.remove_prefix(newline==std::string_view::npos?text.size():newline+1);
        if (!line.empty() && line.back() == '\r') line.remove_suffix(1);
        if (line.find_first_not_of(" \t\r")==std::string_view::npos) continue;
        if (line[0] == '>') {
            const auto header = trim(line.substr(1));
            const auto id = header.substr(0, header.find_first_of(" \t"));
            if (id.empty()) invalid("FASTA has an empty ID");
            const auto [entry,added]=sequences.try_emplace(id);
            if (!added) invalid("Duplicate FASTA ID: " + id);
            current=&entry->second;
        } else {
            if (!current) invalid("FASTA sequence appears before its header");
            for (char c : line) if (!std::isspace(static_cast<unsigned char>(c)))
                *current += static_cast<char>(std::toupper(static_cast<unsigned char>(c)));
        }
    }
    if (sequences.empty()) invalid("Empty FASTA input");
    Alignment result;
    result.columns = sequences.begin()->second.size();
    if (result.columns == 0) invalid("Empty FASTA sequence");
    for (const auto& [id,sequence] : sequences) if (sequence.size() != result.columns) invalid("Alignment lengths differ at " + id);
    if (datatype == "auto") {
        bool all_dna = true;
        for (const auto& [id,sequence] : sequences) {
            (void)id;
            for (char c : sequence) if (std::string_view("ACGTRYSWKMBDHVN-?").find(c) == std::string_view::npos) all_dna = false;
        }
        if (all_dna) invalid("Ambiguous datatype auto: declare dna, aa or codon explicitly");
        result.datatype = Datatype::aa;
    } else if (datatype == "dna") result.datatype = Datatype::dna;
    else if (datatype == "aa") result.datatype = Datatype::aa;
    else if (datatype == "codon") result.datatype = Datatype::codon;
    else unsupported("Unsupported datatype: " + std::string(datatype));
    if (result.datatype == Datatype::codon && result.columns % 3) invalid("Codon alignment length must be divisible by three");
    result.sites = result.datatype == Datatype::codon ? result.columns / 3 : result.columns;
    const auto all = result.datatype == Datatype::dna ? 15ULL : result.datatype == Datatype::aa ? aa_all : (1ULL << 61) - 1;
    for (const auto& [id,sequence] : sequences) {
        auto& masks = result.masks[id];
        masks.reserve(result.sites);
        for (std::size_t i = 0; i < sequence.size();) {
            if (result.datatype == Datatype::codon) { masks.push_back(codon_mask(std::string_view(sequence).substr(i,3))); i += 3; }
            else { masks.push_back(result.datatype == Datatype::dna ? dna_mask(sequence[i]) : aa_mask(sequence[i])); ++i; }
        }
        if (std::all_of(masks.begin(),masks.end(),[all](auto mask){return mask == all;})) invalid("All-missing sequence: " + id);
    }
    return result;
}
Model parse_model(std::string_view text, Datatype datatype) {
    // At most one frequency, one ASRV and one invariant modifier.
    // Reject excess delimiters before allocating a string per token.
    if (std::count(text.begin(),text.end(),'+')>3) invalid("Too many model modifiers");
    Model model;
    model.text = std::string(text);
    const auto parts = split(text, '+');
    model.base = parts.front();
    const std::set<std::string> allowed = datatype == Datatype::dna ? std::set<std::string>{"JC","HKY","GTR"} :
        datatype == Datatype::aa ? std::set<std::string>{"LG","WAG","JTT"} : std::set<std::string>{"GY94","MG94"};
    if (!allowed.contains(model.base)) unsupported("Model " + model.base + " is not defined for " + datatype_name(datatype));
    for (std::size_t i = 1; i < parts.size(); ++i) {
        const auto& part = parts[i];
        if (part == "I") {
            if (model.invariant) invalid("Duplicate +I modifier");
            model.invariant = true;
        } else if (part == "F" || part == "FO" || part == "F1X4" || part == "F3X4" || part == "F61") {
            if (!model.frequencies.empty()) invalid("Multiple frequency modifiers");
            const bool valid = datatype == Datatype::aa ? (part == "F" || part == "FO") :
                datatype == Datatype::codon && (part == "F1X4" || part == "F3X4" || (part == "F61" && model.base == "GY94"));
            if (!valid) unsupported("Undefined frequency/model combination: " + model.text);
            model.frequencies = part;
        } else if (!part.empty() && (part[0] == 'G' || part[0] == 'R')) {
            if (model.asrv != "constant") invalid("Gamma and FreeRate (or duplicate ASRV) cannot be combined");
            model.asrv = part[0] == 'G' ? "gamma" : "free-rate";
            model.categories = 4;
            if (part.size() > 1) {
                const auto digits = std::string_view(part).substr(1);
                const auto [ptr, error] = std::from_chars(digits.data(),digits.data()+digits.size(),model.categories);
                if (error != std::errc{} || ptr != digits.data()+digits.size() || model.categories < 1) invalid("ASRV categories must be a positive integer");
            }
            if (model.categories > 1024) throw Error(ExitCode::resource, "ASRV category count exceeds the M0 limit of 1024");
        } else unsupported("Unknown model modifier: " + part);
    }
    if (datatype == Datatype::codon && model.frequencies.empty()) model.frequencies = "F3X4";
    return model;
}
std::string json_string(std::string_view text) {
    constexpr char hex[] = "0123456789abcdef";
    std::string out = "\"";
    out.reserve(text.size()+2);
    for (char raw : text) {
        const auto c = static_cast<unsigned char>(raw);
        if (c == '"' || c == '\\') { out += '\\'; out += static_cast<char>(c); }
        else if (c < 0x20) { out += "\\u00"; out += hex[c >> 4U]; out += hex[c & 15U]; }
        else out += static_cast<char>(c);
    }
    out += '"';
    return out;
}
}
