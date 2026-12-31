# Build the audited CPU subset with an optional runtime guarded AA kernel. Upstream CMake unconditionally
# enables native architecture tuning and universal macOS builds; neither belongs
# in the portable baseline. Sources remain unmodified at the pinned commit.
include(FetchContent)
set(AIOI_BEAGLE_SOURCE_DIR "" CACHE PATH "Existing immutable BEAGLE source tree")
if(NOT AIOI_BEAGLE_SOURCE_DIR)
    set(beagle_timestamp_option)
    if(CMAKE_VERSION VERSION_GREATER_EQUAL 3.24)
        set(beagle_timestamp_option DOWNLOAD_EXTRACT_TIMESTAMP TRUE)
    endif()
    FetchContent_Declare(aioi_beagle_source
        URL https://codeload.github.com/beagle-dev/beagle-lib/tar.gz/615c85312953c7febffc0d79b213d060e5302412
        URL_HASH SHA256=266e503b29780dc16c1d2ec692466dd7c8a50a2e460fc8cf6fa35941c9c79c40
        SOURCE_SUBDIR aioi-unused
        ${beagle_timestamp_option})
    FetchContent_MakeAvailable(aioi_beagle_source)
    set(AIOI_BEAGLE_SOURCE_DIR "${aioi_beagle_source_SOURCE_DIR}")
endif()
file(SHA256 "${AIOI_BEAGLE_SOURCE_DIR}/libhmsbeagle/beagle.h" beagle_api_hash)
file(SHA256 "${AIOI_BEAGLE_SOURCE_DIR}/libhmsbeagle/beagle.cpp" beagle_core_hash)
file(SHA256 "${AIOI_BEAGLE_SOURCE_DIR}/LICENSE" beagle_license_hash)
file(SHA256 "${AIOI_BEAGLE_SOURCE_DIR}/libhmsbeagle/plugin/Plugin.cpp" beagle_plugin_hash)
file(SHA256 "${AIOI_BEAGLE_SOURCE_DIR}/libhmsbeagle/CPU/BeagleCPUImpl.hpp" beagle_cpu_hash)
if(NOT beagle_api_hash STREQUAL "e52cf212c6fa4e5861b6f5ec57e69b0abb2a69ee3e2b04de22c6bb81ec5c0282"
   OR NOT beagle_core_hash STREQUAL "8fec5227cd7fc2960bc435f37d8dbfff38dc08cb8f717c9893aa1741f2dde01a"
   OR NOT beagle_cpu_hash STREQUAL "8a007e95060b1def0f63a348ee555ec68db771a78d9ea5e6291e4391457bbbe5"
   OR NOT beagle_plugin_hash STREQUAL "85085e099597be7e5c1ce23066b0549b214f02ce7a5cfd9b67d501857d2468af"
   OR NOT beagle_license_hash STREQUAL "4228537b0e6176fb6b868cc6a2c8e404d7b0618e0319fa306e9b7d7a52b7033f")
    message(FATAL_ERROR "BEAGLE API/core/license differs from audited commit")
endif()
file(SHA256 "${AIOI_BEAGLE_SOURCE_DIR}/libhmsbeagle/CPU/BeagleCPUPlugin.cpp" aioi_cpu_plugin_hash)
file(SHA256 "${AIOI_BEAGLE_SOURCE_DIR}/libhmsbeagle/CPU/BeagleCPUImpl.h" aioi_cpu_class_hash)
file(SHA256 "${AIOI_BEAGLE_SOURCE_DIR}/libhmsbeagle/BeagleImpl.h" aioi_impl_class_hash)
if(NOT aioi_cpu_plugin_hash STREQUAL "8efd00f6f274872dbc50349fa6206abb22b517bc174ce5ca731011702a6650ee"
   OR NOT aioi_cpu_class_hash STREQUAL "7a3c8c6d5c10495cf673d56c691b33707eeaebbac313d37476d3fb9fcb898428"
   OR NOT aioi_impl_class_hash STREQUAL "1e29ad85b43d3e3f51ce882430726ac90e2bcab199983596fce37343ba502c80")
    message(FATAL_ERROR "BEAGLE CPU dispatch/class ABI differs from audited commit")
endif()
set(beagle_src "${AIOI_BEAGLE_SOURCE_DIR}/libhmsbeagle")
# A generated overlay changes only plugin discovery: resolve the pinned plugins
# beside the core library, so relocation needs no development environment path.
file(READ "${beagle_src}/plugin/UnixSharedLibrary.h" loader_header)
string(REPLACE "#include <dlfcn.h>" "#include <dlfcn.h>\n#include \"libhmsbeagle/beagle.h\"" loader_header "${loader_header}")
string(REPLACE "m_handle = dlopen(libname.c_str(),RTLD_NOW|RTLD_LOCAL);"
    "Dl_info coreInfo{};\n    if (dladdr(reinterpret_cast<void*>(&beagleGetVersion), &coreInfo) && coreInfo.dli_fname) {\n        std::string corePath(coreInfo.dli_fname);\n        auto slash = corePath.find_last_of('/');\n        if (slash != std::string::npos) libname = corePath.substr(0, slash + 1) + libname;\n    }\n    m_handle = dlopen(libname.c_str(),RTLD_NOW|RTLD_LOCAL);"
    loader_header "${loader_header}")
file(MAKE_DIRECTORY "${CMAKE_BINARY_DIR}/beagle-overlay/libhmsbeagle/plugin")
# Preserve timestamps when the audited overlay bytes are unchanged, so CMake
# reconfiguration does not recompile and relink BEAGLE and every executable.
file(CONFIGURE OUTPUT "${CMAKE_BINARY_DIR}/beagle-overlay/libhmsbeagle/plugin/UnixSharedLibrary.h" CONTENT "${loader_header}" @ONLY)
# Upstream's optional resource benchmark includes linalg.cpp with MrBayes/PAUP
# provenance notes. It is unnecessary for likelihoods and is excluded entirely,
# including its API definition, rather than importing that source into aioi.
file(READ "${beagle_src}/beagle.cpp" core_source)
# scoreFlags scans all 64 bits. Signed shifting of the top bit is undefined;
# use the defined unsigned bit mask in the generated MIT-licensed overlay.
string(REPLACE "long trait = 1;" "unsigned long trait = 1;" core_source "${core_source}")
string(REPLACE "#include \"libhmsbeagle/benchmark/BeagleBenchmark.h\"" "" core_source "${core_source}")
string(FIND "${core_source}" "BeagleBenchmarkedResourceList* beagleGetBenchmarkedResourceList(" benchmark_begin)
string(FIND "${core_source}" "int beagleCreateInstance(" benchmark_end)
if(benchmark_begin LESS 0 OR benchmark_end LESS benchmark_begin)
    message(FATAL_ERROR "Pinned BEAGLE benchmark exclusion markers changed")
