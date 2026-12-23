# Phrase width guard

Apple M4 Pro, macOS 27.2.1 arm64, Zig 0.16 ReleaseFast. Five samples of 100,000 synthetic 62-glyph runs with two spaces took 61, 60, 60, 59 and 60 ns per run. Median 60 ns. The bounded pass uses stack storage. This excludes shaping, drawing, host caches and Go calls. Live p95 remains open in [#12](https://github.com/hu13/khmer-font/issues/12).

```sh
mkdir -p bin
zig translate-c -lc include/khmer.h >bin/bench-c.zig
zig run -O ReleaseFast -lc --dep khmer-c -Mroot=bindings/zig/phrase_bench.zig -Mkhmer-c=bin/bench-c.zig
```

With the leading padding check, the same five-sample benchmark measured 64, 65, 71, 63 and 63 ns per run, median 64 ns. This is a synthetic check of the common in-bounds path only.

After extending padding to single words with multiple origins, the same synthetic benchmark measured 61, 62, 62, 62 and 62 ns per run, median 62 ns.
