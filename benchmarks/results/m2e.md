# Shared placement candidate

At `80dc6d7` the native checks passed and the candidate remains opt-in. The live comparison used the placement and row code in that revision against the Zig reference at `166392b`. The optional source and padding exports were added during the run and checked separately with the final native suite. They are outside the Ghostty render path. The reference and shared builds both fail the occupied bar check below. Keep M2d and M2e open.

Tested on macOS 27.2.1 arm64, Apple M4 Pro, Ghostty `3b9972e41e7644502d808d324c3ba61697d490cd`, CoreText, Metal, Khmer MN fallback, Zig 0.17.1 ReleaseFast and Xcode ReleaseLocal. Standalone tests used Go 1.27.5 and Zig 0.16.0. [Build and probe commands](../../integrations/ghostty/poc.md#reproduce-shared-placement).

## Native calls and geometry

`make verify` passed including Go vet, race and CGO-disabled tests, C header and sentinel checks, and 14 Zig tests. Shared fixtures flow through the compiled C ABI from Zig. The shape cache keeps original host keys and source columns. The optional source table and reverse queries passed mixed UTF-8, repeated indices, reordered marks, disjoint matches, wide cells and exclusive ends. Geometry measured 110.0, 106.0 and 107.8 ns/op with zero allocations in three 200 ms samples of `go test ./internal/placement -bench Geometry -count=3 -benchmem -benchtime=200ms`.

[Raw native timings](m2e-native.txt) use 100,000 synthetic 62-glyph runs per sample. Each path produces origins when placement succeeds. Native timings include converting host arrays and crossing into Go. The table gives median and nearest-rank p95 of five sample averages, in ns per run. The latter is the largest sample average.

| Case | Zig median / p95 | Shared median / p95 |
| --- | ---: | ---: |
| In bounds | 147 / 150 | 155 / 155 |
| Single word | 155 / 156 | 160 / 164 |
| Two words | 158 / 160 | 156 / 159 |
| Trailing blank | 141 / 142 | 159 / 164 |
| No room | 86 / 86 | 137 / 152 |
| Too wide | 85 / 86 | 139 / 147 |

Fallback costs more through the bridge. The benchmark excludes shaping, GPU drawing and cache lookup. The [Go measurements](placement-go.md) and geometry tests measure Go allocations. Native host allocation counts remain unmeasured.

## Live evidence

- The four smoke modes agreed on cursor reports. The forced mapping failure returned to the host. [Four automatic pages](m2e-pages.json) matched the reference byte-for-byte after RGBA decoding at 18 pt, twice per build. [Disabled versus stock](m2e-disabled.json) also matched on all four pages with the natural control settings.
- The 18 pt grid measured 22 × 76 px with a 36 px baseline. Minimum vertical gaps by page were 11, 10, 32 and 27 px. Sample 6 had gaps of 3, 6, 5 and 6 px. Distant cursor moves preserved pixels. Requested regular, bold, italic and bold italic passed horizontal checks at 18, 24 and 32 pt. This does not establish which face CoreText selected ([#24](https://github.com/hu13/khmer-font/issues/24)).
- The second diagnostic run exercised actual Ghostty surface mouse press, drag and release calls, then read the selected bytes and checked copy-on-select through a separate unique pasteboard per process. Stock, disabled and shared all returned `Aក្រB`, `សក្តានុពល`, then `Aក្រB` again after resizing from 40 to 47 columns. No OS mouse injection or system clipboard access. Intersecting marks, partial drags and edge hits are still open under [#19](https://github.com/hu13/khmer-font/issues/19).
- **Occupied neighbour failure.** At 18 pt the word control followed by two spaces and a sentinel had ink through x=138. The regular bar control began at x=137. Their separately measured luminance masks above 100 shared five pixels. The combined frame changed pixels within the bar mask. [Measurements](m2e-ink.json) and [four matching decoded images by hash](m2e-ink-parity.json) reproduce this on both implementations. Different following text can affect shaping, so the controls do not identify which glyph caused each changed pixel. The earlier absence of a blank column alone was inconclusive. Preserve the bar and verify hit targets before switching ([#25](https://github.com/hu13/khmer-font/issues/25)). The diagnostic reports observations even on failure. Nine Python tests passed, including a deliberate overhang.

## Render callbacks

[First run](m2e-frames1.json) and [second run](m2e-frames2.json) contain raw rows of elapsed nanoseconds, mapping calls, placement calls and eligible CoreText misses. The first selection run checked selected bytes only. The second also checked private copy. Each workload alternated an ASCII row marker for 100 synchronized updates of 120 × 40 cells at 8 pt with vsync disabled. Timings span update through draw submission on the visible renderer thread. They include idle and startup callbacks, exclude the diagnostic print after each callback, and do not measure GPU completion. Sample counts differ. These are preliminary callback distributions, insufficient for M6 sign-off.

| Workload | Stock p95 ms, runs 1 / 2 | Disabled p95 ms | Shared p95 ms |
| --- | ---: | ---: | ---: |
| ASCII | 0.735 / 1.366 | 1.225 / 1.434 | 0.732 / 1.432 |
| Mixed | 2.285 / 1.926 | 1.451 / 2.573 | 2.042 / 2.570 |
| Dense | 3.291 / 2.418 | 2.476 / 2.525 | 2.573 / 3.516 |

Both runs recorded zero mapping and placement calls in disabled or ASCII frames. Shared mode performed one row-metrics call at grid setup, including the ASCII workload. The first active mixed frame made two placement calls for two eligible misses. Dense made one for one. The remaining 99 active frames of each made zero placement calls. Existing pre-cache mapping still cost 440 calls per mixed update and 40 per dense update. Profile that work before adding any more pre-cache calls. Retain the Zig cursor guard for now. Repeat isolated redraw, scale and cache invalidation measurements under [#12](https://github.com/hu13/khmer-font/issues/12).
