# hellowgf: a daslang app on libwgf, the template for one: copy this folder and rename it.
# Its scripts are scripts/ (main.das is the main script); libwgf-daslang's host builds and runs them.
#
#   cmake -B build -DDASLANG_DIR=<daslang>              # native
#   emcmake cmake -B build-web -DDASLANG_DIR=<daslang>  # web
#
# with WGF_HOME, an environment variable, naming the libwgf (an unpacked one, or a libwgf
# checkout's dist/). DASLANG_DIR and WGF_DASLANG_DIR fall back to the environment variables of
# their names. README.md says more.
cmake_minimum_required(VERSION 3.16)
project(hellowgf CXX)

# inside libwgf-daslang, it is this folder's parent; a copy elsewhere names it
if(EXISTS "${CMAKE_CURRENT_LIST_DIR}/../host/wgf_daslang.cmake")
    get_filename_component(wgf_daslang_default "${CMAKE_CURRENT_LIST_DIR}/.." ABSOLUTE)
else()
    set(wgf_daslang_default "$ENV{WGF_DASLANG_DIR}")
endif()
set(WGF_DASLANG_DIR "${wgf_daslang_default}" CACHE PATH "a libwgf-daslang checkout")
set(DASLANG_DIR "$ENV{DASLANG_DIR}" CACHE PATH "a built daslang tree")
if(NOT EXISTS "${WGF_DASLANG_DIR}/host/wgf_daslang.cmake")
    message(FATAL_ERROR "hellowgf: set WGF_DASLANG_DIR to a libwgf-daslang checkout")
endif()
include("${WGF_DASLANG_DIR}/host/wgf_daslang.cmake")
wgf_daslang_app(hellowgf SCRIPTS scripts)
