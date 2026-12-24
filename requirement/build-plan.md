# Build plan

[Overview](README.md) · [Requirements](requirements.md) · [Library design](architecture.md)

Each phase should produce a reviewable change on the fork. The [presentation](../presentation.md) summarizes the rendering experiments. The full M6 host benchmarks remain open. **[Z7.4 and Z7.5](ghostty-contribution-plan.md#z7-checkpoints) are on hold** pending maintainer guidance on overlap with RTL/BiDi.

Follow the [Ghostty contribution plan](ghostty-contribution-plan.md) alongside M1–M3 and M6. [Fork issue #28](https://github.com/hu13/khmer-font/issues/28) tracks the first native Zig regression test and minimal upstream candidate. The shared Go engine stays independent and Warp remains paused.

## Milestones and verification

Each phase ends with a verifiable result. Check a milestone only when the phase exit criteria pass on the recorded revision. A checked box links to evidence for that revision, and a later regression reopens the affected milestone until the fix passes.

- [x] [M0 · External reference](#0-evaluate-existing-engines) — [Pinned KTE comparison, discrepancies and measurement gaps](../benchmarks/results/phase-0.md)
- [ ] [M1 · Reproducible baseline](#1-establish-a-reference) — Go test log, fixtures that detect deliberate failures and unmodified Ghostty captures
- [ ] [M2 · Live Ghostty POC](#2-first-end-to-end-proof-of-concept-in-ghostty) — All four live checks and a [verified glyph placement correction](ghostty-glyph-placement.md)
- [ ] [M2e · Shared placement engine](#m2e-shared-placement-engine) — Go, C and Zig parity, unchanged live captures and native call measurements
- [ ] [Z1–Z7 · Native Zig experiment](#native-zig-experiment) — Go-free Ghostty parity, performance, playground and first upstream candidate
- [ ] [M3 · Hardened engine](#3-harden-the-go-core-and-ghostty-integration) — Ghostty R1–R7, ABI error tests, race and fuzz results, CLI regression run
- [ ] [M4 · Warp parity (paused)](#4-verify-warp-as-the-second-host) — Warp R1–R7 with both ligature modes and matching cross-language fixtures
- [ ] [M5 · Installation](#5-package-and-test-both-integrations) — I1–I7 matrix for each host and target, including offline rebuilds
- [ ] [M6 · Engine decision](#6-decide-whether-to-keep-go) — Repeatable benchmark results and a decision for each proposed release target
- [ ] [M7 · Release readiness](#7-decide-whether-to-enable-by-default) — Clean-install, live rendering, rollback and release-candidate verification records

For each run record the engine and host commits, platform, toolchain, relevant font and backend, commands, expected and actual results, and links to logs or screenshots. Mark skipped or unavailable checks **unverified**. Keep a failing fixture with every regression fix. Show that it fails before the fix, passes afterward and leaves adjacent behavior intact.

### How often to test

| Trigger | Checks |
| --- | --- |
| After each behavior change | Run the smallest relevant fixture immediately, then the affected package suite. For Go use `go test -count=1` with the affected package path. |
| After each change across a language boundary | Rebuild the archive and affected callers. Replay the same fixture through Go, C and the available Zig or Rust wrapper. Compare byte spans, columns and error status. |
| After each renderer change | Run the [live Ghostty checks](#reproduce-in-the-running-terminal) with the feature off and on. Once Warp is integrated, repeat for any affected Warp path. |
| Before each implementation commit | Run `go test -count=1 ./...`, `go vet ./...` and affected native smoke tests. For documentation changes check links, examples and whitespace. |
| Every implementation push and PR update | Run automated fixtures, fresh native builds and available host smoke tests in CI. Attach results to the tested commit. |
| Nightly during active integration | Run race tests, bounded fuzzing per target, repeated redraw and resize tests, and benchmark trend checks. Add offline consumer builds when packages exist. Investigate drift on a controlled machine before making a performance decision. |
| Before closing a milestone or tagging a release | Repeat the phase checks from a clean checkout and rerun earlier checks affected by the change. Rehearse disabling the feature and restoring the prior release before shipping. |

The [existing workflow](../.github/workflows/test.yml) covers the CLI and internal packages. The schedule above is planned work. Add CI checks alongside the corresponding implementation. Where a runner lacks a display or matching architecture, collect a manual live run on the target machine. A passing headless build cannot close M2.

## 0. Evaluate existing engines

**Option C is selected.** Build the engine independently in Go. Use Khmer Terminal Engine (KTE) as an external reference for segmentation and benchmarks. Keep the production Go module, CLI, native archive and host packages independent of KTE. Run comparisons in a separate checkout so normal builds and tests need no KTE installation.

- [x] Check out [KTE at 27d18b3](https://github.com/touchde/khmer-terminal-engine/tree/27d18b34b5c78c3ecd6f024d046625561b091c18). Record the full revision, toolchain, license, commands and test results. Run `cargo test --workspace --locked` in that checkout. Track unavailable dependencies or failures explicitly.
- [x] Compare its [corpus](https://github.com/touchde/khmer-terminal-engine/tree/27d18b34b5c78c3ecd6f024d046625561b091c18/tests/corpus) with [Go grouping](../internal/khmer/khmer.go). Preserve original UTF-8. Convert Go rune counts and KTE cluster boundaries to byte offsets before comparing Khmer spans. Record case IDs, both results and the reason for each disagreement. Classify differences as a defect, an intentional policy difference or unresolved.
- [x] Inspect [KTE cell layout](https://github.com/touchde/khmer-terminal-engine/blob/27d18b34b5c78c3ecd6f024d046625561b091c18/crates/kte-cell/src/lib.rs) and its [C API](https://github.com/touchde/khmer-terminal-engine/blob/27d18b34b5c78c3ecd6f024d046625561b091c18/include/kte.h) against our [worked mapping](architecture.md#worked-mapping). Test both column maps for `Aក្រB`. Preserve the host's columns even when KTE's computed widths differ. Mark unsupported comparisons explicitly.
- [x] Study the [Kitty shaping patch](https://github.com/theamdara/kitty-khmer-script-support/commit/df63ea249c74b44a3967ab58a4a7b1e266b91956). Capture regression cases for clipped marks, shifted following text and selection. Keep font-dependent width changes outside this release.
- [x] Benchmark equivalent segmentation work on identical inputs with optimized builds. Record corpus IDs, input sizes, hardware, flags, raw timings and allocation methodology. Measure archive size separately from stripped executable growth. Keep KTE width calculation, Go cell mapping and full host rendering in separate results.

**Exit when** `benchmarks/results/phase-0.md` records the pinned baseline, discrepancies, regression cases for phase 1 and any gaps. Unavailable measurements remain open. Phase 0 requires no KTE integration in Warp or Ghostty. Revisit [Option B](#option-b-after-a-rust-decision) only after a benchmark-backed decision to switch to Rust.

## 1. Establish a reference

- [x] Run `go test ./...` and capture the base revision and toolchain.
- [ ] Turn phase 0 discrepancies into independently justified regression cases. Preserve the source case ID and rationale.
- [x] Encode the [minimum fixtures](requirements.md#minimum-fixture-set) as UTF-8 JSON with text, scalar cell offsets, expected byte and column ranges, and a short rationale.
- [x] Compare group boundaries with Go's `Next`. Record deliberate differences, especially join controls and orphan marks. Keep native expectations separate from generated font pieces.
- [ ] Build the pinned Ghostty revision from phase 2 without modifications. Capture its baseline screenshots, source cell maps, font, backend and grid dimensions for the same test input.

**Exit when** the fixtures can identify a lost character, an incorrect run boundary and a shifted column independently.

## 2. First end-to-end proof of concept in Ghostty

**Goal** — Show that the running Ghostty application uses real Go layout results to render Khmer. Start on macOS arm64 with a Khmer-capable font. Keep the original shell configuration untouched by launching a clean test shell such as `/bin/zsh -f` without the Khmer Font wrapper.

```text
shell output → Ghostty grid → Zig adapter → khmer_layout_v1 → Go LayoutInto
screen pixels ← native shaping and drawing ← Zig consumes returned spans
```

- [ ] Start with Ghostty revision `3b9972e41e76`. Record any change to this baseline. Inspect [shape.zig](https://github.com/ghostty-org/ghostty/blob/3b9972e41e7644502d808d324c3ba61697d490cd/src/font/shape.zig) and [run.zig](https://github.com/ghostty-org/ghostty/blob/3b9972e41e7644502d808d324c3ba61697d490cd/src/font/shaper/run.zig). Verify how font selection and cursor boundaries split runs before selecting a hook.
- [ ] Implement the smallest real segmentation and host-cell mapping path in `engine/` and export it from `ffi/go/` using the [native contract](architecture.md#native-boundary). Build the archive with the [Go build commands](go-core-build-architecture.md#native-interface-and-build). Use actual input and offsets throughout.
- [ ] Import the header from Zig and link the local archive through to the final app. Check launch and shutdown. Put the renderer hook behind a disabled-by-default switch. Leave package distribution for phase 5.
- [ ] Before a compatible run splits, pass the visible UTF-8 and source columns into the adapter. Use the returned spans to keep the group together for shaping. Preserve the original grid and existing fallback on layout errors. If the grid has already dropped a scalar, record and resolve that first.
- [ ] For the test fixture only, trace entry into Go, returned byte and column spans, and the shaping run that consumed them. Count calls on a fresh render with the switch on and off. Never log arbitrary terminal contents.

### Verify each connection before continuing

See the [Ghostty experiment record](../integrations/ghostty/poc.md) for current evidence and outstanding checks.

- [x] **M2a — Go.** Test both [column maps](architecture.md#worked-mapping) for `Aក្រB`. Confirm the same byte range and two different host-provided end columns.
- [x] **M2b — C and Zig.** Pass those inputs through the real archive. Verify parity with Go, an undersized output buffer and invalid offsets before linking Ghostty.
- [x] **M2c — Application connectivity.** Launch the linked app, verify enable and disable behavior, then exit and relaunch. Capture a fixture trace that confirms the renderer consumes the result.
- [ ] **M2d — Visible behavior.** Follow the [glyph placement plan](ghostty-glyph-placement.md) to reproduce the defect, trace the first divergence, compare CLI fitting and verify a correction at default spacing. Complete all four live checks below. Repeat after a clean rebuild. Fix a failed connection and rerun its checks before moving to the next one.

### Approved rendering target

The approved reference keeps the font’s natural horizontal advances and leaves room for marks above and below each wrapped line. Preserve the underlying Unicode and avoid inserting newlines for visual clearance. Use this reference to judge the live prototype. M2d stays open until the host passes the checks below.

- [x] **Compare shapers.** On Khmer MN at 18 pt, Core Text and HarfBuzz matched on glyph IDs and placement within 0.5 device pixels for 103 of 104 Khmer runs. Keep Core Text as the first macOS candidate and HarfBuzz as the visual reference. Inspect the different glyph in sample 14 with a Khmer reader before accepting either result.
- [x] **Separate spacing from shaping.** Of 277 group occurrences, 67 needed more advance than Ghostty’s isolated cursor measurements allowed and 31 exceeded the CLI table. Use the [width controls](../integrations/ghostty/poc.md#shaping-and-width-controls) to reproduce the difference. These counts measure space, not confirmed collisions.
- [x] **Approve the offline appearance.** The [style checks](../integrations/ghostty/poc.md#style-and-size-reference-checks) covered 34 samples across regular, bold and their synthetic 12° slants. At 18, 24 and 32 pt the smallest clear gaps were 9, 12 and 16 device pixels across 48 panels at 2×. Preserve samples 13–16, including the continuation of 14, as visual regressions.
- [ ] **Verify the natural spacing prototype in Ghostty.** Run the [cursor and horizontal checks](ghostty-glyph-placement.md#review-follow-up-on-interaction-and-size) and verify ink boundaries before sign-off. Require the [sample 14 word boundaries](../integrations/ghostty/poc.md#sample-14-word-spacing) to match the approved reference within one device pixel at 18 pt. The [live experiment](../integrations/ghostty/poc.md#live-natural-advances) reached Core Text. Complete the [remaining checks](ghostty-glyph-placement.md#m2d-evidence-and-follow-up) before accepting it. Keep the current fitting patch as a control. Retain native glyph positions within compatible Khmer runs. Compare available columns with measured advance before drawing. If a run cannot fit without crowding adjacent cells, use the host fallback and record the case for [#17](https://github.com/hu13/khmer-font/issues/17). Any change to application-visible widths requires separate grid and reflow tests.
- [ ] **Verify vertical clearance.** The [opt-in grid probe](../integrations/ghostty/poc.md#automatic-row-experiment) now measures native ink once per grid. Keep [#20](https://github.com/hu13/khmer-font/issues/20) open for scale changes, fallback coverage and interaction checks. Use [LineStep](../engine/lines.go) after wrapping in the reference renderer. For the live fixed grid, derive one stable row height and baseline from supported font and style bounds. Recompute on font, size or scale changes. Test default spacing first and report any required extra height separately. Keep the original 48 px step as a negative control at 18 pt. The 74 px experiment applies only to its measured sample set.
- [ ] **Choose a backend from live evidence.** Verify actual style selection in [#24](https://github.com/hu13/khmer-font/issues/24) before counting requested SGR styles as coverage. Repeat the [four live checks](#reproduce-in-the-running-terminal) and the style matrix on a clean build. Add mixed styles, fallback fonts and a second Khmer family. If Core Text fails a shaping case, repeat with HarfBuzz under the same grid and compare correctness, frame cost and host dependencies. Record differences in the [experiment log](../integrations/ghostty/poc.md). The Go versus Rust decision remains in M6.

### Reproduce in the running terminal

Run the same command with the feature disabled and enabled, using the same font and grid.

```sh
printf '%s\n' 'Aក្រB' 'សួស្តី ពិភពលោក' 'ASCII only'
```

| Check | Evidence required |
| --- | --- |
| Actual integration | Trace a Go result through Zig to the drawn run. Disabling the hook produces zero engine calls. An isolated C or Zig smoke test alone cannot pass. |
| Khmer output | Verify the subscript and marks visually against native shaping. For `Aក្រB` confirm the Khmer span covers UTF-8 bytes [1, 10) relative to the full fixture. Preserve the original column of B. |
| Interaction | Select and copy the fixture byte-for-byte. Check the cursor after B and repeat after resizing and redrawing. |
| Isolation | The ASCII-only row bypasses Go. Force one layout error and verify the existing renderer takes over without losing text or crashing. |

**Exit when** `integrations/ghostty/poc.md` records both revisions, toolchains, exact build and launch commands, switch settings, a reproducible patch or commit, fixture traces and paired screenshots. Record which checks passed. Keep this milestone open until the live app passes all four checks and the M2d regression demonstrates a visible correction. Complete it before starting Warp or SDK packaging.

## M2e. Shared placement engine

[Issue #26](https://github.com/hu13/khmer-font/issues/26) tracks the extraction. The production candidate stays on the Zig reference while M2d is open. Start shared fixtures, the Go implementation and isolated native cost measurements in parallel. Reconcile any new M2d behavior before switching the host. Keep M2d and M2e independently verifiable.

- [x] **M2e.1 — Reference parity.** [Verified at 9579c9b](../benchmarks/results/placement-go.md). Pin the rules at 166392b. Replay samples 1, 6, 14 and 34, selection endpoints, cursor boundaries, table limits and row metrics in Go and the existing Zig implementation. Check source anchors separately from visual placement. Benchmark reused buffers and assert zero allocations.
- [x] **M2e.2 — Native boundary.** [Prototype verified at 80dc6d7](../benchmarks/results/m2e.md). Prototype a batched call per eligible shaped run on a cache miss and one metrics call per grid. Include buffer preparation and the Go transition in native timings. Verify header compatibility, count and error semantics, untouched output on fallback, and parity across Go, C and Zig. Keep the names and layouts provisional until measurements pass [#12](https://github.com/hu13/khmer-font/issues/12).
- [ ] **M2e.3 — Geometry.** Preserve the original byte and column ranges alongside glyph origins and source scalar indices. Verify cell-to-glyph and glyph-to-cell queries with reordered glyphs, combining marks and shared columns. Validate real clicks, selection and copy under [#19](https://github.com/hu13/khmer-font/issues/19) and [#25](https://github.com/hu13/khmer-font/issues/25). Do not infer painted bounds from advances.
- [ ] **M2e.4 — Ghostty cutover.** After M2d passes, compare a clean build against the pinned Zig implementation, stock and disabled controls. Repeat ghostty-smoke, ghostty-rows, ghostty-interaction and ghostty-horizontal. Require identical decoded pixels for the four corpus pages and unchanged cursor and copy results. Keep disabled and ASCII paths free of new calls and allocations. Record warm and cold calls, frame p95 and rollback instructions before removing duplicate Zig policy.

**Candidate status at 3707caa.** The [initial native comparison](../benchmarks/results/m2e.md) exposed a changed bar beside sample 6 in both implementations. The [occupied-edge correction](../benchmarks/results/occupied.md) passed all 12 size and bar-style cases, including the four interior gaps. It preserves the previous four corpus pages and stock-disabled parity. The last letter, bar, both cells and reverse drag all copied correctly after resizing. Keep these cases in the M2d acceptance run. M2e.3 remains open for visual stability during intersecting drags, styled backgrounds and fallback-face boundaries under [#19](https://github.com/hu13/khmer-font/issues/19) and [#25](https://github.com/hu13/khmer-font/issues/25). Keep M2e.4 opt-in pending M2d and matched performance review.

**Review follow-up at c08d117.** [Two-sided checks and five redraw trials](../benchmarks/results/guard.md) supersede the earlier one-sided and single-run evidence. Keep the shared path opt-in. Resolve standalone vowels and fallback fidelity under [#25](https://github.com/hu13/khmer-font/issues/25), verify legacy captures under [#23](https://github.com/hu13/khmer-font/issues/23) and isolate the repeated Khmer redraw overhead under [#12](https://github.com/hu13/khmer-font/issues/12). M2e.3 still needs real interaction coverage.

**Mapping reuse at cbe0595.** The [ten-trial comparison](../benchmarks/results/mapping.md) revises the earlier warm-call finding. Repeated translated runs now reuse Go mappings. The cleared 120 × 40 fixture issued no warm calls. The stock-relative ASCII difference still needs investigation under [#12](https://github.com/hu13/khmer-font/issues/12). Keep M2e.4 opt-in pending visual approval and the remaining M6 checks.

**Plain row investigation.** The [row dispatch retest](../benchmarks/results/row-dispatch.md) separated ASCII and disabled rows from the Khmer shaping and painting branches. Ten fresh paired trials remained inside the 2 ms redraw target. ASCII still crossed the 5% threshold against stock in both modes. Zero native run calls do not establish stock parity. Keep [#12](https://github.com/hu13/khmer-font/issues/12) and the visual approval gate open.

**ASCII phase investigation at 5d042ed.** The [ten-trial split](../benchmarks/results/ascii-phases.md) measured +4.28% paired total p95 against stock in the shared build. The earlier threshold crossing varied across sessions. Update time rose 6.81%, while isolated archive and Metal controls stayed within the total p95 target. Profile row scanning, shaping and cell rebuilding under [#12](https://github.com/hu13/khmer-font/issues/12) before reconsidering defaults.

**Exit when** both M2d and M2e pass. Then harden the shared placement ABI in M3. The Warp adapter is paused by project decision. A Rust core decision in M6 must retain the same host contract and fixtures.

## Native Zig experiment

**Goal** — Measure whether Ghostty can reproduce the Go-backed result without linking Go. This complements M2e and M6. The historical Zig reference (`KHMER_SHARED=0`) still calls Go for mapping and fitting. It cannot isolate the runtime cost. The new `KHMER_ENGINE=zig` variant retains the same renderer and consumes decoded host scalars directly. Keep the Go engine as the default experimental build and independent test oracle. Stock Ghostty stays unchanged. Warp remains paused.

[Build instructions](../integrations/ghostty/poc.md#go-free-zig-experiment) · [First upstream candidate](ghostty-contribution-plan.md) · [Performance #12](https://github.com/hu13/khmer-font/issues/12) · [Upstream preparation #28](https://github.com/hu13/khmer-font/issues/28)

**2026-12-24 status** — [Local results and raw samples](../benchmarks/results/zig-native/README.md) cover Ghostty `3b9972e` on Apple M4 Pro with macOS 27.2.1. Z1–Z3 passed locally. A standalone Zig host is now feasible without changing the default Go experiment. The older reference still depends on Go.

- **Z4 partial** — All 34 corpus inputs, 15 capture pairs and seven selection and copy cases matched Go. Two enabled 8 pt redraws (mixed and dense) differ from earlier approved images. Keep native-speaker review and [broader interaction checks](https://github.com/hu13/khmer-font/issues/19) open.
- **Z5 diagnostic only** — Zig reduced uncached mapping time. Warm mapping was unchanged. Dense 80-column scroll p95 exceeded both controls in one batch. Repeat under M6 before deciding on defaults. Full invalidation and [Linux checks](https://github.com/hu13/khmer-font/issues/22) remain open.
- **Z6 visual choice · Balanced** — On 2026-12-24 the native Khmer reviewer chose [Balanced](../benchmarks/results/zig-native/balanced/README.md) after the [six-mode comparison](../benchmarks/results/zig-native/overflow/README.md). Use the 999267d profile as the local Zig playground default and primary test target. At 15 pt on the tested 2× Mac this keeps ក at 15 px with 48 px rows, including ASCII. This supersedes the preference for stock height in the playground. Overflow remains a comparison build. Production defaults and M6 remain open.
- **Z6 spacing follow-up** — The owner confirmed the playground worked and reported excess spacing even on ASCII. At 15 pt on the same 2× Mac, the initial playground used 65 px rows versus 40 px stock. This revises the assumption that grid-wide Khmer clearance is a suitable everyday default. The opt-in [stock grid experiment](../integrations/ghostty/poc.md#stock-grid-playground) originally kept the grid fixed and fitted tall runs locally. [Evidence](../benchmarks/results/zig-native/stock-grid/README.md) covers ASCII → mixed → ASCII. Review compressed Khmer visually and repeat the [#20](https://github.com/hu13/khmer-font/issues/20) style and scale matrix before adopting it.
- **Z6 appearance remains open** — The native reviewer observed different apparent type sizes on [playground lines 26–32](../integrations/ghostty/playground/mixed-khmer.txt#L26-L32) in the Compact experiment (b949e44, repackaged at 2305b08, macOS arm64, default 15 pt). [The previous fitHeight](https://github.com/hu13/khmer-font/blob/b949e44/bindings/zig/ink.zig#L104-L130) compressed each overflowing run independently. The screenshot shows the symptom, without per-run scale measurements. The previous clearance checks cannot establish consistent type size. For [#20](https://github.com/hu13/khmer-font/issues/20), compare repeated base letters next to different stacks and after reflow. Require consistent proportions and baseline, intact marks and unchanged stock grid metrics. Verify new fallback fonts, styles and sizes before changing defaults.
- **Z6 Uniform experiment** — The [new grid policy](../integrations/ghostty/poc.md#stock-grid-playground) sizes separate Khmer faces once across the grid. At 15 pt the same ក previously varied from 13–19 px beside eight stacks. It now spans pixels 9–20 in every case, with the stock 40 px row step. The seven reported rows passed clearance checks. The smaller body size needs native review. See [evidence and limits](../benchmarks/results/zig-native/uniform/README.md), [#20](https://github.com/hu13/khmer-font/issues/20) and [#12](https://github.com/hu13/khmer-font/issues/12).
- **Z6 Balanced experiment** — The owner found Uniform’s 12 px ក unreadable. Consistent size alone is insufficient. On the same Apple M4 Pro at 15 pt and 2×, the [Balanced profile](../integrations/ghostty/poc.md#balanced-playground) uses 20% extra height for all rows. The unchanged 43309d7 renderer now produces a 15 px ក on a 48 px row across eight adjacent stacks. The [seven reported lines](../benchmarks/results/zig-native/balanced/shared-review.png) informed the visual choice. Wider rollout still depends on [#20](https://github.com/hu13/khmer-font/issues/20) and [#12](https://github.com/hu13/khmer-font/issues/12).
- **Z6 controlled overflow** — The owner requested stock spacing with controlled borrowing after reviewing Balanced. [Overflow](../integrations/ghostty/poc.md#controlled-overflow-playground) reproduced the 15 px base on 40 px rows in the 15 pt fixture. The previous requirement for empty boundary scanlines cannot test intentional overlap. For this mode verify bounded use of clear neighboring pixels, containment at obstacles and identical recovery after adjacent edits. [Six-mode evidence](../benchmarks/results/zig-native/overflow/README.md) covers the measured case. Native readability and wider coverage remain open in [#20](https://github.com/hu13/khmer-font/issues/20), [#19](https://github.com/hu13/khmer-font/issues/19) and [#12](https://github.com/hu13/khmer-font/issues/12).
- **Z6 packaging correction** — On 2026-12-24 the extracted original failed strict signature verification despite matching all 1,395 file contents. Archive Utility decomposed 13 accented theme filenames after signing. The earlier ditto-only check missed this. Both local ZIPs were repackaged with decomposed theme names before signing and passed Archive Utility extraction on the same Mac. See [updated checks and hashes](../integrations/ghostty/poc.md#macos-archive-verification).
- **Z6 decision** — Keep Balanced for the local playground. The owner chose it after comparing the alternatives. It adds 20% height to every row, including ASCII. Preserve default spacing as the upstream control. The playground choice does not establish acceptance of the revised M6 images.
- **Upstream work paused (2026-12-24).** In [@vancluever’s follow-up](https://github.com/ghostty-org/ghostty/discussions/15705#discussioncomment-20706565), he confirmed the Khmer explanation was sufficient and asked us to wait while he checks for overlap with the [core team’s RTL/BiDi work](https://github.com/ghostty-org/ghostty/issues/1442#issuecomment-7260668281). Resume the Ghostty contribution only after maintainers clarify scope. Keep existing tests and captures as references. The hold does not change the measured results or the local Balanced preference. Track the scope decision in [#28](https://github.com/hu13/khmer-font/issues/28).
- **Balanced selected for Z7.4 (2026-12-24)** — After reviewing [Z7.3](../integrations/ghostty/evidence/z73/), the owner chose [Balanced](../balanced-engine.md) for continued development. The vertical-only test remains valid on Ghostty 44d45fd8. It does not cover word spacing. Keep natural advances, cluster mapping, ink containment and the 20% profile together for the next comparison. Reproduce [Balanced M6](../benchmarks/results/zig-native/balanced/m6/) on the new host before carrying results forward. Native review, horizontal guards and performance remain open under [#19](https://github.com/hu13/khmer-font/issues/19), [#25](https://github.com/hu13/khmer-font/issues/25) and [#12](https://github.com/hu13/khmer-font/issues/12).
- **Z7.3 complete (2026-12-24)** — [Candidate and evidence](../integrations/ghostty/evidence/z73/) for Ghostty 44d45fd8, macOS 27.2.1 CoreText at 2×. The same regression fails, passes and fails again after removal. Fitting the fallback line and baseline eliminated overlap on the tested rows without changing cell dimensions. The 12 pt text is smaller and adjacent bars still have stray ink in their cells. Keep this experiment opt-in for [#19](https://github.com/hu13/khmer-font/issues/19), [#25](https://github.com/hu13/khmer-font/issues/25) and [#12](https://github.com/hu13/khmer-font/issues/12). The [microbenchmark](../benchmarks/results/z73/) leaves M6 open.
- **Z7.2 complete (2026-12-24)** — [Stock Ghostty 44d45fd8](../integrations/ghostty/evidence/z72/) reproduces the collision between ខ្ញុំ and ក្រ at 18 pt, 2× on macOS. The first measured amplification is fallback sizing. The atlas test reports 42 shared pixels, 7 without adjustment and 42 after restoration. CoreText and HarfBuzz agree. Z7.3 targets vertical fit with unchanged row height under [#28](https://github.com/hu13/khmer-font/issues/28). Horizontal guard collisions remain under [#25](https://github.com/hu13/khmer-font/issues/25). Owner review remains under [#19](https://github.com/hu13/khmer-font/issues/19).
- **Z7.1 complete (2026-12-24)** — [Discussion #15705](https://github.com/ghostty-org/ghostty/discussions/15705) established contributor eligibility and prompted a technical explanation of glyph positioning. The owner supplied the explanation and same-font comparison. The [stock captures](../integrations/ghostty/evidence/stock-khmer-18pt/) now show a symptom worth reducing. Z7.2 investigated where that symptom first appears in unmodified Ghostty. Follow the [Z7 checkpoints](ghostty-contribution-plan.md#z7-checkpoints) under [#28](https://github.com/hu13/khmer-font/issues/28). Scope and acceptance remain open.

| Step | Exit evidence |
| --- | --- |
| Z1 · Native placement | Reuse the Zig phrase pen, row metrics and ink bounds. Replay automatic, natural, contained and fallback fixtures. |
| Z2 · Native mapping | Compare Go and Zig output for both coeng forms, orphan marks, join controls, symbols, repeated and wide offsets, translated cache hits and invalid inputs. Preserve host columns. |
| Z3 · Standalone host | Build a clean pinned Ghostty without the Go archive, C translation or runtime. Check the linked executable and run standalone Zig tests. |
| Z4 · Parity | Compare all 34 pinned corpus inputs against Go. Check digits, dense rows, trailing marks and 12 redraws. Record differences from both the Go build and approved controls. Complete selection and interaction checks separately. |
| Z5 · Performance | Compare stock, Go, Zig and each linked-disabled build on matched release settings. Record raw timing, allocations, cache and invocation counts. Separate local Zig invocations from foreign calls. Apply the full [M6 criteria](#6-decide-whether-to-keep-go) before making a default decision. |
| Z6 · Playground | Provide a separate Apple silicon app and ZIP with editable corpus, verify signing and extraction, and collect the project owner’s visual feedback. |
| Z7 · Upstream | Reduce a demonstrated stock bug to one native test and minimal fix. Keep the prototype patch stack, debug flags and packaging downstream. |

## 3. Harden the Go core and Ghostty integration

Follow the [Go core build architecture](go-core-build-architecture.md) for package boundaries, buffer ownership and native build checks.

- [ ] Harden shared placement, grid metrics and logical source queries from M2e as engine policy. Recheck native costs before freezing the provisional header.
- [ ] Complete the [Go contract](architecture.md#proposed-go-contract) in `engine/`. Share segmentation rules with the CLI while keeping the generated font table, screen model and PTY out of the archive.
- [ ] Repeat the phase 0 segmentation comparison with the extracted Go engine and record any changes from the legacy implementation.
- [ ] Run shared fixtures and fuzz invalid UTF-8, offset arrays, buffer lengths and long combining sequences. Verify concurrent calls with `go test -race ./engine`.
- [ ] Verify the phase 2 cgo export and its error handling. Build a static archive for the host platform. Check its generated header against the public header.
- [ ] Assert the [C status and count contract](architecture.md#native-boundary) for sizing, exact capacity, short buffers, invalid input, overflow and repeated calls. Seed the count and output with sentinel values to reveal stale results. Repeat the end-to-end checks with the hardened archive.

```sh
mkdir -p build
CGO_ENABLED=1 go build -buildmode=c-archive -o build/libkhmer.a ./ffi/go
go test ./engine -run '^$' -bench . -benchmem -count 10
```

- [ ] Compare the Zig wrapper with the shared fixtures. Exercise CoreText on macOS and HarfBuzz on Linux. Verify cache invalidation and missing-font fallback.

**Exit when** Ghostty meets R1–R7, the Go CLI still builds independently and the native call can be measured separately from shaping.

## 4. Verify Warp as the second host

**Paused by project direction on 2026-12-23.** Prioritize the Ghostty Go integration and its M6 comparison. This supersedes the plan to start Warp immediately after M2e. Continue Ghostty packaging and measurement independently. Resume Warp only on explicit request and retain its separate acceptance criteria.

- [ ] Reproduce the [Warp baseline](https://github.com/hu13/warp/commit/f0c8b7f723b799b1939508d8784fbb32243638e4) before patching. Check [Warp licensing](https://github.com/hu13/warp/blob/f0c8b7f723b799b1939508d8784fbb32243638e4/README.md#licensing) and file notices before redistributing changes. The README distinguishes the MIT UI framework from the AGPLv3 application. Keep host patches separate from the engine and document applicable distribution terms. If patch publication is unresolved, share only original reproduction instructions and revision references.
- [ ] Reuse the M2e placement and row calls with original scalar indices and host grid columns. Replay both forward and reverse geometry fixtures before connecting the painter.
- [ ] Trace `app/src/terminal/grid_renderer.rs` through `AttributedStringBuilder`, its character-to-cell map and `layout_line`. Confirm which units the host uses before converting indices.
- [ ] Connect the Rust wrapper to the tested archive and replay the Ghostty fixtures in Warp behind a disabled-by-default switch. Check whether fallback font selection, cursor styling or per-cell rendering breaks the group.
- [ ] Test both `render_grid_with_ligatures` and `render_grid_without_ligatures`. Preserve secret redaction and the original ASCII path.
- [ ] Record the smallest change that fixes the example, remaining limitations and which operations both hosts can reuse.

**Exit when** Warp passes R1–R7 and the C, Rust and Zig callers agree with Go on the shared fixtures. Record blocked targets as unverified.

## 5. Package and test both integrations

Use the [integration architecture](seamless-integration-architecture.md) to turn the prototypes into dependencies a terminal maintainer can consume.

- [ ] Pin host revisions and toolchains. Record initial target triples, ABI, platform minimums and link dependencies in `packaging/targets/`. Begin with macOS arm64 and Linux x86_64 glibc as candidates.
- [ ] Perform the [final application link checks](go-core-build-architecture.md#final-application-link-checks) for each host. Record any existing Go runtime and verify transitive native dependencies in the shipped executable.
- [ ] Build target archives in `build-native.yml`. Prepare checksums, provenance and matching headers. Provide pinned source-build instructions for distributions that rebuild dependencies.
- [ ] Exercise the [Cargo target packages](seamless-integration-architecture.md#cargo-target-packages) with packaged artifacts. Check compressed sizes, target selection, locked offline builds and a previous compatible consumer before publication.
- [ ] Implement safe Cargo and Zig packages plus the CMake target. Automate target selection, transitive linking, buffer ownership and error translation. Keep network access confined to dependency acquisition.
- [ ] Run standalone examples outside the repository in `test-consumers.yml`. Check clean builds without Go, offline rebuilds, explicit source builds, incompatible versions, corrupt archives and unsupported targets.
- [ ] Replace local archive paths in both host prototypes with staged packages. Verify default settings, feature rollback, original Unicode, renderer fallback and ASCII bypass. Record any manual steps and host policy concerns.

**Exit when** each candidate has a recorded [I1–I7 result](seamless-integration-architecture.md#consumer-acceptance-tests). Carry failures and untested combinations into the decision below. Only passing combinations qualify for distribution.

## 6. Decide whether to keep Go

**Default decision** — Keep Go if correctness, performance and host packaging pass. Evaluate each host separately. A failed integration is a reason to investigate before choosing a language.

The timing and size targets below are provisional. Record the initial baselines and justify any revised thresholds before the acceptance run.

Measure three layers on the same hardware and pinned release builds. Benchmark pure Go with reusable buffers, then a native caller through the C ABI, then the complete terminal with the feature off and on. Measure an empty ABI call to isolate transition cost. Use the [workloads](requirements.md#performance-checks) plus 120-column rows and 40-row redraws. Warm up caches, alternate baseline and candidate runs, and collect at least ten runs per case. Include sustained scrolling with normal garbage collection enabled.

| Measure | Proposed decision criterion |
| --- | --- |
| Correctness | Pass all shared fixtures and R1–R7. Fix any failure before comparing speed. |
| ASCII | Zero layout calls and zero extra allocations. Investigate repeatable frame-time regressions above 5%. |
| Common Go layout path | Zero allocations per operation after buffer reuse. Report native caller allocations separately. |
| Dense 120-column Khmer row | p95 below 50 µs including the native call and mapping. |
| Full 40-row redraw | Increase in p95 frame time below 2 ms versus the same host with the feature off. Measure frames directly. |
| Integration | Require I1–I7 for each supported combination. Record any extra consumer steps, runtime objections or source-build restrictions even when timings pass. |
| Distribution | Aim for less than 2 MiB added to the stripped host binary. Record startup time, resident memory, supported targets and maintainer constraints. Treat size as a review trigger. |

Require [visual acceptance](../integrations/ghostty/poc.md#visual-acceptance-of-performance-runs) before using live Ghostty timings. Routine runs compare labeled stock and shared windows. Inspect the 18 pt selection and each 8 pt workload at native size. Require a separate reviewed reference per mode and workload. Unapproved or changed captures block acceptance. The initial 8 pt captures showed shorter workloads inheriting trailing text. Clear each workload before measuring and verify the right margin. Recheck the disabled control with `KHMER_FULL_MATRIX=1` for the release decision under [#12](https://github.com/hu13/khmer-font/issues/12).

### Ghostty native M6 checkpoints

- **M6.1 · Frozen for measurement.** Use khmer-font `70bd88fb47c4e89471e103342b2a93c8a74bd834` on Ghostty `3b9972e41e7644502d808d324c3ba61697d490cd`, Zig stock-grid preparation and Balanced height. Exclude the iterator experiment. Keep Go as a separate reference.
- **M6.2 · Measured, investigation open.** [Two shaper-rows sessions](../benchmarks/results/zig-native/balanced/shaper-rows/README.md) on 2026-12-24, M4 Pro, macOS 27.2.1 and Zig 0.17.1, isolated a repeatable pre-draw cost. Even disabled, ASCII iteration exceeded stock by 14.86% and 16.47%. The earlier variable live scroll numbers did not isolate this cost. Standalone Ghostty needs grapheme mode 2027 to fit these inputs. Require the 119/120/160-column preflight before using this corpus. This benchmark exercises the general iterator and cannot settle live frame acceptance.
- **M6.3 · Renderer dispatch measured.** The [specialized iterator comparison](../benchmarks/results/zig-native/balanced/m6/README.md#dispatch) on the same host and revision reduces the enabled ASCII iteration difference vs disabled to +3.74%. Disabled is still +16.01% vs stock. The general benchmark overstated the incremental feature cost. The common path still warrants investigation.
- **M6.4 · Background matrix measured.** [Ten interleaved rounds](../benchmarks/results/zig-native/balanced/m6/README.md#dynamic-checks) on 2026-12-24 accounted for every stimulus. No new ASCII allocations or calls appeared. Enabled scrolling p95 exceeded stock by 7.3% at 80 columns and 12.0% at 160. For [120 × 40 ASCII redraws](../benchmarks/results/zig-native/balanced/m6/README.md#full-redraw-diagnostics), the median paired p95 increase was **+0.195 ms (195 µs)** versus stock. The separate median percentage increase was 14.07%. This small absolute difference still exceeds the 5% investigation trigger in relative terms. Neither measure establishes foreground latency. The [current review set](../integrations/ghostty/evidence/balanced-m6/review.html) includes the changed mixed and dense cases and 18 pt selection. The earlier approval does not cover this grid. Track native review and interaction checks under [#19](https://github.com/hu13/khmer-font/issues/19).
- **M6.5 · Insufficient evidence for release.** [Host decision and evidence](../benchmarks/results/zig-native/balanced/m6/README.md#host-decision). Keep Ghostty opt-in and Go as the reference. The 50 µs mapping budget passed for both implementations. A repeatable disabled cost exists without a Go runtime. No evidence justifies a Rust port. Require reviewed references, foreground measurements and packaging checks before reconsidering release under [#12](https://github.com/hu13/khmer-font/issues/12).

**Visual approval, 2026-12-23.** The project owner approved the [8 pt redraw comparison](../integrations/ghostty/evidence/m6-redraw-macos-2x-8pt-v1/) at `5d042ed`. This resolves the missing redraw references above. All ten trials matched for every mode and workload. Use those 12 PNGs for the 120 × 40 redraw suite on the pinned 2× Mac. The 18 pt selection suite and fresh foreground performance run remain separate gates.

**Reopened mixed redraw review.** The [dynamic measurements](../benchmarks/results/dynamic.md) at `2aa98be` exposed [hidden cursor movement](ghostty-glyph-placement.md#hidden-cursor-regression) changing Khmer ink after an ASCII edit. With the fix, all 54 background comparisons at 80 and 160 columns passed. ASCII allocations through the instrumented Zig allocator matched stock and disabled, with no extra warm calls. Background ASCII scroll p95 still warrants investigation under [#12](https://github.com/hu13/khmer-font/issues/12). Of the 12 approved redraws, only shared mixed changed. Preserve version 1 until [the candidate](../integrations/ghostty/evidence/hidden-cursor/review.html) is reviewed under [#19](https://github.com/hu13/khmer-font/issues/19). All release gates remain in force.

**Reopened dense redraw review.** The [row 007 correction](../benchmarks/results/dense-spacing.md) at `2cc1441` also changed shared dense. Ten of the twelve original captures still match. Review [the dense candidate](../integrations/ghostty/evidence/dense-spacing/dense-8pt.png) alongside shared mixed before using these runs for acceptance. The original references remain unchanged.

**Balanced mixed scrolling (2026-12-24).** [Interleaved trials](../benchmarks/results/zig-native/balanced/README.md#interleaved-mixed-scrolling) on macOS arm64 at `9e2aa94` revise the single-batch estimate. Enabled Zig’s paired p95 rose only 0.1% and 0.7% over disabled at 80 and 160 columns. At 160 columns both disabled (+7.6%) and enabled (+12.5%) exceeded stock. Repeat and profile disabled updates first. Keep [M6](https://github.com/hu13/khmer-font/issues/12) open pending the broader workload, visual and foreground checks.

**Balanced repeat and update profile (2026-12-24).** The [repeat at dfee9e7](../benchmarks/results/zig-native/balanced/README.md#repeated-mixed-scrolling-and-update-profile) on the same M4 Pro revises the near-zero 160-column enabled cost above. Paired p95 rose 12.4% over disabled and 34.9% over stock. Disabled vs stock moved from +21.0% to −2.9% after rebuilding with checkpoints. Terminal lock waits averaged under 0.034 ms on selected 160-column p95 frames. Row rebuilding took 3.018–3.563 ms. In [#12](https://github.com/hu13/khmer-font/issues/12), separate run iteration from cell emission, then recheck uninstrumented builds. Keep the renderer opt-in pending stable results and full M6 coverage.

**Sampled rows (2026-12-24).** The [eight-row profile](../benchmarks/results/zig-native/balanced/README.md#sampled-row-profile) at `1a426cf` on the same M4 Pro separates the previously combined costs. Iteration dominated even with cache hits. At 160 columns its paired p95 rose 17.8% disabled vs stock. Enabled glyph processing rose 30.2% over disabled. Compare iterator work and isolate fitting under [#12](https://github.com/hu13/khmer-font/issues/12). These instrumented results cannot qualify a release. Separately, [#30](https://github.com/hu13/khmer-font/issues/30) tracks the missing Intel macOS test at `e08825b` after GitHub failed to assign a hosted runner.

**Fitting and font-boundary reuse (2026-12-24).** [Experiments at 5beb4f7](../benchmarks/results/zig-native/balanced/README.md#inline-fitting-and-iterator-experiment) on the same M4 Pro found inline fitting occupied about 14% of sampled emission time. The previous emission measurement alone cannot attribute its overhead to fitting. Keep Balanced unchanged. Carrying one font index across a run boundary still left disabled p95 17.6% above stock at 160 columns. Keep that candidate outside the build. Under [#12](https://github.com/hu13/khmer-font/issues/12), compare the old and candidate disabled binaries directly in the same session before revisiting reuse. The Display-profile captures required an explicit reversible mapping back to the recorded sRGB palette. Retain the strict default hash comparison and use a fixed capture profile for acceptance.

**Interleaved scrolling at 70d88fc.** The [balanced background trials](../benchmarks/results/scroll.md) revise the estimated size of the ASCII slowdown. Shared total p95 exceeded stock by 12.2% at 80 columns and 4.0% at 160 at default heights. At equal heights the increases were 14.0% and 12.0%. Matching the drawing area left the update cost elevated. Keep the 5% investigation threshold and the opt-in default under [#12](https://github.com/hu13/khmer-font/issues/12). Measure the CPU work inside updateFrame before attributing the difference to the Go runtime or drawing.

Use [window-free checks and background redraws](../integrations/ghostty/poc.md#testing-without-taking-focus) during development. The pinned macOS host reproduced all 12 foreground redraw digests behind the desktop. A later focus guard failure at `3876be4` showed the original background build could become active. Use the version 2 fixture with background-only launch and config reload protection. It matched all 12 approved images on the same host. This removes the need to activate windows for routine redraw checks. The occlusion override changes scheduling, so retain foreground timing and focus tests for [#12](https://github.com/hu13/khmer-font/issues/12).


Record the host and engine commits, OS, CPU, compiler flags, font, fixtures, raw samples, median, p95 and allocation counts in `benchmarks/results/`. For each host record **keep Go**, **optimize and retest**, **compare Rust**, or **insufficient evidence**, with the reason.

- If a consumer needs manual linking, build-time downloads or custom FFI, fix the package and repeat the isolated builds before reconsidering the implementation language.
- If time is spent in font selection, shaping or host redraw, fix that layer and repeat the measurements.
- If Go allocation or boundary overhead dominates, reuse buffers and batch calls per run before retesting.
- If Go-specific costs still miss the targets or a required host cannot accept the runtime or build dependencies, prototype only the affected core in Rust. Reuse the same header, fixtures and host adapter. Adopt the port only if it resolves the documented blocker and passes the same checks.
- If a host cannot be tested, leave its decision open. Keep the current CLI available throughout.

**Exit when** each proposed release target has a documented decision supported by repeatable measurements and host checks. Optimization and comparison decisions require another run. Keep targets with insufficient evidence out of the release set. If the implementation changes, repeat M2–M5 for affected hosts before accepting the new baseline.

### Option B after a Rust decision

Continue with Option C unless the phase 6 report records an explicit decision to switch to Rust based on benchmark and host evidence. A faster KTE microbenchmark or a decision to compare Rust alone does not trigger Option B.

After a switch decision, evaluate reusing KTE's `kte-unicode` segmentation with our own host-cell mapping. Compare it with independent Rust segmentation under the same fixtures, C ABI, host adapters and release settings. Check dependency footprint, licensing, maintenance, R1–R7 and I1–I7 before adopting it. Keep the host's grid authoritative regardless of which segmenter wins.

## 7. Decide whether to enable by default

- [ ] Stage versioned SDK packages in `release-sdk.yml`. Check API compatibility with the previous supported version when available. Prepare checksums, source instructions and rollback guidance for verified targets.
- [ ] Publish the [performance comparison](requirements.md#performance-checks) and visual results for each tested backend. Mark any untested platform explicitly.
- [ ] Verify shell editing, Neovim, selection and copying across wrapped rows. Ask a Khmer reader to review the visual samples.
- [ ] Document installation, supported targets, licensing for redistributed fixtures and fonts, and the feature switch for rollback.
- [ ] Keep adaptive cell widths out of this release. Revisit them only with a separate design covering the grid, cursor, application width assumptions and reflow.

**Exit when** a clean installation of the staged candidate passes R1–R7 and I1–I7 for every advertised combination, the selected engine still meets the recorded budgets, and the feature-disable and rollback rehearsals pass. Record the default setting and release decision before publishing. Exclude unverified targets.
