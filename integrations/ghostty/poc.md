# Ghostty on macOS arm64

**Partial POC, 2026-12-23.** A running Ghostty called the Go archive through Zig and used the returned cluster origins in the native shaper. [Baseline](evidence/baseline.png) and [enabled](evidence/enabled.png) were byte-identical. The sample proves connectivity and preserves cursor positions. It does not demonstrate a visual fix.

## Current test defaults

Routine comparisons launch stock Ghostty and the shared engine only. Use a clean candidate prepared with the default `make ghostty-prepare` and point `PATCHED_APP` at that build. Existing reference binaries need rebuilding to use shared placement. These defaults apply to the test harness. Launching the app normally still leaves the experiment off.

Smoke tests, corpus comparisons and both benchmark commands skip the other modes. Dedicated repeated visual checks still run only the requested build. Automatic rows are on for the shared comparison unless an explicit extra height is requested. Stock and shared screenshots can therefore differ in height.

Set `KHMER_FULL_MATRIX=1` on a diagnostic command to reproduce the previous controls, including disabled benchmarks. Use `KHMER_SHARED=0` during preparation only when building a separate Zig reference. Release qualification still requires those comparisons. The four-mode results below describe earlier experiments.

## Evidence

| Check | Result |
| --- | --- |
| M1 reference | [Go suite](evidence/go-test.txt), [14 fixtures](../../tests/fixtures/layout.json) and unmodified Ghostty capture recorded. The [cursor reports](evidence/columns.json) measure the grid after each scalar. A cursor report alone cannot reconstruct every internal scalar-to-cell assignment. |
| M2a | Both host maps for `Aក្រB` produced bytes [1, 10). B stayed at the supplied column, 2 or 3. |
| M2b | C and Zig consumers linked the real archive. Both maps, short storage and invalid offsets passed. The Go core passed race detection and vet. |
| M2c | The [application trace](evidence/trace.txt) shows the three-scalar Khmer run reaching the Go call, then one group ending at relative column 2. The Zig hook passed origins [0, 0, 0] to Ghostty. Repeated launches and the forced-error fallback passed. |
| M2d | Open. No visual difference on the captured fixture. Verify selection and exact copy, resizing, isolated ASCII call counts, mark placement and clean-build repeatability before sign-off. |

The original hook skipped wide cells. Ghostty already grouped the fixture into one wide grapheme. The updated hook uses `gridWidth()` on its leading cell and lets Ghostty skip the spacer. The C call sees the Khmer fragment alone, so the relative byte range there starts at zero. Go and Zig standalone tests cover the full mixed-text byte range. The adapter buffers at most 256 scalars and falls back to host positions for longer runs. It cannot repair splits already made by font selection, style changes or cursor boundaries.

Baseline, disabled, enabled and forced-error runs used a 40 × 9 grid, CoreText and Metal, native Khmer MN fallback, 22 pt, 20% extra column width and 40% extra line height. These are diagnostic settings. At default spacing the stacked sample crowded adjacent text. Explicit Khmer Sangam MN mapping caused substantial overlap in both initial builds. The next test should isolate glyph fitting and baseline placement at default spacing before changing cluster rules.

## Reproduce

