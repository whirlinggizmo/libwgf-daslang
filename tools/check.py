"""The add-on's checks, each against a built daslang tree and a staged, headless libwgf:

    tools/check.py --daslang <tree> --wgf <variant> [--only STEP]

  generated  binding/ is what binding/api.json makes (tools/dasbinding.py --check), and the
             staged libwgf's api.json is that one
  binding    the test host (test/main.cpp) built with the generated module against the
             variant and daslang's DLL build, and its test (test/test.das) run
  hello      examples/hello built by host/wgf_daslang.cmake, and its dev host and its release
             each run for 30 headless frames

--daslang defaults to $DASLANG_DIR and --wgf to $WGF_OUT. --wgf names a headless variant
(libwgf's out/linux-x64/debug-headless): the checks open no window. Linux only for now.
Builds go to build/check/. Standard library only.
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'build' / 'check'
STEPS = ('generated', 'binding', 'hello')
TAIL = 30  # lines of a failure's output shown


def show(name, ok, output=''):
    print(f'check: {name}: {"PASS" if ok else "FAIL"}')
    if not ok and output:
        print('\n'.join(output.strip().splitlines()[-TAIL:]))
    return ok


def run(args, **kw):
    return subprocess.run([str(a) for a in args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, **kw)


def headers_digest(api_json):
    for line in api_json.read_text().splitlines()[:8]:
        if '"headers_digest"' in line:
            return line.split(':', 1)[1].strip().strip(',').strip('"')
    return None


def step_generated(das, wgf):
    done = run([sys.executable, ROOT / 'tools' / 'dasbinding.py', '--check'])
    if not show('generated (binding/)', done.returncode == 0, done.stdout):
        return False
    staged = wgf / 'share' / 'wgf' / 'api.json'
    if not staged.exists():
        return show('generated (staged api.json)', False, f'{staged}: missing: a libwgf older than the add-on')
    mine, theirs = headers_digest(ROOT / 'binding' / 'api.json'), headers_digest(staged)
    return show('generated (staged api.json)', mine == theirs,
                f'binding/ is headers {mine}, {wgf} is headers {theirs}: tools/dasbinding.py --from {wgf}')


def step_binding(das, wgf):
    cxx = shutil.which('g++') or shutil.which('c++')
    if cxx is None:
        return show('binding', False, 'no C++ compiler on PATH')
    libs = [das / 'lib' / 'liblibDaScriptDyn.so', das / 'lib' / 'liblibDaScriptDyn_runtime.so']
    work = WORK / 'binding'
    work.mkdir(parents=True, exist_ok=True)
    program = work / 'test'
    # the defines and flags daslang's own tree builds its DLL hosts with
    built = run([cxx, '-std=gnu++17', '-O1', '-fno-rtti', '-fno-strict-aliasing', '-fwrapv',
                 '-Wno-invalid-offsetof', '-Wno-ignored-attributes', '-DDAS_ENABLE_DLL=1', '-DDAS_MOD_EXPORTS',
                 '-DDAS_ENABLE_DYN_INCLUDES=1', '-DDAS_FUSION=2', '-DDAS_NO_ASSERTIONS', '-DSIZE_OF_VOID_P=8',
                 '-I', ROOT / 'binding', '-I', das / 'include', '-I', das / 'build' / 'include',
                 '-I', das / '3rdparty' / 'fmt' / 'include', '-I', wgf / 'include',
                 ROOT / 'test' / 'main.cpp', ROOT / 'binding' / 'module_wgf.cpp', wgf / 'lib' / 'libwgf.a',
                 *libs, f'-Wl,-rpath,{das / "lib"}', '-lpthread', '-ldl', '-lm', '-o', program])
    if built.returncode != 0:
        return show('binding (built)', False, built.stdout)
    ran = run([program, das, ROOT / 'test' / 'test.das'], cwd=work, timeout=120)
    return show('binding', ran.returncode == 0 and 'daslang binding test: PASS' in ran.stdout, ran.stdout)


def step_hello(das, wgf):
    cmake = shutil.which('cmake')
    if cmake is None:
        return show('hello', False, 'no cmake on PATH')
    build = WORK / 'hello'
    configure = [cmake, '-S', ROOT / 'examples' / 'hello', '-B', build, f'-DDASLANG_DIR={das}',
                 f'-DWGF_OUT={wgf}', '-DWGF_HEADLESS=ON'] + (['-G', 'Ninja'] if shutil.which('ninja') else [])
    for args in (configure, [cmake, '--build', build]):
        done = run(args)
        if done.returncode != 0:
            return show('hello (built)', False, done.stdout)
    env = dict(os.environ, LIBWGF_HEADLESS_FRAMES='30')
    passed = True
    for name, want in (('hello', 'functions AOT'), ('hello_release', None)):
        ran = run([build / name], cwd=build, env=env, timeout=120)
        ok = ran.returncode == 0 and 'exception' not in ran.stdout and (want is None or want in ran.stdout)
        passed = show(f'hello ({name})', ok, ran.stdout) and passed
    return passed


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
    steps = {'generated': step_generated, 'binding': step_binding, 'hello': step_hello}
    passed = True
    for name in args.only or STEPS:
        passed = steps[name](das, wgf) and passed
    print(f'check: {"all passed" if passed else "FAILED"}')
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