endif()
string(SUBSTRING "${core_source}" 0 ${benchmark_begin} core_prefix)
string(SUBSTRING "${core_source}" ${benchmark_end} -1 core_suffix)
# Resource ranking can allocate and throw. Keep its lists on the stack so
# partial rankings are released before the C API reports out-of-memory.
string(REPLACE "#include <vector>" "#include <vector>\n#include <memory>" core_prefix "${core_prefix}")
string(REPLACE "PairedList* possibleResources = new PairedList;" "PairedList possibleResources;" core_suffix "${core_suffix}")
string(REPLACE "RsrcImplList* possibleResourceImplementations = new RsrcImplList;" "RsrcImplList possibleResourceImplementations;" core_suffix "${core_suffix}")
string(REPLACE "                                    possibleResources);" "                                    &possibleResources);" core_suffix "${core_suffix}")
string(REPLACE "                                                    possibleResources," "                                                    &possibleResources," core_suffix "${core_suffix}")
string(REPLACE "                                                    possibleResourceImplementations);" "                                                    &possibleResourceImplementations);" core_suffix "${core_suffix}")
string(REPLACE "possibleResourceImplementations->" "possibleResourceImplementations." core_suffix "${core_suffix}")
string(REPLACE "delete possibleResources;" "// Resource list is scoped." core_suffix "${core_suffix}")
string(REPLACE "delete possibleResourceImplementations;" "// Ranked implementations are scoped." core_suffix "${core_suffix}")
# If the instance registry grows unsuccessfully, the newly created CPU
# implementation has not yet acquired a public handle and still needs an owner.
string(REPLACE "            int instance = instances->size();\n            instances->push_back(bestBeagle);"
    "            std::unique_ptr<beagle::BeagleImpl> pendingInstance(bestBeagle);\n            int instance = instances->size();\n            instances->push_back(bestBeagle);\n            pendingInstance.release();" core_suffix "${core_suffix}")
string(PREPEND core_prefix "#include \"beagle_private_row_pad.hpp\"\n")
string(APPEND core_suffix [=[

aioi_beagle::RowPadUpload* aioi_beagle::find_row_pad(int instance) noexcept {
    if (!instances || instance < 0 || static_cast<std::size_t>(instance) >= instances->size())
        return nullptr;
    auto* upload = dynamic_cast<RowPadUpload*>((*instances)[instance]);
    return upload && upload->supports_row_pad() ? upload : nullptr;
}
]=])
file(CONFIGURE OUTPUT "${CMAKE_BINARY_DIR}/beagle-overlay/beagle.cpp" CONTENT "${core_prefix}\n// Resource benchmarking API excluded in the aioi CPU subset.\n${core_suffix}" @ONLY)
# findPlugin allocates PluginInfo before dlopen. Optional absent plugins throw,
# so retain ownership until successful map insertion rather than leaking each
# failed probe. The pinned upstream tree remains unchanged.
file(READ "${beagle_src}/plugin/Plugin.cpp" plugin_source)
string(REPLACE "PluginInfo* pi = new PluginInfo;" "std::unique_ptr<PluginInfo> pi(new PluginInfo);" plugin_source "${plugin_source}")
string(REPLACE "    delete pi;" "    // The unique owner releases failed initialization." plugin_source "${plugin_source}")
string(REPLACE "m_plugin_map[name]=pi;\n    return pi->m_plugin;" "m_plugin_map[name]=pi.get();\n    return pi.release()->m_plugin;" plugin_source "${plugin_source}")
file(CONFIGURE OUTPUT "${CMAKE_BINARY_DIR}/beagle-overlay/Plugin.cpp" CONTENT "${plugin_source}" @ONLY)
# The pinned CPU destructor frees each frequency/weight row but omits the
# two owning pointer arrays. Free those arrays after the rows, without changing
# any numerical operation or source archive.
file(READ "${beagle_src}/CPU/BeagleCPUImpl.hpp" cpu_source)
string(REPLACE "    for(unsigned int i=0; i<kMatrixCount; i++) {" "    free(gCategoryWeights);\n    free(gStateFrequencies);\n\n    for(unsigned int i=0; i<kMatrixCount; i++) {" cpu_source "${cpu_source}")
# Compact tips now exercise setTipStates. Preserve the previous owner on
# allocation failure, return the C API error, and release it on replacement.
# Use the same 32-byte POSIX alignment without mallocAligned's debug abort.
set(aioi_tip_states_old [=[    gTipStates[tipIndex] = (int*) mallocAligned(sizeof(int) * kPaddedPatternCount);
    // TODO: What if this throws a memory full error?
    for (int j = 0; j < kPatternCount; j++) {
        gTipStates[tipIndex][j] = (inStates[j] < kStateCount ? inStates[j] : kStateCount);
    }
    for (int j = kPatternCount; j < kPaddedPatternCount; j++) {
        gTipStates[tipIndex][j] = kStateCount;
    }]=])
string(FIND "${cpu_source}" "${aioi_tip_states_old}" aioi_tip_states_begin)
if(aioi_tip_states_begin LESS 0)
    message(FATAL_ERROR "Audited BEAGLE compact tip allocation changed")
endif()
string(REPLACE "${aioi_tip_states_old}" [=[    void* storage = NULL;
#if defined(WIN32)
    storage = malloc(sizeof(int) * kPaddedPatternCount);
#else
    if (posix_memalign(&storage, 32, sizeof(int) * kPaddedPatternCount) != 0)
        return BEAGLE_ERROR_OUT_OF_MEMORY;
#endif
    if (storage == NULL) return BEAGLE_ERROR_OUT_OF_MEMORY;
    int* nextStates = static_cast<int*>(storage);
    for (int j = 0; j < kPatternCount; j++) {
        nextStates[j] = (inStates[j] < kStateCount ? inStates[j] : kStateCount);
    }
    for (int j = kPatternCount; j < kPaddedPatternCount; j++) {
        nextStates[j] = kStateCount;
    }
    free(gTipStates[tipIndex]);
    gTipStates[tipIndex] = nextStates;]=] cpu_source "${cpu_source}")
