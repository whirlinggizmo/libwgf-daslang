# The binding's test host (tools/check.py): main.cpp and the generated module, built against a
# daslang tree (DASLANG_DIR) and a staged libwgf (WGF_OUT), and run as
#   wgf_binding_test <daslang tree> test.das
cmake_minimum_required(VERSION 3.16)
project(wgf_binding_test CXX)
include(../host/wgf_daslang.cmake)
wgf_daslang_check_libwgf(wgf_binding_test)
add_executable(wgf_binding_test main.cpp)
wgf_daslang_with_compiler(wgf_binding_test)
