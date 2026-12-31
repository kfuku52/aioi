cmake_minimum_required(VERSION 3.20)
project(aioi VERSION 0.1.78 LANGUAGES CXX)

include(CTest)
include(GNUInstallDirs)
option(AIOI_ENABLE_REFERENCE_TESTS "Run development-only Python mathematical oracles" OFF)
option(AIOI_ENABLE_SANITIZERS "Enable AddressSanitizer and UndefinedBehaviorSanitizer" OFF)
option(AIOI_BUILD_BENCHMARKS "Build development-only deterministic CPU benchmark" OFF)
option(AIOI_ENABLE_COMPACT_TIPS "Use exact compact BEAGLE states for unambiguous tips" ON)
find_package(Threads REQUIRED)
find_package(ZLIB REQUIRED)
include(cmake/Beagle.cmake)

add_library(aioi_core
    src/version.cpp
    src/tree/newick.cpp
    src/io/input.cpp
    src/io/gzip.cpp
    src/io/model_start.cpp
    src/observation/quality.cpp
    src/io/validation.cpp
    src/search/terminal_nni.cpp
    src/sequence/codon.cpp
    src/sequence/conversion.cpp
    src/search/conversion.cpp
    src/sequence/mixture_roots.cpp
    src/sequence/directional.cpp
    src/sequence/nonreversible_roots.cpp
    src/sequence/spr_likelihood.cpp
    src/sequence/likelihood.cpp
    src/reconciliation/dated.cpp
    src/reconciliation/dtl_graft.cpp
    src/reconciliation/undated.cpp
    src/reconciliation/x1_profile.cpp
    src/reconciliation/x1_hierarchy.cpp
    src/io/json.cpp
    src/cli/history_io.cpp
    src/reconciliation/event_decision.cpp
    src/reconciliation/history.cpp
    src/reconciliation/history_replay.cpp
    src/reconciliation/history_document.cpp
    src/reconciliation/dl_derivation.cpp
    src/reconciliation/dl_replay.cpp
    src/reconciliation/positive_recipients.cpp
    src/reconciliation/paired_recipients.cpp
    src/research/local_msc.cpp
    src/search/spr_dtl_scores.cpp
    src/search/nni.cpp
    src/search/nni_candidates.cpp
    src/search/spr_candidates.cpp
    src/search/root_candidates.cpp
    src/search/mad_rooting.cpp
    src/search/tree_update.cpp
    src/search/optimize.cpp
    src/search/parameters.cpp
    src/search/free_rate_restart.cpp
    src/io/output.cpp
    src/io/sha256.cpp
    src/numerics/cpu_budget.cpp
    src/numerics/timing.cpp
    src/numerics/progress.cpp
    src/numerics/memory.cpp
    src/numerics/dense_lu.cpp
    src/numerics/tree_transfer_solve.cpp
    src/cli/analysis.cpp
    src/cli/analysis_sampling.cpp
    src/cli/analysis_sampling.hpp
    src/cli/analysis_settings.hpp
    src/cli/root_support.hpp
    src/cli/search_interrupt.hpp
    src/cli/support.hpp
    include/aioi/detail/streamed_output.hpp
    include/aioi/detail/support_memory.hpp
    include/aioi/detail/cpu_budget.hpp
)
target_link_libraries(aioi_core PRIVATE aioi_beagle ${CMAKE_DL_LIBS} Threads::Threads ZLIB::ZLIB)
if(CMAKE_SYSTEM_NAME STREQUAL "Linux")
    include(CheckCXXSymbolExists)
    check_cxx_symbol_exists(renameat2 "stdio.h" AIOI_HAVE_RENAMEAT2)
    if(AIOI_HAVE_RENAMEAT2)
        target_compile_definitions(aioi_core PRIVATE AIOI_HAVE_RENAMEAT2=1)
    endif()
endif()
add_dependencies(aioi_core aioi_beagle_cpu)
# Respect the portable SIMD option for both the plugin and native AA rows.
target_compile_definitions(aioi_core PRIVATE AIOI_NATIVE_AVX20_ENABLED=$<BOOL:${aioi_beagle_avx20}>)
target_compile_features(aioi_core PUBLIC cxx_std_20)
set_property(SOURCE src/version.cpp APPEND PROPERTY COMPILE_DEFINITIONS
    "AIOI_SOFTWARE_VERSION=\"${PROJECT_VERSION}-dev\"")
target_compile_options(aioi_core PUBLIC ${aioi_x86_fp_options})
# Beagle.cmake enables avx20 only on x86-64 with SIMD and compiler support.
# Match Shirokane's entire cached flag string without parsing a shell or list.
function(aioi_lg_branch_flags_allowed out flags avx20 version)
    if(flags STREQUAL "" OR
       (avx20 AND version MATCHES "^13\\." AND flags STREQUAL "-I/usr/local/include"))
        set(${out} ON PARENT_SCOPE)
    else()
        set(${out} OFF PARENT_SCOPE)
    endif()
endfunction()

if(BUILD_TESTING)
    function(aioi_expect_lg_flags expected flags avx20 version)
        aioi_lg_branch_flags_allowed(actual "${flags}" "${avx20}" "${version}")
        if(NOT actual STREQUAL expected)
            message(FATAL_ERROR "Unexpected LG branch eligibility for '${flags}' (AVX20=${avx20}, GCC ${version})")
        endif()
    endfunction()
    aioi_expect_lg_flags(ON  "" OFF 12.3)
    aioi_expect_lg_flags(ON  "-I/usr/local/include" ON 13.2)
    aioi_expect_lg_flags(OFF "-I/usr/local/include" OFF 13.2)
    aioi_expect_lg_flags(OFF "-I/usr/local/include" ON 14.1)
    aioi_expect_lg_flags(OFF "-I/usr/include" ON 13.2)
    aioi_expect_lg_flags(OFF "-I /usr/local/include" ON 13.2)
    aioi_expect_lg_flags(OFF "-I/usr/local/include -I/usr/local/include" ON 13.2)
    aioi_expect_lg_flags(OFF "-I/usr/local/include;-ffast-math" ON 13.2)
    aioi_expect_lg_flags(OFF "-I/usr/local/include&&true" ON 13.2)
    aioi_expect_lg_flags(OFF "-I/usr/local/include -ffast-math" ON 13.2)
    aioi_expect_lg_flags(OFF "-fsanitize=address" ON 13.2)
endif()

aioi_lg_branch_flags_allowed(aioi_lg_flags_ok "${CMAKE_CXX_FLAGS}" "${aioi_beagle_avx20}" "${CMAKE_CXX_COMPILER_VERSION}")
if(CMAKE_SYSTEM_NAME STREQUAL "Linux" AND CMAKE_CXX_COMPILER_ID STREQUAL "GNU" AND
   aioi_lg_flags_ok AND CMAKE_CXX_FLAGS_RELEASE STREQUAL "-O3 -DNDEBUG" AND NOT AIOI_ENABLE_SANITIZERS)
    set_property(SOURCE src/sequence/likelihood.cpp APPEND PROPERTY COMPILE_DEFINITIONS
        "$<$<CONFIG:Release>:AIOI_LG_BRANCH_PROFILE_RELEASE=1>")
endif()
if(CMAKE_SYSTEM_NAME STREQUAL "Linux" AND CMAKE_SYSTEM_PROCESSOR MATCHES "^(aarch64|arm64)$" AND
   CMAKE_CXX_COMPILER_ID STREQUAL "GNU" AND CMAKE_CXX_COMPILER_VERSION MATCHES "^13\\." AND
   CMAKE_CXX_FLAGS_RELEASE STREQUAL "-O3 -DNDEBUG" AND NOT AIOI_ENABLE_SANITIZERS)
    # Include-path options supplied by the cluster do not change FP contraction.
    separate_arguments(aioi_arm_release_flags NATIVE_COMMAND "${CMAKE_CXX_FLAGS}")
    list(FILTER aioi_arm_release_flags EXCLUDE REGEX "^-I.+$")
    if(NOT aioi_arm_release_flags)
        set_property(SOURCE src/sequence/likelihood.cpp src/sequence/spr_likelihood.cpp src/numerics/dense_lu.cpp
            src/search/nni.cpp APPEND PROPERTY COMPILE_DEFINITIONS
            "$<$<CONFIG:Release>:AIOI_ARM_ORDERED_RELEASE=1>")
    endif()
