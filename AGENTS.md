# Development workflow

Use the `fork` remote (`hu13/khmer-font`) for development.

- Fetch `fork/main` and branch from it for new work unless the user specifies another base.
- Push development branches to `fork` with `git push -u fork HEAD`. Keep subsequent pushes on that remote.
- Use `origin` (`MuyleangIng/khmer-font`) for upstream reference. Only push or open a pull request against upstream when explicitly requested.
- If `fork` is missing or points elsewhere, verify the remote with the user before publishing.

## Ghostty upstream discussion

- **Upstream work paused (2026-12-24).** In [@vancluever’s follow-up](https://github.com/ghostty-org/ghostty/discussions/15705#discussioncomment-20706565), he confirmed the Khmer explanation was sufficient and asked us to wait while he checks for overlap with the [core team’s RTL/BiDi work](https://github.com/ghostty-org/ghostty/issues/1442#issuecomment-7260668281). Resume the Ghostty contribution only after maintainers clarify scope. Keep existing tests and captures as references. The hold does not change the measured results or the local Balanced preference. Keep future replies brief. Avoid PDF attachments. Use an embedded image or video only when needed. The human approval rule below still applies.

- **Human approval required for upstream communication.** Before posting or changing anything on the official `ghostty-org/ghostty` GitHub repository, show the human the destination, proposed action, exact text and any attachments or code changes. Wait for explicit approval of that specific action and content. This includes opening or editing issues, pull requests and discussions, posting comments, replies, reviews or reactions, and updating or closing existing threads. A vouch, an earlier approval for a different post or permission to work on a fork does not authorize upstream communication. Read-only checks and local drafts may proceed without approval.
- Before preparing a Ghostty contribution or follow-up, read [discussion #15705](https://github.com/ghostty-org/ghostty/discussions/15705) and the [contribution plan](requirement/ghostty-contribution-plan.md). The request is closed. [@jcollie vouched for @hu13](https://github.com/ghostty-org/ghostty/discussions/15705#discussioncomment-20704155), verified in [VOUCHED.td](https://github.com/ghostty-org/ghostty/blob/main/.github/VOUCHED.td) on 2026-12-24. Do not start another vouch request. Design and PR scope still need separate confirmation.
- [@vancluever asked](https://github.com/ghostty-org/ghostty/discussions/15705#discussioncomment-20704824) why Khmer is difficult on a fixed grid and where positioning happens. [@hu13 already answered](https://github.com/ghostty-org/ghostty/discussions/15705#discussioncomment-20705024) and [invited feedback](https://github.com/ghostty-org/ghostty/discussions/15705#discussioncomment-20705069). Check for new replies before proposing further communication.
- Keep the generated-font CLI distinct from the native Zig prototype. Explain how stacked marks and natural advances can exceed cell bounds. Use same-font comparisons to show cluster mapping, glyph placement and fitting while preserving Unicode and grid columns. Report unverified behavior explicitly. Link [Khmer report #14696](https://github.com/ghostty-org/ghostty/discussions/14696) and [broader issue #5637](https://github.com/ghostty-org/ghostty/issues/5637) when relevant.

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
