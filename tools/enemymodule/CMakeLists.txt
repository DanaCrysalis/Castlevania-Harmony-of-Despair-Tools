# One recompiled enemy module (a cloned DLC enemy DLL) built as a host library for a HarmonyRecomp build, against
# that build's rexglue SDK. Driven by tools/build_enemy_module.py:
#   cmake -S tools/enemymodule -B <build> -G Ninja -DCMAKE_BUILD_TYPE=Release
#         -DCMAKE_PREFIX_PATH=<installed SDK>   (or -DREXSDK_DIR=<SDK source tree>)
#         -DHOD_GEN_DIR=<codegen output dir> -DHOD_TARGET=harmonyrecomp_DLL_Xxxxx -DHOD_TABLE_BASE=0x86080000
cmake_minimum_required(VERSION 3.25)
project(hodenemymodule LANGUAGES C CXX)

set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

set(REXSDK_DIR "" CACHE PATH "rexglue-sdk source tree (instead of an installed SDK)")
if(REXSDK_DIR)
    add_subdirectory("${REXSDK_DIR}" rexglue-sdk EXCLUDE_FROM_ALL)
else()
    find_package(rexglue 0.8.0.0 REQUIRED CONFIG)
endif()

if(NOT HOD_GEN_DIR OR NOT HOD_TARGET)
    message(FATAL_ERROR "HOD_GEN_DIR and HOD_TARGET are required")
endif()
include("${HOD_GEN_DIR}/sources.cmake")
add_library(${HOD_TARGET} SHARED ${GENERATED_SOURCES})
target_include_directories(${HOD_TARGET} PRIVATE "${HOD_GEN_DIR}")
target_link_libraries(${HOD_TARGET} PRIVATE rex::runtime)
set_target_properties(${HOD_TARGET} PROPERTIES CXX_VISIBILITY_PRESET hidden)
if(HOD_TABLE_BASE)   # (SDKs whose table base is a compile-time define; others take it from codegen)
    target_compile_definitions(${HOD_TARGET} PRIVATE REX_FUNC_TABLE_BASE=${HOD_TABLE_BASE}ull)
endif()
if(COMMAND rexglue_configure_module_target)
    rexglue_configure_module_target(${HOD_TARGET})
endif()
