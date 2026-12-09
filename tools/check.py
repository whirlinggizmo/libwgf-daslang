"""libwgf-daslang's checks, each against a built daslang tree and a libwgf's headless variant:

    tools/check.py --daslang <tree> --wgf <libwgf> [--debug] [--only STEP]

  generated  binding/ is what binding/libwgf-api.json makes (tools/dasbinding.py --check), and the
             libwgf's libwgf-api.json is that one
  binding    the test host (test/, built by CMake with the generated module against the
             variant and daslang's DLL build), and its test (test/test.das) run
  hello      examples/hello built by host/wgf_daslang.cmake, and its dev host (every function
             AOT) and its release each run for 30 headless frames
  template   template/, the app to copy, copied out by tools/new.py (as newapp, into
             build/check/newapp) and checked the same way
  asteroids  examples/asteroids built the same way, and its playthrough (autopilot/) flown
             on its dev host and its release: every expectation must hold
  ports      the ports of libwgf's examples for its index's worked lines (PORTS), each checked
             as hello is
Each app's build must also put libwgf's notices beside its executables (libwgf-THIRD_PARTY_NOTICES.md).

--daslang defaults to $DASLANG_DIR, and --wgf, a libwgf (unpacked, or a libwgf checkout's dist/), to
$WGF_HOME. The builds are Release and link its lib/linux-x64/release-headless, or with --debug are
Debug and link debug-headless: the checks don't open a window. Linux only for now. Every build is
CMake's, into build/check/. Standard library only.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'build' / 'check'
STEPS = ('generated', 'binding', 'hello', 'template', 'asteroids', 'ports')
# libwgf's examples ported for the worked lines of llms.txt: (the folder in examples/, its target)
PORTS = (('ui-pinned', 'ui_pinned'), ('gfx-model', 'gfx_model'), ('ecs-scene-from-file', 'ecs_scene_from_file'),
         ('ecs-scenes', 'ecs_scenes'))
TAIL = 30  # lines of a failure's output shown
CONFIG = 'Release'  # the builds' CMAKE_BUILD_TYPE (--debug: Debug)


def show(name, ok, output=''):
    print(f'check: {name}: {"PASS" if ok else "FAIL"}')
    if not ok and output:
        print('\n'.join(output.strip().splitlines()[-TAIL:]))
    return ok


def run(args, **kw):
    return subprocess.run([str(a) for a in args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, **kw)


def api_digest(api_json):
    for line in api_json.read_text().splitlines()[:8]:
        if '"api_digest"' in line:
            return line.split(':', 1)[1].strip().strip(',').strip('"')
    return None


def step_generated(das, wgf):
    done = run([sys.executable, ROOT / 'tools' / 'dasbinding.py', '--check'])
    if not show('generated (binding/)', done.returncode == 0, done.stdout):
        return False
    staged = wgf / 'libwgf-api.json'
    if not staged.exists():
        return show("generated (the libwgf's libwgf-api.json)", False, f'{staged}: missing')
    mine, theirs = api_digest(ROOT / 'binding' / 'libwgf-api.json'), api_digest(staged)
    return show("generated (the libwgf's libwgf-api.json)", mine == theirs,
                f'binding/ is API {mine}, {wgf} is API {theirs}: tools/dasbinding.py --from {wgf}')


def build(name, source, das, wgf):
    """`source` configured and built by CMake into build/check/<name>, headless, against the libwgf
    `wgf` (WGF_HOME); its build folder, or None when that failed (said)."""
    cmake = shutil.which('cmake')
    if cmake is None:
        show(name, False, "cmake isn't on PATH")
        return None
    folder = WORK / name
    configure = [cmake, '-S', source, '-B', folder, f'-DDASLANG_DIR={das}', f'-DCMAKE_BUILD_TYPE={CONFIG}',
                 '-DWGF_HEADLESS=ON'] + (['-G', 'Ninja'] if shutil.which('ninja') else [])
    env = dict(os.environ, WGF_HOME=str(wgf))
    for args in (configure, [cmake, '--build', folder]):
        done = run(args, env=env)
        if done.returncode != 0:
            show(f'{name} (built)', False, done.stdout)
            return None
    return folder


def step_binding(das, wgf):
    folder = build('binding', ROOT / 'test', das, wgf)
    if folder is None:
        return False
    ran = run([folder / 'wgf_binding_test', das, ROOT / 'test' / 'test.das'], cwd=folder, timeout=120)
    return show('binding', ran.returncode == 0 and 'daslang binding test: PASS' in ran.stdout, ran.stdout)


def all_aot(output):
    """Whether the dev host said every function of the scripts runs as AOT C++."""
    found = re.search(r'(\d+) of (\d+) functions AOT', output)
    return found is not None and found.group(1) == found.group(2)


def run_app(name, source, target, das, wgf, autopilot=None):
    """An app built, and its dev host and its release each run: for 30 headless frames, or
    flying `autopilot`, every expectation of which must hold."""
    folder = build(name, source, das, wgf)
    if folder is None:
        return False
    if autopilot:
        env = dict(os.environ, LIBWGF_AUTOPILOT=str(autopilot))
    else:
        env = dict(os.environ, LIBWGF_HEADLESS_FRAMES='30')
    notices = folder / 'libwgf-THIRD_PARTY_NOTICES.md'
    passed = show(f'{name} (libwgf\'s notices)', notices.exists(), f'{notices}: missing')
    for exe, dev in ((target, True), (f'{target}_release', False)):
        ran = run([folder / exe], cwd=folder, env=env, timeout=300)
        ok = (ran.returncode == 0 and 'exception' not in ran.stdout and (not dev or all_aot(ran.stdout))
              and (autopilot is None or 'wgf_autopilot: PASS' in ran.stdout))
        passed = show(f'{name} ({exe})', ok, ran.stdout) and passed
    return passed


def step_hello(das, wgf):
    return run_app('hello', ROOT / 'examples' / 'hello', 'hello', das, wgf)


def step_template(das, wgf):
    copy = WORK / 'newapp'
    shutil.rmtree(copy, ignore_errors=True)
    made = run([sys.executable, ROOT / 'tools' / 'new.py', copy])
    if not show('template (tools/new.py)', made.returncode == 0, made.stdout):
        return False
    return run_app('template', copy, 'newapp', das, wgf)


def step_asteroids(das, wgf):
    game = ROOT / 'examples' / 'asteroids'
    return run_app('asteroids', game, 'asteroids', das, wgf, game / 'autopilot' / 'playthrough.autopilot')


def step_ports(das, wgf):
    passed = True
    for folder, target in PORTS:
        passed = run_app(folder, ROOT / 'examples' / folder, target, das, wgf) and passed
    return passed


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--daslang', default=os.environ.get('DASLANG_DIR'), help='a built daslang tree')
    ap.add_argument('--wgf', default=os.environ.get('WGF_HOME'), help='a libwgf: unpacked, or a checkout\'s dist/')
    ap.add_argument('--debug', action='store_true', help='Debug builds, linking debug-headless (not release-headless)')
    ap.add_argument('--only', choices=STEPS, action='append', help='run only this step (repeatable)')
    args = ap.parse_args()
    if not args.daslang or not args.wgf:
        ap.error('name a daslang tree (--daslang or DASLANG_DIR) and a libwgf (--wgf or WGF_HOME)')
    das, wgf = Path(args.daslang).resolve(), Path(args.wgf).resolve()
    if not (das / 'lib' / 'liblibDaScriptDyn.so').exists():
        ap.error(f"{das} doesn't have a built daslang (lib/liblibDaScriptDyn.so)")
    global CONFIG
    CONFIG = 'Debug' if args.debug else 'Release'
    variant = 'debug-headless' if args.debug else 'release-headless'
    if not (wgf / 'lib' / 'linux-x64' / variant / 'libwgf.a').exists():
        ap.error(f"{wgf} doesn't have libwgf linux-x64-{variant} (lib/linux-x64/{variant}/libwgf.a): from a checkout, "
                 f'libwgf\'s tools/stage_variant.py linux-x64-{variant}')
    if not sys.platform.startswith('linux'):
        ap.error('Linux only for now')
    steps = {'generated': step_generated, 'binding': step_binding, 'hello': step_hello, 'template': step_template,
             'asteroids': step_asteroids, 'ports': step_ports}
    passed = True
    for name in args.only or STEPS:
        passed = steps[name](das, wgf) and passed
    print(f'check: {"all passed" if passed else "FAILED"}')
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
