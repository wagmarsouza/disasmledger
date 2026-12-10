from __future__ import annotations

import argparse
import csv
import hashlib
import json
import struct
from pathlib import Path


VECTOR_NAMES = [
    "initial_sp", "reset", "nmi", "hardfault", "memmanage", "busfault",
    "usagefault", "reserved_7", "reserved_8", "reserved_9", "reserved_10",
    "svcall", "debugmon", "reserved_13", "pendsv", "systick",
]


def parse_int(value: str | int) -> int:
    return value if isinstance(value, int) else int(value, 0)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def hex_bytes(data: bytes) -> str:
    return " ".join(f"{byte:02X}" for byte in data)


def render_target(
    target: dict[str, object],
    spec_dir: Path,
    vector_entries: int,
    reset_preview: int,
    known_records: list[dict[str, object]],
) -> str:
    path = (spec_dir / str(target["path"])).resolve()
    data = path.read_bytes()
    load_base = parse_int(target["load_base"])
    target_id = str(target["id"])
    words = [struct.unpack_from("<I", data, offset)[0] for offset in range(0, min(len(data), vector_entries * 4), 4)]
    reset = words[1] if len(words) > 1 else 0
    reset_addr = reset & ~1
    reset_offset = reset_addr - load_base
    reset_data = data[reset_offset:reset_offset + reset_preview] if 0 <= reset_offset < len(data) else b""
    vector_data = data[: len(words) * 4]

    lines = [
        f"## Target `{target_id}`",
        "",
        "### Identity and address model",
        "",
        f"- File: `{path.name}`",
        f"- SHA-256: `{digest(data)}`",
        f"- Size: `{len(data)}` bytes",
        f"- Load base for this raw image: `0x{load_base:08X}`",
        f"- Architecture: `{target.get('architecture', 'UNKNOWN')}`",
        f"- Endianness: `{target.get('endianness', 'little')}`",
        f"- ISA mode: `{target.get('isa_mode', 'UNKNOWN')}`",
        "- Address unit: byte",
        "",
        "### Record `VECTOR_TABLE`",
        "",
        f"- Range: `0x{load_base:08X}..0x{load_base + len(vector_data) - 1:08X}` (file offsets `0x00000000..0x{len(vector_data) - 1:08X}`)",
        f"- Byte-range SHA-256: `{digest(vector_data)}`",
        f"- Raw bytes: `{hex_bytes(vector_data)}`",
        "- Element type: little-endian `uint32_t` vector entries",
        "- Evidence grade: G1 for the recorded entries only; handler boundaries and semantics remain per-record work.",
        "- Evidence state: `CONSOLIDATED` for raw bytes and vector values; handler semantics remain `SUSPECTED/UNKNOWN`.",
        "",
        "| Index | Name | Entry bytes | Value | Technical interpretation |",
        "|---:|---|---|---:|---|",
    ]
    for index, word in enumerate(words):
        name = VECTOR_NAMES[index] if index < len(VECTOR_NAMES) else f"irq_{index - 16}"
        entry = data[index * 4:index * 4 + 4]
        if index == 0:
            interpretation = "initial stack pointer"
        elif word == 0:
            interpretation = "null/reserved"
        elif word & 1:
            interpretation = f"Thumb handler candidate at `0x{word & ~1:08X}`"
        else:
            interpretation = "non-Thumb value; requires review"
        lines.append(f"| {index} | `{name}` | `{hex_bytes(entry)}` | `0x{word:08X}` | {interpretation} |")

    lines.extend([
        "",
        f"### Record `RESET_PREVIEW_0x{reset_addr:08X}`",
        "",
        f"- Vector value: `0x{reset:08X}`",
        f"- Normalized address: `0x{reset_addr:08X}`",
        f"- File offset: `{f'0x{reset_offset:08X}' if reset_data else 'UNKNOWN/OUTSIDE_IMAGE'}`",
        f"- Preview size: `{len(reset_data)}` bytes; this is not a claimed function boundary.",
        f"- Byte-range SHA-256: `{digest(reset_data) if reset_data else 'UNKNOWN'}`",
        f"- Raw bytes: `{hex_bytes(reset_data) if reset_data else 'UNKNOWN'}`",
        "- Evidence state: `SUSPECTED`; the vector target and preview bytes are observed, but the complete function boundary and semantics are not yet consolidated.",
        "- Decode/disassembly: `NOT YET RECORDED`.",
        "- Prototype/calling convention: `UNKNOWN`.",
        "- Semantics, callers/callees, globals/MMIO and CFG: `UNKNOWN`.",
        "- Reconstruction body: `NOT YET AVAILABLE`; no G3 claim.",
        "- Next discriminating test: establish the complete reset-handler boundary, decode every instruction, and record CFG/calls before assigning semantics.",
        "",
    ])

    for record in known_records:
        start = parse_int(record["start"])
        size = int(record.get("size", 32))
        offset = start - load_base
        body = data[offset:offset + size] if 0 <= offset < len(data) else b""
        lines.extend([
            f"### Record `{record['id']}`",
            "",
            f"- Target: `{target_id}`",
            f"- Kind: `{record.get('kind', 'UNKNOWN')}`",
            f"- Range: `0x{start:08X}..0x{start + len(body) - 1:08X}`; requested size `{size}` bytes.",
            f"- File offset: `{f'0x{offset:08X}' if body else 'UNKNOWN/OUTSIDE_IMAGE'}`",
            f"- Byte-range SHA-256: `{digest(body) if body else 'UNKNOWN'}`",
            f"- Raw bytes: `{hex_bytes(body) if body else 'UNKNOWN'}`",
            f"- Grade: `{record.get('grade', 'ungraded')}`",
            f"- Evidence state: `{record.get('status', 'SUSPECTED')}`",
            f"- Technical claim: {record.get('claim', 'UNKNOWN; anchor only, semantics not established.')} ",
            f"- Evidence: {record.get('evidence', 'NOT YET RECORDED')}",
            "- Decode/disassembly: `NOT YET RECORDED`.",
            "- Prototype/ABI, CFG, callers/callees, globals/MMIO: `UNKNOWN`.",
            "- Reconstruction body and compile/link evidence: `NOT YET AVAILABLE`; no G3 claim.",
            f"- Next discriminating test: {record.get('next_test', 'decode the complete bounded unit and attach semantics/evidence to this record.')}",
            "",
        ])

    lines.extend([
        "### Remaining address inventory",
        "",
        f"- Raw-image range: `0x{load_base:08X}..0x{load_base + len(data) - 1:08X}`.",
        f"- Whole-image SHA-256: `{digest(data)}`.",
        "- Function/data partition: `INCOMPLETE`.",
        "- Unknown executable gaps remain first-class denominator entries; they must be split into address records rather than summarized by wake.",
        "",
    ])
    return "\n".join(lines)


