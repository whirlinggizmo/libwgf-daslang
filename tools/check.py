"""libwgf-daslang's checks, each against a built daslang tree and a staged, headless libwgf:

    tools/check.py --daslang <tree> --wgf <variant> [--only STEP]

  generated  binding/ is what binding/libwgf-api.json makes (tools/dasbinding.py --check), and the
             staged libwgf's libwgf-api.json is that one
  binding    the test host (test/, built by CMake with the generated module against the
             variant and daslang's DLL build), and its test (test/test.das) run
  hello      examples/hello built by host/wgf_daslang.cmake, and its dev host (every function
             AOT) and its release each run for 30 headless frames
  template   template/, the app to copy, copied out by tools/new.py (as newapp, into
             build/check/newapp) and checked the same way
  asteroids  examples/asteroids built the same way, and its playthrough (autopilot/) flown
             on its dev host and its release: every expectation must hold

--daslang defaults to $DASLANG_DIR and --wgf to $WGF_OUT. --wgf names a headless variant
(libwgf's out/linux-x64/debug-headless): the checks open no window. Linux only for now.
Every build is CMake's, into build/check/. Standard library only.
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
STEPS = ('generated', 'binding', 'hello', 'template', 'asteroids')
TAIL = 30  # lines of a failure's output shown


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
    staged = wgf / 'share' / 'wgf' / 'libwgf-api.json'
    if not staged.exists():
        return show('generated (staged libwgf-api.json)', False, f'{staged}: missing: a libwgf older than libwgf-daslang')
    mine, theirs = api_digest(ROOT / 'binding' / 'libwgf-api.json'), api_digest(staged)
    return show('generated (staged libwgf-api.json)', mine == theirs,
                f'binding/ is API {mine}, {wgf} is API {theirs}: tools/dasbinding.py --from {wgf}')


def build(name, source, das, wgf):
    """`source` configured and built by CMake into build/check/<name>, headless; its build folder,
    or None when that failed (said)."""
    cmake = shutil.which('cmake')
    if cmake is None:
        show(name, False, 'no cmake on PATH')
        return None
    folder = WORK / name
    configure = [cmake, '-S', source, '-B', folder, f'-DDASLANG_DIR={das}', f'-DWGF_OUT={wgf}',
                 '-DWGF_HEADLESS=ON'] + (['-G', 'Ninja'] if shutil.which('ninja') else [])
    for args in (configure, [cmake, '--build', folder]):
        done = run(args)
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


def run_app(name, source, program, das, wgf, autopilot=None):
    """An app built, and its dev host and its release each run: for 30 headless frames, or
    flying `autopilot`, every expectation of which must hold."""
    folder = build(name, source, das, wgf)
    if folder is None:
        return False
    if autopilot:
        env = dict(os.environ, LIBWGF_AUTOPILOT=str(autopilot))
    else:
        env = dict(os.environ, LIBWGF_HEADLESS_FRAMES='30')
    passed = True
    for exe, dev in ((program, True), (f'{program}_release', False)):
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


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--daslang', default=os.environ.get('DASLANG_DIR'), help='a built daslang tree')
    ap.add_argument('--wgf', default=os.environ.get('WGF_OUT'), help='a staged, headless libwgf variant')
    ap.add_argument('--only', choices=STEPS, action='append', help='run only this step (repeatable)')
    args = ap.parse_args()
    if not args.daslang or not args.wgf:
        ap.error('name a daslang tree (--daslang or DASLANG_DIR) and a staged libwgf (--wgf or WGF_OUT)')
    das, wgf = Path(args.daslang).resolve(), Path(args.wgf).resolve()
    if not (das / 'lib' / 'liblibDaScriptDyn.so').exists():
        ap.error(f'no built daslang in {das} (lib/liblibDaScriptDyn.so)')
    if not (wgf / 'lib' / 'libwgf.a').exists():
        ap.error(f'no staged libwgf in {wgf} (lib/libwgf.a)')
    if not sys.platform.startswith('linux'):
        ap.error('Linux only for now')
    steps = {'generated': step_generated, 'binding': step_binding, 'hello': step_hello, 'template': step_template,
             'asteroids': step_asteroids}
    passed = True
    for name in args.only or STEPS:
        passed = steps[name](das, wgf) and passed
    print(f'check: {"all passed" if passed else "FAILED"}')
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
