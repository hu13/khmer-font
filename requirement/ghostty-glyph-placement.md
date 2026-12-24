# M2d · Khmer glyph placement in Ghostty

[Build plan](build-plan.md#2-first-end-to-end-proof-of-concept-in-ghostty) · [Live POC](../integrations/ghostty/poc.md) · [Issue #11](https://github.com/hu13/khmer-font/issues/11)

**Goal** — Fix one reproducible Khmer rendering defect at default spacing in a running Ghostty. Show which change corrected it and preserve the application's text, columns and interactions. Keep the feature opt-in.

## Approved visual reference

Follow the [current M2d acceptance plan](build-plan.md#approved-rendering-target). Natural advances and measured line clearance define the visual goal. The earlier column-mapping and glyph-fitting experiments below supply controls. Keep the native integration opt-in until the live terminal preserves grid behavior and passes the visual checks.

## Stock diagnosis

The [Z7.2 trace and controls](../integrations/ghostty/evidence/z72/) on Ghostty 44d45fd8, macOS 27.2.1 at 18 pt and 2×, narrow the vertical failure to ink height and fallback scaling. The origins for ខ្ញុំ match CoreText after rounding. This fixture cannot demonstrate a need for cluster remapping. Keep horizontal guard tests separate and use the adjacent-row atlas test for the next vertical candidate under [#28](https://github.com/hu13/khmer-font/issues/28).

The [Z7.3 stock and fitted windows](../integrations/ghostty/evidence/z73/) confirm the vertical case can pass without changing shaping or primary row metrics. At 12 and 18 pt the word no longer touches the bar stroke, yet the Khmer MN bar cell still contains four and five changed pixels respectively. Continue testing full cells under [#25](https://github.com/hu13/khmer-font/issues/25). M2d remains open for reader and interaction evidence.

## Starting evidence

The [initial trace](../integrations/ghostty/evidence/trace.txt) for `ក្រ` gives origins `[0, 0, 0]` with both mapping and forced fallback. On macOS, all four screenshot pairs from the subsequent [34-case KTE corpus](../benchmarks/results/phase-0.md#correctness) run were byte-identical at 56 × 14 cells, 18 pt and default spacing. The captures establish no visible gain. Only the three-scalar fixture was traced. We do not yet know which other runs reached Go, changed columns or hit a cache.

Keep two questions separate. Does the adapter change the intended columns when Ghostty splits a group? Does the resulting ink match the font's intended shapes and fit alongside adjacent text? A passing test for one cannot answer the other.

## What the Go CLI already does

The CLI splits work between font generation and display. Its [font builder](../internal/cells/build.go) uses the Go HarfBuzz implementation for each known group. `shape` applies advances and offsets to outlines. `spread` groups outlines whose horizontal bounds overlap or nearly touch. This is a spacing heuristic within one group. It does not test neighboring rows for actual ink collisions. `fit` distributes horizontal space, limits stretching, scales above and below the baseline separately and applies a fixed lift. `slice` cuts the result into one-column glyphs.

On [keyboard input](../cmd/khmer-font/run.go), `translateInput` forwards ordinary Khmer UTF-8, buffers incomplete sequences and decodes pasted Khmer Cells pieces. At display time the [screen model](../internal/screen/draw.go) segments application output with `khmer.Next`, which delegates to `engine.Next`. [Pieces](../internal/khmer/khmer.go) maps known groups to private-use characters in Khmer Cells. The font contains the fitted outlines. The Ghostty adapter shares segmentation and maps origins, but receives no outlines or metrics through the current ABI.

### Comparison to run after M2d.2

- [ ] For the failing sample, compare the CLI's original and fitted outline bounds with Ghostty's shaped bounds using the same source face where possible. Record each system's column allocation. Normalize font units to device pixels before comparing. Keep the CLI as a diagnostic comparison, since its font and grid can differ.
- [ ] Replay the fitting math against the **host's** available width and ascent/descent in a geometry test. Compare unmodified, translation-only and fitted variants. Check that pre-base marks, subscripts and above marks keep their attachment. Reject distortion or changes to unrelated glyphs. Use actual host metrics instead of copying Khmer Cells constants.
- [ ] If scaling is necessary, prototype a whole-group transform before rasterization and include its scale in cache identity. A bearing adjustment alone cannot shrink a glyph. Keep generated glyph slices, private-use substitution and the font builder outside the native adapter.

## M2d.1 · Reproduce and isolate

- [ ] Add a corpus runner alongside [smoke.sh](../integrations/ghostty/smoke.sh). Verify the pinned corpus checksum, preserve input order and render cases 1–12, 13–16, 17–25 and 26–34. Keep the existing cursor probe as a separate grid check. Use the [pinned native builds](../integrations/ghostty/poc.md#reproduce) without the PTY wrapper.
- [ ] Capture stock, linked-disabled, current mapping and forced fallback. Limit failure injection to its declared fixture. Use a clean session, fixed scale, hidden cursor, settled frames and identical viewport. Repeat stock to measure capture noise. Save the resolved font face and version, point size, pixel scale, cell metrics and revisions with each run.
- [ ] Start with rows 03–04 and wrapped row 14. Isolate each suspect word, then put it back between ASCII guards and occupied rows. Include `Aក្រB`, `Aស្ត្រីB`, above/below marks and one known-good control. Compare default fallback and a second Khmer-capable font separately. Increased spacing is diagnostic only.
- [ ] Draw each minimal case in an independent CoreText line with the same text, effective font, features and scale. Align the base origin and baseline. Compare relative mark positions within each group. Use the host grid for inter-group spacing. Confirm suspected defects with a Khmer reader.

**Exit** — Save one failing fixture, a known-good neighbor, matched reference crops and a written expected result. If the font or reference reproduces the defect, investigate fallback or font support before changing placement.

## M2d.2 · Find the first divergence

Trace only fixed test inputs in a dedicated harness. Use case IDs and numeric measurements. Never record arbitrary terminal content or hidden cells. Join the following observations by frame, row, run and source range on Ghostty `3b9972e41e76`.

| Stage | Record and compare |
| --- | --- |
| Grid and `src/font/shaper/run.zig` | Source scalar indices, host columns and widths, font and style boundaries, cursor splits, bypass reason and Go status. Count eligible, called, changed and skipped runs separately. |
| [Zig adapter](../bindings/zig/layout.zig) | Input columns, returned UTF-8 spans and output columns before adding codepoints. Preserve the original end column. |
| `src/font/shaper/coretext.zig` | Link CoreText UTF-16 indices to input byte ranges. Record glyph IDs, advances, positions, cluster resets and offsets before and after rounding. Allow reordered marks and many-to-one mappings. |
| `src/renderer/generic.zig` and final draw | Record shape-cache hits, grid position, raster dimensions, glyph bearings plus shaper offsets, baseline, clipping and actual drawn bounds. Convert to device pixels with one documented axis convention. Compare cold and cached draws. |

- [ ] For [#11](https://github.com/hu13/khmer-font/issues/11), try separate writes and host grapheme modes. Require a live compatible group with distinct input origins that converge under mapping. Assert the actual origins delivered to the shaper, the following column and fallback. Deliberately bypass mapping and show the assertion fails. If no such input is found, record that gap. A synthetic column map remains a unit test.
- [ ] Compare the failed sample with the reference at each stage. Use bounding boxes to flag candidates, then inspect actual ink. Overlapping rectangles and intentional joins within a Khmer syllable are insufficient evidence of a collision.

**Exit** — Identify the first incorrect value and capture a regression test that detects it. Record mapping coverage separately. If all values agree, keep the investigation open.

## M2d.3 · Prototype one correction

Choose the smallest change supported by the trace. Compare each candidate against the mapping-only build on the same fixture.

| First failure | Experiment |
| --- | --- |
| Missing scalar, incompatible run split or wrong face | Correct input retention, compatible run construction or font selection at the host. Respect redaction, style, selection and fallback boundaries. |
| Incorrect group origin | Correct the span-to-column mapping and replay both host maps through Go, C and Zig. |
| Correct native shaping, incorrect offsets | Preserve CoreText's relative glyph positions. Test a common cluster origin and round once at the final conversion. |
| Correct offsets, displaced or clipped ink | Inspect raster bearings, baseline, atlas bounds and clipping. Test a whole-group translation within the allocated cells only if it preserves mark attachment and adjacent ink. |
| Ink cannot fit the fixed grid | Record the constraint and fall back. Evaluate font sizing separately. Keep adaptive widths in [#17](https://github.com/hu13/khmer-font/issues/17). |

Keep CoreText, rasterization, caches and GPU drawing in Ghostty. Leave `khmer_layout_v1` unchanged. If a reusable calculation is demonstrated, test it first with recorded geometry in Go. Specify units, bounds, caller-owned buffers and an optional versioned interface before adding another native call. Never shift marks individually to eliminate intentional overlap. Discard partial corrections on invalid geometry or overflow.

**Exit** — The selected fixture fails on stock and mapping-only, passes with the correction and fails again when the correction is disabled. A host-only fix must be attributed to Ghostty. Record whether the library contributes independently.

## M2d.4 · Verify in the running app

- [ ] Before tuning, define the expected mark anchor or clipping boundary for each failing case and a tolerance from repeated reference renders. Report before/after pixel errors and inspect matched crops. Require a visible correction confirmed by a Khmer reader. A changed image hash alone cannot pass.
- [ ] Replay all 34 cases and the [minimum fixtures](requirements.md#minimum-fixture-set). Review every changed region. Reject missing marks, new collisions, clipped ink or changes to unaffected controls. Repeat with programming ligatures on and off, normal and alternate screens, right margins and two font sizes.
- [ ] Verify exact UTF-8 copy, search, selection, cursor, hit tests, wrapping and scrollback. Compare split writes with one write after resize, overwrite, scrolling and cache reuse. Confirm forced errors reproduce the original rendering and isolated ASCII rows make zero layout calls.
- [ ] Record frame timing and allocations for the affected paths. Carry full runtime and benchmark decisions into [#12](https://github.com/hu13/khmer-font/issues/12). Repeat from a clean build with the feature off and on.

**Exit** — Attach the reproduction command, revisions, failing test, trace, reference, paired captures, metrics and interaction results to the [POC record](../integrations/ghostty/poc.md). Keep unresolved cases explicit. Close M2 only after the four [live checks](build-plan.md#reproduce-in-the-running-terminal) and the visible correction pass. Track #11 independently until its live assertion passes.

## Review and test cadence

Submit the capture harness, tracing, correction and acceptance evidence as separate reviewable changes. Run the minimal regression and its negative control after every experiment. Run all corpus pages after every renderer change. Follow the [repository test schedule](build-plan.md#how-often-to-test) for cross-language tests, commits and clean builds. Defer Warp, SDK packaging and language changes until their existing milestones.

## M2d evidence and follow-up

The [live prototype](../integrations/ghostty/poc.md#live-natural-advances) separates horizontal position from row height. The mapping-only control preserved stock pixels. A successful group mapping therefore cannot stand in for a visible correction. Review also reproduced unwanted centering in the raster control. Keep the new origin regression tests even when evaluating the natural path.

| Open question | Required evidence |
| --- | --- |
| [Cursor and style boundaries #19](https://github.com/hu13/khmer-font/issues/19) | Verify ink, selection and copied bytes during movement and reflow. Cursor reports alone miss visual jumps. |
| [Stable row metrics #20](https://github.com/hu13/khmer-font/issues/20) | Measure ink across fonts, styles and scales. The live 76 px setting is a manual control and the offline 74 px result is sample-specific. |
| [Raster control #21](https://github.com/hu13/khmer-font/issues/21) | Trace applied and skipped transforms. Measure relative mark error from per-quad rounding before attributing a visual difference to it. |
| [OpenGL #22](https://github.com/hu13/khmer-font/issues/22) | Compile and test fallback before extending support beyond Metal. A field guard alone gives no Linux evidence. |
| [Host costs #12](https://github.com/hu13/khmer-font/issues/12) and [startup flags #13](https://github.com/hu13/khmer-font/issues/13) | Verify the startup change after integration and benchmark cold and warm frames against stock and disabled builds. |
| [Adaptive widths #17](https://github.com/hu13/khmer-font/issues/17) | Retain the existing grid until interaction and reflow tests justify changing application-visible widths. |
| [Repeatability #23](https://github.com/hu13/khmer-font/issues/23) | Resolve the [cross-build PNG differences](../integrations/ghostty/poc.md#live-results-for-34-samples) before treating page counts as stable. |

## Automatic grid and repeatability results

The [live checks](../integrations/ghostty/poc.md#live-clearance-checks) supersede the assumption that a manual 59% adjustment is needed. The opt-in 18 pt Khmer MN grid expanded to 93 px, leaving at least 12 px between visible rows. At 24 pt bold and 32 pt bold italic the minima were 16 and 20 px. These are results for requested styles. Unchanged Khmer-only pages with SGR italic require [#24](https://github.com/hu13/khmer-font/issues/24). The Khmer Sangam MN probe fell back despite extra height, so the horizontal constraint in [#17](https://github.com/hu13/khmer-font/issues/17) remains separate. Validate scale changes and user interaction under [#20](https://github.com/hu13/khmer-font/issues/20) and [#19](https://github.com/hu13/khmer-font/issues/19).

For [#23](https://github.com/hu13/khmer-font/issues/23), reran all four pages at 18 pt with 48, 76 and automatic 93 px steps. Each configuration matched across at least two launches per build and a fresh checkout of Ghostty 3b9972e41e76 built with the same patch on macOS arm64. All 12 full-frame comparisons matched. The [SHA-256 values](../benchmarks/results/ghostty-row-hashes.json) cover decoded row-major RGBA bytes for pages in corpus order. They are environment-specific.

Of the earlier 16 candidate captures, 13 matched the rerun. The default-height outlier had three small dots at x=615–633, y=4–8. The two remaining outliers differed within the top 156 pixels. Their precise cause is unresolved. Keep full-frame comparisons and record the differing rectangles on failure. Do not mask the top rows or attribute every mismatch to the shaper. M2d remains open.

## Sample 14 correction after 6d3fae3

The earlier repeated 93 px grid passed vertical checks despite visibly wrong word spacing. Require [the horizontal regression](../integrations/ghostty/poc.md#sample-14-word-spacing) too. The 18 pt automatic mode now measures a 36 px em and 76 px row on the pinned Mac. The prior clean-build hashes document the old patch only. Repeat clean-build checks before M2d sign-off. Verify cursor and selection through the shifted space under [#19](https://github.com/hu13/khmer-font/issues/19) and track the earlier terminal wrap under [#17](https://github.com/hu13/khmer-font/issues/17).

## Short phrases with insufficient columns

Sample 14 alone missed a fallback on sample 1. Require [both word widths and the separator](../integrations/ghostty/poc.md#sample-1-short-phrase) in the 18 pt regular check. The bounded shift into leading whitespace is opt-in. Verify that cursor and selection movement does not cause jumps under [#19](https://github.com/hu13/khmer-font/issues/19). Unpadded phrases and general width allocation remain under [#17](https://github.com/hu13/khmer-font/issues/17).

## Single-word spacing

The two-word condition in c8672d3 missed [sample 6](../integrations/ghostty/poc.md#sample-6-single-word). Check all four internal gaps alongside the existing sample 1 and 14 checks. Retain the half-cell limit and require multiple mapped origins for a single word. Track transitions to cursor and selection rows in [#19](https://github.com/hu13/khmer-font/issues/19) and cases without padding in [#17](https://github.com/hu13/khmer-font/issues/17).

## Review follow-up on interaction and size

The [cursor and style experiments](../integrations/ghostty/poc.md#cursor-movement-and-available-space) supersede the row-wide exclusion and half-cell limit described above. Keep the old sample 1, 6 and 14 screenshots as regression controls. Require distant cursor movement to preserve pixels, with unit tests for inclusive selection boundaries. Include column zero, single-space, colored and occupied-neighbour cases. Separate horizontal checks at each requested size and style from evidence of actual style selection [#24](https://github.com/hu13/khmer-font/issues/24).

M2d remains open. Verify actual ink and hit targets in [#25](https://github.com/hu13/khmer-font/issues/25), intersecting cursor and selection movement in [#19](https://github.com/hu13/khmer-font/issues/19), and constrained grid behavior in [#17](https://github.com/hu13/khmer-font/issues/17). Report the distinct overflow benchmark paths separately from [live performance](https://github.com/hu13/khmer-font/issues/12).

## Occupied boundary evidence at 80dc6d7

The [M2e comparison](../benchmarks/results/m2e.md) supersedes the earlier inference from a missing blank column. At 18 pt, the separate sample 6 and regular bar masks shared five pixels, and the paired rendering changed the bar region in both builds. Require `make ghostty-ink` alongside the spacing checks. The initial diagnostic recorded failures without rejecting the capture. The regression below now enforces the result. A positive result requires unchanged neighbour pixels and verified boundary hits under [#25](https://github.com/hu13/khmer-font/issues/25). Full-word selection and private copy passed in three builds, including a mixed-text resize. Partial drags and intersecting cursor motion remain under [#19](https://github.com/hu13/khmer-font/issues/19).

## Sample 6 right edge at 3707caa

The [occupied-cell regression](../benchmarks/results/occupied.md) supersedes the 18 pt bar failure for the tested word. Run `make ghostty-ink` at 18, 24 and 32 pt. Reject a changed bar, shared foreground pixels, a mismatched composite or a missing or distorted inner gap. A previous attempt fit grid-aligned glyphs and cleared the bar while merging the first two letters. The current path keeps native pen positions through the bounded whole-run adjustment. Confirm the original four corpus pages independently.

The scope is an undecorated word before an occupied cell in the pinned macOS Metal build. Keep [#25](https://github.com/hu13/khmer-font/issues/25) open for other glyph bearings, decorated text, fallback faces, scale changes and unsupported runs. Keep [#19](https://github.com/hu13/khmer-font/issues/19) open for visual stability during intersecting drags and cursor movement.

### Protect both edges after rasterization

At [c08d117](../benchmarks/results/guard.md), advance eligibility alone proved insufficient. A 132 px allocation can admit 141.03125 px of advances yet encounter a 146 px bitmap span. A negative left bearing can also cross the boundary while the right edge fits. Check both raster edges after shaping. Preserve spacing with translation or uniform scaling whenever possible. Check the fallback separately for visible cropping and overlap. Recoverable Go panics in placement and source queries must return KHMER_INTERNAL and clear the required count. The caller discards any output on internal failure.

Compare whole adjacent cells against a separate control, using the terminal's cursor reports and zero window padding. Keep samples 24 and 25 in the output even though the preceding bar can become the base. Test each again with ក supplied. [#25](https://github.com/hu13/khmer-font/issues/25) covers standalone marks, fallback fidelity and the remaining hit tests.

## Hidden cursor regression

The earlier distant-cursor checks left a gap. At `2aa98be` the shared
renderer used a hidden cursor's viewport column when splitting runs and
reserving padding. On the pinned 2× Mac at 8 pt, editing a single ASCII
cell on row 40 changed unrelated Khmer ink. The [dynamic fixture](../benchmarks/results/dynamic.md)
uses DECTCEM to hide the cursor, alternates A and B in column 1, then
compares the result with identical text initially written in full. At
80 columns, the mixed row differed in x = 690–752 and the dense row in
x = 26–749, both at y = 1413–1429 (inclusive device pixels).

| 80 columns | Initial | After edits | Corrected, both states |
|---|---|---|---|
| Mixed | [Initial](../integrations/ghostty/evidence/hidden-cursor/old-mixed-initial.png) | [Edited](../integrations/ghostty/evidence/hidden-cursor/old-mixed-edit.png) | [Stable](../integrations/ghostty/evidence/hidden-cursor/fixed-mixed.png) |
| Dense | [Initial](../integrations/ghostty/evidence/hidden-cursor/old-dense-initial.png) | [Edited](../integrations/ghostty/evidence/hidden-cursor/old-dense-edit.png) | [Stable](../integrations/ghostty/evidence/hidden-cursor/fixed-dense.png) |

Require hidden cursor movement to leave Khmer placement unchanged with
identical cells. The shared patch omits cursor boundaries on Khmer rows
only while the terminal cursor mode is hidden. Blink phase and window
focus do not control this decision. Visible cursor and selection behavior,
including hide/show transitions, still need the interaction checks in
[#19](https://github.com/hu13/khmer-font/issues/19).

The 120-column background check against the approved images matched 11
of 12 captures. In the [comparison](../integrations/ghostty/evidence/hidden-cursor/review.html),
only shared mixed changed, within x = 960–1022 and y = 1413–1429.
Previously 39 of the 40 identical input rows matched row 1. Now all 40
match. Preserve the original approval for version 1. The candidate needs
review before promotion.

### Plain Khmer numerals at 15 pt

The [digit captures](../benchmarks/results/digits.md) revise the earlier assumption that keeping a fallback inside the occupied span was sufficient. At 2× in Khmer MN, cropping the bitmap removes the right stem of ៣ in `២ + ៣ = ៥`. Fitting only the entire number also lets adjacent digits touch. For a natural run consisting entirely of unmarked Khmer digits, keep each supported grayscale bitmap intact and fit it horizontally within its own cell. Leave one device pixel free on the right in multi-digit runs. Keep existing cluster handling for other text. This exception allows stronger horizontal compression than the normal word limit. Verify the three stems, separation and adjacent bar pixels with [digits.py](../integrations/ghostty/digits.py). Other scales, faces and interaction coverage remain under [#25](https://github.com/hu13/khmer-font/issues/25).

### Unseparated Khmer text on the playground scroll page

The [row 007 comparison](../benchmarks/results/dense-spacing.md) revises the assumption that exceeding the blank allowance always requires the host's grid fallback. The fallback split repeated សក្តានុពល internally and joined adjacent glyphs. A bounded uniform transform can preserve all twelve repetitions. Verify 60 groups of visible ink on this 15 pt fixture and unchanged pixels in row 008 and the other controls. Keep the [new dense 8 pt candidate](../integrations/ghostty/evidence/dense-spacing/dense-8pt.png) separate from the approved M6 set until reviewed. The prior mixed-text difference remains. Continue to check other scales and edge cases under [#25](https://github.com/hu13/khmer-font/issues/25) and dynamic performance under [#12](https://github.com/hu13/khmer-font/issues/12).