def render_map(spec_path: Path) -> str:
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    spec_dir = spec_path.parent
    vector_entries = int(spec.get("vector_entries", 16))
    reset_preview = int(spec.get("reset_preview_bytes", 64))
    ledger_tsv = spec.get("ledger_tsv")
    if not ledger_tsv:
        raise ValueError("spec must declare the mandatory sibling ledger_tsv")
    ledger_path = (spec_dir / str(ledger_tsv)).resolve()
    sections = [
        f"# {spec['title']}",
        "",
        "> Generated technical repository. Regenerate from the specification and structured records; do not turn this file into a wake diary.",
        "> It is cumulative by target/address. Memories and digests carry activity history.",
        f"> Paired living TSV ledger: `{ledger_path.name}`. The Markdown and TSV are one canonical state.",
        "",
        "## Reconstruction contract",
        "",
        "This map records firmware identity, address model, raw bytes, decode state, semantics, evidence ceilings, reconstruction bodies, and build gaps. A fact belongs to the address/unit record it describes. `UNKNOWN` is preserved instead of being replaced by narrative progress.",
        "",
        "To reconstruct disassembly from a record, parse its raw hex bytes and disassemble at the recorded address with the target ISA/mode. G3/G4 records must additionally embed their C/C++ body, shared types, compiler/link commands, and evidence; this bootstrap contains no G3/G4 claims.",
        "",
        "## Shared ABI and type model",
        "",
        "- CPU/FPU/ABI details beyond the target declarations: `UNKNOWN/BLOCKER`.",
        "- Shared structs, enums, MMIO definitions and `_Static_assert` layout checks: `NOT YET RECORDED`.",
        "- Calling convention assumptions must be attached to each function record until proven shared.",
        "",
        "## Build and link recipe",
        "",
        "- Exact compiler/toolchain version and flags: `UNKNOWN/BLOCKER`.",
        "- Linker script, section placement, startup objects and image packaging: `UNKNOWN/BLOCKER`.",
        "- Current result: identity/vector bootstrap only; recompilation is not yet possible.",
        "",
    ]
    records = list(spec.get("known_records", []))
    with ledger_path.open("r", encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            record = {key: value for key, value in row.items() if value not in (None, "")}
            if "record_id" in record:
                record["id"] = record.pop("record_id")
            if "state" in record:
                record["status"] = record.pop("state")
            if "size" in record:
                record["size"] = int(record["size"], 0)
            records.append(record)
    for target in spec["targets"]:
        target_records = [record for record in records if record.get("target") == target["id"]]
        sections.append(render_target(target, spec_dir, vector_entries, reset_preview, target_records))
    sections.extend([
        "## Technical census",
        "",
        "Cobertura funcional: cobertura indeterminada. The live function inventories have not been reviewed; no functional percentage is published.",
        "",
        "## Self-sufficiency gaps",
        "",
        "- Partition all executable/data ranges into stable address records.",
        "- Embed full raw bytes and decode for every inventoried unit.",
        "- Embed the shared type/ABI model and per-function semantics/evidence.",
        "- Add C/C++ bodies plus reproducible compile/link/match/witness records for G3/G4 units.",
        "- Derive the per-target census from these records.",
        "",
    ])
    return "\n".join(sections)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate an address-oriented technical-map bootstrap.")
    parser.add_argument("--spec", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    spec = json.loads(args.spec.resolve().read_text(encoding="utf-8"))
    ledger_path = (args.spec.resolve().parent / str(spec.get("ledger_tsv", ""))).resolve()
    expected_ledger = args.output.resolve().with_suffix(".tsv")
    if ledger_path != expected_ledger:
        parser.error(f"ledger_tsv must be the output sibling '{expected_ledger}'")
    if args.output.exists():
        parser.error("bootstrap refuses to overwrite an existing technical map; use a new candidate path")
    text = render_map(args.spec.resolve())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(text, encoding="utf-8", newline="\n")
    print(json.dumps({"ok": True, "output": str(args.output.resolve()), "sha256": digest(text.encode("utf-8"))}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
