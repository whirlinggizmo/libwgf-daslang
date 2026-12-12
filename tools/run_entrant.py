#!/usr/bin/env python3
"""Run one entrant of helix's Wardens trial on libwgf in daslang: a fresh `claude -p` building
the game from helix's spec alone, with this binding, under the conditions libwgf's entrants had
(libwgf's tools/run_entrant.py: its C and Zen C engines), so its cost and its grade read beside
theirs.

    tools/run_entrant.py <entrant> [--daslang <tree>] [--wgf <libwgf>] [--helix <checkout>]
        [--model sonnet] [--hours 3] [--command CMD]

<entrant> is the entrant's name, its directory ~/projects/local/trials/libwgf-daslang/<entrant>
(where Rob keeps each binding's trial runs), or a path to a directory elsewhere. The directory
is created, and must not be there yet unless --command is given, as an
application tools/new.py creates (CMakeLists.txt, scripts/main.das, AGENTS.md and CLAUDE.md),
with:
- brief.md: trial/wardens/brief.md, its {DIR} the directory, {NAME} the game's name, and
  {HOME} the libwgf (its shaders/wgf.glsl and bin/linux-x64/wgf-pack-shader);
- spec.md and assets/: helix's docs/trials/templates/wardens/, unchanged (assets/CREDITS.md is
  helix's); CMakeLists.txt copies assets/ beside the executables, and scripts/main.das sets
  the asset host;
- docs/: what a user of this binding has: llms.txt and its three companions, the READMEs, the
  binding's guides (binding/docs/), the examples' scripts and READMEs, and the template, at
  their paths in this checkout, so llms.txt's links hold; daslang's skill for agents
  (daslang's skills/daslang) is docs/daslang/, and the links to it name that copy;
- AGENTS.md: the template's, its checkout paths those of docs/.
A directory inside a git repository is refused, as the entrant would read its commits.

The entrant builds in its own directory against the daslang tree (--daslang, DASLANG_DIR), the
libwgf (--wgf, WGF_HOME) and this checkout, all three read-only, so entrants share them. It
runs in a bubblewrap sandbox: an empty home with the Claude Code binary and the toolchains
read-only; only ~/.claude (its session), its directory, and its saves (.home/<name> beside it)
writable; ~/.claude.json copied in. The checkouts' git histories are hidden, and of the libwgf's
checkout only its dist/ is there. /tmp and the user's /run sockets (PulseAudio, D-Bus) are
hidden but for a private display's socket: Xvfb, drawn by Mesa on the CPU, without sound (ALSA's
default device null, no PulseAudio server). Its tools are Bash, Read, Write, Edit, Glob and Grep
alone (from 2026-12-11, daslang.003 on). The JSON result (usage, cost, turns, duration) goes to
result.json as claude wrote it, the transcript's totals to transcript.json (transcript_totals),
stderr to stderr.log, the start and end to run.log.

A run takes one of this machine's trial slots (`quiet-turn build --trial`, ~/.local/bin: at most
3 trials at once, beside ordinary builds, never during a quiet turn; Rob's, 2026-12-11), its
expected time --expect minutes, 30 by default, its session --who, libwgf-daslang by default.
Where quiet-turn isn't installed, or the caller holds the machine's turn already
(QUIET_TURN_HELD), it runs at once. Trials side by side make a run's wall-clock time not
comparable with a run alone; its results say how many ran at once.

--command runs a shell command in the entrant's environment in place of claude, to check the
harness (a dry run), without waiting for a turn: the directory may be there already. Linux only (bubblewrap, Xvfb).
Standard library only.
"""
import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BRIEF = ROOT / 'trial' / 'wardens' / 'brief.md'
NAME = 'wardens'  # the game's name: its executables', its CMake project's
TRIALS = Path.home() / 'projects' / 'local' / 'trials' / 'libwgf-daslang'  # the entrants' directories
QUEUED = 'WGF_DASLANG_TRIAL_QUEUED'  # set once the run has its trial slot
TOOLS = 'Bash,Read,Write,Edit,Glob,Grep'  # an entrant's tools, all of them (Rob's, 2026-12-11)
FREE_GB = 20  # the disk an entrant's run requires free: its builds
# what a user of the binding reads, at their paths in this checkout (llms.txt links them so)
DOCS = ('llms.txt', 'llms-calls.txt', 'llms-full.txt', 'llms-medium.txt', 'README.md', 'binding/README.md',
        'binding/docs')