endif()
# AppleClang's scalar 20-state spectral dot product contracts a different
# suffix under -O1, UBSan, or a custom FP mode. Match its two verified
# configurations for the ordered likelihood and SPR projections.
if(CMAKE_CXX_COMPILER_ID STREQUAL "AppleClang" AND CMAKE_CXX_FLAGS STREQUAL "" AND NOT AIOI_ENABLE_SANITIZERS)
    if(CMAKE_CXX_FLAGS_RELEASE STREQUAL "-O3 -DNDEBUG")
        set_property(SOURCE src/sequence/likelihood.cpp src/sequence/spr_likelihood.cpp src/search/nni.cpp
            tests/unit/sequence_branch_tests.cpp
            APPEND PROPERTY COMPILE_DEFINITIONS "$<$<CONFIG:Release>:AIOI_ORDERED_APPLE_TRANSITION=1>")
    endif()
    if(CMAKE_CXX_FLAGS_RELWITHDEBINFO STREQUAL "-O2 -g -DNDEBUG")
        set_property(SOURCE src/sequence/likelihood.cpp APPEND PROPERTY COMPILE_DEFINITIONS
            "$<$<CONFIG:RelWithDebInfo>:AIOI_ORDERED_APPLE_TRANSITION=1>")
    endif()
endif()
target_compile_definitions(aioi_core PRIVATE AIOI_ENABLE_COMPACT_TIPS=$<BOOL:${AIOI_ENABLE_COMPACT_TIPS}>)
set_target_properties(aioi_core PROPERTIES CXX_EXTENSIONS OFF)
target_include_directories(aioi_core PUBLIC include PRIVATE cmake)
target_compile_options(aioi_core PRIVATE
    $<$<CXX_COMPILER_ID:GNU,Clang,AppleClang>:-Wall;-Wextra;-Wpedantic;-Wconversion;-Wshadow>
)

add_executable(aioi
    src/cli/main.cpp
    src/cli/support.cpp
    src/cli/support_source.hpp
    src/cli/support_source.cpp
    src/cli/support_inputs.cpp
    src/cli/support_fit.cpp
    src/cli/support_roots.cpp
)
target_link_libraries(aioi PRIVATE aioi_core)
if(BUILD_TESTING)
    add_executable(aioi_model_start_tests tests/unit/model_start_tests.cpp)
    target_link_libraries(aioi_model_start_tests PRIVATE aioi_core)
    add_test(NAME model_start_correctness COMMAND aioi_model_start_tests)
    add_executable(aioi_cpu_budget_tests tests/unit/cpu_budget_tests.cpp)
    target_link_libraries(aioi_cpu_budget_tests PRIVATE aioi_core)
    add_test(NAME cpu_budget_correctness COMMAND aioi_cpu_budget_tests)
    add_executable(aioi_memory_budget_tests tests/unit/memory_budget_tests.cpp)
    target_link_libraries(aioi_memory_budget_tests PRIVATE aioi_core)
    if(AIOI_ENABLE_SANITIZERS)
        target_compile_definitions(aioi_memory_budget_tests PRIVATE AIOI_TEST_SANITIZERS=1)
    endif()
    add_test(NAME memory_budget_correctness COMMAND aioi_memory_budget_tests)
    add_executable(aioi_streaming_allocation_tests tests/unit/streaming_allocation_tests.cpp)
    target_link_libraries(aioi_streaming_allocation_tests PRIVATE aioi_core)
    add_test(NAME streaming_allocation_recovery COMMAND aioi_streaming_allocation_tests)
    add_test(NAME memory_budget_contract COMMAND "${CMAKE_COMMAND}"
        -DAIOI_EXECUTABLE=$<TARGET_FILE:aioi>
        -P "${CMAKE_CURRENT_SOURCE_DIR}/tests/integration/memory_budget_contract.cmake")
    add_executable(aioi_x1_scope_tests tests/unit/x1_scope_tests.cpp)
    target_link_libraries(aioi_x1_scope_tests PRIVATE aioi_core)
    add_test(NAME x1_scope_correctness COMMAND aioi_x1_scope_tests)
    add_executable(aioi_conversion_tests tests/unit/conversion_tests.cpp)
    target_link_libraries(aioi_conversion_tests PRIVATE aioi_core)
    add_test(NAME conversion_correctness COMMAND aioi_conversion_tests)
    add_executable(aioi_event_decision_tests tests/unit/event_decision_tests.cpp)
    target_link_libraries(aioi_event_decision_tests PRIVATE aioi_core)
    add_test(NAME event_decision_signature COMMAND aioi_event_decision_tests)
    foreach(contract IN ITEMS dlx event_decision)
        add_test(NAME ${contract}_contract COMMAND "${CMAKE_COMMAND}"
            "-DAIOI_EXECUTABLE=$<TARGET_FILE:aioi>"
            -P "${CMAKE_CURRENT_SOURCE_DIR}/tests/integration/${contract}_contract.cmake")
    endforeach()
    add_executable(aioi_dtlx_cache_failure_tests tests/unit/dtlx_cache_failure_tests.cpp)
    target_link_libraries(aioi_dtlx_cache_failure_tests PRIVATE aioi_core)
    add_test(NAME dtlx_cache_failure COMMAND aioi_dtlx_cache_failure_tests)
