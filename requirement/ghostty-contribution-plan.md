# Ghostty contribution plan

[Build plan](build-plan.md) · [Fork tracker #28](https://github.com/hu13/khmer-font/issues/28) · [Ghostty issue #5637](https://github.com/ghostty-org/ghostty/issues/5637) · [Khmer report #14696](https://github.com/ghostty-org/ghostty/discussions/14696)

**Upstream work paused (2026-12-24).** In [@vancluever’s follow-up](https://github.com/ghostty-org/ghostty/discussions/15705#discussioncomment-20706565), he confirmed the Khmer explanation was sufficient and asked us to wait while he checks for overlap with the [core team’s RTL/BiDi work](https://github.com/ghostty-org/ghostty/issues/1442#issuecomment-7260668281). Resume the Ghostty contribution only after maintainers clarify scope. Keep existing tests and captures as references. The hold does not change the measured results or the local Balanced preference. The maintainer is removing PDF attachments. Keep any future approved reply short, using inline images or video only if needed.

**First deliverable after clearance** — Replay the Khmer fixtures on the agreed revision. If a failure remains, isolate it in a regression test and find the smallest native Zig change that makes it pass. A Ghostty reviewer should be able to reproduce the bug without installing Go, our CLI or a patched font.

## RTL/BiDi overlap review

The [core team’s announcement](https://github.com/ghostty-org/ghostty/issues/1442#issuecomment-7260668281) establishes who will lead the work. The [Khmer follow-up](https://github.com/ghostty-org/ghostty/discussions/15705#discussioncomment-20706565) identifies possible overlap. The implementation details below are questions to check against the eventual design. Ghostty has not committed to a particular pipeline or library in those comments.

**Direction and placement solve different problems.** Right-to-left (RTL) scripts include Hebrew and Arabic. Bidirectional (BiDi) text can mix those scripts with English, Khmer, numbers and punctuation on one line. For example, in `User: שלום 123`, the Hebrew reads right to left while the digits retain their order. The [Unicode Bidirectional Algorithm](https://www.unicode.org/reports/tr9/) determines display order from logical text. A terminal also needs to relate screen positions back to the cells the application addresses.

Khmer reads left to right. Even with correct display order, a subjoined consonant or vowel can extend outside its assigned cells. On [Ghostty 44d45fd8 with Khmer MN at 18 pt and 2×](../integrations/ghostty/evidence/z72/), the independent shapers agreed on glyph origins, yet the ink for ខ្ញុំ exceeded the row height. Directional reordering alone cannot resolve that collision.

| Potential shared work | What to verify for Khmer |
| --- | --- |
| Run boundaries and shaping | Does segmentation preserve the base and marks of ក្រ across directional boundaries and compatible style runs? |
| Logical cells and visual positions | Can we reuse the host’s source indices for reordered or zero-advance marks? Check cursor placement, mouse selection and copying in mixed text. |
| Glyph placement and drawing | Where can a run preserve natural advances while keeping ink out of the bar cell in សក្តានុពល&#124;? Check vertical clearance independently. |
| Cache invalidation | After an edit, wrap or resize, do changed direction, run boundaries or fitting parameters trigger the right redraws? |

### After maintainers clarify scope

1. Record the design reference, target revision, supported backends and permitted work in [fork tracker #28](https://github.com/hu13/khmer-font/issues/28). Identify which responsibilities Ghostty already handles before adapting any Balanced code.
2. Replay [the corpus](../integrations/ghostty/playground/mixed-khmer.txt) at default spacing first. Add a mixed line such as `Aក្រB שלום 123` and verify logical copy order, cursor and selection after wrapping and resizing. Test the optional 20% profile separately.
3. If upstream already handles the cases, offer the fixtures, benchmarks and native-reader findings with human approval. Otherwise isolate the remaining failure in spacing, ink containment or fallback metrics. Reuse the host’s mapping and shaping wherever possible.

## Z7 checkpoints

**Local reference for the overlap review** — The owner selected [Balanced](../balanced-engine.md) after reviewing the vertical-only Z7.3 results. Use the full native placement path and 20% height profile as a comparison for Z7.4 after [scope clarification](#after-maintainers-clarify-scope). Rebuild on the target Ghostty revision and compare with stock at matched height, then show the cost in visible rows against default spacing. Check 12 and 18 pt, dense paragraphs, occupied bars and mixed runs. The [earlier measurements](../benchmarks/results/zig-native/balanced/m6/) apply to Ghostty 3b9972e41e76. The [three-file experiment](../integrations/ghostty/evidence/z73/) remains a diagnostic control. Choosing Balanced does not establish upstream scope, approval or a new Ghostty default.

- [x] **Z7.1 · Vouch and technical explanation.** [@jcollie vouched for @hu13](https://github.com/ghostty-org/ghostty/discussions/15705#discussioncomment-20704155). [@vancluever asked about fixed cells and font installation](https://github.com/ghostty-org/ghostty/discussions/15705#discussioncomment-20704824). [The owner’s reply and slides](https://github.com/ghostty-org/ghostty/discussions/15705#discussioncomment-20705024) explain the native Zig prototype. No maintainer has confirmed the design or patch scope in that thread.
- [x] **Z7.2 · Clean reproduction and diagnosis.** [Stock evidence](../integrations/ghostty/evidence/z72/) reproduces adjacent-row overlap before GPU drawing. Fallback sizing amplifies a natural ink-height mismatch. The independent shapers agree on the mark origins. The horizontal case remains under [#25](https://github.com/hu13/khmer-font/issues/25).
- [x] **Z7.3 · Native regression test and minimal fix.** The [three-file candidate](../integrations/ghostty/z73/khmer-fit.patch) applies to 44d45fd8. [The same native test](../integrations/ghostty/evidence/z73/test.txt) fails on stock, passes with the candidate and fails after reversing only the fix. Scope is the vertical fixture with CoreText on macOS. No Go, CLI, instrumentation or Balanced configuration enters the patch.
- [ ] **Z7.4 · Balanced validation (paused).** Run the [interaction and performance checks](#4-verify-the-candidate) on the selected native Balanced implementation. Compare uninstrumented ASCII iteration and shaping with stock and profile the disabled path under [#12](https://github.com/hu13/khmer-font/issues/12). Obtain owner review under [#19](https://github.com/hu13/khmer-font/issues/19). For shared code, cover Linux under [#22](https://github.com/hu13/khmer-font/issues/22).
- [ ] **Z7.5 · Upstream readiness (paused).** Record the maintainer scope decision, actual backend coverage and AI disclosure in [#28](https://github.com/hu13/khmer-font/issues/28). Keep upstream posting and PR submission subject to explicit authorization.

### Fixed-height candidate

[Z7.3 captures and limitations](../integrations/ghostty/evidence/z73/) on macOS 27.2.1 at 2× revise the earlier assumption that a separate shaping path might be necessary for the vertical case. Line-height normalization alone left the bottom mark outside the row. A fallback-specific baseline plus that normalization removed the measured vertical overlap at 12 and 18 pt in both tested families. The change is intentionally limited to Khmer MN and Khmer Sangam MN. Family-specific handling is a proposed trade-off pending review. It does not fix every horizontal bearing or prove the preferred size for readers. [Glyph benchmarks](../benchmarks/results/z73/) are separate from the live acceptance run.

### What the comparison establishes

The CLI [builds a custom font](../internal/cells/build.go) and substitutes display pieces. The native prototype maps clusters and [places shaped glyphs](../bindings/zig/khmer_native.zig) inside Ghostty. It also [scales the Khmer face and adjusts its baseline](../bindings/zig/ink.zig). Both windows in the [archived comparison](../balanced-engine.pdf) used Khmer MN at 18 pt, 52 columns and 20% extra row height. The smaller glyphs leave more clearance with the same column boundaries. This comparison demonstrates the combined prototype effect. It cannot isolate one positioning fix or establish default-spacing behavior.

The branch review at `328b81a` raised two distinct concerns. The full prototype changes several stages at once, and [background performance](../benchmarks/results/zig-native/balanced/m6/README.md#full-redraw-diagnostics) still needs investigation. Neither blocks a clean reproduction. Keep the upstream work focused on the earliest confirmed divergence.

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

The pinned host is [Ghostty 3b9972e41e76](https://github.com/ghostty-org/ghostty/tree/3b9972e41e7644502d808d324c3ba61697d490cd). Main was [44d45fd82867](https://github.com/ghostty-org/ghostty/commit/44d45fd828674ec65077366c9aa725a7e4741c71) on 2026-12-24. The only intervening change added hu13 to the vouch registry. Keep existing measurements attributed to the pin. Refresh main before the clean run and record its exact SHA. Record the effective font and version, grid size, scale, toolchain, build mode and configuration.

- [x] At 18 pt, 2×, Khmer MN and default spacing, print the following rows in a clean terminal. Compare the same text in an independent CoreText line. Use the terminal to determine cell positions and the reference to check glyph attachment.

```sh
printf '%s\n' 'សក្តានុពល|' 'សក្តានុពល ' '      |' 'Aក្រB' 'ខ្ញុំ' 'ដំណើរ'
```

- [x] Print ខ្ញុំ above a blank row and then above ក្រ in the same column. Compare with the same rows rendered separately. Use a base consonant alone as a control. Record row bounds and any overlap, and check whether the baseline, glyph offsets or fallback face explain the difference.
- [x] Measure the bar column using a cursor position report. Adjust the spaces in the bar-only control if the host reserves a different width. Compare the entire bar cell and the word alone, including both bearings. Repeat with a left guard.
- [ ] Record the project owner’s [native Khmer review](#native-khmer-review) of the new captures under [#19](https://github.com/hu13/khmer-font/issues/19).
- [x] Trace only fixture data through UTF-8, grid cells, resolved face, run boundaries, glyph indices, advances, offsets and final painted bounds. Identify the first stage that diverges. Repeat with programming ligatures disabled and one other Khmer-capable font.
- [x] Retain the failing case and one passing control. If these inputs pass, reduce another case from [the Khmer report](https://github.com/ghostty-org/ghostty/discussions/14696). If only our fork fails, fix it here and stop the upstream proposal.

**Clean run, 2026-12-24.** [Results and reproduction](../integrations/ghostty/evidence/z72/) on 44d45fd82867 supersede the instrumented screenshot as the basis for diagnosis. The stock library in a background Swift window shows 45 shared foreground pixels. The independent native test fails with 42 shared atlas pixels and passes the base control. Turning off fallback normalization reduces the failure to 7. Restoring it returns 42. A 64.09 px cluster at nominal size cannot fit a 48 px row by repositioning alone. This revises the earlier focus on mapping for this fixture. A general fallback policy is still open under [#20](https://github.com/hu13/khmer-font/issues/20).

**Earlier default-spacing reproduction, 2026-12-24.** The [stock corpus screenshot](../integrations/ghostty/evidence/stock-khmer-18pt/ghostty-stock-corpus.png) shows crowded marks crossing row boundaries. In the [isolated examples](../integrations/ghostty/evidence/stock-khmer-18pt/ghostty-stock-words.png), the first ខ្ញុំ extends into the blank row below. This adds stock-renderer evidence beyond the earlier prototype-only observations. It does not establish whether shaping, fallback metrics or raster placement is responsible. Use [corpus.txt](../integrations/ghostty/evidence/stock-khmer-18pt/corpus.txt) or [words.txt](../integrations/ghostty/evidence/stock-khmer-18pt/words.txt) with one blank row above and below. Ghostty `3b9972e41e76`, stock renderer with background and timing instrumentation, macOS 27.2.1 arm64, CoreText/Metal, Khmer MN fallback, 18 pt at 2×, 64 columns, 48 pixels per row, default spacing, user config disabled. The follow-up is tracked under [#28](https://github.com/hu13/khmer-font/issues/28).

**Why this comes first.** The [initial trace](ghostty-glyph-placement.md#starting-evidence) produced the same origins for ក្រ with mapping and forced fallback. The [bar collision](../benchmarks/results/occupied.md) was measured during prototype development. Neither result proves a stock cluster bug. The [digit](../benchmarks/results/digits.md) and [dense text](../benchmarks/results/dense-spacing.md) cases are regression controls until independently reproduced upstream.

## 2. Agree on scope with maintainers

- [ ] Recheck [CONTRIBUTING.md](https://github.com/ghostty-org/ghostty/blob/main/CONTRIBUTING.md), [AI_POLICY.md](https://github.com/ghostty-org/ghostty/blob/main/AI_POLICY.md), current work on #5637 and existing PRs.
- [x] Verify [@hu13 in the vouch registry](https://github.com/ghostty-org/ghostty/blob/main/.github/VOUCHED.td). In [#15705](https://github.com/ghostty-org/ghostty/discussions/15705), @vancluever asked about monospace constraints and font installation. [The reply and matched-font deck](https://github.com/ghostty-org/ghostty/discussions/15705#discussioncomment-20705024) explain the Zig positioning prototype. Follow up with new evidence under [#28](https://github.com/hu13/khmer-font/issues/28).
- [ ] After clearance and explicit human approval, bring a remaining finding to the existing issue or discussion. Show the minimal input, actual and expected output, the first divergence and the unchanged grid. Ask whether a narrow backend fix is welcome and which other scripts should be controls. Use a discussion for new design questions. Avoid duplicate reports and design-only PRs.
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
- [ ] Use background windows for diagnostics. Confirm the approved visual comparisons and perform the foreground acceptance run separately. The prototype’s [mixed](../integrations/ghostty/evidence/hidden-cursor/review.html) and [dense](../integrations/ghostty/evidence/dense-spacing/dense-8pt.png) candidates still need review. The [Balanced scrolling and redraw measurements](../benchmarks/results/zig-native/balanced/m6/README.md) leave [#12](https://github.com/hu13/khmer-font/issues/12) open. Collect fresh evidence for the native patch before recommending default behavior.

## 5. Submit and maintain

- [ ] Prepare a concise PR against the agreed Ghostty base. Reference #5637 and #14696, identify the exact defect and scope, and avoid claiming the entire multi-script issue is resolved.
- [ ] Include the reproduction, same-settings before/after captures, independent reference, source of the regression test, commands, backend matrix, performance summary, limitations and AI disclosure. Link larger artifacts on the fork. Confirm native-speaker review and the contributor’s vouch.
- [ ] Rebase before submission, rerun affected checks, and record the exact tested SHA. Recheck those results after review changes. Keep unverified or regressing paths experimental.
- [ ] After merge, record the upstream commit and first containing release. Replay the corpus against that release before retiring any equivalent downstream patch. If maintainers decline, record the reason and keep the opt-in build reproducible.

**Done** means a specific upstream regression is fixed, tested and traceable to a merged Ghostty commit. Track further work on dense text, metrics, GPU fitting and backend parity separately under [#28](https://github.com/hu13/khmer-font/issues/28), [#20](https://github.com/hu13/khmer-font/issues/20), [#21](https://github.com/hu13/khmer-font/issues/21) and [#22](https://github.com/hu13/khmer-font/issues/22).
