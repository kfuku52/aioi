#include <algorithm>
#include "aioi/json.hpp"
#include "aioi/input.hpp"
#include "aioi/sha256.hpp"
#include <csignal>
#include <functional>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <sys/wait.h>
#include <unistd.h>

namespace {
using namespace aioi;
namespace fs=std::filesystem;
void require(bool ok,const char* msg) {
    if(!ok) throw std::runtime_error(msg);
}
std::string tree(unsigned lo,unsigned hi) {
    if(hi-lo==1) return "g"+std::to_string(lo)+":.1";
    const auto mid=(lo+hi)/2;
    return "("+tree(lo,mid)+","+tree(mid,hi)+"):.1";
}
const char* fault_library=nullptr;
int run(std::vector<std::string> args,int signal=0,const char* mode=nullptr,
        std::function<void()> staged={}) {
    std::vector<char*> raw;
    for(auto& arg:args) raw.push_back(arg.data());
    raw.push_back(nullptr);
    const auto pid=fork();
    require(pid>=0,"Cannot fork");
    if(!pid) {
        if(mode) {
            setenv("DYLD_INSERT_LIBRARIES",fault_library,1);
            setenv("AIOI_TEST_FS_FAULT",mode,1);
        }
        if(!freopen("stdout.log","w",stdout)) _exit(126);
        execv(raw[0],raw.data());
        _exit(127);
    }
    bool sent=false;
    int status=0;
    // Synchronize on an actual scored search snapshot. No guessed delay.
    if(signal) for(unsigned i=0;i<30000;++i) {
        std::ifstream in("live");
        std::string line;
        while(std::getline(in,line)) if(line.find("\"scope\":\"search\"")!=line.npos &&
           line.find("\"log_reconciliation\":-")!=line.npos &&
           (signal!=SIGTERM || line.find("\"stage\":\"dtlx_eta0_boundary\"")!=line.npos)) {
            sent=kill(pid,signal)==0;
            break;
        }
        if(sent || waitpid(pid,&status,WNOHANG)==pid) break;
        usleep(1000);
    }
    if(signal && !sent) {
        if(waitpid(pid,&status,WNOHANG)==0) {
            kill(pid,SIGKILL);
            waitpid(pid,&status,0);
        }
        throw std::runtime_error("Never observed a scored search");
    }
    if(staged) {
        require(waitpid(pid,&status,WUNTRACED)==pid && WIFSTOPPED(status),"Did not pause after staging");
        try { staged(); }
        catch(...) { kill(pid,SIGCONT); waitpid(pid,&status,0); throw; }
        require(kill(pid,SIGCONT)==0,"Cannot finish staged publication");
    }
    require(waitpid(pid,&status,0)==pid && WIFEXITED(status),"Process did not exit normally");
    return WEXITSTATUS(status);
}
}

