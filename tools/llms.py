"""The binding's index for agents, as llms.txt (llmstxt.org), with the guides and the full file
beside it, from libwgf-api.json's shared index (each header's group and purpose, the groups in
order, the worked lines) and this repository's own docs. tools/dasbinding.py writes them at the
repository's root, and its --check reports them stale. Standard library only.

    llms.txt         the index: what a daslang script is and how values cross, "How do I...",
                     then a line a header by what a game does with it and its constants
    llms-calls.txt   every call's name, by header: what a script writes, searched, not loaded
    llms-medium.txt  the guides: this repository's docs an application's developer reads, whole
    llms-full.txt    the index, the guides, and every call as a daslang signature with its comment

A daslang script calls libwgf by its C names, so the worked lines are used as they are and the
calls file is the names a script writes. The index is loaded whole by every session, so it is kept
to a line a header; the names, 60% of it when they were in it, are searched. libwgf states the
shared parts (docs/BINDINGS.md); the parts here are what a daslang script does differently.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIBWGF = 'https://github.com/whirlinggizmo/libwgf/blob/main/'  # what libwgf's header comments cite
DASLANG_SKILL = 'https://github.com/GaijinEntertainment/daScript/tree/master/skills/daslang'
FILES = ('llms.txt', 'llms-calls.txt', 'llms-medium.txt', 'llms-full.txt')

# the guides, whole: (the file, a section's heading or None for the whole file, its title there)
GUIDES = [
    ('README.md', 'An app', 'An application: its scripts, its CMakeLists.txt, and what the host calls'),
    ('README.md', 'What it requires', 'What a build requires'),
    ('template/README.md', None, 'A new application, as tools/new.py creates it'),
    ('examples/asteroids/README.md', None, 'Asteroids: a whole game, with hot reload and an autopilot'),
]

# libwgf's language-neutral guides, staged in WGF_HOME's docs/ and copied beside the pinned API file by
# `dasbinding.py --from`: (the file, its title here, what it is for)
LIBWGF_DOCS = ROOT / 'binding' / 'docs'
LIBWGF_GUIDES = [
    ('scene-files.md', 'Scene files', 'the scene file format: actors, components, prefabs, a whole scene'),
    ('autopilot-files.md', 'Autopilot files', 'an autopilot file: inputs and expectations on probes, flown headless'),
    ('blender-addon.md', 'The Blender add-on', 'a `.blend` exported with its clips\' events, and as a scene file'),
]

# what a shared worked line requires added for daslang, by its task (a task that is gone fails the generator)
NOTES = {
    'Check the game without watching it':
        'In daslang, `configure()` calls `wgf_app_enable_autopilot()`, and `LIBWGF_AUTOPILOT=<file> build/<app>` '
        'flies the file on the dev host or the release',
}

# this repository's examples, the route to how calls fit together in daslang: (the script, what it shows)
EXAMPLES = [
    ('examples/hello/scripts/main.das', 'a window, text, and hot reload: the smallest application'),
    ('examples/asteroids/scripts/main.das', 'libwgf\'s Asteroids, on a scene file\'s prefabs, its events polled, its '
     'state retained across a reload, flown by an autopilot'),
    ('examples/ui-pinned/scripts/main.das', 'a name tag and a health bar over each walker in 3D, skinned from '
     'the game\'s art, placed where its head shows; a damage number drawn at a projected point'),
    ('examples/gfx-model/scripts/main.das', 'a glTF model on a lit layer, its parts found by name (the wheels '
     'turn, the headlights switch), and a camera that circles or flies'),
    ('examples/ecs-scene-from-file/scripts/main.das', 'a title and a pause menu, each a whole scene from a file, '
     'pushed and popped on the stage'),
    ('examples/ecs-scenes/scripts/main.das', 'scenes built in code: a title, play, a pause menu over it, and game '
     'over, changed through each transition'),
    ('template/scripts/main.das', 'what `tools/new.py` copies'),
]

# libwgf's guides cited in its header comments, each a section of its BUILDING.md that the guides file contains:
# `BUILDING.md, "Scene files"`, and `"Scene files" of BUILDING.md` with a comment's line break between
GUIDE_TITLES = '|'.join(re.escape(title) for _, title, _ in LIBWGF_GUIDES)
CITED = [(re.compile(re.escape(f'{LIBWGF}docs/BUILDING.md') + f', "({GUIDE_TITLES})"'), r'llms-medium.txt, "\1"'),
         (re.compile(f'"({GUIDE_TITLES})" of\\s*(?://\\s*)?' + re.escape(f'{LIBWGF}docs/BUILDING.md')),
          r'"\1" of llms-medium.txt')]

INTRO = '''\
> libwgf is a C framework for games, natively and on the web. This is its daslang binding: a script \
writes `require wgf` and calls libwgf by its C names (`wgf_actor_set_position(actor, x, y, z)`); each enum \
value, stock color, and numeric `#define` is a constant under its C name (`WGF_KEY_SPACE`, `WGF_COLOR_RED`). \
libwgf {version}, API {digest}.

This is the index: what libwgf has, by what a game does with it. Look here before writing something a game \
usually requires; it is likely a call. Each header's line states what it is for and names its constants. \
Its calls' names are in llms-calls.txt, and each call's daslang signature and comment in llms-full.txt, each \
under the header's name: search them for `## wgf_actor.h`; don't read either whole.

- [The guides](llms-medium.txt): an application's scripts and build, what the host calls, hot reload, a \
release, the web, and Asteroids, a whole game; then libwgf's own on scene files, autopilot files, and its \
Blender add-on.
- [The calls](llms-calls.txt): every call's name, by header, less the header's prefix (`wgf_actor_` and \
`set_position` is `wgf_actor_set_position`).
- [Everything](llms-full.txt): this index, the guides, and every call as a daslang signature with its comment.
- [daslang, the language]({skill}): its agents' guide, `SKILL.md` first, then `references/`. Every script \
here is `options gen2`.
- [Asteroids](examples/asteroids/scripts/main.das): a whole game on this binding.
'''

SCRIPT = '''\
## A script on libwgf

- `main.das` exports what the host calls, each `[export] def`: `configure()` before the window opens (its \
title, size, and `wgf_app_enable_autopilot()`), `init()` once it is open (again after each reload), `tick()` \
at the fixed rate, `frame()` every frame (the one a script must have: draw there), `shutdown()` at the end, \
and `before_reload()` on the old script before a reload replaces it. libwgf owns the loop: `wgf_app_run` \
isn't bound, since the host calls it.
- Other `.das` files beside it are modules it requires; each starts with `module <name>`, without which its \
functions run interpreted, not as AOT C++.
- `require wgf_runtime` provides what the host adds: `is_reload()`, and `runtime_store_int/float/string(key, \
value)` and `runtime_load_int/float/string(key, default)`, values retained across a reload. libwgf retains its own \
state (the actors, the resources), so a reload stores only the script's: its handles and its game state.
- Events are polled, not called back: `wgf_world_pop_events(unsafe(addr(events[0])), count)` fills an \
`int` array, four ints an event (what happened, the actor, two more), and returns how many it filled. \
A behavior's name on an actor (`wgf_actor_get_behavior_name`) is how a script finds its own code for it.
- Publish what a check reads with `wgf_probe_set_value` and `wgf_probe_set_text`; an autopilot file flies \
the game headless and expects on them (`LIBWGF_AUTOPILOT=<file> build/<app>`).
- `python3 <libwgf-daslang>/tools/new.py <dir>` creates an application; `cmake -B build \
-DDASLANG_DIR=<daslang>` with `WGF_HOME` set builds `<app>` (hot reload: edit a script while it runs) and \
`<app>_release` (a standalone context, without a compiler).

## How values cross

- A handle of any kind (`wgf_actor_t`, `wgf_texture_t`, ...) and a color (`wgf_color_t`) are `uint`; 0 \
is none. `wgf_handle_is_alive` is what code that expects a handle may be dead queries first.
- An enum is `int`: pass its constant (`WGF_KEY_SPACE`). Flags are `uint` constants, combined with `|` \
(`WGF_WINDOW_FLAG_MSAA | WGF_WINDOW_FLAG_VSYNC_OFF`), as the calls that accept them are; the index marks each set.
- A vector or a quaternion accepted or returned by value is `float2`, `float3`, or `float4` (x, y, z, w).
- Text is `string`. A string a call returns is libwgf's until the next call changes it: `clone_string` it to \
retain it.
- An array a call reads or fills, and an out-parameter, is a pointer (`float?`, `int?`, `uint?`, `uint8?`): \
pass `unsafe(addr(a[0]))` and the count, as the header states it (floats, ints, or bytes).
- libwgf's matrix and vector math is header-only C, so it isn't bound: a script uses daslang's own \
(`float4x4`, `math`).
'''


def first_line(text):
    return ' '.join(text.split())


def stem_of(path):
    return Path(path).stem[4:] or 'wgf'


def prefix_of(names):
    """The longest shared prefix of names, cut after its last underscore: WGF_KEY_A, WGF_KEY_B -> WGF_KEY_."""
    if not names:
        return ''
    first, last = min(names), max(names)
    at = 0
    while at < min(len(first), len(last)) and first[at] == last[at]:
        at += 1
    cut = first[:at]
    return cut[:cut.rfind('_') + 1] if '_' in cut else ''


class Api:
    """libwgf-api.json as the index reads it: its bound calls by header, in the header's order."""

    def __init__(self, path, bound, signature):
        data = json.loads(Path(path).read_text(encoding='utf-8'))
        self.version, self.digest = data['version'], data['api_digest']
        self.headers = data['headers']
        self.index = data['index']
        by_name = {f['name']: f for f in data['functions']}
        self.calls = {}  # header path -> [function record], bound ones, in the header's order
        for h in self.headers:
            self.calls[h['path']] = [by_name[n] for n in h['order'] if n in bound]
        self.enums = {}
        for e in data['enums']:
            self.enums.setdefault(e['header'], []).append(e)
        self.typedefs = {}  # header path -> its documented typedefs
        for t in data['typedefs']:
            if t.get('doc'):
                self.typedefs.setdefault(t['header'], []).append(t)
        # A header's opening comment directly above a declaration is that declaration's doc in libwgf-api.json, the
        # header's overview empty (libwgf's headers.py): header path -> the declaration's name, its doc the overview.
        self.openings = {}
        for h in self.headers:
            purpose = (h.get('purpose') or '').strip()[:40]
            if h.get('overview') or not purpose:
                continue
            for kind in ('typedefs', 'enums', 'structs', 'functions'):
                found = next((x for x in data.get(kind, []) if x.get('header') == h['path']
                              and (x.get('doc') or '').strip().startswith(purpose)), None)
                if found:
                    self.openings[h['path']] = found
                    break
        self.defines = {}  # header path -> the names of its constants
        for c in data['constants']:
            self.defines.setdefault(c['header'], []).append(c['name'])
        self.signature = signature


