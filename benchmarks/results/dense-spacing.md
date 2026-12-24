# Dense Khmer spacing in the playground

Tested bb70ae0 plus this change against Ghostty 3b9972e41e7644502d808d324c3ba61697d490cd on an Apple M4 Pro, macOS 27.2.1 arm64, 2×, CoreText and Metal, Zig 0.17.1 ReleaseFast and Xcode ReleaseLocal. The Go renderer remains opt-in.

[Before](../../integrations/ghostty/evidence/dense-spacing/before.png) · [After](../../integrations/ghostty/evidence/dense-spacing/after.png)

At 15 pt, 100 × 24, zero window padding, show `007  ` followed by `សក្តានុពល` twelve times and ` |`. Row 008 uses `សក្តានុពល|` ten times with the same prefix spacing and suffix. The captures use the playground corpus in less with line 136 at the top. The original exceeded the allowed blank shift, causing grid fallback. The first candidate let all callers exceed that allowance and failed the 32pt-209 fixture. The final version restricts this path to hosts requesting whole-run raster fitting. The 28 px shift and 29 px rejection tests still pass for ordinary leading padding.

The thresholded column projection in row 007 went from 37 ink groups and a maximum internal gap of 14 px to 60 and 6 px. All five dense rows passed. The other 18 text rows and the end bars stayed pixel-identical. The count is specific to this font, phrase and grid. The test does not establish linguistic correctness for arbitrary text.

```sh
python3 -B integrations/ghostty/dense_spacing.py integrations/ghostty/evidence/dense-spacing/{before,after}.png
make test-headless
make bench-native
go test ./internal/placement -run '^$' -bench 'BenchmarkPlacement/dense-contained' -benchmem -count=5
```

The standalone digit check passed. Ten of twelve 8 pt redraws matched the approved references. Only [shared dense](../../integrations/ghostty/evidence/dense-spacing/dense-8pt.png) changed since bb70ae0. The shared mixed difference predates this change. Both need review.

## Placement samples

Zig 0.16 ReleaseFast, 62 glyphs, 100,000 runs per sample. The Go-only fixture checks the first and last advances of the 72-column case. It measured zero bytes and zero allocations per operation.

| Path | Samples in ns/run | Median | p95 |
| --- | --- | ---: | ---: |
| Zig reference | 130, 131, 131, 130, 132 | 131 | 132 |
| Zig packing, C and Go | 163, 162, 162, 161, 159 | 162 | 163 |
| Go endpoints | 5.725, 5.726, 5.823, 5.752, 5.704 | 5.726 | 5.823 |

## Background frame diagnostic

One batch of 24 updates per operation using [dynamic.py](../../integrations/ghostty/dynamic.py) with trial count 1, at 8 pt and 40 rows. Stock, disabled and shared builds matched their own initial frame after scroll, edit and unchanged stimuli on both widths for ASCII, mixed and dense Khmer. [Raw samples](dense-spacing.pending.json) include initial callbacks. The [summary](dense-spacing.csv) uses the same callback selection as [dynamic_report.py](../../integrations/ghostty/dynamic_report.py), with counts summed over the selected frames and nearest-rank p95 within one batch. All 1,296 stimuli matched. Timings are diagnostic only. Some microbenchmarks and packaging ran concurrently.

Dense scroll p95 in ms for stock, disabled and shared was 1.803, 2.438 and 2.403 at 80 columns and 4.923, 5.891 and 5.624 at 160. Both shared results are slower than stock. All measured dense scroll frames had zero allocations and zero placement calls on warm caches. This is insufficient to establish a regression cause or pass M6. No ten-batch run, scale or font invalidation sweep, selection check or new visual approval. Keep [#12](https://github.com/hu13/khmer-font/issues/12) open.
