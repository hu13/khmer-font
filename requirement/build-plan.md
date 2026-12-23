# Build plan

[Overview](README.md) · [Requirements](requirements.md) · [Library design](architecture.md)

Each phase should produce a reviewable change on the fork. The commands below describe planned targets. No embedding benchmarks have been run yet.

## 0. Evaluate existing engines

**Option C is selected.** Build the engine independently in Go. Use Khmer Terminal Engine (KTE) as an external reference for segmentation and benchmarks. Keep the production Go module, CLI, native archive and host packages independent of KTE. Run comparisons in a separate checkout so normal builds and tests need no KTE installation.

- [ ] Check out [KTE at 27d18b3](https://github.com/touchde/khmer-terminal-engine/tree/27d18b34b5c78c3ecd6f024d046625561b091c18). Record the full revision, toolchain, license, commands and test results. Run `cargo test --workspace --locked` in that checkout. Track unavailable dependencies or failures explicitly.
- [ ] Compare its [corpus](https://github.com/touchde/khmer-terminal-engine/tree/27d18b34b5c78c3ecd6f024d046625561b091c18/tests/corpus) with [Go grouping](../internal/khmer/khmer.go). Preserve original UTF-8. Convert Go rune counts and KTE cluster boundaries to byte offsets before comparing Khmer spans. Record case IDs, both results and the reason for each disagreement. Classify differences as a defect, an intentional policy difference or unresolved.
- [ ] Inspect [KTE cell layout](https://github.com/touchde/khmer-terminal-engine/blob/27d18b34b5c78c3ecd6f024d046625561b091c18/crates/kte-cell/src/lib.rs) and its [C API](https://github.com/touchde/khmer-terminal-engine/blob/27d18b34b5c78c3ecd6f024d046625561b091c18/include/kte.h) against our [worked mapping](architecture.md#worked-mapping). Test both column maps for `Aក្រB`. Preserve the host's columns even when KTE's computed widths differ. Mark unsupported comparisons explicitly.
- [ ] Study the [Kitty shaping patch](https://github.com/theamdara/kitty-khmer-script-support/commit/df63ea249c74b44a3967ab58a4a7b1e266b91956). Capture regression cases for clipped marks, shifted following text and selection. Keep font-dependent width changes outside this release.
- [ ] Benchmark equivalent segmentation work on identical inputs with optimized builds. Record corpus IDs, input sizes, hardware, flags, raw timings and allocation methodology. Measure archive size separately from stripped executable growth. Keep KTE width calculation, Go cell mapping and full host rendering in separate results.

**Exit when** `benchmarks/results/phase-0.md` records the pinned baseline, discrepancies, regression cases for phase 1 and any gaps. Unavailable measurements remain open. Phase 0 requires no KTE integration in Warp or Ghostty. Revisit [Option B](#option-b-after-a-rust-decision) only after a benchmark-backed decision to switch to Rust.

## 1. Establish a reference

- [ ] Run `go test ./...` and capture the base revision and toolchain.
- [ ] Turn phase 0 discrepancies into independently justified regression cases. Preserve the source case ID and rationale.
- [ ] Encode the [minimum fixtures](requirements.md#minimum-fixture-set) as UTF-8 JSON with text, scalar cell offsets, expected byte and column ranges, and a short rationale.
- [ ] Compare group boundaries with Go's `Next`. Record deliberate differences, especially join controls and orphan marks. Keep native expectations separate from generated font pieces.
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

**Exit when** `integrations/ghostty/poc.md` records both revisions, toolchains, exact build and launch commands, switch settings, a reproducible patch or commit, fixture traces and paired screenshots. Record which checks passed. Keep this milestone open until the live app passes all four checks. Complete it before starting Warp or SDK packaging.

## 3. Harden the Go core and Ghostty integration

Follow the [Go core build architecture](go-core-build-architecture.md) for package boundaries, buffer ownership and native build checks.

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

- [ ] Reproduce the [Warp baseline](https://github.com/hu13/warp/commit/f0c8b7f723b799b1939508d8784fbb32243638e4) before patching. Check [Warp licensing](https://github.com/hu13/warp/blob/f0c8b7f723b799b1939508d8784fbb32243638e4/README.md#licensing) and file notices before redistributing changes. The README distinguishes the MIT UI framework from the AGPLv3 application. Keep host patches separate from the engine and document applicable distribution terms. If patch publication is unresolved, share only original reproduction instructions and revision references.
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

Record the host and engine commits, OS, CPU, compiler flags, font, fixtures, raw samples, median, p95 and allocation counts in `benchmarks/results/`. For each host record **keep Go**, **optimize and retest**, **compare Rust**, or **insufficient evidence**, with the reason.

- If a consumer needs manual linking, build-time downloads or custom FFI, fix the package and repeat the isolated builds before reconsidering the implementation language.
- If time is spent in font selection, shaping or host redraw, fix that layer and repeat the measurements.
- If Go allocation or boundary overhead dominates, reuse buffers and batch calls per run before retesting.
- If Go-specific costs still miss the targets or a required host cannot accept the runtime or build dependencies, prototype only the affected core in Rust. Reuse the same header, fixtures and host adapter. Adopt the port only if it resolves the documented blocker and passes the same checks.
- If a host cannot be tested, leave its decision open. Keep the current CLI available throughout.

### Option B after a Rust decision

Continue with Option C unless the phase 6 report records an explicit decision to switch to Rust based on benchmark and host evidence. A faster KTE microbenchmark or a decision to compare Rust alone does not trigger Option B.

After a switch decision, evaluate reusing KTE's `kte-unicode` segmentation with our own host-cell mapping. Compare it with independent Rust segmentation under the same fixtures, C ABI, host adapters and release settings. Check dependency footprint, licensing, maintenance, R1–R7 and I1–I7 before adopting it. Keep the host's grid authoritative regardless of which segmenter wins.

## 7. Decide whether to enable by default

- [ ] Stage versioned SDK packages in `release-sdk.yml`. Check API compatibility with the previous supported version when available. Publish only verified targets with checksums, source instructions and rollback guidance.
- [ ] Publish the [performance comparison](requirements.md#performance-checks) and visual results for each tested backend. Mark any untested platform explicitly.
- [ ] Verify shell editing, Neovim, selection and copying across wrapped rows. Ask a Khmer reader to review the visual samples.
- [ ] Document installation, supported targets, licensing for redistributed fixtures and fonts, and the feature switch for rollback.
- [ ] Keep adaptive cell widths out of this release. Revisit them only with a separate design covering the grid, cursor, application width assumptions and reflow.
