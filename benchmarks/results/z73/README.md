# Z7.3 · CoreText glyph timings

This is a microbenchmark of first face resolution, a glyph miss and repeated hits. It does not measure shaping, GPU draws, scrolling, user-perceived latency or the full M6 controls. The candidate is opt-in. See [#12](https://github.com/hu13/khmer-font/issues/12) for the remaining performance work.

2026-12-24, Apple M4 Pro, macOS 27.2.1 arm64, Zig 0.17.1, Ghostty 44d45fd828674ec65077366c9aa725a7e4741c71. Both binaries include the regression test and [timing harness](../../../integrations/ghostty/z73/bench.zig). Only the candidate includes the two production changes. No separate runtime toggle exists. The older M6 pin, disabled-path profile, allocation and native-call counters and live frame matrix were not run here.

Each process discarded two warmup rounds. Each recorded round used a fresh 18 pt 144 dpi grid per character. Resolution includes index and glyph lookup, including deferred face loading where needed. Cold timing covers the first render into that grid. Warm time divides a batch of 4,096 cached requests by 4,096. Each series verifies that exactly one glyph is cached. The OS font cache can stay warm. Khmer MN raster size changes, so the cold timings include a different pixel count.

## Timing results

[Samples](samples.csv) in nanoseconds. Each entry gives the median and nearest-rank p95 for 60 rounds per character and build in stock, fit, fit, stock order.

| Character | Build | Resolve | Cold render | Warm hit |
| --- | --- | ---: | ---: | ---: |
| A | stock | 292.0 / 500.0 | 46,229.0 / 59,209.0 | 6.9 / 8.4 |
| A | fit | 291.0 / 667.0 | 45,833.5 / 63,792.0 | 6.9 / 8.4 |
| ខ | stock | 1,484,770.5 / 1,768,416.0 | 8,771.0 / 13,459.0 | 5.9 / 8.0 |
| ខ | fit | 1,500,896.0 / 1,832,750.0 | 8,375.0 / 15,291.0 | 5.9 / 7.3 |

The warm medians match at the reported precision. Median first resolution of ខ rose by 16.1 µs (about 1.1%). Both cold render p95s increased, by 4.58 µs for A and 1.83 µs for ខ. Two processes per build are insufficient to attribute those tails to the change. Repeat them alongside Z7.4 profiling.

## Reproduction

Set SRC to the absolute path to integrations/ghostty/z73 in this repository. In a fresh Ghostty checkout at the SHA above, build two test binaries. Ghostty hard-codes Debug at build.zig line 561. The temporary edit below selects the requested optimization for that test module only. Verify both build summaries report `compile test ghostty-test fast`. Keep this edit and the benchmark out of the candidate patch.

```sh
git apply "$SRC/khmer-fit.patch"
sed -i '' '561s/\.optimize = .debug/.optimize = config.optimize/' build.zig
cat "$SRC/bench.zig" >>src/font/SharedGridSet.zig
for mode in fit stock; do
    if [ "$mode" = stock ]; then
        git apply -R --exclude=src/font/SharedGridSet.zig "$SRC/khmer-fit.patch"
    fi
    zig build test -Doptimize=ReleaseFast -Demit-test-exe=true -Dtest-filter=KhmerFitBench --summary all
    cp zig-out/bin/ghostty-test "$mode-bench"
done
i=0
for mode in stock fit fit stock; do
    i=$((i+1))
    "./$mode-bench" >"run-$i-$mode.log" 2>&1
done
python3 "$SRC/summarize.py" . samples.csv
```