endif()
if(AIOI_BUILD_BENCHMARKS)
    add_executable(aioi_dtl_graft_check benchmarks/free_rate/dtl_graft_check.cpp)
    target_link_libraries(aioi_dtl_graft_check PRIVATE aioi_core)
    add_executable(aioi_r4_model_fit_probe benchmarks/cpu_budget_r4/model_fit_probe.cpp)
    target_link_libraries(aioi_r4_model_fit_probe PRIVATE aioi_core)
    add_executable(aioi_aa_fixture_generator benchmarks/large_aa_full_20261023/generate_aa.cpp)
    target_link_libraries(aioi_aa_fixture_generator PRIVATE aioi_core)
    add_executable(aioi_spr_stream_benchmark benchmarks/spr_stream.cpp)
    target_link_libraries(aioi_spr_stream_benchmark PRIVATE aioi_core)
    add_executable(aioi_efficiency_benchmark benchmarks/efficiency.cpp)
    target_link_libraries(aioi_efficiency_benchmark PRIVATE aioi_core)
    add_executable(aioi_candidate_dp_benchmark benchmarks/candidate_dp.cpp)
    target_compile_definitions(aioi_candidate_dp_benchmark PRIVATE AIOI_CANDIDATE_VIEWS)
    target_link_libraries(aioi_candidate_dp_benchmark PRIVATE aioi_core)
    add_executable(aioi_history_speed_benchmark benchmarks/history_speed.cpp)
    target_link_libraries(aioi_history_speed_benchmark PRIVATE aioi_core)
    add_executable(aioi_x1_within_trial benchmarks/x1_within_trial.cpp)
    target_include_directories(aioi_x1_within_trial PRIVATE src/reconciliation)
    target_link_libraries(aioi_x1_within_trial PRIVATE aioi_core)
    if(BUILD_TESTING)
        add_test(NAME x1_within_trial COMMAND aioi_x1_within_trial --self-test)
    endif()
    add_executable(aioi_fixed_topology_ml benchmarks/fixed_topology_ml.cpp)
    target_link_libraries(aioi_fixed_topology_ml PRIVATE aioi_core)
    add_executable(aioi_rate_gradient_profile benchmarks/rate_gradient_profile.cpp)
    target_link_libraries(aioi_rate_gradient_profile PRIVATE aioi_core)
    add_executable(aioi_nni_stream_benchmark benchmarks/nni_stream.cpp)
    target_link_libraries(aioi_nni_stream_benchmark PRIVATE aioi_core)
    add_executable(aioi_recipient_nni_benchmark benchmarks/recipient_nni.cpp)
    target_link_libraries(aioi_recipient_nni_benchmark PRIVATE aioi_core)
    add_executable(aioi_directional_root_benchmark benchmarks/directional_root.cpp)
    target_link_libraries(aioi_directional_root_benchmark PRIVATE aioi_core)
    add_executable(aioi_final_verifier_benchmark benchmarks/final_verifier.cpp)
    target_link_libraries(aioi_final_verifier_benchmark PRIVATE aioi_core)
    add_executable(aioi_solver_layout_benchmark benchmarks/solver_layout.cpp)
    target_compile_definitions(aioi_solver_layout_benchmark PRIVATE AIOI_SOLVER_PROFILE)
    target_link_libraries(aioi_solver_layout_benchmark PRIVATE aioi_core)
    add_executable(aioi_root_stream_benchmark benchmarks/root_stream.cpp)
    target_link_libraries(aioi_root_stream_benchmark PRIVATE aioi_core)
    add_executable(aioi_timing_benchmark benchmarks/timing_scaling.cpp)
    target_link_libraries(aioi_timing_benchmark PRIVATE aioi_core)
    add_executable(aioi_large_root_benchmark benchmarks/large_root_scaling.cpp)
    target_link_libraries(aioi_large_root_benchmark PRIVATE aioi_core)
    add_executable(aioi_dtlx_reuse_benchmark benchmarks/dtlx_reuse.cpp)
    target_compile_definitions(aioi_dtlx_reuse_benchmark PRIVATE AIOI_REUSE_CONTEXT)
    target_link_libraries(aioi_dtlx_reuse_benchmark PRIVATE aioi_core)
    add_executable(aioi_local_msc_diagnostic benchmarks/local_msc_diagnostic.cpp)
    target_link_libraries(aioi_local_msc_diagnostic PRIVATE aioi_core)
    add_executable(aioi_benchmark benchmarks/first_baseline.cpp)
    target_link_libraries(aioi_benchmark PRIVATE aioi_core)
    add_executable(aioi_dtlx_profile benchmarks/dtlx_profile.cpp)
    target_link_libraries(aioi_dtlx_profile PRIVATE aioi_core)
    add_library(aioi_msc_model STATIC benchmarks/msc_reference.cpp)
    target_compile_definitions(aioi_msc_model PRIVATE AIOI_MSC_REFERENCE_NO_MAIN)
    target_link_libraries(aioi_msc_model PUBLIC aioi_core)
    add_executable(aioi_msc_reference benchmarks/msc_reference.cpp)
    target_link_libraries(aioi_msc_reference PRIVATE aioi_core)
    add_executable(aioi_msc_search benchmarks/msc_search.cpp)
    target_link_libraries(aioi_msc_search PRIVATE aioi_msc_model)
    add_library(aioi_coalescent_model STATIC src/research/coalescent.cpp)
    target_link_libraries(aioi_coalescent_model PUBLIC aioi_core)
    add_executable(aioi_coalescent_reference benchmarks/coalescent_reference.cpp)
    target_link_libraries(aioi_coalescent_reference PRIVATE aioi_coalescent_model)
    add_executable(aioi_msc_unknown_search benchmarks/msc_unknown_search.cpp)
    target_link_libraries(aioi_msc_unknown_search PRIVATE aioi_coalescent_model)
    add_library(aioi_locus_coalescent_model STATIC src/research/locus_coalescent.cpp)
    target_link_libraries(aioi_locus_coalescent_model PUBLIC aioi_coalescent_model)
    add_executable(aioi_locus_msc benchmarks/locus_msc.cpp)
    target_link_libraries(aioi_locus_msc PRIVATE aioi_locus_coalescent_model)
    if(BUILD_TESTING)
        add_executable(aioi_coalescent_tests tests/unit/coalescent_tests.cpp)
        target_link_libraries(aioi_coalescent_tests PRIVATE aioi_coalescent_model)
        add_test(NAME coalescent_correctness COMMAND aioi_coalescent_tests)
        add_executable(aioi_locus_coalescent_tests tests/unit/locus_coalescent_tests.cpp)
        target_link_libraries(aioi_locus_coalescent_tests PRIVATE aioi_locus_coalescent_model)
        add_test(NAME locus_coalescent_correctness COMMAND aioi_locus_coalescent_tests)
    endif()
    if(BUILD_TESTING)
        add_test(NAME msc_search_contract COMMAND "${CMAKE_COMMAND}"
            "-DAIOI_MSC_EXECUTABLE=$<TARGET_FILE:aioi_msc_search>"
            -P "${CMAKE_CURRENT_SOURCE_DIR}/tests/integration/msc_search_contract.cmake")
        add_test(NAME locus_msc_contract COMMAND "${CMAKE_COMMAND}"
            "-DAIOI_LOCUS_EXECUTABLE=$<TARGET_FILE:aioi_locus_msc>"
            -P "${CMAKE_CURRENT_SOURCE_DIR}/tests/integration/locus_msc_contract.cmake")
        add_test(NAME msc_unknown_contract COMMAND "${CMAKE_COMMAND}"
            "-DAIOI_UNKNOWN_EXECUTABLE=$<TARGET_FILE:aioi_msc_unknown_search>"
            -P "${CMAKE_CURRENT_SOURCE_DIR}/tests/integration/msc_unknown_contract.cmake")
    endif()
endif()

if(AIOI_ENABLE_SANITIZERS)
    if(NOT CMAKE_CXX_COMPILER_ID MATCHES "GNU|Clang")
        message(FATAL_ERROR "Sanitizers require a supported GCC or Clang compiler")
    endif()
    target_compile_options(aioi_core PUBLIC -fsanitize=address,undefined -fno-omit-frame-pointer)
    target_link_options(aioi_core PUBLIC -fsanitize=address,undefined)
    foreach(target IN ITEMS aioi_beagle aioi_beagle_cpu)
        target_compile_options(${target} PRIVATE -fsanitize=address,undefined -fno-omit-frame-pointer)
        target_link_options(${target} PRIVATE -fsanitize=address,undefined)
    endforeach()
endif()

