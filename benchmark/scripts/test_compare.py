import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
from xml.etree import ElementTree

from compare import check_postgres, deployment, matching_fixtures, summarize
from fixture import COUNTS
from launch import check_port, verify_listener
from report import chart, render


class ReleaseComparisonTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_deployment_excludes_unrelated_build_outputs(self):
        jar = self.root / 'clinic.jar'
        jar.write_bytes(b'app')
        (self.root / 'extra.jar').touch()
        lib = self.root / 'lib'
        lib.mkdir()
        (lib / 'coilbase-jex-0.5.0-SNAPSHOT.jar').write_bytes(b'lib')
        kind, version, manifest = deployment(jar)
        self.assertEqual((kind, version), ('coilbase', '0.5.0-SNAPSHOT'))
        self.assertEqual(manifest['bytes'], 6)
        (lib / 'coilbase-jex-0.4.0.jar').touch()
        with self.assertRaises(ValueError):
            deployment(jar)

    def fixture(self):
        rows = {name: [dict(id=i+1) for i in range(n)] for name, n in COUNTS.items()}
        rows['owners'][0]['last_name'] = 'Franklin'
        return dict(rows=rows, columns=['id'], constraints=['primary key'], indexes=['by_name'],
                    settings={'server_version': '18.6'}, collation='C.UTF-8')

    @patch.dict('os.environ', PETCLINIC_PERF_PASSWORD='fixture-password')
    @patch('fixture.subprocess.check_output')
    def test_fixture_check(self, psql):
        fixture = self.fixture()
        psql.return_value = json.dumps(fixture)
        url, record = check_postgres('spring', 'petclinic')
        self.assertTrue(url.endswith('/petclinic_spring'))
        self.assertEqual(set(record['tables']), set(COUNTS))
        self.assertNotIn('Franklin', json.dumps(record))
        self.assertNotIn('fixture-password', ' '.join(psql.call_args.args[0]))
        self.assertEqual(matching_fixtures('petclinic'), record)
        fixture['rows']['owners'].pop()
        psql.return_value = json.dumps(fixture)
        with self.assertRaises(ValueError):
            check_postgres('coilbase', 'petclinic')

    @patch.dict('os.environ', PETCLINIC_PERF_PASSWORD='fixture-password')
    @patch('fixture.subprocess.check_output')
    def test_same_counts_with_different_data_or_schema(self, psql):
        for key in ('rows', 'columns', 'constraints', 'indexes', 'settings', 'collation'):
            changed = self.fixture()
            if key == 'rows':
                changed[key]['vet_specialties'][0]['specialty_id'] = 2
            else:
                changed[key] = 'different'
            psql.side_effect = [json.dumps(self.fixture()), json.dumps(changed)]
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'differ'):
                matching_fixtures('petclinic')

    @patch('launch.shutil.which', return_value='/usr/bin/lsof')
    @patch('launch.socket.socket')
    def test_occupied_port(self, socket, which):
        socket.return_value.__enter__.return_value.bind.side_effect = OSError('occupied')
        with self.assertRaisesRegex(RuntimeError, '8080 unavailable'):
            check_port(8080)

    @patch('launch.subprocess.run')
    def test_listener_ownership_and_exit_race(self, command):
        process = Mock(pid=42)
        process.poll.return_value = None
        command.return_value = Mock(returncode=0, stdout='42')
        verify_listener(process, 8080)
        for owners in ('', '7', '42\n7'):
            command.return_value.stdout = owners
            with self.assertRaises(RuntimeError):
                verify_listener(process, 8080)
        command.return_value.stdout = '42'
        process.poll.side_effect = [None, 1]
        with self.assertRaises(RuntimeError):
            verify_listener(process, 8080)

    def test_manifest_rejects_modified_cache_and_jar(self):
        for name in ('spring-old', 'spring-current', 'spring-aot', 'coilbase'):
            folder = self.root / name
            (folder / 'lib').mkdir(parents=True)
            (folder / 'lib/dependency.jar').write_bytes(b'dependency')
            jar = 'petclinic-1.0-SNAPSHOT.jar' if name == 'coilbase' else 'spring-petclinic-4.0.0-SNAPSHOT.jar'
            (folder / jar).write_bytes(b'fixture')
        for cache in ('coilbase/app.aot', 'spring-aot/app-absolute.aot'):
            (self.root / cache).write_bytes(b'fixture')
        script = Path(__file__).resolve().parents[1] / 'aot-experiment/verify-deployment.py'
        cmd = [sys.executable, script, self.root, self.root / 'manifest.json']
        subprocess.run(cmd + ['--record'], check=True)
        subprocess.run(cmd, check=True, capture_output=True)
        for name in ('coilbase/app.aot', 'spring-aot/app-absolute.aot', 'spring-old/lib/dependency.jar'):
            path = self.root / name
            original = path.read_bytes()
            path.write_bytes(b'changed')
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            path.write_bytes(original)

    def test_memory_windows_and_incomplete_cycles(self):
        def write(file, *rows):
            (self.root / file).write_text(''.join(json.dumps(r) + '\n' for r in rows))
        write('phases.json', {'workload.jsonl': {'start_ns': 2}, 'quiet': {'start_ns': 3, 'end_ns': 4}})
        write('memory.jsonl', *[dict(monotonic_ns=i, app_rss_kib=i * 1024) for i in range(1, 5)])
        write('readiness.json', dict(elapsed_ms=100))
        write('exit.json', dict(returncode=143))
        rows = [dict(path=f'/{i}', cycle=1, status=200, error=None, bytes=5, elapsed_ms=1) for i in range(8)]
        write('warmup.jsonl', *rows)
        write('workload.jsonl', *rows)
        result = summarize(self.root, 1)
        self.assertEqual(result['quiet_mib'], 3.5)
        self.assertEqual(result['workload_and_quiet_mib'], 3)
        for invalid in (rows[:-1], rows[:-1] + rows[:1], [dict(rows[0], status=500)] + rows[1:]):
            write('workload.jsonl', *invalid)
            with self.assertRaises(ValueError):
                summarize(self.root, 1)

    def test_duplicate_round(self):
        row = dict(deployment='spring', round=1, paths={str(i): {} for i in range(8)})
        with self.assertRaisesRegex(ValueError, 'duplicate round'):
            render(dict(rounds=2, deployments={'spring': {}}, runs=[row, row]))

    def test_chart_uses_launch_medians_and_deployment_size(self):
        name = 'coilbase-0.5.0'
        info = {
            'deployments': {name: {'bytes': 2**20}},
            'runs': [
                {'deployment': name, 'owner_ms': ready, 'quiet_mib': rss}
                for ready, rss in [(140, 96), (100, 90), (900, 200)]
            ],
        }
        svg = ElementTree.fromstring(chart(info))
        labels = [element.text for element in svg.iter('{http://www.w3.org/2000/svg}text')]
        self.assertIn(name, labels)
        self.assertTrue(any(label.startswith('Lower is better.') for label in labels))
        for value in ('140.00', '96.00', '1.00'):
            self.assertIn(value, labels)


if __name__ == '__main__':
    unittest.main()
