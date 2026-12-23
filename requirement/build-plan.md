# Build plan

[Overview](README.md) · [Requirements](requirements.md) · [Library design](architecture.md)

Each phase should produce a reviewable change on the fork. The commands for future Rust, C and Zig targets apply once those targets exist.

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

## 3. Extract the Rust library

- [ ] Create the Cargo workspace and `khmer-core` with the [mapping contract](architecture.md#proposed-rust-contract). Keep host types and platform font dependencies outside the core.
- [ ] Run the shared cases with `cargo test -p khmer-core`. Add randomized tests for UTF-8 boundaries, monotonic spans, repeated offsets, invalid lengths and very long combining sequences.
- [ ] Replace prototype logic in Warp with a local Cargo dependency. Reuse scratch buffers. Invalidate affected runs after edits, style changes, resizing and font changes.
- [ ] Compare native results with the reference captures and confirm disabling the feature restores baseline behavior.

**Exit when** Warp meets R1–R7 and the existing Go CLI builds independently.

## 4. Expose the C ABI and integrate Ghostty

- [ ] Build `khmer-ffi` with `cargo build --release -p khmer-ffi`. Provide the header, target-specific link instructions and a C smoke test that exercises sizing, insufficient capacity and invalid input.
- [ ] Link the static library in a Zig test using `@cImport`. Compare its output with the Rust fixtures and run under a memory checker where supported.
- [ ] Pin a Ghostty revision. Inspect [shape.zig](https://github.com/ghostty-org/ghostty/blob/main/src/font/shape.zig) and [run.zig](https://github.com/ghostty-org/ghostty/blob/main/src/font/shaper/run.zig). Verify how font selection and cursor boundaries split runs before selecting a hook.
- [ ] Pass the original text to the host shaper and map positions back to the row. Exercise CoreText on macOS and HarfBuzz on Linux. Verify cache invalidation and fallback with a missing Khmer font.

**Exit when** C and Zig agree with Rust on every shared fixture and Ghostty passes the same rendering checks as Warp.

## 5. Decide whether to enable by default

- [ ] Publish the [performance comparison](requirements.md#performance-checks) and visual results for each tested backend. Mark any untested platform explicitly.
- [ ] Verify shell editing, Neovim, selection and copying across wrapped rows. Ask a Khmer reader to review the visual samples.
- [ ] Document installation, supported targets, licensing for redistributed fixtures and fonts, and the feature switch for rollback.
- [ ] Keep adaptive cell widths out of this release. Revisit them only with a separate design covering the grid, cursor, application width assumptions and reflow.