if(BUILD_TESTING)
    add_executable(aioi_native_leaf_projection_tests tests/unit/native_leaf_projection_tests.cpp)
    target_link_libraries(aioi_native_leaf_projection_tests PRIVATE aioi_core)
    add_test(NAME native_leaf_projection_exact COMMAND aioi_native_leaf_projection_tests)
    add_executable(aioi_sequence_compact_tests tests/unit/sequence_compact_tests.cpp)
    target_link_libraries(aioi_sequence_compact_tests PRIVATE aioi_core)
    add_test(NAME sequence_compact_correctness COMMAND aioi_sequence_compact_tests)
    if(UNIX)
        add_executable(aioi_beagle_compact_allocation_tests tests/unit/beagle_compact_allocation_tests.cpp)
        target_include_directories(aioi_beagle_compact_allocation_tests BEFORE PRIVATE
            "${CMAKE_BINARY_DIR}/beagle-overlay" "${AIOI_BEAGLE_SOURCE_DIR}" "${AIOI_BEAGLE_SOURCE_DIR}/libhmsbeagle")
        target_compile_features(aioi_beagle_compact_allocation_tests PRIVATE cxx_std_20)
        target_compile_definitions(aioi_beagle_compact_allocation_tests PRIVATE PACKAGE_VERSION="4.1.0" PLUGIN_VERSION="41")
        target_link_libraries(aioi_beagle_compact_allocation_tests PRIVATE aioi_beagle Threads::Threads)
        if(AIOI_ENABLE_SANITIZERS)
            target_compile_options(aioi_beagle_compact_allocation_tests PRIVATE -fsanitize=address,undefined -fno-omit-frame-pointer)
            target_link_options(aioi_beagle_compact_allocation_tests PRIVATE -fsanitize=address,undefined)
        endif()
        add_test(NAME beagle_compact_allocation_recovery COMMAND aioi_beagle_compact_allocation_tests)
    endif()
    add_executable(aioi_beagle_plugin_tests tests/unit/beagle_plugin_tests.cpp)
    target_link_libraries(aioi_beagle_plugin_tests PRIVATE aioi_beagle)
    target_compile_features(aioi_beagle_plugin_tests PRIVATE cxx_std_20)
    if(AIOI_ENABLE_SANITIZERS)
        target_compile_options(aioi_beagle_plugin_tests PRIVATE -fsanitize=address,undefined -fno-omit-frame-pointer)
        target_link_options(aioi_beagle_plugin_tests PRIVATE -fsanitize=address,undefined)
    endif()
    add_test(NAME beagle_plugin_exception_ownership COMMAND aioi_beagle_plugin_tests)
    add_executable(aioi_sequence_preparation_tests tests/unit/sequence_preparation_tests.cpp)
    target_link_libraries(aioi_sequence_preparation_tests PRIVATE aioi_core)
    add_test(NAME sequence_preparation_correctness COMMAND aioi_sequence_preparation_tests)
    add_executable(aioi_recipient_ranges_tests tests/unit/recipient_ranges_tests.cpp)
    target_link_libraries(aioi_recipient_ranges_tests PRIVATE aioi_core)
    add_test(NAME recipient_ranges_correctness COMMAND aioi_recipient_ranges_tests)
    add_executable(aioi_dated_tests tests/unit/dated_tests.cpp)
    target_link_libraries(aioi_dated_tests PRIVATE aioi_core)
    add_test(NAME dated_correctness COMMAND aioi_dated_tests)
    add_executable(aioi_sequence_branch_tests tests/unit/sequence_branch_tests.cpp)
    target_compile_definitions(aioi_sequence_branch_tests PRIVATE AIOI_NATIVE_AVX20_ENABLED=$<BOOL:${aioi_beagle_avx20}>)
    target_link_libraries(aioi_sequence_branch_tests PRIVATE aioi_core)
    add_test(NAME sequence_branch_correctness COMMAND aioi_sequence_branch_tests)
    add_executable(aioi_sequence_transaction_tests tests/unit/sequence_transaction_tests.cpp)
    target_link_libraries(aioi_sequence_transaction_tests PRIVATE aioi_core)
    add_test(NAME sequence_transaction_recovery COMMAND aioi_sequence_transaction_tests)
    add_executable(aioi_sequence_candidate_tests tests/unit/sequence_candidate_tests.cpp)
    target_link_libraries(aioi_sequence_candidate_tests PRIVATE aioi_core)
    add_test(NAME sequence_candidate_correctness COMMAND aioi_sequence_candidate_tests)
    add_executable(aioi_paired_recipients_tests tests/unit/paired_recipients_tests.cpp)
    target_link_libraries(aioi_paired_recipients_tests PRIVATE aioi_core)
    add_test(NAME paired_recipients_correctness COMMAND aioi_paired_recipients_tests)
    add_executable(aioi_tree_workspace_tests tests/unit/tree_workspace_tests.cpp tests/reference/legacy_tree_transfer_solve.cpp)
    target_link_libraries(aioi_tree_workspace_tests PRIVATE aioi_core)
    add_test(NAME tree_workspace_correctness COMMAND aioi_tree_workspace_tests)
    add_executable(aioi_parallel_spr_reconciliation_tests tests/unit/parallel_spr_reconciliation_tests.cpp)
    target_include_directories(aioi_parallel_spr_reconciliation_tests PRIVATE src/search)
    target_link_libraries(aioi_parallel_spr_reconciliation_tests PRIVATE aioi_core)
    add_test(NAME parallel_spr_reconciliation COMMAND aioi_parallel_spr_reconciliation_tests)
    # Instrument only this executable's copy of the SPR panel allocations.
    add_executable(aioi_spr_boundary_tests tests/unit/spr_boundary_tests.cpp src/sequence/spr_likelihood.cpp)
    target_include_directories(aioi_spr_boundary_tests PRIVATE src/search tests/unit)
    target_compile_definitions(aioi_spr_boundary_tests PRIVATE
        AIOI_TEST_SPR_PANEL_PROBE=1 AIOI_NATIVE_AVX20_ENABLED=$<BOOL:${aioi_beagle_avx20}>)
    set_target_properties(aioi_spr_boundary_tests PROPERTIES CXX_EXTENSIONS OFF)
    target_link_libraries(aioi_spr_boundary_tests PRIVATE aioi_core)
    # Each independent section gets its own time limit. Run one at a time, as
    # the largest needs several GiB. The executable rejects a stale list.
    set(aioi_spr_boundary_sections kernels medium_x1 clades many_core_dna many_core_lg profiled_x1
        wide_lg transfer_lg transfer_lg_zero lg_certificates activated_screen worker_limits)
    list(LENGTH aioi_spr_boundary_sections aioi_spr_boundary_count)
    set(aioi_spr_boundary_names "")
    foreach(section IN LISTS aioi_spr_boundary_sections)
        add_test(NAME spr_boundary_${section}
            COMMAND aioi_spr_boundary_tests ${section} ${aioi_spr_boundary_count})
        list(APPEND aioi_spr_boundary_names spr_boundary_${section})
    endforeach()
    set_tests_properties(${aioi_spr_boundary_names} PROPERTIES RESOURCE_LOCK spr_boundary)
    add_executable(aioi_spr_dtl_neighborhood_tests tests/unit/spr_dtl_neighborhood_tests.cpp)
    target_compile_definitions(aioi_spr_dtl_neighborhood_tests PRIVATE AIOI_NATIVE_AVX20_ENABLED=$<BOOL:${aioi_beagle_avx20}>)
    target_link_libraries(aioi_spr_dtl_neighborhood_tests PRIVATE aioi_core)
    add_test(NAME spr_dtl_neighborhood COMMAND aioi_spr_dtl_neighborhood_tests)
    add_executable(aioi_candidate_dp_tests tests/unit/candidate_dp_tests.cpp)
    target_link_libraries(aioi_candidate_dp_tests PRIVATE aioi_core)
    add_test(NAME candidate_dp_correctness COMMAND aioi_candidate_dp_tests)
    add_executable(aioi_progress_tests tests/unit/progress_tests.cpp)
    target_link_libraries(aioi_progress_tests PRIVATE aioi_core)
    add_test(NAME progress_correctness COMMAND aioi_progress_tests)
    add_test(NAME progress_contract COMMAND "${CMAKE_COMMAND}"
        "-DAIOI_EXECUTABLE=$<TARGET_FILE:aioi>"
        -P "${CMAKE_CURRENT_SOURCE_DIR}/tests/integration/progress_contract.cmake")
    add_executable(aioi_json_tests tests/unit/json_tests.cpp)
    target_link_libraries(aioi_json_tests PRIVATE aioi_core)
    add_test(NAME json_transport_correctness COMMAND aioi_json_tests)
    add_test(NAME history_restoration_contract COMMAND "${CMAKE_COMMAND}" -DAIOI_EXECUTABLE=$<TARGET_FILE:aioi> -P "${CMAKE_CURRENT_SOURCE_DIR}/tests/integration/history_restoration_contract.cmake")
    if(APPLE OR CMAKE_SYSTEM_NAME STREQUAL "Linux")
        add_library(aioi_link_faults SHARED tests/integration/link_faults.cpp)
        target_compile_features(aioi_link_faults PRIVATE cxx_std_20)
        target_link_libraries(aioi_link_faults PRIVATE ${CMAKE_DL_LIBS})
        add_test(NAME link_publication COMMAND "${CMAKE_COMMAND}"
            "-DAIOI_EXECUTABLE=$<TARGET_FILE:aioi>" "-DFAULT_LIBRARY=$<TARGET_FILE:aioi_link_faults>"
            "-DAIOI_TEST_SANITIZERS=${AIOI_ENABLE_SANITIZERS}"
            -P "${CMAKE_CURRENT_SOURCE_DIR}/tests/integration/link_publication.cmake")
    endif()
    if(APPLE)
        add_library(aioi_history_fs_faults SHARED tests/integration/history_fs_faults.cpp)
        target_compile_features(aioi_history_fs_faults PRIVATE cxx_std_20)
        add_test(NAME history_transaction_faults COMMAND ${CMAKE_COMMAND}
            -DAIOI_EXECUTABLE=$<TARGET_FILE:aioi>
            -DFAULT_LIBRARY=$<TARGET_FILE:aioi_history_fs_faults>
            -P ${CMAKE_CURRENT_SOURCE_DIR}/tests/integration/history_transaction_faults.cmake)
    endif()
    add_executable(aioi_history_tests tests/unit/history_tests.cpp)
    target_link_libraries(aioi_history_tests PRIVATE aioi_core)
    add_test(NAME history_correctness COMMAND aioi_history_tests)
    add_executable(aioi_dl_derivation_tests tests/unit/dl_derivation_tests.cpp)
    target_link_libraries(aioi_dl_derivation_tests PRIVATE aioi_core)
    add_test(NAME dl_derivation_correctness COMMAND aioi_dl_derivation_tests)
    add_test(NAME dl_traceback_contract COMMAND "${CMAKE_COMMAND}"
        "-DAIOI_EXECUTABLE=$<TARGET_FILE:aioi>"
        -P "${CMAKE_CURRENT_SOURCE_DIR}/tests/integration/dl_traceback_contract.cmake")
    add_executable(aioi_subcritical_certificate_tests tests/unit/subcritical_certificate_tests.cpp)
    target_link_libraries(aioi_subcritical_certificate_tests PRIVATE aioi_core)
    add_test(NAME subcritical_certificate_correctness COMMAND aioi_subcritical_certificate_tests)
    add_executable(aioi_lu_batch_tests tests/unit/lu_batch_tests.cpp)
    target_link_libraries(aioi_lu_batch_tests PRIVATE aioi_core)
    add_test(NAME lu_batch_correctness COMMAND aioi_lu_batch_tests)
    add_executable(aioi_positive_recipients_tests tests/unit/positive_recipients_tests.cpp)
    target_link_libraries(aioi_positive_recipients_tests PRIVATE aioi_core)
    add_test(NAME positive_recipients_correctness COMMAND aioi_positive_recipients_tests)
    add_executable(aioi_solver_layout_tests tests/unit/solver_layout_tests.cpp)
    target_link_libraries(aioi_solver_layout_tests PRIVATE aioi_core)
    add_test(NAME solver_layout_correctness COMMAND aioi_solver_layout_tests)
    add_executable(aioi_root_stream_tests tests/unit/root_stream_tests.cpp)
    target_link_libraries(aioi_root_stream_tests PRIVATE aioi_core)
    add_test(NAME root_stream_correctness COMMAND aioi_root_stream_tests)
    add_executable(aioi_root_output_tests tests/unit/root_output_tests.cpp)
    target_link_libraries(aioi_root_output_tests PRIVATE aioi_core)
    target_include_directories(aioi_root_output_tests PRIVATE src/cli)
    add_test(NAME root_output_correctness COMMAND aioi_root_output_tests)
    add_executable(aioi_mad_rooting_tests tests/unit/mad_rooting_tests.cpp)
    target_link_libraries(aioi_mad_rooting_tests PRIVATE aioi_core)
    add_test(NAME mad_rooting_correctness COMMAND aioi_mad_rooting_tests)
    add_executable(aioi_inside_reuse_tests tests/unit/inside_reuse_tests.cpp)
    target_link_libraries(aioi_inside_reuse_tests PRIVATE aioi_core)
    add_test(NAME inside_reuse_correctness COMMAND aioi_inside_reuse_tests)
    if(AIOI_ENABLE_SANITIZERS)
        # Reserve both CI slots to avoid contention and allow for sanitizer overhead.
        set_tests_properties(${aioi_spr_boundary_names} inside_reuse_correctness PROPERTIES
            TIMEOUT 4200 PROCESSORS 2)
        # These sections use about one core and can share the job with other tests.
        set_tests_properties(spr_boundary_kernels spr_boundary_profiled_x1 spr_boundary_activated_screen
            PROPERTIES PROCESSORS 1)
    endif()
    add_executable(aioi_directional_root_tests tests/unit/directional_root_tests.cpp)
    target_link_libraries(aioi_directional_root_tests PRIVATE aioi_core)
    add_test(NAME directional_root_correctness COMMAND aioi_directional_root_tests)
    add_executable(aioi_recipient_nni_tests tests/unit/recipient_nni_tests.cpp)
    target_link_libraries(aioi_recipient_nni_tests PRIVATE aioi_core)
    add_test(NAME recipient_nni_correctness COMMAND aioi_recipient_nni_tests)
    add_executable(aioi_dtl_graft_tests tests/unit/dtl_graft_tests.cpp)
    target_link_libraries(aioi_dtl_graft_tests PRIVATE aioi_core)
    add_test(NAME dtl_graft_likelihood COMMAND aioi_dtl_graft_tests)

    add_executable(aioi_tree_transfer_tests tests/unit/tree_transfer_tests.cpp)
    target_link_libraries(aioi_tree_transfer_tests PRIVATE aioi_core)
    add_test(NAME tree_transfer_correctness COMMAND aioi_tree_transfer_tests)
    add_executable(aioi_spr_stream_tests tests/unit/spr_stream_tests.cpp)
    target_link_libraries(aioi_spr_stream_tests PRIVATE aioi_core)
    add_test(NAME spr_stream_correctness COMMAND aioi_spr_stream_tests)
    set_tests_properties(spr_stream_correctness PROPERTIES ENVIRONMENT "AIOI_TEST_SPR_RANK_STREAM=1")
    add_executable(aioi_rate_reuse_tests tests/unit/rate_reuse_tests.cpp)
    add_executable(aioi_reconciliation_gradient_tests tests/unit/reconciliation_gradient_tests.cpp)
    target_link_libraries(aioi_reconciliation_gradient_tests PRIVATE aioi_core)
    add_test(NAME reconciliation_gradient COMMAND aioi_reconciliation_gradient_tests)
    target_link_libraries(aioi_rate_reuse_tests PRIVATE aioi_core)
    add_test(NAME rate_reuse_correctness COMMAND aioi_rate_reuse_tests)
    add_executable(aioi_timing_tests tests/unit/timing_tests.cpp)
    target_link_libraries(aioi_timing_tests PRIVATE aioi_core)
    add_test(NAME timing_correctness COMMAND aioi_timing_tests)
    add_test(NAME timing_contract COMMAND "${CMAKE_COMMAND}"
        "-DAIOI_EXECUTABLE=$<TARGET_FILE:aioi>"
        -P "${CMAKE_CURRENT_SOURCE_DIR}/tests/integration/timing_contract.cmake")
    add_executable(aioi_reconciliation_reuse_tests tests/unit/reconciliation_reuse_tests.cpp)
    target_link_libraries(aioi_reconciliation_reuse_tests PRIVATE aioi_core)
    add_test(NAME reconciliation_reuse_correctness COMMAND aioi_reconciliation_reuse_tests)
    add_test(NAME msc_eta_contract COMMAND "${CMAKE_COMMAND}"
        "-DAIOI_EXECUTABLE=$<TARGET_FILE:aioi>"
        -P "${CMAKE_CURRENT_SOURCE_DIR}/tests/integration/msc_eta_contract.cmake")
    add_executable(aioi_local_msc_tests tests/unit/local_msc_tests.cpp)
    target_link_libraries(aioi_local_msc_tests PRIVATE aioi_core)
    add_test(NAME local_msc_correctness COMMAND aioi_local_msc_tests)
    add_test(NAME local_msc_contract COMMAND "${CMAKE_COMMAND}"
        "-DAIOI_EXECUTABLE=$<TARGET_FILE:aioi>"
        -P "${CMAKE_CURRENT_SOURCE_DIR}/tests/integration/local_msc_contract.cmake")
    add_executable(aioi_model_tests tests/unit/model_tests.cpp)
    target_link_libraries(aioi_model_tests PRIVATE aioi_core)
    add_test(NAME model_correctness COMMAND aioi_model_tests)
    add_executable(aioi_input_tests tests/unit/input_tests.cpp)
    target_link_libraries(aioi_input_tests PRIVATE aioi_core)
    add_test(NAME input_contract COMMAND aioi_input_tests)
    add_executable(aioi_gzip_tests tests/unit/gzip_tests.cpp)
    target_link_libraries(aioi_gzip_tests PRIVATE aioi_core ZLIB::ZLIB)
    add_test(NAME gzip_streams COMMAND aioi_gzip_tests)
    add_executable(aioi_interrupted_fit_tests tests/integration/interrupted_fit.cpp)
    target_link_libraries(aioi_interrupted_fit_tests PRIVATE aioi_core)
    add_test(NAME interrupted_fit COMMAND aioi_interrupted_fit_tests $<TARGET_FILE:aioi>)
    if(APPLE)
        add_test(NAME interrupted_publication COMMAND aioi_interrupted_fit_tests
            $<TARGET_FILE:aioi> $<TARGET_FILE:aioi_history_fs_faults>)
        add_test(NAME support_deadline COMMAND "${CMAKE_COMMAND}"
            "-DAIOI_EXECUTABLE=$<TARGET_FILE:aioi>" "-DFAULT_LIBRARY=$<TARGET_FILE:aioi_history_fs_faults>"
            -P "${CMAKE_CURRENT_SOURCE_DIR}/tests/integration/support_deadline.cmake")
    endif()
    add_executable(aioi_support_evidence tests/integration/support_evidence.cpp)
    target_link_libraries(aioi_support_evidence PRIVATE aioi_core)
    add_executable(aioi_support_peak tests/integration/support_peak.cpp)
    target_link_libraries(aioi_support_peak PRIVATE aioi_core)
    add_dependencies(aioi_support_evidence aioi_support_peak)
    set(aioi_budget_test_args "-DAIOI_TEST_SANITIZERS=${AIOI_ENABLE_SANITIZERS}")
    if(APPLE OR CMAKE_SYSTEM_NAME STREQUAL "Linux")
        add_executable(aioi_cli_peak tests/integration/cli_peak.cpp)
        target_compile_features(aioi_cli_peak PRIVATE cxx_std_20)
        add_dependencies(aioi_gzip_tests aioi_cli_peak)
        list(APPEND aioi_budget_test_args "-DAIOI_CLI_PEAK=$<TARGET_FILE:aioi_cli_peak>")
    endif()
    add_test(NAME support_contract COMMAND "${CMAKE_COMMAND}"
        ${aioi_budget_test_args}
        "-DSUPPORT_EVIDENCE=$<TARGET_FILE:aioi_support_evidence>"
        "-DSUPPORT_PEAK=$<TARGET_FILE:aioi_support_peak>"
        "-DAIOI_EXECUTABLE=$<TARGET_FILE:aioi>" "-DGZIP_FIXTURE=$<TARGET_FILE:aioi_gzip_tests>"
        -P "${CMAKE_CURRENT_SOURCE_DIR}/tests/integration/support_contract.cmake")
    add_test(NAME support_large_roots COMMAND "${CMAKE_COMMAND}"
        "-DAIOI_EXECUTABLE=$<TARGET_FILE:aioi>" "-DGZIP_FIXTURE=$<TARGET_FILE:aioi_gzip_tests>"
        -P "${CMAKE_CURRENT_SOURCE_DIR}/tests/integration/support_large_roots.cmake")
    add_test(NAME gzip_contract COMMAND "${CMAKE_COMMAND}"
        ${aioi_budget_test_args}
        "-DAIOI_EXECUTABLE=$<TARGET_FILE:aioi>" "-DGZIP_FIXTURE=$<TARGET_FILE:aioi_gzip_tests>"
        -P "${CMAKE_CURRENT_SOURCE_DIR}/tests/integration/gzip_contract.cmake")
    set_tests_properties(input_contract PROPERTIES WORKING_DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}")
    foreach(datatype IN ITEMS dna aa codon)
        if(datatype STREQUAL "dna")
            set(model "GTR+G4")
        elseif(datatype STREQUAL "aa")
            set(model "LG+G4")
        else()
            set(model "GY94+F3X4+G4")
        endif()
        add_test(NAME validate_${datatype} COMMAND aioi validate
            --species-tree "${CMAKE_CURRENT_SOURCE_DIR}/examples/species.nwk"
            --gene-tree "${CMAKE_CURRENT_SOURCE_DIR}/examples/initial_gene.nwk"
            --alignment "${CMAKE_CURRENT_SOURCE_DIR}/examples/family.${datatype}.fasta"
            --mapping "${CMAKE_CURRENT_SOURCE_DIR}/examples/gene_to_species.tsv"
            --species-quality "${CMAKE_CURRENT_SOURCE_DIR}/examples/species_quality.tsv"
            --datatype ${datatype} --model ${model} --species-units time)
    endforeach()
    add_test(NAME cli_contract COMMAND "${CMAKE_COMMAND}"
        "-DAIOI_EXECUTABLE=$<TARGET_FILE:aioi>"
        "-DAIOI_SOURCE_DIR=${CMAKE_CURRENT_SOURCE_DIR}"
        -P "${CMAKE_CURRENT_SOURCE_DIR}/tests/integration/cli_contract.cmake")
    add_test(NAME dated_contract COMMAND "${CMAKE_COMMAND}"
        "-DAIOI_EXECUTABLE=$<TARGET_FILE:aioi>"
        -P "${CMAKE_CURRENT_SOURCE_DIR}/tests/integration/dated_contract.cmake")
    add_test(NAME terminal_nni_contract COMMAND "${CMAKE_COMMAND}"
        "-DAIOI_EXECUTABLE=$<TARGET_FILE:aioi>"
        -P "${CMAKE_CURRENT_SOURCE_DIR}/tests/integration/terminal_nni_contract.cmake")
    add_test(NAME mad_rooting_contract COMMAND "${CMAKE_COMMAND}"
        "-DAIOI_EXECUTABLE=$<TARGET_FILE:aioi>"
        -P "${CMAKE_CURRENT_SOURCE_DIR}/tests/integration/mad_rooting_contract.cmake")
    add_test(NAME analysis_contract COMMAND "${CMAKE_COMMAND}"
        "-DAIOI_EXECUTABLE=$<TARGET_FILE:aioi>"
        "-DAIOI_SOURCE_DIR=${CMAKE_CURRENT_SOURCE_DIR}"
        "-DAIOI_POINTER_BYTES=${CMAKE_SIZEOF_VOID_P}"
        -P "${CMAKE_CURRENT_SOURCE_DIR}/tests/integration/analysis_contract.cmake")
