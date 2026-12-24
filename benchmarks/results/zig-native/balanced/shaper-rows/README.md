# M6.1 and M6.2 · Balanced shaper rows

On 2026-12-24 we froze the native candidate at khmer-font
`70bd88fb47c4e89471e103342b2a93c8a74bd834` and Ghostty
`3b9972e41e7644502d808d324c3ba61697d490cd`. Use the unmodified preparation
sequence with `KHMER_ENGINE=zig KHMER_GRID=stock`, natural layout, automatic
rows and Balanced’s +20% height. Exclude the experimental iterator patch,
overflow, capture helpers and all renderer timing probes. The same patched
executable runs disabled and enabled. Stock has only the common benchmark
fixture. Host was Apple M4 Pro, macOS 27.2.1 arm64, Zig 0.17.1 ReleaseFast.

[Raw process samples](samples.json) · [Summary](summary.csv) ·
[Common fixture patch](../../../../../integrations/ghostty/shaper-rows.patch) ·
[Runner](../../../../../integrations/ghostty/shaper_rows.py)

Ghostty’s pinned [ShaperRows](https://github.com/ghostty-org/ghostty/blob/3b9972e41e7644502d808d324c3ba61697d490cd/src/benchmark/ShaperRows.zig)
uses Inconsolata and an Arabic face. Both test builds add the repository’s
Kantumruy Pro and use identical 12 pt settings with 6 × 16 cells. The fixture
adds an untimed verification option and prints Ghostty’s internal duration
after completion. The measured loop is unchanged. It uses `it.next` on every
row. The live renderer can bypass Khmer processing for ASCII via
`nextForRow(false)` and can reuse cached shapes. This tool does neither
when enabled. It never draws glyphs.

## Input validation

The first diagnostic omitted DEC mode 2027. At 120 columns it produced
5,400 mixed and 5,840 dense glyphs where the same data in 160 columns
produced 5,840 and 6,400. We excluded those timings. The runner now enables
grapheme clustering, disables wrap and checks the exact 120-column boundary.
The stock counts must match 160 columns and decrease at 119.

The preflight fields in each raw file are rows, rows containing Khmer,
natural Khmer runs, shaped glyphs, total runs, cell width and cell height.
All modes returned 4,800, 5,840 and 6,400 glyphs for ASCII, mixed and dense.
Only enabled returned natural Khmer runs (0, 520, 40). Both builds used
CoreText. The preflight process exits before the timing processes start.

## Reproduce

Use two clean pinned Ghostty checkouts under `$ROOT/stock` and `$ROOT/full`.
From the khmer-font root with the frozen renderer sources and the linked
benchmark harness, set `GHOSTTY_ZIG` to the absolute compiler path.
Use fresh output paths and run one session at a time.

```sh
KHMER_ENGINE=zig KHMER_GRID=stock integrations/ghostty/prepare.sh "$ROOT/full"
for host in stock full; do
  git -C "$ROOT/$host" apply "$PWD/integrations/ghostty/shaper-rows.patch"
  cp internal/cells/testdata/KantumruyPro.ttf "$ROOT/$host/src/benchmark/"
  (cd "$ROOT/$host" && "$GHOSTTY_ZIG" build -Demit-bench -Doptimize=ReleaseFast \
    -Demit-macos-app=false -Demit-xcframework=false -Demit-exe=false)
done
python3 -B integrations/ghostty/shaper_rows.py "$ROOT" "$OUT"
python3 -B integrations/ghostty/shaper_rows.py "$OUT/samples.json"
```

Each session used two warmups and twelve measured trials per case. Six
permutations of stock, disabled and enabled were each used twice. The case
order rotates. Each process reads the same pre-generated file and makes
100 passes over 120 × 40 cells. The two durations per sample are Ghostty’s
internal nanoseconds and whole-process wall nanoseconds. We used a serial
Python driver because hyperfine was unavailable. Only internal durations
contribute to the summary. Each screen time is one trial's average across
100 passes. Reported p95 is the nearest-rank p95 of the twelve averages,
which is their maximum. It cannot establish individual frame or row p95.

## Results

[Repeat samples](confirm.json) · [Repeat summary](confirm.csv)

The two sessions have identical executable hashes, workload hashes,
preflight results and controls. Each percentage is the median of paired
changes within that session. Positive means slower.

| Workload | Disabled vs stock 1 / 2 | Enabled vs stock 1 / 2 | Enabled vs disabled 1 / 2 |
| --- | ---: | ---: | ---: |
| Runs, ASCII | +14.86% / +16.47% | +23.15% / +24.28% | +7.71% / +7.47% |
| Runs, mixed | +15.22% / +13.76% | +17.97% / +18.15% | +3.68% / +3.66% |
| Runs, dense | −0.19% / −0.52% | +3.78% / +3.06% | +4.45% / +4.55% |
| Shape, ASCII | +4.28% / +3.36% | +5.16% / +5.95% | +0.62% / +0.96% |
| Shape, mixed | −0.49% / −0.01% | +1.67% / +2.45% | +1.50% / +1.74% |
| Shape, dense | +0.23% / +0.06% | −0.09% / −0.38% | −0.65% / −0.31% |

In session two the median ASCII iteration cost rose from 50.6 µs per
screen to 58.4 µs disabled and 62.6 µs enabled. The repeatable difference
exists before shaping or drawing. This narrows the earlier mixed-scroll
investigation, but does not identify which instruction is responsible.
Investigate stock versus the disabled iterator first. Also measure the
renderer’s specialized ASCII dispatch independently. Do not change
Balanced spacing based on this evidence.

These runs cover M6.2 only. They do not count allocations, native calls or
cache hit rates. They exclude application startup, GPU work and presentation
from the internal timer. They cannot pass the 50 µs dense row or 2 ms frame
criteria. Keep [#12](https://github.com/hu13/khmer-font/issues/12) open for
the release matrix, reviewed images, interaction and foreground timing.
