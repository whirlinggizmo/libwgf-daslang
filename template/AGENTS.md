# Agent instructions

hellowgf is an application on [libwgf](https://github.com/whirlinggizmo/libwgf), in daslang, built
and run by libwgf-daslang's host. The README states how it is built, run, and released.

## Before writing something a game usually requires

Read the binding's index, `<libwgf-daslang>/llms.txt`: what libwgf has, a line a header, by what
a game does with it, how values cross between daslang and libwgf, and what the host calls in a
script. A health bar over a character, a menu drawn from the game's art,
a pause menu, a level in a file, a camera that follows, a timer's ease: each is a call. Write it
yourself only when the index doesn't have it.

- `<libwgf-daslang>/llms-calls.txt` is every call's name, by header: search it for the header
  (`## wgf_actor.h`) to find what to call.
- `<libwgf-daslang>/llms-full.txt` is every call as a daslang signature with its comment. It is
  large: search it for the header (`## wgf_actor.h`), don't read it whole.
- `<libwgf-daslang>/llms-medium.txt` is the guides: the scripts, the build, hot reload, a release.
- daslang itself: <https://github.com/GaijinEntertainment/daScript/tree/master/skills/daslang>,
  `SKILL.md` first.

`<libwgf-daslang>` is the checkout this application builds with, its `CMakeLists.txt`'s
`WGF_DASLANG_DIR`: its index matches the binding the scripts are compiled against.

## How this application is checked

- An autopilot file flies it and reports PASS or FAIL: call `wgf_app_enable_autopilot()` in
  `configure()` (it links the autopilot's runner, so the template leaves it out). Fly it on a
  headless build, which doesn't draw and so runs as fast as the CPU allows:
  `cmake -B build-headless -DWGF_HEADLESS=ON && cmake --build build-headless` once (a script
  change doesn't require a build), then `LIBWGF_AUTOPILOT=<file> build-headless/hellowgf`. Publish
  what matters as probes (`wgf_probe_set_value`) and expect on them in the file;
  `<libwgf-daslang>/examples/asteroids/autopilot/` has one.
- A change isn't done until it builds and its autopilot passes on the headless build.
