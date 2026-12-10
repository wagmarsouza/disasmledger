import importlib.util
import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = SKILL_ROOT / "scripts" / "bootstrap_technical_map.py"


def load_module():
    spec = importlib.util.spec_from_file_location("bootstrap_technical_map", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class BootstrapTechnicalMapTests(unittest.TestCase):
    def test_bootstrap_refuses_to_overwrite_existing_map(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            spec = root / "spec.json"
            output = root / "mapa.md"
            spec.write_text(json.dumps({"ledger_tsv": "mapa.tsv"}), encoding="utf-8")
            output.write_text("original map", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-B", str(SCRIPT), "--spec", str(spec), "--output", str(output)],
                capture_output=True, text=True,
            )
            self.assertNotEqual(0, result.returncode)
            self.assertIn("refuses to overwrite", result.stderr)
            self.assertEqual("original map", output.read_text(encoding="utf-8"))

    def test_map_is_address_oriented_and_embeds_bytes(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            binary = bytearray(256)
            struct.pack_into("<II", binary, 0, 0x20001000, 0x08000041)
            binary[0x40:0x48] = b"\x00\xB5\x00\xBF\x00\xBD\x70\x47"
            (root / "firmware.bin").write_bytes(binary)
            spec = {
                "title": "Synthetic technical map",
                "targets": [{
                    "id": "SYNTH",
                    "path": "firmware.bin",
                    "load_base": "0x08000000",
                    "architecture": "ARM Cortex-M",
                    "endianness": "little",
                    "isa_mode": "Thumb",
                }],
                "ledger_tsv": "records.tsv",
            }
            (root / "records.tsv").write_text(
                "target\trecord_id\tstate\tkind\tstart\tsize\tgrade\tclaim\n"
                "SYNTH\tKNOWN_0x08000048\tSUSPECTED\tfunction_candidate\t0x08000048\t8\tungraded\tbounded synthetic candidate\n",
                encoding="utf-8",
            )
            spec_path = root / "spec.json"
            spec_path.write_text(json.dumps(spec), encoding="utf-8")
            rendered = module.render_map(spec_path)
            self.assertIn("Paired living TSV ledger: `records.tsv`", rendered)
            self.assertIn("Record `VECTOR_TABLE`", rendered)
            self.assertIn("0x08000040", rendered)
            self.assertIn("00 B5 00 BF 00 BD 70 47", rendered)
            self.assertIn("Record `KNOWN_0x08000048`", rendered)
            self.assertIn("Evidence state: `SUSPECTED`", rendered)
            self.assertIn("Reconstruction body: `NOT YET AVAILABLE`", rendered)
            self.assertNotIn("wake 1", rendered.casefold())


if __name__ == "__main__":
    unittest.main()
