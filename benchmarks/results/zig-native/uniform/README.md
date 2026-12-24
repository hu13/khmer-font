# Uniform Khmer size in the stock Ghostty grid

On 2026-12-24, khmer-font 43309d7 with Ghostty 3b9972e41e76 on an Apple M4 Pro, macOS 27.2.1 arm64, CoreText and Metal at 2×. Same toolchain as the [native measurements](../README.md). Both the Uniform playground and background diagnostics built with ReleaseFast and Xcode ReleaseLocal.

## Review

[Visual comparison](comparison.html) · [Compact](compact.png) · [Uniform](uniform.png) · [Dimensions and pixel hashes](grid.json)

Use the [stock grid instructions](../../../../integrations/ghostty/poc.md#stock-grid-playground). Run the background stock_grid_check.py fixture at 15 pt. It prints corpus lines 26–32 followed by ក with eight different neighboring stacks. On the previous b949e44 Compact rendering path the base ink spanned 13–19 px, starting 1–12 px from the top of its row. The first proportional trial stabilized the base at 13 px but a mark on line 32 touched the top scanline. Two pixels of clearance per edge plus one for rounding resolved this in the tested fixture.

- The eight Uniform base cells have identical RGB data and ink at y = 9–20 inclusive. This is smaller than the original short letters. Readability still needs native review.
- The 80 × 40 screen measured 1440 × 1600 px with 18 × 40 cells. ASCII frames before and after Khmer matched stock exactly. All seven rows and the digit and stack fixture passed the scanline check. All [seven private copy checks](selection.json) passed across a 40 to 47 column resize at 18 pt.
- The headless suite passed with the pinned 34-input corpus, race checks, C smoke test, 23 Zig placement tests, 11 ink and sizing tests and 40 Python tests. Fresh patch application reproduced the background build source.
- The local ad-hoc signed ZIP passed integrity checks, ditto and Archive Utility extraction, strict signature verification, configuration validation and the 239-line pager test. SHA-256 was `b86aa93d5f397d8abf563b74b78f2b7732490d4349066fc3a08222addb1d5dd1`.

## Diagnostic measurements

[Raw microbenchmarks](ink.txt) cover fixed table lookups and grid arithmetic. The arithmetic timings exclude CoreText measurement, face construction and cache warming. Run `zig run -O ReleaseFast -lc bindings/zig/ink_bench.zig`. For [raw dynamic samples](dynamic.pending.json) and the [summary](dynamic.csv), use dynamic.py with one batch and the same reduction as the [Compact run](../stock-grid/README.md). The shared label means enabled Zig. No foreign engine calls are used.

At 8 pt both widths retained 21 px rows. No stimuli were missing from 1,296 scroll, edit and unchanged updates. Warm rows made zero allocations, maps or placements. Initial ASCII had no Khmer calls. Initial mixed required one map and two placements per width and dense one of each.

| Scroll p95 in ms | Stock | Disabled | Uniform |
| --- | ---: | ---: | ---: |
| ASCII 80 | 0.561 | 2.313 | 1.154 |
| Dense 80 | 3.230 | 2.354 | 2.668 |
| ASCII 160 | 1.755 | 0.640 | 0.392 |
| Dense 160 | 4.603 | 2.815 | 3.127 |

Dense scroll p95 exceeded disabled at both widths. Controls varied and packaging overlapped the run. A single background batch cannot establish M6. Keep Uniform opt-in pending isolated repetitions and cache invalidation tests under [#12](https://github.com/hu13/khmer-font/issues/12), and fallback, style, size and native review under [#20](https://github.com/hu13/khmer-font/issues/20).
