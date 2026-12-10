import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/decode_actions.py'
spec = importlib.util.spec_from_file_location('decode_actions', SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class DecodeActionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='decode-actions-')
        self.project = Path(self.temp.name)
        self.image = self.project / 'firmware.bin'
        self.image.write_bytes(b'\x90\xc3\x00\xbf\x70\x47\x10\x00\x00\x00')
        self.inventory = self.project / 'inventory.json'
        self.payload = {'format': module.FORMAT,
                        'target': {'path': 'firmware.bin', 'sha256': module.sha_file(self.image)},
                        'ranges': [
                            {'id': 'x86', 'offset': 0, 'size': 2, 'address': 0x1000,
                             'state': 'ready', 'mode': 'x86-64'},
                            {'id': 'thumb', 'offset': 2, 'size': 4, 'address': 0x2000,
                             'state': 'needs_prerequisite', 'blocker': 'mode_unknown',
                             'probe_modes': ['arm', 'thumb']},
                            {'id': 'table', 'offset': 6, 'size': 4, 'address': 0x3000,
                             'state': 'needs_prerequisite', 'blocker': 'jump_table',
                             'word_size': 4, 'endianness': 'little'}]}
        self.save()

    def tearDown(self):
        self.temp.cleanup()

    def save(self):
        self.inventory.write_text(json.dumps(self.payload), encoding='utf-8')

    def test_ready_range_decodes_real_bytes(self):
        self.assertEqual(module.select(self.payload)['id'], 'x86')
        result = module.observe(self.project, 'inventory.json', 'x86')
        self.assertEqual(result['status'], 'decoded')
        self.assertEqual([i['mnemonic'] for i in result['decode']['instructions']], ['nop', 'ret'])
        self.assertEqual(result['decode']['covered_bytes'], 2)
        self.assertFalse(result['semantic_truth_verified'])
        saved = module.write_new(self.project, 'observations/x86.json', result)
        self.assertEqual(json.loads(saved.read_text())['bytes_sha256'], module.sha(b'\x90\xc3'))
        with self.assertRaises(module.DecodeError):
            module.write_new(self.project, 'observations/x86.json', result)

    def test_no_ready_range_executes_mode_probe(self):
        self.payload['ranges'][0]['state'] = 'external_dependency'
        self.save()
        self.assertEqual(module.select(self.payload)['id'], 'thumb')
        result = module.observe(self.project, 'inventory.json', 'thumb')
        self.assertEqual(result['action'], 'probe-mode')
        self.assertEqual(result['status'], 'prerequisite_observed')
        self.assertIsNone(result['mode_selected'])
        self.assertTrue(any(c['mode'] == 'thumb' and c['complete'] for c in result['candidates']))

    def test_jump_table_probe_reads_physical_values(self):
        result = module.observe(self.project, 'inventory.json', 'table')
        self.assertEqual(result['values'], [16])
        self.assertFalse(result['targets_verified'])

    def test_parent_child_identity_and_target_tampering(self):
        parent = self.project / 'outer.bin'
        parent.write_bytes(b'XXXX' + self.image.read_bytes() + b'YYYY')
        self.payload['target']['parent'] = {'path': 'outer.bin', 'sha256': module.sha_file(parent),
                                            'offset': 4, 'size': self.image.stat().st_size,
                                            'extractor': 'identity-slice', 'version': '1'}
        self.save()
        self.assertEqual(module.observe(self.project, 'inventory.json', 'x86')['parent']['offset'], 4)
        parent.write_bytes(b'XXXX' + b'Z' + parent.read_bytes()[5:])
        with self.assertRaises(module.DecodeError):
            module.observe(self.project, 'inventory.json', 'x86')

    def test_invalid_mode_and_bounds_refused(self):
        self.payload['ranges'][0]['mode'] = 'guess'
        self.save()
        with self.assertRaises(module.DecodeError):
            module.load(self.project, 'inventory.json')
        self.payload['ranges'][0]['mode'] = 'x86-64'
        self.payload['ranges'][0]['size'] = 70000
        self.save()
        with self.assertRaises(module.DecodeError):
            module.load(self.project, 'inventory.json')

    def test_cli_real_path_emits_unit_and_observation(self):
        prefix = [sys.executable, str(SCRIPT), '--project', str(self.project)]
        proc = subprocess.run(prefix + ['unit', '--inventory', 'inventory.json', '--id', 'x86',
                                        '--output', 'observations/x86.json'], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        unit = json.loads(proc.stdout)['result']
        self.assertEqual(unit['kind'], 'primary')
        self.assertEqual(unit['subject']['target_sha256'], module.sha_file(self.image))
        run = subprocess.run(unit['argv'], cwd=self.project, capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        observation = json.loads((self.project / unit['outputs'][0]).read_text())
        self.assertEqual(observation['decode']['instructions'][1]['mnemonic'], 'ret')


if __name__ == '__main__':
    unittest.main()
