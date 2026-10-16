#pragma once
#include "aioi/derivation.hpp"
#include <vector>
namespace aioi {
struct DtlParameters;
struct HistoryBlock {NodeId source=absent_node,consumed=absent_node,target=absent_node,target_consumed=absent_node;std::array<NodeId,3> boundary{};unsigned resolution=1;};
enum class HistoryKind {leaf,duplication,speciation,hidden_speciation,transfer,hidden_transfer};
struct HistoryEvent {HistoryKind kind;NodeId gene,species;std::array<NodeId,2> genes{absent_node,absent_node},states{absent_node,absent_node};NodeId marginalized=absent_node;};
struct History {std::map<std::string,double> detection;std::map<std::string,std::string> mapping;Tree latent_tree;NodeId origin=absent_node;std::vector<HistoryEvent> events;std::vector<HistoryBlock> blocks;double log_unconditional=0,log_correction=0,log_weight=0,hidden_bound=1;std::size_t cells=0;};
History traceback_history(const Tree&,const QualityResult&,const std::map<std::string,std::string>&,DtlParameters,const std::string&,bool,const Tree&,double eta=0,std::size_t max_cells=8000000);
DlReplayScore replay_history(const Tree&,const QualityResult&,const std::map<std::string,std::string>&,DtlParameters,const std::string&,bool,const Tree&,double,const History&);
std::string history_document_json(const Tree&,const Tree&,const History&,DtlParameters,const std::string&,bool,double,const std::string& model);
}
