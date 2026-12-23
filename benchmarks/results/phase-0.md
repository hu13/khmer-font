# M0 · Khmer segmentation reference

**2026-12-23 · macOS 27.2.1 arm64 · Apple M4 Pro.** Continue with the independent Go core. All 277 Khmer spans matched in the pinned corpus. KTE also computes column widths, while this project needs to preserve the grid supplied by the renderer. None of these measurements exercises a terminal window.

## Correctness

- [KTE 27d18b3](https://github.com/touchde/khmer-terminal-engine/tree/27d18b34b5c78c3ecd6f024d046625561b091c18) (MIT), Rust and Cargo 1.100.0. Locked workspace tests including doctests passed 77, failed 0, ignored 0. Its [conformance test](https://github.com/touchde/khmer-terminal-engine/blob/27d18b34b5c78c3ecd6f024d046625561b091c18/crates/kte-unicode/tests/corpus.rs) checks actual Rust segmentation against the JSON reference.
- Go 1.27.5. Ran the [span comparison](../../tools/kte-compare/compare_test.go) on the original `internal/khmer.Next` from `17eb4ce5f530d950ecf5217817b266431cf56b5e` and repeated it on the extracted CLI adapter and [engine](../../tools/kte-compare/layout_test.go). All three passed 34 cases, 1,565 UTF-8 bytes and 277 Khmer groups. There were **zero Khmer segmentation discrepancies**. This checks half-open byte ranges containing Khmer in unnormalized input. Non-Khmer segmentation is out of scope. In `mixed-0005`, for instance, KTE groups the Latin e and combining accent while the CLI processes them separately.
- Dataset is every ID in [khmer_corpus.json](https://github.com/touchde/khmer-terminal-engine/blob/27d18b34b5c78c3ecd6f024d046625561b091c18/tests/corpus/khmer_corpus.json), SHA-256 `9b1c7a810d4c38f8d5345fe5748ddd9b9c935c73252bb9aefe2f89a37e737977`. The corpus has limited coverage. Keep independent fixtures for controls, malformed input and incremental writes.

### Host-column policy

For `Aក្រB`, the [C probe](../../tools/kte-compare/testdata/probe.c) reported byte 10 as the next boundary from byte 1 in every model. Measured prefix widths give B at column 4 for Wide, 3 for Compact, and 3 for both legacy models. [KTE layout](https://github.com/touchde/khmer-terminal-engine/blob/27d18b34b5c78c3ecd6f024d046625561b091c18/crates/kte-cell/src/lib.rs) accumulates model widths. Its [C API](https://github.com/touchde/khmer-terminal-engine/blob/27d18b34b5c78c3ecd6f024d046625561b091c18/include/kte.h) has no parameter for host offsets.

| Go fixture | Host offsets | Go result | KTE comparison |
| --- | --- | --- | --- |
| `coeng-two` | `[0,1,1,2,3,4]` | [1,10) bytes, [1,3) cells, B at 3 | Compact and legacy happen to agree |
| `coeng-one` | `[0,1,1,1,2,3]` | [1,10) bytes, [1,2) cells, B at 2 | None of the tested models gives 2 |

Both [fixtures](../../tests/fixtures/layout.json) passed. This is an intentional policy difference. Do not use KTE widths as expected host columns.

The [Kitty patch](https://github.com/theamdara/kitty-khmer-script-support/commit/df63ea249c74b44a3967ab58a4a7b1e266b91956) expands cells based on shaped advances. Carry three visual regressions into the Ghostty checks. Render `AកែB` and verify the pre-base vowel is visible. For `Aស្ត្រីB` check that stacked marks stay unclipped at two font sizes and B stays at the host column. Select the Khmer group, copy and compare the original bytes, then erase it and check the border on a following column. Live visual and selection results remain unverified.

## Segmentation measurements

Each batch scans all 34 strings 10,000 times after JSON parsing. Values are mean nanoseconds per complete corpus for ten batches. Go uses the original CLI's UTF-8 to rune conversion and `Next`. Rust iterates UTF-8 with `kte_unicode::clusters`, including general Unicode grapheme rules. Neither benchmark measures width, exported records, FFI or shaping.

| Implementation | Raw ns per corpus | Median of means |
| --- | --- | --- |
| Legacy Go | 3876, 3696, 3582, 3615, 3729, 3584, 3455, 3508, 3418, 3471 | 3583 |
| KTE Rust | 10127, 10016, 10088, 9985, 10181, 10314, 10050, 10192, 10092, 10174 | 10109.5 |

Go used the standard optimized test build. `ReportAllocs` measured 34 allocations and 2,520 bytes per corpus. Rust used the workspace release profile with thin LTO and one code generation unit, discarding a warmup batch. Rust allocations were not measured. Workloads share inputs but differ in Unicode scope. These results do not decide the implementation language or establish frame-time percentiles.

The release KTE archive measured 33,093,736 bytes. Apple Clang 21 with dead stripping produced a 33,432-byte stripped baseline executable and a 375,016-byte executable calling KTE width and boundary functions, a 341,584-byte increase. This includes the probe logic and only linked functions. Final host growth, the Go archive, startup and resident memory require separate measurements.

## Reproduce from the project root

Use a disposable KTE checkout. The Rust example only exists there for this measurement. No KTE dependency is needed for normal builds.

```sh
set -eu
tmp=$(mktemp -d)
kte="$tmp/kte"
git clone https://github.com/touchde/khmer-terminal-engine "$kte"
git -C "$kte" checkout --detach 27d18b34b5c78c3ecd6f024d046625561b091c18
export KTE_CORPUS="$kte/tests/corpus/khmer_corpus.json"
shasum -a 256 "$KTE_CORPUS"
(cd "$kte" && cargo test --workspace --locked)
go test -count=1 -v ./tools/kte-compare
go test -count=1 -run TestLayoutFixtures ./engine

mkdir -p "$tmp/legacy/tools/kte-compare"
git archive 17eb4ce5f530d950ecf5217817b266431cf56b5e go.mod go.sum internal/khmer | tar -x -C "$tmp/legacy"
cp tools/kte-compare/compare_test.go "$tmp/legacy/tools/kte-compare/"
(cd "$tmp/legacy" && go test -v -count=1 ./tools/kte-compare && go test ./tools/kte-compare -run '^$' -bench BenchmarkLegacy -benchtime=10000x -count=10)
mkdir -p "$kte/crates/kte-unicode/examples"
cp tools/kte-compare/segment.rs "$kte/crates/kte-unicode/examples/phase0.rs"
(cd "$kte" && cargo run --locked --release -p kte-unicode --example phase0)

# macOS static-link size comparison
(cd "$kte" && cargo build --release --locked -p kte-capi)
lib="$kte/target/release/libkte_capi.a"
src=tools/kte-compare/testdata/probe.c
cc -Os -Wl,-dead_strip -I"$kte/include" "$src" -o "$tmp/base"
cc -Os -Wl,-dead_strip -I"$kte/include" -DUSE_KTE "$src" "$lib" -o "$tmp/with-kte"
strip "$tmp/base" "$tmp/with-kte"
stat -f '%z %N' "$lib" "$tmp/base" "$tmp/with-kte"
"$tmp/with-kte"
```
