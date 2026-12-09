#!/usr/bin/env python3
"""A new daslang app on libwgf, copied from template/ and named: its scripts and a
CMakeLists.txt that builds them with this checkout's host.

    python3 tools/new.py <dir> [--name NAME]

The copy's CMakeLists.txt names this checkout as its WGF_DASLANG_DIR (WGF_DASLANG_DIR, from
the environment, still wins). It builds as the template does: its README says how.
"""

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / 'template'
TEMPLATE_NAME = 'hellowgf'
# what a copy leaves behind: the template's .gitignore, which the copy keeps
SKIP = {'build', 'build-web', '.env', '.vscode', '.cache'}
ENV_DEFAULT = 'set(wgf_daslang_default "$ENV{WGF_DASLANG_DIR}")'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('dir', help="the new app's directory (new, or empty)")
    ap.add_argument('--name', help="its name, the executable's and the CMake project's (default: the directory's)")
    args = ap.parse_args()
    dest = Path(args.dir).resolve()
    name = args.name or dest.name
    if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', name):
        ap.error(f'"{name}" isn\'t a name of letters, digits and _, not starting with a digit (--name)')
    if dest.exists() and (not dest.is_dir() or any(dest.iterdir())):
        ap.error(f"{dest} isn't an empty directory: an app starts in a new one")
    if dest == TEMPLATE or TEMPLATE in dest.parents:
        ap.error(f'{dest} is inside the template')

    for path in sorted(TEMPLATE.rglob('*')):
        rel = path.relative_to(TEMPLATE)
        if rel.parts[0] in SKIP:
            continue
        target = dest / rel
        if path.is_dir():
            target.mkdir(parents=True, exist_ok=True)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        text = path.read_text(encoding='utf-8')
        text = re.sub(rf'\b{TEMPLATE_NAME}\b', name, text)
        if rel == Path('CMakeLists.txt'):
            if ENV_DEFAULT not in text:
                sys.exit(f"new.py: template/CMakeLists.txt no longer has `{ENV_DEFAULT}`: update new.py")
            text = text.replace(ENV_DEFAULT, f'{ENV_DEFAULT}\n    if(NOT wgf_daslang_default)\n'
                                f'        set(wgf_daslang_default "{ROOT.as_posix()}")  # tools/new.py\'s checkout\n'
                                f'    endif()')
        if rel == Path('AGENTS.md'):
            if '<libwgf-daslang>' not in text:
                sys.exit("new.py: template/AGENTS.md no longer names `<libwgf-daslang>`: update new.py")
            text = text.replace('<libwgf-daslang>', ROOT.as_posix())
        target.write_text(text, encoding='utf-8', newline='')
    print(f'new.py: {name} made in {dest}. Build it:\n'
          f'  cd {dest}\n'
          f'  WGF_HOME=<libwgf> cmake -B build -DDASLANG_DIR=<daslang>\n'
          f'  cmake --build build && build/{name}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
