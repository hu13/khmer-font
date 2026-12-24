# Ghostty row dispatch

The [first ten trials](mapping.md) found ASCII overhead even with no engine
calls. The next experiment separates plain rows from Khmer rows before
shaping. Disabled rendering takes the plain branch immediately. Enabled
rendering scans cell codepoints once per row for either Khmer range. The
comptime flag specializes the iterator and painter. This removes per-cell
mapping, placement and ink-batch decisions from the plain path. It does
not restore the stock Metal shader or remove the Go runtime.

## Provisional timing evidence

Same [setup and method](mapping.md#setup), 2026-12-23. Fresh shared checkout
at Ghostty 3b9972e41e7644502d808d324c3ba61697d490cd. The stock control is
the same executable as the first comparison. The disabled and shared
executable is 23,529,392 bytes with probes. No other builds were scheduled
during this comparison. Rows use [the same cleared fixture](../../integrations/ghostty/poc.md#repeated-mapping-and-redraw-budgets).
The [7,200 raw frames](row-dispatch.pending.json) have the same fields as
the earlier run. Read each mode as median / p95 in ms, aggregated over ten
trials. Compare paired trial p95s before taking the median of differences.

| Case | Stock | Disabled | Shared | Shared minus disabled | Shared vs stock |
|---|---:|---:|---:|---:|---:|
| ASCII | 0.709 / 1.400 | 0.808 / 1.499 | 0.835 / 1.509 | −0.020 ms | +5.6% |
| Mixed | 1.632 / 2.889 | 1.630 / 3.044 | 1.718 / 2.904 | −0.077 ms | +0.0% |
| Dense | 2.352 / 3.516 | 2.327 / 3.626 | 2.243 / 3.392 | −0.279 ms | −2.5% |
| Occupied | 2.030 / 3.587 | 2.335 / 3.554 | 2.301 / 3.398 | −0.144 ms | −4.6% |

All four shared workloads were within the proposed 2 ms redraw budget.
The paired ASCII p95 increase against stock exceeded 5% in 6/10 shared
and 7/10 disabled trials. Disabled measured +6.4% against stock. Shared
measured −1.3% against disabled. The previous +14.6% shared result fell
to +5.6% in this run, but these are separate sessions. The improvement
cannot be attributed solely to specialization.

Each repeated Khmer workload made one mapping call per trial and zero after
warm-up. Placement matched natural shape misses, three for mixed and one each
for dense and occupied. Plain rows and the disabled build made no run calls.
All 120 images matched the [previous RGB digests](mapping-checks.json)
and passed structural checks. The harness withheld report.json at collection.
On 2026-12-23 the project owner approved the [redraw references](../../integrations/ghostty/evidence/m6-redraw-macos-2x-8pt-v1/).
All 120 reviewed images matched. Keep both timing data sets provisional
until a fresh foreground run passes the reference checks.

**Decision — optimize and retest.** The ASCII investigation remains open
under [#12](https://github.com/hu13/khmer-font/issues/12). To isolate the
common cost, compare a stock renderer linked with the Go archive alone,
a build with just the modified Metal path and the full disabled build. Time
CPU row preparation separately from Metal submission. Keep all trials and
the original budgets. The counters rule out repeated mapping calls on these
fixtures. They do not measure native allocations or explain the remaining
difference. Retain the opt-in gate and the [remaining M6 checks](mapping.md#correctness-and-remaining-checks).

## Regression checks

The renderer, tests and this report share a commit on top of `dfb8034`.
Reproduce using the [pinned build instructions](../../integrations/ghostty/poc.md#repeated-mapping-and-redraw-budgets)
and the same matrix settings. The standard smoke and full smoke (including
forced failure) passed. At 18 pt, two launches each for edits, rows,
interaction, horizontal styles and neighbouring bars matched the previous
build on all 20 decoded pages. The same raw leading mark exceptions in
[#25](https://github.com/hu13/khmer-font/issues/25) persist. All seven
private-copy probes passed again after specialization, with an identical
final selection image. This does not verify intermediate dragging frames.

`make -j 3 verify`, 20 Python tests, and `make fuzz FUZZTIME=15s` passed.
The Zig regression compares cold and translated cached results against
uncached Go at 3, 255 and 256 scalars, including a rejected 257th append.
It covers the binding. A full live oversized grapheme and following-run
check remains under [#14](https://github.com/hu13/khmer-font/issues/14).
