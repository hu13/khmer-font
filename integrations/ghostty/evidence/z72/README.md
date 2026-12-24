# Khmer ink collisions on stock Ghostty

On 2026-12-24, [Ghostty main at 44d45fd8](https://github.com/ghostty-org/ghostty/tree/44d45fd828674ec65077366c9aa725a7e4741c71) reproduced both collisions. The primary regression case is ខ្ញុំ above ក្រ. A base ខ above ក្រ passes with Khmer MN. These are automated measurements. Owner review of legibility remains open under [#19](https://github.com/hu13/khmer-font/issues/19).

![Stock captures in four columns](stock.png)

Read the top group left to right as upper row alone, lower row alone, both rows together, then the base-only control above the lower row. The next two groups show the word alone, bar alone, both and a trailing space. The second group of words adds a left guard. The last line checks mixed runs and ដំណើរ.

## What fails

| Case | Upper ink y | Shared screen pixels with ក្រ | Shared atlas pixels | Base control atlas | Word pixels shared with bar | Changed pixels in bar cell |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| [Khmer MN](stock.png) | −5…73 | 45 | 42 | 0 | 75 | 105 |
| [−liga, −calt](no-liga.png) | −5…73 | 45 | 42 | 0 | 75 | 105 |
| [Khmer Sangam MN](sangam.png) | −39…89 | 127 | 97 | 22 | 0 | 339 |

Coordinates use the upper row's top as zero. It owns y=0…47. The screen test intersects isolated luminance masks above 100. The independent Zig test intersects glyph atlas masks at alpha ≥128 using integer shaper offsets and bearings. Different thresholds and compositing explain why the counts need separate labels. For Khmer MN the combined screen mask exactly matches the union of the isolated masks. See [measurements](ink.txt) and [native trace](stock.txt).

[Cursor reports](stock.json) place the bar at zero-based column 6 after សក្តានុពល. The bar cell starts at x=132 while the word paints through x=150. Its last glyph starts in column 5 and has a 5 px left bearing and 36 px bitmap in a 22 px cell. The left guard shifts both by 22 px with identical counts. A trailing space leaves the word unchanged. Sangam also intrudes into the cell, even though its strokes miss the bar itself. Treat horizontal fitting separately under [#25](https://github.com/hu13/khmer-font/issues/25).

## Where placement diverges

1. In the trace, brackets delimit cells and [0] denotes the continuation of a wide cell. The terminal retains two cells for ខ្ញុំ and two for ក្រ. With Unicode grapheme mode enabled, the Zig runs agree with the cursor reports. The bare terminal test default counted seven cells for the word, so the fixture explicitly selects the app's Unicode mode.
2. The first measurable amplification occurs during [fallback sizing](https://github.com/ghostty-org/ghostty/blob/44d45fd828674ec65077366c9aa725a7e4741c71/src/font/Collection.zig#L625-L663). The 36 px primary face yields a 22×48 grid with the baseline 11 px above the bottom. The fallback resolves to Khmer MN at 44.463 px. Mapped Khmer Sangam MN resolves to 81.101 px.
3. [Independent references](reference.jsonl) agree across five Khmer inputs, two fonts and two sizes each. CoreText and HarfBuzz returned identical glyph IDs and origins within 0.00003 px. For ខ្ញុំ at 44.463 px, CoreText places glyph 115 at x=0 and 234, 428 and 584 at x=26.704, all at y=0. Ghostty rounds those origins to 0 and 27. The cluster spans 79.16 px before rasterization. The observed vertical overflow needs no missing mark or shaping error to explain it. Continuous word advances and cell-aligned origins are distinct.
4. As a diagnostic, changing only the default fallback adjustment from ic_width to none in the test checkout reduced [overlap to 7 pixels](unscaled.txt). Restoring it reproduced 42. At 36 px the independent cluster still spans 64.09 px. Removing normalization or moving the baseline alone cannot fit that ink into 48 px. This does not establish a general policy for fallback fonts.

For [#28](https://github.com/hu13/khmer-font/issues/28), isolate a bounded vertical fit that preserves the grid, relative mark positions and a consistent size across rows. Verify the effect on readability before proposing a policy. No production change, live performance result or maintainer agreement is implied.

## Reproduction

macOS 27.2.1 arm64, Apple M4 Pro, 2×, Zig 0.17.1, CoreText/Metal, JetBrains Mono 18 pt, Khmer MN 22.0d3e3, Khmer Sangam MN 22.0d3e2, HarfBuzz 14.2.1. The clean ReleaseFast library and ReleaseLocal app built successfully. Screenshots used a byte-identical copy of the XCFramework in a presentation-only Swift wrapper to keep focus elsewhere. No renderer probes or timing hooks. The unmodified GUI was built but never brought forward. The debug test runs without a window.

From the project root, set STOCK to an absolute path to a clean checkout at the SHA above, with Zig 0.17.1 on PATH. Use fresh disposable worktrees.

```sh
export DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer
work=$(mktemp -d)
src=$PWD/integrations/ghostty
git -C "$STOCK" worktree add --detach "$work/trace" HEAD
cat "$src/z72/trace.zig" >> "$work/trace/src/font/SharedGridSet.zig"
(cd "$work/trace" && zig build test -Dtest-filter=KhmerStock)
# Expected red assertion on the specified system. Diagnostic only, in trace.
sed -i '' '/pub const default_fallback_adjustment/s/\.ic_width;/.none;/' "$work/trace/src/font/main.zig"
(cd "$work/trace" && zig build test -Dtest-filter=KhmerStock)
git -C "$work/trace" restore src/font/main.zig
(cd "$work/trace" && zig build test -Dtest-filter=KhmerStock)
swiftc "$src/z72/reference.swift" -o "$work/reference"
python3 "$src/z72/compare.py" "$work/reference"
python3 "$src/z72/measure_ink.py"  # Pillow, uses committed PNGs
```

For fresh window captures, verify the SHA, enable macOS window capture and use the existing background helper. The script targets only the fixture PID and requires a 64×16 terminal. The diagnostic depends on the listed macOS fonts and sizes. Check resolved sizes before reusing the reference parameters elsewhere.

```sh
test "$(git -C "$STOCK" rev-parse HEAD)" = 44d45fd828674ec65077366c9aa725a7e4741c71 || exit 1
make ghostty-build HOST="$STOCK" GHOSTTY_ZIG="$(command -v zig)"
git -C "$STOCK" worktree add --detach "$work/bg" HEAD
sed 's/3b9972e41e7644502d808d324c3ba61697d490cd/44d45fd828674ec65077366c9aa725a7e4741c71/' "$src/background.py" > "$work/background.py"
python3 "$work/background.py" "$work/bg"
ln -s "$STOCK/zig-out" "$work/bg/zig-out"
cp -R "$STOCK/macos/GhosttyKit.xcframework" "$work/bg/macos/"
(cd "$work/bg/macos" && xcodebuild -target Ghostty -configuration ReleaseLocal -arch arm64)
diff -rq "$STOCK/macos/GhosttyKit.xcframework" "$work/bg/macos/GhosttyKit.xcframework"
swiftc "$src/window.swift" -o "$work/window"
python3 "$src/z72/capture.py" "$work/bg/macos/build/ReleaseLocal/Ghostty.app/Contents/MacOS/ghostty" "$work/window" "$work/shots"
python3 "$src/z72/measure_ink.py" "$work/shots"
```
