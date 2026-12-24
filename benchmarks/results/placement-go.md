# M2e.1 shared placement measurements

At `9579c9b`, `make -j 3 verify` passed on macOS 27.2.1 arm64, Apple M4 Pro, Go 1.27.5 and Zig 0.16.0. The [fixtures](../../tests/fixtures/placement.json) exercise the Zig implementation from `166392b` and the internal Go prototype independently. They cover 14 shaped runs, 5 rows, 9 cursor or selection cases and 3 source maps. The sample numbers identify reduced arithmetic examples from the corpus. No fonts or screenshots are loaded.

The final digit in sample names denotes padding (0 none, 1 before, 2 after). A null expected position array means automatic placement must fall back without writing. Natural fit checks the supplied advances alone. For example, the trailing-space case fits at the font's space width but fails after reserving a full terminal cell. Hosts must keep those decisions separate.

## Reproduce

```sh
make -j 3 verify
go test ./internal/placement -run '^$' -bench . -benchmem -count=5 -benchtime=150ms
```

All [95 raw measurements](placement-go.txt) reported zero bytes and zero allocations per operation with reused buffers. The table summarizes five benchmark averages per case. Nearest-rank p95 here is the largest of five averages. Verification ran concurrently, so use these as preliminary measurements only.

| Case | Median ns/op | p95 ns/op |
| --- | ---: | ---: |
| dense256 | 346.5 | 355.7 |
| fit | 1.808 | 1.849 |
| sample1-1 | 6.337 | 6.417 |
| sample1-0 | 4.766 | 4.906 |
| sample6-1 | 8.932 | 9.208 |
| sample6-2 | 8.992 | 9.21 |
| sample6-0 | 6.468 | 6.608 |
| sample14 | 5.99 | 6.061 |
| sample34 | 4.715 | 4.746 |
| 32pt-208 | 5.427 | 5.456 |
| 32pt-209 | 3.423 | 3.503 |
| mark | 5.738 | 5.848 |
| single-cluster | 4.29 | 4.32 |
| trailing-space | 3.866 | 3.891 |
| two-spaces | 6.667 | 6.68 |
| bad-index | 2.894 | 2.897 |
| anchors | 93.3 | 96.63 |
| padding | 1.734 | 1.753 |
| row | 1.875 | 1.888 |

These Go-only timings exclude native buffer preparation, foreign calls, shaping, cache behavior and rendering. M2e.2 must measure the batched native path. Live stock, disabled and enabled frame comparisons remain open under [#12](https://github.com/hu13/khmer-font/issues/12). The public C ABI and production Ghostty adapter are unchanged.
