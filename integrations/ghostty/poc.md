# Ghostty on macOS arm64

**Partial POC, 2026-12-23.** A running Ghostty called the Go archive through Zig and used the returned cluster origins in the native shaper. [Baseline](evidence/baseline.png) and [enabled](evidence/enabled.png) were byte-identical. The sample proves connectivity and preserves cursor positions. It does not demonstrate a visual fix.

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

The test opens four short-lived fixture windows sequentially. Increase `FIXTURE_SECONDS` for manual checks. It starts a clean zsh and a fixed [cursor probe](fixture.py), without the PTY wrapper. The probe consumes terminal cursor reports, so avoid typing until the last line appears. Compare each selection against its original UTF-8 bytes. Capture the same viewport before and after resizing.

`KHMER_POC=1` enables the hook. `KHMER_POC_TRACE=1` traces only the exact three-scalar test group. With tracing enabled, `KHMER_POC_FAIL=1` supplies deliberately invalid offsets for that fixture and restores the original columns before drawing. Leave all three unset outside the test. The [patch](renderer.patch) is for this pinned native macOS experiment only.
