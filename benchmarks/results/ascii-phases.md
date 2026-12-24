# Ghostty ASCII update and draw

The [row dispatch comparison](row-dispatch.md) found a stock-relative ASCII
p95 increase in both patched modes. This diagnostic separates archive linkage
and Metal changes from the rest of the patch. It also times the two sides
of the renderer update and draw boundary.

## Method

Tested engine and patch at `5d042ed` on 2026-12-23, Ghostty
`3b9972e41e7644502d808d324c3ba61697d490cd`, macOS 27.2.1 arm64, Apple M4 Pro,
Go 1.27.5, Zig 0.17.1 ReleaseFast, Xcode ReleaseLocal, CoreText and Metal,
2× display, 8 pt. [Reproduction](../../integrations/ghostty/poc.md#isolate-ascii-update-and-draw-time).

All four builds have the same diagnostic probes. The stock and Metal-only
executables were each 22,100,752 bytes. The runtime control retained the
Go archive with a startup symbol reference and measured 23,482,736 bytes.
The full build measured 23,530,624 bytes and ran disabled and shared.
Only the latter two executables contained `khmer_layout_v1`. These sizes
include instrumentation and do not measure distribution overhead.

Each window received 60 synchronized ASCII rewrites of 120 × 40 cells
at 20 ms intervals. The five modes rotated through each position twice,
reversing order for trials 6–10. The [raw samples](ascii-phases.pending.json)
record update, draw and total nanoseconds in that order. Draw includes CPU
waits and submission. GPU execution and presentation were unmeasured.
Exclude the first five complete frames per window, compute each trial's
median and nearest-rank p95, then take medians across trials. Compute
percentage changes within each trial before taking their median. Phase
percentiles need not sum to the total percentile.

## Diagnostic results pending visual approval

Times in ms, median / p95. Changes compare paired p95s against stock.

| Mode | Update | Draw | Total | Update change | Draw change | Total change |
|---|---:|---:|---:|---:|---:|---:|
| Stock | 0.468 / 1.117 | 0.161 / 0.248 | 0.628 / 1.365 | — | — | — |
| Runtime | 0.521 / 1.124 | 0.167 / 0.245 | 0.705 / 1.370 | +0.01% | −2.60% | −0.37% |
| Metal | 0.460 / 1.118 | 0.162 / 0.234 | 0.625 / 1.349 | −0.99% | −4.22% | −3.45% |
| Disabled | 0.488 / 1.197 | 0.163 / 0.244 | 0.654 / 1.441 | +3.64% | −1.55% | +2.07% |
| Shared | 0.504 / 1.225 | 0.164 / 0.247 | 0.678 / 1.467 | +6.81% | −1.79% | +4.28% |

Shared vs disabled measured +1.34% update, +0.73% draw and +1.77% total.
All 3,000 complete frames had zero map calls, placement calls and natural
misses. Each shared window initialized its grid once. All 50 final images
matched the corresponding stock or shared [earlier digest](mapping-checks.json).
The initial launch attempt ended before a stock sample. The badge now waits
for AppKit registration. The table uses a fresh ten-trial run.

The paired total increase fell below 5% in aggregate this session, though
5/10 shared trials exceeded it. The shared update exceeded 5% in 7/10.
Neither isolated control reproduced the total p95 increase. These controls
cannot rule out interactions or explain median variability. Profile updateFrame
next, separating row scanning from shaping and cell rebuilding. Retain the
earlier full matrix finding and keep the feature opt-in under
[#12](https://github.com/hu13/khmer-font/issues/12). Reviewed references,
host allocations, unchanged frames, edits, scrolling and additional grid
sizes remain outstanding for M6.
