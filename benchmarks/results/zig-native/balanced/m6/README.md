# Ghostty M6 · Balanced native Zig

Candidate [70bd88f](https://github.com/hu13/khmer-font/commit/70bd88f)
with Ghostty `3b9972e41e7644502d808d324c3ba61697d490cd`, 2026-12-24.
Apple M4 Pro, macOS 27.2.1 arm64, CoreText, Metal, 2×, Zig 0.17.1
ReleaseFast and Xcode ReleaseLocal. Identical 20% cell-height adjustment
for stock, disabled and enabled. The latter two use the same binary.
The reports call enabled `shared`. Neither the font-boundary experiment nor
the inline timing probes are included. No change to the shipped renderer.

## Dispatch

[Raw data](dispatch.json) · [Reduced data](dispatch.csv) ·
[General benchmark](../shaper-rows/README.md)

The previous shaper benchmark dispatched the generic iterator on every
row. This variant applies the same codepoint scan and compile-time iterator
selection as the renderer. It still excludes GPU cell generation and drawing.
The 12 measured trials used the same inputs, font, grid, build order and
width controls as M6.2.

| ASCII, 120 × 40 | Stock | Disabled | Enabled | Enabled vs disabled |
| --- | ---: | ---: | ---: | ---: |
| Iteration, median µs | 50.3 | 56.7 | 59.3 | +3.74% |
| With shaping, median µs | 196.6 | 207.5 | 205.2 | −0.79% |

The last column is the median of within-trial changes. The enabled
iteration difference vs disabled is smaller than the previous 7.47–7.71%.
Disabled still exceeds stock by 16.01% during iteration. This narrows the
investigation to differences present when the Khmer branch is bypassed.
It does not establish that the row scan alone caused either difference.
Against stock, enabled iteration was +18.72% and shaping +5.51%.
Keep the ASCII investigation open in [#12](https://github.com/hu13/khmer-font/issues/12).

## Visual checks

[Comparison](../../../../../integrations/ghostty/evidence/balanced-m6/review.html) ·
[Selection and copy](selection.json)

All 15 independent background captures passed the automated checks. The
12 redraws have the expected grid, occupied rows and clean right margin.
All modes produced the expected seven selections and copied the original
Unicode to a private pasteboard, including the resize from 40 to 47 columns.
The PNGs retain the same decoded RGB as the captures. Their metadata was
removed. These checks cannot assess native readability.

## Headless checks

`make -j 2 test-headless` passed with the pinned KTE corpus, including
Go tests, race checks, native tests and 62 Python harness tests. The
[Go benchmarks](go.txt) used ten 100 ms repetitions per case. All 35
cases reported zero allocations per operation. Median 120-column
LayoutInto costs were 187.7 ns ASCII, 813.05 ns mixed and 1164.5 ns dense.

## Native row mapping

[Raw samples](native.txt) from `KHMER_RAW_SAMPLES=1 make bench-native`
with standalone Zig 0.16 and Go 1.27.5. Each case packs 180 scalars into
60 groups spanning 120 columns, except the empty ABI control. Each entry
is median / p95 in nanoseconds over 1,000 calls.

| Path | Empty | Uncached | Alternating cache miss | Cache hit |
| --- | ---: | ---: | ---: | ---: |
| Zig caller through C to Go | 42 / 84 | 1667 / 2084 | 1792 / 1875 | 375 / 458 |
| Native Zig | — | 333 / 334 | 500 / 625 | 375 / 375 |

Both pass the project’s 50 µs mapping target. This measures CPU mapping
only. In particular, the Go results cannot explain the disabled slowdown
in a Ghostty binary built without Go.

## Dynamic checks

[Samples](dynamic.pending.json) · [Counters and paired comparisons](dynamic-metrics.json) ·
[Reproduction](../../../../../integrations/ghostty/poc.md#frozen-balanced-m6-checks)

Background diagnostics only. CoreText selected Khmer MN for the live
fixture. Each of three modes received 10 batches of 24 stimuli for each
combination of width (80, 160), text (ASCII, mixed, dense) and operation
(scroll, edit, unchanged). Each window had 40 rows. All 12,960 stimuli
were accounted for. All 72 captures matched their respective initial
pixels, including all 18 matches to the [previous run](../iterator-dynamic.pending.json).

The operation windows recorded 1,659,812 shape cache hits and 28 misses,
zero repeated mapping or placement calls and zero warm row allocations.
The initial enabled Khmer draws exercised mapping and placement. All
ASCII modes had equal initial row allocation counts and 10 allocations
per width in edits, zero scrolling or unchanged. No ASCII or disabled
draw invoked Khmer layout. Counts cover the instrumented Zig allocator
on the render thread, excluding system font and GPU allocations.

Median paired changes in scrolling p95 follow. Each comparison uses
within-round differences. Percentages need not add up.

| Columns | Text | Disabled vs stock | Enabled vs stock | Enabled vs disabled |
| ---: | --- | ---: | ---: | ---: |
| 80 | ASCII | +2.4% | +7.3% | +0.069 ms |
| 160 | ASCII | +3.5% | +12.0% | +0.053 ms |
| 80 | Mixed | +5.3% | +8.9% | +0.053 ms |
| 160 | Mixed | +16.3% | +28.0% | +0.369 ms |
| 80 | Dense | −0.4% | +1.7% | +0.217 ms |
| 160 | Dense | −6.8% | +6.6% | +0.178 ms |

ASCII exceeded the 5% investigation threshold at both widths. The
specialized iteration benchmark and live results agree on the direction
of the enabled difference. They cannot attribute the entire cost to the
iterator. Keep both controls in future comparisons.

## Startup and footprint

[Startup samples](startup.json) cover one warm-up and ten rotating rounds.
Elapsed time runs from spawning the time utility to the end of the first
dirty draw. Peak resident memory comes from macOS `/usr/bin/time -l`.
The app ran a 0.6 s sleep command. Size is for the arm64 executable alone
after `/usr/bin/strip -S -x` on a separate copy.

| Median | Stock | Disabled | Enabled |
| --- | ---: | ---: | ---: |
| First dirty draw, ms | 167.28 | 173.73 | 167.61 |
| Peak RSS, bytes | 113,000,448 | 112,984,064 | 113,541,120 |
| Stripped executable, bytes | 17,197,472 | 17,230,544 | 17,230,544 |

The 33,072-byte increase is below the 2 MiB review threshold. These
background hosts include diagnostic counters and override occlusion.
Repeat on production binaries before drawing distribution conclusions.

## Full redraw diagnostics

[Raw frames](redraw.pending.json) · [Capture digests](redraw-pixels.json)

Ten rounds rotated three fresh processes per round, each drawing 60
frames for each 120 × 40 workload. All 120 captures matched the independent
review set pixel for pixel. Each frame contains elapsed ns, mappings,
placements and natural shape misses. Its corresponding counter entry
contains total allocations, row allocations, shape hits and shape misses.
All 7,200 frames were retained. The first five per workload exercise
cold caches and are excluded from warm timings. Each ASCII trial had
15 row allocations in each mode. Warm draws had no row allocations,
shape misses or repeated Khmer calls.

| Median paired p95 increase | Enabled vs stock | Enabled vs disabled |
| --- | ---: | ---: |
| ASCII | +14.07% | +0.169 ms |
| Mixed | +11.59% | +0.272 ms |
| Dense | +5.39% | +0.086 ms |
| Occupied | +15.39% | +0.432 ms |

For a 120 × 40 ASCII redraw, the median paired p95 increase over stock
was **0.195 ms (195 µs)**, about 2.3% of a 120 Hz frame budget. The
median of the ten percentage changes was **14.07%**. Compute each
statistic separately from the paired rounds. The absolute cost was
small in this background run, but the relative change warrants investigation.

Reproduce the provisional diagnostics from the repository root with this
read-only calculation. It creates no acceptance report.

```sh
PYTHONPATH=integrations/ghostty python3 -B - <<'PY'
import json
from decimal import Decimal
from pathlib import Path
from redraw_budget import summarize

path = Path("benchmarks/results/zig-native/balanced/m6/redraw.pending.json")
summary = summarize(json.loads(path.read_text()))
for case, result in summary["workloads"].items():
    for control in ("stock", "disabled"):
        delta = result["deltas"]["shared_vs_" + control]
        print(case, control, f'{Decimal(delta["paired_ns"])/1000000:+.3f} ms',
              f'{delta["paired_percent"]:+.2f}%')
print(summary["problems"])
PY
```

All four background deltas versus disabled were below 2 ms. ASCII also
exceeded the 5% investigation threshold against disabled (+11.62%).
The clocks cover instrumented render work. They cannot establish
foreground scheduling or actual display latency. No approved performance
report was generated from these samples.

## Cache invalidation

[Raw change and recovery checks](cache.json) use the same frame fields as
the dynamic matrix. All 33 stages across three modes passed. The font
change explicitly selects Khmer Sangam MN because Khmer MN was already
the default fallback. The scale check changes font size from 8 to 11 pt
at constant 2× display scale. The grid check changes cell height from
+20% to +40%. Each change, including text and bold style, caused fresh
shaping and changed pixels. Enabled mode also performed fresh placement.
Each immediate repeat hit the shape cache without row allocation or Khmer
calls. Every reversal restored the baseline pixels. No monitor transition
was tested. Track other display scales in [#20](https://github.com/hu13/khmer-font/issues/20).

## Host decision

**Insufficient evidence for release.** Keep Balanced opt-in and retain
Go as a reference. This candidate changes no production defaults. The
mapping budget gives no reason to port the engine to Rust. The remaining
ASCII difference warrants profiling the host even when layout is disabled.

| Candidate | Decision and outstanding evidence |
| --- | --- |
| Ghostty macOS arm64, native Zig | Insufficient evidence. Background controls and mapping checks ran. Native review of the updated captures and foreground selection and timings are pending. |
| Ghostty macOS arm64, Go | Insufficient evidence. Native caller checks ran. The current live results apply to Zig alone. The [earlier Go host work](../../../m2e.md) does not qualify this revision. |
| Ghostty Linux x86_64 glibc | Insufficient evidence. No matched live OpenGL run here. Follow [#22](https://github.com/hu13/khmer-font/issues/22). |
| Warp | Paused by project direction. No release target or timing claim. |

For the [installation criteria](../../../../../requirement/seamless-integration-architecture.md#consumer-acceptance-tests),
I1, I2, I5 and I6 remain unverified. I3 is partial because the enabled
fixture needs explicit switches. I4 is partial pending visual and
interaction review. I7 has local build, memory, size and startup data.
Maintainer acceptance and packaged binaries are unverified. No proposed
target qualifies for distribution.

Follow [#12](https://github.com/hu13/khmer-font/issues/12) for performance
and integration checks and [#19](https://github.com/hu13/khmer-font/issues/19)
for the current native review. Run the foreground procedure only with
independently reviewed captures. The earlier 8 pt references predate
the mixed, dense and Balanced changes.
