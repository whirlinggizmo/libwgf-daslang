# libwgf-daslang

[daslang](https://daslang.io/) on [libwgf](https://github.com/whirlinggizmo/libwgf): libwgf's C
API as a daslang module (`require wgf`), and a host that runs a daslang app on it, with hot
reload while developing and a standalone release without a compiler in it. It is the binding
between the two: neither daslang nor libwgf knows the other, and everything that requires both
is here.

For an agent writing an application: `llms.txt`, the index of what libwgf has, by what a game
does with it, in daslang's names and types, which links every call's name (`llms-calls.txt`), the
guides (`llms-medium.txt`), and every call with its comment (`llms-full.txt`). `tools/dasbinding.py`
writes all four.

## What it requires

- **A built daslang tree** (`DASLANG_DIR`), from the `patched` branch of
  [robknopf/daScript](https://github.com/robknopf/daScript): upstream daslang plus what this
  binding relies on (a standalone context registers modules only when it requires them, and the
  web's size-built runtime). Build it natively, and for the web build its `web/` tree too,
  which makes `web/output/lib/liblibDaScript_runtime_small_lto.a` among the rest.
- **A libwgf** (`WGF_HOME`, an environment variable): an unpacked release, or a libwgf
  checkout's `dist/`, staged by its `tools/stage_variant.py`. The build links the variant in its
  `lib/<platform>/<variant>/` that the compiler, `CMAKE_BUILD_TYPE` (Release by default) and
  `WGF_HEADLESS` pick, and stops, saying what to run, when that one isn't staged. Its
  `libwgf-api.json` must be the one `binding/` was made from; the build stops when it isn't.
  `WGF_HOME` is read at a build folder's first configure and kept in its cache.

`binding/libwgf-api.json` names the libwgf this targets: its `version`, and `api_digest`, the
fingerprint of everything bindable in it, which the build compares with `WGF_HOME`'s.

## An app

An app is its scripts, `main.das` among them, and a `CMakeLists.txt` that includes the host:

```cmake
cmake_minimum_required(VERSION 3.16)
project(my_app CXX)
include(<libwgf-daslang>/host/wgf_daslang.cmake)
wgf_daslang_app(my_app SCRIPTS scripts)       # ASSETS assets: copied beside each executable
```

`examples/hello/` is one, `examples/asteroids/` a game; `examples/ui-pinned/`, `gfx-model/`,
`ecs-scene-from-file/` and `ecs-scenes/` are libwgf's examples ported, one for each worked line of
`llms.txt` that libwgf shows with an example; and `template/` is the same app set up to be copied out and renamed:
`python3 tools/new.py <dir> [--name NAME]` does that, naming it for `<dir>` by default.

Each link also places beside the executable what an application ships with it, by libwgf's
`cmake/wgf_ship.cmake`: libwgf's notices, as `libwgf-THIRD_PARTY_NOTICES.md` (they credit what libwgf
vendors), and natively MsQuic (`libmsquic.so`, `msquic.dll` on Windows) for an executable that makes a
WebTransport session, as a player's machine doesn't have it. Ship both with the application.

- **Natively** (`cmake -B build -DDASLANG_DIR=<daslang>`, with `WGF_HOME` set):
  `my_app`, the dev host, compiles the scripts at start and reloads them as they change, with each
  one's AOT C++ compiled in; `my_app_release` is the scripts as a standalone context, without a
  compiler or `.das` files, stripped.
- **For the web** (`emcmake cmake -B build-web -DDASLANG_DIR=<daslang>`, with `WGF_HOME` set):
  `build-web/web/` is the dev page, which fetches its scripts from `tools/serve_daslang.py` (run
  from the app's folder) and reloads them as they change; `build-web/web-release/` is the
  standalone context, linked with daslang's size-built runtime and link-time optimized with libwgf.

`main.das` exports what the host calls (`[export] def`): `configure()` before the window opens,
`init()` once it has (again after each reload), `tick()` at the fixed rate, `frame()` every
frame (the one it must have), `shutdown()` at the end, and `before_reload()` on the old script
before a reload replaces it.

Other `.das` files in the scripts folder are modules `main.das` can require. Each starts with
`module <name>`: without it daslang doesn't write AOT C++ for its functions, and they run interpreted.

`require wgf_runtime` provides what the host adds: `is_reload()`, and
`runtime_store_int/float/string(key, value)` and `runtime_load_*(key, default)`, values the
host keeps across a reload. libwgf owns the loop, so the host calls `wgf_app_run` with C
callbacks that call the script.

## Moving to a new libwgf

```sh
python3 tools/dasbinding.py --from <libwgf>/dist
```

copies that libwgf's `libwgf-api.json` into `binding/libwgf-api.json` and regenerates the module from it. Commit both:
the diff of `binding/libwgf-api.json` is libwgf's API change. `binding/README.md` says how each type
crosses and which calls aren't bound.

## Checks

```sh
python3 tools/dasbinding.py --check
python3 tools/check.py --daslang <daslang> --wgf <libwgf>/dist      # --debug: Debug, debug-headless
```

The first says `binding/` is what `binding/libwgf-api.json` makes; CI runs it. The second requires a
daslang tree and a libwgf with `release-headless` staged (`debug-headless` with `--debug`): it
checks the libwgf's `libwgf-api.json` is the binding's, builds the
test host (`test/`) and runs its script, and builds `examples/hello` and a copy of `template/` made
by `tools/new.py`, and runs each one's dev host and release for 30 headless frames, every function
of the dev host AOT; and builds `examples/asteroids` and flies its playthrough on both, and checks the four ports as
`examples/hello` is. Last, it builds `test/net` and starts libwgf's test server (`bin/linux-x64/wgf-echo`) on a
free port: the app's dev host and release each send it a WebSocket's text and a WebTransport session's message and
datagram, expect each echoed, and end both with "close". Each build must put libwgf's notices beside its
executables. Every build is CMake's.

## Layout

| path | what |
|---|---|
| `llms.txt`, `llms-calls.txt`, `llms-medium.txt`, `llms-full.txt` | generated: the index for agents, every call's name by header, the guides, and everything with every call's daslang signature (`tools/llms.py`, which `dasbinding.py` runs) |
| `binding/` | generated: `module_wgf.cpp` (the module), `wgf_aot.h` (what AOT C++ includes), its README; and `libwgf-api.json`, the libwgf it is made from (a `<WGF_HOME>/libwgf-api.json`) |
| `host/` | the host: `main.cpp` (dev), `release_main.cpp` (standalone), `module_runtime.cpp` (`wgf_runtime`), `web_hot.js`, and `wgf_daslang.cmake` |
| `tools/` | `dasbinding.py` (the generator) and `llms.py` (its index for agents), `new.py` (a new app from `template/`), `serve_daslang.py` (the web dev server), `check.py`, `run_entrant.py` (an entrant of the Wardens trial), `grade_entrant.py` (its screenshots and its grader), `trial_stats.py` (its row of numbers) |
| `trial/wardens/` | this binding's Wardens trial, its brief, results and grades: a fresh agent building helix's Wardens in daslang, run by `tools/run_entrant.py` |
| `test/` | the binding's test host and script; `net/`, the network check's app, a client of libwgf's test server |
| `examples/` | `hello`, `asteroids` (libwgf's game), and libwgf's `ui-pinned`, `gfx-model`, `ecs-scene-from-file` and `ecs-scenes`, ported; each `assets/CREDITS.md` states where its files are from |
| `template/` | `hellowgf`, an app to copy and rename, with an `AGENTS.md` naming the index |
| `docs/` | `CONVENTIONS.md`: how this repository is written (prose rules) and its tooling; `AGENTS.md` and `CLAUDE.md` point coding agents to it |

## License

zlib, as libwgf is: `LICENSE`. An application built with libwgf ships libwgf's notices for what it
vendors, which each build copies beside it (`libwgf-THIRD_PARTY_NOTICES.md`).
