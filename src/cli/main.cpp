#include "aioi/version.hpp"
#include "aioi/input.hpp"
#include "aioi/error.hpp"
#include "aioi/analysis.hpp"
#include "aioi/detail/support_memory.hpp"
#include "aioi/memory.hpp"
#include "aioi/history_io.hpp"
#include "support.hpp"
#include <algorithm>
#include <climits>
#include <cmath>
#include <iostream>
#include <limits>
#include <new>
#include <set>
#include <string>

namespace {
void help() {
    std::cout << "aioi " << aioi::software_version << R"( — native scientific baseline

Usage:
  aioi validate --species-tree S.nwk --gene-tree G.nwk
                --alignment A.fasta --mapping M.tsv --datatype dna|aa|codon
                [--model MODEL] [--species-quality Q.tsv]
                [--species-units topology|coalescent|time|substitutions]
                [--time-unit LABEL] [--undated-branch-model constant|scaled]
                [--dated-max-step 0.005] [--species-metadata T.tsv] [--dtl-mode auto|undated|dated]
                [--default-detection FRACTION] [--fragmented-weight FRACTION]
                [--reconciliation none|DL|DLX|DTL|DTLX] [--discordance-model X1]
                [--x-rate auto|auto-copy|fixed:FRACTION] [--origin uniform|crown]
                [--ascertainment at-least-one|none] [--stem-length LENGTH]
  aioi support --run saved.run.json[.gz] --prefix fresh [--event-support dx|dtx|off]
               [--support-roots mixed|fixed] [--support-draws N] [--support-seed N]
               [--memory-limit SIZE] [--gzip] [--allow-partial]
  aioi reconcile --run saved.run.json --prefix history [--gzip] [--force]
  aioi models
  aioi resources
  aioi --version

  aioi evaluate [input options above] [--parameter-mode ml|fixed] [--mad-rooting]
                --dtl-parameters rates.json --x-rate fixed:0.1 [--x-scope-profile on|nni|off] [--x-root-mixture on|shape|beta|off]
                [--x-posterior PRIOR.json] [--x-draws 256] [--prefix PATH] [--gzip] [--force]
                [--conversion-profile on|ancestral|both|recurrent|off] [--conversion-mean-length N] [--conversion-distance D]
  aioi infer [evaluate options] [--root-search adaptive|all|fixed]
             [--rate-optimizer legacy|analytic] [--traceback-mode off|viterbi_derivation]
             [--max-evaluations N] [--max-rounds N] [--max-cpu-seconds SECONDS] [--max-wall-seconds SECONDS]
             [--dtlx-boundary-wall-fraction FRACTION|off]
             (explicit evaluation cap up to 1000000000000 on 64-bit builds)
             [--branch-optimization on|off] [--topology-moves nni|spr] [--nni-batching on|off|positive-start]
             [--freerate-scale-step on|off] [--freerate-restart]
             [--nni-prefit on|off] [--positive-start-tree input|fitted]
             (NNI batching defaults on for FreeRate ML SPR with branch optimization,
              ordinary root scoring and no local MSC selection)
             [--mad-branch-newton|--mad-branch-brent]
             [--spr-radius DISTANCE] [--spr-staging on|off|radius4-then-full|radius4-adaptive] [--spr-batching on|off] [--spr-stop-gain LOG_UNITS]
             [--candidate-refinements 8] [--sequence-seed on|off|screened]
             [--root-eta-profile on|off] [--root-support conditional|off]
             [--root-cache-mib 0..16384] [--inside-cache-mib 0..16384]
             [--memory-limit POSITIVE_INTEGER[B|KiB|MiB|GiB|TiB]]
             [--local-msc off|diagnostic|select] [--local-msc-mean 1]
             [--local-msc-windows 16]
             [--msc-eta off|proposal|regularized] [--msc-eta-strength 16]
             [--x-penalty NONNEGATIVE]
             [--event-support dx|dtx|off] [--support-roots mixed|fixed]
             [--root-evidence auto|reconciliation|sequence|joint] [--root-cycles 1|3]
             [--root-model circulation|unrest|nq.pfam|synonymous-cycle]
             [--terminal-nni auto|on|off] [--conversion-search off|control|terminal|ancestral|both|recurrent]
             [--support-draws 256] [--support-seed 0]
             [--event-inference off|conditional|marginal]
             [--event-draws 512] [--event-refit-rounds 1] [--event-seed 0]
             [--event-decoder viterbi|sampled] [--event-candidates 128] [--event-x-beta 1]
             [--event-stability 0..1]
             [--profile-timing JSON_PATH] [--progress-log JSONL_PATH]
             [--progress-interval 30] [--prefix PATH] [--gzip] [--force]

Numerical baseline: DNA JC/HKY/GTR and AA LG/WAG, +Gk conditional means, +Rk FreeRate and +I;
CPU double with independent BEAGLE verification, dated and undated DL/DLX/DTL/DTLX with sampling and ascertainment.
Default ml estimates DNA/ASRV and shared DTL parameters; AA empirical Q stays fixed.
Fixed mode preserves supplied parameters.
--freerate-scale-step on tries an experimental joint rate, weight and branch step
after refitting constant undated DTLX ML with GTR+R4 or LG+R4. Default off.
Requires branch optimization without MAD rooting, conversion search, local MSC
selection, --max-cpu-seconds or --memory-limit.
--freerate-restart is a separate experimental alternative under the same conditions.
After a joint fit, try one Fitch-guided split if the fastest class has under
5% weight and carries over 20% of the mean rate. Default off.
Use without --freerate-scale-step on.
The experimental analytic rate optimizer uses the same ML objective; legacy is default.
DLX/DTLX auto and auto-copy estimate eta even for one represented species.
Use fixed:0 to suppress X1 in the main fit. --x-scope-profile on separately fits within-species
and mixed-species eta on the returned rooted tree at fixed D/T/L rates
(constant undated DLX/DTLX). nni also compares a rooted NNI sweep at each fit.
--x-posterior PRIOR.json averages family-specific X rates across all roots.
--x-draws 0 skips count intervals and individual calls. Uses --support-seed.
--x-root-mixture on integrates all root edges and an explicit discrete eta prior
for a separate mean X count on the returned unrooted DLX/DTLX tree.
shape also tests three duplication backgrounds conditioned on a single
represented species and its observed number of copies. beta profiles a continuous
split model and X1 eta for a single represented species.
--conversion-profile on compares zero vs one same-species terminal DNA copy tract
in constant undated DTLX. ancestral tests copying between disjoint internal
gene clades sharing a species LCA. both reports both profiles. recurrent allows multiple
non-overlapping terminal and ancestral tracts in one alignment. Mean length defaults to 100 columns and residual
distance to 0.01 substitutions per site. These diagnostics leave the primary fit
unchanged, run outside the search budget and require no explicit --memory-limit.
--conversion-search control|terminal|ancestral|both|recurrent selects the returned tree
by repeated rooted NNI or SPR in undated DNA DTLX. Use --parameter-mode fixed
--root-search fixed with --branch-optimization on or off. The top
--candidate-refinements proposals get mixture scores in each round.
--conversion-local-nni on also rescores recurrent donor and recipient NNIs.
--conversion-refit on fits D/T/L and eta with --parameter-mode ml --x-rate auto. Substitution parameters stay fixed.
--conversion-ancestry expanded adds shared ancestral states from a representative reconciliation.
--conversion-guide on adds a second shortlist masking recurrent MAP recipients.
Branch fitting and final selection always use all columns.
Root eta profiling is enabled for auto-DTLX ML inference. Conditional root
reports condition on the fitted tree and rates. For constant-rate DNA in undated
constant DTLX, auto reports joint midpoint root weights and uses reconciliation
weights for event calls. Other configurations use reconciliation. Explicit joint
or sequence applies the chosen evidence to both reporting and event sampling.
Opt-in circulation (DNA), nq.pfam (protein), and synonymous-cycle (standard
fourfold codons) accept fitted +R, +G and +I for final midpoint scoring.
UNREST root profiles and the optional terminal DNA NNI require constant rates.
An explicit x-penalty adds -lambda*eta to a labelled penalized objective;
default lambda=0 preserves ML. It never silently switches DTLX to DTL.
Dated parameters are rates per original --time-unit; internal rates multiply
the recorded normalization scale. dated-max-step is in internal time units.
Experimental undated scaled mode requires species-units substitutions: divide
non-root lengths by their arithmetic mean; root weight=1, zeros stay zero.
Every non-root length is required; an all-zero mean is rejected.
rates.json: {"duplication":0.1,"transfer":0.1,"loss":0.1}.
Codon options: --kappa, --omega, --codon-frequencies (4, 12 or 61 entries).
Fixed DNA options: --frequencies A,C,G,T; --exchangeabilities AC,AG,AT,CG,CT,GT;
--kappa 2; --gamma-shape 1; --invariant-fraction 0.1. Values are recorded.
ML model transfer for GTR/LG with +Rk or +Gk (k >= 2):
  --initial-model STRING or --initial-model-file FILE (one GeneGalleon model)
  --initial-model-mode direct|screen (default direct), --write-model FILE
  GTR{AC,AG,AT,CG,CT[,GT]}+F+R4{w1,r1,...,w4,r4} or LG+G4{alpha}.
  DNA frequencies start from the current alignment. All ML parameters refit.
FreeRate options: --free-rate-rates r1,...,rk and --free-rate-weights w1,...,wk.
infer performs NNI/SPR, bounded continuous branch optimization and root search.
Root adaptive/all currently scans all edges. SPR radius 0 means all distances.
Inference budgets default to automatic leaf-count and round-work sizing; explicit limits are binding.
--max-cpu-seconds limits shared process CPU time from inference initialization.
--max-wall-seconds limits monotonic elapsed time across all search threads.
--dtlx-boundary-wall-fraction F|off defaults to 0.975 for DTLX ML infer with
--max-wall-seconds, automatic eta (auto or auto-copy), root eta profiling,
no conversion search and at least 200 search evaluations after guide work.
Use 0 < F < 1 to change the share or off to disable the local deadline.
At the next safe stop after F times the wall limit, aioi can profile eta on
the current tree before main search. All stages share the original limits.
The profile can run out of time and improvement is not guaranteed.
A time-limited fit is independently rescored (exit 6). Final reporting uses extra CPU.
Sequence-only SPR defaults to radius 4. Reconciliation searches default to 0.
Root cache defaults to 128 MiB; 0 disables retained directions. Its accounting
limit is separate from process RSS. Larger budgets trade memory for reuse.
Inside/raw cache defaults to 64 MiB per rate backend; 0 disables its stores.
Root and inside limits are separate; rate-backend retention and RSS are extra.
Candidate refinement combines joint, sequence, reconciliation and exploratory shortlists.
ML inference also tests a short sequence-only internal seed (on by default).
Input-seed result is retained; both joint starts share the evaluation cap.
Eligible DTLX infer runs finish with all-root nonreversible NNI; --terminal-nni off
returns the ordinary search tree. Root reporting is configured independently.
evaluate preserves the tree and requires all gene substitution branch lengths.
All input paths, including reconcile --run, accept gzip by the .gz suffix.
--gzip requires --prefix and appends .gz to data files, including .run.json.
Completion markers, locks, stdout and stderr stay plain. For --write-model,
--profile-timing and --progress-log, only an explicit .gz suffix selects gzip.
Optional --profile-timing writes all-generation wall times/counters to a separate JSON.
infer --progress-log writes flushed JSONL snapshots every 30 seconds by default.
It estimates remaining wall time for the active scan or branch pass when enough work has been measured.
--progress-interval accepts 0.001..86400 seconds and requires --progress-log.
Inclusive timings overlap. Exclusive timings are summed across active workers.
Infer accepts --threads N (default 1). Eligible FreeRate model fits and SPR scoring, large undated DTL final verification and rate diagnostics use up to four workers (--seed 0).
--memory-limit plans the whole-process budget with safety reserve, automatically
sizes caches and streams site patterns when needed. Explicit cache sizes are
ceilings. RSS is checked; this option does not install an OS hard RSS limit.
Memory budgets exclude traceback, event-inference, directional roots and MSC.
For constant undated DTLX, explicitly request sampling under a memory budget.
support verifies the saved fit and original files without searching or refitting.
Use a fresh prefix. --allow-partial accepts verified incomplete fits.
support inherits the event set, root treatment, seed and positive draw count
unless specified. An unsampled fit with zero draws uses 256 by default.
During ordinary prefixed constant undated DTLX infer, SIGINT/SIGTERM can
save a verified partial fit as PREFIX.interrupted.run.json[.gz] (130/143).
JTT, AA +F/+FO, MAP priors and resume remain unsupported (exit 3).
Undated DL/DLX/DTL/DTLX traceback is
opt-in with --traceback-mode viterbi_derivation and independently re-scored.
Constant undated DTLX averages loss, duplication and X support over possible roots
with 256 total draws and a 0.35 threshold. --event-support dtx also includes directed T2;
off leaves loss calls only. --support-roots fixed uses the returned root.
--support-draws 0 disables both readouts. --loss-support-{roots,draws,seed} are aliases.
Output contract is baseline-partial:
run/diagnostics/gene tree/quality/search, without a full-run completed marker.

Validation checks inputs and model syntax. It does not compute a likelihood.
FASTA IDs are the first whitespace-delimited header token; TSV IDs must match.
Species branch lengths default to topology (not time). Coalescent lengths are
not converted to time and do not parameterize X1. Standard genetic code only.
Auto datatype refuses nucleotide-like sequences because DNA/AA/codon overlap.
Model defaults: GTR+G4 (dna), LG+G4 (aa), GY94+F3X4+G4 (codon).
Output: validation JSON on stdout; errors on stderr. No result files are written.
Exit codes: 0 valid input, 2 inconsistent input, 3 unsupported, 4 internal failure,
5 resource limit, 6 search budget exhausted. Validation is not inference.
)";
}
aioi::ValidationOptions arguments(int argc, char** argv,aioi::AnalysisOptions* analysis=nullptr,aioi::detail::SupportOptions* replay=nullptr) {
    aioi::ValidationOptions options;
    std::set<std::string> seen;
    for (int i = 2; i < argc; ++i) {
        std::string name = argv[i];
        if (name=="--loss-support-roots" || name=="--loss-support-draws" || name=="--loss-support-seed")
            name.erase(2,5); // Canonicalise legacy aliases before duplicate checking.
        if (!seen.insert(name).second) aioi::invalid("Duplicate option: " + name);
        if(replay) {
            if(name=="--allow-partial") {replay->allow_partial=true;continue;}
            if(name=="--run") {
                if(++i==argc || std::string_view(argv[i]).starts_with("--")) aioi::invalid("Missing --run value");
                replay->run=argv[i];
                continue;
            }
            if(name!="--prefix" && name!="--memory-limit" && name!="--gzip" && name!="--event-support" &&
               name!="--support-roots" && name!="--support-seed" && name!="--support-draws")
                aioi::unsupported("Unsupported support option: "+name);
        }
        if(analysis && name=="--gzip") {analysis->gzip=true;continue;}
        // This opt-in is read from the recorded command line by run_analysis.
        if(analysis && name=="--freerate-restart") {
            if(std::string_view(argv[1])!="infer") aioi::unsupported("--freerate-restart is an infer option");
            continue;
        }
        const std::set<std::string> supported{"--species-tree","--gene-tree","--alignment","--mapping","--datatype","--model","--species-quality","--species-metadata","--species-units","--dtl-mode","--reconciliation","--discordance-model","--x-rate","--origin","--ascertainment","--default-detection","--fragmented-weight","--stem-length","--time-unit","--undated-branch-model","--dated-max-step"};
        const std::set<std::string> analysis_options{"--initial-model","--initial-model-file","--initial-model-mode","--write-model","--omega","--codon-frequencies","--root-model","--root-cycles","--terminal-nni","--root-evidence","--event-support","--support-roots","--support-seed","--support-draws","--mad-rooting","--mad-branch-newton","--mad-branch-brent","--event-stability","--event-decoder","--event-candidates","--event-x-beta","--event-inference","--event-draws","--event-refit-rounds","--event-seed","--parameter-mode","--rate-optimizer","--traceback-mode","--dtl-parameters","--root-search","--max-evaluations","--max-rounds","--max-cpu-seconds","--max-wall-seconds","--dtlx-boundary-wall-fraction","--branch-optimization","--freerate-scale-step","--prefix","--force","--threads","--seed","--frequencies","--exchangeabilities","--kappa","--gamma-shape","--free-rate-rates","--free-rate-weights","--invariant-fraction","--topology-moves","--nni-batching","--positive-start-tree","--nni-prefit","--spr-staging","--spr-stop-gain","--spr-batching","--spr-radius","--candidate-refinements","--sequence-seed","--root-eta-profile","--root-support","--root-cache-mib","--inside-cache-mib","--x-penalty","--x-scope-profile","--x-root-mixture","--x-posterior","--x-draws","--conversion-local-nni","--conversion-refit","--conversion-ancestry","--conversion-guide","--conversion-search","--conversion-profile","--conversion-mean-length","--conversion-distance","--local-msc","--local-msc-mean","--local-msc-windows","--msc-eta","--msc-eta-strength","--memory-limit","--profile-timing","--progress-log","--progress-interval"};
        if (!supported.contains(name)&&(!analysis||!analysis_options.contains(name))) aioi::unsupported("Unsupported option: " + name);
        if(analysis&&name=="--force") {analysis->force=true;continue;}
        if(analysis&&name=="--mad-rooting") {analysis->search.mad_rooting=true;continue;}
        if(analysis&&name=="--mad-branch-newton") {analysis->search.mad_branch_newton=true;continue;}
        if(analysis&&name=="--mad-branch-brent") {analysis->mad_branch_brent=true;continue;}
        if (++i == argc || std::string_view(argv[i]).starts_with("--")) aioi::invalid("Missing value for " + name);
        const std::string value = argv[i];
        if (name == "--species-tree") options.species_tree = value;
        else if (name == "--gene-tree") options.gene_tree = value;
        else if (name == "--alignment") options.alignment = value;
        else if (name == "--mapping") options.mapping = value;
        else if (name == "--datatype") options.datatype = value;
        else if (name == "--model") options.model = value;
        else if (name == "--species-quality") options.species_quality = value;
        else if (name == "--species-metadata") options.species_metadata = value;
        else if (name == "--species-units") options.species_units = value;
        else if (name == "--dtl-mode") options.dtl_mode = value;
        else if (name == "--reconciliation") options.reconciliation = value;
        else if (name == "--discordance-model") options.discordance_model = value;
        else if (name == "--x-rate") options.x_rate = value;
        else if (name == "--origin") options.origin = value;
        else if (name == "--ascertainment") options.ascertainment = value;
        else if (name == "--default-detection") options.default_detection = aioi::parse_number(value,name);
        else if (name == "--fragmented-weight") options.fragmented_weight = aioi::parse_number(value,name);
        else if (name == "--time-unit") options.time_unit=value;
        else if (name == "--undated-branch-model") options.undated_branch_model=value;
        else if (name == "--dated-max-step") options.dated_max_step=aioi::parse_number(value,name);
        else if (name == "--stem-length") options.stem_length = aioi::parse_number(value,name);
        else if(analysis) {
            if(name=="--parameter-mode") analysis->parameter_mode=value;
            else if(name=="--rate-optimizer") analysis->rate_optimizer=value;
            else if(name=="--dtl-parameters") analysis->dtl_parameters=value;
            else if(name=="--root-search") analysis->root_search=value;
            else if(name=="--topology-moves") analysis->search.topology_moves=value;
            else if(name=="--freerate-scale-step") {
                if(value!="on" && value!="off") aioi::invalid("--freerate-scale-step must be on or off");
                if(std::string_view(argv[1])!="infer") aioi::unsupported("--freerate-scale-step is an infer option");
                analysis->search.freerate_scale_step=value=="on";
            }
            else if(name=="--positive-start-tree") {
                if(value!="input"&&value!="fitted") aioi::invalid("--positive-start-tree must be input or fitted");
                analysis->fitted_positive_start=value=="fitted";
            }
            else if(name=="--nni-batching") {
                if(value!="on"&&value!="off"&&value!="positive-start")
                    aioi::invalid("--nni-batching must be on, off or positive-start");
                analysis->batch_nni_positive_start_only=value=="positive-start";
                analysis->search.nni_batching=value!="off";
            }
            else if(name=="--spr-staging") {
                if(value!="on"&&value!="off"&&value!="radius4-then-full"&&value!="radius4-adaptive")
                    aioi::invalid("--spr-staging must be on, off, radius4-then-full or radius4-adaptive");
                analysis->search.spr_staging=value=="on";
                analysis->search.spr_adaptive_fitting=value=="radius4-adaptive";
                analysis->search.spr_expand_on_stall=(value=="radius4-then-full"||analysis->search.spr_adaptive_fitting);
            }
            else if(name=="--spr-stop-gain") {
                analysis->search.spr_stop_gain=aioi::parse_number(value,name);
                if(analysis->search.spr_stop_gain<0) aioi::invalid("--spr-stop-gain must be nonnegative");
            }
            else if(name=="--spr-batching") {
                if(value!="on"&&value!="off") aioi::invalid("--spr-batching must be on or off");
                analysis->search.spr_batching=value=="on";
            }
            else if(name=="--nni-prefit") {
                if(value!="on"&&value!="off") aioi::invalid("--nni-prefit must be on or off");
                analysis->search.nni_prefit=value=="on";
            }
            else if(name=="--spr-radius"||name=="--candidate-refinements") {
                const double n=aioi::parse_number(value,name);if(n<0||n>1000000||std::floor(n)!=n) aioi::invalid("Search control must be an integer in [0,1000000]");
                if(name=="--spr-radius") analysis->search.spr_radius=static_cast<std::size_t>(n);else analysis->search.candidate_refinements=static_cast<std::size_t>(n);
            }
            else if(name=="--initial-model") analysis->initial_model=value;
            else if(name=="--initial-model-file") analysis->initial_model_file=value;
            else if(name=="--initial-model-mode") analysis->initial_model_mode=value;
            else if(name=="--write-model") analysis->write_model=value;
            else if(name=="--prefix") analysis->prefix=value;
            else if(name=="--terminal-nni") {
                if(value!="auto" && value!="on" && value!="off") aioi::invalid("--terminal-nni must be auto, on or off");
                analysis->terminal_nni=value;
            }
            else if(name=="--root-model") {
                if(value!="circulation" && value!="unrest" && value!="nq.pfam" && value!="synonymous-cycle") aioi::invalid("--root-model must be circulation, unrest, nq.pfam or synonymous-cycle");
                analysis->root_model=value;
            }
            else if(name=="--root-cycles") {
                if(value!="1" && value!="3") aioi::invalid("--root-cycles must be 1 or 3");
                analysis->root_cycles=value=="1" ? 1 : 3;
            }
            else if(name=="--root-evidence") {
                if(value!="auto" && value!="reconciliation" && value!="sequence" && value!="joint")
                    aioi::invalid("--root-evidence must be auto, reconciliation, sequence or joint");
                analysis->root_evidence=value;
            }
            else if(name=="--event-support") {
                if(value=="dx") analysis->supported_events=aioi::SupportedEvents::dx;
                else if(value=="dtx") analysis->supported_events=aioi::SupportedEvents::dtx;
                else if(value=="off") analysis->supported_events=aioi::SupportedEvents::off;
                else aioi::invalid("--event-support must be dx, dtx or off");
            }
            else if(name=="--support-roots") {
                if(value!="mixed" && value!="fixed") aioi::invalid("--support-roots must be mixed or fixed");
                analysis->mix_loss_roots=value=="mixed";
            }
            else if(name=="--support-draws"||name=="--support-seed") {
                const double n=aioi::parse_number(value,name);
                const double upper=name=="--support-draws"?65536.:4294967295.;
                if(n<0||n>upper||std::floor(n)!=n) aioi::invalid(name+" outside its unsigned integer range");
                if(name=="--support-draws") analysis->loss_support_draws=static_cast<std::size_t>(n);
                else analysis->loss_support_seed=static_cast<std::uint32_t>(n);
            }
            else if(name=="--traceback-mode") analysis->traceback_mode=value;
            else if(name=="--memory-limit") analysis->memory_limit=aioi::parse_memory_size(value);
            else if(name=="--profile-timing") analysis->profile_timing=value;
            else if(name=="--progress-log") {if(value.empty()) aioi::invalid("progress-log requires a nonempty path");analysis->progress_log=value;}
            else if(name=="--progress-interval") {const double n=aioi::parse_number(value,name);if(n<.001||n>86400) aioi::invalid("progress-interval must be in [0.001,86400] seconds");analysis->progress_interval=n;}
            else if(name=="--threads") {
                const double n=aioi::parse_number(value,name);
                if(n<1 || n>std::numeric_limits<unsigned>::max() || std::floor(n)!=n) aioi::invalid("--threads requires a positive integer");
                analysis->threads=static_cast<unsigned>(n);
            }
            else if(name=="--seed") {if(value!="0") aioi::unsupported("Deterministic baseline supports --seed 0 only");}
            else if(name=="--branch-optimization") {if(value!="on"&&value!="off") aioi::invalid("branch-optimization must be on or off");analysis->search.optimize_branches=value=="on";}
            else if(name=="--sequence-seed") {
                if(value!="on"&&value!="off"&&value!="screened") aioi::invalid("sequence-seed must be on, off or screened");
                analysis->sequence_seed=value!="off";
                analysis->screen_sequence_seed=value=="screened";
            }
            else if(name=="--root-eta-profile") {if(value!="on"&&value!="off") aioi::invalid("root-eta-profile must be on or off");analysis->root_eta_profile=value=="on";}
            else if(name=="--root-support") {if(value!="conditional"&&value!="off") aioi::unsupported("root-support must be conditional or off");analysis->root_support=value=="conditional";}
            else if(name=="--root-cache-mib"||name=="--inside-cache-mib") {
                const double n=aioi::parse_number(value,name);
                if(n<0||n>16384||std::floor(n)!=n) aioi::invalid(name+" must be an integer in [0,16384]");
                constexpr std::size_t unit=1024*1024;
                if(n>static_cast<double>(std::numeric_limits<std::size_t>::max()/unit)) aioi::invalid(name+" exceeds addressable size");
                if(name=="--root-cache-mib") analysis->search.root_cache={static_cast<std::size_t>(n)*unit,static_cast<std::size_t>(n)*64};
                else analysis->search.inside_cache={static_cast<std::size_t>(n)*unit,static_cast<std::size_t>(n)*64};
            }
            else if(name=="--x-draws") {
                const double n=aioi::parse_number(value,name);
                if(n<0 || n>65536 || std::floor(n)!=n) aioi::invalid("x-draws must be an integer in [0,65536]");
                analysis->x_draws=static_cast<std::size_t>(n);
            }
            else if(name=="--x-posterior") analysis->x_posterior=value;
            else if(name=="--x-root-mixture") {
                if(value!="on" && value!="off" && value!="shape" && value!="beta")
                    aioi::unsupported("x-root-mixture must be on, shape, beta or off");
                analysis->x_root_mixture=value!="off";
                analysis->copy_background=value=="shape";
                analysis->beta_profile=value=="beta";
            }
            else if(name=="--x-scope-profile") {
                if(value!="on" && value!="nni" && value!="off") aioi::unsupported("x-scope-profile must be on, nni or off");
                analysis->x_scope_profile=value!="off";
                analysis->x_scope_nni=value=="nni";
            }
            else if(name=="--conversion-local-nni") {
                if(value!="on" && value!="off") aioi::invalid("conversion-local-nni must be on or off");
                analysis->conversion_local_nni=value=="on";
            }
            else if(name=="--conversion-refit") {
                if(value!="on" && value!="off") aioi::invalid("conversion-refit must be on or off");
                analysis->conversion_refit=value=="on";
            }
            else if(name=="--conversion-ancestry") {
                if(value!="lca" && value!="expanded") aioi::invalid("conversion-ancestry must be lca or expanded");
                analysis->conversion_expanded=value=="expanded";
            }
            else if(name=="--conversion-guide") {
                if(value!="on" && value!="off") aioi::invalid("conversion-guide must be on or off");
                analysis->conversion_guide=value=="on";
            }
            else if(name=="--conversion-search") {
                if(value!="off" && value!="control" && value!="terminal" && value!="recurrent" && value!="ancestral" && value!="both")
                    aioi::unsupported("conversion-search must be off, control, terminal, ancestral, both or recurrent");
                analysis->conversion_search=value;
            }
            else if(name=="--conversion-profile") {
                if(value!="on" && value!="off" && value!="recurrent" && value!="ancestral" && value!="both")
                    aioi::unsupported("conversion-profile must be on, ancestral, both, recurrent or off");
                analysis->conversion_profile=value=="on" || value=="both";
                analysis->recurrent_conversion=value=="recurrent";
                analysis->ancestral_conversion=value=="ancestral" || value=="both";
            }
            else if(name=="--conversion-mean-length") {
                const double n=aioi::parse_number(value,name);
                if(!(n>1)) aioi::invalid("conversion-mean-length must exceed one");
                analysis->conversion_mean_length=n;
            }
            else if(name=="--conversion-distance") {
                const double n=aioi::parse_number(value,name);
                if(!(n>0)) aioi::invalid("conversion-distance must be positive");
                analysis->conversion_distance=n;
            }
            else if(name=="--local-msc") {if(value!="off"&&value!="diagnostic"&&value!="select") aioi::unsupported("local-msc must be off, diagnostic or select");analysis->local_msc=value;}
            else if(name=="--local-msc-mean") {const double n=aioi::parse_number(value,name);if(n<.01||n>10) aioi::invalid("local-msc-mean must be in [0.01,10]");analysis->local_msc_mean=n;}
            else if(name=="--local-msc-windows") {const double n=aioi::parse_number(value,name);if(n<1||n>64||std::floor(n)!=n) aioi::invalid("local-msc-windows must be an integer in [1,64]");analysis->local_msc_windows=static_cast<std::size_t>(n);}
            else if(name=="--msc-eta") {if(value!="off"&&value!="proposal"&&value!="regularized") aioi::unsupported("msc-eta must be off, proposal or regularized");analysis->msc_eta=value;}
            else if(name=="--msc-eta-strength") {const double n=aioi::parse_number(value,name);if(n<0||n>1e6) aioi::invalid("msc-eta-strength must be in [0,1000000]");analysis->msc_eta_strength=n;}
            else if(name=="--event-inference") {if(value!="off"&&value!="conditional"&&value!="marginal") aioi::unsupported("event-inference must be off, conditional or marginal");analysis->event_decision.mode=value;}
            else if(name=="--event-decoder") {if(value!="viterbi"&&value!="sampled") aioi::unsupported("event-decoder must be viterbi or sampled");analysis->event_decision.decoder=value;}
            else if(name=="--event-candidates") {const double n=aioi::parse_number(value,name);if(n<1||n>4096||std::floor(n)!=n) aioi::invalid("event-candidates must be an integer in [1,4096]");analysis->event_decision.candidates=static_cast<std::size_t>(n);}
            else if(name=="--event-x-beta") {const double n=aioi::parse_number(value,name);if(n<1||n>4) aioi::invalid("event-x-beta must be in [1,4]");analysis->event_decision.x_beta=n;}
            else if(name=="--event-stability") {const double n=aioi::parse_number(value,name);if(n<0||n>1) aioi::invalid("event-stability must be in [0,1]");analysis->event_decision.stability_margin=n;}
            else if(name=="--event-draws"||name=="--event-refit-rounds"||name=="--event-seed") {
                const double n=aioi::parse_number(value,name);const double upper=name=="--event-draws"?65536:name=="--event-refit-rounds"?4:4294967295.;
                if(n<0||n>upper||std::floor(n)!=n||(name=="--event-draws"&&n<1)) aioi::invalid("Event control outside its integer range");
                if(name=="--event-draws") analysis->event_decision.draws=static_cast<std::size_t>(n);
                else if(name=="--event-refit-rounds") analysis->event_decision.refit_rounds=static_cast<std::size_t>(n);
                else analysis->event_decision.seed=static_cast<std::uint64_t>(n);
            }
            else if(name=="--x-penalty") {const double n=aioi::parse_number(value,name);if(n<0||n>1e6) aioi::invalid("x-penalty must be in [0,1000000]");analysis->x_penalty=n;}
            else if(name=="--max-cpu-seconds") analysis->max_cpu_seconds=aioi::parse_number(value,name);
            else if(name=="--dtlx-boundary-wall-fraction") {
                if(value=="off") analysis->use_default_dtlx_boundary_wall_fraction=false;
                else analysis->dtlx_boundary_wall_fraction=aioi::parse_number(value,name);
            }
            else if(name=="--max-wall-seconds") analysis->max_wall_seconds=aioi::parse_number(value,name);
            else if(name=="--max-evaluations"||name=="--max-rounds") {
                // Leave headroom for the DTLX boundary budget's multiply by3.
                // Defaults and the round limit are unchanged; long explicit
                // inference runs may exceed the former100million trial cap.
                const double upper=name=="--max-evaluations"?std::min(1000000000000.0,static_cast<double>(std::numeric_limits<std::size_t>::max()/4)):100000000.0;
                const double n=aioi::parse_number(value,name);if(n<1||n>upper||std::floor(n)!=n) aioi::invalid(name+" must be an integer in [1,"+std::to_string(static_cast<std::size_t>(upper))+"]");
                if(name=="--max-evaluations") {
                    analysis->automatic_evaluations=false;analysis->search.max_evaluations=static_cast<std::size_t>(n);
                } else {
                    analysis->automatic_rounds=false;analysis->search.max_rounds=static_cast<std::size_t>(n);
                }
            } else if(name=="--codon-frequencies"||name=="--frequencies"||name=="--exchangeabilities"||name=="--free-rate-rates"||name=="--free-rate-weights") {
                // parse_model permits at most 1024 rate categories. Bound
                // saved arguments before expanding a comma-separated list.
                if(std::count(value.begin(),value.end(),',')>=1024) aioi::invalid("Too many values for "+name);
                std::vector<double> values;std::size_t begin=0;
                while(true) {const auto end=value.find(',',begin);values.push_back(aioi::parse_number(value.substr(begin,end==std::string::npos?end:end-begin),name));if(end==std::string::npos) break;begin=end+1;}
                if(name=="--codon-frequencies") analysis->substitution.codon_composition=std::move(values);
                else if(name=="--frequencies") analysis->substitution.frequencies=std::move(values);
                else if(name=="--exchangeabilities") analysis->substitution.exchangeabilities=std::move(values);
                else if(name=="--free-rate-rates") analysis->substitution.free_rate_rates=std::move(values);
                else analysis->substitution.free_rate_weights=std::move(values);
            } else if(name=="--kappa") analysis->substitution.kappa=aioi::parse_number(value,name);
            else if(name=="--omega") analysis->substitution.omega=aioi::parse_number(value,name);
            else if(name=="--gamma-shape") analysis->substitution.gamma_shape=aioi::parse_number(value,name);
            else if(name=="--invariant-fraction") analysis->substitution.invariant_fraction=aioi::parse_number(value,name);
        }
    }
    if(replay) {
        if(replay->run.empty() || !analysis->prefix || analysis->prefix->empty())
            aioi::invalid("support requires --run and --prefix");
        if(!analysis->loss_support_draws) aioi::invalid("support requires positive draws");
        return options;
    }
    if (options.species_tree.empty() || options.gene_tree.empty() || options.alignment.empty() || options.mapping.empty())
        aioi::invalid("Requires --species-tree, --gene-tree, --alignment and --mapping");
    return options;
}
// A single live command can supply several component-heavy paths before
// --memory-limit. Admit the first conversions together, without constructing
// paths or duplicating the parser's list of path options. Saved arguments
// have their own reservation against the replay budget.
void check_argument_paths(int argc,char** argv) {
    const char* limit=nullptr;
    std::size_t bytes=0;
    bool overlong=false;
    for(int i=2;i<argc;++i) {
        const std::string_view arg=argv[i];
        if(arg=="--memory-limit" && i+1<argc && !std::string_view(argv[i+1]).starts_with("--"))
            limit=argv[i+1];
        if(arg.find('/')!=arg.npos) {
            overlong|=arg.size()>=PATH_MAX;
            bytes=aioi::detail::support_add(bytes,aioi::detail::path_storage(arg));
        }
    }
    // Ordinary path arguments fit in the input-loading reserve. Preserve
    // option-error precedence for them, even under an impossible budget.
    if(!limit || !overlong) return;
    if(aioi::detail::support_add(aioi::process_resident_bytes().value_or(0),bytes)>aioi::parse_memory_size(limit))
        throw aioi::Error(aioi::ExitCode::resource,"memory-limit cannot accommodate argument path components, observed peak "+
                          std::to_string(aioi::process_peak_bytes())+" bytes");
}
int run(int argc, char** argv) {
    if (argc == 1 || (argc == 2 && (std::string_view(argv[1]) == "--help" || std::string_view(argv[1]) == "-h"))) { help(); return 0; }
    const std::string command = argv[1];
    if(command=="evaluate" || command=="infer" || command=="support") check_argument_paths(argc,argv);
    if (argc == 3 && std::string_view(argv[2]) == "--help" && (command == "validate"||command=="evaluate"||command=="infer"||command=="reconcile"||command=="support")) { help(); return 0; }
    if (command == "--version") {
        if (argc != 2) aioi::invalid("--version takes no arguments");
        std::cout << "aioi " << aioi::software_version << " commit=unversioned backend=adaptive-CPU-double verifier=BEAGLE-4.1.0-CPU-double schema=0.1.0 spec=0.3.0 milestone=DNA-AA-undated-baseline\n";
    } else if (command == "validate") {
        std::cout << aioi::validation_json(aioi::validate_inputs(arguments(argc,argv)));
    } else if(command=="evaluate"||command=="infer") {
        aioi::AnalysisOptions options;options.search.topology_moves="spr";
        options.automatic_evaluations=options.automatic_rounds=command=="infer";
        options.input=arguments(argc,argv,&options);
        for(int i=0;i<argc;++i) options.arguments.emplace_back(argv[i]);
        if(command=="infer"&&options.input.reconciliation=="none"&&options.search.topology_moves=="spr"&&
           std::find(options.arguments.begin(),options.arguments.end(),"--spr-radius")==options.arguments.end())
            options.search.spr_radius=4;
        options.monitor_signals=true;
        return aioi::run_analysis(options,command=="infer");
    } else if(command=="support") {
        aioi::AnalysisOptions options;
        aioi::detail::SupportOptions replay;
        arguments(argc,argv,&options,&replay);
        options.arguments.assign(argv,argv+argc);
        return aioi::detail::run_support(std::move(options),replay);
    } else if (command == "reconcile") {return aioi::restore_history(argc,argv);
    } else if (command == "models") {
        if (argc != 2) aioi::unsupported("models takes no options in M0");
        std::cout << R"({"software_name":"aioi","software_version":)" << aioi::json_string(aioi::software_version) << R"(,"schema_version":"0.1.0","model_id":"catalogue","validation_only":false,"likelihood_models":["JC","HKY","GTR","LG","WAG","GY94","MG94"],"root_sequence_models":["circulation","unrest","nq.pfam","synonymous-cycle"],"likelihood_asrv":["+Gk","+Rk","+I"],"reconciliation_models":["undated_DL","undated_DLX_X1","undated_DTL","undated_DTLX_X1","dated_DL","dated_DLX_X1","dated_DTL","dated_DTLX_X1","experimental_scaled_undated"],"parameter_modes":["fixed","ml"],"validated_syntax":{"dna":["JC","HKY","GTR"],"aa":["LG","WAG","JTT"],"codon":["GY94+F1X4","GY94+F3X4","GY94+F61","MG94+F1X4","MG94+F3X4"],"asrv":["+Gk","+Rk","+I"],"aa_frequencies":["+F","+FO"]}})" << '\n';
    } else if (command == "resources") {
        if (argc != 2) aioi::unsupported("resources takes no options in M0");
        std::cout << aioi::beagle_resources_json();
    } else aioi::unsupported(command + " is not implemented; no analysis was executed");
    return 0;
}
}
aioi::AnalysisOptions aioi::detail::recorded_arguments(const Json& args) {
    AnalysisOptions options;
    if(args.array().size()<2 || args.array().size()>1024) invalid("Invalid saved argument list");
    for(const auto& value:args.array()) {
        if(value.string().find('\0')!=std::string::npos) invalid("Invalid saved argument");
        options.arguments.push_back(value.string());
    }
    if(options.arguments[1]!="evaluate" && options.arguments[1]!="infer")
        invalid("Expected a saved evaluate or infer run");
    options.search.topology_moves="spr";
    options.automatic_evaluations=options.automatic_rounds=options.arguments[1]=="infer";
    std::vector<char*> argv;
    for(auto& arg:options.arguments) argv.push_back(arg.data());
    options.input=arguments(static_cast<int>(argv.size()),argv.data(),&options);
    return options;
}

int main(int argc, char** argv) {
    try { return run(argc,argv); }
    catch (const aioi::Error& error) { std::cerr << "aioi: " << error.what() << '\n'; return static_cast<int>(error.code()); }
    catch (const std::bad_alloc&) { std::cerr << "aioi: insufficient memory\n"; return 5; }
    catch (const std::exception& error) { std::cerr << "aioi: internal failure: " << error.what() << '\n'; return 4; }
}
