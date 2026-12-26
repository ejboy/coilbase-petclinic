#!/usr/bin/env python3
"""Render a version comparison from the numeric record without starting applications."""
import json
from pathlib import Path
from statistics import median
import sys


def render(info):
    builds = info['deployments']
    rounds = info['rounds']
    runs = info['runs']
    if not runs or len(runs) != rounds * len(builds):
        raise ValueError('Incomplete comparison')
    paths = list(runs[0]['paths'])
    if len(paths) != 8 or any(set(r['paths']) != set(paths) for r in runs):
        raise ValueError('Inconsistent workloads')
    groups = {name: [r for r in runs if r['deployment'] == name] for name in builds}
    for group in groups.values():
        if sorted(r['round'] for r in group) != list(range(1, rounds + 1)):
            raise ValueError('Missing or duplicate round')

    def span(values):
        return f'{median(values):.2f} ({min(values):.2f}–{max(values):.2f})'

    db = info['database']
    label = 'Local H2 pilot' if db == 'H2' else 'PostgreSQL comparison'
    lines = [f"# PetClinic {label} • {info['started'][:10]}", '',
             f"Protocol `{info.get('protocol', 'unversioned')}`", '',
             f"{info['system']} {info['os_version']} {info['arch']}, {info['java']}, Serial GC, 64–256 MiB heap.",
             f"Launch order rotates across rounds ({rounds} total). Each launch runs one warmup cycle and {info['cycles']} measured cycles, "
             f"followed by {info['quiet_seconds']} quiet seconds. Each cycle reads eight paths sequentially.",
             '', 'Values show the median and range across launches. Readiness ends at the first complete '
             'owner 1 response containing Franklin. RSS uses the median of one-second samples per launch. '
             'Deployment size counts the application and library JARs.', '',
             '| Deployment | Owner ready (ms) | Quiet RSS (MiB) | Workload + quiet RSS (MiB) | Bytes |',
             '| --- | ---: | ---: | ---: | ---: |']
    for name, group in groups.items():
        cells = [span([r[key] for r in group]) for key in ('owner_ms','quiet_mib','workload_and_quiet_mib')]
        lines.append(f"| {name} | " + ' | '.join(cells) + f" | {builds[name]['bytes']:,} |")
    lines += ['', '## Per-path latency', '', 'Each launch contributes its median in milliseconds.', '',
              '| Path | ' + ' | '.join(groups) + ' |', '| --- |' + ' ---: |' * len(groups)]
    for path in paths:
        cells = [span([r['paths'][path]['median_ms'] for r in group]) for group in groups.values()]
        lines.append(f'| `{path}` | ' + ' | '.join(cells) + ' |')
    lines += ['', 'See [the run record](results.json) for versions, hashes, launch order, response sizes and individual measurements.',
              'These are whole-application observations. Compare runs with the same host, fixtures and workload.']
    if db == 'H2' or rounds < 3 or info['cycles'] < 20 or info['quiet_seconds'] < 10:
        lines += ['', '**Exploratory run.** Keep this separate from the release PostgreSQL series.']
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    source = Path(sys.argv[1])
    output = source.with_name('README.md')
    report = render(json.loads(source.read_text()))
    with output.open('x') as f:
        f.write(report)
    print(f'Review {output} and {source} before publication.')
