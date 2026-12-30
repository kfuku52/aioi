cmake_minimum_required(VERSION 3.20)
set(work "${CMAKE_CURRENT_BINARY_DIR}/support-deadline")
file(REMOVE_RECURSE "${work}")
file(MAKE_DIRECTORY "${work}")
file(WRITE "${work}/s" "((A,B),(C,(D,E)));\n")
file(WRITE "${work}/g" "((d:.1,b:.1):.3,(c:.13,(a:.2,e:.2):.7):.4);\n")
file(WRITE "${work}/a" ">a\nACGTACGA\n>b\nTTGTATTA\n>c\nGGTTCCGT\n>d\nTGGGTAAC\n>e\nAACTAGCT\n")
file(WRITE "${work}/m" "gene\tspecies\na\tA\nb\tB\nc\tC\nd\tD\ne\tA\n")
file(WRITE "${work}/q" "species\tsource\tdetection_prob\nA\tgenome\t0.81\nE\tgenome\t0.29\n")
set(accepted "")
foreach(mode IN ITEMS sequence_seed sequence_seed_probe wall-probe)
    if(mode STREQUAL "wall-probe")
        set(stage sequence_seed_probe)
        set(limit max-wall-seconds)
        set(seconds 2)
    else()
        set(stage "${mode}")
        set(limit max-cpu-seconds)
        set(seconds 20)
    endif()
    # Advance the process clock at the real auxiliary stage's progress
    # snapshot. Preserve all search counters, stops and likelihoods.
    execute_process(COMMAND "${CMAKE_COMMAND}" -E env "DYLD_INSERT_LIBRARIES=${FAULT_LIBRARY}"
        "AIOI_TEST_FS_FAULT=${mode}" "${AIOI_EXECUTABLE}" infer --species-tree s --gene-tree g
        --alignment a --mapping m --species-quality q --default-detection .77 --datatype dna
        --reconciliation DTLX --model JC --x-rate fixed:.2 --terminal-nni off "--${limit}" "${seconds}"
        --progress-log "${mode}.log" --prefix "${mode}" WORKING_DIRECTORY "${work}"
        RESULT_VARIABLE code OUTPUT_VARIABLE record ERROR_VARIABLE error)
    string(JSON n LENGTH "${record}" search_budget stages)
    math(EXPR last "${n}-1")
    string(JSON final GET "${record}" search_budget stages ${last} stage)
    string(JSON reason GET "${record}" search_budget stages ${last} stop_reason)
    string(JSON primary GET "${record}" search_budget stages 0 stop_reason)
    if(NOT code STREQUAL "6" OR NOT final STREQUAL stage OR NOT reason STREQUAL limit
       OR NOT primary STREQUAL "no-improving-tested-move")
        message(FATAL_ERROR "Failed to expire in ${stage}: ${code} ${final} ${reason} ${primary} ${error}")
    endif()
    # Use the prior unbound layout. Require opt-in for the actual timeout,
    # then contradict only the overall outcome to mimic a promoted fit.
    string(JSON old REMOVE "${record}" support_fit_sha256)
    string(JSON old REMOVE "${old}" outputs support_sampling)
    string(JSON old SET "${old}" software_version "\"0.1.75-dev\"")
    file(WRITE "${work}/legacy.json" "${old}")
    execute_process(COMMAND "${AIOI_EXECUTABLE}" support --run legacy.json --allow-partial --prefix "${mode}-partial"
        WORKING_DIRECTORY "${work}" OUTPUT_QUIET COMMAND_ERROR_IS_FATAL ANY)
    string(JSON bad SET "${old}" status "\"success\"")
    string(JSON bad SET "${bad}" exit_code 0)
    string(JSON bad SET "${bad}" search stop_reason "\"${primary}\"")
    file(WRITE "${work}/promoted.json" "${bad}")
    execute_process(COMMAND "${AIOI_EXECUTABLE}" support --run promoted.json --prefix "${mode}-bad"
        WORKING_DIRECTORY "${work}" RESULT_VARIABLE code OUTPUT_VARIABLE output ERROR_VARIABLE error)
    if(NOT code STREQUAL "2" OR output OR EXISTS "${work}/${mode}-bad.support.json")
        list(APPEND accepted "${mode} (${code})")
    endif()
    execute_process(COMMAND "${AIOI_EXECUTABLE}" support --run promoted.json --allow-partial --prefix "${mode}-bad-partial"
        WORKING_DIRECTORY "${work}" RESULT_VARIABLE code OUTPUT_VARIABLE output ERROR_VARIABLE error)
    if(NOT code STREQUAL "2" OR output OR EXISTS "${work}/${mode}-bad-partial.support.json")
        list(APPEND accepted "${mode} with --allow-partial (${code})")
    endif()
endforeach()
if(accepted)
    message(FATAL_ERROR "Promoted globally expired auxiliary searches: ${accepted}")
endif()
