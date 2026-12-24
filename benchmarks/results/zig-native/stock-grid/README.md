# Stock grid experiment

On 2026-12-24, b949e44 on Ghostty 3b9972e41e76, Apple M4 Pro, macOS 27.2.1 arm64, CoreText and Metal at 2×. Same release settings and tools as the [native measurements](../README.md). The user reported extra spacing in ASCII. The original playground reserves vertical space for fallback ink when creating the grid. It increased the row step from 40 to 65 px at 15 pt and from 21 to 36 px at 8 pt regardless of content.

## Functional result

Follow the [build and reproduction instructions](../../../../integrations/ghostty/poc.md#stock-grid-playground). At 15 pt each 40 × 40 capture measured 720 × 1600 px. All six ASCII frames before and after Khmer matched stock, including disabled controls. The [mixed capture](shared-mixed.png) passed digit strokes, separator preservation and clear top and bottom scanlines in all 40 rows. See [RGB hashes](grid.json). All [seven copy checks](selection.json) passed at 18 pt including resize from 40 to 47 columns. The pinned headless suite passed on rerun after an unrelated shell process timing failure in TestTerminalSeesTheShell.

The local compact ZIP passed extraction, signature, bundled configuration and pager checks. SHA-256 was `5185ad6871c6a02e2718f62de27e89e1795ea7e0cbab462e01e137b4de7b1575`. Native-speaker visual acceptance of vertical compression and the [style and scale matrix](https://github.com/hu13/khmer-font/issues/20) are pending.

## Diagnostic performance only

[Standalone samples](ink.txt) from Zig ReleaseFast include five batches of 100,000 operations per case. For 62 quads the median was 72 ns for translation and 88 ns for scaling. Run `zig run -O ReleaseFast -lc bindings/zig/ink_bench.zig`.

Run `python3 -B integrations/ghostty/dynamic.py "$ROOT" "$OUT" 1` with the background builds. [Raw data](dynamic.pending.json) and [timing and counter summary](dynamic.csv) use dynamic_report.collect and summarize_batches. All 1,296 stimuli were accounted for across scrolling, edits and unchanged frames. ASCII images matched stock at both widths and all 8 pt captures kept 21 px rows. Cold mixed and dense runs each mapped once per width with two and one placements respectively. Warm rows recorded zero allocations, maps and placements. Zig calls are local. No foreign engine calls occurred.

| Scroll p95 in ms | Stock | Disabled | Compact |
| --- | ---: | ---: | ---: |
| ASCII 80 | 0.301 | 0.251 | 0.257 |
| Dense 80 | 0.468 | 0.468 | 1.819 |
| ASCII 160 | 1.284 | 1.005 | 0.372 |
| Dense 160 | 4.747 | 4.838 | 0.966 |

Dense 80-column scrolling exceeded both controls again. The 160-column results varied in the opposite direction. The build and test workloads overlapped this single batch. Repeat in isolation under [#12](https://github.com/hu13/khmer-font/issues/12) before any default change. M6 remains open.
