# Go core build architecture

[Overview](README.md) · [Layout contract](architecture.md) · [Build plan](build-plan.md) · [Acceptance tests](requirements.md)

**Proposal.** Build one Khmer segmentation and cell-mapping engine in Go. The CLI can use it directly. Warp and Ghostty can link a target-specific static archive through a versioned C interface. Keep Go if the integration meets the [benchmark and packaging criteria](build-plan.md#6-decide-whether-to-keep-go).

The first deliverable is a [live Ghostty integration](build-plan.md#2-first-end-to-end-proof-of-concept-in-ghostty) that renders `Aក្រB` using the Go engine through Zig and the C ABI. The engine never launches a shell, loads the Khmer Cells table or installs fonts. The packages and commands below describe planned work.

Follow [Option C](build-plan.md#0-evaluate-existing-engines). Keep KTE in a separate evaluation checkout. [Option B](build-plan.md#option-b-after-a-rust-decision) would reuse KTE segmentation only if selected after a decision to switch to Rust.

## Package boundaries

```text
Go CLI → internal/khmer ────────────────────────┐
                                                ↓
Warp (Rust) → bindings/rust ─┐                engine
                             ├→ C ABI → ffi/go ─┘
Ghostty (Zig) → bindings/zig ┘
```

Arrows show calls. The renderer supplies visible Unicode and grid positions. It remains responsible for font selection, native shaping, drawing, cursor movement, selection, wrapping and copy.

| Proposed path | Responsibility |
| --- | --- |
| `engine/cluster.go` | Classify scalars and find Khmer group boundaries, including subscripts and join controls. |
| `engine/layout.go` | Validate input, count groups and write spans to reusable caller storage. |
| `engine/mapping.go` | Convert scalar indices into UTF-8 byte ranges and host column ranges. |
| `engine/engine_test.go` | Exercise fixtures, malformed input, concurrency and allocation benchmarks. |
| `ffi/go/` | cgo main package with an empty main, exported entry point and status translation. |
| `include/khmer.h` | Public C declarations, record layout, status codes and ownership rules. |
| `bindings/rust/`, `bindings/zig/` | Wrap the C interface and manage host scratch buffers. |
| `tests/fixtures/`, `tests/c/` | Shared mapping examples and a native caller for ABI checks. |
| `integrations/warp/`, `integrations/ghostty/` | Pin host revisions and record build instructions and renderer changes. |
| `benchmarks/results/` | Store raw measurements, machine details and the decision for each host. |

### Extract the existing Go logic

1. Capture the behavior of [Is, IsMark and Next](../internal/khmer/khmer.go) in fixtures before moving code. Preserve the CLI's existing rune-count semantics in its compatibility adapter.
2. Move the shared classification and grouping rules into `engine`. Use only the Go standard library. Keep the dependency direction from `internal/khmer` to `engine` so the archive avoids the legacy package's embedded piece table and map initialization.
3. Reuse the source-cell ownership idea from [arrange](../internal/screen/draw.go). Leave border padding, whitespace adjustment, private-use conversion, [font generation](../internal/cells/build.go) and PTY handling in the CLI.
4. Keep the current module for the prototype. In this checkout the import is `khmer-font/engine`. Decide on a public module path before promising external Go consumers a versioned import.

## One layout call

```go
type Cluster struct {
    ByteStart, ByteEnd uint32
    CellStart, CellEnd uint32
}

func LayoutInto(text []byte, offsets []uint32, dst []Cluster) (required int, err error)
```

The host filters redacted text, skips ASCII-only runs and submits one contiguous visible fragment per call. For N Unicode scalars, supply N row-relative starting columns plus one exclusive end. Repeated offsets are valid. Preserve the original text for shaping.

| Fragment | Scalar offsets | Returned UTF-8 bytes | Returned cells | Column of B |
| --- | --- | --- | --- | --- |
| `Aក្រB` | `[0,1,1,2,3,4]` | [1,10) | [1,3) | 3 |
| `Aក្រB` | `[0,1,1,1,2,3]` | [1,10) | [1,2) | 2 |

Both inputs contain the same three-scalar Khmer group. The host determines the space it occupies. The engine emits only Khmer groups and never rewrites the grid.

- Validate UTF-8, offset count, monotonicity and representable ranges before writing. Count groups in the validation pass. A second pass can fill the output without allocating a rune slice.
- On success, consume only the first `required` records. On insufficient capacity, return the full count and a short-buffer error without touching the destination. Grow and retry once. On invalid input, return zero and an error.
- Keep all scratch state local to the call or owned by the caller. Concurrent callers use separate writable buffers. Invalidate cached spans after edits or changes to source columns.
- If mapping fails, use the original host rendering path. Keep the host's original cell map for hit testing even when several glyphs share a cluster.

## Native interface and build

Use `khmer_layout_v1` as the stable symbol. The [native boundary](architecture.md#native-boundary) defines the record fields, count units and validation rules. The adapter borrows C buffers until return, retains no pointers and exposes no Go strings, slices or heap objects. Validate lengths before constructing Go slices. Convert recoverable panics to a failure status. Require non-overlapping buffers and valid alignment from callers.

From the repository root, after the packages exist, run the pure Go checks and build the native artifact separately.

```sh
CGO_ENABLED=0 go test ./engine ./internal/khmer
go test -race ./engine
go test ./...
mkdir -p build
CGO_ENABLED=1 go build -buildmode=c-archive -o build/libkhmer.a ./ffi/go
```

The archive build produces `build/libkhmer.a` and a generated `build/libkhmer.h`. Check the generated declarations against `include/khmer.h` in CI. Ship the public header and matching archive with the target OS, architecture, toolchain versions and required linker flags. Keep the generated header as a build artifact.

- Compile a small C caller against the public header. Verify field sizes and offsets, null output with zero capacity, invalid UTF-8, repeated offsets, insufficient capacity and unchanged output on failure. Run the same fixtures through Rust and Zig.
- Build once per supported target. Verify the [Go build mode](https://pkg.go.dev/cmd/go#hdr-Build_modes) on each target and provide a matching [C cross-compiler](https://pkg.go.dev/cmd/cgo) for cross-builds. Test startup, signal handling and shutdown in the host because the archive includes the Go runtime.
- In Warp, call the adapter before splitting shaping runs. Test both programming-ligature settings. In Ghostty, verify run boundaries before dispatching to HarfBuzz or CoreText. Keep a feature switch for rollback in each host.
- Browser terminals need a separate JavaScript or WebAssembly integration. The native archive covers only hosts that can link it.

## Final application link checks

1. Inventory each host's native dependencies, including dynamically loaded components. Check for another embedded Go runtime using the dependency graph and final link map. Multiple independent Go runtimes are a compatibility risk. The [Go runtime discussion](https://github.com/golang/go/issues/65050) concerns shared libraries, so it does not establish the behavior of every static link.
2. If another Go archive is present, evaluate a single combined Go archive with one runtime where the host controls both builds. Otherwise leave that configuration unsupported pending evidence and evaluate the alternative core in phase 6. Do not assume that a successful link proves correct runtime behavior.
3. For Ghostty on macOS, follow dependencies through the intermediate library into the app link. Record required frameworks, system libraries, deployment minimum and link order in `packaging/targets/`. Verify candidates such as CoreFoundation, Security and `-lresolv` from the actual build rather than hard-coding a universal list.
4. Run the packaged application on the target. Exercise startup, concurrent layout under sustained redraw, host signal handling and shutdown. Compare with the feature disabled. Attach the final link command, link map and test outcomes to I7.

## From archive to consumer package

The archive command is for package producers and explicit source builds. Follow the [distribution and compatibility policy](seamless-integration-architecture.md#distribution-and-compatibility) to deliver the Rust, Zig and CMake packages. Test the packaged versions without Go installed before marking any binary target supported.

## Benchmark decision

Measure pure Go, the native call including mapping, and complete frames separately. Run `go test ./engine -run '^$' -bench . -benchmem -count 10` for Go allocations and throughput. Collect individual native-call and frame timings in the host harness for percentiles. Go benchmark averages alone cannot establish p95.

| Proposed target | Evidence |
| --- | --- |
| ASCII bypass | Zero layout calls and zero extra allocations |
| Warm common Go path | Zero allocations per operation with reused buffers |
| Dense 120-column Khmer row | Native call p95 below 50 µs |
| 40-row redraw | Increase in p95 frame time below 2 ms with the feature enabled |
| Packaging | Prefer less than 2 MiB added to the stripped host binary |
| Integration | Pass [I1–I7](seamless-integration-architecture.md#consumer-acceptance-tests) for each claimed host and target |
| Correctness | Pass all shared fixtures and [R1–R7](requirements.md#release-criteria-for-the-first-native-integration) |

These targets are provisional. Follow the [measurement protocol](build-plan.md#6-decide-whether-to-keep-go) and record a decision for each host. Keep Go when it passes. If costs come from buffer churn or excessive calls, reuse buffers and batch work before retesting. If the renderer dominates, fix the host path. Compare a Rust implementation behind the same ABI only if Go-specific costs persist or a host cannot accept the runtime or build dependencies. Leave untested hosts undecided.
