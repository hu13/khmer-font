# Khmer numerals in the Ghostty playground

Tested on f302004 plus this change, Ghostty 3b9972e41e7644502d808d324c3ba61697d490cd, Apple M4 Pro, macOS 27.2.1 arm64, CoreText and Metal, ReleaseLocal, 2×. The opt-in Go renderer uses automatic rows and natural placement.

[Before](../../integrations/ghostty/evidence/digits/before.png) · [After](../../integrations/ghostty/evidence/digits/after.png)

At 15 pt, the 40 × 8 fixture has 18 × 65 px cells. The middle scanline of ៣ in the first equation crossed only two stems before the fix. It now crosses three. All three repeated digits have a clear rightmost pixel on that scanline. All 11 separator cells match their blank-number controls. Two fresh background captures matched pixel for pixel. The Latin arithmetic and Khmer prose rows were unchanged from the original. These checks cover the pictured font and grid only.

Run from the repository root with the background-only shared benchmark build and a fresh output directory. The second command checks the saved image offline. Substituting before.png should fail at row 0, column 6.

```sh
python3 -B integrations/ghostty/digits.py bin/live/dyn-full/macos/build/ReleaseLocal/Ghostty.app/Contents/MacOS/ghostty bin/live/digits-run
python3 -B integrations/ghostty/digits.py check integrations/ghostty/evidence/digits/after.png
zig test bindings/zig/ink.zig
zig run -O ReleaseFast -lc bindings/zig/ink_bench.zig
```

## Checks and performance

All 12 background redraws matched the pre-digit build. Against the approved 8 pt references, 11 of 12 matched. The existing [hidden-cursor difference](../../integrations/ghostty/evidence/hidden-cursor/review.html) in shared mixed text remains pending review. The reference images are unchanged.

Zig 0.16 ReleaseFast, 100,000 iterations per sample, integer ns per operation rounded down. Classification and fitting use the existing cell and quad slices, with no allocator or FFI calls.

| Operation | Five samples | Median | p95 |
| --- | --- | ---: | ---: |
| Classify 10 digits | 2, 2, 1, 2, 2 | 2 | 2 |
| Fit 14 px into 18 px | 1, 1, 1, 1, 1 | 1 | 1 |
| Fit 23 px into 18 px | 1, 1, 1, 1, 1 | 1 | 1 |

[Raw ASCII scroll samples](digit-scroll.pending.json) use the [interleaved protocol](scroll.md) at 8 pt. All 4,608 updates matched with 40 shape cache hits each, zero misses, zero measured allocations and zero Khmer calls. Values below are update plus draw, in ms. Differences use paired burst p95s. Recompute with `python3 -B integrations/ghostty/scroll_report.py benchmarks/results/digit-scroll.pending.json`.

| Columns | Stock median / p95 | Disabled median / p95 | Shared median / p95 | Shared vs stock | Shared vs disabled |
| --- | --- | --- | --- | ---: | ---: |
| 80 | 0.537 / 1.055 | 0.539 / 1.082 | 0.575 / 1.066 | +7.4% | −2.0% |
| 160 | 0.972 / 1.831 | 1.011 / 1.942 | 0.895 / 1.929 | +6.9% | +0.3% |

The stock comparison exceeds the 5% target at both widths. [#12](https://github.com/hu13/khmer-font/issues/12) remains open. The digit branch runs only on natural Khmer runs. These measurements do not establish a cause for the ASCII difference. No full M6 rerun, live numeric frame timings, cold cache, edit, invalidation or interaction measurements for this change. Keep the renderer opt-in.
