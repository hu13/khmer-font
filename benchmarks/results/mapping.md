# Ghostty mapping reuse

Tested `cbe0595` on 2026-12-23. The [earlier measurements](guard.md) found
440, 40 and 681 native mapping calls per warm frame on repeated mixed, dense
and occupied rows. They predate the cleared-workload correction. Use the old
call counts to motivate the change, without comparing old timings as a controlled
before-and-after experiment.

The shared CoreText shaper now holds one exact entry with up to 256 scalars.
Only the shape-independent mapping from Go is reused. Changing a scalar,
relative source column or end column invalidates the entry. Moving a string
horizontally translates each mapped origin. Font, scale and style still pass
through Ghostty's own shaping and rendering caches. No persistent key contains
a borrowed pointer. The previous entry survives invalid input. A changing run
can miss every time. These repeated fixtures are favorable for this cache.

## Setup

- macOS 27.2.1 arm64, Apple M4 Pro, Go 1.27.5, Zig 0.16.0 for native tests,
  Ghostty 3b9972e41e7644502d808d324c3ba61697d490cd with Zig 0.17.1 ReleaseFast
  and Xcode ReleaseLocal, CoreText, Khmer MN fallback, Metal, 2×.
- Clean host checkouts with the same frame and selection instrumentation.
  Stock is unlinked. Disabled and shared use the same executable. The
  instrumented app executables were 22,099,520 and 23,513,584 bytes.
  This is not the stripped distribution size.
- [Commands and workload](../../integrations/ghostty/poc.md#repeated-mapping-and-redraw-budgets).
  `make verify` passed, including CLI, race, C, Zig binding and ink tests.
  Python harness tests passed with `python3 -B -m unittest discover -s integrations/ghostty`.
- [Ten Go samples](mapping-go.txt) per case with `make bench COUNT=10 BENCHTIME=100ms`
  reported zero allocations across the engine and placement benchmarks.
  These numbers exclude native allocations.

## Dense mapping

[Raw native samples](mapping-native.txt) from `KHMER_RAW_SAMPLES=1 make bench-native`.
Each mode has 1,000 timings in nanoseconds. The empty call goes through
the real layout ABI with zero input bytes. The dense fixture uses 60 groups
of three scalars across 120 columns, matching the Go dense map. Cold alternates
the first base to force a miss. Warm repeats the last valid input. Counts
include packing and mapped output. Shaping and GPU work are measured separately.

| Mode | Median ns | p95 ns |
|---|---:|---:|
| Empty ABI | 125 | 167 |
| Direct uncached | 1,667 | 1,875 |
| Cache miss | 1,792 | 1,833 |
| Cache hit | 334 | 375 |

The cold mapping p95 meets the 50 µs target. The first empty call cost 1.082 ms,
including first-use initialization. Keep that outlier in the raw data.

## Live diagnostics pending human visual review

[All 7,200 frames](mapping-redraw.pending.json) use the field order
`[elapsed_ns, mapping_calls, placement_calls, natural_shape_misses]`.
Ten rotating trials of stock, disabled and shared at 8 pt, 120 × 40 cells,
60 synchronized redraws per workload, vsync off. The interval covers frame
update through draw submission, excluding presentation. Discard the first five
frames per workload for timing. Columns show the median of trial medians and
the median of nearest-rank trial p95 values in ms. The final column takes
the median of the ten paired p95 differences.

| Workload | Stock | Disabled | Shared | Shared minus disabled p95 |
|---|---:|---:|---:|---:|
| ASCII | 0.776 / 1.391 | 0.862 / 1.484 | 0.751 / 1.461 | +0.041 |
| Mixed | 1.409 / 2.792 | 1.928 / 3.133 | 1.547 / 2.911 | −0.055 |
| Dense | 2.134 / 3.511 | 2.369 / 3.475 | 2.092 / 3.542 | +0.031 |
| Occupied | 2.303 / 3.338 | 2.275 / 3.480 | 2.078 / 3.562 | +0.111 |

Each trial made exactly one cold mapping call per Khmer workload. Mixed made
three placement calls, dense and occupied one each. No warm mapping or placement
calls occurred. ASCII and disabled frames made zero run calls throughout.
All 120 captures matched the corrected uncached local redraw captures from
`be8def3` for the same mode and workload, using stock as the disabled control.
They passed structural checks. Independent reference approval is outstanding.

All paired median redraw increases are below 2 ms versus disabled. Against
stock the median paired ASCII p95 changes were +7.3% disabled and +14.6%
shared, triggering the 5% investigation threshold. Trial p95s vary widely,
including a 0.292 ms stock trial. No trials were removed. The shared versus
disabled change was +2.8%. These results cannot attribute the difference to Go.

## Correctness and remaining checks

Two launches at 18 pt produced identical pixels across all four corpus pages
and matched the local pre-cache guard run. Automatic rows measured 76 px
with baseline 36 px. The minimum gaps on the four pages were 11, 10, 32
and 27 px. The cursor, horizontal matrix and split-write, overwrite and scroll
checks passed. Both neighbours matched for 32 original samples and two
base-plus-mark cases. Raw leading marks in 24 and 25 still changed adjacent
cells under [#25](https://github.com/hu13/khmer-font/issues/25). Requested
italic styling still needs actual face verification under
[#24](https://github.com/hu13/khmer-font/issues/24).

Keep the feature opt-in. [#12](https://github.com/hu13/khmer-font/issues/12)
still requires independent visual approval, host allocation and cache profiling,
80/160-column live workloads, timed scrolling, edits and unchanged frames,
font/style/scale invalidation, sustained runs and runtime qualification.
Pixel convergence after an edit cannot establish edit latency. Native benchmarks
alone cannot qualify M6.

[Window checks](mapping-checks.json) record the fixture coordinates, decoded
hashes and private selection results. All seven selection and copy probes
passed in each mode, including reverse dragging and resizing from 40 to 47
columns. The standard suite also withheld publication for 15 missing reviewed
images. Some background compilation overlapped these diagnostics. Keep them
as investigation data and repeat on an otherwise idle machine before sign-off.