def calls_line(api, path):
    """A header's calls, by their names less its prefix: `wgf_actor_`: create, destroy; also `wgf_x`."""
    calls = [f['name'] for f in api.calls[path]]
    prefix = f'wgf_{stem_of(path)}_'
    own = [c[len(prefix):] for c in calls if c.startswith(prefix)]
    other = [c for c in calls if not c.startswith(prefix)]
    said = []
    if own:
        said.append(f'`{prefix}`: ' + ', '.join(own))
    if other:
        said.append(', '.join(f'`{c}`' for c in other))
    return '; also '.join(said)


def header_line(api, h):
    """A header's line in the index: its name, its purpose, and its constants (its calls are the calls file's)."""
    path, name = h['path'], Path(h['path']).name
    parts = [f'- `{name}`: {h["purpose"]}' if h['purpose'] else f'- `{name}`']
    constants = []
    for e in api.enums.get(path, []):
        values = [v['name'] for v in e['values']]
        prefix = prefix_of(values)
        named = f'`{prefix}*`' if prefix and len(values) > 1 else ', '.join(f'`{v}`' for v in values)
        constants.append(named + (' (flags: combine with `|`)' if e.get('flags') else ''))
    defines = api.defines.get(path, [])
    if defines:
        prefix = prefix_of(defines)
        constants.append(f'`{prefix}*`' if prefix and len(defines) > 2 else ', '.join(f'`{d}`' for d in defines))
    if constants:
        parts.append(' Constants: ' + ', '.join(constants) + '.')
    return ''.join(parts)


