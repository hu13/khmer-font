# Interleaved Ghostty ASCII scrolling

Tested 2026-12-23 at `70d88fc` on the [dynamic suite host](dynamic.md).
Ghostty `3b9972e41e7644502d808d324c3ba61697d490cd`, Apple M4 Pro,
macOS 27.2.1 arm64, 2×, 8 pt, CoreText and Metal, Go 1.27.5, Zig 0.17.1
ReleaseFast and Xcode ReleaseLocal. [Reproduce the background runs](../../integrations/ghostty/poc.md#interleaved-ascii-scrolling).

## Design

The first dynamic comparison finished every batch in one mode before
starting the next. Here all three test processes remain open behind the
desktop. Within a width, run all six orderings twice, alternating which
process receives input. Each burst appends 64 ASCII rows at 20 ms requested
intervals to a 40-row grid with alternating A/B markers. Process startup
and screen capture happen outside the bursts. Verify non-overlap using
Darwin monotonic raw timestamps, match each write to the expected bottom
marker and require a 40-row rebuild. The initial and final grids must
match the previous dynamic ASCII captures.

The [default run](scroll-paired.pending.json) uses the default 21 px stock
and disabled cell height and 36 px shared cell height. In the
[equal-height run](scroll-height.pending.json), stock and disabled get 15 px
of extra height. Stock centers glyphs differently. Its added blank lines
are verified separately and the original 21 scanlines must still match
exactly in each cell row. Shared uses the same configuration in both runs.
Separate sessions can differ in scheduling and system load.

Raw data keys are width, mode, burst and write index. Each matched row
records update ns, draw ns, global allocator count, row allocator count,
shape cache hits and misses, map calls, placement calls and natural misses.
The counters cover only the instrumented Zig allocator on the render thread.
Draw includes CPU waits and submission. GPU execution and presentation are
unmeasured. Drop the first four updates per burst for timing. Take the
median and nearest-rank p95 within each burst, then medians across bursts.
Compute relative changes on paired p95s first. The ceiling for further
investigation remains 5%. Background runs cannot certify M6.

## Default and equal-height results

All 9,216 scroll writes matched. Every rebuild reported 40 shape cache
hits, zero misses, zero measured allocations and zero Khmer run calls.
The initial and final images matched in all 12 windows.

Times are median / p95 in ms. The last columns compare shared p95 with
stock for each phase. Percentiles of the phases need not sum to the total.

| Grids | Columns | Stock | Disabled | Shared | Update | Draw | Total |
|---|---:|---:|---:|---:|---:|---:|---:|
| Default | 80 | 0.604 / 1.104 | 0.679 / 1.151 | 0.710 / 1.291 | +12.0% | +9.5% | +12.2% |
| Default | 160 | 1.251 / 1.931 | 1.396 / 2.043 | 1.375 / 2.119 | +7.8% | −3.3% | +4.0% |
| Equal height | 80 | 0.545 / 1.053 | 0.593 / 1.145 | 0.585 / 1.169 | +19.8% | +1.1% | +14.0% |
| Equal height | 160 | 1.212 / 2.006 | 1.262 / 2.077 | 1.354 / 2.148 | +12.4% | −3.4% | +12.0% |

Shared vs disabled total p95 rose 13.1% and 3.5% at default heights,
6.9% and 2.9% at equal heights (80 then 160 columns). Disabled vs stock
rose 7.8% at both widths by default and 0.6% and 8.2% at equal heights.
At 80 columns shared exceeded the stock threshold in 9 of 12 pairs in
each run. The 160-column change varied. Equalizing height did not remove
the update increase. Prioritize CPU update investigation. The much larger
differences in the [earlier comparison](dynamic.md) did not repeat at
that magnitude with interleaving.

## Compiler experiment

With `nm -n` on the macOS arm64 GhosttyKit static archives, stock had a
separate rebuildRow symbol. The shared build had no separate rebuildRowImpl
symbols. The span between the rebuildCells text symbol and the following
text symbol grew from 15,636 to 31,980 bytes. This suggested a code layout
experiment. Symbol spacing alone cannot establish a performance cause.

In a fresh disposable full tree prepared by dynamic_probe.py, change
`fn rebuildRowImpl(` to `noinline fn rebuildRowImpl(` in
`src/renderer/generic.zig` before building. Keep the same stock executable
and repeat the default-height test. The resulting archive had two distinct
row implementations and the rebuildCells span fell to 15,912 bytes. The
[experimental samples](scroll-noinline.pending.json) use the same format.

| Columns | Stock | Disabled | Shared | Shared vs stock | Shared vs disabled |
|---:|---:|---:|---:|---:|---:|
| 80 | 0.499 / 0.967 | 0.549 / 1.049 | 0.534 / 1.073 | +6.4% | −1.0% |
| 160 | 1.077 / 1.902 | 1.165 / 2.062 | 1.083 / 2.015 | +5.6% | −5.9% |

All 4,608 updates matched with the same hit and allocation counts as the
first two runs. Disabled vs stock rose 16.4% and 5.7%. Both shared p95
comparisons against stock remained above 5%. Absolute times also moved
in the unchanged stock control across sessions. Keep the compiler override
out of the patch. It did not provide a consistent solution.

**Decision.** Keep the existing renderer opt-in. Under
[#12](https://github.com/hu13/khmer-font/issues/12), split update time
between terminal state synchronization, shaping and cell generation on
the same matched frames. Verify the result in a foreground session before
making a release decision. The current data do not isolate a Go runtime,
row scan or shader cause.
