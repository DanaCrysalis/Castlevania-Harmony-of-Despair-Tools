# build_wamrc.cmd's CMAKE_PROJECT_INCLUDE (runs right after wamr-compiler's project()):
# 1. an empty LibXml2::LibXml2 target: the repo's prebuilt LLVM 20.1.8 names it for LLVMWindowsManifest, which wamrc
#    never uses;
# 2. LLVMDebugInfoPDB's diaguids.lib re-pointed from the LLVM build machine's VS 2019 path to this PC's DIA SDK
#    (HOD_DIA_LIB), once find_package(LLVM) has made the imported targets;
# 3. __FILE__ without this PC's folders (/d1trimfile: WAMR's asserts and logs name their files; the shipped wamrc.exe
#    must pass leakcheck.py): HOD_TRIM_DIRS, a ;-list of folder prefixes.
if(NOT TARGET LibXml2::LibXml2)
  add_library(LibXml2::LibXml2 INTERFACE IMPORTED GLOBAL)
endif()
function(hod_fix_dia)
  if(TARGET LLVMDebugInfoPDB AND HOD_DIA_LIB)
    get_target_property(libs LLVMDebugInfoPDB INTERFACE_LINK_LIBRARIES)
    list(FILTER libs EXCLUDE REGEX "diaguids\\.lib$")
    list(PREPEND libs "${HOD_DIA_LIB}")
    set_target_properties(LLVMDebugInfoPDB PROPERTIES INTERFACE_LINK_LIBRARIES "${libs}")
  endif()
endfunction()
cmake_language(DEFER DIRECTORY "${CMAKE_SOURCE_DIR}" CALL hod_fix_dia)
foreach(d IN LISTS HOD_TRIM_DIRS)
  file(TO_NATIVE_PATH "${d}" nd)
  add_compile_options("$<$<COMPILE_LANGUAGE:C,CXX>:/d1trimfile:${nd}>")
endforeach()