endif()

if(AIOI_ENABLE_REFERENCE_TESTS)
    if(NOT BUILD_TESTING)
        message(FATAL_ERROR "AIOI_ENABLE_REFERENCE_TESTS requires BUILD_TESTING=ON")
    endif()
    find_package(Python3 3.10 REQUIRED COMPONENTS Interpreter)
    add_test(NAME model_transfer_reference COMMAND "${Python3_EXECUTABLE}"
        "${CMAKE_CURRENT_SOURCE_DIR}/reference/verify_model_transfer.py" "$<TARGET_FILE:aioi>")
    add_test(NAME native_directional_codon_reference COMMAND "${Python3_EXECUTABLE}"
        "${CMAKE_CURRENT_SOURCE_DIR}/reference/verify_native_models.py" "$<TARGET_FILE:aioi>")
    add_test(NAME mixture_root_reference COMMAND "${Python3_EXECUTABLE}"
        "${CMAKE_CURRENT_SOURCE_DIR}/reference/verify_mixture_roots.py" "$<TARGET_FILE:aioi>")
    add_test(NAME nonreversible_root_reference COMMAND "${Python3_EXECUTABLE}"
        "${CMAKE_CURRENT_SOURCE_DIR}/reference/verify_circulation_roots.py" "$<TARGET_FILE:aioi>")
    add_test(NAME event_count_reference COMMAND "${Python3_EXECUTABLE}"
        "${CMAKE_CURRENT_SOURCE_DIR}/benchmarks/generax/event_counts_tests.py")
    add_test(NAME event_accuracy_reference COMMAND "${Python3_EXECUTABLE}"
        "${CMAKE_CURRENT_SOURCE_DIR}/benchmarks/generax/event_accuracy_tests.py")
    add_test(NAME event_decision_reference COMMAND "${Python3_EXECUTABLE}"
        "${CMAKE_CURRENT_SOURCE_DIR}/benchmarks/generax/event_decision_verify.py"
        --aioi "$<TARGET_FILE:aioi>" --output "${CMAKE_CURRENT_BINARY_DIR}/event-decision-reference.json")
    add_test(NAME event_sampled_reference COMMAND "${Python3_EXECUTABLE}"
        "${CMAKE_CURRENT_SOURCE_DIR}/benchmarks/generax/event_decision_verify.py"
        --aioi "$<TARGET_FILE:aioi>" --decoder sampled --output "${CMAKE_CURRENT_BINARY_DIR}/event-sampled-reference.json")
    add_test(NAME event_stability_reference COMMAND "${Python3_EXECUTABLE}"
        "${CMAKE_CURRENT_SOURCE_DIR}/benchmarks/generax/event_decision_verify.py"
        --aioi "$<TARGET_FILE:aioi>" --decoder sampled --stability 0 --output "${CMAKE_CURRENT_BINARY_DIR}/event-stability-reference.json")
    add_test(NAME five_method_cache_reference COMMAND "${Python3_EXECUTABLE}"
        "${CMAKE_CURRENT_SOURCE_DIR}/benchmarks/generax/fair_compare_tests.py")
    add_test(NAME five_method_aa_linux_reference COMMAND "${Python3_EXECUTABLE}"
        "${CMAKE_CURRENT_SOURCE_DIR}/benchmarks/generax/fair_aa_linux_tests.py")
    add_test(NAME dated_independent_reference COMMAND "${Python3_EXECUTABLE}"
        "${CMAKE_CURRENT_SOURCE_DIR}/reference/dated_ode_verify.py"
        --executable "$<TARGET_FILE:aioi>" --output "${CMAKE_CURRENT_BINARY_DIR}/dated-oracle")
    add_test(NAME document_contract_reference COMMAND "${Python3_EXECUTABLE}"
        "${CMAKE_CURRENT_SOURCE_DIR}/reference/verify_document_contract.py"
        --output "${CMAKE_CURRENT_BINARY_DIR}/document_contract_result.json")
    add_test(NAME native_history_reference COMMAND "${Python3_EXECUTABLE}"
        "${CMAKE_CURRENT_SOURCE_DIR}/reference/verify_native_history.py"
        --binary "$<TARGET_FILE:aioi_history_tests>" --output "${CMAKE_CURRENT_BINARY_DIR}/native_history_reference.json" --replace-build-output)
    add_test(NAME representative_derivation_reference COMMAND "${Python3_EXECUTABLE}"
        "${CMAKE_CURRENT_SOURCE_DIR}/reference/verify_representative_derivation.py"
        --max-leaves 5 --output "${CMAKE_CURRENT_BINARY_DIR}/representative_derivation_result.json")
    add_test(NAME aa_cli_independent_reference COMMAND "${Python3_EXECUTABLE}"
        "${CMAKE_CURRENT_SOURCE_DIR}/reference/verify_aa_cli.py"
        --executable "$<TARGET_FILE:aioi>" --source "${CMAKE_CURRENT_SOURCE_DIR}"
        --output "${CMAKE_CURRENT_BINARY_DIR}/aa-cli-oracle")
    add_test(NAME free_rate_independent_reference COMMAND "${Python3_EXECUTABLE}"
        "${CMAKE_CURRENT_SOURCE_DIR}/reference/verify_free_rate.py"
        --aioi "$<TARGET_FILE:aioi>" --output "${CMAKE_CURRENT_BINARY_DIR}/free-rate-reference.json")
    add_test(NAME x1_exact_reference COMMAND "${Python3_EXECUTABLE}"
        "${CMAKE_CURRENT_SOURCE_DIR}/reference/verify_x1_channel.py"
        --max-leaves 6 --output "${CMAKE_CURRENT_BINARY_DIR}/x1_reference_result.json")
    add_test(NAME local_msc_independent_reference COMMAND "${Python3_EXECUTABLE}"
        "${CMAKE_CURRENT_SOURCE_DIR}/benchmarks/generax/local_msc_verify.py"
        --executable "$<TARGET_FILE:aioi>" --output "${CMAKE_CURRENT_BINARY_DIR}/local-msc-oracle")
    add_test(NAME msc_eta_independent_reference COMMAND "${Python3_EXECUTABLE}"
        "${CMAKE_CURRENT_SOURCE_DIR}/benchmarks/generax/msc_eta_verify.py"
        --executable "$<TARGET_FILE:aioi>" --output "${CMAKE_CURRENT_BINARY_DIR}/msc-eta-oracle")
    if(AIOI_BUILD_BENCHMARKS)
        add_test(NAME coalescent_dense_reference COMMAND "${Python3_EXECUTABLE}"
            "${CMAKE_CURRENT_SOURCE_DIR}/benchmarks/generax/coalescent_verify.py"
            --executable "$<TARGET_FILE:aioi_coalescent_reference>" --output "${CMAKE_CURRENT_BINARY_DIR}/coalescent-oracle")
        foreach(mode IN ITEMS DLMSC DTLMSC)
            add_test(NAME ${mode}_lattice_reference COMMAND "${Python3_EXECUTABLE}"
                "${CMAKE_CURRENT_SOURCE_DIR}/benchmarks/generax/locus_msc_verify.py"
                --executable "$<TARGET_FILE:aioi_locus_msc>" --mode ${mode} --output "${CMAKE_CURRENT_BINARY_DIR}/${mode}-oracle")
            add_test(NAME ${mode}_continuous_reference COMMAND "${Python3_EXECUTABLE}"
                "${CMAKE_CURRENT_SOURCE_DIR}/benchmarks/generax/locus_mc_verify.py"
                --executable "$<TARGET_FILE:aioi_locus_msc>" --mode ${mode}_MC --output "${CMAKE_CURRENT_BINARY_DIR}/${mode}-mc-oracle")
        endforeach()
    endif()
