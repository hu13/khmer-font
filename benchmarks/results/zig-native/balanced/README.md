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

## Repeated mixed scrolling and update profile

On 2026-12-24 we repeated the experiment at `dfee9e7` with the same
macOS host, release binaries, workload, controls and Balanced settings
described above. We then rebuilt both diagnostic binaries with
[five update checkpoints](../../../../integrations/ghostty/poc.md#profiling-scroll-updates).
Treat the rebuilt pair as a separate experiment.

[Repeat samples](repeat.pending.json) · [Repeat report](repeat.txt) ·
[Profile samples](split.pending.json) · [Profile report](split.txt)

| Session | Columns | Stock p95 ms | Disabled p95 ms | Enabled p95 ms | Disabled vs stock | Enabled vs stock | Enabled vs disabled |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | 80 | 2.260 | 2.228 | 2.277 | −1.0% | +5.0% | +0.1% |
| Repeat | 80 | 2.176 | 2.518 | 2.420 | +26.5% | +15.2% | −1.2% |
| Original | 160 | 3.553 | 3.769 | 4.012 | +7.6% | +12.5% | +0.7% |
| Repeat | 160 | 2.795 | 3.854 | 4.446 | +21.0% | +34.9% | +12.4% |
| Profile | 80 | 2.567 | 2.427 | 2.884 | +5.3% | +11.7% | +22.8% |
| Profile | 160 | 3.837 | 3.979 | 4.191 | −2.9% | +6.4% | +5.7% |

As above, timings are medians of burst p95s. Percentage changes use
paired bursts, so their sign can differ from the difference between
the two medians. All 9,216 new writes matched. Both sessions matched
the saved initial and final pixels, hit counts and allocation pattern.
There were zero warm allocations, cache misses or Khmer calls.

The repeat changes our interpretation of the first paired result.
The enabled cost relative to disabled can exceed 5% at 160 columns.
Disabled exceeded stock in both original binary sessions, but the
instrumented rebuild reversed that paired result. Scheduling and code
layout are possible sources of variation. Neither has been established.

Mean elapsed ms on the twelve total p95 frames per mode at 160 columns
follow. These are paired components of selected frames, so they describe
where time went without isolating a causal slowdown.

| Mode | Terminal lock | Terminal update | Row loop | Draw |
| --- | ---: | ---: | ---: | ---: |
| Stock | 0.034 | 0.583 | 3.018 | 0.238 |
| Disabled | 0.021 | 0.321 | 3.263 | 0.223 |
| Enabled | 0.029 | 0.240 | 3.563 | 0.251 |

The three omitted setup and cleanup phases together averaged under
0.010 ms per mode. At 80 columns the row loop averaged 1.943–1.978 ms,
with more variation in terminal updates and draw. At 160 the row loop
dominates. Its independent paired p95 was +9.9% enabled vs stock and
+2.0% enabled vs disabled. It includes both run iteration and glyph
emission even on cache hits. Split those costs in a follow-up diagnostic
and repeat without instrumentation before considering a renderer change.
Keep [M6](https://github.com/hu13/khmer-font/issues/12) open. This background
test does not cover foreground scheduling, GPU execution, edits, unchanged
frames, dense Khmer or ASCII on the current profile.

## Sampled row profile

On 2026-12-24 we added the [row probe](../../../../integrations/ghostty/poc.md#sampling-row-work)
to both update-profile builds at `1a426cf`, keeping the same M4 Pro,
Ghostty pin, release settings, Balanced profile and mixed scroll fixture.
The disposable probes record elapsed wall time on eight of 40 rows.
Clock reads inside the row loop perturb the measured work. This run is
for diagnosis only.

[Raw samples](rows.pending.json) · [Phase report](rows.txt)

For each burst we selected the warm frame at total p95. Each column below
is the median of that component across the twelve selected frames, in µs
for eight rows. Individual medians need not sum to the median total.
The report also gives the means. A 1,360.9 µs lookup interval aggregate
in the third 80-column stock burst raised its mean to 122.32 µs. We kept
the sample. These wall-clock measurements include any scheduling delays.

| Width | Mode | Iterator | Cache lookup | Glyph processing | Other row work |
| ---: | --- | ---: | ---: | ---: | ---: |
| 80 | Stock | 210.77 | 6.17 | 69.26 | 60.48 |
| 80 | Disabled | 205.04 | 5.96 | 78.33 | 59.19 |
| 80 | Enabled | 247.75 | 6.17 | 103.23 | 58.67 |
| 160 | Stock | 406.23 | 12.47 | 173.85 | 124.75 |
| 160 | Disabled | 480.43 | 12.29 | 169.80 | 125.07 |
| 160 | Enabled | 535.31 | 11.48 | 190.75 | 113.64 |

All 4,608 writes matched, with unchanged reference pixels at both endpoints.
Each eight-row sample had 128 or 272 cache lookups and 600 or 1,248
glyph processing sites at 80 or 160 columns respectively. Warm frames
had no allocations, shape-cache misses or Khmer engine calls.

Run iteration took the most time in all modes. A shape-cache hit still
requires constructing the run and its hash. At 160 columns, the median
paired change in the iterator's own burst p95 was +17.8% disabled vs stock
and +7.8% enabled vs disabled. Glyph processing was −2.9% and +30.2%
respectively. The latter exceeded 5% in ten of twelve pairs. These phase
percentages use each phase's own rank, unlike the selected frames above.

For [#12](https://github.com/hu13/khmer-font/issues/12), compare stock and
disabled iterator work on identical runs first. Separately isolate enabled
quad fitting from ordinary glyph emission. Preserve the pixel references
and remeasure any candidate without the row timers before rollout.

## Inline fitting and iterator experiment

On 2026-12-24 we used the same pinned Ghostty, macOS M4 Pro host,
release settings and Balanced workloads at `5beb4f7`.
[Reproduction](../../../../integrations/ghostty/poc.md#fitting-profile-and-iterator-experiment).

The new window captures were tagged Display instead of sRGB. The default
hash check rejected even the unchanged stock background. RGB changed
from (40, 44, 52) to (41, 44, 51). We froze a [reversible palette](mixed-display.json)
before evaluating the iterator. Stock supplied 255 colors and the unchanged
enabled build added 15. Calibration used only the first two 80-column rows.
The 160-column images were held out. Every transformed mixed capture
had to match the original hash. The original references are unchanged.
This establishes equivalent placement under the recorded palette, not
byte-identical raw screenshots.

### Fitting

[Raw samples](fitting.pending.json) · [Report](fitting.txt)

All 4,608 inputs matched. Inline fitting accounted for a median 14.24%
of sampled warm emission time at 80 columns and 14.42% at 160. Across
eight sampled rows the median fitting times were 13.46 and 23.86 µs.
The timer covers natural run batching and inline fitting after glyph
generation, excluding deferred row cleanup. It was zero in disabled
mode. Nested clock reads distort short intervals. These shares do not
estimate the speedup from removing fitting. Preserve the approved spacing.

### Iterator candidate

[Experimental patch](../../../../integrations/ghostty/iterator-experiment.patch) ·
[Scroll samples](iterator.pending.json) · [Scroll report](iterator.txt)

At a font boundary the iterator resolves the next cell before ending the
current run. The candidate carries that index into the next call within
the same row. It ignores replacement characters, discarded invisible
cells and failed runs. No new heap storage is needed. We rebuilt both
dynamic hosts without update, row or fitting timers for this comparison.

| Columns | Stock p95 ms | Disabled p95 ms | Enabled p95 ms | Disabled vs stock | Enabled vs stock | Enabled vs disabled |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 80 | 1.542 | 1.922 | 2.127 | +8.1% | +30.4% | +9.8% |
| 160 | 3.965 | 4.372 | 4.563 | +17.6% | +17.8% | +3.0% |

All 4,608 writes matched. These are median burst p95s and median paired
percentage changes. At 160 columns the earlier disabled vs stock results
were +7.6% and +21.0%. This candidate falls between those sessions.
No direct within-session comparison against the prior patched build
was made. We cannot claim an improvement. Keep the candidate outside
`prepare.sh`. Disabled exceeded stock by more than 5% in eight of twelve
160-column pairs. The result does not justify a production change.

[Dynamic samples](iterator-dynamic.pending.json) · [Metrics](iterator-dynamic.csv) ·
[Additional stock colors](iterator-colors.json)

The single-batch check accounted for all 1,296 stimuli over ASCII, mixed
and dense text, both widths and all three modes. Scroll, edit and unchanged
captures matched their initial image. All 18 initial images matched the
prior references after palette conversion. Stock at 80 columns supplied
five extra ASCII and 17 extra dense colors. Warm row allocations and
mapping, placement and natural-size calls were zero. Foreground interaction,
font changes, selection and full M6 timing remain open under
[#12](https://github.com/hu13/khmer-font/issues/12).
