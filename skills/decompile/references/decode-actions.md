# Decompile 5.0 physical decode actions

Create a project-relative JSON inventory with `format: disasm-decode-inventory-v1`, a
`target` (`path`, lowercase `sha256`, optional verified `identity-slice` parent recipe), and
nonempty `ranges`. Each range has a unique `id`, physical `offset`, byte `size`, virtual
`address`, and `state`. `ready` requires a `mode` from `x86-16`, `x86-32`, `x86-64`,
`arm`, `thumb`, `arm64`, `mips32le`, or `mips32be`. `needs_prerequisite` requires a
concrete `blocker`: `mode_unknown` with `probe_modes`, `jump_table` with `word_size` and
`endianness`, or `tool_gap`. `external_dependency` is listed but cannot be executed until
the inventory names an authorized technical prerequisite. Ranges are bounded to 64 KiB.

Run from the actual project root, passing absolute skill script paths:

```text
python decode_actions.py --project PROJECT plan --inventory analysis/decode-inventory.json
python decode_actions.py --project PROJECT run --inventory analysis/decode-inventory.json --id ENTRY --output analysis/decode/entry.json
```

`plan` only selects an action. `run` reads the pinned target bytes, decodes or examines the
selected range, and creates a new observation file without overwriting prior evidence.
Partial decode exits 3 and retains the observed instructions and unknown byte count. Mode
probing shows candidate decodes but does not choose a mode. Jump table inspection records
raw values but does not authenticate their target addresses. Parent extraction is verified
only for an identity slice; other extractors require a separate verified recipe before use.

With VeriMission Control 8.6, emit a `wake_policy` with `policy --max-wakes N` and adopt it
through the approved mission. The policy pins this exact script and inventory. Invoke
`wake --harness-script PATH --inventory ...` once per host wake. It registers current physical
actions in the canonical harness state and calls `wake-execute` exactly once. Ready decode
units outrank prerequisites. A pending review of another unit does not stop execution. Change
the inventory after a probe or new evidence supplies the mode, range or method; the new
inventory hash gives the next action a new identity. Do not claim progress from `plan`,
inventory writing, a successful process alone, or a status bar. Relate findings to the
observation's target/range bytes and the preexisting D-a…D-f gates.
