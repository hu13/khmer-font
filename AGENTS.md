# Development workflow

Use the `fork` remote (`hu13/khmer-font`) for development.

- Fetch `fork/main` and branch from it for new work unless the user specifies another base.
- Push development branches to `fork` with `git push -u fork HEAD`. Keep subsequent pushes on that remote.
- Use `origin` (`MuyleangIng/khmer-font`) for upstream reference. Only push or open a pull request against upstream when explicitly requested.
- If `fork` is missing or points elsewhere, verify the remote with the user before publishing.

## Rendering performance

Every rendering change must meet Ghostty’s performance standard. Compare against stock Ghostty at the pinned revision and the same patched build with the feature disabled. Apply this rule to the shared engine, native bindings, shaping, caches and GPU drawing.

- Keep the ASCII and disabled paths free of new heap allocations and Khmer engine calls. Reuse bounded buffers on the common Khmer path. Batch work by run and keep per-glyph foreign calls, environment lookups, blocking I/O and diagnostic logging out of production render loops.
- Preserve the host’s shaping and glyph caches. Measure cold and warm draws, cache hits and invalidation after font, style, scale, text and grid changes. Verify the result against the visual and interaction tests. Never trade Unicode, placement or grid correctness for speed.
- Add a regression test and benchmark for each affected hot path. Before enabling a change by default, run the [M6 comparison](requirement/build-plan.md#6-decide-whether-to-keep-go) on matched release builds with ASCII, mixed and dense Khmer, including scrolling, edits and unchanged frames. Record raw samples, median, p95, allocations, native call counts and host details in `benchmarks/results/`.
- Treat the M6 budgets as project targets. Investigate repeatable regressions against stock and disabled builds. Keep unmeasured or regressing paths opt-in until verified. Report missing runs explicitly. A microbenchmark alone cannot establish live frame performance.

## Findings and deferred work

- When new evidence changes an assumption, requirement, design decision, milestone, or test, update the affected files in `requirement/` in the same change. Explain what changed, why it matters, and which prior conclusion it revises. Link the evidence, record the tested revision and environment, and distinguish measured results from hypotheses. Reopen a milestone if its evidence no longer holds.
- Track every actionable gap that must be fixed later or lies outside the current scope in GitHub on `hu13/khmer-font`. Search open and closed issues first. Add new evidence to the matching issue or create a focused issue if none exists. Never file on upstream without a separate explicit request.
- Preserve enough context for another developer to resume. Include expected and observed behavior, impact, minimal reproduction or fixture, affected revision and platform, attempted approaches and constraints, why the work is deferred, the milestone or trigger to revisit it, and verifiable acceptance criteria. Link related issues and the relevant requirements or evidence. Exclude private terminal contents, credentials and machine-specific paths.
- Link each issue back from the affected requirement or build-plan section. Keep in-scope fixes moving and report any issue that could not be filed, with its context in the local docs. Review the issue against fresh evidence before closing it.
