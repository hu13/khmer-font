# Balanced Ghostty playground

The owner found the 12 px letter height in Uniform unreadable. On 2026-12-24 we tested [Balanced](../../../../integrations/ghostty/poc.md#balanced-playground) at 999267d, using the same native Zig renderer as 43309d7 and Ghostty 3b9972e41e76. Test environment and compiler settings match [Uniform](../uniform/README.md) on macOS 27.2.1, Apple M4 Pro, 2× CoreText and Metal.

[Side-by-side comparison](comparison.html) · [Seven review lines and eight base cells](shared-review.png) · [Pixel hashes](grid.json)

| 15 pt setting | Uniform | Balanced |
| --- | ---: | ---: |
| Cell width | 18 px | 18 px |
| Row height | 40 px | 48 px |
| Visible height of ក in fixture | 12 px | 15 px |

Balanced requests 20% extra row height in the app configuration, including English rows. The eight base cells were pixel-identical at y = 10–24 inclusive. The seven review lines passed edge clearance, along with the separator and digit checks. ASCII matched stock with the same adjustment before and after Khmer. Unadjusted stock has shorter rows. All seven [selection and private copy checks](selection.json) passed across resize at 18 pt.

All 42 Python harness tests passed. There were no changes to the renderer. Archive Utility and ditto extraction, strict signing checks, configuration validation and paging the 239-line corpus passed. The locally signed ZIP has SHA-256 `dd5cd8aa2f28de3712a2783e0988bd06e0d2c8dc6d75adb92a2d201b8b2250a2`. Native review is pending on [#20](https://github.com/hu13/khmer-font/issues/20).

## Background diagnostics

Run dynamic.py with one batch and `--balanced` on the same stock and native background hosts. [Raw frames](dynamic.pending.json) and [reduced metrics](dynamic.csv) use the same reduction as Uniform. Enabled Zig appears as shared. All modes used the same height adjustment. Package checks overlapped the run. This single batch does not qualify the profile under [M6](https://github.com/hu13/khmer-font/issues/12).

The first timing command omitted the profile flag and recorded 840 px frames. We excluded that run. The corrected command was `python3 -B integrations/ghostty/dynamic.py "$ROOT" "$OUT" 1 --balanced`. At 8 pt on this 2× host, 40 rows must occupy 1,000 px. A regression check now rejects unadjusted 840 px frames. The interactive app was launched during this diagnostic run.

All 1,296 stimuli were accounted for. Warm rows had zero observed allocations and no map or placement calls. Cold mixed and dense text used one map each per width, with two and one placements respectively. ASCII used no Khmer calls.

| Scroll p95 in ms | Stock | Disabled | Balanced |
| --- | ---: | ---: | ---: |
| ascii 80 | 0.743 | 1.219 | 1.231 |
| mixed 80 | 0.928 | 1.994 | 2.230 |
| dense 80 | 1.048 | 1.229 | 2.429 |
| ascii 160 | 1.784 | 1.464 | 0.912 |
| mixed 160 | 3.671 | 3.929 | 4.673 |
| dense 160 | 4.351 | 2.064 | 2.246 |

## Interleaved mixed scrolling

On 2026-12-24 we repeated the mixed scroll test on the same host with the
renderer at `9e2aa94` (merged as `e08825b`) and pinned Ghostty
`3b9972e41e76`. Both background builds used ReleaseFast and Xcode ReleaseLocal.
All three modes used Balanced at 8 pt, 2× and 40 rows of 25 pixels.
[Run the benchmark](../../../../integrations/ghostty/poc.md#interleaved-ascii-scrolling)
with `--balanced-mixed`. The disabled and enabled runs share the same Zig
executable. The report calls the enabled mode `shared`.

Each width used all six mode orders twice. Each burst scrolled 64 lines
20 ms apart. Discard the first four updates per burst for timings.
The table shows the median across bursts of each burst’s median and p95
CPU time in ms (update plus draw, excluding GPU execution). Compare
paired p95s within each round before taking their median percentage change.

[Raw samples](scroll.pending.json) · [Phase breakdown and counts](scroll.txt)

| Columns | Stock | Disabled | Balanced | Paired vs stock | Paired vs disabled |
| --- | --- | --- | --- | --- | --- |
| 80 | 1.207 / 2.260 | 1.095 / 2.228 | 1.161 / 2.277 | +5.0% | +0.1% |
| 160 | 1.703 / 3.553 | 1.796 / 3.769 | 1.867 / 4.012 | +12.5% | +0.7% |

All 4,608 writes matched. Initial and final pixels matched each mode’s
earlier mixed captures. Each first scroll allocated 40 times outside the
row path. Subsequent scrolls allocated zero times. Every measured scroll
had 640 or 1,360 hits respectively, zero misses and zero map, placement
or natural-size calls. These samples begin after initial shaping.

The large enabled-versus-disabled gap from the single batch did not
repeat in the paired medians. At 160 columns even disabled exceeded
stock by 7.6%, with eight of twelve bursts above 5%. Update time dominates.
Repeat independently and profile the disabled update path before attributing
the difference to Khmer shaping. Background scheduling, one session and
pending 8 pt visual review limit this evidence. Foreground runs and the
remaining M6 workloads are still open in [#12](https://github.com/hu13/khmer-font/issues/12).
