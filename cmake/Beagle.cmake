# Build only the audited generic CPU subset. Upstream CMake unconditionally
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
if(NOT beagle_api_hash STREQUAL "e52cf212c6fa4e5861b6f5ec57e69b0abb2a69ee3e2b04de22c6bb81ec5c0282"
   OR NOT beagle_core_hash STREQUAL "8fec5227cd7fc2960bc435f37d8dbfff38dc08cb8f717c9893aa1741f2dde01a"
   OR NOT beagle_license_hash STREQUAL "4228537b0e6176fb6b868cc6a2c8e404d7b0618e0319fa306e9b7d7a52b7033f")
    message(FATAL_ERROR "BEAGLE API/core/license differs from audited commit")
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
file(CONFIGURE OUTPUT "${CMAKE_BINARY_DIR}/beagle-overlay/beagle.cpp" CONTENT "${core_prefix}\n// Resource benchmarking API excluded in the aioi CPU subset.\n${core_suffix}" @ONLY)
add_library(aioi_beagle SHARED
    "${CMAKE_BINARY_DIR}/beagle-overlay/beagle.cpp"
    "${beagle_src}/plugin/Plugin.cpp"
    "${beagle_src}/plugin/UnixSharedLibrary.cpp")
add_library(aioi_beagle_cpu SHARED "${beagle_src}/CPU/BeagleCPUPlugin.cpp")
foreach(target IN ITEMS aioi_beagle aioi_beagle_cpu)
    target_include_directories(${target} PRIVATE "${CMAKE_BINARY_DIR}/beagle-overlay" "${AIOI_BEAGLE_SOURCE_DIR}" "${beagle_src}")
    target_compile_features(${target} PRIVATE cxx_std_11)
    target_compile_definitions(${target} PRIVATE PACKAGE_VERSION="4.1.0" PLUGIN_VERSION="41")
    set_target_properties(${target} PROPERTIES LIBRARY_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/lib")
    if(APPLE)
        target_compile_definitions(${target} PRIVATE DLS_MACOS)
    endif()
endforeach()
target_include_directories(aioi_beagle INTERFACE "${AIOI_BEAGLE_SOURCE_DIR}")
target_link_libraries(aioi_beagle PRIVATE ${CMAKE_DL_LIBS})
target_link_libraries(aioi_beagle_cpu PRIVATE aioi_beagle)
set_target_properties(aioi_beagle PROPERTIES OUTPUT_NAME hmsbeagle VERSION 1)
if(APPLE)
    set_target_properties(aioi_beagle_cpu PROPERTIES OUTPUT_NAME hmsbeagle-cpu SUFFIX ".41.so")
    set_target_properties(aioi_beagle PROPERTIES INSTALL_RPATH "@loader_path")
else()
    set_target_properties(aioi_beagle_cpu PROPERTIES OUTPUT_NAME hmsbeagle-cpu SUFFIX ".so.41.0.0")
    set_target_properties(aioi_beagle PROPERTIES INSTALL_RPATH "$ORIGIN")
endif()
install(TARGETS aioi_beagle aioi_beagle_cpu LIBRARY DESTINATION "${CMAKE_INSTALL_LIBDIR}")
