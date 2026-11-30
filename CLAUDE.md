# libwgf-daslang

The binding between daslang and libwgf: neither knows the other, and everything that needs
both lives here. `README.md` is the user-facing guide (requirements, app usage, layout).

## Ownership

- **libwgf** (`../libwgf`) belongs to its own session. Never edit its checkout, build it,
  restage it or manage its branches; ask that session by message. Read its staged output
  (`out/<platform>/<variant>`) only.
- **daslang** comes from robknopf/daScript (`~/projects/github/robknopf/daScript`).
  `master` mirrors upstream GaijinEntertainment/daScript exactly; `patched` is master plus
  our commits and is the branch this binding needs. To sync it: fast-forward master to
  upstream and push, rebase patched onto it and force-push (`--force-with-lease`), then
  rebuild native (`cmake --build build`) and web (`cmake --build web/cmake_temp`), and run
  the checks below against it.
- Call this a **binding**, never an add-on.

## The API pin

`binding/libwgf-api.json` is a full copy of the libwgf API file the module was made from;
`api_digest` (not `headers_digest`) is the fingerprint the build compares with
`<WGF_OUT>/share/wgf/libwgf-api.json`. When libwgf announces an API change:

```sh
python3 tools/dasbinding.py --from ../libwgf/out/linux-x64/release-headless
python3 tools/check.py --daslang ~/projects/github/robknopf/daScript --wgf ../libwgf/out/linux-x64/release-headless
```

then commit `binding/` (the pin and the generated files together), push, and tell the libwgf
session the commit. `binding/` is generated: change `tools/dasbinding.py`, never its output.
The generator binds only functions marked exported and not static.

## Conventions

- Tooling is Python (stdlib), builds are CMake. No shell scripts, no Makefiles.
- Every tool works on Windows, macOS, and Linux: no hard-coded path separators, files read
  and written as UTF-8 with LF, nothing assumed beyond Python and the build's compilers.
- Python, not daslang: libwgf's rule is a binding's tools in its own language, relaxed here.
  CI runs only `dasbinding.py --check` and has no daslang; tools in daslang would make CI
  build or download one just for tooling. Revisit when CI needs daslang anyway (when it
  starts building apps), and port the tools then.
- Commits carry no attribution lines. Pushing to `main` here is allowed without asking.
- `tools/check.py` builds into `build/check`; delete `build/` and `__pycache__/` when done.