def index(api, mark):
    lines = [f'# libwgf for daslang', '', INTRO.format(version=api.version, digest=api.digest,
                                                       skill=DASLANG_SKILL).rstrip('\n'), '', SCRIPT.rstrip('\n'),
             '', '## How do I...', '']
    tasks = {entry['task'] for entry in api.index['how']}
    gone = sorted(set(NOTES) - tasks)
    if gone:
        raise SystemExit(f'llms.py: NOTES names a worked line libwgf-api.json doesn\'t have: {", ".join(gone)}')
    scripts = {path: (ROOT / path).read_text(encoding='utf-8') for path, _ in EXAMPLES}
    for entry in api.index['how']:
        note = f' {NOTES[entry["task"]]}.' if entry['task'] in NOTES else ''
        # our port of the libwgf example the line names (the same folder name), or else a script of ours that
        # makes the line's first call, the one the line is about
        ours = [path for path in scripts if Path(path).parts[-3] == entry['example']]
        ours = ours or [path for path, text in scripts.items() if entry['calls'] and f'{entry["calls"][0]}(' in text]
        # only a script of ours that makes one of its calls: entry['example'] names libwgf's C example, which is
        # for this binding's author (the one to port), never a user's link
        shown = (' Example: ' + ', '.join(f'[{Path(p).parts[-3]}]({p})' for p in ours) + '.') if ours else ''
        lines.append(f'- **{entry["task"]}**: {entry["how"]}.{note}{shown}')
    for title in api.index['groups']:
        lines += ['', f'## {title}', '']
        for h in sorted((h for h in api.headers if h['group'] == title), key=lambda h: Path(h['path']).name):
            lines.append(header_line(api, h))
    lines += ['', '## Examples', '']
    lines += [f'- [{Path(p).parts[-3]}]({p}): {what}.' for p, what in EXAMPLES]
    lines += ['', mark]
    return '\n'.join(lines) + '\n'


