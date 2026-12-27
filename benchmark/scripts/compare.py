#!/usr/bin/env python3
"""Run matched PetClinic deployments in rotating order and prepare reviewable results."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import socket
from statistics import median
import subprocess
import sys
import tempfile

from fixture import postgres_fixture

PROTOCOL = 'petclinic-http-v1'
HERE = Path(__file__).resolve().parent
FIXTURES = HERE.parents[1] / 'src/test/resources'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def deployment(jar):
    jar = jar.resolve(strict=True)
    libs = sorted((jar.parent / 'lib').glob('*.jar'))
    versions = [re.fullmatch(r'(coilbase-jex|spring-boot)-([0-9][\w.+-]*)\.jar', f.name) for f in libs]
    matches = [m.groups() for m in versions if m]
    if len(matches) != 1:
        raise ValueError(f'Expected one CoilBase Jex or Spring Boot library beside {jar} in lib/')
    artifact, version = matches[0]
    kind = 'spring' if artifact == 'spring-boot' else 'coilbase'
    files = [jar, *libs]
    return kind, version, dict(bytes=sum(f.stat().st_size for f in files),
                               sha256={str(f.relative_to(jar.parent)): digest(f) for f in files})


def h2(jar, directory):
    driver, = (jar.parent / 'lib').glob('h2-*.jar')
    url = 'jdbc:h2:file:' + str(Path(directory).resolve() / 'clinic')
    for script in ('schema.sql', 'data.sql'):
        subprocess.run(['java', '-cp', driver, 'org.h2.tools.RunScript', '-url', url,
                        '-user', 'sa', '-script', FIXTURES / script], check=True)
    return url


def check_postgres(kind, user):
    db = 'petclinic_spring' if kind == 'spring' else 'petclinic_coil'
    fingerprint = postgres_fixture(db, user, os.environ['PETCLINIC_PERF_PASSWORD'])
    return 'jdbc:postgresql://127.0.0.1:5432/' + db, fingerprint


def matching_fixtures(user):
    reference = check_postgres('spring', user)[1]
    if check_postgres('coilbase', user)[1] != reference:
        raise ValueError('PostgreSQL fixtures, schema or settings differ')
    return reference


def summarize(folder, cycles):
    def read(name):
        return json.loads((folder / name).read_text())

    def rows(name):
        return [json.loads(line) for line in (folder / name).read_text().splitlines()]

    phases = read('phases.json')
    sample = [r for r in rows('memory.jsonl')
              if phases['workload.jsonl']['start_ns'] <= r['monotonic_ns'] <= phases['quiet']['end_ns']]
    quiet = [r for r in sample if r['monotonic_ns'] >= phases['quiet']['start_ns']]
    if not quiet or any(r.get('error') or not r['app_rss_kib'] for r in sample):
        raise ValueError(f'Incomplete memory data in {folder}')
    if read('exit.json')['returncode'] not in (0, 143, -15):
        raise ValueError(f'Unexpected shutdown in {folder}')
    warmup = rows('warmup.jsonl')
    data = rows('workload.jsonl')
    paths = [r['path'] for r in warmup]
    expected = Counter((i, path) for i in range(1, cycles + 1) for path in paths)
    if (len(set(paths)) != 8 or len(paths) != 8 or
            Counter((r['cycle'], r['path']) for r in data) != expected or
            any(r['status'] != 200 or r['error'] or not r['bytes'] for r in warmup + data)):
        raise ValueError(f'Failed or incomplete workload in {folder}')
    result = dict(owner_ms=read('readiness.json')['elapsed_ms'],
                  quiet_mib=median(r['app_rss_kib'] for r in quiet) / 1024,
                  workload_and_quiet_mib=median(r['app_rss_kib'] for r in sample) / 1024,
                  quiet_samples=len(quiet), paths={})
    for path in paths:
        group = [r for r in data if r['path'] == path]
        result['paths'][path] = dict(median_ms=median(r['elapsed_ms'] for r in group),
                                     response_bytes=sorted({r['bytes'] for r in group}))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='new private results directory')
    parser.add_argument('jars', nargs='+', type=Path, help='thin or extracted application JARs with sibling lib/')
    parser.add_argument('--postgres', action='store_true', help='use prepared local PostgreSQL fixtures')
    parser.add_argument('--user', default='petclinic')
    parser.add_argument('--rounds', type=int, default=3)
    parser.add_argument('--cycles', type=int, default=20)
    parser.add_argument('--quiet-seconds', type=int, default=10)
    a = parser.parse_args()
    if min(a.rounds, a.cycles) < 1 or a.quiet_seconds < 2:
        parser.error('use positive rounds and cycles and at least two quiet seconds')
    if a.postgres and not os.environ.get('PETCLINIC_PERF_PASSWORD'):
        parser.error('set PETCLINIC_PERF_PASSWORD')
    variants = {}
    artifacts = {}
    for jar in a.jars:
        kind, version, manifest = deployment(jar)
        name = kind + '-' + version
        if name in variants:
            parser.error('duplicate deployment ' + name)
        variants[name] = (kind, jar.resolve())
        artifacts[name] = manifest
    if {v[0] for v in variants.values()} != {'spring', 'coilbase'}:
        parser.error('supply both Spring and CoilBase deployments')
    if a.output.exists():
        parser.error('choose a new output directory')
    a.output.mkdir(parents=True, exist_ok=False)
    info = dict(protocol=PROTOCOL, jvm_flags=['-Xms64m', '-Xmx256m', '-XX:+UseSerialGC', '-Xlog:gc'],
                started=datetime.now(timezone.utc).isoformat(), system=platform.system(),
                os_version=platform.mac_ver()[0] or platform.release(), arch=platform.machine(),
                java=subprocess.check_output(['java', '-version'], stderr=subprocess.STDOUT, text=True).splitlines()[0],
                database='PostgreSQL' if a.postgres else 'H2', rounds=a.rounds, cycles=a.cycles,
                quiet_seconds=a.quiet_seconds, deployments=artifacts, runs=[],
                scripts={f: digest(HERE / f) for f in ('compare.py', 'run.py', 'workload.py', 'report.py', 'fixture.py', 'launch.py')})
    if a.postgres:
        info['fixtures'] = matching_fixtures(a.user)
    else:
        info['fixtures'] = {f: digest(FIXTURES / f) for f in ('schema.sql', 'data.sql')}
    names = list(variants)
    for i in range(a.rounds):
        offset = i % len(names)
        for name in names[offset:] + names[:offset]:
            kind, jar = variants[name]
            folder = a.output / f'r{i+1}-{name}'
            print(folder.name, flush=True)
            with tempfile.TemporaryDirectory() as tmp:
                env = os.environ.copy()
                if a.postgres:
                    url, fingerprint = check_postgres(kind, a.user)
                    if info['fixtures'] != fingerprint:
                        raise ValueError('PostgreSQL fixture changed before launch')
                else:
                    url = h2(jar, tmp)
                    env['PETCLINIC_PERF_PASSWORD'] = ''
                with socket.socket() as sock:
                    sock.bind(('127.0.0.1', 0))
                    port = sock.getsockname()[1]
                subprocess.run([sys.executable, HERE / 'run.py', kind, jar, url, folder,
                                '--user', a.user if a.postgres else 'sa', '--port', str(port),
                                '--cycles', str(a.cycles), '--quiet-seconds', str(a.quiet_seconds),
                                '--serial-gc', '--ready-path', '/owners/1', '--ready-contains', 'Franklin'],
                               env=env, check=True)
                if a.postgres and check_postgres(kind, a.user)[1] != fingerprint:
                    raise ValueError('PostgreSQL fixture changed during measurement')
            info['runs'].append(dict(round=i+1, deployment=name, **summarize(folder, a.cycles)))
    if a.postgres and matching_fixtures(a.user) != info['fixtures']:
        raise ValueError('PostgreSQL fixture changed during suite')
    for name, (_, jar) in variants.items():
        if deployment(jar)[2] != artifacts[name]:
            raise ValueError('Deployment changed during measurement: ' + name)
    for filename, expected in info['scripts'].items():
        if digest(HERE / filename) != expected:
            raise ValueError('Script changed during measurement: ' + filename)
    review = a.output / 'review'
    review.mkdir()
    (review / 'results.json').write_text(json.dumps(info, indent=2) + '\n')
    subprocess.run([sys.executable, HERE / 'report.py', review / 'results.json'], check=True)


if __name__ == '__main__':
    main()
