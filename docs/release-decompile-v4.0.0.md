# DisasmLedger — Decompile 4.0

Decompile 4.0 integrates the local 0.4 wake-closeout and technical-map resources onto the
published Decompile 3.0 line. The skill ID remains `decompile`; metadata version is `4.0.0`
and the component tag is `decompile-v4.0.0`. Existing scripts, formats, D-a…D-f gates,
qualification categories, and the other two skills remain available. Adopting the new
closeout process in an existing mission does not revise its contract automatically.

## Downloads

- [Standalone Decompile 4.0](https://github.com/wagmarsouza/disasmledger/releases/download/decompile-v4.0.0/decompile-4.0.0.zip)
- [Complete DisasmLedger sources](https://github.com/wagmarsouza/disasmledger/releases/download/decompile-v4.0.0/DisasmLedger-Decompile-4.0.0.zip)
- [Usage instructions](https://github.com/wagmarsouza/disasmledger/releases/download/decompile-v4.0.0/INSTRUCOES_DE_USO.md)
- [Publication receipt](https://github.com/wagmarsouza/disasmledger/releases/download/decompile-v4.0.0/PUBLICATION_RECEIPT.json)
- [SHA-256 checksums](https://github.com/wagmarsouza/disasmledger/releases/download/decompile-v4.0.0/SHA256SUMS.txt)

## Added

- `references/wake-closeout.md` requires an immutable wake memory, a per-wake census, a
  truthful delta (including zero), and a validated 30-character bar. Unknown functional
  coverage is reported as indeterminate rather than a guessed percentage.
- `references/technical-map.md` defines a self-sufficient address-oriented map maintained as
  matching `mapa_xxx.md` and `mapa_xxx.tsv` siblings. Records preserve bytes, decode,
  evidence, bounded semantics, reconstruction material, dependencies and unknowns.
- `scripts/bootstrap_technical_map.py` prepares a new map from a reviewed specification
  and refuses to overwrite an existing map;
  `validate_technical_map.py` checks structural agreement of the pair; and
  `validate_wake_census.py` checks required wake artifacts and the bar. These scripts are
  exercised by their own tests.

## Use and migration

Read [the skill](../skills/decompile/SKILL.md), then the two new references before a wake.
The map is a domain artifact. When VeriMission is used, `.harness/state.yaml` remains the
canonical mission and acceptance store. Existing projects should adopt map/census paths
under their approved scope; changing acceptance policies still uses the harness mission
revision flow. No schedule, service, tool installation or existing project migration is
performed by publishing this release.

```powershell
python -B -m unittest discover -s skills/decompile/tests -q
python -B skills/decompile/examples/run_pilot.py
python -B skills/decompile/scripts/validate_technical_map.py --map C:/project/mapa_target.md
python -B skills/decompile/scripts/validate_wake_census.py --project C:/project --wake 1 --map C:/project/mapa_target.md
```

The bootstrap creates a candidate map from declared inputs; it does not disassemble or
verify binary semantics. The validators check structural evidence within their scope,
not whether each wake executed useful analysis. A zero-delta census is honest reporting,
not advancement. Explicit action-level continuity, including the anti-ceiling rule and
decoding priority, is planned for Decompile 5.0 with VeriMission Control 8.6.

## Qualification and rollback

Baseline before integration: 167/167 published Decompile tests and 35/35 local 0.4 tests
passed on Windows. The integrated source passed 174 Decompile cases, 40 Renode cases and
25 identity cases (one pre-existing Windows symlink skip), plus synthetic scheduling,
measurement and generic qualification pilots. Final extracted-archive results and asset
hashes are recorded in the publication receipt. The prior `decompile-v3.0.0` tag remains for
rollback. Finite synthetic tests do not establish validity of real firmware or hardware.