def section(text, heading):
    """A Markdown file's `## heading` section without its heading's line; None where it lacks one."""
    out, inside, fenced = [], False, False
    for line in text.splitlines():
        if line.startswith('```'):
            fenced = not fenced
        if not fenced and line.startswith('## '):
            if inside:
                break
            inside = line[3:].strip() == heading
            continue
        if inside:
            out.append(line)
    return '\n'.join(out).strip() if out else None


def deeper(text):
    """Markdown whose headings are each a level deeper, outside its code blocks."""
    out, fenced = [], False
    for line in text.splitlines():
        if line.startswith('```'):
            fenced = not fenced
        out.append('#' + line if not fenced and line.startswith('#') else line)
    return '\n'.join(out)


def guides(mark, root=ROOT):
    parts = ['# libwgf for daslang: the guides', '',
             '> How an application on libwgf is written in daslang, built, checked, and released, from this '
             'repository\'s own docs. What libwgf has, a line a header, is the index (llms.txt); every call with its '
             'comment is the full file (llms-full.txt).']
    for file, heading, title in GUIDES:
        path = root / file
        if not path.exists():
            raise SystemExit(f'llms.py: GUIDES names {file}, which is gone')
        text = path.read_text(encoding='utf-8')
        if heading is not None:
            text = section(text, heading)
            if text is None:
                raise SystemExit(f'llms.py: GUIDES names "{heading}" in {file}, which doesn\'t have that section')
        else:
            text = deeper('\n'.join(line for line in text.splitlines() if not line.startswith('# ')).strip())
        parts += ['', f'## {title}', '', f'From `{file}`.', '', text]
    for file, title, what in LIBWGF_GUIDES:
        path = LIBWGF_DOCS / file
        if not path.exists():
            raise SystemExit(f'llms.py: binding/docs/{file} is missing: `dasbinding.py --from <WGF_HOME>` copies it in')
        text = deeper('\n'.join(line for line in path.read_text(encoding='utf-8').splitlines()
                                if not line.startswith('# ')).strip())
        parts += ['', f'## {title}', '', f'From libwgf\'s `docs/{file}`: {what}.', '', text]
    parts += ['', mark]
    return '\n'.join(parts) + '\n'


