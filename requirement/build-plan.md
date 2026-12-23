# Build plan

[Overview](README.md) · [Requirements](requirements.md) · [Library design](architecture.md)

Each phase should produce a reviewable change on the fork. The commands below describe planned targets. No embedding benchmarks have been run yet.

## 1. Establish a reference

- [ ] Run `go test ./...` and capture the base revision and toolchain.
- [ ] Encode the [minimum fixtures](requirements.md#minimum-fixture-set) as UTF-8 JSON with text, scalar cell offsets, expected byte and column ranges, and a short rationale.
- [ ] Compare group boundaries with Go's `Next`. Record deliberate differences, especially join controls and orphan marks. Keep native expectations separate from generated font pieces.
- [ ] Capture Warp screenshots and source cell maps before changing the renderer.

**Exit when** the fixtures can identify a lost character, an incorrect run boundary and a shifted column independently.

## 2. Prove the Warp integration

- [ ] Pin the Warp revision. Trace `app/src/terminal/grid_renderer.rs` through `AttributedStringBuilder`, its character-to-cell map and `layout_line`. Confirm which units the host uses before converting indices.
- [ ] Run the [first experiment](README.md#first-experiment) behind a disabled-by-default switch. Check whether fallback font selection, cursor styling or per-cell rendering breaks the group.
- [ ] Test both `render_grid_with_ligatures` and `render_grid_without_ligatures`. Preserve secret redaction and the original ASCII path.
- [ ] Record the smallest change that fixes the example, remaining limitations and which operations both hosts can reuse.

**Exit when** the experiment shows where information is lost and demonstrates correct positioning of the following character. If the host loses input before shaping, resolve that first.

## 3. Build the Go prototype

Follow the [Go core build architecture](go-core-build-architecture.md) for package boundaries, buffer ownership and native build checks.

- [ ] Implement the [Go contract](architecture.md#proposed-go-contract) in `engine/`. Share segmentation rules with the CLI while keeping the generated font table, screen model and PTY out of the archive.
- [ ] Run shared fixtures and fuzz invalid UTF-8, offset arrays, buffer lengths and long combining sequences. Verify concurrent calls with `go test -race ./engine`.
- [ ] Add a cgo main package in `ffi/go/` with an empty main and an exported `khmer_layout_v1`. Build a static archive for the host platform. Check its generated header against the public header.
- [ ] Test sizing, short buffers, invalid input and repeated calls from C. Link the archive into Warp through a Rust wrapper and rerun the experiment from phase 2.

```sh
mkdir -p build
CGO_ENABLED=1 go build -buildmode=c-archive -o build/libkhmer.a ./ffi/go
go test ./engine -run '^$' -bench . -benchmem -count 10
```

**Exit when** Warp meets R1–R7, the Go CLI still builds independently and the native call can be measured separately from shaping.

## 4. Test the same archive in Ghostty

- [ ] Link the archive in a Zig smoke test using `@cImport`. Compare outputs with the Go fixtures and verify record layout.
- [ ] Pin a Ghostty revision. Inspect [shape.zig](https://github.com/ghostty-org/ghostty/blob/main/src/font/shape.zig) and [run.zig](https://github.com/ghostty-org/ghostty/blob/main/src/font/shaper/run.zig). Verify how font selection and cursor boundaries split runs before selecting a hook.
- [ ] Pass the original text to the host shaper and map positions back to the row. Exercise CoreText on macOS and HarfBuzz on Linux. Verify cache invalidation and fallback with a missing Khmer font.

**Exit when** C, Rust and Zig callers agree with Go on every shared fixture and Ghostty passes the same rendering checks as Warp.

### Package and test both integrations

Use the [integration architecture](seamless-integration-architecture.md) to turn the prototypes into dependencies a terminal maintainer can consume.

- [ ] Pin host revisions and toolchains. Record initial target triples, ABI, platform minimums and link dependencies in `packaging/targets/`. Begin with macOS arm64 and Linux x86_64 glibc as candidates.
- [ ] Build target archives in `build-native.yml`. Prepare checksums, provenance and matching headers. Provide pinned source-build instructions for distributions that rebuild dependencies.
- [ ] Implement safe Cargo and Zig packages plus the CMake target. Automate target selection, transitive linking, buffer ownership and error translation. Keep network access confined to dependency acquisition.
- [ ] Run standalone examples outside the repository in `test-consumers.yml`. Check clean builds without Go, offline rebuilds, explicit source builds, incompatible versions, corrupt archives and unsupported targets.
- [ ] Replace local archive paths in both host prototypes with staged packages. Verify default settings, feature rollback, original Unicode, renderer fallback and ASCII bypass. Record any manual steps and host policy concerns.

**Exit when** each candidate has a recorded [I1–I7 result](seamless-integration-architecture.md#consumer-acceptance-tests). Carry failures and untested combinations into the decision below. Only passing combinations qualify for distribution.

## 5. Decide whether to keep Go

**Default decision** — Keep Go if correctness, performance and host packaging pass. Evaluate each host separately. A failed integration is a reason to investigate before choosing a language.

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

## 6. Decide whether to enable by default

- [ ] Stage versioned SDK packages in `release-sdk.yml`. Check API compatibility with the previous supported version when available. Publish only verified targets with checksums, source instructions and rollback guidance.
- [ ] Publish the [performance comparison](requirements.md#performance-checks) and visual results for each tested backend. Mark any untested platform explicitly.
- [ ] Verify shell editing, Neovim, selection and copying across wrapped rows. Ask a Khmer reader to review the visual samples.
- [ ] Document installation, supported targets, licensing for redistributed fixtures and fonts, and the feature switch for rollback.
- [ ] Keep adaptive cell widths out of this release. Revisit them only with a separate design covering the grid, cursor, application width assumptions and reflow.