# setPatternPartitions replaces four derivative scratch buffers. Upstream
# overwrites their owners without freeing the previous allocations. Allocate
# replacements under scoped ownership, then release the old buffers together.
string(REPLACE "#include <cstdlib>" "#include <cstdlib>\n#include <memory>" cpu_source "${cpu_source}")
set(aioi_partition_scratch_old [=[    kPartitionCount = partitionCount;
    grandDenominatorDerivTmp = (REALTYPE*) mallocAligned(sizeof(REALTYPE) * (kPaddedPatternCount + 1) * kPartitionCount);
    grandNumeratorDerivTmp = (REALTYPE*) mallocAligned(sizeof(REALTYPE) * (kPaddedPatternCount + 1)* kPartitionCount);
    firstDerivTmp =  (REALTYPE*) mallocAligned(sizeof(REALTYPE) * kPaddedPatternCount * kStateCount * kPartitionCount);
    secondDerivTmp =  (REALTYPE*) mallocAligned(sizeof(REALTYPE) * kPaddedPatternCount * kStateCount * kPartitionCount);]=])
string(FIND "${cpu_source}" "${aioi_partition_scratch_old}" aioi_partition_scratch_begin)
if(aioi_partition_scratch_begin LESS 0)
    message(FATAL_ERROR "Audited BEAGLE partition scratch allocation changed")
endif()
string(REPLACE "${aioi_partition_scratch_old}" [=[    using ScratchOwner = std::unique_ptr<REALTYPE, decltype(&std::free)>;
    auto allocateScratch = [this](size_t bytes) -> ScratchOwner {
        return ScratchOwner(static_cast<REALTYPE*>(mallocAligned(bytes)), &std::free);
    };
    auto nextDenominator = allocateScratch(sizeof(REALTYPE) * (kPaddedPatternCount + 1) * partitionCount);
    auto nextNumerator = allocateScratch(sizeof(REALTYPE) * (kPaddedPatternCount + 1) * partitionCount);
    auto nextFirst = allocateScratch(sizeof(REALTYPE) * kPaddedPatternCount * kStateCount * partitionCount);
    auto nextSecond = allocateScratch(sizeof(REALTYPE) * kPaddedPatternCount * kStateCount * partitionCount);
    if (!nextDenominator || !nextNumerator || !nextFirst || !nextSecond)
        return BEAGLE_ERROR_OUT_OF_MEMORY;
    free(grandDenominatorDerivTmp);
    free(grandNumeratorDerivTmp);
    free(firstDerivTmp);
    free(secondDerivTmp);
    grandDenominatorDerivTmp = nextDenominator.release();
    grandNumeratorDerivTmp = nextNumerator.release();
    firstDerivTmp = nextFirst.release();
    secondDerivTmp = nextSecond.release();
    kPartitionCount = partitionCount;]=] cpu_source "${cpu_source}")
# Exact identity-category shortcut in the audited generic PP kernel only.
string(FIND "${cpu_source}" "void BeagleCPUImpl<BEAGLE_CPU_GENERIC>::calcPartialsPartials(" aioi_pp_begin)
string(FIND "${cpu_source}" "void BeagleCPUImpl<BEAGLE_CPU_GENERIC>::calcPrePartialsPartials(" aioi_pp_end)
if(aioi_pp_begin LESS 0 OR aioi_pp_end LESS aioi_pp_begin)
    message(FATAL_ERROR "Audited generic PP kernel markers changed")
