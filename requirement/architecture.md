# Library design

[Overview](README.md) · [Requirements](requirements.md) · [Build plan](build-plan.md)

See [Seamless integration](seamless-integration-architecture.md) for the public language APIs, automatic linking and compatibility policy.

## Ownership

The host owns terminal state, row breaks, style, font selection, shaping, glyph caching and drawing. The proposed Go package identifies Khmer groups and maps their UTF-8 ranges to the cells already allocated by the host. Go callers import the package directly. Warp (Rust) and Ghostty (Zig) call the same versioned C ABI through a thin cgo adapter.

```text
host grid → visible row text + scalar cell offsets → engine
                                                        ↓
host drawing ← native shaping of original text ← cluster spans
```

A cluster is a group the adapter should keep together when building a shaping run. Several clusters may share a run. The host can produce multiple glyphs for a cluster or combine several clusters into a glyph. Retain the shaper's offsets and advances within the group and anchor subsequent text at the host's original columns.

## Shared placement boundary

[Milestone M2e](build-plan.md#m2e-shared-placement-engine) separates the two sides of native shaping. A post-shaping function cannot retroactively select the source columns that the shaper consumed.

1. Before shaping, map each scalar to its cluster origin using the host's existing columns. Preserve original byte and cell spans for interaction. Resolve eligible padding from host-provided blank space and cursor or selection intervals before cache lookup. Include the result in the host cache key.
2. On a cache miss, the host shapes the original text and normalizes native indices to Unicode scalar offsets. The proposed placement call consumes positions, advances, scalar references, mapped columns, cell width and available padding. It returns caller-owned positions in run-relative device pixels or a whole-run fallback. Preserve glyph order, including repeated and nonmonotonic source indices. No per-glyph foreign calls.
3. At grid creation, the host measures the actual fallback fonts and styles. Shared arithmetic determines additional top and bottom padding. Keep the fixed grid distinct from LineStep, which applies to variable line placement after wrapping.

The host retains glyph IDs, vertical offsets, ink bounds, hit testing, font and cache lifetimes, rendering and grid mutations. Keep source mappings alongside visual positions so several glyphs can map to one cluster and a cluster can span several cells. Keep logical span queries separate from measured ink and edge hit testing. Keep the 256-scalar limit independent of glyph count. Overflow or unsupported runs must retain the original host layout.

### Provisional M2e interface

At [80dc6d7](../benchmarks/results/m2e.md) the internal Go placement package backs [the experimental C functions](../include/khmer.h). The opt-in Ghostty patch calls `khmer_row_metrics_v1` per grid and `khmer_place_v1` on eligible cache misses. Both natural and automatic modes return run-relative x origins. Keep native positions on rejection and ignore all scratch values on internal failure. The current adapter has separate limits of 256 scalars and 512 glyphs. Oversize input retains host placement intact.

Hosts may retain a `khmer_sources_v1` table built from original UTF-8 and offsets. Look up each glyph's source scalar in the table for its full logical cluster span. Use `khmer_glyphs_at_v1` to obtain all matching draw indices, including repeated and reordered marks. Neither function needs to run during drawing. They describe logical cells, so measured overhang into an adjacent cell still requires a host decision under [#25](https://github.com/hu13/khmer-font/issues/25).

The pre-cache `khmer_available_padding_v1` export supports parity checks. Ghostty still evaluates the guard locally because an extra transition would also affect warm draws. Consider batching that decision with mapping after [#12](https://github.com/hu13/khmer-font/issues/12). The reference adapter remains available until M2d passes.

### Occupied cells

The [sample 6 correction](../benchmarks/results/occupied.md) adds a provisional `KHMER_CONTAINED` policy to automatic placement. An eligible word has no safe padding, has another run on its right, and needs only a small width adjustment. Keep the natural origins until the renderer has all raster bounds. Hosts opting into this policy must fit the quads as one group within the original columns. A host without this capability must request `KHMER_NONE`. The policy participates in the shaping cache key. Intersecting selections and cursors disable the extra eligibility.

The Metal adapter computes bounds from transient grayscale quads, rounds projected sizes to device pixels and uses local texture coordinates for filtered sampling. The grid, glyph atlas, cluster indices and vertical offsets remain unchanged. [The c08d117 adapter](../benchmarks/results/guard.md) translates a fitting run when either edge crosses its allocation, including only explicitly granted padding. For larger runs it scales the complete group to fit. The 230/255 floor applies to the advance check in Go, as revised below. Only those scaled quads use pixel snapping and local texture sampling. A partial or interrupted batch, unsupported atlas, excessive size or larger reduction requires clamping individual text quads. This can alter internal spacing. Crop the transient width only where the bitmap cannot fit at its representable position. Keep this fallback experimental until extreme marks and decoration boundaries have visual coverage.

## Proposed additions

| Path | Responsibility |
| --- | --- |
| engine/ | Pure Go segmentation, UTF-8 validation and cluster mapping with caller-owned buffers |
| ffi/go/ | Separate cgo main package exporting the C entry point for native hosts |
| bindings/rust/ | Safe Warp wrapper around the C ABI |
| include/khmer.h | Versioned C declarations and ownership rules |
| bindings/zig/ | Zig import and ABI smoke tests |
| tests/fixtures/ | Shared UTF-8 inputs, source cells and expected spans |
| integrations/warp/ and integrations/ghostty/ | Reproducible host revisions, build steps and prototype patches |
| benchmarks/ | Native layout and host rendering workloads |

Keep [Go grouping](../internal/khmer/khmer.go) as the starting reference for segmentation. Extract the source ownership idea from [arrange](../internal/screen/draw.go). Its space adjustment and border padding belong to the wrapper. Leave [font generation](../internal/cells/build.go), the piece table and the PTY in Go. Native shaping receives the original characters without legacy reordering or removal of join controls.

## Proposed Go contract

```go
type Cluster struct {
    ByteStart, ByteEnd uint32
    CellStart, CellEnd uint32
}

func LayoutInto(text []byte, offsets []uint32, dst []Cluster) (required int, err error)
```

Extract classification and grouping rules into a dependency-free package shared with the CLI. Avoid importing the whole [legacy package](../internal/khmer/khmer.go) into the engine. Its initializer loads the embedded piece table and builds maps that native shaping does not use. Keep the CLI free of cgo dependencies from this feature.

- Input is one contiguous visible row fragment. Split at cell gaps, hard row boundaries and redaction boundaries. Preserve source indices through any host-specific conversion.
- For N Unicode scalars supply N starting columns and one exclusive ending column, all row-relative and nondecreasing. Repeated starts allow several scalars to share a cell. The final entry includes any wide-cell continuation. Empty text takes one boundary.
- Emit only Khmer groups, in source order. Byte ranges are half-open UTF-8 offsets relative to the fragment. A group spanning scalar indices [i, j) gets cells [offsets[i], offsets[j]). A zero-width span never reserves a new column. Fall back if the host cannot place it safely.
- Validate before emitting. On success read only the first required records. If len(dst) is too small, return the required count and a short-buffer error. Leave dst untouched on any error. The adapter keeps the original cell map for cursor movement and hit testing.

### Worked mapping

For `Aក្រB` the five scalars are A, KA, COENG, RO and B. The Khmer group covers bytes [1, 10). With example host offsets `[0, 1, 1, 2, 3, 4]` the group occupies columns [1, 3) and B starts at 3. With `[0, 1, 1, 1, 2, 3]` the same bytes occupy [1, 2) and B starts at 2. Neither example dictates how the terminal should measure Khmer.

## Native boundary

Propose `khmer_layout_v1` with a UTF-8 pointer and byte length, a uint32_t offset array and count, caller-owned output and capacity in records, and a required-count pointer. Each record holds four uint32_t values for exclusive-ended byte and cell ranges. Use size_t for counts. Reject unrepresentable byte offsets.

Require a writable `size_t *required`. Reject a null count pointer as invalid argument without dereferencing it. For a valid pointer initialize `*required` to zero before validating input. Allow null output only at zero capacity. Validate inputs before reporting a short buffer.

| Status | `*required` | Destination |
| --- | --- | --- |
| Success, including zero groups | Number written | Only the returned prefix is valid |
| Insufficient capacity, including a sizing call with groups | Total records needed | Unchanged |
| Invalid argument, invalid UTF-8, invalid offsets or overflow | Zero when writable | Unchanged |
| Internal failure | Zero when writable | Discard output |

Use distinct status codes for each error. A sizing call with no groups succeeds with count zero. Document alignment, non-overlap and lifetime rules. Retain no pointers and never unwind across the ABI. Verify record size and field offsets in Go, Rust, C and Zig before publishing the header.

Use one call per contiguous Khmer-containing run, with reusable host buffers. Skip the boundary entirely for ASCII. Keep Go pointers out of returned records and convert recoverable Go panics to an error status at the export boundary. Validate sizes before constructing slices. The host must supply valid pointers for the duration of the call.

The [Go archive build](https://pkg.go.dev/cmd/go#hdr-Build_modes) includes the Go runtime. Apply the [runtime and final link checks](go-core-build-architecture.md#final-application-link-checks) before declaring a host supported. Check target linker flags, [cgo cross-compilation requirements](https://pkg.go.dev/cmd/cgo) and host signal handling. A Rust implementation is an alternative behind the same header if the [benchmark decision](build-plan.md#6-decide-whether-to-keep-go) warrants it. Browser hosts need a separate JS or WebAssembly adapter and their own measurements.

The [row 007 experiment](../benchmarks/results/dense-spacing.md) extends the sample 6 policy to long unspaced runs. The three-quarter-cell limit governs translation into a blank. For a larger deficit, Ghostty can instead request `KHMER_CONTAINED` when the run already has eligible padding. The Go engine checks the complete advances against the 230/255 scale floor and the signed pixel range. The renderer checks actual bitmap bounds again within the run and any explicitly granted blank. Keep `KHMER_NONE` for blocked padding. The ordinary before and after policies retain their shift limit. No new ABI or cache key is needed because the choice is derived from the same shaped advances, grid and padding policy.

### Raster overhang after placement

The [PR 27 regression cases](../benchmarks/results/placement-review.md) supersede the second 230/255 check on painted bounds. Applying that limit twice could move a final glyph over its neighbour when the bitmap exceeded its admitted advance. Keep every complete supported grayscale group together at the largest fitting positive scale representable by the existing shader. A zero scale or unsupported group still uses the bounded fallback. Check every glyph against the available blank before selecting contained placement. A trailing zero-advance mark can sit left of the base's end. Further live overhang and scale coverage remains under [#25](https://github.com/hu13/khmer-font/issues/25).
