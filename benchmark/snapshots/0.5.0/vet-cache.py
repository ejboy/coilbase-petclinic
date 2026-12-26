"""Compare two packaged PetClinic builds on disposable H2 fixtures."""
import argparse
import os
from pathlib import Path
import socket
from statistics import median
import subprocess
import tempfile
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[3]
PATHS = {'/vets.html': b'Carter', '/vets.html?page=2': b'Jenkins', '/vets': b'"vetList"'}


def read(base, path, marker):
    start = time.perf_counter_ns()
    with urllib.request.urlopen(base + path, timeout=5) as response:
        body = response.read()
    elapsed = (time.perf_counter_ns() - start) / 1e6
    if response.status != 200 or response.url != base + path or marker not in body:
        raise ValueError(f'Unexpected response for {path}')
    return elapsed


def measure(target, tmp):
    url = 'jdbc:h2:file:' + str(tmp / 'db')
    h2 = next((target / 'lib').glob('h2-*.jar'))
    for script in ('schema.sql', 'data.sql'):
        subprocess.run(['java', '-cp', h2, 'org.h2.tools.RunScript', '-url', url,
                        '-user', '', '-script', ROOT / 'src/test/resources' / script], check=True)
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    base = f'http://127.0.0.1:{port}'
    env = dict(os.environ, PORT=str(port), PETCLINIC_DB=url, PETCLINIC_DB_USER='',
               PETCLINIC_DB_PASSWORD='', PETCLINIC_SECURE_COOKIE='false')
    process = subprocess.Popen(['java', '-Xms64m', '-Xmx256m', '-XX:+UseSerialGC',
                                '-jar', target / 'petclinic-1.0-SNAPSHOT.jar'],
                               env=env, stdout=subprocess.DEVNULL)
    try:
        for _ in range(300):
            if process.poll() is not None:
                raise RuntimeError('PetClinic exited during startup')
            try:
                read(base, '/owners/1', b'Franklin')
                break
            except OSError:
                time.sleep(.1)
        else:
            raise TimeoutError('PetClinic did not start')
        samples = {path: [] for path in PATHS}
        for _ in range(51):
            for path, marker in PATHS.items():
                samples[path].append(read(base, path, marker))
        return samples
    finally:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('uncached_target', type=Path)
    args = parser.parse_args()
    builds = [('off', args.uncached_target), ('on', ROOT / 'target')]
    print('round,cache,path,first_ms,repeat_median_ms')
    for number in range(1, 5):
        for mode, target in builds:
            with tempfile.TemporaryDirectory() as directory:
                for path, times in measure(target, Path(directory)).items():
                    print(f'{number},{mode},{path},{times[0]:.3f},{median(times[1:]):.3f}', flush=True)
        builds.reverse()
