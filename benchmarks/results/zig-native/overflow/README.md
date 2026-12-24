# Controlled overflow and six-mode review

Measured 2026-12-24 on macOS 27.2.1, Apple M4 Pro arm64, CoreText and Metal at 2×, Ghostty 3b9972e41e76 and khmer-font 9e71f49. Same release toolchain as [Uniform](../uniform/README.md). Use the [build and capture instructions](../../../../integrations/ghostty/poc.md#controlled-overflow-playground). Generate the offline page with `python3 -B integrations/ghostty/compare_modes.py bin/Ghostty-Khmer-Comparison.html`.

The page uses matching 80-column captures of playground lines 26–32 and the eight repeated base probes at 15 pt. The original tall-row reference is the Go-backed background host with a 16-row viewport. All other captures use 40 rows. Only the common text region is displayed. The adaptive grid idea has no measured build.

| Mode | Row step in pixels | Visible ក height in pixels |
| --- | ---: | ---: |
| [Stock](stock.png) | 40 | 23 |
| [Original](original.png) | 65 | 19 |
| [Compact](../uniform/compact.png) | 40 | 13–19 |
| [Uniform](../uniform/uniform.png) | 40 | 12 |
| [Balanced](../balanced/shared-review.png) | 48 | 15 |
| [Overflow](overflow.png) | 40 | 15 |

The eight Overflow base cells were RGB-identical. ASCII matched stock before and after the fixture. [Measured bounds](grid.json) show that the test text occupied y = 158–200 for [clear neighbors](clear.png), borrowing two pixels above and one below the 160–199 row. After [painting adjacent rows](blocked.png), it occupied 161–198. [Clearing those rows](released.png) restored the entire original capture. The first prototype treated a hidden cursor as an obstacle. The final code uses visible cursor cells and guards the adjacent cell for wide cursors. Seven [selection and private copy checks](selection.json) passed across a 40 to 47 column resize at 18 pt.

This is a conservative column-level decision. A blocked bitmap can still look compressed and neighboring glyphs may respond differently. Review stacked marks, decorated text, real cursor movement, other fonts and scales under [#20](https://github.com/hu13/khmer-font/issues/20) and [#19](https://github.com/hu13/khmer-font/issues/19). The current method does not inspect separate image overlays. Keep it opt-in.

The prototype passed the pinned headless suite. After the cursor correction both release builds, the two collision tests, 42 Python tests, background fixtures and [microbenchmark](bench.txt) were rerun. The Apple silicon ZIP passed ditto and Archive Utility extraction, strict ad-hoc signature verification, configuration and pager checks. SHA-256 was `d8778b91516e7ab3963333df569f88830c65500dbbf787c2500dfaf04152879e`.

## Performance diagnostics

[Raw samples](dynamic.pending.json) and [summary](dynamic.csv) use the same single-batch method as Uniform. Shared means enabled Zig. Packaging and headless HTML verification overlapped this run. Full M6, invalidation and live GPU timings remain open under [#12](https://github.com/hu13/khmer-font/issues/12).

All 1,296 stimuli were present. The measured operations had zero warm row allocations, mapping calls or placement calls. Cold mixed text mapped once and placed twice at each width, dense mapped and placed once, ASCII had zero calls. Mixed scrolling exceeded both controls at both widths and needs investigation before any default change.

| Scroll p95 in ms | Stock | Disabled | Overflow |
| --- | ---: | ---: | ---: |
| ASCII 80 | 1.122 | 1.053 | 1.170 |
| Mixed 80 | 1.020 | 1.113 | 2.325 |
| Dense 80 | 1.902 | 2.249 | 1.239 |
| ASCII 160 | 1.025 | 0.391 | 1.941 |
| Mixed 160 | 1.756 | 1.916 | 4.275 |
| Dense 160 | 4.723 | 2.348 | 4.426 |