SKILL_URL = 'https://github.com/GaijinEntertainment/daScript/tree/master/skills/daslang'
MAIN = """options gen2

require wgf_runtime // the binding's host, which calls the [export] functions below
require wgf // libwgf

// {NAME}: a starting script, a window cleared, with a line of text. Replace it.

[export]
def configure() {
    wgf_window_set_title("{NAME}")
    wgf_window_set_size(1280, 720)
}

[export]
def init() {
    wgf_asset_set_host("assets") // the game's files: assets/, copied beside the executables
    wgf_render_set_clear_color(wgf_color_make(12, 14, 22, 255))
}

[export]
def frame() {
    wgf_draw_text(0u, "{NAME}", 12.0, 12.0, 20.0, WGF_COLOR_WHITE)
}

[export]
def main() {
    print("run this with build/{NAME} (the binding's host), not daslang\\n")
}
"""


def log(entrant, line):
    with open(entrant / 'run.log', 'a', encoding='utf-8') as f:
        f.write(datetime.now().astimezone().isoformat(timespec='seconds') + ' ' + line + '\n')


def copy(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    if source.is_dir():
        shutil.copytree(source, target)
    else:
        shutil.copy(source, target)


def make(entrant, wgf, daslang, helix):
    """The entrant's directory: a new application, helix's spec and assets, the brief, the docs."""
    wardens = helix / 'docs' / 'trials' / 'templates' / 'wardens'
    subprocess.run([sys.executable, str(ROOT / 'tools' / 'new.py'), str(entrant), '--name', NAME], check=True,
                   stdout=subprocess.DEVNULL)
    for extra in ('.env', 'scripts/other.das'):  # the template's sample module
        path = entrant / extra
        if path.exists():
            path.unlink()
    (entrant / 'scripts' / 'main.das').write_text(MAIN.replace('{NAME}', NAME), encoding='utf-8')
    cmake = (entrant / 'CMakeLists.txt').read_text(encoding='utf-8')
    built = f'wgf_daslang_app({NAME} SCRIPTS scripts)'
    if built not in cmake:
        sys.exit(f"run_entrant: the template's CMakeLists.txt doesn't end `{built}`: update run_entrant.py")
    (entrant / 'CMakeLists.txt').write_text(cmake.replace(built, f'wgf_daslang_app({NAME} SCRIPTS scripts ASSETS assets)'),
                                            encoding='utf-8')
    shutil.copytree(wardens / 'assets', entrant / 'assets')
    shutil.copy(wardens / 'spec.md', entrant / 'spec.md')
    brief = BRIEF.read_text(encoding='utf-8')
    for key, value in (('{DIR}', entrant), ('{NAME}', NAME), ('{HOME}', wgf)):
        brief = brief.replace(key, str(value))
    (entrant / 'brief.md').write_text(brief, encoding='utf-8')

    docs = entrant / 'docs'
    for rel in DOCS:
        copy(ROOT / rel, docs / rel)
    for example in sorted(p for p in (ROOT / 'examples').iterdir() if p.is_dir()):
        for rel in ['README.md', 'autopilot'] + [p.relative_to(example).as_posix()
                                               for p in sorted((example / 'scripts').glob('*.das'))]:
            if (example / rel).exists():
                copy(example / rel, docs / 'examples' / example.name / rel)
    for rel in ('README.md', 'scripts/main.das', 'scripts/other.das', 'CMakeLists.txt'):
        copy(ROOT / 'template' / rel, docs / 'template' / rel)
    copy(daslang / 'skills' / 'daslang', docs / 'daslang')
    for path in [docs / name for name in ('llms.txt', 'llms-medium.txt', 'llms-full.txt')] + [entrant / 'AGENTS.md']:
        text = path.read_text(encoding='utf-8')
        here = os.path.relpath(docs / 'daslang', path.parent)
        text = text.replace(f'<{SKILL_URL}>', f'`{here}/`').replace(SKILL_URL, here)
        text = text.replace(ROOT.as_posix() + '/', docs.as_posix() + '/')
        path.write_text(text, encoding='utf-8')
    agents = (entrant / 'AGENTS.md').read_text(encoding='utf-8')
    checkout = (f'`{ROOT.as_posix()}` is the checkout this application builds with, its `CMakeLists.txt`\'s\n'
                '`WGF_DASLANG_DIR`: its index matches the binding the scripts are compiled against.')
    if checkout not in agents:
        sys.exit("run_entrant: AGENTS.md doesn't state its checkout as it did: update run_entrant.py")
    agents = agents.replace(checkout, f'`{docs.as_posix()}` is the binding\'s docs: its index matches the binding the\n'
                                      'scripts are compiled against.')
    (entrant / 'AGENTS.md').write_text(agents, encoding='utf-8')
    if SKILL_URL in agents or ROOT.as_posix() + '/' in agents or f'`{ROOT.as_posix()}`' in agents:
        sys.exit('run_entrant: AGENTS.md still names the checkout or the web: update run_entrant.py')
    if SKILL_URL in (docs / 'llms.txt').read_text(encoding='utf-8'):
        sys.exit("run_entrant: docs/llms.txt still links daslang's skill on the web: update run_entrant.py")


def sandbox(entrant, wgf, daslang, claude_json):
    """bubblewrap's arguments: the root read-only, the home empty but for what the entrant
    requires, read-only, and its own directories writable."""
    home = Path.home()
    args = ['bwrap', '--ro-bind', '/', '/', '--dev', '/dev', '--proc', '/proc', '--tmpfs', '/tmp', '--ro-bind', '/tmp/.X11-unix',
            '/tmp/.X11-unix', '--tmpfs', f'/run/user/{os.getuid()}', '--tmpfs', str(home)]
    for path in (home / '.local/bin', home / '.local/share/claude', home / 'toolchains', ROOT, daslang, wgf):
        if path.exists():
            args += ['--ro-bind', str(path), str(path)]
    for path in (ROOT / '.git', daslang / '.git'):
        if path.exists():
            args += ['--tmpfs', str(path)]
    for path in (home / '.claude', entrant, entrant.parent / '.home' / entrant.name):
        args += ['--bind', str(path), str(path)]
    return args + ['--file', str(claude_json.fileno()), str(home / '.claude.json'), '--unshare-pid', '--die-with-parent',
                   '--chdir', str(entrant), '--']


def environment(entrant, wgf, daslang, display):
    """The entrant's environment: the private display's, without sound, D-Bus, or a parent
    session; the build's three trees named; saves and a cache of its own."""
    env = dict(os.environ, DISPLAY=display, LIBGL_ALWAYS_SOFTWARE='1', XDG_SESSION_TYPE='x11',
               DASLANG_DIR=str(daslang), WGF_HOME=str(wgf), WGF_DASLANG_DIR=str(ROOT))
    # every Claude Code variable, so the entrant starts as a session of its own, not a child of this one: a fixed
    # list (helix's) missed CLAUDE_CODE_CHILD_NOTES_DIR (libwgf-beef's finding)
    for k in [k for k in env if k.startswith('CLAUDE')
              or k in ('XAUTHORITY', 'WAYLAND_DISPLAY', 'DBUS_SESSION_BUS_ADDRESS', 'NODE_EXTRA_CA_CERTS')]:
        env.pop(k)
    home = entrant.parent / '.home' / entrant.name
    env.update(XDG_DATA_HOME=str(home / 'data'), XDG_CACHE_HOME=str(home / 'cache'))
    (home / 'data').mkdir(parents=True, exist_ok=True)
    (home / 'cache').mkdir(parents=True, exist_ok=True)
    alsa = home / 'alsa.conf'
    alsa.write_text('pcm.!default { type null }\n', encoding='utf-8')
    env.update(PULSE_SERVER='unix:/nonexistent', ALSA_CONFIG_PATH=str(alsa))
    return env


def transcript(entrant):
    """The entrant's session transcript, the newest under ~/.claude/projects for its directory
    (Claude Code names that directory for the path, each character but a letter or a digit a
    hyphen), or None."""
    folder = Path.home() / '.claude' / 'projects' / re.sub(r'[^A-Za-z0-9]', '-', str(entrant))
    files = sorted(folder.glob('*.jsonl'), key=lambda p: p.stat().st_mtime) if folder.is_dir() else []
    return files[-1] if files else None


def transcript_totals(entrant):
    """transcript.json: the session's totals from its transcript, written after every run beside
    result.json, which stays as claude wrote it (libwgf's runner does the same, Rob's, 2026-12-11):
    claude -p writes its JSON only at the end, so an entrant stopped at its deadline leaves it
    empty, and one woken for a turn after its answer leaves that turn's alone. Its assistant
    messages (each counted once; they aren't claude's turns), its tokens summed, and its first and
    last timestamps. No cost: no price is kept here."""
    path = transcript(entrant)
    usage = {'input_tokens': 0, 'output_tokens': 0, 'cache_creation_input_tokens': 0, 'cache_read_input_tokens': 0}
    seen, stamps = set(), []  # a message written in several entries, a content block each, is counted once
    if path:
        for line in path.read_text(encoding='utf-8', errors='replace').splitlines():
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if not isinstance(entry, dict):
                continue
            if entry.get('timestamp'):
                stamps.append(entry['timestamp'])
            message = entry.get('message')
            if entry.get('type') != 'assistant' or not isinstance(message, dict) or message.get('id') in seen:
                continue
            seen.add(message.get('id'))
            for key in usage:
                usage[key] += int((message.get('usage') or {}).get(key) or 0)
    totals = {'transcript': str(path) if path else None, 'assistant_messages': len(seen), 'usage': usage,
              'first': min(stamps) if stamps else None, 'last': max(stamps) if stamps else None}
    (entrant / 'transcript.json').write_text(json.dumps(totals, indent=2) + '\n', encoding='utf-8')
    return totals


def start_xvfb(screen='1280x1024x24'):
    """Xvfb on a display it picks itself (-displayfd): (the process, ':<n>')."""
    read, write = os.pipe()
    server = subprocess.Popen(['Xvfb', '-displayfd', str(write), '-screen', '0', screen, '-nolisten', 'tcp'],
                              pass_fds=(write,), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              start_new_session=True)
    os.close(write)
    with os.fdopen(read) as f:
        number = f.readline().strip()
    if not number:
        server.kill()
        raise RuntimeError("Xvfb didn't start")
    return server, f':{number}'


def stop_xvfb(server):
    os.killpg(server.pid, signal.SIGTERM)
    server.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('entrant', type=Path, help=f'a name (a directory in {TRIALS}) or a path')
    parser.add_argument('--daslang', default=os.environ.get('DASLANG_DIR'), help='a built daslang tree')
    parser.add_argument('--wgf', default=os.environ.get('WGF_HOME'), help="a libwgf: unpacked, or a checkout's dist/")
    parser.add_argument('--helix', type=Path, default=ROOT.parent / 'helix', help="helix's checkout (its Wardens template)")
    parser.add_argument('--model', default='sonnet')
    parser.add_argument('--hours', type=float, default=3)
    parser.add_argument('--command')
    parser.add_argument('--who', default='libwgf-daslang', help="the session the run is quiet-turn's")
    parser.add_argument('--expect', type=int, default=30, help="the minutes quiet-turn expects the run to take")
    args = parser.parse_args()
    queue = shutil.which('quiet-turn')
    if (queue and not args.command and not os.environ.get(QUEUED)
            and 'machine' not in os.environ.get('QUIET_TURN_HELD', '').split(',')):
        os.environ[QUEUED] = '1'  # quiet-turn build doesn't mark what it runs, as run does: this does, so it runs once
        os.execv(queue, [queue, 'build', '--trial', '--who', args.who, '--expect', str(args.expect),
                         '--note', f'Wardens entrant {args.entrant.name}', '--',
                         sys.executable, os.path.abspath(sys.argv[0]), *sys.argv[1:]])
    if not args.daslang or not args.wgf:
        parser.error('name a daslang tree (--daslang or DASLANG_DIR) and a libwgf (--wgf or WGF_HOME)')
    entrant = (TRIALS / args.entrant if len(args.entrant.parts) == 1 else args.entrant).resolve()
    helix = args.helix.resolve()
    daslang, wgf = Path(args.daslang).resolve(), Path(args.wgf).resolve()
    if not (helix / 'docs/trials/templates/wardens/spec.md').exists():
        sys.exit(f"run_entrant: {helix} doesn't have docs/trials/templates/wardens/spec.md (helix's checkout: --helix)")
    if not (daslang / 'skills' / 'daslang' / 'SKILL.md').exists():
        sys.exit(f"run_entrant: {daslang} doesn't have skills/daslang/SKILL.md (a daslang tree: --daslang)")
    if not (wgf / 'libwgf-api.json').exists():
        sys.exit(f"run_entrant: {wgf} doesn't have libwgf-api.json (a libwgf: --wgf)")
    if not shutil.which('bwrap') or not shutil.which('Xvfb'):
        sys.exit('run_entrant: requires bubblewrap (bwrap) and Xvfb')
    probe = entrant if entrant.exists() else entrant.parent
    probe.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(probe).free
    if free < FREE_GB * 2**30:
        sys.exit(f'run_entrant: {free / 2**30:.1f} GB free; an entrant requires {FREE_GB} (a full disk fails its builds as if its code did)')
    if subprocess.run(['git', '-C', str(probe), 'rev-parse'], capture_output=True).returncode == 0:
        sys.exit(f'run_entrant: {entrant} is inside a git repository, whose commit messages the entrant would read')
    if not entrant.exists():
        make(entrant, wgf, daslang, helix)
    elif not args.command:
        sys.exit(f'run_entrant: {entrant} is there already; an entrant starts from a directory of its own')
    (entrant.parent / '.home' / entrant.name).mkdir(parents=True, exist_ok=True)

    server, display = start_xvfb()
    try:
        env = environment(entrant, wgf, daslang, display)
        with open(Path.home() / '.claude.json', 'rb') as claude_json:
            wrap = sandbox(entrant, wgf, daslang, claude_json)
            fds = (claude_json.fileno(),)
            if args.command:
                return subprocess.run(wrap + ['bash', '-c', args.command], env=env, pass_fds=fds).returncode
            log(entrant, f'start: model {args.model}, {args.hours} hours, daslang {daslang}, libwgf {wgf}')
            brief = (entrant / 'brief.md').read_text(encoding='utf-8')
            command = ['claude', '-p', brief, '--model', args.model, '--output-format', 'json',
                       # these tools alone (--tools), each approved (--allowedTools): a background wait (Monitor)
                       # woke one entrant for a turn after its answer, and result.json held that turn alone
                       '--tools', TOOLS, '--allowedTools', TOOLS]
            with open(entrant / 'result.json', 'w') as out, open(entrant / 'stderr.log', 'w') as err:
                try:
                    code = subprocess.run(wrap + command, env=env, stdout=out, stderr=err, pass_fds=fds,
                                          timeout=args.hours * 3600).returncode
                except subprocess.TimeoutExpired:
                    code = 'timeout'
            transcript_totals(entrant)
            log(entrant, f'end exit {code}')
            return 0
    finally:
        stop_xvfb(server)


if __name__ == '__main__':
    sys.exit(main())
