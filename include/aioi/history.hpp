#pragma once
#include "aioi/derivation.hpp"
#include <vector>
namespace aioi {
struct DtlParameters;
struct HistoryBlock {NodeId source=absent_node,consumed=absent_node,target=absent_node,target_consumed=absent_node;std::array<NodeId,3> boundary{};unsigned resolution=1;};
enum class HistoryKind {leaf,duplication,speciation,hidden_speciation,transfer,hidden_transfer};
struct HistoryEvent {HistoryKind kind;NodeId gene,species;std::array<NodeId,2> genes{absent_node,absent_node},states{absent_node,absent_node};NodeId marginalized=absent_node;};
struct History {std::map<std::string,double> detection;std::map<std::string,std::string> mapping;Tree latent_tree;NodeId origin=absent_node;std::vector<HistoryEvent> events;std::vector<HistoryBlock> blocks;double log_unconditional=0,log_correction=0,log_weight=0,hidden_bound=1;std::size_t cells=0;};
struct Json;
namespace detail {
inline constexpr std::size_t history_json_limit=384*1024*1024;
Json parse_history_json(const std::string&);
// 19,999 observed nodes plus four joins for each of 9,998 internal
// non-root children, across 1,999 species nodes, need 119,922,009 cells.
inline constexpr std::size_t history_cell_limit=128000000;
std::size_t checked_history_cells(const Tree&,const Tree&,double,std::size_t);
// Fixed-state diagnostic in the same rate order as evaluate_x1_scopes.
History traceback_history_scopes(const Tree&,const QualityResult&,const std::map<std::string,std::string>&,
    DtlParameters,const std::string&,bool,const Tree&,double within,double mixed,std::size_t max_cells=history_cell_limit);
DlReplayScore replay_history_scopes(const Tree&,const QualityResult&,const std::map<std::string,std::string>&,
    DtlParameters,const std::string&,bool,const Tree&,double within,double mixed,const History&);
}
// Logical cells include every raw and outer X1 join. Persistent rows and
// temporary species-by-species workspace have separate allocation limits.
History traceback_history(const Tree&,const QualityResult&,const std::map<std::string,std::string>&,DtlParameters,const std::string&,bool,const Tree&,double eta=0,std::size_t max_cells=detail::history_cell_limit);
DlReplayScore replay_history(const Tree&,const QualityResult&,const std::map<std::string,std::string>&,DtlParameters,const std::string&,bool,const Tree&,double,const History&);
std::string history_document_json(const Tree&,const Tree&,const History&,DtlParameters,const std::string&,bool,double,const std::string& model);
}
