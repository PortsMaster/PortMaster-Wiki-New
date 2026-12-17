#!/usr/bin/env python3
"""
Checks that the Games page's Discover rows (discover_shelf_rows in main.py) match what PortMaster shows on a device
in "All" mode, as docs/javascripts/discover-shelves.js's deviceShelves() works it out: the same shelves shown, with
the same ports in the same order. Runs both on the port_trends.json and ports.json files in docs/assets/json, and on
random sample data (fixed seeds) with shelves of every kind.

    .venv/bin/python tests/games_shelves_test.py

Needs node, and main.py's packages (the venv). Exits 0 when they agree, 1 when they don't.
"""

import importlib.util
import json
import random
import subprocess
import sys

from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import discover_shelves_test as shared  # noqa: E402

ROOT = shared.ROOT
JSON_DIR = ROOT / 'docs' / 'assets' / 'json'

JS_RUNNER = r"""
const DS = require(process.argv[1]);
const runs = JSON.parse(require('fs').readFileSync(0, 'utf8'));
console.log(JSON.stringify(runs.map(run =>
  DS.deviceShelves(run.shelves, run.scores, run.ports, 'all').filter(r => r.shown).map(r => [r.shelf.id, r.ports]))));
"""


def load_main():
    spec = importlib.util.spec_from_file_location('wiki_main', ROOT / 'main.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def site_run():
    ports = json.loads((JSON_DIR / 'ports.json').read_text(encoding='utf-8'))
    mv = JSON_DIR / 'ports-MV.json'
    if mv.exists():
        ports['ports'].update(json.loads(mv.read_text(encoding='utf-8')).get('ports', {}))
    trends = json.loads((JSON_DIR / 'port_trends.json').read_text(encoding='utf-8'))
    return {'name': 'docs/assets/json', 'shelves': trends['shelves'], 'scores': trends['ports'], 'ports': ports}


def random_shelf(rng, number, port_names):
    shelf = {'id': f"shelf{number}", 'name': f"Shelf {number}"}
    filters = rng.sample(shared.GENRES + ['rtr', '!rtr', 'godot', 'mono', 'Cebion', 'STRASSE', 'straße'],
                         rng.choice([0, 0, 1, 1, 2]))
    if filters:
        shelf['filters'] = filters
    if rng.random() < 0.3:
        shelf['ports'] = rng.sample(port_names + ['missing.zip'], rng.randint(0, 25))
    else:
        shelf['field'] = rng.choice(['trend', 'new', 'd7', 'd30', 'total', 'added', 'updated'])
    return shelf


def sample_runs(count=40):
    runs = []
    for seed in range(count):
        ports_json, scores = shared.sample_data(seed=seed)
        rng = random.Random(seed)
        for name, port in ports_json['ports'].items():
            port['source'] = {'date_added': f"2025-{rng.randint(1, 12):02}-{rng.randint(1, 28):02}"}
            if rng.random() < 0.5:
                port['source']['date_updated'] = f"2026-{rng.randint(1, 12):02}-01"
        names = list(ports_json['ports'])
        shelves = [random_shelf(rng, number, names) for number in range(12)]
        runs.append({'name': f"sample {seed}", 'shelves': shelves, 'scores': scores, 'ports': ports_json})
    return runs


def main():
    main_py = load_main()
    runs = [site_run()] + sample_runs()
    js = subprocess.run(['node', '-e', JS_RUNNER, str(shared.JS_FILE)], input=json.dumps(runs),
                        capture_output=True, text=True, check=True)
    js_results = json.loads(js.stdout)

    failures = 0
    for run, expected in zip(runs, js_results):
        got = [[row['id'], row['ports']] for row in
               main_py.discover_shelf_rows(run['shelves'], run['scores'], run['ports']['ports'])]
        if got != expected:
            failures += 1
            print(f"DIFFERENT: {run['name']}\n  main.py: {got}\n  JS:      {expected}")
    print(f"{len(runs) - failures}/{len(runs)} runs agree")
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
