#!/usr/bin/env python3
"""A Wardens entrant's row in libwgf's results table (its games/wardens/trial/results*.md):
cost, time, turns, lines, builds, failed builds, runs, and tokens, from the entrant's
result.json and its session's transcript.

    tools/trial_stats.py <entrant> [<entrant> ...]

<entrant> is a name (a directory in ~/projects/local/trials/libwgf-daslang) or a path. As
libwgf counts: lines are the game's own `.das` under scripts/ and its `.glsl`; builds its
`cmake --build` commands; failed the commands that failed to compile, a build whose output has
an error or any command whose output has a daslang compile error (`error[30838]`: the dev host
compiles scripts/ as it starts, so a compile error comes from a run, not a build); runs its runs of
build/wardens or build/wardens_release, or of their headless builds' (build-headless/); the tokens result.json's usage (its modelUsage's
totals where the usage is only the last turn's). Where items met are graded
(grading/grades.md), they are counted too. Standard library only.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_entrant  # noqa: E402

BUILD = re.compile(r'cmake\s+--build')
RUN = re.compile(r'(^|[\s;&|(])(\./)?build(-headless)?/' + run_entrant.NAME + r'(_release)?(\s|$)')
ERROR = re.compile(r'\berror\b', re.IGNORECASE)
DAS_ERROR = re.compile(r'error\[\d+\]')  # a daslang compile error


def tokens(k):
    return f'{k / 1e6:.1f}M' if k >= 1e6 else f'{round(k / 1e3)}k' if k >= 1e3 else str(k)


def row(entrant):
    text = (entrant / 'result.json').read_text(encoding='utf-8') if (entrant / 'result.json').exists() else ''
    result = json.loads(text) if text.strip() else {}
    if not result.get('usage'):  # stopped at its deadline: the transcript's totals, without turns or cost
        totals = run_entrant.transcript_totals(entrant)
        result = {'usage': totals['usage'], 'num_turns': None, 'total_cost_usd': None, 'duration_ms': 0}
    usage = result.get('usage', {})
    models = result.get('modelUsage') or {}
    if models:  # the whole run's totals, where usage may be its last turn's alone
        usage = {'input_tokens': sum(m.get('inputTokens', 0) for m in models.values()),
                 'cache_creation_input_tokens': sum(m.get('cacheCreationInputTokens', 0) for m in models.values()),
                 'cache_read_input_tokens': sum(m.get('cacheReadInputTokens', 0) for m in models.values()),
                 'output_tokens': sum(m.get('outputTokens', 0) for m in models.values())}
    commands, outputs = {}, {}
    path = run_entrant.transcript(entrant)
    if path is None:
        sys.exit(f'trial_stats: {entrant} doesn\'t have a session transcript')
    for line in path.read_text(encoding='utf-8').splitlines():
        entry = json.loads(line)
        content = (entry.get('message') or {}).get('content')
        if not isinstance(content, list):
            continue
        for part in content:
            if part.get('type') == 'tool_use' and part.get('name') == 'Bash':
                commands[part['id']] = part['input'].get('command', '')
            elif part.get('type') == 'tool_result':
                text = part.get('content')
                if isinstance(text, list):
                    text = ' '.join(t.get('text', '') for t in text if isinstance(t, dict))
                outputs[part['tool_use_id']] = (text or '', part.get('is_error', False))
    builds = [i for i, c in commands.items() if BUILD.search(c)]
    # the dev host compiles scripts/ as it starts, so a compile error comes from a run, not a build: failed counts
    # the builds whose output has an error and every other command whose output has a daslang compile error
    failed = [i for i in commands if i in outputs and (
        (i in builds and (outputs[i][1] or ERROR.search(outputs[i][0]))) or DAS_ERROR.search(outputs[i][0]))]
    runs = [i for i, c in commands.items() if RUN.search(c)]
    lines = sum(len(p.read_text(encoding='utf-8').splitlines()) for p in entrant.rglob('*')
                if p.is_file() and 'build' not in p.relative_to(entrant).parts and 'docs' not in p.relative_to(entrant).parts
                and (p.suffix == '.glsl' or (p.suffix == '.das' and p.relative_to(entrant).parts[0] == 'scripts')))
    grades = entrant / 'grading' / 'grades.md'
    met = (sum(1 for l in grades.read_text(encoding='utf-8').splitlines() if re.match(r'\|\s*\d+\s*\|.*\|\s*met\s*\|', l))
           if grades.exists() else None)
    cost = result.get('total_cost_usd')
    return (f'| {entrant.name} | {"stopped, no cost" if cost is None else f"${cost:.2f}"} | {result.get("duration_ms", 0) / 60000:.1f} min '
            f'| {result["num_turns"] if result.get("num_turns") is not None else "unknown"} | {lines:,} | {len(builds)} | {len(failed)} | {len(runs)} '
            f'| {usage.get("input_tokens", 0)} | {tokens(usage.get("cache_creation_input_tokens", 0))} '
            f'| {tokens(usage.get("cache_read_input_tokens", 0))} | {tokens(usage.get("output_tokens", 0))} '
            f'| {met if met is not None else "-"} |')


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ('-h', '--help'):
        print(__doc__)
        return 0 if len(sys.argv) > 1 else 2
    print('| run | cost | time | turns | lines | builds | failed | runs | input | cache write | cache read | output | items met |')
    print('|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
    for name in sys.argv[1:]:
        entrant = (run_entrant.TRIALS / name if len(Path(name).parts) == 1 else Path(name)).resolve()
        print(row(entrant))
    return 0


if __name__ == '__main__':
    sys.exit(main())
