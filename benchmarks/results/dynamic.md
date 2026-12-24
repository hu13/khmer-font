# Ghostty dynamic workloads

Background diagnostic on 2026-12-23. Engine at `2aa98be` with the
[hidden cursor fix](../../requirement/ghostty-glyph-placement.md#hidden-cursor-regression)
and counters in the same commit as these samples.
Ghostty `3b9972e41e7644502d808d324c3ba61697d490cd`, macOS 27.2.1 arm64,
Apple M4 Pro, CoreText, Khmer MN fallback, Metal, 2× display, 8 pt.
Go 1.27.5, Zig 0.17.1 ReleaseFast, Xcode ReleaseLocal.
[Build and replay](../../integrations/ghostty/poc.md#background-allocation-and-cache-diagnostics).

## Decision

Keep the feature opt-in. All 12,960 write intervals had a matching callback.
All 54 post-operation captures matched their respective initial grids.
The original shared build at `2aa98be` had changed Khmer pixels on ASCII
edits at 80 columns. That run stopped at the first failing window.
These results use a complete new run after the cursor fix.

- The three modes had identical ASCII allocation counts at both widths.
  Initial grids used 12 and 14 allocations for 40 rows. The first two edits
  used seven and three respectively. Later edits, scrolls and unchanged
  callbacks used zero. There were zero ASCII Go layout calls.
- Shared Khmer workloads called Go during initial shaping only. Each
  unchanged interval had zero row rebuilds. Each mixed scroll sequence
  used 40 allocations outside row rebuilding, equally in all three modes.
- ASCII scroll p95 in the shared build exceeded stock by 0.50 ms at 80
  columns and 0.82 ms at 160. Disabled p95 was close to stock at 80 and
  close to shared at 160. The magnitude depends on the control. This
  exceeds the 5% investigation threshold. A single background session
  cannot establish the cause or a repeatable foreground regression.
  Repeat with interleaved matched runs under [#12](https://github.com/hu13/khmer-font/issues/12).

## Scope

A disposable wrapper forwards the global Zig C allocator's requests and
counts successful allocations and moving remaps on the rendering thread.
The row counter measures the subset within rebuildRow, including the
enabled range scan. Resizes in place, direct system calls, other threads,
CoreText, Metal and the Go heap are outside these counters. The
[Go allocation tests](mapping.md) cover a separate layer.

The stock build has the same probes and background window policy as the
candidate. Disabled and shared use one executable. At 80 columns the order
was stock, disabled, shared. At 160 it was reversed. Each window held 40
rows. Each text fixture began with a full grid of alternating A and B
prefixes, two spaces and repeated ASCII, mixed or dense content. The first
grid in each window was ASCII. The later grids reused the same process.

Each operation used ten consecutive batches of 24 synchronized writes
20 ms apart. Scrolling appends one alternating row with CRLF. Edits
overwrite only the bottom row's first ASCII cell. Unchanged writes reset
an already default style. A hidden cursor avoids blink changes. Compare
the final pixels after each operation with that fixture's initial grid.
These comparisons test stability. They do not extend the
[120-column visual approval](../../integrations/ghostty/evidence/m6-redraw-macos-2x-8pt-v1/)
to other widths or verify intermediate frames.

## Reading the samples

The [raw data](dynamic.pending.json) nests width, mode and text. Each
initial array contains callbacks starting in the first 150 ms. The pixels
field records the common dimensions and RGB SHA-256 digest for the four
captures. Each operation holds batches of write intervals with **all**
callbacks starting in each interval, using Darwin CLOCK_MONOTONIC_RAW in
the PTY and the renderer. Each callback stores the following fields in order.

1. CPU update and draw time in ns, including waits and submission
2. Rebuilt row count and bottom row's first scalar (zero if untouched)
3. Total allocator count and its row subset
4. Shape cache hits and misses
5. Go map calls, Go placement calls and natural shaping misses

For timing, require a single callback with the expected alternating bottom
marker and 40 rebuilt rows for scroll or one for edit. An unchanged write
uses the first callback in the interval and requires zero rebuilt rows
throughout. An incidental wake can fall in that interval. Count every
callback for allocations and cache activity. A missing or ambiguous sample
is excluded from timing and counted in the summary. More than two in a
batch blocks reduction. The reported median and nearest-rank p95 are the
medians of ten batch statistics. Include first edits. The warm allocation
check excludes just the first two writes of each operation to populate both
alternating cache entries.

Background scheduling, the visibility override and diagnostic counters
limit interpretation. These batches share process and cache state. A
matched foreground run is required for the M6 performance decision.

## Timing diagnostics

Each timing is median / p95 in ms. The last column counts unmatched write intervals across modes.

| Columns | Text | Operation | Stock | Disabled | Shared | Unmatched |
|---:|---|---|---:|---:|---:|---:|
| 80 | ascii | scroll | 0.837 / 1.058 | 0.513 / 1.066 | 0.975 / 1.559 | 0 |
| 80 | ascii | edit | 0.257 / 0.419 | 0.259 / 0.370 | 0.242 / 0.319 | 0 |
| 80 | ascii | unchanged | 0.211 / 0.331 | 0.202 / 0.275 | 0.202 / 0.287 | 0 |
| 80 | mixed | scroll | 1.248 / 2.202 | 0.916 / 1.561 | 0.957 / 1.896 | 0 |
| 80 | mixed | edit | 0.236 / 0.366 | 0.208 / 0.295 | 0.221 / 0.336 | 0 |
| 80 | mixed | unchanged | 0.213 / 0.347 | 0.179 / 0.260 | 0.221 / 0.325 | 0 |
| 80 | dense | scroll | 1.340 / 2.546 | 1.116 / 2.575 | 1.267 / 2.465 | 0 |
| 80 | dense | edit | 0.236 / 0.400 | 0.225 / 0.311 | 0.233 / 0.370 | 0 |
| 80 | dense | unchanged | 0.221 / 0.309 | 0.198 / 0.296 | 0.232 / 0.302 | 0 |
| 160 | ascii | scroll | 0.782 / 1.010 | 0.819 / 1.795 | 0.824 / 1.832 | 0 |
| 160 | ascii | edit | 0.204 / 0.298 | 0.203 / 0.296 | 0.213 / 0.319 | 0 |
| 160 | ascii | unchanged | 0.186 / 0.265 | 0.180 / 0.262 | 0.187 / 0.277 | 0 |
| 160 | mixed | scroll | 2.030 / 3.821 | 1.725 / 3.827 | 1.923 / 4.413 | 0 |
| 160 | mixed | edit | 0.246 / 0.372 | 0.245 / 0.386 | 0.244 / 0.376 | 0 |
| 160 | mixed | unchanged | 0.222 / 0.315 | 0.235 / 0.293 | 0.189 / 0.279 | 0 |
| 160 | dense | scroll | 3.654 / 4.774 | 3.130 / 4.458 | 2.833 / 4.630 | 0 |
| 160 | dense | edit | 0.263 / 0.413 | 0.357 / 0.465 | 0.358 / 0.459 | 0 |
| 160 | dense | unchanged | 0.232 / 0.311 | 0.203 / 0.329 | 0.202 / 0.278 | 0 |

## Counters

Each triplet follows stock / disabled / shared order. Allocations include all callbacks during the operation. Row allocations are a subset of the total. Hits and misses refer to the host shape cache. Go columns count shared calls.

| Width | Text | Phase | Total allocations | Row allocations | Hits | Misses | Map | Place |
|---:|---|---|---:|---:|---:|---:|---:|---:|
| 80 | ascii | initial | 12 / 12 / 12 | 12 / 12 / 12 | 38 / 38 / 38 | 2 / 2 / 2 | 0 | 0 |
| 80 | ascii | scroll | 0 / 0 / 0 | 0 / 0 / 0 | 9600 / 9600 / 9600 | 0 / 0 / 0 | 0 | 0 |
| 80 | ascii | edit | 10 / 10 / 10 | 10 / 10 / 10 | 716 / 716 / 716 | 4 / 4 / 4 | 0 | 0 |
| 80 | ascii | unchanged | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 | 0 |
| 80 | mixed | initial | 102 / 102 / 102 | 21 / 21 / 21 | 636 / 636 / 635 | 4 / 4 / 5 | 1 | 2 |
| 80 | mixed | scroll | 40 / 40 / 40 | 0 / 0 / 0 | 153600 / 153600 / 153600 | 0 / 0 / 0 | 0 | 0 |
| 80 | mixed | edit | 3 / 3 / 0 | 3 / 3 / 0 | 4319 / 4319 / 3840 | 1 / 1 / 0 | 0 | 0 |
| 80 | mixed | unchanged | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 | 0 |
| 80 | dense | initial | 10 / 10 / 10 | 10 / 10 / 10 | 77 / 77 / 77 | 3 / 3 / 3 | 1 | 1 |
| 80 | dense | scroll | 0 / 0 / 0 | 0 / 0 / 0 | 19200 / 19200 / 19200 | 0 / 0 / 0 | 0 | 0 |
| 80 | dense | edit | 0 / 0 / 0 | 0 / 0 / 0 | 960 / 960 / 480 | 0 / 0 / 0 | 0 | 0 |
| 80 | dense | unchanged | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 | 0 |
| 160 | ascii | initial | 14 / 14 / 14 | 14 / 14 / 14 | 38 / 38 / 38 | 2 / 2 / 2 | 0 | 0 |
| 160 | ascii | scroll | 0 / 0 / 0 | 0 / 0 / 0 | 9600 / 9600 / 9600 | 0 / 0 / 0 | 0 | 0 |
| 160 | ascii | edit | 10 / 10 / 10 | 10 / 10 / 10 | 716 / 716 / 716 | 4 / 4 / 4 | 0 | 0 |
| 160 | ascii | unchanged | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 | 0 |
| 160 | mixed | initial | 142 / 142 / 142 | 21 / 21 / 21 | 1356 / 1356 / 1355 | 4 / 4 / 5 | 1 | 2 |
| 160 | mixed | scroll | 40 / 40 / 40 | 0 / 0 / 0 | 326400 / 326400 / 326400 | 0 / 0 / 0 | 0 | 0 |
| 160 | mixed | edit | 3 / 3 / 0 | 3 / 3 / 0 | 8639 / 8639 / 8160 | 1 / 1 / 0 | 0 | 0 |
| 160 | mixed | unchanged | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 | 0 |
| 160 | dense | initial | 10 / 10 / 10 | 10 / 10 / 10 | 77 / 77 / 77 | 3 / 3 / 3 | 1 | 1 |
| 160 | dense | scroll | 0 / 0 / 0 | 0 / 0 / 0 | 19200 / 19200 / 19200 | 0 / 0 / 0 | 0 | 0 |
| 160 | dense | edit | 0 / 0 / 0 | 0 / 0 / 0 | 960 / 960 / 480 | 0 / 0 / 0 | 0 | 0 |
| 160 | dense | unchanged | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 | 0 |
