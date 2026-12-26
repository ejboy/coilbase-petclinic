#!/usr/bin/env python3
"""Record or verify the four prepared AOT deployments, including both trained caches."""
import argparse
import hashlib
import json
from pathlib import Path


def inventory(root):
    manifest = {}
    for name in ('spring-old', 'spring-current', 'spring-aot', 'coilbase'):
        directory = root / name
        jar = 'petclinic-1.0-SNAPSHOT.jar' if name == 'coilbase' else 'spring-petclinic-4.0.0-SNAPSHOT.jar'
        required = [jar]
        if name == 'spring-aot':
            required.append('app-absolute.aot')
        if name == 'coilbase':
            required.append('app.aot')
        files = {str(path.relative_to(directory)): hashlib.sha256(path.read_bytes()).hexdigest()
                 for path in directory.rglob('*') if path.is_file() and path.suffix in ('.jar', '.aot')
                 and not path.name.startswith('._')}
        if not all(f in files for f in required) or not any(f.startswith('lib/') and f.endswith('.jar') for f in files):
            raise ValueError(f'Incomplete deployment: {name}')
        manifest[name] = {'sha256': files}
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--record', action='store_true', help='create a new manifest after trusted assembly')
    args = parser.parse_args()
    actual = inventory(args.root)
    if args.record:
        with args.manifest.open('x') as out:
            json.dump(actual, out, indent=2, sort_keys=True)
            out.write('\n')
    else:
        expected = json.loads(args.manifest.read_text())
        if actual != expected:
            raise SystemExit('Deployment differs from the trusted JAR and AOT cache manifest')
        print('Verified four deployments including both AOT caches')
