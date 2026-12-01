# Conventions

How libwgf-daslang is written and built. `CLAUDE.md` imports this file, so every Claude
session in this repository reads it.

## Writing

The rules apply to all prose: READMEs, docs, comments, tool and build messages, and the text
`tools/dasbinding.py` generates. They're libwgf's (its `docs/CONVENTIONS.md`, "Writing").

1. **"Application", never "program"**, for what a developer builds on libwgf and runs: a game,
   an example, a benchmark, in any language. "Program" means only a GPU program, a shader
   program, which is a real program and keeps the word. A test is a "test", a tool a "tool",
   and a built binary file an "executable" (an application's dev host and its release are
   each one). daslang's own identifiers (`ProgramPtr`, `compileDaScript`'s `program`) keep
   daslang's names.
2. **Not-negation, never no-negation:** negate the verb, not a noun. "Doesn't emit anything",
   not "emits nothing"; "doesn't have a window", not "has no window"; "without a compiler",
   not "with no compiler".
3. **Latinate, not Germanic:** the precise verb for what a call or tool does, not a general
   Germanic verb used as if the API were a person. This holds in prose about the code too:
   "the branch this binding requires", not "needs". "Accepts a path", not "takes a path";
   "returns 0", not "gives 0 back"; "requires a window", not "needs a window"; also refuses,
   expects, provides. A Germanic verb stays where it's literal: "takes a second", "draws",
   "loads".

## Tooling

- Tooling is Python (standard library); builds are CMake. Don't add shell scripts or Makefiles.
- Every tool works on Windows, macOS, and Linux. Don't hard-code path separators; read and
  write files as UTF-8 with LF; don't assume anything beyond Python and the build's compilers.
- Python, not daslang: libwgf's rule is a binding's tools in its own language, relaxed here.
  CI runs only `dasbinding.py --check` and doesn't have daslang; tools in daslang would make
  CI build or download one only for tooling. Revisit when CI requires daslang anyway (when it
  starts building applications), and port the tools then.
