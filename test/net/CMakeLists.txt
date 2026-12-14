# The binding's network check (tools/check.py, its net step): a daslang app whose script is a
# client of libwgf's test server, wgf-echo, over WebSocket and WebTransport. Built against a
# daslang tree (DASLANG_DIR) and the libwgf WGF_HOME names, as an example is.
cmake_minimum_required(VERSION 3.16)
project(daslang_net_check CXX)
include(../../host/wgf_daslang.cmake)
wgf_daslang_app(net_check SCRIPTS scripts)
