#!/usr/bin/env python3
"""
Checks that the Discover Shelf Editor's shelf logic (docs/javascripts/discover-shelves.js) makes the same shelves
as PortMaster-Info's tools/port_trends.py, which publishes them: the same shelves from the same discover_shelves.json,
on the same day, with the same warnings. Hand-written shelves cover each kind and each mistake; random ones (fixed
seeds) cover the rest.

    python3 tests/discover_shelves_test.py                          # port_trends.py from ../PortMaster-Info
    python3 tests/discover_shelves_test.py PATH/TO/port_trends.py
    python3 tests/discover_shelves_test.py --cases 3000            # more random shelves

Needs node. Exits 0 when they agree, 1 when they don't, 2 when it can't run.
"""

import argparse
import contextlib
import datetime
import importlib.util
import io
import json
import random
import re
import subprocess
import sys
import tempfile

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JS_FILE = ROOT / 'docs' / 'javascripts' / 'discover-shelves.js'
DEFAULT_PORT_TRENDS = ROOT.parent / 'PortMaster-Info' / 'tools' / 'port_trends.py'

DAYS = ['2026-12-14', '2026-12-25', '2026-10-31', '2026-02-14', '2026-02-07', '2027-01-01', '2026-06-21']

GENRES = ['action', 'platformer', 'puzzle', 'rpg', 'arcade', 'visual novel', 'casino/card', 'racing']
PORTERS = ['Cebion', 'kloptops', 'Fraxinus88', 'JohnnyOnFlame', 'Straße']


