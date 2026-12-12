# Wardens in daslang, by fresh agents (2026-12-11)

What an agent pays to build helix's Wardens in daslang on this binding, beside what libwgf's entrants paid in Haxe, C and Zen C
on the same libwgf (libwgf's `games/wardens/trial/results.md` and `results-2026-11-28.md`). Three fresh Sonnet agents built the
game natively from helix's spec alone (its `docs/trials/templates/wardens/spec.md`), 3 hours each at most, under the conditions
libwgf's entrants had: `tools/run_entrant.py` (a bubblewrap sandbox, a private display drawn on the CPU, no sound, an empty home)
and the brief [brief.md](brief.md), the C brief's with the language's and the build's lines changed. Each entrant is an
application `tools/new.py` makes, with the template's `AGENTS.md`, and `docs/`: what a user of the binding reads (`llms.txt` and its
companions, the guides, the examples' scripts) and daslang's skill for agents, in place of the web.

Against: libwgf 44198258 (API 9a26b148f0c8ff9c), daslang patched 5001cc2aa6, the binding at 24ee145 and later (its module
unchanged across the three). Graded as libwgf grades: helix's screenshots (`tools/grade_entrant.py shots`, helix's
`take_screenshots.py` steps for `build/wardens`), then a fresh agent with helix's `review-brief.md`, its source line naming the
`.das` files, reading no notes.

## Runs

| run | cost | time | turns | lines | builds | failed | runs | input | cache write | cache read | output | items met |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| daslang.001 | $3.81 | 21.0 min | 101 | 2,146 | 4 | 3 | 29 | 172 | 283k | 17.7M | 91k | 35 |
| daslang.002 | $5.20 | 26.7 min | 84 | 1,991 | 5 | 4 | 20 | 154 | 423k | 24.7M | 105k | 37 |
| daslang.003 | $4.29 | 25.4 min | 82 | 2,123 | 8 | 2 | 29 | 144 | 281k | 22.3M | 94k | 36 |

From `tools/trial_stats.py`. Lines are the game's `.das` under `scripts/` and its `.glsl`. Builds are its `cmake --build`
commands; failed counts the commands that failed to compile: a build with an error, or any command whose output has a daslang
compile error, as the dev host compiles `scripts/` as it starts (a compile error comes from a run, not a build). Runs are its runs
of the game, windowed or headless. Tokens from `result.json`; each run's matches its transcript's totals (`transcript.json`).
Grades: [daslang.001](grades-daslang.001.md), [.002](grades-daslang.002.md), [.003](grades-daslang.003.md). Grading cost $0.49,
$0.51 and $0.58.

**The conditions differ between the runs**, as the trial's rules changed during it:

- **Trials ran side by side** (Rob's, 2026-12-11): each run held one of three trial slots beside other bindings' trials and
  builds, so its wall-clock time isn't comparable with a run made alone, nor with libwgf's earlier runs.
- **daslang.001** ran with every tool available, and with the template's `AGENTS.md` as it was: "A change isn't done until it
  builds, both executables run, and its autopilot passes", the autopilot on the windowed build. It used Monitor (14 times)
  and TaskStop, but its `result.json` matches its transcript.
- **daslang.002 and .003** ran with six tools alone (Bash, Read, Write, Edit, Glob, Grep: Rob's, after libwgf-beef found an entrant
  whose result held only a turn after its answer), and with the `AGENTS.md` of 34e358d: the autopilot flown on a headless build.
- **A first daslang.002** was stopped at 55 minutes (Rob's) and isn't counted: 45 of them were its own commands, its autopilot
  replayed on both executables drawn on the CPU renderer (4 to 8 minutes each), as `AGENTS.md` asked. Headless, daslang.001's
  1,845-frame playthrough takes 0.4 s. Its 10 minutes of the model's own time were daslang.001's too.

Beside libwgf's (its runs' means, Sonnet, the same spec and grading):

| | cost | turns | cache read | output | items met |
|---|---:|---:|---:|---:|---:|
| Haxe (libwgf.004 to .006) | $2.87 | 78 | 11.3M | 85k | 36.0 |
| C (c.001 to .003) | $3.01 | 73 | 11.6M | 88k | 35.0 |
| Zen C (zenc.001 to .003) | $3.91 | 96 | 16.5M | 110k | 35.0 |
| daslang | $4.43 | 89 | 21.6M | 97k | 36.0 |

## What it found

**daslang grades as well as any, and costs the most, in reading.** 36.0 items met, the most of the four, and daslang.002 is the
first of libwgf's runs, in any language, to meet all 37 (helix's raylib C baseline met 37 in some of its own). $4.43 a run against C's $3.01 and Zen C's $3.91: as with libwgf's, the cost is reading (21.6M cache
read, about twice C's), not writing (97k output, between C's and Zen C's). An entrant reads daslang's skill (a language it barely
knows, as Zen C is) and the binding's index, and searches its 12,000-line full file: 15, 46 and 34 times, the dearest run (.002) the most,
against two reads of `llms.txt` each.

**Few failed compiles, all daslang's.** Two to four a run: `split` lives in `daslib/strings_boost` (all three), `reinterpret`'s
syntax (two), a double where a float is expected (two: `wgf_probe_set_value` and `wgf_time_get_seconds` are doubles, and daslang
doesn't convert), and a name clash with `math::PI` (one). One was libwgf's API: `WGF_TEXTURE_READ_STATUS_READY` for `_DONE`.

**What was graded wrong:**

| run | items wrong |
|---|---|
| daslang.001 | 11: a tap on the touch buttons is ignored while a finger is on the stick; 14: the enemies' hit and death blend over 0.1 s, not 0.2 (libwgf.005's too) |
| daslang.002 | none |
| daslang.003 | 22: a hit enemy is slowed to 0.3 of its speed |

**What the entrants met in the binding** (their notes, read after grading):

- **A table that isn't there.** Two of three read in `llms-full.txt` that a material's parameters are "from the table above",
  and found no table: they probed for `base_color`, `metallic` and `roughness`.
- **Text to a file.** `wgf_fs_write` accepts bytes, so all three turned their save's text into bytes to write it: two by
  `reinterpret`ing a string to `uint8 const?` in `unsafe`, one by copying it into an array and passing its first element's
  address. The binding could accept a `string`.
- **A touch stick by hand.** Two of three wrote one over `wgf_touch_*`, as `wgf_action_bind_touch_stick` accepts one rectangle and
  can't leave out the buttons inside it (libwgf's).
- **A custom shader per enemy.** All three wrote a lit shader of their own for the hit flash, copying each merged mesh's
  material values into it, with the flash in `wgf_model_set_instance_value`.
- **200 enemies at about 10 fps** on the software renderer, as every engine's entrants found; the game's own update stays a
  few ms a frame.
