# Library design

[Overview](README.md) · [Requirements](requirements.md) · [Build plan](build-plan.md)

## Ownership

The host owns terminal state, row breaks, style, font selection, shaping, glyph caching and drawing. The proposed Rust library identifies Khmer groups and maps their UTF-8 ranges to the cells already allocated by the host. Warp can call Rust directly. Ghostty can link the same implementation through a small versioned C ABI.

```text
host grid → visible row text + scalar cell offsets → khmer-core
                                                        ↓
host drawing ← native shaping of original text ← cluster spans
```

A cluster is a group the adapter should keep together when building a shaping run. Several clusters may share a run. The host can produce multiple glyphs for a cluster or combine several clusters into a glyph. Retain the shaper's offsets and advances within the group and anchor subsequent text at the host's original columns.

## Proposed additions

| Path | Responsibility |
| --- | --- |
| Cargo.toml | Rust workspace alongside the existing Go module |
| crates/khmer-core/ | Classification, segmentation, mapping and reusable output buffers |
| crates/khmer-ffi/ | Static library, checked C inputs and status conversion |
| include/khmer.h | Versioned C declarations and ownership rules |
| bindings/zig/ | Zig import and ABI smoke tests |
| tests/fixtures/ | Shared UTF-8 inputs, source cells and expected spans |
| integrations/warp/ and integrations/ghostty/ | Reproducible host revisions, build steps and prototype patches |
| benchmarks/ | Native layout and host rendering workloads |

Keep [Go grouping](../internal/khmer/khmer.go) as the starting reference for segmentation. Extract the source ownership idea from [arrange](../internal/screen/draw.go). Its space adjustment and border padding belong to the wrapper. Leave [font generation](../internal/cells/build.go), the piece table and the PTY in Go. Native shaping receives the original characters without legacy reordering or removal of join controls.

## Proposed Rust contract

```rust
pub struct Cluster {
    pub bytes: core::ops::Range<usize>,
    pub cells: core::ops::Range<u32>,
}

pub fn layout_into(
    text: &str,
    cell_offsets: &[u32],
    out: &mut Vec<Cluster>,
) -> Result<(), LayoutError>;
```

- Input is one contiguous visible row fragment. Split at cell gaps, hard row boundaries and redaction boundaries. Preserve source indices through any host-specific conversion.
- For N Unicode scalars supply N starting columns and one exclusive ending column, all row-relative and nondecreasing. Repeated starts allow several scalars to share a cell. The final entry includes any wide-cell continuation. Empty text takes one boundary.
- Emit only Khmer groups, in source order. Byte ranges are half-open UTF-8 offsets relative to the fragment. A group spanning scalar indices [i, j) gets cells [offsets[i], offsets[j]). A zero-width span never reserves a new column. Fall back if the host cannot place it safely.
- Clear output on entry, validate before emitting and reuse capacity. Invalid mapping returns an error with empty output. The adapter keeps the original cell map for cursor movement and hit testing.

### Worked mapping

For `Aក្រB` the five scalars are A, KA, COENG, RO and B. The Khmer group covers bytes [1, 10). With example host offsets `[0, 1, 1, 2, 3, 4]` the group occupies columns [1, 3) and B starts at 3. With `[0, 1, 1, 1, 2, 3]` the same bytes occupy [1, 2) and B starts at 2. Neither example dictates how the terminal should measure Khmer.

## C and Zig boundary

Propose `khmer_layout_v1` with a UTF-8 pointer and byte length, a uint32_t offset array and count, caller-owned output and capacity in records, and a required-count pointer. Each record holds four uint32_t values for exclusive-ended byte and cell ranges. Use size_t for counts. Reject unrepresentable byte offsets.

Allow a null output at zero capacity for sizing. Return distinct statuses for success, insufficient capacity, invalid UTF-8, invalid offsets and overflow. On insufficient capacity report the required count and write no partial records. Document alignment, non-overlap and lifetime rules. Retain no pointers and never unwind across the ABI. Verify record size and field offsets in Rust, C and Zig before publishing the header.