def load_port_trends(path):
    spec = importlib.util.spec_from_file_location('port_trends', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


## Sample data: ports.json and port_trends.json's per-port numbers.

def sample_data(seed=7, count=90):
    rng = random.Random(seed)
    ports, scores = {}, {}
    for number in range(count):
        name = f"port{number:03}.zip"
        ports[name] = {
            'name': name,
            'attr': {
                'title': f"Port {number}",
                'genres': rng.sample(GENRES, rng.randint(0, 2)),
                'porter': rng.sample(PORTERS, rng.randint(1, 2)),
                'rtr': rng.random() < 0.4,
                'exp': False,
                'runtime': rng.choice([[], ['frt_3.5.2.squashfs'], ['mono-6.12.0.122-aarch64.squashfs']]),
            },
            'source': {'date_added': '2025-01-01'},
        }
        entry = {'d7': rng.randint(0, 300), 'd30': rng.randint(0, 1200), 'total': rng.randint(0, 20000)}
        if rng.random() < 0.15:
            entry['new'] = round(rng.uniform(0, 40), 1)
        elif rng.random() < 0.5:
            entry['trend'] = round(rng.uniform(-3, 9), 2)
        scores[name] = entry
    return {'ports': ports}, scores


## Shelves to try.

def written_cases(port_names, info_root):
    ports = port_names[:8]
    cases = []

    default = info_root / 'discover_shelves.json'
    if default.is_file():
        cases.append(('the real discover_shelves.json', json.loads(default.read_text())))

    cases.append(('each kind', {'shelves': [
        {'name': 'Trending', 'field': 'trend'},
        {'id': 'month', 'name': 'Top This Month', 'description': 'd30', 'field': 'd30', 'filters': ['rtr']},
        {'name': 'Needs files', 'field': 'total', 'filters': ['!rtr', 'action']},
        {'name': 'Cebion', 'porter': 'Cebion'},
        {'name': 'Straße ports', 'porter': 'Straße', 'field': 'total', 'filters': ['rtr']},
        {'id': 'picks', 'name': 'Picks', 'ports': ports + [ports[0], 'nope.zip']},
        {'name': 'Filtered picks', 'ports': ports, 'filters': ['rtr']},
        {'id': 'genres', 'field': 'd30', 'min_ports': 4, 'genres': {
            'action': {'name': 'Action'}, 'puzzle': {'name': 'Puzzle', 'description': 'Thinky'},
            'visual novel': {}, 'casino/card': None, 'nothing': {'name': 'Nothing'}}},
        {'name': 'Genre ranked by total', 'genres': {'rpg': {}}, 'field': 'total', 'filters': ['rtr']},
    ]}))

    cases.append(('requires', {'shelves': [
        {'name': 'December', 'field': 'd7', 'requires': [['date.month', '==', 12]]},
        {'name': 'Not December', 'field': 'd7', 'requires': [['date.month', '!=', '12']]},
        {'name': 'Valentines', 'field': 'd7', 'requires': [
            ['date.month', '==', 2], ['date.day', '>=', 8], ['date.day', '<=', 18]]},
        {'name': 'Weekend', 'field': 'd7', 'requires': [['date.weekday', 'in', [6, 7]]]},
        {'name': 'Weekend text', 'field': 'd7', 'requires': [['date.weekday', 'in', ['6', '7']]]},
        {'name': 'Late year', 'field': 'd7', 'requires': [['date.year', '>', 2026]]},
        {'name': 'Bools', 'field': 'd7', 'requires': [['date.month', '>', True]]},
        {'name': 'Empty requires', 'field': 'd7', 'requires': []},
        {'name': 'Null requires', 'field': 'd7', 'requires': None},
        {'name': 'In dict', 'field': 'd7', 'requires': [['date.month', 'in', {'12': 1}]]},
    ]}))

    cases.append(('mistakes', {'shelves': [
        'not an object',
        42,
        None,
        {},
        {'description': 'no name or id', 'field': 'd7'},
        {'id': 'no-name', 'field': 'd7'},
        {'name': 'Bad field', 'field': 'downloads'},
        {'name': 'No field'},
        {'name': 'Bad filters', 'field': 'd7', 'filters': 'rtr'},
        {'name': 'Bad filter', 'field': 'd7', 'filters': ['rtr', 3]},
        {'name': 7, 'field': 'd7'},
        {'name': 'Porter number', 'porter': 7},
        {'name': 'Ports text', 'ports': 'port000.zip'},
        {'name': 'Unknown ports', 'ports': ['a.zip', 'b.zip']},
        {'name': 'Port number', 'ports': [ports[0], 3, None]},
        {'genres': ['action']},
        {'id': 'genres', 'genres': {'action': {}}, 'field': 'downloads'},
        {'name': 'Condition', 'field': 'd7', 'requires': [['date.month', '==']]},
        {'name': 'Condition text', 'field': 'd7', 'requires': ['date.month == 12']},
        {'name': 'Unknown value', 'field': 'd7', 'requires': [['date.hour', '==', 1]]},
        {'name': 'Value number', 'field': 'd7', 'requires': [[3, '==', 1]]},
        {'name': 'Unknown operator', 'field': 'd7', 'requires': [['date.month', '=', 12]]},
        {'name': 'Operator number', 'field': 'd7', 'requires': [['date.month', 1, 12]]},
        {'name': 'Compare text', 'field': 'd7', 'requires': [['date.month', '<', 'dec']]},
        {'name': 'Compare null', 'field': 'd7', 'requires': [['date.month', '>=', None]]},
        {'name': 'Compare list', 'field': 'd7', 'requires': [['date.month', '<', [12]]]},
        {'name': "In 'text'", 'field': 'd7', 'requires': [['date.month', 'in', '12']]},
        {'name': 'In number', 'field': 'd7', 'requires': [['date.month', 'in', 12]]},
        {'name': 'In null', 'field': 'd7', 'requires': [['date.month', 'in', None]]},
        {'name': 'Requires text', 'field': 'd7', 'requires': 'date.month'},
        {'name': 'Requires dict', 'field': 'd7', 'requires': {'date.month': 12}},
        {'name': 'Fine', 'field': 'd7'},
    ]}))

    cases.append(('not a shelves file', []))
    cases.append(('no shelves list', {'shelves': {'name': 'x'}}))
    return cases


def random_value(rng, port_names, depth=0):
    """Anything a hand-edited file might hold in a shelf's field."""
    pick = rng.random()
    if pick < 0.2:
        return rng.choice(['d7', 'd30', 'total', 'trend', 'new', 'rtr', '!rtr', 'action', 'cebion', '', 'x', 'Straße'])
    if pick < 0.35:
        return rng.choice([0, 1, 3, 12, -2, 2026])
    if pick < 0.45:
        return rng.choice([None, True, False])
    if pick < 0.75 and depth < 2:
        return [random_value(rng, port_names, depth + 1) for _ in range(rng.randint(0, 3))]
    if pick < 0.85 and depth < 2:
        return {rng.choice(['name', 'description', 'a']): random_value(rng, port_names, depth + 1)}
    return rng.choice(port_names)


def random_condition(rng):
    if rng.random() < 0.15:
        return rng.choice(['date.month', [], ['date.day', '=='], {'x': 1}])
    name = rng.choice(['date.year', 'date.month', 'date.day', 'date.weekday', 'date.week'])
    operator = rng.choice(['==', '!=', '<', '<=', '>', '>=', 'in', '=>'])
    if operator == 'in':
        operand = rng.choice([[rng.randint(1, 31) for _ in range(rng.randint(0, 4))], ['12', '6', 'x'], '12', 7, None, {}])
    else:
        operand = rng.choice([rng.randint(1, 31), rng.choice([2026, 2027]), str(rng.randint(1, 12)), ' 7 ', '1_2',
                              'dec', None, True, [12]])
    return [name, operator, operand]


def random_entry(rng, port_names):
    kind = rng.choice(['ranked', 'ranked', 'porter', 'ports', 'genres', 'odd'])
    entry = {}
    if rng.random() < 0.6:
        entry['id'] = rng.choice(['trending', 'potm', 'x', '', 'Some Shelf', None, 0, 5, ['a']])
    if rng.random() < 0.9:
        entry['name'] = rng.choice(['Trending', 'Port of the Month', 'Top  Ready-to-Run!', '', '  ', 'Ça va', None, 3])
    if rng.random() < 0.5:
        entry['description'] = rng.choice(['Some text.', '', None, 4])
    if rng.random() < 0.3:
        entry['requires'] = [random_condition(rng) for _ in range(rng.randint(0, 3))]

    if kind in ('ranked', 'porter', 'genres') or rng.random() < 0.2:
        if rng.random() < 0.85:
            entry['field'] = rng.choice(['trend', 'new', 'd7', 'd30', 'total', 'total', 'downloads', None, 3])
    if rng.random() < 0.4:
        entry['filters'] = rng.choice([
            [], ['rtr'], ['!rtr'], [rng.choice(GENRES)], [rng.choice(GENRES), 'rtr'], ['cebion'], 'rtr', [3], None])

    if kind == 'porter':
        entry['porter'] = rng.choice(PORTERS + ['Nobody', '', 5])
    elif kind == 'ports':
        entry['ports'] = rng.choice([
            rng.sample(port_names, rng.randint(0, 12)) + rng.choice([[], ['gone.zip'], [port_names[0]] * 2, [3]]),
            'port000.zip', None])
    elif kind == 'genres':
        entry['genres'] = rng.choice([
            {genre: rng.choice([{'name': genre.title()}, {}, None, {'description': 'd'}])
             for genre in rng.sample(GENRES + ['nope'], rng.randint(0, 5))},
            ['action'], None])
        if rng.random() < 0.5:
            entry['min_ports'] = rng.choice([0, 1, 3, 5, 8, 31])
    elif kind == 'odd':
        entry[rng.choice(['field', 'ports', 'porter', 'genres', 'filters'])] = random_value(rng, port_names)

    return entry


def random_cases(count, port_names):
    cases = []
    for seed in range(count):
        rng = random.Random(seed)
        cases.append((f"random {seed}", {'shelves': [random_entry(rng, port_names) for _ in range(rng.randint(1, 6))]}))
    return cases


## Running both.

def run_python(port_trends, data, scores, ports_json, day):
    """{'shelves', 'warnings'}, {'error'} when the file can't be used, or {'crash'}."""
    with tempfile.TemporaryDirectory() as tmp:
        shelves_file = Path(tmp) / 'discover_shelves.json'
        shelves_file.write_text(json.dumps(data))
        port_trends.SHELVES_FILE = shelves_file

        stderr = io.StringIO()
        try:
            with contextlib.redirect_stderr(stderr):
                shelves = port_trends.build_shelves(scores, ports_json, datetime.date.fromisoformat(day))
        except port_trends.ShelfError as err:
            return {'error': str(err)}
        except Exception as err:  # noqa: BLE001 - port_trends.py stopping on a shelf is what we're looking for
            return {'crash': f"{type(err).__name__}: {err}"}

    return {'shelves': json.loads(json.dumps(shelves)), 'warnings': stderr.getvalue().splitlines()}


NODE_RUNNER = r"""
const shelves = require(process.argv[1]);
const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const out = input.runs.map(run => {
  try {
    const result = shelves.buildShelves(run.data, input.scores, input.ports_json, run.day);
    return { shelves: result.shelves, warnings: result.warnings };
  } catch (err) {
    if (err instanceof shelves.ShelfError) return { error: err.message };
    return { crash: String(err && err.stack || err) };
  }
});
process.stdout.write(JSON.stringify(out));
"""


def run_js(runs, scores, ports_json):
    result = subprocess.run(
        ['node', '-e', NODE_RUNNER, str(JS_FILE)],
        input=json.dumps({'runs': runs, 'scores': scores, 'ports_json': ports_json}),
        capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(f"node failed: {result.stderr}")
    return json.loads(result.stdout)


def normalise(result):
    """Python words its own TypeErrors; only that part of a warning may differ."""
    if 'warnings' in result:
        result = dict(result, warnings=[re.sub(r"(can't check .*?\]): .*", r'\1: ...', line) for line in result['warnings']])
    if 'error' in result and result['error'].startswith('discover_shelves.json: ') and 'attribute' in result['error']:
        result = dict(result, error='discover_shelves.json: not an object')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('port_trends', nargs='?', type=Path, default=DEFAULT_PORT_TRENDS,
                        help="PortMaster-Info's tools/port_trends.py")
    parser.add_argument('--cases', type=int, default=600, help="how many random shelves files (default 600)")
    args = parser.parse_args()

    if not args.port_trends.is_file():
        print(f"No port_trends.py at {args.port_trends}: give its path.", file=sys.stderr)
        return 2

    port_trends = load_port_trends(args.port_trends)
    if not hasattr(port_trends, 'build_shelf'):
        print(f"{args.port_trends} has no build_shelf(): it predates discover_shelves.json.", file=sys.stderr)
        return 2

    ports_json, scores = sample_data()
    port_names = sorted(ports_json['ports'])
    cases = written_cases(port_names, args.port_trends.resolve().parent.parent) + random_cases(args.cases, port_names)

    runs, python_results = [], []
    for label, data in cases:
        for day in DAYS:
            runs.append({'label': label, 'day': day, 'data': data})
            python_results.append(run_python(port_trends, data, scores, ports_json, day))

    js_results = run_js([{'day': run['day'], 'data': run['data']} for run in runs], scores, ports_json)

    failures, crashes, compared, published = [], [], 0, 0
    for run, py, js in zip(runs, python_results, js_results):
        if 'crash' in py:
            crashes.append((run, py['crash']))
            continue
        compared += 1
        published += len(py.get('shelves', []))
        if normalise(py) != normalise(js):
            failures.append((run, py, js))

    labels = {run['label'] for run, _ in crashes}
    for label in sorted(labels):
        run, crash = next((run, crash) for run, crash in crashes if run['label'] == label)
        print(f"port_trends.py stops on {label}: {crash}\n  {json.dumps(run['data'])[:300]}")

    for run, py, js in failures[:10]:
        print(f"\nDIFFERENT: {run['label']} on {run['day']}\n  shelves: {json.dumps(run['data'])[:400]}")
        print(f"  python: {json.dumps(py)[:600]}\n  js:     {json.dumps(js)[:600]}")

    print(f"\n{compared} runs compared ({len(cases)} shelves files x {len(DAYS)} days, {published} shelves made), "
          f"{len(failures)} different, {len(crashes)} where port_trends.py stops ({len(labels)} files).")
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
