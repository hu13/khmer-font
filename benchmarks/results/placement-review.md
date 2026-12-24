# Placement regressions from PR 27

Reproduced against 2cc1441 on macOS 27.2.1 arm64, Apple M4 Pro, Zig 0.16.0. Both geometry tests failed before the fixes and passed afterward.

* In a 132 px allocation, a 145 px advance span passes the Go admission test. A 146 px advance span fails. With 148 px of actual ink, the former raster fallback moved a 40 px glyph to x=92 over its neighbour at x=87–106. A uniform 225/255 transform preserves the gap and keeps all ink inside the allocation.
* At 38 px per cell in ten columns, a base ending at x=410 exceeds the 28 px allowance. The mark at x=395 previously masked this overflow. Both blank directions now request contained placement. A blocked run stays blocked.

Run `make test-headless` and `make bench-native`. The latter uses ReleaseFast, five samples of 100,000 operations, integer ns per run. These bounded calculations use caller storage and introduce no allocator or native calls.

| Case | Samples | Median | p95 |
| --- | --- | ---: | ---: |
| Check padding, 62 glyphs | 17, 17, 17, 17, 17 | 17 | 17 |
| Six quads, final width 38 | 9, 9, 9, 8, 9 | 9 | 9 |
| 62 quads, final width 38 | 90, 98, 102, 88, 99 | 98 | 102 |

These are synthetic regressions. They establish neither live font prevalence nor M6 performance. The [preceding comparison](dense-spacing.md) still requires visual review and a full benchmark rerun. Keep the experiment opt-in.
