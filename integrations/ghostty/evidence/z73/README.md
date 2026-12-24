# Z7.3 · Khmer fallback fitting on macOS

[Candidate patch](../../z73/khmer-fit.patch) · [Native test results](test.txt) · [Local comparison](compare.html) · [Benchmarks](../../../../benchmarks/results/z73/) · [Fork tracker](https://github.com/hu13/khmer-font/issues/28)

The [stock diagnosis](../z72/) found that a 48 px row received a 79 px cluster. Using Ghostty's existing line-height adjustment alone separated the two test rows but left the lowest glyph bitmap 11 px below the row. The candidate also places the fallback baseline using its descent plus half its leading as a fraction of the line height. That keeps the four glyphs of ខ្ញុំ together. All rows share one face size. Primary metrics and Unicode cell widths stay unchanged.

The patch changes three Ghostty files (+89 / −7), including 53 added test lines. It is a separate opt-in experiment on [44d45fd8](https://github.com/ghostty-org/ghostty/tree/44d45fd828674ec65077366c9aa725a7e4741c71). It handles deferred Khmer MN and Khmer Sangam MN faces using the default adjustment with the CoreText backend. Family selection happens once on face load, independent of the first character requested. It adds a baseline choice on a glyph cache miss. The patch contains no Go code or instrumentation.

## Screen evidence

| Face at 2× | Cell | Stock overlap | Candidate overlap | Upper ink y | Pixels changed in bar cell |
| --- | --- | ---: | ---: | --- | ---: |
| Khmer MN 12 pt | 14×32 | [24](stock12/stock.png) | [0](fit12/stock.png) | 0…31 | 4 |
| Khmer MN 18 pt | 22×48 | [45](../z72/stock.png) | [0](fit18/stock.png) | 1…47 | 5 |
| Sangam 12 pt | 14×32 | [50](stock12/sangam.png) | [0](fit12/sangam.png) | 5…30 | 1 |
| Sangam 18 pt | 22×48 | [127](../z72/sangam.png) | [0](fit18/sangam.png) | 7…44 | 1 |

The default face also passed with liga and calt disabled at both sizes. All six pairs retained identical cursor reports, isolated bar pixels and window dimensions. All candidate row pairs matched the union of the isolated ink masks. Each folder contains a default capture named stock.png, a ligature control and a Sangam capture. The directory identifies the build. Open compare.html locally and inspect the third column at actual size.

**Limits.** The glyphs are visibly smaller, especially at 12 pt. The gap before B in Aក្រB and uneven spaces within words remain visible. No strokes touch the bar at the test threshold, but one or two columns of pixels still enter its cell. See [#25](https://github.com/hu13/khmer-font/issues/25). The default-spacing sample does not establish bounds for arbitrary stacks, custom baseline adjustments, styles, other fonts or other backends. This is a family-specific candidate, pending [native reader review](https://github.com/hu13/khmer-font/issues/19) and Z7.4. Keep it out of the default build.

## Reproduction

2026-12-24, Apple M4 Pro, macOS 27.2.1 arm64, Zig 0.17.1, JetBrains Mono, Khmer MN 22.0d3e3 and Khmer Sangam MN 22.0d3e2. Windows use the [Z7.2 background procedure](../z72/) with ReleaseFast GhosttyKit, ReleaseLocal Swift wrapper and identical presentation changes. The earlier 18 pt stock captures were reused. Debug tests ran without windows. The native regression pins Khmer MN via a codepoint map and skips on unsupported backends or when that family is unavailable.

In a disposable clean Ghostty checkout at the linked revision, set PATCH to the absolute path of khmer-fit.patch. The two expected failures retain the same test.

```sh
git apply --include=src/font/SharedGridSet.zig "$PATCH"
zig build test -Dtest-filter='Khmer fallback marks' --summary all
git apply --exclude=src/font/SharedGridSet.zig "$PATCH"
zig build test -Dtest-filter='Khmer fallback marks' --summary all
git apply -R --exclude=src/font/SharedGridSet.zig "$PATCH"
zig build test -Dtest-filter='Khmer fallback marks' --summary all
```

For window tests apply the complete patch to a fresh checkout before building the background app. Use the Z7.2 capture command with a final argument of 12 or 18 and separate output directories. Run these commands from this repository to verify saved images.

```sh
python3 integrations/ghostty/z73/verify.py
python3 integrations/ghostty/z72/measure_ink.py integrations/ghostty/evidence/z73/fit12
python3 integrations/ghostty/z72/measure_ink.py integrations/ghostty/evidence/z73/fit18
```
