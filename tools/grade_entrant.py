#!/usr/bin/env python3
"""Grade one Wardens entrant of tools/run_entrant.py as helix grades its own (helix's
docs/trials/README.md, "Recording"): screenshots of the game, then a fresh agent grading it
from its source and the screenshots against helix's grading.md, reading no notes.

    tools/grade_entrant.py <entrant> shots [--click X,Y] [--enemies 10]
    tools/grade_entrant.py <entrant> review [--model sonnet]

<entrant> is a name (a directory in ~/projects/local/trials/libwgf-daslang) or a path.

shots is helix's take_screenshots.py with its waits and input unchanged, for this binding's
application: build/wardens (the dev host, which compiles scripts/ as it starts, so the shots are
of the source graded), run from the entrant's directory with --enemies=N --seed=1 in the
entrant's environment (its saves), on a private display of 1280 x 720 drawn on the CPU.
All of an entrant's shots are one quiet run (Rob's, 2026-12-11). Without --click, once
grading/title.png is taken (4 seconds after start) the game waits on the title for the Play
button's place, written as `X,Y` to grading/click.txt by whoever looks at it (five minutes at
most); with --click it is given. It clicks there and saves play.png, move.png (D held), pause.png (after
Escape), play-later.png and late.png (after Escape again), then runs the game again with
--enemies=200 for title-crowd.png and crowd.png. What it prints goes to grading/<last shot>.log.
It waits for the machine's quiet turn (quiet-turn run), as a trial does.

review starts the grader: a fresh `claude -p` with helix's review-brief.md, its source line
naming the `.das` files under scripts/ and the shaders, as libwgf's grading of its C and Zen C
entrants named theirs. It writes grading/grades.md; its JSON result goes to
grading/review.json. Linux only (Xvfb, ImageMagick's import, xdotool). Standard library only.
"""
import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_entrant  # noqa: E402

BRIEF_SOURCE = 'its `.c` and `.h` files, or its `.hx` files, and its shaders'
DAS_SOURCE = 'its `.das` files under `scripts/`, and its shaders'


def shot(env, path):
    subprocess.run(['import', '-window', 'root', str(path)], env=env, check=True)


def xdo(env, *args):
    subprocess.run(['xdotool', *args], env=env, check=True)


def play(entrant, env, out, enemies, steps):
    """Starts the game, then plays steps: (seconds to wait, action), the action a shot's name,
    ('click', x, y), ('down', key), ('up', key) or ('key', key). helix's, unchanged."""
    program = entrant / 'build' / run_entrant.NAME
    with open(out / f'{steps[-1][1]}.log', 'w') as log:
        process = subprocess.Popen([str(program), f'--enemies={enemies}', '--seed=1'], cwd=entrant, env=env, stdout=log,
                                   stderr=subprocess.STDOUT)
        try:
            for wait, action in steps:
                time.sleep(wait)
                if process.poll() is not None:
                    print(f'grade_entrant: the game ended (exit {process.returncode}) before {action}', file=sys.stderr)
                    break
                if isinstance(action, str):
                    shot(env, out / f'{action}.png')
                elif action[0] == 'ask':  # the Play button's place, from whoever looks at title.png
                    action[1].update(ask(out))
                    xdo(env, 'mousemove', action[1]['x'], action[1]['y'])
                    xdo(env, 'mousedown', '1')
                    time.sleep(0.3)
                    xdo(env, 'mouseup', '1')
                # a press and its release are held apart, as a frame on the software renderer is long (helix's)
                elif action[0] == 'click':
                    xdo(env, 'mousemove', str(action[1]), str(action[2]))
                    xdo(env, 'mousedown', '1')
                    time.sleep(0.3)
                    xdo(env, 'mouseup', '1')
                elif action[0] == 'down':
                    xdo(env, 'keydown', action[1])
                elif action[0] == 'up':
                    xdo(env, 'keyup', action[1])
                else:
                    xdo(env, 'keydown', action[1])
                    time.sleep(0.3)
                    xdo(env, 'keyup', action[1])
        finally:
            process.kill()
            process.wait()


def ask(out):
    """The Play button's place: grading/click.txt, `X,Y`, written once title.png is looked at."""
    answer = out / 'click.txt'
    print(f'grade_entrant: {out / "title.png"} taken: write the Play button\'s X,Y to {answer}', flush=True)
    for _ in range(600):  # five minutes
        if answer.exists() and answer.read_text(encoding='utf-8').strip():
            x, y = answer.read_text(encoding='utf-8').strip().split(',')
            return {'x': x.strip(), 'y': y.strip()}
        time.sleep(0.5)
    sys.exit(f'grade_entrant: {answer} wasn\'t written in five minutes')


