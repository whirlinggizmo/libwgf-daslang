# hellowgf: a daslang app on libwgf, the template for one: copy this folder and rename it.
# Its scripts are scripts/ (main.das is the program); libwgf-daslang's host builds and runs them.
#
#   cmake -B build -DDASLANG_DIR=<daslang> -DWGF_OUT=<staged libwgf>            # native
#   emcmake cmake -B build-web -DDASLANG_DIR=<daslang> -DWGF_OUT=<staged libwgf> # web
#
# Each setting falls back to the environment variable of its name. README.md says more.
cmake_minimum_required(VERSION 3.16)
project(hellowgf CXX)

# inside libwgf-daslang, the add-on is this folder's parent; a copy elsewhere names it
if(EXISTS "${CMAKE_CURRENT_LIST_DIR}/../host/wgf_daslang.cmake")
    get_filename_component(wgf_daslang_default "${CMAKE_CURRENT_LIST_DIR}/.." ABSOLUTE)
else()
    set(wgf_daslang_default "$ENV{WGF_DASLANG_DIR}")
endif()
set(WGF_DASLANG_DIR "${wgf_daslang_default}" CACHE PATH "a libwgf-daslang checkout")
set(DASLANG_DIR "$ENV{DASLANG_DIR}" CACHE PATH "a built daslang tree")
set(WGF_OUT "$ENV{WGF_OUT}" CACHE PATH "a staged libwgf variant")
if(NOT EXISTS "${WGF_DASLANG_DIR}/host/wgf_daslang.cmake")
    message(FATAL_ERROR "hellowgf: set WGF_DASLANG_DIR to a libwgf-daslang checkout")
endif()
include("${WGF_DASLANG_DIR}/host/wgf_daslang.cmake")
wgf_daslang_app(hellowgf SCRIPTS scripts)
