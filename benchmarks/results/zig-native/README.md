# Native Zig Ghostty diagnostic results

On 2026-12-24 the opt-in native implementation at 9dd5ccc reproduced the Go controls on the tested Mac. Review fixes and final packaging are at 0cee0db. The renderer stayed the same. Ghostty was pinned to 3b9972e41e7644502d808d324c3ba61697d490cd. The host was an Apple M4 Pro running macOS 27.2.1 arm64, CoreText and Metal at 2×. Host builds used Zig 0.17.1 ReleaseFast and Xcode ReleaseLocal. Standalone checks used Zig 0.16 and Go 1.27.5.

## Correctness and packaging

- Standalone Zig passed 13 tests. With the pinned KTE corpus, the headless suite passed Go and race checks, C smoke tests, 23 Zig placement and mapping tests, 8 ink tests and 39 Python tests. Differential coverage included 34 corpus texts, 9,826 generated cases, 36 raster cases and cache translation at lengths 3, 255 and 256. The corpus SHA-256 was `9b1c7a810d4c38f8d5345fe5748ddd9b9c935c73252bb9aefe2f89a37e737977`.
- [Decoded RGB hashes](pixels.json) matched the Go controls for digits, dense row 007, trailing marks and all 12 redraws at 8 pt. The Go controls reflect f715ab1 merged in 9855ac5. Only 10 of the 12 redraws match the earlier approved set. The enabled mixed and dense samples still need native-speaker review. Matching Go preserves any defects in that baseline.
- [Selection results](selection.json) matched at 18 pt across a resize from 40 to 47 columns. All seven selections copied the expected Unicode into a private pasteboard in each build, including the final letter and adjacent separator. Broader cursor and selection coverage remains in [#19](https://github.com/hu13/khmer-font/issues/19).
- Both ordinary Go and standalone Zig hosts built successfully. Native preparation omits the Go archive and C translation. Symbol, library and binary marker checks found no Go runtime or probe markers in the packaged executable. The Go control exposed Go build metadata and runtime symbols. The executables measured 22,076,448 bytes for Zig and 23,492,656 for Go. The packages have different labels and configuration, so the difference cannot be attributed solely to Go.
- The local Apple silicon ZIP passed integrity testing, extraction, strict deep signature verification and configuration validation. The pager displayed two pages of the 239-line corpus and returned to the shell on quit. SHA-256 for this ad-hoc signed build was `d90d2dd83e26466e71d00cf2cf4aeadbf88bca09f4150793a4e304f9422aa57e`. It has no notarization.
- Claude's review of 9dd5ccc identified silent zero-input coverage, missing boundary tests and incomplete probe rejection. At 0cee0db a missing corpus produces an explicit skip, the supplied corpus must have 34 entries, cache boundary tests run and packaging rejects M2E and M6 instrumentation. Local tests were rerun after fixes. Claude has not reviewed the follow-up.

## Mapping

[Raw samples](mapping.txt) include 1,000 observations per mapping case with input packing for 60 groups, 180 scalars and 120 columns. Values are median / p95 in nanoseconds. Cold alternates inputs to force misses.

| Path | Uncached | Cold | Warm |
| --- | ---: | ---: | ---: |
| Go via C | 4,833 / 5,917 | 5,083 / 5,125 | 375 / 375 |
| Zig | 333 / 334 | 541 / 542 | 375 / 375 |

## Live diagnostics

[Raw frames](dynamic.pending.json) and [summary](dynamic.csv) cover two separate background passes at 8 pt, 40 rows and two widths. Each suite includes stock, disabled and enabled (`shared`). In the Zig suite maps and places count local Zig invocations with zero Go calls. Each operation had one batch of 24 stimuli. All 2,592 stimuli were accounted for across scrolling, edits and unchanged frames. Paired pixel checkpoints matched across 18 width, mode and text combinations.

Each enabled suite recorded 55,192 hits, 8 faults and 100 observed allocator calls across measured operations. Warm rows had zero allocations and zero mapping or placement invocations. Cold mixed text required one map and two placements per width, dense one of each, ASCII zero. These counters cover the instrumented host paths only.

| Scroll p95 in ms | Zig pass stock | Zig disabled | Zig enabled | Go enabled |
| --- | ---: | ---: | ---: | ---: |
| ASCII 80 | 1.079 | 0.627 | 1.011 | 0.616 |
| ASCII 160 | 1.751 | 1.798 | 1.748 | 2.222 |
| Dense 80 | 1.667 | 1.873 | 2.410 | 2.491 |
| Dense 160 | 5.116 | 4.180 | 4.824 | 4.781 |

Dense scrolling at 80 columns exceeded both Zig controls. Stock also varied between passes, with other work running on the host. Faster mapping misses do not establish a live speedup. Keep Zig opt-in pending the full [M6 comparison](../../../requirement/build-plan.md#6-decide-whether-to-keep-go), repeated trials, invalidation checks for font, scale, style, text and grid changes, and [Linux testing](https://github.com/hu13/khmer-font/issues/22).

## Reproduction

Follow the [build instructions](../../../integrations/ghostty/poc.md#go-free-zig-experiment). Supply the pinned corpus in KTE_CORPUS. Prepare separate background probe roots for Go and Zig with dyn-stock and dyn-full builds in each. Use a fresh output directory for the report.

```sh
zig test bindings/zig/khmer_native.zig
KTE_CORPUS="$KTE_CORPUS" make -j 2 test-headless
KHMER_RAW_SAMPLES=1 make bench-native
python3 -B integrations/ghostty/dynamic.py "$ZIG_ROOT" "$ZIG_OUT" 1
python3 -B integrations/ghostty/dynamic.py "$GO_ROOT" "$GO_OUT" 1
python3 -B integrations/ghostty/zig_compare.py "$GO_OUT" "$ZIG_OUT" "$REPORT"
```