endif()
math(EXPR aioi_pp_size "${aioi_pp_end}-${aioi_pp_begin}")
string(SUBSTRING "${cpu_source}" 0 ${aioi_pp_begin} aioi_pp_prefix)
string(SUBSTRING "${cpu_source}" ${aioi_pp_begin} ${aioi_pp_size} aioi_pp_body)
string(SUBSTRING "${cpu_source}" ${aioi_pp_end} -1 aioi_pp_suffix)
string(REPLACE "        for (int k = startPattern; k < endPattern; k++) {" [=[        bool identity = kStateCount == 20 && destP != partials1 && destP != partials2;
        for(int i=0;identity && i<kStateCount;++i) for(int j=0;j<kStateCount;++j) {
            const double expected=i==j?1.0:0.0;
            if(matrices1[matrixOffset+i*matrixIncr+j]!=expected || matrices2[matrixOffset+i*matrixIncr+j]!=expected) {identity=false;break;}
        }
        if(identity) {
            for(int k=startPattern;k<endPattern;++k) {
                for(int i=0;i<kStateCount;++i) *(destPtr++)=(partials1Ptr[i]*partials2Ptr[i])+0.0;
                destPtr+=P_PAD;partials1Ptr+=kPartialsPaddedStateCount;partials2Ptr+=kPartialsPaddedStateCount;
            }
            continue;
        }
#if defined(AIOI_BEAGLE_ARM64_PARTIALS) && defined(__aarch64__) && defined(__ARM_NEON)
        if (kStateCount == 20 && T_PAD == 1 && P_PAD == 0 && destP != partials1 && destP != partials2 &&
            aioi_beagle::protein_partials(destPtr, partials1Ptr, partials2Ptr, matrices1 + matrixOffset,
                                         matrices2 + matrixOffset, endPattern - startPattern)) continue;
#endif
        for (int k = startPattern; k < endPattern; k++) {]=] aioi_pp_body "${aioi_pp_body}")
set(cpu_source "${aioi_pp_prefix}${aioi_pp_body}${aioi_pp_suffix}")
# The generic compact-tip/partial projection uses a padded 20 by 21 matrix.
set(aioi_sp_loop [=[        const REALTYPE* partials2Ptr = &partials2[v];
        REALTYPE* destPtr = &destP[v];
        for (int k = startPattern; k < endPattern; k++) {
            int w = l * kMatrixSize;
            int state1 = states1[k];
            for (int i = 0; i < kStateCount; i++) {]=])
string(FIND "${cpu_source}" "${aioi_sp_loop}" aioi_sp_start)
if(aioi_sp_start LESS 0)
    message(FATAL_ERROR "Audited BEAGLE state/partial loop changed")
endif()
string(REPLACE "${aioi_sp_loop}" [=[        const REALTYPE* partials2Ptr = &partials2[v];
        REALTYPE* destPtr = &destP[v];
#if defined(AIOI_BEAGLE_ARM64_PARTIALS) && defined(__aarch64__) && defined(__ARM_NEON)
        if (kStateCount == 20 && T_PAD == 1 && P_PAD == 0 && destP != partials2 &&
            aioi_beagle::protein_states(destPtr, states1 + startPattern, partials2Ptr, matrices1 + matrixOffset,
                                       matrices2 + matrixOffset, endPattern - startPattern)) continue;
#endif
        for (int k = startPattern; k < endPattern; k++) {
            int w = l * kMatrixSize;
            int state1 = states1[k];
            for (int i = 0; i < kStateCount; i++) {]=] cpu_source "${cpu_source}")
# Return failures in assertion-enabled builds too. Preserve other assertions.
string(FIND "${cpu_source}" "void* BeagleCPUImpl<BEAGLE_CPU_GENERIC>::mallocAligned(size_t size) {" aioi_alloc_begin)
string(FIND "${cpu_source}" "void BeagleCPUImpl<BEAGLE_CPU_GENERIC>::threadWaiting(" aioi_alloc_end)
if(aioi_alloc_begin LESS 0 OR aioi_alloc_end LESS aioi_alloc_begin)
    message(FATAL_ERROR "Audited BEAGLE aligned-allocation helper changed")
endif()
math(EXPR aioi_alloc_size "${aioi_alloc_end}-${aioi_alloc_begin}")
string(SUBSTRING "${cpu_source}" 0 ${aioi_alloc_begin} aioi_alloc_prefix)
string(SUBSTRING "${cpu_source}" ${aioi_alloc_begin} ${aioi_alloc_size} aioi_alloc_body)
string(SUBSTRING "${cpu_source}" ${aioi_alloc_end} -1 aioi_alloc_suffix)
string(REGEX MATCHALL "assert[(]0[)]" aioi_alloc_assertions "${aioi_alloc_body}")
list(LENGTH aioi_alloc_assertions aioi_alloc_assertion_count)
if(NOT aioi_alloc_assertion_count EQUAL 2)
    message(FATAL_ERROR "Audited BEAGLE allocation-failure assertions changed")
endif()
string(REPLACE "assert(0);" "return NULL;" aioi_alloc_body "${aioi_alloc_body}")
set(cpu_source "${aioi_alloc_prefix}${aioi_alloc_body}${aioi_alloc_suffix}")

# The CPU factory deletes an implementation when createInstance throws. Its
# counts are already published before the first EigenDecomposition allocation,
# while the owning pointer arrays can still be null. Keep cleanup valid then.
string(FIND "${cpu_source}" "BeagleCPUImpl<BEAGLE_CPU_GENERIC>::~BeagleCPUImpl() {" aioi_cleanup_begin)
string(FIND "${cpu_source}" "int BeagleCPUImpl<BEAGLE_CPU_GENERIC>::createInstance(" aioi_cleanup_end)
if(aioi_cleanup_begin LESS 0 OR aioi_cleanup_end LESS aioi_cleanup_begin)
    message(FATAL_ERROR "Audited BEAGLE CPU cleanup markers changed")
endif()
math(EXPR aioi_cleanup_size "${aioi_cleanup_end}-${aioi_cleanup_begin}")
string(SUBSTRING "${cpu_source}" 0 ${aioi_cleanup_begin} aioi_cleanup_prefix)
string(SUBSTRING "${cpu_source}" ${aioi_cleanup_begin} ${aioi_cleanup_size} aioi_cleanup_body)
string(SUBSTRING "${cpu_source}" ${aioi_cleanup_end} -1 aioi_cleanup_suffix)
foreach(owner IN ITEMS gCategoryWeights gStateFrequencies gTransitionMatrices gPartials gTipStates gAutoScaleBuffers gScaleBuffers)
    set(aioi_cleanup_old "if (${owner}[i] != NULL)")
    string(FIND "${aioi_cleanup_body}" "${aioi_cleanup_old}" aioi_cleanup_found)
    if(aioi_cleanup_found LESS 0)
        message(FATAL_ERROR "Audited BEAGLE CPU cleanup owner ${owner} changed")
    endif()
    string(REPLACE "${aioi_cleanup_old}" "if (${owner} != NULL && ${owner}[i] != NULL)" aioi_cleanup_body "${aioi_cleanup_body}")
endforeach()
string(REPLACE "if (gScaleBuffers[0] != NULL)" "if (gScaleBuffers != NULL && gScaleBuffers[0] != NULL)" aioi_cleanup_body "${aioi_cleanup_body}")
set(cpu_source "${aioi_cleanup_prefix}${aioi_cleanup_body}${aioi_cleanup_suffix}")

# Row owners also need zeroed entries if allocation fails between two rows.
# Restrict these replacements to creation; no numerical buffer is zero-filled.
string(FIND "${cpu_source}" "int BeagleCPUImpl<BEAGLE_CPU_GENERIC>::createInstance(" aioi_creation_begin)
string(FIND "${cpu_source}" "int BeagleCPUImpl<BEAGLE_CPU_GENERIC>::setTipStates(" aioi_creation_end)
if(aioi_creation_begin LESS 0 OR aioi_creation_end LESS aioi_creation_begin)
    message(FATAL_ERROR "Audited BEAGLE CPU creation markers changed")
endif()
math(EXPR aioi_creation_size "${aioi_creation_end}-${aioi_creation_begin}")
string(SUBSTRING "${cpu_source}" 0 ${aioi_creation_begin} aioi_creation_prefix)
string(SUBSTRING "${cpu_source}" ${aioi_creation_begin} ${aioi_creation_size} aioi_creation_body)
string(SUBSTRING "${cpu_source}" ${aioi_creation_end} -1 aioi_creation_suffix)
string(REPLACE "gPartials = (REALTYPE**) malloc(sizeof(REALTYPE*) * kBufferCount);" "gPartials = (REALTYPE**) calloc(kBufferCount, sizeof(REALTYPE*));" aioi_creation_body "${aioi_creation_body}")
string(REPLACE "gTipStates = (int**) malloc(sizeof(int*) * kBufferCount);" "gTipStates = (int**) calloc(kBufferCount, sizeof(int*));" aioi_creation_body "${aioi_creation_body}")
string(REPLACE "gTransitionMatrices = (REALTYPE**) malloc(sizeof(REALTYPE*) * kMatrixCount);" "gTransitionMatrices = (REALTYPE**) calloc(kMatrixCount, sizeof(REALTYPE*));" aioi_creation_body "${aioi_creation_body}")
string(REPLACE "gScaleBuffers = (REALTYPE**) malloc(sizeof(REALTYPE*) * kScaleBufferCount);" "gScaleBuffers = (REALTYPE**) calloc(kScaleBufferCount, sizeof(REALTYPE*));" aioi_creation_body "${aioi_creation_body}")
string(REPLACE "gScaleBuffers = (REALTYPE**) malloc(sizeof(REALTYPE*));" "gScaleBuffers = (REALTYPE**) calloc(1, sizeof(REALTYPE*));" aioi_creation_body "${aioi_creation_body}")
string(REPLACE "gAutoScaleBuffers = (signed short**) malloc(sizeof(signed short*) * kScaleBufferCount);" "gAutoScaleBuffers = (signed short**) calloc(kScaleBufferCount, sizeof(signed short*));" aioi_creation_body "${aioi_creation_body}")
set(cpu_source "${aioi_creation_prefix}${aioi_creation_body}${aioi_creation_suffix}")

file(MAKE_DIRECTORY "${CMAKE_BINARY_DIR}/beagle-overlay/libhmsbeagle/CPU")
configure_file("${CMAKE_CURRENT_LIST_DIR}/beagle_scale_policy.hpp"
               "${CMAKE_BINARY_DIR}/beagle-overlay/libhmsbeagle/CPU/beagle_scale_policy.hpp" COPYONLY)
# Both scalar methods map a zero maximum to one and use the reciprocal
# guard below. The SIMD overloads share that policy and decline float.
function(aioi_add_log_scaling source_name class_name states)
    set(body "${${source_name}}")
    set(eligible "kStateCount == ${states} && P_PAD == 0 && kCategoryCount == 4 && (kFlags & BEAGLE_FLAG_SCALERS_LOG)")
    foreach(method IN ITEMS rescalePartials rescalePartialsByPartition)
        string(FIND "${body}" "void ${class_name}<BEAGLE_CPU_GENERIC>::${method}(" start)
        if(start LESS 0)
            message(FATAL_ERROR "Audited BEAGLE ${class_name}::${method} changed")
        endif()
        string(SUBSTRING "${body}" ${start} -1 tail)
        if(method STREQUAL "rescalePartialsByPartition")
            # Reuse the scalar loop's bounds. Only the first site moves within
            # each category, whose stride still spans the full padded buffer.
            set(marker "int startPattern = gPatternPartitionsStartPatterns[partitionIndex];
    int endPattern = gPatternPartitionsStartPatterns[partitionIndex + 1];")
            set(empty_check "\n    if (startPattern == endPattern) return;")
            set(args "destP + static_cast<std::size_t>(startPattern) * ${states}, scaleFactors + startPattern,
            cumulativeScaleFactors ? cumulativeScaleFactors + startPattern : nullptr,
            endPattern - startPattern")
        else()
            set(marker "{")
            set(empty_check "")
            set(args "destP, scaleFactors, cumulativeScaleFactors, kPatternCount")
        endif()
        string(FIND "${tail}" "${marker}" offset)
        string(FIND "${tail}" "\n}" method_end)
        if(offset LESS 0 OR offset GREATER_EQUAL method_end)
            message(FATAL_ERROR "Audited BEAGLE ${class_name}::${method} bounds changed")
        endif()
        string(LENGTH "${marker}" length)
        math(EXPR split "${start}+${offset}+${length}")
        string(SUBSTRING "${body}" 0 ${split} prefix)
        string(SUBSTRING "${body}" ${split} -1 suffix)
        set(call "aioi_beagle::scale_four_categories<${states}>(
            ${args}, kPaddedPatternCount)")
        set(body "${prefix}${empty_check}
#if defined(AIOI_BEAGLE_X86_PARTIALS)
    if (${eligible} &&
        __builtin_cpu_supports(\"avx\") && ${call}) return;
#endif
#if defined(AIOI_BEAGLE_ARM64_PARTIALS) && defined(__aarch64__) && defined(__ARM_NEON)
    if (${eligible} &&
        ${call}) return;
#endif
${suffix}")
    endforeach()
    set(${source_name} "${body}" PARENT_SCOPE)
endfunction()
function(aioi_guard_scaling_reciprocal source_name)
    set(body "${${source_name}}")
    set(reciprocal "REALTYPE oneOverMax = REALTYPE(1.0) / max;")
    set(apply "destP[offset++] *= oneOverMax;")
    string(FIND "${body}" "${reciprocal}" reciprocal_pos)
    string(FIND "${body}" "${apply}" apply_pos)
    if(reciprocal_pos LESS 0 OR apply_pos LESS 0)
        message(FATAL_ERROR "Audited BEAGLE scaling operations changed")
    endif()
    string(REPLACE "${reciprocal}"
        "const bool divide = aioi_beagle::scale_requires_division(max);
        const REALTYPE oneOverMax = divide ? REALTYPE(0) : REALTYPE(1) / max;" body "${body}")
    string(REPLACE "${apply}"
        "{
                    destP[offset] = divide ? destP[offset] / max : destP[offset] * oneOverMax;
                    ++offset;
                }" body "${body}")
    string(PREPEND body "#include \"beagle_scale_policy.hpp\"\n")
    set(${source_name} "${body}" PARENT_SCOPE)
endfunction()
aioi_add_log_scaling(cpu_source BeagleCPUImpl 20)
aioi_guard_scaling_reciprocal(cpu_source)
# Only the whole-buffer manual accumulator. Keep the upstream loop for
# linear scale factors, aliases and the remainder of the log buffers.
set(aioi_scale_loop [=[        REALTYPE* cumulativeScaleBuffer = gScaleBuffers[cumulativeScalingIndex];
        for(int i=0; i<count; i++) {
            const REALTYPE* scaleBuffer = gScaleBuffers[scalingIndices[i]];
            for(int j=0; j<kPatternCount; j++) {]=])
string(FIND "${cpu_source}" "${aioi_scale_loop}" aioi_scale_pos)
if(aioi_scale_pos LESS 0)
    message(FATAL_ERROR "Audited BEAGLE scale accumulator changed")
endif()
string(REPLACE "${aioi_scale_loop}" [=[        REALTYPE* cumulativeScaleBuffer = gScaleBuffers[cumulativeScalingIndex];
        const int first = count >= 2 && kPatternCount >= 16 && (kFlags & BEAGLE_FLAG_SCALERS_LOG)
            ? aioi_beagle::accumulate_log_groups(gScaleBuffers, scalingIndices, count,
                                                 cumulativeScalingIndex, kPatternCount)
            : 0;
        for(int i=first; i<count; i++) {
            const REALTYPE* scaleBuffer = gScaleBuffers[scalingIndices[i]];
            for(int j=0; j<kPatternCount; j++) {]=] cpu_source "${cpu_source}")
string(PREPEND cpu_source "#if defined(AIOI_BEAGLE_X86_PARTIALS)\n#include \"beagle_x86_partials.hpp\"\n#endif\n")
file(SHA256 "${beagle_src}/CPU/BeagleCPU4StateImpl.hpp" aioi_cpu4_hash)
if(NOT aioi_cpu4_hash STREQUAL "85f67b8ef6c136d43b78f021e5f11e417a19fc5bb5df38efbcd03d8f5ed074fb")
    message(FATAL_ERROR "BEAGLE four-state kernel differs from audited commit")
endif()
file(READ "${beagle_src}/CPU/BeagleCPU4StateImpl.hpp" cpu4_source)
aioi_add_log_scaling(cpu4_source BeagleCPU4StateImpl 4)
aioi_guard_scaling_reciprocal(cpu4_source)
foreach(method IN ITEMS calcPartialsPartials calcStatesPartials)
    string(FIND "${cpu4_source}" "void BeagleCPU4StateImpl<BEAGLE_CPU_GENERIC>::${method}(" start)
    if(start LESS 0)
        message(FATAL_ERROR "Audited BEAGLE DNA method ${method} changed")
    endif()
    string(SUBSTRING "${cpu4_source}" ${start} -1 body)
    string(FIND "${body}" "{" brace)
    math(EXPR split "${start}+${brace}+1")
    string(SUBSTRING "${cpu4_source}" 0 ${split} prefix)
    string(SUBSTRING "${cpu4_source}" ${split} -1 suffix)
    if(method STREQUAL "calcPartialsPartials")
        set(call "dna_partials(destP,partials1,matrices1,partials2,matrices2")
        set(marker "        PREFETCH_MATRIX(1,matrices1,w);")
        string(FIND "${suffix}" "\n}" method_end)
        string(FIND "${suffix}" "${marker}" position)
        if(position LESS 0 OR position GREATER_EQUAL method_end)
            message(FATAL_ERROR "Audited BEAGLE DNA partial projection changed")
        endif()
        string(SUBSTRING "${suffix}" 0 ${position} before)
        string(SUBSTRING "${suffix}" ${position} -1 after)
        set(suffix "${before}
#if defined(AIOI_BEAGLE_ARM64_PARTIALS) && defined(__aarch64__) && defined(__ARM_NEON)
        if (T_PAD == 1 && P_PAD == 0 && endPattern - startPattern >= 8 &&
            (matrices1[w] == 1. || matrices2[w] == 1.) &&
            aioi_beagle::dna_identity_pair(destP + u, partials1 + u, matrices1 + w,
                                          partials2 + u, matrices2 + w, endPattern - startPattern)) continue;
#if defined(__apple_build_version__) && __clang_major__ == 21 && defined(NDEBUG) && defined(__OPTIMIZE__) && !defined(__FAST_MATH__)
        if (T_PAD == 1 && P_PAD == 0 && endPattern - startPattern >= 8 &&
            aioi_beagle::dna_dense_pair(destP + u, partials1 + u, matrices1 + w,
                                       partials2 + u, matrices2 + w, endPattern - startPattern)) continue;
#endif
#endif
${after}")
    else()
        set(call "dna_states(destP,states1,matrices1,partials2,matrices2")
        # Leave the ordinary CPU4 loop alone. In the identity-capable loop,
        # reuse its padded offsets and its ordered projection on any refusal.
        set(marker "        PREFETCH_MATRIX(2,matrices2,w);")
        string(FIND "${suffix}" "${marker}" projection)
        string(FIND "${suffix}" "\n}" method_end)
        if(projection LESS 0 OR projection GREATER_EQUAL method_end)
            message(FATAL_ERROR "Audited BEAGLE DNA state/partial projection changed")
        endif()
        string(SUBSTRING "${suffix}" 0 ${method_end} state_loop)
        string(REPLACE "${marker}" "        if (aioi_beagle::dna_identity_states(destP + u, states1 + startPattern, matrices1 + w,
                                                partials2 + u, matrices2 + w, endPattern - startPattern)) continue;
${marker}" fast_loop "${state_loop}")
        # Avoid packing five columns on short ranges. A first-word screen
        # keeps the SIMD setup out of ordinary calls. The by-value lambda
        # isolates that loop, which still checks all 16 entries per category.
        set(suffix "
#if defined(AIOI_BEAGLE_ARM64_PARTIALS) && defined(__aarch64__) && defined(__ARM_NEON)
    if (T_PAD == 1 && P_PAD == 0 && std::is_same<REALTYPE, double>::value &&
        endPattern - startPattern >= 8) {
        const REALTYPE one = 1;
        for (int category = 0; category < kCategoryCount; ++category) {
            if (std::memcmp(matrices2 + category * kMatrixSize, &one, sizeof one)) continue;
            return [=]() {
${fast_loop}
            }();
        }
    }
#endif
${suffix}")
    endif()
    set(cpu4_source "${prefix}
#if defined(AIOI_BEAGLE_X86_PARTIALS)
    if (T_PAD == 1 && P_PAD == 0 && __builtin_cpu_supports(\"avx\") &&
        aioi_beagle::${call},kPaddedPatternCount,kCategoryCount,startPattern,endPattern)) return;
#endif
${suffix}")
endforeach()

# Use a separate concrete subtype for the private CPU4 capability. Neither
# standard BEAGLE class declarations nor transition setter bodies change.
string(PREPEND cpu4_source "#include \"beagle_cpu4_row_pad.hpp\"\n")
set(aioi_cpu4_factory "    BeagleImpl* impl = new BeagleCPU4StateImpl<REALTYPE, T_PAD_DEFAULT, P_PAD_DEFAULT>();")
string(FIND "${cpu4_source}" "${aioi_cpu4_factory}" aioi_cpu4_factory_pos)
if(aioi_cpu4_factory_pos LESS 0)
    message(FATAL_ERROR "Audited BEAGLE four-state factory changed")
endif()
string(REPLACE "${aioi_cpu4_factory}" [=[
    using Cpu4 = BeagleCPU4StateImpl<REALTYPE, T_PAD_DEFAULT, P_PAD_DEFAULT>;
#if AIOI_GNU_X86_ROW_PAD && defined(AIOI_BEAGLE_X86_PARTIALS)
    BeagleImpl* impl = std::is_same<REALTYPE, double>::value && patternCount == 768 && categoryCount == 4
        ? static_cast<BeagleImpl*>(new aioi_beagle::Cpu4RowPad<BeagleCPU4StateImpl<double, 1, 0>>())
        : new Cpu4();
#else
    BeagleImpl* impl = new Cpu4();
#endif
]=] cpu4_source "${cpu4_source}")
file(CONFIGURE OUTPUT "${CMAKE_BINARY_DIR}/beagle-overlay/libhmsbeagle/CPU/BeagleCPU4StateImpl.hpp" CONTENT "${cpu4_source}" @ONLY)
file(CONFIGURE OUTPUT "${CMAKE_BINARY_DIR}/beagle-overlay/libhmsbeagle/CPU/BeagleCPUImpl.hpp" CONTENT "${cpu_source}" @ONLY)
add_library(aioi_beagle SHARED
    "${CMAKE_BINARY_DIR}/beagle-overlay/beagle.cpp"
    "${CMAKE_BINARY_DIR}/beagle-overlay/Plugin.cpp"
    "${beagle_src}/plugin/UnixSharedLibrary.cpp")
option(AIOI_ENABLE_CPU_SIMD "Enable runtime guarded 20-state CPU SIMD" ON)
# Darwin can compile several slices regardless of CMAKE_SYSTEM_PROCESSOR.
# The AVX sources require an all-x86 target. The NEON code also checks the
# compiler's architecture macros, so it can participate in a universal build.
set(aioi_cpu_archs "${CMAKE_SYSTEM_PROCESSOR}")
if(APPLE AND CMAKE_OSX_ARCHITECTURES)
    set(aioi_cpu_archs "${CMAKE_OSX_ARCHITECTURES}")
endif()

# Keep separate multiply/add operations without disabling the FMA ISA feature.
# A no-fma target can reject always_inline intrinsics on an FMA-enabled baseline.
# Ordered Apple arm64 transitions and R4 fits rely on default contraction.
function(aioi_x86_policy archs out_x86_only out_options)
    set(x86_archs "${archs}")
    list(FILTER x86_archs INCLUDE REGEX "^(x86_64h?|AMD64|amd64)$")
    set(x86_only OFF)
    set(options "")
    if(x86_archs AND x86_archs STREQUAL archs AND CMAKE_CXX_COMPILER_ID MATCHES "GNU|Clang")
        set(x86_only ON)
        set(options -ffp-contract=off)
    elseif(APPLE AND CMAKE_CXX_COMPILER_ID MATCHES "Clang")
        # Clang matches -Xarch_ exactly, including the Haswell subtype.
        foreach(arch IN LISTS x86_archs)
            list(APPEND options "SHELL:-Xarch_${arch} -ffp-contract=off")
        endforeach()
    endif()
    set(${out_x86_only} "${x86_only}" PARENT_SCOPE)
    set(${out_options} "${options}" PARENT_SCOPE)
endfunction()
aioi_x86_policy("${aioi_cpu_archs}" aioi_x86_only aioi_x86_fp_options)

if(BUILD_TESTING AND APPLE AND CMAKE_CXX_COMPILER_ID MATCHES "Clang")
    function(aioi_expect_x86_policy archs expected_only expected_options)
        aioi_x86_policy("${archs}" only options)
        if(NOT only STREQUAL expected_only OR NOT options STREQUAL expected_options)
            message(FATAL_ERROR "Unexpected x86 policy for '${archs}': all-x86=${only}, flags='${options}'")
        endif()
    endfunction()
    aioi_expect_x86_policy("arm64" OFF "")
    aioi_expect_x86_policy("x86_64h" ON "-ffp-contract=off")
    aioi_expect_x86_policy("x86_64;x86_64h" ON "-ffp-contract=off")
    aioi_expect_x86_policy("arm64;x86_64" OFF "SHELL:-Xarch_x86_64 -ffp-contract=off")
    aioi_expect_x86_policy("arm64;x86_64h" OFF "SHELL:-Xarch_x86_64h -ffp-contract=off")
    aioi_expect_x86_policy("x86_64;arm64;x86_64h" OFF
        "SHELL:-Xarch_x86_64 -ffp-contract=off;SHELL:-Xarch_x86_64h -ffp-contract=off")
endif()
set(aioi_beagle_avx20 OFF)
file(READ "${beagle_src}/CPU/BeagleCPUPlugin.cpp" cpu_plugin_source)
string(PREPEND cpu_plugin_source "#if defined(AIOI_BEAGLE_ARM64_PARTIALS) && defined(__aarch64__) && defined(__ARM_NEON)\n#include \"beagle_arm64_partials.hpp\"\n#endif\n")
# Match the CPU factory declaration and definition to its loader function type.
file(SHA256 "${beagle_src}/CPU/BeagleCPUPlugin.h" aioi_cpu_plugin_header_hash)
if(NOT aioi_cpu_plugin_header_hash STREQUAL "90400024a15200142b892c5af13c460076b5207bd579e64bb308e9b07af0b0de")
    message(FATAL_ERROR "BEAGLE CPU plugin declaration differs from audited commit")
endif()
file(READ "${beagle_src}/CPU/BeagleCPUPlugin.h" cpu_plugin_header)
string(REPLACE "void* plugin_init(void);" "beagle::plugin::Plugin* plugin_init(void);"
    cpu_plugin_header "${cpu_plugin_header}")
file(CONFIGURE OUTPUT "${CMAKE_BINARY_DIR}/beagle-overlay/libhmsbeagle/CPU/BeagleCPUPlugin.h"
    CONTENT "${cpu_plugin_header}" @ONLY)
string(REPLACE "void* plugin_init(void){" "beagle::plugin::Plugin* plugin_init(void){"
    cpu_plugin_source "${cpu_plugin_source}")
string(REPLACE "#include <iostream>" "#include <iostream>\n#include <type_traits>"
    cpu_plugin_source "${cpu_plugin_source}")
string(APPEND cpu_plugin_source [=[
static_assert(std::is_same<decltype(&plugin_init), beagle::plugin::plugin_init_func>::value,
              "BEAGLE CPU plugin factory must match its loader function type");
]=])
if(AIOI_ENABLE_CPU_SIMD AND aioi_x86_only)
    include(CheckCXXCompilerFlag)
    check_cxx_compiler_flag("-mavx" aioi_has_mavx)
    if(aioi_has_mavx)
        set(aioi_beagle_avx20 ON)
        string(REPLACE "#include <iostream>" "#include <iostream>\nbeagle::BeagleImplFactory* aioi_beagle_avx20_factory();\nstatic bool aioi_beagle_avx20_available() { __builtin_cpu_init();return __builtin_cpu_supports(\"avx\"); }" cpu_plugin_source "${cpu_plugin_source}")
        string(REPLACE "beagleResources.push_back(resource);" "if(aioi_beagle_avx20_available()) resource.supportFlags |= BEAGLE_FLAG_VECTOR_AVX;\n    beagleResources.push_back(resource);" cpu_plugin_source "${cpu_plugin_source}")
        string(REPLACE "beagleFactories.push_back(new beagle::cpu::BeagleCPUImplFactory<float>());" "beagleFactories.push_back(new beagle::cpu::BeagleCPUImplFactory<float>());\n    if(aioi_beagle_avx20_available()) beagleFactories.push_front(aioi_beagle_avx20_factory());" cpu_plugin_source "${cpu_plugin_source}")
    endif()
endif()
file(CONFIGURE OUTPUT "${CMAKE_BINARY_DIR}/beagle-overlay/BeagleCPUPlugin.cpp" CONTENT "${cpu_plugin_source}" @ONLY)
add_library(aioi_beagle_cpu SHARED "${CMAKE_BINARY_DIR}/beagle-overlay/BeagleCPUPlugin.cpp")
if(AIOI_ENABLE_CPU_SIMD AND aioi_cpu_archs MATCHES "(^|;)(aarch64|arm64|ARM64)(;|$)")
    target_compile_definitions(aioi_beagle_cpu PRIVATE AIOI_BEAGLE_ARM64_PARTIALS=1)
    target_include_directories(aioi_beagle_cpu PRIVATE "${CMAKE_CURRENT_LIST_DIR}")
endif()
if(aioi_beagle_avx20)
    target_sources(aioi_beagle_cpu PRIVATE "${CMAKE_CURRENT_LIST_DIR}/beagle_avx20.cpp")
    target_compile_definitions(aioi_beagle_cpu PRIVATE AIOI_BEAGLE_X86_PARTIALS=1)
    target_include_directories(aioi_beagle_cpu PRIVATE "${CMAKE_CURRENT_LIST_DIR}")
endif()
# A newly introduced include overlay is not in an existing Ninja/Make depfile.
# Explicitly invalidate the CPU object when the generated header changes.
set_property(SOURCE "${CMAKE_BINARY_DIR}/beagle-overlay/BeagleCPUPlugin.cpp" APPEND PROPERTY OBJECT_DEPENDS
    "${CMAKE_BINARY_DIR}/beagle-overlay/libhmsbeagle/CPU/BeagleCPUImpl.hpp"
    "${CMAKE_BINARY_DIR}/beagle-overlay/libhmsbeagle/CPU/BeagleCPU4StateImpl.hpp"
    "${CMAKE_BINARY_DIR}/beagle-overlay/libhmsbeagle/CPU/BeagleCPUPlugin.h")
if(CMAKE_CXX_COMPILER_LAUNCHER MATCHES "(^|/)ccache$")
    # A direct-mode manifest from before this include overlay existed can still
    # point at the upstream header. Bind the generated input explicitly too.
    set(beagle_ccache_inputs "${CMAKE_BINARY_DIR}/beagle-overlay/libhmsbeagle/CPU/BeagleCPUImpl.hpp:${CMAKE_BINARY_DIR}/beagle-overlay/libhmsbeagle/CPU/BeagleCPUPlugin.h")
    if(DEFINED ENV{CCACHE_EXTRAFILES} AND NOT "$ENV{CCACHE_EXTRAFILES}" STREQUAL "")
        string(APPEND beagle_ccache_inputs ":$ENV{CCACHE_EXTRAFILES}")
    endif()
    set_property(TARGET aioi_beagle_cpu PROPERTY CXX_COMPILER_LAUNCHER
        "${CMAKE_COMMAND};-E;env;CCACHE_EXTRAFILES=${beagle_ccache_inputs};${CMAKE_CXX_COMPILER_LAUNCHER}")
endif()
foreach(target IN ITEMS aioi_beagle aioi_beagle_cpu)
    target_include_directories(${target} PRIVATE "${CMAKE_BINARY_DIR}/beagle-overlay" "${AIOI_BEAGLE_SOURCE_DIR}" "${beagle_src}")
    target_compile_features(${target} PRIVATE cxx_std_11)
    target_compile_definitions(${target} PRIVATE PACKAGE_VERSION="4.1.0" PLUGIN_VERSION="41")
    set_target_properties(${target} PROPERTIES LIBRARY_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/lib")
    if(APPLE)
        target_compile_definitions(${target} PRIVATE DLS_MACOS)
    endif()
endforeach()
target_include_directories(aioi_beagle PRIVATE "${CMAKE_CURRENT_LIST_DIR}" INTERFACE "${AIOI_BEAGLE_SOURCE_DIR}")
target_include_directories(aioi_beagle_cpu PRIVATE "${CMAKE_CURRENT_LIST_DIR}")
target_link_libraries(aioi_beagle PRIVATE ${CMAKE_DL_LIBS})
target_link_libraries(aioi_beagle_cpu PRIVATE aioi_beagle Threads::Threads)
# Consumers include independent dense-reference tests.
target_compile_options(aioi_beagle PUBLIC ${aioi_x86_fp_options})
set_target_properties(aioi_beagle PROPERTIES OUTPUT_NAME hmsbeagle VERSION 1)
if(APPLE)
    set_target_properties(aioi_beagle_cpu PROPERTIES OUTPUT_NAME hmsbeagle-cpu SUFFIX ".41.so")
    set_target_properties(aioi_beagle PROPERTIES INSTALL_RPATH "@loader_path")
else()
    set_target_properties(aioi_beagle_cpu PROPERTIES OUTPUT_NAME hmsbeagle-cpu SUFFIX ".so.41.0.0")
    set_target_properties(aioi_beagle PROPERTIES INSTALL_RPATH "$ORIGIN")
endif()
install(TARGETS aioi_beagle aioi_beagle_cpu LIBRARY DESTINATION "${CMAKE_INSTALL_LIBDIR}")
