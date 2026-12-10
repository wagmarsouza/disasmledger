# Mandatory wake closeout

Use this contract whenever decompilation work is divided into wakes, cycles, scheduled runs, or manual continuations. It applies to every invocation path: cron, loop, interactive/manual wake, resumed session, blocked wake, reconciliation-only wake, and a wake with zero technical advancement.

## Required physical artifacts

Before declaring a wake complete:

1. Write an immutable wake memory with predecessor, target identity, evidence read, commands, results, failures, contradictions, grade changes, true delta, blockers, and the next discriminating test.
2. Update the single canonical technical map through the project's validated/atomic workflow. Do not create a competing map per wake.
3. Write a distinct per-wake census artifact. A recommended path is `Memoria/Censo/censo_wake_<NNNN>.md`; projects may choose another canonical path, but chat output or a section that exists only in the map is not a substitute.
4. When the governing harness requires a periodic digest, write it at the specified cadence in addition to the three artifacts above.

The memory and canonical map must reference the census path. Record the census inputs and their hashes so the numbers can be regenerated.

## Census contents

For each target or firmware universe, record:

- the declared universe and whether its inventory was reviewed;
- G0, G1, G2, G3, G4-stock, G4-recon, G4-ambiguous, and ungraded counts when available;
- the reconstructed numerator `G3 + G4-recon` over the reviewed live universe;
- exclusions, unknown adjacency, unresolved indirect calls, stale inputs, and denominator changes;
- the delta from the prior wake, including an explicit zero when nothing advanced;
- at least one validated progress bar.

Do not merge different firmware universes to make a denominator look complete. G0 stays outside the live functional denominator. Revalidation alone is not advancement.

## Bar format

Every numeric bar uses exactly 30 block characters, one decimal place, and explicit counts:

```text
████████████████▒▒▒▒▒▒▒▒▒▒▒▒▒▒   52,6%  (3811/7245)
```

Use `█` for the completed portion and `▒` for the remainder. Localization may use a decimal comma as shown. The counts and ratio must be computed from persisted, validated inputs rather than recalled from conversation.

If the reviewed live-function denominator is unavailable or inconsistent, write `Cobertura funcional: cobertura indeterminada` and do not publish a functional percentage. The wake must still contain a bar using the first valid audited denominator available:

1. unique bytes with G2+ semantics over executable bytes declared by the manifest;
2. classified vector entries over inventoried vector entries;
3. explicit project gates completed over the project's fixed gate count.

Label fallback bars precisely, for example `Progresso de gates — não é cobertura funcional`. Never invent a denominator to satisfy the format. If no audited denominator of any kind exists, the wake remains `INCOMPLETE`; establishing one becomes the next discriminating task.

Zero progress does not remove the bar. Repeat the current validated counts, record `delta: 0`, and render the resulting bar, including a truthful all-empty bar when the numerator is zero:

```text
▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒   0,0%  (0/5)
```

## Fail-closed completion gate

Before closing, verify read-only that:

- memory, canonical map, census, and any due digest exist;
- the census contains at least one exactly 30-character `█`/`▒` bar with percentage and counts;
- functional coverage is either backed by a reviewed live denominator or explicitly marked indeterminate;
- source paths/hashes and denominators are recorded;
- the governing harness validates and no pending cycle boundary is hidden;
- the final response reproduces at least one validated bar and names the census artifact.

Any failed item makes the wake `INCOMPLETE`. Preserve the evidence and blocker; do not claim `complete`, even if the analysis itself produced useful results.