Tested with Go 1.27.5, Zig 0.17.1 for Ghostty, Xcode 26.4.1 and the [pinned Ghostty revision](https://github.com/ghostty-org/ghostty/commit/3b9972e41e7644502d808d324c3ba61697d490cd). The engine and ABI were built from `fb89ec9`. The subsequent Zig regression test changes no runtime code. Ghostty patch context is covered by the [upstream MIT license](LICENSE.ghostty).

From this repository, point `GHOSTTY_REPO` at a local clone containing the pinned commit. Keep both worktrees separate from an installed terminal. The standalone smoke script uses Zig 0.16's `translate-c`. Ghostty uses its own translation package on Zig 0.17.1.

```sh
set -eu
go test -count=1 ./...
go vet ./...
go test -race ./engine
# With Zig 0.16 on PATH
tools/check-native.sh

root=$(mktemp -d)
rev=3b9972e41e7644502d808d324c3ba61697d490cd
for name in baseline patched; do
    git -C "$GHOSTTY_REPO" worktree add --detach "$root/$name" "$rev"
done
integrations/ghostty/prepare.sh "$root/patched"

# Point GHOSTTY_ZIG at Zig 0.17.1 for the following builds.
export DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer
for name in baseline patched; do
    (
        cd "$root/$name"
        "$GHOSTTY_ZIG" build -Doptimize=ReleaseFast -Dxcframework-target=native \
            -Demit-macos-app=false -Demit-xcframework=true
        cd macos
        xcodebuild -target Ghostty -configuration ReleaseLocal -arch arm64
    )
done
exe=macos/build/ReleaseLocal/Ghostty.app/Contents/MacOS/ghostty
integrations/ghostty/smoke.sh "$root/baseline/$exe" "$root/patched/$exe" "$root/results"
```

The default smoke test opens two short-lived fixture windows sequentially. Increase `FIXTURE_SECONDS` for manual checks. It starts a clean zsh and a fixed [cursor probe](fixture.py), without the PTY wrapper. The probe consumes terminal cursor reports, so avoid typing until the last line appears. Compare each selection against its original UTF-8 bytes. Capture the same viewport before and after resizing.

`KHMER_POC=1` enables the hook. `KHMER_POC_TRACE=1` traces only the exact three-scalar test group. With tracing enabled, `KHMER_POC_FAIL=1` supplies deliberately invalid offsets for that fixture and restores the original columns before drawing. Leave all three unset outside the test. The [patch](renderer.patch) is for this pinned native macOS experiment only.

## Runtime fitting experiment

The earlier screenshots above are the mapping-only control. The current patch adds a second pass for the native macOS Metal build. With `KHMER_POC=1` it measures grayscale quads at a shared shaped origin after rasterization. Their available span ends at the next shaped origin or the run boundary. The adapter calls [khmer_fit_v1](../../include/khmer.h) with pixel bounds and the grid baseline, then adjusts the new quads' bearings and draw scale. Cached textures, Unicode and cell positions are unchanged. Set `KHMER_MAPPING_ONLY=1` alongside `KHMER_POC=1` to skip fitting.

[engine.Fit](../../engine/fit.go) is shared with the [CLI font builder](../../internal/cells/build.go). The CLI distributes space between outline blocks and can scale above and below the baseline separately. The native path keeps the group's internal spacing, applies one vertical scale and moves the baseline only as needed to fit. It never enlarges glyphs. The host skips vertical scales below 60% and retains original horizontal geometry for scales below 75% or shifts beyond half a cell. These provisional limits guard against squashing. The earlier single-cell prototype visibly compressed multi-cell words.

Use the builds from the instructions above and the [pinned corpus](../../benchmarks/results/phase-0.md#correctness). From the repository root, on a Mac with screen recording access, run

```sh
python3 integrations/ghostty/corpus.py "$root/baseline/$exe" "$root/patched/$exe" \
  "$KTE_CORPUS" "$root/corpus-results"
open "$root/corpus-results/comparison.html"
```

The runner verifies the input checksum, saves stable PNGs of its own test windows for stock and shared rendering. Use `KHMER_FULL_MATRIX=1` for the historical four-mode fitting experiment. It writes all captures locally. Click the enlarged image to alternate originals. Compare rows 03–04 and 14 at default spacing. Assess typographic quality separately from image differences.

### Local results on macOS arm64

At 18 pt with Khmer MN, 56 × 14 cells and default spacing, all four stock pages matched both disabled and mapping-only PNGs byte for byte. All four fitted pages differed. Stacks have more vertical separation in portions of rows 03–04, but rows 01 and 14 still show crowding and the baseline varies between groups. Linear filtering of scaled atlas samples can soften strokes. This experiment measures raster rectangles rather than detecting actual ink collisions. A shared shaped origin can cover multiple groups.

The four-mode cursor probe and forced-error trace passed. The bundled Kantumruy Pro test font built before and after extracting the Go fitter had SHA-256 `17c0c6e45a24faab4cd775cefb74b56092af0f9e1e79207b3e062edb4356826e` in both runs. M2d remains open for reference comparison, native-reader review, interaction checks, clean rebuild and performance measurements. See the [verification plan](../../requirement/ghostty-glyph-placement.md).

### Shaping and width controls

Use the stock and embedded captures from the 56 × 14 run above at 2× display scale. These references assume 22 device pixels per column and Khmer MN regular at 18 pt. Check the font and grid before comparing a new run. With hb-shape (tested with HarfBuzz 14.2.1) and Swift on PATH, run from the repository root

```sh
results="$root/reference"
mkdir "$results"
"$root/baseline/$exe" --config-default-files=false --window-save-state=never \
  --shell-integration=none --quit-after-last-window-closed=true \
  --window-width=56 --window-height=14 --font-size=18 --window-inherit-font-size=false \
  -e /bin/zsh -f -c 'exec /usr/bin/python3 -B "$@"' fixture \
  "$PWD/integrations/ghostty/width_probe.py" "$KTE_CORPUS" "$results/widths.json"
python3 -B integrations/ghostty/four_way.py "$KTE_CORPUS" "$root/corpus-results" "$results"
open "$results/four-way.html"
```

The two Ghostty panels use native window captures. The offline panels use Core Graphics to draw Khmer MN. HarfBuzz shapes contiguous Khmer runs with the OpenType backend. Each width control centers the same glyphs at their original scale using either the isolated Ghostty cursor advances or the CLI table. Neither simulates every terminal behavior. The CLI control omits font generation and outline fitting. The Core Text control wraps by run and HarfBuzz wraps by group, so compare within words. Non-Khmer context uses system text drawing.

On 34 samples, 103 of 104 contiguous Khmer runs matched between natural Core Text and HarfBuzz in glyph IDs, positions and advance within 0.5 device pixels. The first run in sample 14 had a different glyph. Of 277 group occurrences, 52 had different column allocations. Isolated natural advances exceeded the Ghostty allocation 67 times and the CLI allocation 31 times. These are width measurements. Actual collisions depend on ink bounds, neighboring text and line height. Cursor reports for isolated groups can differ from in-context assignments, especially orphan marks.

### Natural advances with line clearance

The comparison opens on samples 13–16 with natural HarfBuzz advances. After wrapping, the offline renderer measures the ascent and descent of each physical line using font bounding boxes, glyph offsets and non-Khmer context. [LineStep](../../engine/lines.go) uses the larger of the existing 48 px step and the upper line’s descent plus the lower line’s ascent and an experimental 8 px clearance. It conservatively rounds each contribution upward. The natural glyph IDs, horizontal positions and wrap points stay fixed. No newline is inserted.

On the pinned font and corpus the four steps between the five visual lines of samples 13–16 were 74, 63, 71 and 73 device pixels. The optional fixed grid uses 74 px from the corpus-wide maxima. This value is specific to this font, scale and sample. With other fonts or sizes remeasure the repertoire. In a live terminal, keep row heights stable across redraws, reserve room above and below the baseline and verify scrolling, wrapping, selection and cursor behavior before adopting a new grid. The new spacing panels run in the reference renderer only.

### Style and size reference checks

Run `python3 -B integrations/ghostty/styles.py "$KTE_CORPUS" "$root/styles"` and open `$root/styles/styles.html`. Requires the same local Khmer MN collection, Swift, Go and hb-shape as the shaping controls. Regular and bold use faces 0 and 1. Italic variants shear the Khmer glyphs by 12 degrees about the baseline. The 1,248 px canvas reflows at group boundaries and grows vertically.

The 48 reference panels cover 34 samples at 18, 24 and 32 pt, four styles per size and 2× raster scale. To allow for antialiasing the test adds two device pixels to the scaled target clearance before calling the Go engine. It checks the final raster for edge contact and separation between successive physical lines. The smallest clear gaps in the local run were 9, 12 and 16 pixels respectively. These checks cover line spacing and page bounds. They do not establish correct mark attachment within each word, mixed styles on one line or live Ghostty behavior.

## Live natural advances

Local prototype ac0b4f9 uses Ghostty 3b9972e41e76, Zig 0.17.1, ReleaseFast and ReleaseLocal on macOS 27.2.1 arm64. With the executable and corpus paths set as above, use fresh capture directories for each run.

```sh
KHMER_NATURAL=1 FIXTURE_SECONDS=1 make ghostty-smoke
make ghostty-natural CAPTURES=bin/live/default
make ghostty-natural CAPTURES=bin/live/taller EXTRA_HEIGHT=59
```

The harness sets KHMER_POC=1 and KHMER_NATURAL=1 together only for the candidate. Flags are read once at startup. Restart the test process to change modes. In the full diagnostic matrix each 56 × 14 window uses 18 pt and the same height setting across stock, disabled, mapping and candidate builds. The harness checks for a positive Core Text trace on ក្រ and compares disabled PNGs with stock.

For a mapped, all-Khmer, single left-to-right Core Text run, the shaper checks every pen position and advance against the allocated width on a cache miss. It preserves native positions relative to the grid when they fit. Otherwise it retains the existing anchor calculation. Natural mode bypasses Metal fitting. It leaves application-visible columns and source bytes alone. The pen check cannot exclude ink overhang or prove that an internal selection aligns with the painted glyphs.

The separate raster control previously moved an in-bounds 25 px group by 9.5 px in 44 px. The revised single-group fit keeps its origin and only corrects overflow. Go and C regressions cover this change. The [geometry samples](../../benchmarks/results/ghostty-geometry.txt) measure Go arithmetic only. The native boundary, cache behavior and frame p95 still require [#12](https://github.com/hu13/khmer-font/issues/12).

### Live results for 34 samples

The rebuilt app passed the cursor and forced-error probes. All eight disabled and mapping captures matched stock. The candidate produced the following results for samples 13–16 and the other three pages.

| Trace for ក្រ | Stock | Natural | Pages differing from mapping |
| --- | --- | --- | --- |
| 22 × 48 px | [Default](evidence/48-baseline.png) | [Default](evidence/48-embedded.png) | 4/4 |
| 22 × 76 px | [Extra height](evidence/76-baseline.png) | [Extra height](evidence/76-embedded.png) | 3/4 |

The 13–16 images repeated byte-for-byte across two builds at each height. PNG differences for 17–25 at both heights and 26–34 at 76 px need [repeatability checks](https://github.com/hu13/khmer-font/issues/23). Page differences alone do not prove better placement. The extra height is a manual diagnostic setting. M2d remains open.

## Automatic row experiment

Build the pinned macOS host as above. Set KHMER_POC=1, KHMER_NATURAL=1 and KHMER_AUTO_ROWS=1 together to opt in. No cell-height adjustment is needed. The default, mapping-only and original natural controls keep their existing metrics.

At grid creation the patch resolves U+1780 for four requested styles and measures a short Khmer probe using Core Text glyph paths. It reserves the largest ascent and descent, with a margin of one ninth of the largest em rounded up plus one raster pixel per edge. This scales the offline 18 pt clearance allowance with the resolved face. The host can keep a larger existing margin. The resulting baseline is measured from the bottom. Decorations move with the baseline. A new grid recomputes measurements. No per-frame font measurement or source newline is added.

This is a conservative sample-based estimate. Every row in that grid expands, including ASCII-only rows. It can reduce visible lines and cannot guarantee bounds for arbitrary fallback fonts. In 6d3fae3 the 18 pt fallback resolved to 44.46 px per em. The [phrase correction](#sample-14-word-spacing) now uses the requested 36 px em. Check startup cost, scale changes, scroll and selection before enabling it by default.

### Live clearance checks

Use Python with Pillow and fresh capture directories. The target sets all three flags and records metrics.json. Run the controls without --auto using the same executables and corpus.

```sh
python3 -B integrations/ghostty/test_clearance.py
make ghostty-rows CAPTURES=bin/live/rows
make ghostty-rows CAPTURES=bin/live/bold POINTS=24 STYLE=bold REPEATS=2
make ghostty-rows CAPTURES=bin/live/slant POINTS=32 STYLE=bold-italic REPEATS=2
make ghostty-rows CAPTURES=bin/live/mixed STYLE=mixed REPEATS=2
make ghostty-rows CAPTURES=bin/live/sangam FAMILY="Khmer Sangam MN" REPEATS=2
python3 -B integrations/ghostty/corpus.py --repeats 2 "$BASE_APP" "$PATCHED_APP" "$KTE_CORPUS" bin/live/control
python3 -B integrations/ghostty/corpus.py --repeats 2 --extra-height 59 "$BASE_APP" "$PATCHED_APP" "$KTE_CORPUS" bin/live/control76
```

The test compares every decoded RGBA pixel across launches. A noncanonical fixture PTY prevents echoed input and Ghostty's password indicator. Resize overlays are disabled. The 32 pt and Sangam tests request 12 rows to fit the display. Other tests use 14. The clearance check rejects incomplete geometry, missing rows, inconsistent metrics and ink reaching a row edge. It counts blank pixels between consecutive row bounding boxes using luminance more than ten levels above the dark background. This cannot detect a missing glyph, horizontal collision or clipping that happened before drawing.

At revision 6d3fae3 on macOS 27.2.1 arm64, Ghostty 3b9972e41e76, Core Text and Metal, 2× display, the historical four page minima below cover samples 1–12, 13–16, 17–25 and 26–34. Each passing case reproduced across fresh launches.

| Requested style | Launches | Cell px | Baseline px | Clear gaps px |
| --- | ---: | --- | ---: | --- |
| [18 pt regular](evidence/auto-18-before.png) | 3 | 22 × 93 | 44 | 13, 12, 42, 33 |
| 18 pt italic | 2 | 22 × 93 | 44 | 13, 12, 42, 33 |
| 18 pt mixed words | 2 | 22 × 93 | 44 | 13, 12, 42, 33 |
| 24 pt bold | 2 | 29 × 123 | 58 | 16, 16, 54, 43 |
| 32 pt bold italic | 2 | 38 × 163 | 77 | 21, 20, 72, 57 |

Requested italic and regular produced identical pixels on pages 13–16 and 17–25. Confirm actual face selection in [#24](https://github.com/hu13/khmer-font/issues/24). Explicit 18 pt Khmer Sangam MN produced a 22 × 153 grid, baseline 64 and gaps of 25, 22, 62 and 50 in one capture. The ក្រ probe reported natural=false. This case fails the placement gate even with ample vertical room. Keep the host fallback pending [#17](https://github.com/hu13/khmer-font/issues/17).

## Sample 14 word spacing

The [previous capture](evidence/auto-18-before.png) passed the vertical clearance check but crowded the words around **វិចារណញ្ញាណ និងសតិសម្បជញ្ញៈ**. The isolated column budget for the second word was 220 px versus a measured 229.75 px advance. The first word used 505.75 of its 550 px. Returning to grid anchors at every space discarded that spare width. Ghostty also scaled Khmer MN to 44.46 px per em while the [HarfBuzz reference](evidence/harfbuzz-18.png) used 36 px.

With the automatic row flags, the patch now requests unadjusted Khmer fallback size and carries the Core Text pen across single plain spaces within compatible Khmer text. It substitutes one cell of advance for each separator. The complete phrase must fit its run before drawing. Terminal row boundaries still win. The [new capture](evidence/auto-18.png) wraps គ្នា onto the continuation line while the reference fits that group on the first line. The grid remains fixed vertically.

At 18 pt on the same 2× host the new grid is 22 × 76 px with a 36 px baseline from the bottom. Run make ghostty-rows with a fresh CAPTURES directory. The 18 pt regular system test checks the first line of sample 14 at 22 px cell width. Starting at the first Khmer ink column, the two blank intervals are [503, 532) and [754, 779) versus [503, 531) and [754, 779) for HarfBuzz. The check uses luminance above 115 and allows one pixel per edge. The old image fails. This measures word gaps only. Glyph identity, wrap parity, selection and horizontal ink clearance elsewhere remain separate checks.

Two launches per configuration matched on all four pages with the corrected patch. Minimum vertical gaps were 10 px at 18 pt regular, 14 px at requested 24 pt bold and 18 px at requested 32 pt bold italic. Row heights were 76, 101 and 134 px respectively. The [phrase guard microbenchmark](../../benchmarks/results/phrase-guard.md) isolates the width check.

## Sample 1 short phrase

At 18 pt, សួស្តី ពិភពលោក requires 230 px including a 22 px separator, while its ten terminal cells provide 220 px. The prior all-or-nothing width check reverted to cell positions and left a 35 px gap between visibly crowded words.

| Capture | First word | Gap | Second word |
| --- | ---: | ---: | ---: |
| [HarfBuzz reference](evidence/short-reference.png) | 62 | 24 | 139 |
| [Before](evidence/short-before.png) | 52 | 35 | 128 |
| [Live Ghostty](evidence/short-18.png) | 63 | 23 | 139 |

The opt-in automatic mode allows a two-word run to shift left by the minimum whole pixels required, up to half a cell. It requires two preceding plain spaces, permits a foreground color on those spaces, and excludes cursor and selection rows. It includes padding eligibility in the shape cache key. Here the first ink column moves left by 10 px. The ASCII exclamation mark stays fixed. This changes the left margin. Unpadded text still falls back.

On the pinned macOS 2× setup, make ghostty-rows checks the three widths at 18 pt with one pixel tolerance using luminance above 115. Two launches matched across all four pages. At c8672d3 only sample 1 differed from 8f88a85. Test cursor and selection transitions under [#19](https://github.com/hu13/khmer-font/issues/19) before general use.

## Sample 6 single word

The five groups in សក្តានុពល advance 141.03 px in the 18 pt reference. Six 22 px cells provide 132 px. The previous two-word rule skipped this run, leaving the first pair touching and an 18 px gap before នុ. A single word with multiple mapped origins can now use the same bounded leading padding. Isolated clusters retain their existing placement.

On the pinned 2× Mac, make ghostty-rows reproduced all four pages twice. The [live capture](evidence/short-18.png) differs from [c8672d3](evidence/word-before.png) only on line 6. Its ink spans 138 px, matching the [HarfBuzz reference](evidence/short-reference.png). The internal gaps measure 3, 6, 5 and 6 px versus 2, 7, 4 and 7 px. The test checks every gap edge relative to the first ink column with one pixel tolerance. The word moves 10 px into the preceding padding. Cursor and selection rows still use the previous fallback.

## Cursor movement and available space

On macOS 27.2.1 arm64 at 2× with Ghostty 3b9972e41e76, moving the hidden cursor to column 35 on the padded sample 6 row changed pixels within (85, 21)–(235, 59) in build 8c3b33a. The old rule turned off the adjustment anywhere on the cursor row. The current patch considers the run and its reserved columns. The shape cache distinguishes preceding space, trailing space and no space. A selection or cursor intersecting the reserved range still disables the adjustment.

At the end of a row with an unused next cell, a word can retain its original position and use part of that cell. Otherwise a run can shift into two plain preceding spaces. This revises the previous half-cell rule. At 32 pt a 38 px cell leaves a roughly 28 px deficit for sample 1. The experiment permits at most three quarters of a cell, keeping a quarter in reserve. Digit-led runs retain grid alignment when over budget. Foreground color, bold and italic are eligible. Non-default backgrounds and decorated starting cells are excluded. Bounds are based on advances. Check actual painted ink under [#25](https://github.com/hu13/khmer-font/issues/25).

Use fresh output directories and the same executables and pinned corpus as above.

```sh
make ghostty-interaction REPEATS=2 CAPTURES=bin/live/cursor
for pt in 18 24 32
do
  make ghostty-horizontal REPEATS=2 POINTS="$pt" CAPTURES="bin/live/style-$pt"
done
```

The interaction fixture includes two leading spaces, column zero, a single leading space, an ASCII prefix, cyan text and an occupied neighbour. The last case is a fallback control. Compare the cursor frames at full resolution. The horizontal target uses one page per requested style, with samples 1, 6 and 14 on each page. It checks the start and end of each gap against the scaled regular reference within one pixel at 18 pt or three at the larger sizes. It also checks the edge before the sample 1 exclamation mark. The four SGR requests produced the same gap measurements at each size. This does not establish distinct Khmer faces. See [#24](https://github.com/hu13/khmer-font/issues/24).

| Requested size | Sample 1 gap | Sample 6 internal gaps | Sample 14 gaps |
| --- | ---: | --- | --- |
| 18 pt | 23 | 3, 6, 5, 6 | 29, 25 |
| 24 pt | 32 | 3, 11, 7, 10 | 39, 35 |
| 32 pt | 41 | 6, 13, 9, 14 | 51, 44 |

These measurements cover two launches per size before the digit alignment guard. They check spacing and repeatability. The [interaction issue](https://github.com/hu13/khmer-font/issues/19) stays open for live drag selection, movement through the word itself and precise copy. Selection interval tests cover the eligibility rule only.

The [old cursor frame](evidence/cursor-before.png) and [new cursor fixture](evidence/cursor-18.png) show the distant-cursor and column-zero cases. In the final build moving only the hidden cursor to column 35 and back preserved every pixel. The occupied vertical bar control retained the old fallback pixels. All four 18 pt regular corpus pages also matched 8c3b33a after excluding digit-led overflow from the new three-quarter-cell rule. This preserves the old appearance of sample 34.

## Reproduce shared placement

[Measurements, acceptance gaps and raw samples](../../benchmarks/results/m2e.md). Use three separate pinned worktrees as in the build instructions above. Set `BASE_APP` to the stock executable, `REF_APP` to the original patched executable built with `KHMER_SHARED=0` and `HOST` to the clean third tree. Use the same pinned corpus and a fresh output directory.

```sh
export HOST GHOSTTY_ZIG BASE_APP REF_APP KTE_CORPUS
KHMER_SHARED=1 make ghostty-prepare
DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer make ghostty-build
export PATCHED_APP="$HOST/$exe" REPEATS=2
make verify
make -s bench-native
python3 -B -m unittest discover -s integrations/ghostty
make ghostty-smoke
make ghostty-natural CAPTURES=bin/live/controls
python3 integrations/ghostty/compare_pixels.py bin/live/controls/baseline bin/live/controls/off
for target in rows ink; do
    make ghostty-"$target" PATCHED_APP="$REF_APP" CAPTURES="bin/live/ref-$target"
    make ghostty-"$target" CAPTURES="bin/live/shared-$target"
    python3 integrations/ghostty/compare_pixels.py "bin/live/ref-$target/run0-" "bin/live/shared-$target/run0-"
done
make ghostty-interaction CAPTURES=bin/live/shared-interaction
for size in 18 24 32; do
    make ghostty-horizontal POINTS="$size" CAPTURES="bin/live/styles-$size"
done
```

For diagnostic builds only, prepare two more disposable worktrees. Leave `STOCK` clean and run `KHMER_SHARED=1 make ghostty-prepare HOST="$PROBE"` on the second one. These test binaries instrument the render loop and replace the app's private selection pasteboard. Never distribute them.

```sh
for tree in "$STOCK" "$PROBE"; do
    python3 integrations/ghostty/instrument.py "$tree"
    DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer make ghostty-build HOST="$tree"
done
python3 -B integrations/ghostty/measure.py "$STOCK/$exe" "$PROBE/$exe" bin/live/frames
```

Rollback by launching the existing reference build or preparing a new clean tree with `KHMER_SHARED=0`. Unset `KHMER_POC` for stock rendering in either build. The candidate changes only row arithmetic and post-shaping placement. Cursor eligibility and pre-cache mapping still use the reference adapter. No native placement calls are added to cache hits.

## Occupied right edge

Use the [shared placement setup](#reproduce-shared-placement) at 3707caa or later. Both builds need `ink.patch`. The bar test now rejects the original overlap and the intermediate spacing regression. [See the side-by-side captures](evidence/occupied.html) and [measurements](../../benchmarks/results/occupied.md).

```sh
for size in 18 24 32; do
    make ghostty-ink POINTS="$size" REPEATS=2 CAPTURES="bin/live/occupied-$size"
done
python3 -B -m unittest discover -s integrations/ghostty
go test ./internal/placement -bench 'Placement/.*contained' -benchmem -count 5 -benchtime=200ms
zig run -O ReleaseFast -lc bindings/zig/ink_bench.zig
```

Use fresh instrumented trees for the selection test. The revised fixture uses the first two rows for mixed text and the complete word, then draws the unpadded word followed by a bar on row three. After resizing it selects the last letter, the bar, both cells and the bar in reverse. The probe compares UTF-8 readback with the private selection pasteboard. Run the diagnostic on test content only.

### Two-sided neighbours and repeated redraws

Use the same app paths and corpus as above. At c08d117 the ink and neighbour fixtures explicitly remove window padding so every edge pixel enters the comparison. Use fresh capture directories.

```sh
for size in 18 24 32; do
    make ghostty-neighbours POINTS="$size" REPEATS=2 CAPTURES="bin/live/fence-$size"
    make ghostty-ink POINTS="$size" REPEATS=2 CAPTURES="bin/live/zero-$size"
done
python3 -B integrations/ghostty/corpus.py --auto --stock-neighbours --repeats 2 "$BASE_APP" "$PATCHED_APP" "$KTE_CORPUS" bin/live/fence-stock
KHMER_FULL_MATRIX=1 python3 -B integrations/ghostty/corpus.py --borderless "$BASE_APP" "$PATCHED_APP" "$KTE_CORPUS" bin/live/legacy
```

Repeat the borderless command with the renderer.patch-only app and a new output path for legacy comparisons. Stock neighbour differences are diagnostic. The candidate requires unchanged bar cells on both sides of all independent samples and separately reports the two raw leading marks.

For the historical three-mode benchmark set `KHMER_FULL_MATRIX=1` on the measure.py command. The default alternates stock and shared.

For [five rotating trials](../../benchmarks/results/guard.md), start with fresh disposable STOCK and PROBE trees as above. Run the extra probe after instrument.py and before building each app.

```sh
for tree in "$STOCK" "$PROBE"; do
    python3 integrations/ghostty/instrument.py "$tree"
    python3 integrations/ghostty/redraw_probe.py "$tree"
    DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer make ghostty-build HOST="$tree"
done
python3 -B integrations/ghostty/measure.py "$STOCK/$exe" "$PROBE/$exe" bin/live/review-redraw --redraw
```

### Repeated mapping and redraw budgets

The shared CoreText build keeps the most recent Go mapping inline in each shaper.
A translated run can reuse it only when every scalar, relative column and the
exclusive end match. Shape and raster caches stay with Ghostty. The mapping
does not contain fonts, styles, pixel geometry or glyphs. A different source
map forces another Go call. The Zig reference still calls Go for each mapping.
Rebuild the disposable probes after changing the binding.

Use the instrumented builds above. On machines with separate Xcode and command
line SDKs, select full Xcode only for the Ghostty builds and run the test helper
under its matching system Swift SDK.

```sh
KHMER_RAW_SAMPLES=1 make bench-native
python3 -B integrations/ghostty/corpus.py --auto --edits --repeats 2 \
    "$BASE_APP" "$PATCHED_APP" "$KTE_CORPUS" bin/live/edits
KHMER_APPROVED_IMAGES="$PWD/integrations/ghostty/evidence/m6-redraw-macos-2x-8pt-v1" \
KHMER_FULL_MATRIX=1 KHMER_TRIALS=10 python3 -B integrations/ghostty/measure.py \
    "$STOCK/$exe" "$PROBE/$exe" bin/live/matrix --redraw
python3 -B integrations/ghostty/redraw_budget.py bin/live/matrix
```

The edit fixture compares a single write with separate writes for base, coeng
and subscript, a same-width overwrite and a row scroll. This checks final
pixels. It does not time those operations. The budget command requires an
approved redraw report and ten complete trials. It compares paired trial p95s,
excluding the first five frames in each workload. It checks the 2 ms redraw
budget against disabled, flags ASCII increases above 5%, and verifies that
the repeated fixtures actually map and place on cold frames and issue no warm
calls. It does not certify the rest of M6.

### Visual acceptance of performance runs

Run either measure.py command above with Pillow available to the Python interpreter used by the fixture and the parent. Allow macOS window capture. The native window title and a separate nonactivating badge identify the rendering mode on borderless windows. The badge lives outside the captured window. Smoke uses its native title. Keep the desktop and display scale fixed.

Each run saves one stable, window-only PNG per workload and mode after its timed loop. The standard suite captures the final selection after resize at 18 pt and ASCII, mixed, dense and occupied rows at 8 pt. The redraw suite captures the four 8 pt workloads in every trial. It clears the screen inside the first synchronized update of each workload. Earlier mixed and occupied captures retained stale right-edge characters from the previous workload. Treat earlier redraw numbers as historical diagnostics.

1. Open `review.html` in the output folder. Click images for native size. Inspect every mode at the actual point size. Stock records the expected host behavior. Judge shared Khmer independently for missing or detached marks, clipping, line collisions, bar spacing and correct selection. A matching stock defect is insufficient evidence of shared correctness.
2. Look at `visual.json` for missing references, changed pixels or grid errors. The harness requires nonempty rows and a clear right margin on 120 × 40 fixtures. Shared rows also require at least one of the two scanlines at every row boundary to be clear above a luminance threshold of 100. Stock can retain its known tight spacing. Transient window thumbnails trigger a retry and two stable captures are required. Missing or unstable captures abort the run. Capture checks cannot establish linguistic correctness.
3. After human review, store the approved PNGs under their original names, such as `shared-mixed.png`, in a separate, versioned directory per suite, font and display configuration. Use the same reviewed images for every trial. Never auto-approve a run or replace a reference merely to pass.
4. Set `KHMER_APPROVED_IMAGES` to that directory and rerun into a fresh folder. All expected decoded RGB pixels and dimensions must match. Unapproved or mismatched runs exit nonzero, retaining `timings.pending.json` for diagnosis. Only a passing run publishes `report.json`. Performance budgets and full diagnostic controls remain separate release requirements.

### Isolate ASCII update and draw time

Use clean pinned checkouts. The runtime control links the archive through
a reference at startup with the stock renderer unchanged. The Metal control
applies only the two shader files, including the vertex input layout. Both
controls, stock and the full patch get the same diagnostic probes. The full
app runs twice per trial with the
feature disabled or enabled. Use the same Zig and Xcode versions as above.

```sh
root="$PWD/bin/live"
for mode in stock runtime metal full; do
    tree="$root/isolate-$mode"
    git -C "$GHOSTTY_REPO" worktree add --detach "$tree" 3b9972e41e7644502d808d324c3ba61697d490cd
    python3 -B integrations/ghostty/isolate.py "$tree" "$mode"
    DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer make ghostty-build HOST="$tree"
done
python3 -B integrations/ghostty/ascii_probe.py "$root" "$root/ascii-split"
```

The runner checks archive symbols with nm. It rotates five modes and reverses
the order in the second set of five trials. Each fresh window replays the
same 60 ASCII frames as the 120 × 40 redraw test. The phase boundary is
between updateFrame and drawFrame(false). This includes CPU waits and
submission overhead and excludes presentation. GPU execution time is
unmeasured. Each frame records update, draw and total nanoseconds. The
runner requires matching totals, zero mapping, placement and natural misses,
the expected grid call count and stable final pixels within each grid type.
It writes diagnostic data only. Use the full matrix with reviewed images for
a release decision.

Recompute the diagnostic table from a complete raw file with
`python3 -B integrations/ghostty/ascii_probe.py --summary "$root/ascii-split/phases.pending.json"`.

### Testing without taking focus

Run `make test-headless` for routine work. It runs `make verify` and the
Python harness tests with Pillow. Neither it nor `make bench-native` launches
Ghostty. For actual Metal rendering, run `make ghostty-background` with
dedicated apps in `bin/live/background`. It requires a logged-in macOS
desktop and window capture permission. It never falls back to a regular app.

To prepare both disposable apps from the pinned Ghostty tree, set
`GHOSTTY_REPO` and `GHOSTTY_ZIG` as above and run once from the project root.

```sh
(
    set -e
    root="$PWD/bin/live/background"
    mkdir -p "$root"
    for mode in stock full; do
        tree="$root/$mode"
        git -C "$GHOSTTY_REPO" worktree add --detach "$tree" 3b9972e41e7644502d808d324c3ba61697d490cd
        python3 -B integrations/ghostty/isolate.py "$tree" "$mode"
        python3 -B integrations/ghostty/background.py "$tree"
        DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer make ghostty-build HOST="$tree"
        ditto "$tree/macos/build/ReleaseLocal/Ghostty.app" "$tree/Ghostty.app"
    done
)
make ghostty-background
```

The fixture app disables activation, ignores mouse events and draws below
the desktop while covered. The helper skips activation and the floating
badge, checks the foreground PID and captures only the test process at the
expected window level. It checks all 12 grids against the [approved 8 pt redraw PNGs](evidence/m6-redraw-macos-2x-8pt-v1). Different
fonts or display scales can change the pixels. Investigate differences before
changing references. The printed output directory contains the individual PNGs.

On 2026-12-23 the pinned host with the ab6c05b renderer and ASCII probes
on macOS 27.2.1, M4 Pro, 2×, CoreText and Metal reproduced all 12 digests.
This revises the assumption that these redraw checks need foreground focus.
The occlusion override changes scheduling. Background runs produce no release
timing report and confer no visual approval. Keep focus-sensitive interactions
and the M6 comparison in a dedicated foreground session.

During the approval check, the foreground PID guard caught the original
shared fixture becoming frontmost before its first capture. The config
handler could restore regular activation. Rebuild both disposable apps
from fresh trees using the steps above. Version 2 declares LSBackgroundOnly,
keeps activation prohibited on config reload and fails if the test app
becomes active. The rerun matched all 12 approved images with both guards
enabled. The runner rejects version 1 before launch.

### Background allocation and cache diagnostics

Use disposable, separate clones for these counters. Set `GHOSTTY_REPO` to a
local repository containing the pinned revision and `GHOSTTY_ZIG` to the
absolute Zig 0.17.1 path. Keep the Xcode override local to the build.

```sh
(
    set -e
    for mode in stock full; do
        tree="$PWD/bin/live/dyn-$mode"
        git clone --no-hardlinks "$GHOSTTY_REPO" "$tree"
        git -C "$tree" checkout --detach 3b9972e41e7644502d808d324c3ba61697d490cd
        python3 -B integrations/ghostty/dynamic_probe.py "$tree" "$mode"
        DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer make ghostty-build HOST="$tree"
    done
)
make ghostty-dynamic
```

The command requires background-only builds with the dynamic probe. It checks
the final pixels after scrolling, edits and unchanged callbacks against the
initial grid in each mode. The helper captures only fixture windows. Keep
the computer awake. See [the measurement notes](../../benchmarks/results/dynamic.md)
for the counter boundaries and timing limitations. To recalculate the
diagnostic summary without opening windows, run

```sh
python3 -B integrations/ghostty/dynamic_report.py benchmarks/results/dynamic.pending.json
```

### Interleaved ASCII scrolling

Use the same two [background diagnostic builds](#background-allocation-and-cache-diagnostics)
as the dynamic suite. Run `make ghostty-scroll` for both comparisons or use
the individual commands below. The second comparison raises the two shorter control
grids by 15 pixels per cell to match the shared grid on the pinned Mac.

```sh
python3 -B integrations/ghostty/scroll.py bin/live bin/live/scroll-paired
python3 -B integrations/ghostty/scroll_report.py bin/live/scroll-paired
python3 -B integrations/ghostty/scroll.py bin/live bin/live/scroll-height --match-height
python3 -B integrations/ghostty/scroll_report.py bin/live/scroll-height
```

Use fresh output directories. Three background fixtures stay open at each
width. Only one receives scroll writes at a time. The runner waits until all
initial captures finish before starting the first burst and takes the final
captures after all bursts. The reducer verifies the order using PTY write
timestamps and compares decoded pixels against the dynamic ASCII controls.
For the taller controls it verifies eight blank lines above and seven below
each original row before comparing every original pixel.

For [Balanced mixed scrolling](../../benchmarks/results/zig-native/balanced/README.md#interleaved-mixed-scrolling),
use a root containing the stock diagnostic build in `dyn-stock` and the
`KHMER_ENGINE=zig KHMER_GRID=stock` diagnostic build in `dyn-full`.
The runner applies Balanced to all three modes. At 8 pt and 2× it checks
for 40 rows of 25 pixels. The reducer compares both captures with the
corresponding Balanced mixed references.

```sh
python3 -B integrations/ghostty/scroll.py "$ROOT" "$OUT" --balanced-mixed
python3 -B integrations/ghostty/scroll_report.py "$OUT"
```

Pass a saved `scroll.pending.json` file directly to the reducer to recompute
timing statistics offline. See [results and limitations](../../benchmarks/results/scroll.md).

### Profiling scroll updates

For a separate diagnostic session, apply the optional probe to **both**
disposable hosts after `dynamic_probe.py` and before `make ghostty-build`.

```sh
python3 -B integrations/ghostty/update_probe.py "$ROOT/dyn-stock"
python3 -B integrations/ghostty/update_probe.py "$ROOT/dyn-full"
```

Rebuild both hosts and repeat the same scroll command in a new directory.
The reducer recognizes `M6_SPLIT` and rejects mixed instrumentation.
Each matched record starts with the original nanosecond update and draw
durations and seven counters. Six more nanosecond durations follow.

| Field | Interval |
| --- | --- |
| setup | Frame start to the terminal lock request |
| lock | Time inside `state.lockDemand` |
| terminal | Lock acquisition through `terminal_state.endUpdate` |
| pre_rows | End of terminal update to start of the dirty row loop, including the draw mutex |
| rows | Entire dirty row loop including shaping cache lookups and cell generation |
| post_rows | End of the loop through return from `updateFrame` |

The six durations must sum to the measured update. For attribution the
reducer ranks warm frames by total time, selects the nearest-rank p95
frame in each burst and averages its components across bursts. Independent
phase percentiles can come from different frames. Keep these runs separate
from the original timing comparison because probes can change code layout
and scheduling. No per-cell timing or production hooks are added.

### Sampling row work

For a separate mixed-scroll profile, run the following once per disposable
checkout after `update_probe.py` and before building.

```sh
python3 -B integrations/ghostty/row_probe.py "$ROOT/dyn-stock"
python3 -B integrations/ghostty/row_probe.py "$ROOT/dyn-full"
```

Rebuild the two hosts. Use the [Balanced mixed scroll commands](#interleaved-ascii-scrolling)
with a fresh output directory. The reducer joins `M6_ROWS` to the existing
records by frame start and checks that sampled work fits inside row time.
Sampling every fifth row from 0 through 35 covers four A and four B rows.
The repeated fixture makes this exactly one fifth of the shape-cache hits.

Each raw frame appends seven fields after the six update phases.
They are row count, summed row duration, run iterator duration, shape-cache
lookup duration, glyph processing duration, lookup count and glyph processing
site count. Durations are nanoseconds. A site is one visit to the cell glyph
block after cache access. It can emit zero or multiple glyphs. The emission
interval includes positioning and inline fitting. Residual row time includes
cell styling, deferred work and timer overhead. The iterator includes font
selection, run hashing and shaper input preparation even on cache hits.

The report gives measured times for eight rows, without extrapolating to 40.
Its phase rows show median and p95 in ms. The mean and median breakdowns in µs use
the same total p95 frames as the update profile. Frequent clock reads can
distort short operations. Use this profile for attribution only.

### Fitting profile and iterator experiment

To measure fitting, prepare both sampled hosts as above. Apply
`python3 -B integrations/ghostty/fit_probe.py "$ROOT/dyn-full"` to the
patched checkout only before building. Repeat the Balanced mixed run.
Its disabled and enabled samples append two fields, inline fitting time
in ns and the number of cells that entered the fitting segment. This time
is part of emission. The nested timers increase emission overhead.

For a separate iterator comparison, start with fresh dynamic hosts
without update, row or fitting probes. After `dynamic_probe.py` apply
the experimental patch only to the full Zig checkout. The regular build
does not apply this patch.

```sh
git -C "$ROOT/dyn-full" apply "$PWD/integrations/ghostty/iterator-experiment.patch"
# Rebuild both hosts with make ghostty-build before capturing.
python3 -B integrations/ghostty/scroll.py "$ROOT" "$OUT" --balanced-mixed
python3 -B integrations/ghostty/dynamic.py "$ROOT" "$DYNAMIC" 1 --balanced
```

The normal reducer still requires exact RGB hashes. For the December 24
Display-profile session, use the frozen palette in the Balanced results
directory. Run the following from the project root. `OLD_DYNAMIC` is the
original sRGB Balanced capture directory. Use a scratch copy of the results
directory for new reports.

```sh
python3 -B integrations/ghostty/scroll_report.py "$OUT" --display-palette "$RESULTS/mixed-display.json"
python3 -B integrations/ghostty/iterator_report.py "$OLD_DYNAMIC" "$DYNAMIC" "$RESULTS"
```

The palette can be reproduced with `profile_check.py OLD_ROWS FITTING RESULTS/dynamic.pending.json`
using the pre-experiment mixed runs. The first two rows of the 80-column
stock and pre-change enabled captures supply the mixed colors. The dynamic
check adds ASCII and dense colors separately from 80-column stock alone.
Only one-to-one mappings with at most one level of change per channel
are allowed. Unknown colors fail. Every mapped image must match the original
SHA-256 digest. This is a diagnostic for those profiles only.

## Go-free Zig experiment

Use a fresh disposable Ghostty checkout at `3b9972e41e7644502d808d324c3ba61697d490cd` for each build. Run from the khmer-font root on macOS arm64 with Xcode and Ghostty’s Zig 0.17.1. Set `HOST` to the checkout, `GHOSTTY_ZIG` to the compiler and `CORPUS` to an editable UTF-8 playground file. The example packages the supplied file both beside the app and inside it. Use only text intended for the package.

```sh
CORPUS=integrations/ghostty/playground/mixed-khmer.txt
KHMER_ENGINE=zig KHMER_GRID=stock make ghostty-prepare HOST="$HOST"
python3 -B integrations/ghostty/playground.py prepare "$HOST"
make ghostty-build HOST="$HOST" GHOSTTY_ZIG="$GHOSTTY_ZIG"
mkdir -p bin
python3 -B integrations/ghostty/playground.py package "$HOST" "$CORPUS" bin/Ghostty-Khmer-Zig-Balanced
unzip -tq bin/Ghostty-Khmer-Zig-Balanced.zip
```

This recipe defaults to Balanced for the local playground. To reproduce the original tall rows, omit `KHMER_GRID=stock`. Omit both playground steps for the ordinary opt-in host. Enable it with `KHMER_POC=1 KHMER_NATURAL=1 KHMER_AUTO_ROWS=1`. The playground alone turns these on at startup and uses a distinct local bundle ID, bundled settings and ad-hoc signature. It is intended for local testing. The default engine remains Go. `KHMER_SHARED=0` selects the older Go-backed reference and cannot be combined with Zig.

Use Zig 0.16 for standalone checks. Run `zig test bindings/zig/khmer_native.zig` without Go. Run `KTE_CORPUS=/path/to/khmer_corpus.json make native` to include the optional pinned corpus in differential tests with the Go archive. For dedicated background diagnostics, use a separate fresh checkout and run `KHMER_ENGINE=zig python3 -B integrations/ghostty/dynamic_probe.py "$HOST" full` in place of preparation. The instrumented counters measure algorithm invocations. Zig makes zero Go calls. Never package an instrumented build.

### Stock grid playground

The original automatic row probe reserves vertical room even for ASCII. Compact restored stock rows, but resizing each run changed the apparent height of identical letters. Uniform measures a fixed Khmer sample across four styles at grid creation. [GridFit](../../bindings/zig/ink.zig) computes one proportional scale and baseline offset, with two pixels of clearance per edge and one for rounding. A [native patch](stock-grid.patch) creates at most four dedicated CoreText face copies. Compatible Khmer runs select the copy and include the index and baseline shift in the shape cache key. The grid, original faces and logical text stay unchanged. A new grid recalculates the metrics.

Use the [Go-free build instructions](#go-free-zig-experiment) with a fresh checkout and the following preparation command. To reproduce Uniform, append `--uniform` to both playground.py commands and package to `bin/Ghostty-Khmer-Zig-Uniform`. The Uniform app has its own bundle ID.

```sh
KHMER_ENGINE=zig KHMER_GRID=stock make ghostty-prepare HOST="$HOST"
```

For a separate background probe, use both variables with `dynamic_probe.py "$HOST" full`. Build that host as dyn-full and a stock background control as dyn-stock under the same root. Run `python3 -B integrations/ghostty/stock_grid_check.py "$ROOT" "$OUT"` with a fresh output directory. This checks stock dimensions, ASCII pixel parity before and after Khmer, separators, digit strokes and row boundaries at 15 pt.

The fixture includes corpus lines 26–32 and checks the vertical bounds of ក next to eight stacks. Compare the [previous Compact results](../../benchmarks/results/zig-native/stock-grid/README.md) with the [Uniform measurements](../../benchmarks/results/zig-native/uniform/README.md). Keep this mode opt-in. Short letters are smaller, horizontal containment still applies, and a font outside the measured set keeps its original size. The sample cannot prove clearance for every font and stack. See [#20](https://github.com/hu13/khmer-font/issues/20).

### Balanced playground

The Uniform review found 12 px letters too small at 15 pt. Balanced keeps its grid-wide font size calculation and adds Ghostty’s `adjust-cell-height = 20%` via a bundled profile. Every row gains space, including ASCII. The engine code is unchanged. At 15 pt on the tested 2× display the result was 48 px per row and a 15 px high ក. See the [captures and limitations](../../benchmarks/results/zig-native/balanced/README.md).

The owner selected Balanced after comparing six modes. It is the default for the local stock-grid playground. The explicit `--balanced` flag remains supported for both commands. Use a fresh host.

```sh
KHMER_ENGINE=zig KHMER_GRID=stock make ghostty-prepare HOST="$HOST"
python3 -B integrations/ghostty/playground.py prepare "$HOST" --balanced
make ghostty-build HOST="$HOST" GHOSTTY_ZIG="$GHOSTTY_ZIG"
python3 -B integrations/ghostty/playground.py package "$HOST" integrations/ghostty/playground/mixed-khmer.txt bin/Ghostty-Khmer-Zig-Balanced --balanced
```

Use separate background hosts as above. Pass `--balanced` last to stock_grid_check.py and dynamic.py. Both apply the same profile to stock, disabled and enabled hosts. The 15 pt grid check expects the tested 2× metrics.

### Controlled overflow playground

To use the [Balanced](#balanced-playground) size target with stock spacing, select `KHMER_ENGINE=zig KHMER_GRID=overflow` for preparation and use the ordinary playground commands without `--balanced`. Package to `bin/Ghostty-Khmer-Zig-Overflow`. For background hosts prepare the full dynamic probe with the same variables. Run stock_grid_check.py with `--overflow` and run dynamic.py without height overrides.

The [patch](overflow.patch) measures against a virtual grid extended by one tenth of the original height on each side, rounded down. The host grid never changes. [Bounds checks](../../bindings/zig/overflow.zig) use each scaled quad’s horizontal extent and the neighboring rows’ original vertical bounds. They compare whole columns, with a one-pixel guard. A visible cursor, painted background, viewport edge, overlap, extension over 10% or grid wider than 1,024 columns prevents borrowing. The Metal vertex shader fits only the affected bitmap vertically. It preserves the source texture and grid coordinates. Flags are reconsidered when retained rows are submitted after a neighboring edit.

Review detached marks, collision handling, colors and readability before adopting. This prototype covers grayscale Khmer text, with no guarantee for image overlays or unmeasured fonts. See [capture evidence](../../benchmarks/results/zig-native/overflow/README.md). Run `python3 -B integrations/ghostty/compare_modes.py bin/Ghostty-Khmer-Comparison.html` to embed all six captures and the neighboring-row test into a single local HTML page.

### macOS archive verification

On macOS 27.2.1 arm64, the original local Ghostty 3b9972e playground at 0cee0db passed ditto extraction but the user’s extracted app reported damage. Strict verification showed 13 added and missing theme paths. After Unicode NFD normalization every path and file hash matched the signed input. Packaging now normalizes theme filenames before signing and verifies a ditto round trip. For local releases also open a fresh copy of each ZIP with Archive Utility and run `codesign --verify --deep --strict` on the extracted app. Both repaired archives passed on 2026-12-24. The b949e44 Compact app also launched in the background. These local builds are ad-hoc signed and have no notarization.

The replacement ZIP SHA-256 values supersede the original archived measurements.

- Compact `b20862394c37e11312d07a557fee814646c319bdc5aefc575575cf97e265ecf4`
- Original spacing `71f6c224be4cf4ffaaa11445f6b40effbb2ace9fa9a4440dc41502715d3eaecf`

## Frozen Balanced M6 checks

Use the [M6.2 build procedure](../../benchmarks/results/zig-native/balanced/shaper-rows/README.md#reproduce).
For the renderer-style dispatcher, apply `shaper-dispatch.patch` to the
full benchmark host only, after `shaper-rows.patch`. Rebuild before running
`shaper_rows.py "$ROOT" "$OUT" --dispatch`. The runner checks source hashes
for this variant separately.

For live tests use different clean, pinned checkouts in `$ROOT/dyn-stock`
and `$ROOT/dyn-full`. Prepare them with the following commands, then build
each using `make ghostty-build` with the pinned Zig and host path. These
diagnostic builds now recognize 120 columns as well as 80 and 160. They
must never be packaged for users.

```sh
python3 -B integrations/ghostty/dynamic_probe.py "$ROOT/dyn-stock" stock
KHMER_ENGINE=zig KHMER_GRID=stock python3 -B integrations/ghostty/dynamic_probe.py "$ROOT/dyn-full" full
```

Run each test separately from the project root with fresh output paths.
Background mode is the default. The review captures are independent of
all timed trials.

```sh
cd integrations/ghostty
python3 -B balanced_review.py "$ROOT" "$OUT/review"
python3 -B balanced_matrix.py "$ROOT" "$OUT/matrix"
python3 -B balanced_matrix.py "$OUT/matrix/dynamic.pending.json"
python3 -B balanced_cache.py "$ROOT" "$OUT/cache"
python3 -B balanced_startup.py "$ROOT" "$OUT/startup.json"
python3 -B balanced_redraw.py "$ROOT" "$OUT/redraw"
```

The dynamic fixture keeps three background windows open at each width.
All three reach a checkpoint before timing. One fixture writes at a time,
in rotating order, for ten bursts per text and operation. PTY timestamps
must show that the bursts never overlapped. The cache fixture reloads
only a test process's temporary config with SIGUSR2. It checks fresh
renders, immediate repeats and recovery after each change.

Use a separate pair of foreground hosts for acceptance, prepared by adding
`--foreground` to both `dynamic_probe.py` commands above.
Foreground runs take focus. After independent review, set
`KHMER_APPROVED_IMAGES` to the reviewed directory, then run
`balanced_redraw.py "$FOREGROUND_ROOT" "$OUT/acceptance" --foreground`.
The foreground runner checks all 15 references before launching, then
checks 18 pt selection, copy and exact pixels in each mode before timing.
A missing reference or pixel mismatch blocks the report. A budget warning
returns a nonzero status and leaves the measurements available for diagnosis.
