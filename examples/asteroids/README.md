# Asteroids

libwgf's Asteroids (its `games/asteroids`) in daslang, on the C API, with hot reload:
save a script while it plays and the running game switches to it, its world and its state
kept. libwgf-zenc's `examples/asteroids` is the same port in Zen C.

Turn with Left and Right (or A and D), thrust with Up (W), fire with Space; a gamepad works too.
A ship every 10,000 points.

```sh
export WGF_HOME=<libwgf>/dist    # or an unpacked libwgf
cmake -B build -DDASLANG_DIR=<daslang>
cmake --build build
build/asteroids                 # dev: edit scripts/ while it plays, and it reloads
build/asteroids_release         # release: the scripts as a standalone context
LIBWGF_AUTOPILOT=autopilot/playthrough.autopilot build/asteroids   # the playthrough
```

The web build is `../../README.md`'s; its pages are `build-web/web/` and
`build-web/web-release/`, each with the assets beside it.

- `scripts/main.das`: the game. The ecs moves, wraps, ages, and overlaps everything (the
  scene file's prefabs); the script sets intent and keeps the score. Where libwgf's game has
  behavior classes its runtime drives, `take_events()` collects the world's events each tick and
  calls the ship's and the rocks' functions.
- `scripts/sounds.das`: the sounds, a few voices of each.
- A reload keeps the world, since libwgf holds it, and the game's state:
  `before_reload()` stores it with `runtime_store_*` and `init()` loads it back when
  `is_reload()`.
- `assets/`, `autopilot/`: libwgf's Asteroids' (`games/asteroids`, libwgf 10ba478).
  `CMakeLists.txt` copies `assets/` beside each executable (`ASSETS`).
- `configure()` calls `wgf_app_enable_autopilot()`, so the playthrough can fly each build;
  `tools/check.py` flies it on the dev host and the release, headless.
