# Ghostty contribution plan

[Build plan](build-plan.md) · [Fork tracker #28](https://github.com/hu13/khmer-font/issues/28) · [Ghostty issue #5637](https://github.com/ghostty-org/ghostty/issues/5637) · [Khmer report #14696](https://github.com/ghostty-org/ghostty/discussions/14696)

**First deliverable** — A regression test that fails in unmodified Ghostty, plus the smallest native Zig change that makes it pass. A Ghostty reviewer should be able to reproduce the bug without installing Go, our CLI or a patched font.

**Status on 2026-12-24** — [@jcollie vouched for @hu13](https://github.com/ghostty-org/ghostty/discussions/15705#discussioncomment-20704155). This resolves contributor eligibility. Upstream design and PR scope remain open. The first decision is whether an existing Ghostty shaping path can fix one visible defect while retaining the terminal grid.

## Native Khmer review

The project owner is a native Khmer speaker and serves as the primary reviewer for Khmer legibility. A second reader is optional. When reporting results upstream, identify this as project-owner review.

The owner flagged the clipped right stroke of [៣](../benchmarks/results/digits.md) and the uneven spacing in [row 007](../benchmarks/results/dense-spacing.md). The earlier [M6 approval](build-plan.md#6-decide-whether-to-keep-go) covers the original 8 pt captures only. The revised mixed and dense captures and the future native Zig candidate still need explicit review.

For each comparison, record the tested commit, text, font, size, capture links and the owner's verdict on legibility, mark attachment and spacing. Keep automated geometry checks separate from that verdict.

## Relationship to the build plan

The [native Zig experiment](build-plan.md#native-zig-experiment) measures parity with the prototype. Its complete patch is a diagnostic control. Extract only the smallest demonstrated fix for Ghostty.

| Build milestone | Contribution work | Evidence to carry forward |
| --- | --- | --- |
| M1 and M2d | Reproduce a stock defect and locate its first cause | Minimal Unicode fixture, reference rendering and a failing host test |
| M2e | Compare the Go experiment with a native Zig candidate | Identical source ranges and an explanation of any placement differences |
| M3 | Test the affected host paths and failure cases | Interaction results, cache behavior and regression tests |
| M6 | Measure the exact candidate reviewers would build | Matched release results and any unverified cases |

The [shared Go engine](architecture.md) remains our independent implementation and comparison tool. The native candidate is a separate experiment on a Ghostty branch. It adds no Go runtime, C ABI, plugin loader or public configuration surface. A successful Zig change would leave the Go project’s M6 language decision open. Warp remains paused. M5 packaging and M7 release work proceed separately.

## 1. Prove the bug in stock Ghostty

Start from [Ghostty 3b9972e41e76](https://github.com/ghostty-org/ghostty/tree/3b9972e41e7644502d808d324c3ba61697d490cd) and record the current upstream main SHA. Repeat on current main if it has moved. Our comparison baseline is [khmer-font 9855ac5](https://github.com/hu13/khmer-font/commit/9855ac5), built on macOS 27.2.1 arm64 with CoreText and Metal. Record the effective font and version, grid size, scale, toolchain, build mode and configuration.

- [ ] At 18 pt, 2×, Khmer MN and default spacing, print the following rows in a clean terminal. Compare the same text in an independent CoreText line. Use the terminal to determine cell positions and the reference to check glyph attachment.

```sh
printf '%s\n' 'សក្តានុពល|' 'សក្តានុពល ' '      |' 'Aក្រB' 'ខ្ញុំ' 'ដំណើរ'
```

- [ ] Measure the bar column using a cursor position report. Adjust the spaces in the bar-only control if the host reserves a different width. Compare the entire bar cell and the word alone, including both bearings. Repeat with a left guard. Record the project owner’s [native Khmer review](#native-khmer-review).
- [ ] Trace only fixture data through UTF-8, grid cells, resolved face, run boundaries, glyph indices, advances, offsets and final painted bounds. Identify the first stage that diverges. Repeat with programming ligatures disabled and one other Khmer-capable font.
- [ ] Retain the failing case and one passing control. If these inputs pass, reduce another case from [the Khmer report](https://github.com/ghostty-org/ghostty/discussions/14696). If only our fork fails, fix it here and stop the upstream proposal.

**Why this comes first.** The [initial trace](ghostty-glyph-placement.md#starting-evidence) produced the same origins for ក្រ with mapping and forced fallback. The [bar collision](../benchmarks/results/occupied.md) was measured during prototype development. Neither result proves a stock cluster bug. The [digit](../benchmarks/results/digits.md) and [dense text](../benchmarks/results/dense-spacing.md) cases are regression controls until independently reproduced upstream.

## 2. Agree on scope with maintainers

- [ ] Recheck [CONTRIBUTING.md](https://github.com/ghostty-org/ghostty/blob/main/CONTRIBUTING.md), [AI_POLICY.md](https://github.com/ghostty-org/ghostty/blob/main/AI_POLICY.md), current work on #5637 and existing PRs.
- [x] Verify [@hu13 in the vouch registry](https://github.com/ghostty-org/ghostty/blob/main/.github/VOUCHED.td). In [#15705](https://github.com/ghostty-org/ghostty/discussions/15705), @vancluever asked about monospace constraints and font installation. [The reply and matched-font deck](https://github.com/ghostty-org/ghostty/discussions/15705#discussioncomment-20705024) explain the Zig positioning prototype. Follow up with new evidence under [#28](https://github.com/hu13/khmer-font/issues/28).
- [ ] Bring one new finding to the existing issue or discussion. Show the minimal input, actual and expected output, the first divergence and the unchanged grid. Ask whether a narrow backend fix is welcome and which other scripts should be controls. Use a discussion for new design questions. Avoid duplicate reports and design-only PRs.
- [ ] Review the [maintainer’s grid constraint](https://github.com/ghostty-org/ghostty/issues/5637#issuecomment-3098294181) and [merged shaping examples](https://github.com/ghostty-org/ghostty/pull/10332). Record the agreed scope, backend and test expectations in [#28](https://github.com/hu13/khmer-font/issues/28). These precedents do not imply approval of our design.

The contributor must understand and explain the implementation, review and edit any AI-assisted public text, and disclose tools and extent of assistance, including Codex and Claude where used. Use real captures of fixed fixtures. Ghostty prohibits AI-generated media. This document is an internal plan. Upstream communication and publication require separate authorization.

## 3. Choose one first PR

Choose the earliest proven cause. The rows below are alternatives. Each later change needs its own failing case and scope decision.

| Observation | Smallest candidate | Reason to split or stop |
| --- | --- | --- |
| A scalar is already absent from the grid | Reduce a terminal input test and discuss the terminal layer | A shaper cannot recover missing input |
| A compatible cluster crosses an unintended run boundary | Correct the specific split in the run iterator | Preserve face, style, selection and privacy boundaries |
| Native shaping is correct but the host resets the mark origin | Preserve relative positions in the affected shaper | Leave glyph advances, grid widths and drawing unchanged where possible |
| Positions are correct until rasterization | Demonstrate the ink bounds and agree on an overflow policy first | Separate GPU transforms, row metrics and font fallback from shaping |

- [ ] Create a small branch from current Ghostty main in a separate checkout. Follow [Ghostty’s development guide](https://github.com/ghostty-org/ghostty/blob/main/HACKING.md). Commit a deterministic native regression test, then the fix. Run `zig build test -Dtest-filter=Khmer` for tests named Khmer and `zig build test` with the required Zig version. Verify that disabling or reverting the fix alone restores the failure.
- [ ] Compare stock, the native candidate and our Go prototype at matched settings. Inspect disagreements against the actual font and reader feedback. Avoid copying the experimental patch stack, benchmark probes, generated fonts or machine-specific screenshots into Ghostty.
- [ ] Prefer an existing shaping invariant over script-specific rules. Test other scripts affected by the change, including one existing Indic fixture, ASCII ligatures and emoji. Keep a backend-specific fix local unless the same failure is demonstrated elsewhere.

## 4. Verify the candidate

Apply [R1–R7](requirements.md) and the [live checks](build-plan.md#reproduce-in-the-running-terminal). Mark missing evidence explicitly. The following are our review criteria, not official Ghostty thresholds.

| Check | Passing evidence |
| --- | --- |
| Text and grid | UTF-8 copy, search and scrollback match input. Cursor reports, following ASCII columns, wrapping and mouse hits match stock. Check partial selections and visible, hidden and moving cursors. [#19](https://github.com/hu13/khmer-font/issues/19) · [#25](https://github.com/hu13/khmer-font/issues/25) |
| Placement | Marks remain attached after split writes, overwrite, resizing and scrolling. Adjacent bars are unchanged. Test `២ + ៣ = ៥`, `៣៣៣`, twelve repeats of `សក្តានុពល` and a trailing zero-advance mark. Include the [overhang cases](../benchmarks/results/placement-review.md). |
| Boundaries | Verify resolved faces for bold and italic, fallback, redaction, cursor and selection splits, oversized runs and unsupported glyphs. Preserve native fallback. [#14](https://github.com/hu13/khmer-font/issues/14) · [#24](https://github.com/hu13/khmer-font/issues/24) |
| Backends | Run macOS CoreText/Metal and Linux HarfBuzz/OpenGL for shared changes. Record platform limits for backend-local changes. [#22](https://github.com/hu13/khmer-font/issues/22) |
| Real applications | Check plain shell output, a Vim edit and a tmux redraw with the same guarded fixture. Record versions, dimensions and any differences. |

### Performance and visual acceptance

- [ ] Benchmark every changed hot path. Compare matched release builds of stock, the candidate disabled and enabled. Use a test-only bypass when needed. Keep the Go prototype as a separate comparison. Measure cold and warm cache behavior and invalidation after font, style, scale, text and grid changes.
- [ ] Follow [M6](build-plan.md#6-decide-whether-to-keep-go) for at least ten interleaved trials per case with ASCII, mixed and dense text, including scrolling, edits, unchanged frames and full redraws. Preserve raw samples, host details, median, p95, cache counts, allocations and native calls in [benchmarks/results](../benchmarks/results/). Require zero extra ASCII allocations and engine calls. Investigate repeatable ASCII regressions above 5% and require a 40-row redraw p95 increase below 2 ms against disabled.
- [ ] Use background windows for diagnostics. Confirm the approved visual comparisons and perform the foreground acceptance run separately. The prototype’s [mixed](../integrations/ghostty/evidence/hidden-cursor/review.html) and [dense](../integrations/ghostty/evidence/dense-spacing/dense-8pt.png) candidates still need review. Its [scrolling results](../benchmarks/results/scroll.md) leave [#12](https://github.com/hu13/khmer-font/issues/12) open. Collect fresh evidence for the native patch before recommending default behavior.

## 5. Submit and maintain

- [ ] Prepare a concise PR against the agreed Ghostty base. Reference #5637 and #14696, identify the exact defect and scope, and avoid claiming the entire multi-script issue is resolved.
- [ ] Include the reproduction, same-settings before/after captures, independent reference, source of the regression test, commands, backend matrix, performance summary, limitations and AI disclosure. Link larger artifacts on the fork. Confirm native-speaker review and the contributor’s vouch.
- [ ] Rebase before submission, rerun affected checks, and record the exact tested SHA. Recheck those results after review changes. Keep unverified or regressing paths experimental.
- [ ] After merge, record the upstream commit and first containing release. Replay the corpus against that release before retiring any equivalent downstream patch. If maintainers decline, record the reason and keep the opt-in build reproducible.

**Done** means a specific upstream regression is fixed, tested and traceable to a merged Ghostty commit. Track further work on dense text, metrics, GPU fitting and backend parity separately under [#28](https://github.com/hu13/khmer-font/issues/28), [#20](https://github.com/hu13/khmer-font/issues/20), [#21](https://github.com/hu13/khmer-font/issues/21) and [#22](https://github.com/hu13/khmer-font/issues/22).
