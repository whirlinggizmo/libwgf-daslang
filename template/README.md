# hellowgf

A daslang app on libwgf, the template for one: `python3 <libwgf-daslang>/tools/new.py <dir>`
copies it to `<dir>`, named for it (`--name` names it otherwise). It's
the same program as `examples/hello`: libwgf's `app-hello` in daslang, with hot reload.

The app is only its scripts and a `CMakeLists.txt`. libwgf-daslang builds and runs it:
`wgf_daslang_app` in `<libwgf-daslang>/host/wgf_daslang.cmake`. Its `README.md` says what that
builds and what the scripts get, and its `binding/README.md` how types cross.

## Build and run

```
cmake -B build -DDASLANG_DIR=<daslang> -DWGF_OUT=<libwgf>/out/linux-x64/release
cmake --build build
build/hellowgf                  # dev: edit scripts/ while it runs, and it reloads
build/hellowgf_release          # release: the scripts as a standalone context
```

For the web:

```
emcmake cmake -B build-web -DDASLANG_DIR=<daslang> -DWGF_OUT=<libwgf>/out/wasm32/release
cmake --build build-web
python3 <libwgf-daslang>/tools/serve_daslang.py                              # dev page, with hot reload
python3 <libwgf-daslang>/tools/serve_daslang.py --site-root build-web/web-release   # release
```

`serve_daslang.py --help` lists its options. Each falls back to an environment variable, then
to `.env` (copy `.env.example`), then to its default.

## What it needs

Each falls back to the environment variable of its name.

- **`DASLANG_DIR`:** a built daslang tree, from the `patched` branch of robknopf/daScript.
  Natively its `lib/`; for the web, its `web/` build (`web/output/lib`).
- **`WGF_OUT`:** a staged libwgf variant (libwgf's `out/<platform>/<variant>`), whose
  `share/wgf/libwgf-api.json` is the one libwgf-daslang's binding was made from; the build stops, saying
  what to run, when it isn't. Run libwgf's `tools/stage_variant.py` after pulling it.
- **`WGF_DASLANG_DIR`:** a libwgf-daslang checkout. Inside libwgf-daslang it's this folder's
  parent; `tools/new.py`'s copy names the checkout it came from, and a copy made by hand names it.

## The scripts

`scripts/main.das` is the program. It exports what the host calls: `configure`, `init`,
`frame` and `before_reload` here (`tick` and `shutdown` too, when an app has them). Other
`.das` files in `scripts/` are modules it can require, as it requires `other.das`, and each
gets AOT C++ too.

- `require wgf`: libwgf, every call by its C name.
- `require wgf_runtime`: what the host adds. `is_reload()`, plus `runtime_store_*` and
  `runtime_load_*` for values kept across a reload.