endif()

if(BUILD_TESTING)
    add_executable(aioi_aa_tests tests/unit/aa_tests.cpp)
    target_link_libraries(aioi_aa_tests PRIVATE aioi_core)
    add_test(NAME aa_correctness COMMAND aioi_aa_tests)
endif()
install(FILES licenses/Pyvolve-BSD-2-Clause.txt DESTINATION "${CMAKE_INSTALL_DATADIR}/aioi/licenses")
install(TARGETS aioi RUNTIME DESTINATION "${CMAKE_INSTALL_BINDIR}")
if(APPLE)
    set_target_properties(aioi PROPERTIES INSTALL_RPATH "@executable_path/../${CMAKE_INSTALL_LIBDIR}")
else()
    set_target_properties(aioi PROPERTIES INSTALL_RPATH "$ORIGIN/../${CMAKE_INSTALL_LIBDIR}")
endif()
install(FILES LICENSE THIRD_PARTY_NOTICES dependencies.lock.json
    DESTINATION "${CMAKE_INSTALL_DATADIR}/aioi")
install(FILES docs/dependencies/beagle-LICENSE.txt
    DESTINATION "${CMAKE_INSTALL_DATADIR}/aioi/licenses")

if(BUILD_TESTING)
    add_executable(aioi_spr_compatibility_tests tests/unit/spr_compatibility_tests.cpp)
    target_link_libraries(aioi_spr_compatibility_tests PRIVATE aioi_core)
    add_test(NAME spr_public_compatibility COMMAND aioi_spr_compatibility_tests)
