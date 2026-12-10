# Canonical self-sufficient technical map

The canonical map is the cumulative technical repository of the decompilation and reconstruction. It answers: “What is known at each address, why is it believed, and what is required to rebuild it?” It is not a diary of agent actions, wake summaries, or a list of files to inspect elsewhere.

The reference shape is a super-census organised by address: target identity and reconstruction recipe at the top, shared types and ABI embedded, then every inventoried region and unit with its bytes, decode, semantics, evidence, grade, and source when available. The map must remain useful without chat history. External artifacts may supplement it, but must not hold the only copy of information required to understand or recompile a recorded unit.

Operationally, the canonical map is always a two-file sibling pair: `mapa_xxx.md` and `mapa_xxx.tsv`. Both files are mandatory, live in the same directory, and have exactly the same basename. The TSV is the machine-readable source ledger with one stable row/ID per technical unit; the Markdown is its self-sufficient rendered technical repository. Update, validate, and promote the pair as one atomic transaction. A missing, stale, differently named, or out-of-directory TSV invalidates the map and makes the wake `INCOMPLETE`; neither wake memories nor chat may act as the missing join between them.

A practical TSV core uses columns such as `target`, `record_id`, `state`, `kind`, `start`, `end/size`, `grade`, `name`, `bytes_sha256`, `raw_bytes`, `decode`, `semantics`, `prototype`, `callers`, `callees`, `globals_mmio`, `evidence`, `source_cpp`, `compile_gate`, and `next_test`. Multi-line bodies may live in hashed structured side records, but the rendered map must embed the information needed for reconstruction.

## Mandatory file-pair contract

For a canonical path `X\mapa_name.md`, the only valid ledger path is `X\mapa_name.tsv`. Candidate updates use the same rule, for example `00_ACTIVE\mapa_name.candidate.md` plus `00_ACTIVE\mapa_name.candidate.tsv`. Never validate or publish one member without the other.

Each TSV row has a stable `(target, record_id)` key and an evidence `state` of `SUSPECTED`, `CONSOLIDATED`, or `RETRACTED`. At minimum the ledger contains `target`, `record_id`, `state`, `kind`, `start`, `size`, `grade`, `name`, `claim`, `evidence`, and `next_test`; add the reconstruction-grade columns listed above as knowledge becomes available. Every ledger row must render to the Markdown record with the same ID and current state. Generator-derived identity or vector records may be rendered deterministically without duplicate hand-maintained rows, but any manually classified/decompiled technical unit belongs in the TSV.

The safe update sequence is: copy both canonical siblings to matching candidate siblings; edit the candidate TSV and render/update the candidate Markdown; validate the pair and their cross-references; then replace both canonical siblings together. If promotion of either member fails, keep the previous canonical pair and mark the wake incomplete.

## Top-level content

Maintain, per firmware target or explicitly separated namespace:

1. exact identity: hashes, size, architecture, endianness, ISA mode, load/base addresses, address units, segments, and tool/config provenance;
2. reconstruction recipe: how to recover disassembly from the recorded bytes and addresses;
3. embedded ABI/type model: structs, offsets, enums, calling conventions, helper prototypes, linker assumptions, and `_Static_assert` constraints;
4. memory and section map: vector table, executable/data regions, literal pools, tables, RAM/MMIO, overlays, gaps, and exclusions;
5. address index and technical records for all inventoried functions, data objects, vectors, tables, and unknown ranges;
6. build and link recipe: compiler/toolchain version, flags, linker layout, object/source ordering, generated artifacts, and checks needed to reproduce G3 or higher;
7. evidence and grade census derived from the records, with honest denominator state;
8. unresolved gaps and contradictions tied to concrete addresses/IDs and discriminating tests.

Keep different firmware universes separate. Cross-version correspondence is a proven mapping between records, not an inherited name or shifted address.

## Function record

Every inventoried function record should contain the fields that are known and explicit `UNKNOWN`/`NOT YET MEASURED` for the rest:

- stable ID, target, start/end address, file offset, size, alignment, ISA mode, and byte-range SHA-256;
- raw bytes sufficient to reproduce disassembly, or an explicitly bounded reason they cannot yet be embedded;
- complete decoded instructions/disassembly or a reproducible decode recipe tied to the bytes;
- names/aliases and confidence; never let a plausible name replace the decoded body;
- structural class, CFG/branch summary, callers, callees, indirect/unknown calls, and closure blockers;
- prototype, ABI/calling convention, registers/stack contract, preconditions and postconditions;
- semantics, inputs, outputs, side effects, globals, MMIO, constants, tables, and error paths;
- shared types/offsets used and the evidence for each;
- G0–G4 grade, exact gate passed, bounded claim, evidence/proof, contradictions, retractions, and unresolved alternatives;
- reconstructed C/C++ body embedded in the record when available; otherwise an explicit stub/assembly/unknown marker that cannot be confused with recompilable source;
- compile command, compiler version, flags, object/hash, diagnostics, layout assertions, match/diff result, and G4-stock/G4-recon witnesses as applicable;
- dependencies required for compilation/linking and the next discriminating test.

Every technical record also has an evidence state:

- `SUSPECTED`: an address/range, boundary, role, type, or semantic interpretation is a candidate with the supporting clue and the discriminating test still recorded;
- `CONSOLIDATED`: the bounded technical fact passed its stated gate and is incorporated into the address record with raw bytes, complete decode for the claimed boundary, semantics, evidence, dependencies, and reconstruction/build material appropriate to its grade;
- `RETRACTED`: prior content was disproved; keep the retraction and its propagation target, but do not present the old claim as current truth.

When a suspicion is confirmed, promote the same address record in place to `CONSOLIDATED`. Do not leave the confirmed fact stranded in a separate hypotheses list, wake note, or evidence file. Merge the proven address/range, bytes, decode, semantics, function/data identity, proof, grade, source body, and build/test result into the canonical record, following the `mapa_401.md` pattern. Keep only concise provenance describing what evidence caused the promotion.

An external source file may be linked with its hash, but a G3/G4 record should embed the reconstruction body needed to understand and reproduce the claim. Pseudocode remains labelled G2 or below.

## Data, vector, table, and unknown-range records

Record the same reconstruction-grade facts appropriate to each non-function unit: address/offset/range, raw bytes/hash, element type/width/count/endianness, decoded values, references, semantic role, layout, evidence, grade/status, reconstruction form, and unresolved questions. Vector entries include handler targets and correspondence to function records. Unknown executable gaps remain first-class records rather than disappearing from the denominator.

## Update semantics

Update the technical fact in place when evidence advances or retracts it. Preserve the previous claim only as concise provenance/evidence or in the immutable wake memory; do not grow the map into a chronological transcript. In particular:

- do not add “wake N did X” as the main content;
- do not create one map per wake, function, or firmware when the project contract calls for one canonical map;
- do not store only counts, gates, plans, or high-level subsystem prose;
- do not point to a JSON, decompiler database, source tree, or chat as the sole location of address-level knowledge;
- do not delete negative evidence, contradictions, or retractions; attach them to the affected technical records.
- do not keep confirmed facts under a global “suspicions” section: promote and consolidate them at their actual address records.

Minimal document provenance is allowed: schema/generator version, source artifact hashes, last incorporated census, and a compact revision identifier. Detailed activity history belongs in wake memories and periodic digests.

## Self-sufficiency check

Before replacing the canonical map, verify that a fresh engineer can use the map alone to:

1. identify the exact firmware and address model;
2. locate any inventoried address and recover its raw bytes and decode;
3. understand the current semantic claim and its evidence ceiling;
4. find or reconstruct the C/C++ body and all shared types for G3/G4 units;
5. reproduce compile, link, match, and witness checks from recorded commands/configuration;
6. enumerate gaps, unknown calls, contradictions, and the next technical tests;
7. regenerate the census from the address/unit records;
8. locate the same stable records in the sibling TSV and verify that the Markdown and TSV states agree.

If any answer depends only on chat, an activity log, or an unreferenced external file, the map is not yet self-sufficient and must not be declared complete.
