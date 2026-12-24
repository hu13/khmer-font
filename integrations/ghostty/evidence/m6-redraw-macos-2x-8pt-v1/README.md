# M6 redraw references, version 1

The project owner approved the 8 pt visual comparison on 2026-12-23.
The reviewed gallery was `bin/live/fast-matrix/review.html` from the
[row dispatch run](../../../../benchmarks/results/row-dispatch.md) at
`5d042ed`. Its raw timings matched the archived pending samples.

The twelve PNGs are unchanged copies from trial 1. All 120 captures passed
the structural checks and matched the dimensions and decoded RGB digests
for their respective mode and workload in all ten trials. The independent
[digest record](../../../../benchmarks/results/mapping-checks.json) uses
the same filenames under `redraw`.

- Ghostty `3b9972e41e7644502d808d324c3ba61697d490cd`, CoreText and Metal
- macOS 27.2.1 arm64, M4 Pro, 2× display, default 8 pt font, Khmer MN fallback
- 120 × 40 cells, stock and disabled 1200 × 840 px, shared 1200 × 1440 px
- ASCII, mixed, dense and occupied-neighbour redraws

Approval covers the visual output of this suite only. The standard suite's
18 pt selection and performance acceptance remain separate. Preserve these
files when output changes. Review a new version before changing the baseline.