int main(int argc,char** argv) try {
    require(argc==2 || argc==3,"Need CLI path");
    if(argc==3) fault_library=argv[2];
    const auto dir=argc==3?"interrupted-race":"interrupted-fit";
    fs::remove_all(dir);
    fs::create_directories(dir);
    fs::current_path(dir);
    std::ofstream("S")<<"((A,B),(C,D));\n";
    std::ofstream("G")<<tree(0,128)<<";\n";
    {
        std::ofstream a("A"),m("M");
        m<<"gene\tspecies\n";
        for(unsigned i=0;i<128;++i) {
            a<<">g"<<i<<"\n"<<(i%2?"GGTTTCAAGGCCTA":"CACCACTACAAAAA")<<"\n";
            m<<"g"<<i<<'\t'<<"ABCD"[i%4]<<"\n";
        }
    }
    if(fault_library) {
        std::ofstream("rates")<<R"({"duplication":0.12,"transfer":0.1,"loss":0.2})";
        bool coherent=true;
        for(bool gzip:{false,true}) {
            const std::string base=gzip?"zip":"plain", suffix=gzip?".gz":"";
            const auto other=base+".interrupted";
            std::vector<std::string> args{argv[1],"infer","--species-tree","S","--gene-tree","G",
                "--alignment","A","--mapping","M","--datatype","dna","--model","JC","--reconciliation","DTLX",
                "--x-rate","fixed:.21","--sequence-seed","off","--progress-log","live","--progress-interval",".001",
                "--prefix",base,"--force","--max-evaluations","1000000"};
            std::vector<std::string> ordinary{argv[1],"evaluate","--species-tree","S","--gene-tree","G",
                "--alignment","A","--mapping","M","--datatype","dna","--model","JC","--reconciliation","DTLX",
                "--x-rate","fixed:.1","--root-support","off","--support-draws","0","--parameter-mode","fixed","--dtl-parameters","rates",
                "--prefix",other};
            if(gzip) { args.emplace_back("--gzip"); ordinary.emplace_back("--gzip"); }
            int concurrent=-1;
            fs::remove("live");
            const auto code=run(args,SIGINT,"pause-staged",[&]{
                concurrent=run(ordinary);
                ordinary.emplace_back("--force");
                require(run(ordinary)==5,"Forced ordinary writer bypassed recovery lock");
            });
            const auto path=other+".run.json"+suffix;
            const auto diagnostics=other+".diagnostics.json"+suffix;
            const auto saved=read_text(path);
            const bool mixed=fs::exists(diagnostics) && read_text(diagnostics)!=saved;
            if(mixed) std::cerr<<path<<" was replaced after concurrent ordinary publication\n";
            coherent &= !mixed && concurrent==5 && code==130 && !fs::exists(diagnostics) &&
                parse_json(saved).at("status").string()=="interrupted";
            const auto digest=sha256_file(path);
            auto alias=args;
            *std::next(std::find(alias.begin(),alias.end(),"--progress-log"))=other+".diagnostics.json"+suffix;
            require(run(alias)==2 && !fs::exists(diagnostics),"Progress log used a reserved sidecar");
            auto model=args;
            model.insert(model.end(),{"--write-model",other+".gene_tree.nwk"+suffix});
            require(run(model)==2 && digest==sha256_file(path),"Model export used the recovery tree");
            auto timing=args;
            timing.insert(timing.end(),{"--profile-timing",other+".completed.json.writer-lock/files/0.new"});
            require(run(timing)==2 && !fs::exists(other+".completed.json.writer-lock"),"Timing used the recovery lock");
            fs::remove(path);
            fs::remove(other+".gene_tree.nwk"+suffix);
            // Block a partial publication even when only an ordinary sidecar remains.
            std::ofstream(diagnostics)<<"previous diagnostic";
            fs::remove("live");
            require(run(args,SIGINT)==2 && !fs::exists(path) &&
                    fs::file_size(diagnostics)==19,"Interrupted --force mixed two generations");
            fs::remove(diagnostics);
            fs::remove("live");
            require(run(args,SIGINT,"late-signal")==130 && parse_json(read_text(path)).at("exit_code").number()==130,
                    "Signal during recovery changed first signal or left a stale lock");
        }
        require(coherent,"Recovery and ordinary writers did not serialize");
        std::vector<std::string> late{argv[1],"infer","--species-tree","S","--gene-tree","G","--alignment","A",
            "--mapping","M","--datatype","dna","--model","JC","--reconciliation","DTLX","--x-rate","fixed:.1",
            "--root-support","off","--support-draws","0","--max-evaluations","2","--prefix","late","--force"};
        std::ofstream("late.run.json")<<"earlier";
        require(run(late,0,"late-signal")==143 && read_text("late.run.json")=="earlier" &&
                !fs::exists("late.completed.json.writer-lock") && !fs::exists("late.diagnostics.json") &&
                parse_json(read_text("late.interrupted.run.json")).at("status").string()=="interrupted" &&
                fs::file_size("stdout.log")==0,"Late SIGTERM damaged prior fit or printed success");
        require(run({argv[1],"support","--run","late.interrupted.run.json","--allow-partial","--prefix","late-copy",
                "--support-roots","fixed","--support-draws","4"})==0,"Cannot reuse late recovery");
        late.pop_back();
        late.back()="appear";
        require(run(late,0,"appear")==2 && read_text("appear.run.json")=="appeared" &&
                !fs::exists("appear.gene_tree.nwk") && !fs::exists("appear.diagnostics.json") &&
                !fs::exists("appear.completed.json.writer-lock"),"Fresh install replaced a racing destination");
        fs::remove("appear.run.json");
        require(run(late)==6 && read_text("appear.run.json")==read_text("appear.diagnostics.json"),
                "Retry after an install collision failed");
        return 0;
    }
    for(int signal:{SIGINT,SIGTERM}) {
        fs::remove("live");
        fs::remove("fit.interrupted.run.json");
        fs::remove("fit.interrupted.gene_tree.nwk");
        fs::remove("copy.support.json");
        std::ofstream("fit.run.json")<<"earlier fit\n";
        std::ofstream("fit.gene_tree.nwk")<<"earlier tree\n";
        const auto fit=std::vector<std::string>{argv[1],"infer","--species-tree","S","--gene-tree","G",
            "--alignment","A","--mapping","M","--datatype","dna","--model","JC","--reconciliation","DTLX",
            "--x-rate",signal==SIGTERM?"auto":"fixed:.21","--sequence-seed","off","--progress-log","live",
            "--progress-interval",".001","--prefix","fit","--force","--max-rounds","20","--max-evaluations","1000000"};
        require(run(fit,signal)==128+signal,"Wrong signal status");
        const auto saved=parse_json(read_text("fit.interrupted.run.json"));
        if(signal==SIGTERM) {
            const auto& stages=saved.at("search_budget").at("stages").array();
            require(stages.size()==1 && stages.front().at("stage").string()=="dtlx_eta0_boundary" &&
                    saved.at("model").at("eta").number()==0 &&
                    !saved.at("x1_diagnostics").at("eta_estimated").boolean(),
                    "Fixed boundary was reported as an estimated eta");
        }
        require(saved.at("status").string()=="interrupted" && saved.at("exit_code").number()==128+signal &&
                saved.at("scores").at("feasible").boolean() &&
                saved.at("outputs").at("observable_event_support").at("status").string()=="unavailable" &&
                read_text("fit.interrupted.gene_tree.nwk")==saved.at("outputs").at("gene_tree_newick").string()+"\n",
                "Partial record, tree or missing support inconsistent");
        const auto digest=sha256_file("fit.interrupted.run.json");
        std::vector<std::string> replay{argv[1],"support","--run","fit.interrupted.run.json",
            "--prefix","copy","--event-support","dtx","--support-draws","8","--support-roots","fixed"};
        require(run(replay)==2 && !fs::exists("copy.support.json"),"Silently promoted interrupted fit");
        replay.push_back("--allow-partial");
        require(run(replay)==0,"Verified partial fit not reusable");
        const auto result=parse_json(read_text("copy.support.json"));
        require(result.at("source").at("status").string()=="interrupted" &&
                result.at("source").at("saved_run_sha256").string()==digest,"Partial provenance lost");
        fs::remove("live");
        require(run(fit,signal)==2,"Second interruption overwrote recovery");
        require(read_text("fit.run.json")=="earlier fit\n" && read_text("fit.gene_tree.nwk")=="earlier tree\n" &&
                sha256_file("fit.interrupted.run.json")==digest && !fs::exists("fit.completed.json.writer-lock"),
                "Interrupted --force damaged prior data or left a stale lock");
    }
    return 0;
} catch(const std::exception& e) {
    std::cerr<<e.what()<<'\n';
    return 1;
}