endif()


if(BUILD_TESTING)
    add_executable(aioi_sequence_allocation_tests tests/unit/sequence_allocation_tests.cpp)
    target_link_libraries(aioi_sequence_allocation_tests PRIVATE aioi_core)
    add_test(NAME sequence_allocation_recovery COMMAND aioi_sequence_allocation_tests)
    add_executable(aioi_edge_exact_tests tests/unit/edge_exact_tests.cpp tests/unit/legacy_edge_reference.cpp)
    target_link_libraries(aioi_edge_exact_tests PRIVATE aioi_core)
    add_test(NAME edge_exact_regression COMMAND aioi_edge_exact_tests)
endif()

if(BUILD_TESTING)
    add_executable(aioi_parameter_bounds_tests tests/unit/parameter_bounds_tests.cpp)
    target_link_libraries(aioi_parameter_bounds_tests PRIVATE aioi_core)
    add_test(NAME parameter_bounds_correctness COMMAND aioi_parameter_bounds_tests)
    add_executable(aioi_free_rate_restart_tests tests/unit/free_rate_restart_tests.cpp)
    target_link_libraries(aioi_free_rate_restart_tests PRIVATE aioi_core)
    add_test(NAME free_rate_restart_correctness COMMAND aioi_free_rate_restart_tests)
    add_test(NAME free_rate_restart_contract COMMAND "${CMAKE_COMMAND}"
        "-DAIOI_EXECUTABLE=$<TARGET_FILE:aioi>"
        -P "${CMAKE_CURRENT_SOURCE_DIR}/tests/integration/free_rate_restart.cmake")
    add_test(NAME ml_bounds_contract COMMAND "${CMAKE_COMMAND}"
        "-DAIOI_EXECUTABLE=$<TARGET_FILE:aioi>"
        -P "${CMAKE_CURRENT_SOURCE_DIR}/tests/integration/ml_bounds_contract.cmake")
    add_test(NAME version_contract COMMAND "${CMAKE_COMMAND}"
        "-DAIOI_EXECUTABLE=$<TARGET_FILE:aioi>"
        "-DAIOI_EXPECTED_VERSION=${PROJECT_VERSION}-dev"
        -P "${CMAKE_CURRENT_SOURCE_DIR}/tests/integration/version_contract.cmake")
