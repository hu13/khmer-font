# Rendering requirements

[Overview](README.md) · [Library design](architecture.md) · [Build plan](build-plan.md)

## Release criteria for the first native integration

| ID | Required behavior | How to demonstrate it |
| --- | --- | --- |
| R1 | Preserve the original Unicode sequence, including join controls. | Copy, search and inspect scrollback after rendering. Compare UTF-8 bytes with the input. No generated private-use characters enter the grid. |
| R2 | Keep a Khmer base, subscripts and dependent marks together when the host has a compatible font and style. | Compare with a trusted shaping result for the same font and text. Check placement of above, below and pre-base marks with programming ligatures on and off. |
| R3 | Respect the cell positions supplied by the host. | Compare the following ASCII character, cursor, selection endpoints, mouse hit testing and wrap point with the original grid. A glyph count is never a width measurement. |
| R4 | Handle redraws and partial input. | Feed a base, coeng and subscript in separate writes. Compare the final frame with a single write. Repeat after overwrite, resize and scroll. |
| R5 | Preserve styling and privacy. | Exercise foreground changes, selection, block cursor, fallback fonts and redacted text. Redaction must happen before the adapter receives text. Do not merge across hidden cells or leak their contents. |
| R6 | Fail safely. | For inconsistent offsets, unavailable fonts or unsupported boundaries, use host rendering for the affected run. No crashes, lost text, unbounded retries or writes beyond output capacity. |
| R7 | Keep the existing CLI usable independently. | Run the Go test suite without Rust installed. Run native tests without the wrapper or Khmer Cells installed. |

## Integration requirements

For each supported binary target, require the [consumer acceptance tests I1–I7](seamless-integration-architecture.md#consumer-acceptance-tests) alongside R1–R7. A user of the host should need no shell changes or runtime configuration. A developer integrating the package should only declare the dependency, register the module where required and adapt the existing renderer to consume spans. Record source-build prerequisites separately.

## Minimum fixture set

| Input | Check |
| --- | --- |
| `Aក្រB` | Coeng followed by RO stays with the base. The following B keeps its column. |
| `កិ`, `កុ`, `កេ` | Above, below and pre-base marks keep their visual relationship to the base. |
| `សួស្តី ពិភពលោក` | Multiple groups, whitespace and incremental edits preserve the source. |
| U+1780 U+200D U+17D2 U+179A and the U+200C variant | Preserve both controls and allow the native shaper to honor their distinct meanings. |
| U+17D2 alone, trailing coeng, repeated marks | Always make progress. Recompute after more text arrives. |
| `A🙂ក្រ│B` and an ASCII-only row | Keep wide cells and borders aligned. Bypass Khmer layout for the ASCII row. |

Run fixtures at the right margin and in both normal and alternate screens. Include a split across rows. The first version must respect existing row boundaries and document any visible split. Capture the font file version, renderer backend, host revision and grid size with visual results.

## Performance checks

Benchmark ASCII, mixed and dense Khmer rows at 80 and 160 columns. Compare the same host revision and release profile with the feature disabled and enabled. Record median and p95 frame time, allocations per row and cache hits for scrolling, single-cell edits and unchanged frames. Require zero extra heap allocations for ASCII detection. Investigate repeatable regressions before enabling by default. The [phase 6 targets](build-plan.md#6-decide-whether-to-keep-go) are provisional. Calibrate them from native baselines and record the final budgets before acceptance testing.
