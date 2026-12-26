#!/usr/bin/env python3
"""Train a JDK AOT cache against the disposable PetClinic database."""
import argparse
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from launch import check_port, verify_listener

parser = argparse.ArgumentParser()
parser.add_argument('kind', choices=('spring', 'coilbase'))
parser.add_argument('jar', type=Path)
parser.add_argument('output', type=Path)
args = parser.parse_args()
jar = args.jar.resolve(strict=True)
output = args.output.resolve()
log = output.with_suffix('.training.log')
if output.exists() or log.exists() or output.with_suffix(output.suffix + '.config').exists():
    parser.error('output, training log or configuration exists; use a new output path')
password = os.environ['PETCLINIC_AOT_PASSWORD']
env = os.environ.copy()
url = 'jdbc:postgresql://127.0.0.1:5432/petclinic_aot_training'
command = ['java', '-Xms64m', '-Xmx256m', '-XX:+UseSerialGC', '-Xlog:gc']
if args.kind == 'spring':
    command += ['-XX:AOTMode=record', '-XX:AOTConfiguration=' + str(output),
                '-Dspring.aot.enabled=true', '-jar', str(jar), '--server.address=127.0.0.1', '--server.port=8080',
                '--spring.datasource.url=' + url, '--spring.datasource.username=petclinic_aot',
                '--spring.sql.init.mode=never']
    env['SPRING_DATASOURCE_PASSWORD'] = password
else:
    command += ['-XX:AOTCacheOutput=' + str(output), '-jar', str(jar)]
    env.update(PORT='8080', PETCLINIC_DB=url, PETCLINIC_DB_USER='petclinic_aot',
               PETCLINIC_DB_PASSWORD=password, PETCLINIC_SECURE_COOKIE='false')
check_port(8080)
with log.open('x') as stream:
    start = time.monotonic()
    process = subprocess.Popen(command, cwd=jar.parent, env=env, stdout=stream,
                               stderr=subprocess.STDOUT, start_new_session=True)
    try:
        deadline = time.monotonic() + 90
        while True:
            if process.poll() is not None:
                raise RuntimeError('application exited during training')
            try:
                with urllib.request.urlopen('http://127.0.0.1:8080/', timeout=2) as response:
                    response.read()
                break
            except (OSError, urllib.error.HTTPError):
                if time.monotonic() >= deadline:
                    raise TimeoutError('training startup timed out')
                time.sleep(.1)
        verify_listener(process, 8080)
        if 'Using Serial' not in log.read_text(errors='replace'):
            raise RuntimeError('Expected Serial GC during training')
        for path in ('/owners/1', '/owners/find', '/vets.html', '/vets'):
            with urllib.request.urlopen('http://127.0.0.1:8080' + path, timeout=10) as response:
                response.read()
        if process.poll() is not None:
            raise RuntimeError('JVM exited during training requests')
    finally:
        if process.poll() is None:
            process.terminate()
        try:
            process.wait(timeout=120)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()
            raise RuntimeError('training shutdown timed out; output may be incomplete')
    if process.returncode not in (0, 143):
        raise RuntimeError(f'training exited with status {process.returncode}; output may be incomplete')
    if not output.is_file():
        raise RuntimeError('JVM did not create the training output')
    print(f'{args.kind} training completed in {time.monotonic() - start:.2f} seconds')
