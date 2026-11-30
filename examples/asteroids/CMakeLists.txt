# Asteroids for daslang: libwgf's games/asteroids on the C API, with hot reload. Built against a
# daslang tree (DASLANG_DIR) and a staged libwgf (WGF_OUT); ../../README.md says how, and how
# to serve the web build with tools/serve_daslang.py. README.md says more.
cmake_minimum_required(VERSION 3.16)
project(daslang_asteroids CXX)
include(../../host/wgf_daslang.cmake)
wgf_daslang_app(asteroids SCRIPTS scripts ASSETS assets)
