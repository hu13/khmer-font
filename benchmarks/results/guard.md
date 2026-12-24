# M2e review follow-up

Commit c08d117, macOS 27.2.1 arm64 on Apple M4 Pro, Ghostty 3b9972e41e7644502d808d324c3ba61697d490cd, CoreText, Khmer MN, Metal, Zig 0.17.1 ReleaseFast and Xcode ReleaseLocal. [Reproduction](../../integrations/ghostty/poc.md#two-sided-neighbours-and-repeated-redraws). The patches applied to pristine pinned files matched the reference and shared build sources. This was a source replay and incremental build. Clean-build qualification remains open.

## Raster and ABI

The previous raster guard could skip a 146 px span with a 132 px budget even though the shaper admitted its advances. Five Zig tests cover uniform scaling, that fallback, left overhang, interruptions and unsupported quads. The fallback can move marks relative to their base or crop an oversized bitmap. It needs visual review before default use. Only scaled automatic quads opt into the Metal sampling changes. The legacy fit path retains its previous coordinate math.

The full make verify suite and 10 Python tests passed. C tests include corrupted UTF-8, invalid offsets and out-of-range glyph indices. All three count exports clear the count on recoverable Go panic. Invalid C memory remains the caller's responsibility. The malformed-input checks exercise validation without forcing a panic.

[Five synthetic timings](guard-bench.txt), 100,000 runs per sample, include copying transient quads. Median ns/run for unchanged, scaled and fallback were 5, 8 and 8 for six quads and 56, 88 and 95 for 62 quads.

## Live controls

[Cell differences and sample 6 masks](guard-ink.json) store both sides for each sample and all four bar styles. Each size used two launches with identical decoded pages. The previous symmetric crop started at x=8 when the actual grid started at x=4. That lost four leftmost pixels of the transformed word and falsely failed the 18 pt gap check. Explicit zero padding removes the assumption. The existing 2 px tolerance is unchanged.

| pt | Word end exclusive | Regular bar start | Inner gaps in px | Shared mask pixels across styles |
|---:|---:|---:|---|---:|
|18|131|141|3, 6, 5, 5|0|
|24|172|186|3, 10, 6, 10|0|
|32|227|244|4, 13, 7, 12|0|

All 32 independently based samples and two added ក controls preserved both adjacent cyan bar cells at all three sizes. The raw leading vowels 24 and 25 changed the preceding bar. Sample 25 also affected the next bar. The cursor stayed in column 1 after its zero-width mark (zero-based). Stock at 18 pt also showed both leading-mark differences and other changed neighbours on its shorter rows. Keep [#25](https://github.com/hu13/khmer-font/issues/25) open.

Smoke and cursor movement passed. Updated Zig and shared automatic rows and sample 6 bar controls matched on all four pages each at 18 pt. Against the previous automatic build the last two pages changed, so previous golden captures cannot establish parity with the new guard. Recheck with a Khmer reader. Borderless stock and disabled controls matched on the second pass. One earlier stock capture varied across launches. Legacy fit differed even between launches of each binary. Exact legacy parity remains unproven under [#23](https://github.com/hu13/khmer-font/issues/23).

## Render-thread timing

[Raw trials](guard-redraw.json) store elapsed ns, mapping calls, placement calls and natural shaping misses per frame. Five rotating trials per mode used 120 × 40 cells, 8 pt, vsync off, 60 complete alternating redraws per workload. Discard the first five for timings. Measure elapsed time from frame update through drawFrame(false), excluding display presentation. Each cell below shows the median of trial medians, median of nearest-rank trial p95s and range of trial p95s in ms. The last columns are medians of paired trial p95 changes.

| Workload | Stock | Disabled | Shared | Disabled vs stock | Shared vs disabled |
|---|---|---|---|---:|---:|
| ASCII | 0.804 / 1.471 (1.379–1.573) | 0.909 / 1.493 (1.452–1.606) | 0.841 / 1.507 (1.462–1.545) | +7.5% | −1.5% |
| Mixed | 1.966 / 3.098 (2.819–3.348) | 1.829 / 3.156 (2.893–3.527) | 2.133 / 3.645 (3.322–4.179) | +3.3% | +15.5% |
| Dense | 2.227 / 4.202 (3.321–4.336) | 2.447 / 3.770 (3.593–4.442) | 2.585 / 4.284 (3.800–5.151) | +5.7% | +6.2% |
| Occupied | 2.684 / 4.113 (3.359–4.385) | 2.430 / 3.774 (3.424–4.670) | 3.013 / 4.134 (3.986–5.241) | +10.9% | +12.2% |

No measured ASCII or disabled frame made a mapping or placement call. Mixed, dense and occupied shared frames made 440, 40 and 681 mapping calls respectively after warm-up. Placement calls totaled 1, 1 and 4 in the first five frames per trial and zero thereafter. Each Khmer workload had higher shared p95 than disabled in four of five trials. The test changes several features together and cannot isolate mapping cost. Keep the path opt-in pending [#12](https://github.com/hu13/khmer-font/issues/12), including allocations, cache invalidation, scrolling, edits and unchanged frames.