endif()

if(BUILD_TESTING)
    add_executable(aioi_beagle_kernel_tests tests/unit/beagle_kernel_tests.cpp)
    target_compile_features(aioi_beagle_kernel_tests PRIVATE cxx_std_20)
    target_include_directories(aioi_beagle_kernel_tests PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/cmake")
    target_link_libraries(aioi_beagle_kernel_tests PRIVATE aioi_beagle)
    add_dependencies(aioi_beagle_kernel_tests aioi_beagle_cpu)
    target_compile_definitions(aioi_beagle_kernel_tests PRIVATE AIOI_TEST_AVX20_ENABLED=$<BOOL:${aioi_beagle_avx20}>)
    if(AIOI_ENABLE_SANITIZERS)
        target_compile_options(aioi_beagle_kernel_tests PRIVATE -fsanitize=address,undefined -fno-omit-frame-pointer)
        target_link_options(aioi_beagle_kernel_tests PRIVATE -fsanitize=address,undefined)
    endif()
    add_test(NAME beagle_kernel_exact_regression COMMAND aioi_beagle_kernel_tests)
    add_executable(aioi_beagle_state_kernel_tests tests/unit/beagle_state_kernel_tests.cpp)
    target_compile_features(aioi_beagle_state_kernel_tests PRIVATE cxx_std_20)
    target_include_directories(aioi_beagle_state_kernel_tests PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/cmake")
    target_link_libraries(aioi_beagle_state_kernel_tests PRIVATE aioi_beagle)
    add_dependencies(aioi_beagle_state_kernel_tests aioi_beagle_cpu)
    target_compile_definitions(aioi_beagle_state_kernel_tests PRIVATE AIOI_TEST_AVX20_ENABLED=$<BOOL:${aioi_beagle_avx20}>)
    if(AIOI_ENABLE_SANITIZERS)
        target_compile_options(aioi_beagle_state_kernel_tests PRIVATE -fsanitize=address,undefined -fno-omit-frame-pointer)
        target_link_options(aioi_beagle_state_kernel_tests PRIVATE -fsanitize=address,undefined)
    endif()
    add_test(NAME beagle_state_kernel_exact_regression COMMAND aioi_beagle_state_kernel_tests)
endif()

if(BUILD_TESTING)
    add_executable(aioi_native_workspace_tests tests/unit/native_workspace_tests.cpp)
    target_link_libraries(aioi_native_workspace_tests PRIVATE aioi_core)
    add_test(NAME native_workspace_correctness COMMAND aioi_native_workspace_tests)
    add_executable(aioi_shared_root_tests tests/unit/shared_root_tests.cpp)
    target_link_libraries(aioi_shared_root_tests PRIVATE aioi_core)
    add_test(NAME shared_root_correctness COMMAND aioi_shared_root_tests)
endif()

if(BUILD_TESTING)
    add_executable(aioi_large_native_workspace_tests tests/unit/large_native_workspace_tests.cpp)
    target_link_libraries(aioi_large_native_workspace_tests PRIVATE aioi_core)
    add_test(NAME large_native_workspace_correctness COMMAND aioi_large_native_workspace_tests)
endif()

if(BUILD_TESTING)
    add_executable(aioi_candidate_selection_tests tests/unit/candidate_selection_tests.cpp)
    target_link_libraries(aioi_candidate_selection_tests PRIVATE aioi_core)
    add_test(NAME candidate_selection_correctness COMMAND aioi_candidate_selection_tests)
    add_executable(aioi_sequence_specialization_tests tests/unit/sequence_specialization_tests.cpp)
    target_link_libraries(aioi_sequence_specialization_tests PRIVATE aioi_core)
    add_test(NAME sequence_specialization_correctness COMMAND aioi_sequence_specialization_tests)
endif()

# Development-only compact-tip API and real C allocator failure checks.
if(BUILD_TESTING)
    add_executable(aioi_beagle_tip_state_tests tests/integration/beagle_tip_state_faults.cpp)
    target_link_libraries(aioi_beagle_tip_state_tests PRIVATE aioi_core aioi_beagle)
    add_test(NAME beagle_mixed_tip_correctness COMMAND aioi_beagle_tip_state_tests --no-fault)
    if(APPLE)
        add_library(aioi_beagle_tip_allocator_faults SHARED tests/integration/beagle_tip_state_allocator_faults.cpp)
        target_compile_features(aioi_beagle_tip_allocator_faults PRIVATE cxx_std_20)
        target_link_libraries(aioi_beagle_tip_allocator_faults PRIVATE aioi_beagle)
        set(aioi_allocator_test_libraries "$<TARGET_FILE:aioi_beagle_tip_allocator_faults>")
        if(AIOI_ENABLE_SANITIZERS AND CMAKE_CXX_COMPILER_ID MATCHES "Clang")
            # Load ASan before the fault interposer so its malloc replacement
            # does not override the real allocation failure under test.
            execute_process(COMMAND "${CMAKE_CXX_COMPILER}" -print-file-name=libclang_rt.asan_osx_dynamic.dylib
                OUTPUT_VARIABLE aioi_allocator_asan_runtime OUTPUT_STRIP_TRAILING_WHITESPACE
                RESULT_VARIABLE aioi_allocator_asan_status)
            if(NOT aioi_allocator_asan_status EQUAL 0 OR NOT EXISTS "${aioi_allocator_asan_runtime}")
                message(FATAL_ERROR "Cannot locate Clang ASan runtime for Darwin allocator fault tests")
            endif()
            set(aioi_allocator_test_libraries "${aioi_allocator_asan_runtime}:${aioi_allocator_test_libraries}")
        endif()
        add_executable(aioi_beagle_tip_recovery_tests tests/integration/beagle_tip_state_recovery.cpp)
        target_link_libraries(aioi_beagle_tip_recovery_tests PRIVATE aioi_core)
        add_test(NAME beagle_tip_allocator_recovery COMMAND "${CMAKE_COMMAND}" -E env
            "DYLD_INSERT_LIBRARIES=${aioi_allocator_test_libraries}" $<TARGET_FILE:aioi_beagle_tip_state_tests>)
        add_test(NAME beagle_sequence_allocator_recovery COMMAND "${CMAKE_COMMAND}" -E env
            "DYLD_INSERT_LIBRARIES=${aioi_allocator_test_libraries}" $<TARGET_FILE:aioi_beagle_tip_recovery_tests>)
        add_executable(aioi_beagle_singleton_recovery_tests tests/integration/beagle_singleton_allocator_recovery.cpp)
        target_link_libraries(aioi_beagle_singleton_recovery_tests PRIVATE aioi_core)
        add_test(NAME beagle_singleton_allocator_recovery COMMAND "${CMAKE_COMMAND}" -E env
            "DYLD_INSERT_LIBRARIES=${aioi_allocator_test_libraries}" $<TARGET_FILE:aioi_beagle_singleton_recovery_tests>)
    endif()
endif()

if(BUILD_TESTING)
    add_executable(aioi_optimizer_workspace_tests tests/unit/optimizer_workspace_tests.cpp)
    target_link_libraries(aioi_optimizer_workspace_tests PRIVATE aioi_core)
    add_test(NAME optimizer_workspace_correctness COMMAND aioi_optimizer_workspace_tests)
    add_executable(aioi_sequence_workspace_recovery_tests tests/unit/sequence_workspace_recovery_tests.cpp)
    target_link_libraries(aioi_sequence_workspace_recovery_tests PRIVATE aioi_core)
    add_test(NAME sequence_workspace_recovery COMMAND aioi_sequence_workspace_recovery_tests)
endif()