def shots(entrant, args):
    if not (entrant / 'build' / run_entrant.NAME).exists():
        sys.exit(f'grade_entrant: {entrant} doesn\'t have build/{run_entrant.NAME}')
    out = entrant / 'grading'
    out.mkdir(exist_ok=True)
    server, display = run_entrant.start_xvfb('1280x720x24')
    try:
        env = run_entrant.environment(entrant, Path(args.wgf), Path(args.daslang), display)
        (out / 'click.txt').unlink(missing_ok=True)
        if args.click:
            x, y = args.click.split(',')
            first = click = ('click', x, y)
        else:  # asked once title.png is taken, in the same run: one quiet turn for all the shots (Rob's)
            place = {}
            first = ('ask', place)
            click = ('click', None, None)
        play(entrant, env, out, args.enemies, [
            (4, 'title'), (0, first), (3, 'play'), (0, ('down', 'd')), (0.75, 'move'), (0.75, ('up', 'd')),
            (0, ('key', 'Escape')), (1, 'pause'), (0, ('key', 'Escape')), (8, 'play-later'), (30, 'late')])
        if not args.click:
            click = ('click', place['x'], place['y'])
        play(entrant, env, out, 200, [(4, 'title-crowd'), (0, click), (20, 'crowd')])
        return 0
    finally:
        run_entrant.stop_xvfb(server)


def review(entrant, args):
    brief = (Path(args.helix) / 'docs/trials/templates/wardens/review-brief.md').read_text(encoding='utf-8')
    if BRIEF_SOURCE not in brief:
        sys.exit("grade_entrant: helix's review-brief.md doesn't name the source as it did: update grade_entrant.py")
    brief = brief.replace(BRIEF_SOURCE, DAS_SOURCE).replace('{HELIX}', str(Path(args.helix))).replace('{RUN}', str(entrant))
    missing = [s for s in ('title', 'play', 'move', 'pause', 'play-later', 'late', 'title-crowd', 'crowd')
               if not (entrant / 'grading' / f'{s}.png').exists()]
    if missing:
        sys.exit(f'grade_entrant: grading/ lacks {", ".join(missing)}: take the shots first')
    env = {k: v for k, v in os.environ.items() if not k.startswith('CLAUDE')}
    with open(entrant / 'grading' / 'review.json', 'w') as out:
        return subprocess.run(['claude', '-p', brief, '--model', args.model, '--output-format', 'json',
                               '--allowedTools', 'Read,Glob,Grep,Write'], cwd=entrant / 'grading', env=env, stdout=out).returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('entrant', type=Path)
    parser.add_argument('step', choices=('shots', 'review'))
    parser.add_argument('--click')
    parser.add_argument('--enemies', type=int, default=10)
    parser.add_argument('--daslang', default=os.environ.get('DASLANG_DIR'), help='a built daslang tree')
    parser.add_argument('--wgf', default=os.environ.get('WGF_HOME'), help="a libwgf: unpacked, or a checkout's dist/")
    parser.add_argument('--helix', default=str(run_entrant.ROOT.parent / 'helix'), help="helix's checkout")
    parser.add_argument('--model', default='sonnet')
    parser.add_argument('--who', default='libwgf-daslang', help="the session the shots are quiet-turn's")
    args = parser.parse_args()
    entrant = (run_entrant.TRIALS / args.entrant if len(args.entrant.parts) == 1 else args.entrant).resolve()
    if not entrant.is_dir():
        sys.exit(f"grade_entrant: {entrant} isn't an entrant's directory")
    if args.step == 'review':
        return review(entrant, args)
    if not args.daslang or not args.wgf:
        parser.error('name a daslang tree (--daslang or DASLANG_DIR) and a libwgf (--wgf or WGF_HOME)')
    queue = shutil.which('quiet-turn')
    if queue and 'machine' not in os.environ.get('QUIET_TURN_HELD', '').split(','):
        os.execv(queue, [queue, 'run', '--who', args.who, '--expect', '10',  # two runs of the game and a look at the title (Rob's: one run, --expect 10)
                         '--note', f'Wardens grading shots {entrant.name}', '--',
                         sys.executable, os.path.abspath(sys.argv[0]), *sys.argv[1:]])
    return shots(entrant, args)


if __name__ == '__main__':
    sys.exit(main())
