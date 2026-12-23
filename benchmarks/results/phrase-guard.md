# Phrase width guard

Apple M4 Pro, macOS 27.2.1 arm64, Zig 0.16 ReleaseFast. Five samples of 100,000 synthetic 62-glyph runs with two spaces took 61, 60, 60, 59 and 60 ns per run. Median 60 ns. The bounded pass uses stack storage. This excludes shaping, drawing, host caches and Go calls. Live p95 remains open in [#12](https://github.com/hu13/khmer-font/issues/12).

```sh
mkdir -p bin
zig translate-c -lc include/khmer.h >bin/bench-c.zig
zig run -O ReleaseFast -lc --dep khmer-c -Mroot=bindings/zig/phrase_bench.zig -Mkhmer-c=bin/bench-c.zig
```

With the leading padding check, the same five-sample benchmark measured 64, 65, 71, 63 and 63 ns per run, median 64 ns. This is a synthetic check of the common in-bounds path only.

After extending padding to single words with multiple origins, the same synthetic benchmark measured 61, 62, 62, 62 and 62 ns per run, median 62 ns.

## Interaction review follow-up

The previous in-bounds workload returned before testing padding. The revised benchmark asserts the expected origin for each case before timing, then runs 100,000 iterations per sample on the same M4 Pro, Zig 0.16 ReleaseFast. All cases have 62 synthetic glyphs. The overflow cases use 45 columns of 22 px, with a 2 px deficit for one word or 8 px with one separator. The too-wide case has 44 columns.

| Case | Raw ns/run | Median ns/run |
| --- | --- | ---: |
| In bounds | 88, 86, 89, 96, 94 | 89 |
| Single word shifted left | 86, 88, 87, 85, 84 | 86 |
| Two words shifted left | 85, 83, 81, 86, 85 | 85 |
| Trailing blank | 84, 79, 82, 85, 84 | 84 |
| No available space | 81, 83, 79, 82, 84 | 82 |
| Too wide | 82, 82, 82, 78, 80 | 82 |

The updated loop also prevents the compiler from assuming constant code points. The old and new timing loops differ. These data cannot establish a rendering speedup or regression. Host cache invalidation, Core Text, drawing and frame p95 remain unmeasured.
