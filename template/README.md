# hellowgf

A daslang app on libwgf, the template for one: `python3 <libwgf-daslang>/tools/new.py <dir>`
copies it to `<dir>`, named for it (`--name` names it otherwise). It's
the same application as `examples/hello`: libwgf's `app-hello` in daslang, with hot reload.

The app is only its scripts and a `CMakeLists.txt`. libwgf-daslang builds and runs it:
`wgf_daslang_app` in `<libwgf-daslang>/host/wgf_daslang.cmake`. Its `README.md` says what that
builds and what the scripts can use, and its `binding/README.md` how types cross.

`AGENTS.md` (which `CLAUDE.md` imports) is for a coding agent: it names the binding's index,
`<libwgf-daslang>/llms.txt`, to read before writing what a game usually requires.

## Build and run

```
export WGF_HOME=<libwgf>/dist    # or an unpacked libwgf
cmake -B build -DDASLANG_DIR=<daslang>
cmake --build build
build/hellowgf                  # dev: edit scripts/ while it runs, and it reloads
build/hellowgf_release          # release: the scripts as a standalone context
```

For the web:

```
emcmake cmake -B build-web -DDASLANG_DIR=<daslang>
cmake --build build-web
python3 <libwgf-daslang>/tools/serve_daslang.py                              # dev page, with hot reload
python3 <libwgf-daslang>/tools/serve_daslang.py --site-root build-web/web-release   # release
```

Ship `libwgf-THIRD_PARTY_NOTICES.md` with the application: each build copies it beside the executables
(and into `web/` and `web-release/`). It credits what libwgf vendors.
If the application makes a WebTransport session, each native build also copies MsQuic (`libmsquic.so`)
beside the executables: ship it too, as a player's machine doesn't have it.

`serve_daslang.py --help` lists its options. Each falls back to an environment variable, then
to `.env` (copy `.env.example`), then to its default.

## What it requires

- **`WGF_HOME`**, an environment variable: a libwgf, unpacked or a libwgf checkout's `dist/`
  (after pulling libwgf, run its `tools/stage_variant.py`). The build links its
  `lib/<platform>/<variant>/` for the compiler and `CMAKE_BUILD_TYPE` (Release by default), and
  its `libwgf-api.json` must be the one libwgf-daslang's binding was made from; the build stops,
  saying what to run, when either isn't so. A build folder keeps the `WGF_HOME` it was first
  configured with.

The next two fall back to the environment variables of their names.

- **`DASLANG_DIR`:** a built daslang tree, from the `patched` branch of robknopf/daScript.
  Natively its `lib/`; for the web, its `web/` build (`web/output/lib`).
- **`WGF_DASLANG_DIR`:** a libwgf-daslang checkout. Inside libwgf-daslang it's this folder's
  parent; `tools/new.py`'s copy names the checkout it came from, and a copy made by hand names it.

## The scripts

`scripts/main.das` is the main script. It exports what the host calls: `configure`, `init`,
`frame` and `before_reload` here (`tick` and `shutdown` too, when an app has them). Other
`.das` files in `scripts/` are modules it can require, as it requires `other.das`, and each
is compiled to AOT C++ too.

- `require wgf`: libwgf, every call by its C name.
- `require wgf_runtime`: what the host adds. `is_reload()`, plus `runtime_store_*` and
  `runtime_load_*` for values kept across a reload.
