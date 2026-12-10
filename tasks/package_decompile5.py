"""Build a reproducible, manifest-verified standalone Decompile 5.0 skill."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / 'skills/decompile'
REQUIRED = {'SKILL.md', 'scripts/decode_actions.py', 'references/decode-actions.md',
            'requirements-verified.txt', 'tests/test_decode_actions.py'}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def resources():
    files = sorted((p for p in SKILL.rglob('*') if p.is_file() and '__pycache__' not in p.parts and
                    p.suffix not in ('.pyc', '.pyo') and p.name != 'MANIFEST.json'),
                   key=lambda p: p.relative_to(SKILL).as_posix())
    found = {p.relative_to(SKILL).as_posix() for p in files}
    if not REQUIRED <= found or 'version: "5.0.0"' not in (SKILL / 'SKILL.md').read_text(encoding='utf-8'):
        raise ValueError('Decompile 5.0 required resource or metadata missing')
    for path in files:
        if path.is_symlink() or not path.resolve().is_relative_to(SKILL.resolve()):
            raise ValueError('Unsafe skill resource: ' + str(path))
        normalized = path.read_bytes().decode('utf-8').replace('\r\n', '\n').encode('utf-8')
        if normalized != path.read_bytes():
            path.write_bytes(normalized)
    return files


def build(output):
    files = resources()
    entries = [{'path': p.relative_to(SKILL).as_posix(), 'bytes': p.stat().st_size,
                'sha256': sha(p.read_bytes())} for p in files]
    manifest = {'version': '5.0.0', 'files': entries, 'manifest_excludes_itself': True}
    manifest_bytes = (json.dumps(manifest, indent=2) + '\n').encode('utf-8')
    (SKILL / 'MANIFEST.json').write_bytes(manifest_bytes)
    if output is None:
        return {'validated': True, 'files': len(files), 'manifest_sha256': sha(manifest_bytes)}
    if output.exists():
        raise ValueError('Choose an absent output directory')
    output.mkdir(parents=True)
    archive = output / 'decompile-5.0.0.zip'
    members = [(row['path'], (SKILL / row['path']).read_bytes()) for row in entries]
    members.append(('MANIFEST.json', manifest_bytes))
    with zipfile.ZipFile(archive, 'w') as package:
        for name, data in members:
            info = zipfile.ZipInfo('decompile/' + name, (2026, 12, 10, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            package.writestr(info, data)
    with zipfile.ZipFile(archive) as package:
        expected = {'decompile/' + row['path'] for row in entries} | {'decompile/MANIFEST.json'}
        if set(package.namelist()) != expected:
            raise ValueError('Archive differs from manifest')
        for row in entries:
            if sha(package.read('decompile/' + row['path'])) != row['sha256']:
                raise ValueError('Archive content differs: ' + row['path'])
    receipt = {'archive': archive.name, 'sha256': sha(archive.read_bytes()),
               'files': len(files), 'manifest_sha256': sha(manifest_bytes),
               'verified': True, 'published': False}
    (output / 'PACKAGE_RECEIPT.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
    (output / 'SHA256SUMS.txt').write_text(receipt['sha256'] + '  ' + archive.name + '\n', encoding='utf-8')
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.output.resolve() if args.output else None)))


if __name__ == '__main__':
    main()
