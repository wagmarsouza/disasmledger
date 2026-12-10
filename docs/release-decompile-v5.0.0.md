# DisasmLedger Decompile 5.0

Decompile 5.0 extends the published 4.0 skill. The skill ID remains `decompile`; metadata
version is `5.0.0`, component tag `decompile-v5.0.0`. The legacy 0.5.0 local folder name
is a packaging alias for this component release.

| Base | Evolution retained in 5.0 |
| --- | --- |
| 3.0 | Source-bound D-a…D-f qualification, fixed target category, explicit dependency boundary and behavioral controls. |
| 4.0 | Immutable wake memory, validated Markdown/TSV technical map and a distinct per-wake census with honest progress denominator. |
| 5.0 | Executed physical decode actions, target and range hashes, ISA probes, table inspection and optional VeriMission 8.6 wake adapter. |

- `decode_actions.py` accepts a pinned binary target and bounded physical range inventory.
  It performs real Capstone 5 decoding for x86, ARM/Thumb, AArch64 and MIPS32 modes and
  emits immutable observations with raw bytes, instruction coverage and unknown bytes.
- If no range is ready, mode probes, jump table inspection or tool diagnostics are
  executable technical prerequisites. They do not silently choose a mode or infer target
  semantics. Parent/child provenance is verified for identity slices.
- The optional `wake` command registers current actions with VeriMission Control 8.6 and
  executes one wake. Ready decode ranges outrank prerequisites. Pending human review of
  other work does not suspend decoding.
- 4.0 wake memory, technical map and census remain; 3.0 D-a…D-f qualification and
  earlier commands remain. An observation alone never certifies reconstruction,
  equivalence or semantic truth.

See [the action contract](../skills/decompile/references/decode-actions.md) for inventory
schema and commands. Install `skills/decompile/requirements-verified.txt` for the decode
backend. The skill remains discoverable from `skills/decompile/SKILL.md` on the default
branch; GitHub release assets provide a reproducible standalone archive.
