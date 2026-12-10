import importlib.util
import tempfile
import unittest
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = SKILL_ROOT / "scripts" / "validate_technical_map.py"


def load_module():
    spec = importlib.util.spec_from_file_location("validate_technical_map", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class TechnicalMapValidationTests(unittest.TestCase):
    def test_accepts_address_record_and_rejects_activity_log(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "map.md"
            path.write_text(
                "# Map\n\n## Shared ABI and type model\n\n## Build and link recipe\n\n"
                "### Record `FN_08000100`\n\n"
                "- Target: `SYNTH`\n"
                "- Byte-range SHA-256: `ABC`\n"
                "- Raw bytes: `70 47`\n"
                "- Evidence state: `CONSOLIDATED`\n",
                encoding="utf-8",
            )
            path.with_suffix(".tsv").write_text(
                "target\trecord_id\tstate\tkind\tstart\tsize\tgrade\tname\tclaim\tevidence\tnext_test\n"
                "SYNTH\tFN_08000100\tCONSOLIDATED\tfunction\t0x08000100\t2\tG1\treturn\treturn\tbytes\tdecode\n",
                encoding="utf-8",
            )
            valid = module.validate(path)
            self.assertTrue(valid["ok"], valid["errors"])

            path.write_text(path.read_text(encoding="utf-8") + "\n## Histórico de wakes\n", encoding="utf-8")
            invalid = module.validate(path)
            self.assertFalse(invalid["ok"])
            self.assertTrue(any("histórico" in error for error in invalid["errors"]))

    def test_rejects_missing_or_mismatched_sibling_tsv(self):
        module = load_module()
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "map.md"
            path.write_text(
                "# Map\n\n## Shared ABI and type model\n\n## Build and link recipe\n\n"
                "### Record `FN`\n\n- Target: `SYNTH`\n- Byte-range SHA-256: `A`\n- Raw bytes: `00`\n"
                "- Evidence state: `SUSPECTED`\n",
                encoding="utf-8",
            )
            missing = module.validate(path)
            self.assertFalse(missing["ok"])
            self.assertTrue(any("TSV irmão" in error for error in missing["errors"]))

            path.with_suffix(".tsv").write_text(
                "target\trecord_id\tstate\tkind\tstart\tsize\tgrade\tname\tclaim\tevidence\tnext_test\n"
                "SYNTH\tFN\tCONSOLIDATED\tfunction\t0x0\t1\tG1\tfn\tclaim\tevidence\ttest\n",
                encoding="utf-8",
            )
            mismatch = module.validate(path)
            self.assertFalse(mismatch["ok"])
            self.assertTrue(any("estado divergente" in error for error in mismatch["errors"]))


if __name__ == "__main__":
    unittest.main()
