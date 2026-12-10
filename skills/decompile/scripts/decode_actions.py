"""Select and execute physical disassembly actions against a pinned binary image.

The observation is evidence of decoding, never a reconstruction grade or mission verdict.
Capstone is an optional runtime dependency for this command; other Decompile helpers stay
standard-library-only unless their own contracts say otherwise.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import uuid


FORMAT = 'disasm-decode-inventory-v1'
MODES = {'x86-16', 'x86-32', 'x86-64', 'arm', 'thumb', 'arm64',
         'mips32le', 'mips32be'}
MAX_RANGE_BYTES = 65536


class DecodeError(ValueError):
    pass


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def inside(project: Path, value: str, *, exists: bool = True) -> Path:
    if not isinstance(value, str) or not value or Path(value).is_absolute() or '..' in Path(value).parts:
        raise DecodeError('path must be project-relative')
    project = project.resolve(strict=True)
    path = (project / value).resolve(strict=exists)
    if not path.is_relative_to(project) or path.is_relative_to(project / '.harness'):
        raise DecodeError('path leaves the project or enters harness state')
    if exists and not path.is_file():
        raise DecodeError('input file is missing')
    return path


def load(project: Path, inventory_name: str) -> tuple[dict, Path]:
    inventory = json.loads(inside(project, inventory_name).read_text(encoding='utf-8'))
    if not isinstance(inventory, dict) or set(inventory) != {'format', 'target', 'ranges'} or inventory['format'] != FORMAT:
        raise DecodeError('unsupported inventory schema')
    target = inventory['target']
    if not isinstance(target, dict) or not {'path', 'sha256'} <= set(target) or set(target) - {'path', 'sha256', 'parent'}:
        raise DecodeError('target needs path and SHA-256')
    image_path = inside(project, target['path'])
    if sha_file(image_path) != target['sha256']:
        raise DecodeError('target SHA-256 differs from inventory')
    if 'parent' in target:
        parent = target['parent']
        if not isinstance(parent, dict) or set(parent) != {'path', 'sha256', 'offset', 'size', 'extractor', 'version'}:
            raise DecodeError('parent chain must name source and extraction recipe')
        outer = inside(project, parent['path'])
        if sha_file(outer) != parent['sha256'] or any(type(parent[k]) is not int or parent[k] < 0 for k in ('offset', 'size')) or not parent['extractor'] or not parent['version']:
            raise DecodeError('parent identity or extraction recipe invalid')
        if parent['extractor'] != 'identity-slice' or parent['size'] != image_path.stat().st_size:
            raise DecodeError('only verified identity-slice parent extraction is supported')
        with outer.open('rb') as source, image_path.open('rb') as child:
            source.seek(parent['offset'])
            for chunk in iter(lambda: child.read(1024 * 1024), b''):
                if source.read(len(chunk)) != chunk:
                    raise DecodeError('child bytes do not match declared parent slice')
    ranges = inventory['ranges']
    if not isinstance(ranges, list) or not ranges:
        raise DecodeError('at least one physical range is required')
    ids = set()
    for row in ranges:
        if (not isinstance(row, dict) or not {'id', 'offset', 'size', 'address', 'state'} <= set(row) or
                set(row) - {'id', 'offset', 'size', 'address', 'state', 'mode', 'blocker', 'probe_modes', 'word_size', 'endianness'}):
            raise DecodeError('invalid range fields')
        if (not isinstance(row['id'], str) or not re.fullmatch(r'[A-Za-z0-9_.-]{1,80}', row['id']) or row['id'] in ids or
                any(type(row[k]) is not int or row[k] < 0 for k in ('offset', 'size', 'address')) or
                row['size'] == 0 or row['size'] > MAX_RANGE_BYTES or
                row['offset'] + row['size'] > image_path.stat().st_size):
            raise DecodeError('range identity, offset, size or address invalid')
        ids.add(row['id'])
        if row['state'] not in ('ready', 'needs_prerequisite', 'external_dependency'):
            raise DecodeError('invalid range state')
        if row['state'] == 'ready' and row.get('mode') not in MODES:
            raise DecodeError('ready range needs supported ISA mode')
        if row['state'] == 'needs_prerequisite':
            if row.get('blocker') not in ('mode_unknown', 'jump_table', 'tool_gap'):
                raise DecodeError('prerequisite needs a concrete blocker')
            if row['blocker'] == 'mode_unknown' and (not isinstance(row.get('probe_modes'), list) or
                    not row['probe_modes'] or any(mode not in MODES for mode in row['probe_modes'])):
                raise DecodeError('mode probe needs candidate ISA modes')
            if row['blocker'] == 'jump_table' and (row.get('word_size') not in (1, 2, 4, 8) or
                    row.get('endianness') not in ('little', 'big')):
                raise DecodeError('jump table needs word size and byte order')
    return inventory, image_path


def action(row: dict) -> str | None:
    if row['state'] == 'ready':
        return 'decode'
    if row['state'] == 'needs_prerequisite':
        return {'mode_unknown': 'probe-mode', 'jump_table': 'inspect-table',
                'tool_gap': 'tool-diagnostic'}[row['blocker']]
    return None


def select(inventory: dict) -> dict | None:
    available = [row for row in inventory['ranges'] if action(row)]
    available.sort(key=lambda row: (0 if row['state'] == 'ready' else 1, row['offset'], row['id']))
    return available[0] if available else None


def decoder(mode: str):
    try:
        import capstone
    except ImportError as error:
        raise DecodeError('Capstone is unavailable; install the declared decode dependency') from error
    pair = {
        'x86-16': (capstone.CS_ARCH_X86, capstone.CS_MODE_16),
        'x86-32': (capstone.CS_ARCH_X86, capstone.CS_MODE_32),
        'x86-64': (capstone.CS_ARCH_X86, capstone.CS_MODE_64),
        'arm': (capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM),
        'thumb': (capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB),
        'arm64': (capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM),
        'mips32le': (capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32 | capstone.CS_MODE_LITTLE_ENDIAN),
        'mips32be': (capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32 | capstone.CS_MODE_BIG_ENDIAN),
    }[mode]
    engine = capstone.Cs(*pair)
    engine.skipdata = False
    return capstone.__version__, engine


def decode(raw: bytes, address: int, mode: str) -> dict:
    version, engine = decoder(mode)
    instructions = [{'address': ins.address, 'size': ins.size, 'bytes': ins.bytes.hex(),
                     'mnemonic': ins.mnemonic, 'op_str': ins.op_str}
                    for ins in engine.disasm(raw, address)]
    covered = sum(ins['size'] for ins in instructions)
    return {'backend': 'capstone', 'backend_version': version, 'mode': mode,
            'instructions': instructions, 'covered_bytes': covered,
            'total_bytes': len(raw), 'unknown_bytes': len(raw) - covered,
            'complete': bool(instructions) and covered == len(raw)}


def observe(project: Path, inventory_name: str, identifier: str | None = None) -> dict:
    inventory, image = load(project, inventory_name)
    row = next((r for r in inventory['ranges'] if r['id'] == identifier), None) if identifier else select(inventory)
    if row is None or action(row) is None:
        raise DecodeError('no executable decode or prerequisite action is ready')
    with image.open('rb') as stream:
        stream.seek(row['offset'])
        raw = stream.read(row['size'])
    if len(raw) != row['size'] or sha_file(image) != inventory['target']['sha256']:
        raise DecodeError('target changed during range read')
    kind = action(row)
    result = {'format': 'disasm-decode-observation-v1', 'run_id': str(uuid.uuid4()),
              'action': kind, 'unit': row['id'], 'target_sha256': inventory['target']['sha256'],
              'target_path': inventory['target']['path'], 'parent': inventory['target'].get('parent'),
              'offset': row['offset'], 'address': row['address'], 'size': row['size'],
              'bytes_sha256': sha(raw), 'raw_bytes': raw.hex(),
              'semantic_truth_verified': False, 'promotion_authorized': False}
    if kind == 'decode':
        result['decode'] = decode(raw, row['address'], row['mode'])
        result['status'] = 'decoded' if result['decode']['complete'] else 'partial'
    elif kind == 'probe-mode':
        result['candidates'] = [decode(raw, row['address'], mode) for mode in row['probe_modes']]
        result['status'] = 'prerequisite_observed'
        result['mode_selected'] = None
    elif kind == 'inspect-table':
        width = row['word_size']
        result['values'] = [int.from_bytes(raw[i:i + width], row['endianness'])
                            for i in range(0, len(raw) - (len(raw) % width), width)]
        result['trailing_bytes'] = len(raw) % width
        result['status'] = 'prerequisite_observed'
        result['targets_verified'] = False
    else:
        result['status'] = 'prerequisite_observed'
        found = importlib.util.find_spec('capstone') is not None
        result['diagnostic'] = {'capstone_available': found, 'python': sys.version.split()[0],
                                'next': 'Resolve tool availability or choose another approved backend'}
    return result


def write_new(project: Path, name: str, payload: dict) -> Path:
    path = inside(project, name, exists=False)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise DecodeError('observation path already exists; preserve prior evidence')
    text = json.dumps(payload, indent=2, ensure_ascii=False) + '\n'
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(text)
        stream.flush()
        os.fsync(stream.fileno())
    return path


def runner_prefix(project: Path, inventory_name: str) -> list[str]:
    return [sys.executable, str(Path(__file__).resolve()), '--project', str(project),
            'run', '--inventory', inventory_name]


def policy(project: Path, inventory_name: str, max_wakes: int) -> dict:
    inventory, _ = load(project, inventory_name)
    script = Path(__file__).resolve()
    return {'domain': 'decompile', 'target_sha256': inventory['target']['sha256'],
            'max_wakes': max_wakes, 'runners': [{'id': 'capstone-decode',
                'argv_prefix': runner_prefix(project, inventory_name),
                'effect': 'workspace-reversible', 'max_seconds': 120,
                'file': str(script), 'sha256': sha(script.read_bytes())}]}


def unit(project: Path, inventory_name: str, identifier: str, output: str) -> dict:
    inventory, _ = load(project, inventory_name)
    row = next((r for r in inventory['ranges'] if r['id'] == identifier), None)
    if row is None or action(row) is None:
        raise DecodeError('unit has no executable action')
    inside(project, output, exists=False)
    return {'id': f"{inventory['target']['sha256'][:12]}:{identifier}:{sha(inside(project, inventory_name).read_bytes())[:8]}",
            'kind': 'primary' if row['state'] == 'ready' else 'prerequisite',
            'runner': 'capstone-decode', 'argv': runner_prefix(project, inventory_name) +
            ['--id', identifier, '--output', output],
            'inputs': [inventory_name, inventory['target']['path']], 'outputs': [output],
            'fingerprint_inputs': [inventory['target']['path']],
            'subject': {'domain': 'decompile', 'target_sha256': inventory['target']['sha256'],
                        'range_id': identifier, 'offset': row['offset'], 'size': row['size'],
                        'method': {'action': action(row), 'mode': row.get('mode'),
                                   'probe_modes': row.get('probe_modes'),
                                   'word_size': row.get('word_size'),
                                   'endianness': row.get('endianness')}}}


def one_wake(project: Path, inventory_name: str, harness_script: Path, output_dir: str) -> dict:
    """Register the current physical actions, then execute exactly one approved wake."""
    inventory, _ = load(project, inventory_name)
    if not harness_script.is_file():
        raise DecodeError('harness script is missing')
    def call(command: str, input_name: str | None = None) -> dict:
        argv = [sys.executable, str(harness_script), '--project', str(project), command]
        if input_name:
            argv += ['--input', input_name]
        completed = subprocess.run(argv, cwd=project, capture_output=True, text=True, timeout=180)
        try:
            response = json.loads(completed.stdout)
        except json.JSONDecodeError as error:
            raise DecodeError('harness did not return JSON: ' + completed.stderr[:300]) from error
        if completed.returncode or not response.get('ok'):
            if command == 'wake-register' and response.get('code') == 'WAKE_BLIND_RETRY':
                return {'duplicate_method': True}
            raise DecodeError('harness refused ' + command + ' [' + str(response.get('code')) +
                              ']: ' + str(response.get('detail', response)))
        return response['result']
    status = call('wake-status')
    known = {row['id'] for row in status['units']}
    inventory_hash = sha(inside(project, inventory_name).read_bytes())[:8]
    actions = sorted((row for row in inventory['ranges'] if action(row)),
                     key=lambda row: (row['state'] != 'ready', row['offset'], row['id']))
    if not actions:
        raise DecodeError('no executable physical action; add a concrete authorized prerequisite')
    for row in actions:
        output = str(Path(output_dir) / (inventory_hash + '-' + row['id'] + '.json'))
        entry = unit(project, inventory_name, row['id'], output)
        if entry['id'] in known:
            continue
        request_name = str(Path(output_dir) / ('register-' + inventory_hash + '-' + row['id'] + '.json'))
        write_new(project, request_name, entry)
        call('wake-register', request_name)
    return call('wake-execute')


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, required=True)
    sub = parser.add_subparsers(dest='command', required=True)
    for name in ('plan', 'run', 'unit', 'policy', 'wake'):
        cmd = sub.add_parser(name)
        cmd.add_argument('--inventory', required=True)
        if name in ('run', 'unit'):
            cmd.add_argument('--id', required=True)
            cmd.add_argument('--output', required=True)
        if name == 'policy':
            cmd.add_argument('--max-wakes', type=int, default=100)
        if name == 'wake':
            cmd.add_argument('--harness-script', type=Path, required=True)
            cmd.add_argument('--output-dir', default='analysis/decode-wakes')
    args = parser.parse_args()
    project = args.project.resolve(strict=True)
    try:
        if args.command == 'plan':
            inventory, _ = load(project, args.inventory)
            row = select(inventory)
            result = {'selected': row['id'] if row else None, 'action': action(row) if row else None,
                      'ready': [r['id'] for r in inventory['ranges'] if r['state'] == 'ready'],
                      'executed': False}
        elif args.command == 'policy':
            if args.max_wakes <= 0:
                raise DecodeError('max_wakes must be positive')
            result = policy(project, args.inventory, args.max_wakes)
        elif args.command == 'unit':
            result = unit(project, args.inventory, args.id, args.output)
        elif args.command == 'wake':
            result = one_wake(project, args.inventory, args.harness_script.resolve(), args.output_dir)
        else:
            result = observe(project, args.inventory, args.id)
            saved = write_new(project, args.output, result)
            result = {'action': result['action'], 'status': result['status'], 'unit': result['unit'],
                      'observation': str(saved), 'sha256': sha(saved.read_bytes()),
                      'semantic_truth_verified': False}
        print(json.dumps({'ok': True, 'result': result}, ensure_ascii=False))
        return 3 if args.command == 'run' and result['status'] == 'partial' else 0
    except (DecodeError, OSError, ValueError, KeyError, TypeError) as error:
        print(json.dumps({'ok': False, 'error': str(error)}, ensure_ascii=False))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
