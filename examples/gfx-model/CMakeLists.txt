# libwgf's gfx-model example for daslang, with hot reload. Built against a daslang tree (DASLANG_DIR)
# and the libwgf WGF_HOME names; ../../README.md says how, and how to serve the web build with
# tools/serve_daslang.py.
cmake_minimum_required(VERSION 3.16)
project(daslang_gfx_model CXX)
include(../../host/wgf_daslang.cmake)
wgf_daslang_app(gfx_model SCRIPTS scripts ASSETS assets)
