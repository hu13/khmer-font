# Occupied right edge in Ghostty

At `3707caa`, the pinned Ghostty Metal renderer keeps sample 6, `សក្តានុពល`, clear of an adjacent `|` at the tested sizes. [Before](../../integrations/ghostty/evidence/occupied-before.png) and [after](../../integrations/ghostty/evidence/occupied-after.png) are complete 18 pt captures. Open [the local comparison](../../integrations/ghostty/evidence/occupied.html) beside those files to see the first row enlarged.

## Why the first attempt failed

The original grid fallback placed the final glyph beyond the run boundary. The [earlier controls](m2e-ink.json) shared five mask pixels with the regular bar. Scaling that fallback cleared the bar but left three internal gaps of 16, 4 and 6 px at 18 pt. It merged the first two glyphs. The next version preserved native origins through the raster step. Pixel-aligned projected sizes and glyph-local sampling also resolved observed launch-to-launch differences on the test captures. The exact source of the earlier variation was not isolated.

The automatic path admits a contained word only when the advance deficit fits the available scaling budget. It rejects leading Khmer digits, overflow with spaces and isolated clusters. The renderer checks actual transient grayscale quad bounds and uses one horizontal transform for the complete run. It reserves one pixel for rounding and skips scaling below 230/255. Cached glyphs, host columns and y offsets stay unchanged. The host must still handle unsupported bounds. Partial batches, interleaved decorations, fallback faces and more severe overflow remain outside this guarantee.

## Measurements

Apple M4 Pro, macOS 27.2.1 arm64, Khmer MN fallback, CoreText, Metal, pinned Ghostty `3b9972e41e7644502d808d324c3ba61697d490cd`, Zig 0.17.1 ReleaseFast, Xcode ReleaseLocal. Both the reference and shared patch sequences replayed from pristine source and matched the tested files. [Reproduce](../../integrations/ghostty/poc.md#occupied-right-edge).

| Size | Word mask end, exclusive | Regular bar start | Inner gaps, px | Shared pixels |
| --- | ---: | ---: | --- | ---: |
| 18 pt | 127 | 137 | 2, 6, 4, 6 | 0 |
| 24 pt | 169 | 182 | 2, 10, 7, 9 | 0 |
| 32 pt | 222 | 240 | 4, 12, 8, 11 | 0 |

[All 12 cases](occupied-ink.json) preserved the isolated bar and matched the composite of the word and bar controls. Each size ran twice with regular, cyan, bold and italic bar requests. Gap edges must stay within two device pixels of the free word after scaling to its measured width. The controls use luminance above 100 for foreground and a separate full-color composite comparison. Both earlier broken captures failed the new checks.

At 18 pt both implementations agreed on all four edge pages and all four corpus pages. All four corpus pages also matched the prior shared candidate before this correction. Disabled output matched stock and the [previous control hashes](m2e-disabled.json). The cursor smoke, forced error, distant cursor and horizontal style tests passed. Requested styles do not establish actual face selection ([#24](https://github.com/hu13/khmer-font/issues/24)).

The diagnostic surface test compared selections and private pasteboard bytes in stock, disabled and shared Ghostty. All three returned `Aក្រB`, the full word and `Aក្រB` after resizing from 40 to 47 columns. Drags on the adjacent cells returned `ល`, `|`, `ល|` and `|` in reverse. These calls exercise Ghostty's own surface mouse API. OS pointer injection and transient visual stability throughout a drag were not tested.

## Cost

[Go 1.27.5 samples](occupied-go.txt) measured a median of 9.707 ns and a maximum of 9.809 ns per five-glyph contained word with zero heap allocations. [Zig 0.16 ReleaseFast samples](occupied-raster.txt) include resetting a synthetic scratch array before each call. Five batches of 100,000 operations gave median / nearest-rank p95 of 4 / 4 ns for six in-bounds quads, 7 / 7 ns with overflow, 52 / 53 ns for 62 in bounds and 99 / 100 ns with overflow. The percentiles describe batch averages. These isolated probes exclude the GPU and native call transition.

### Instrumented render callbacks

[Raw measurements and private selection checks](occupied-frames.json) use the [M2e measurement method](m2e.md#render-callbacks) with one additional workload of 16 word and bar pairs per row. Vsync was off. Each workload sent 100 updates to a 120 × 40 grid at 8 pt. Times include startup and idle callbacks through draw submission. The samples do not measure GPU completion. A first attempt lost diagnostic counters during a binding refresh and was rejected. The rerun verified grid calls, placement calls and cache misses.

| Workload | Stock p95 ms | Disabled p95 ms | Shared p95 ms | Shared cold placements | Warm placements per update | Mapping calls per active update |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ascii | 1.319 | 1.451 | 1.469 | 0 | 0 | 0 |
| mixed | 2.093 | 2.402 | 2.918 | 3 | 0 | 440 |
| dense | 2.624 | 3.405 | 3.639 | 1 | 0 | 40 |
| occupied | 2.520 | 2.512 | 3.508 | 2 | 0 | 640 |

ASCII frames and disabled builds made zero mapping and placement calls. Each shared grid made one metrics call. The occupied workload added 0.997 ms at p95 versus disabled in this run. Repeated mapping before cache lookup still warrants profiling under [#12](https://github.com/hu13/khmer-font/issues/12). This single run cannot establish M6 performance or native allocation behavior.