def full(api, index_text, guides_text, mark):
    """The index, the guides, then each header: its overview, its calls as daslang signatures with their
    comments, its documented types, and its enums' values."""
    parts = [index_text.rstrip('\n').removesuffix(mark).rstrip('\n'), '',
             guides_text.rstrip('\n').removesuffix(mark).rstrip('\n'), '', '# Every call, by header', '']
    for title in api.index['groups']:
        for h in sorted((h for h in api.headers if h['group'] == title), key=lambda h: Path(h['path']).name):
            path = h['path']
            parts += [f'## {Path(path).name}', '', f'In "{title}".', '']
            opening = api.openings.get(path)  # the header's opening comment, recorded as a declaration's doc
            types = [t for t in api.typedefs.get(path, []) if not (opening and t['name'] == opening['name'])]
            if h.get('overview'):
                parts += [h['overview'].strip(), '']
            elif opening:
                parts += [opening['doc'].strip(), '']
            elif h['purpose']:
                parts += [h['purpose'], '']
            code = []
            for f in api.calls[path]:
                if f.get('doc') and not (opening and f['name'] == opening['name']):
                    if code:
                        code.append('')
                    code += [f'// {line}'.rstrip() for line in f['doc'].strip().splitlines()]
                code.append(api.signature(f))
            for t in types:
                code.append('')
                code += [f'// {line}'.rstrip() for line in t['doc'].strip().splitlines()]
                code.append(f'// {t["name"]}: {"uint" if t["type"] in ("wgf_handle_t", "uint32_t") else t["type"]}')
            for e in api.enums.get(path, []):
                code.append('')
                if e.get('doc') and not (opening and e['name'] == opening['name']):
                    code += [f'// {line}'.rstrip() for line in e['doc'].strip().splitlines()]
                code.append(f'// {e["name"]}: ' + ('uint constants, flags: combine with |' if e.get('flags')
                                                   else 'int constants'))
                code += [f'{v["name"]} = {v["value"]}' for v in e['values']]
            defines = api.defines.get(path, [])
            if defines:
                code += ['', '// constants'] + defines
            if code:
                parts += ['```das', *code, '```', '']
    parts.append(mark)
    text = '\n'.join(parts) + '\n'
    for cited, ours in CITED:
        text = cited.sub(ours, text)
    return text


def calls(api, mark):
    """Every bound call's name, by header in the index's order, less the header's prefix."""
    lines = ['# libwgf for daslang: the calls', '',
             '> Every call a script makes, by its header, in the index\'s groups (llms.txt). A name is the header\'s '
             'prefix and the word after it: `wgf_actor_` and `set_position` is `wgf_actor_set_position`. Each '
             'call\'s daslang signature and comment are in llms-full.txt, under the same heading.']
    for title in api.index['groups']:
        lines += ['', f'## {title}']
        for h in sorted((h for h in api.headers if h['group'] == title), key=lambda h: Path(h['path']).name):
            if api.calls[h['path']]:
                lines += ['', f'### {Path(h["path"]).name}', '', calls_line(api, h['path'])]
    lines += ['', mark]
    return '\n'.join(lines) + '\n'


def write(path, bound, signature, mark, root=ROOT):
    """{path: text} for the three files, from libwgf-api.json at `path`; `bound` is the set of calls the
    module binds, `signature(record)` a call's daslang signature."""
    api = Api(path, bound, signature)
    marked = f'<!-- {mark} -->'
    index_text = index(api, marked)
    guides_text = guides(marked, root)
    return {root / 'llms.txt': index_text, root / 'llms-calls.txt': calls(api, marked),
            root / 'llms-medium.txt': guides_text,
            root / 'llms-full.txt': full(api, index_text, guides_text, marked)}
