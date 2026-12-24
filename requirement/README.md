# Embedding Khmer layout in terminal renderers

**Status** — Prototype in Go first. Use the [benchmark decision](build-plan.md#6-decide-whether-to-keep-go) before starting a Rust port. The existing Go CLI remains the supported implementation.

Start with [Phase 0](build-plan.md#0-evaluate-existing-engines). **Option C** keeps the Go engine independent and uses KTE for comparison. Revisit [Option B](build-plan.md#option-b-after-a-rust-decision) only if the benchmark review leads to a Rust switch.

The first integration milestone is a [running Ghostty proof of concept](build-plan.md#2-first-end-to-end-proof-of-concept-in-ghostty) that displays stacked Khmer correctly while preserving the terminal's original Unicode, cursor positions and selection. The [Warp milestone](build-plan.md#4-verify-warp-as-the-second-host) is paused while Ghostty correctness and performance are verified.

| Document | What it covers |
| --- | --- |
| [Rendering requirements](requirements.md) | Observable behavior, edge cases and acceptance tests |
| [Library design](architecture.md) | Repository structure, input and output units, Go API and C ABI |
| [Go core build architecture](go-core-build-architecture.md) | Go package extraction, native archive, host adapters and benchmark criteria |
| [Seamless integration](seamless-integration-architecture.md) | Cargo, Zig and CMake packages, offline builds and consumer acceptance tests |
| [Ghostty glyph placement](ghostty-glyph-placement.md) | M2d diagnosis, comparison with CLI font fitting and live regression tests |
| [Ghostty contribution plan](ghostty-contribution-plan.md) | Stock reproduction, native Zig candidate, upstream review and acceptance evidence |
| [Build plan](build-plan.md) | Implementation sequence, integration points and validation |

Track [milestones and verification](build-plan.md#milestones-and-verification) and follow the [test schedule](build-plan.md#how-often-to-test) throughout implementation.

## Limitations of the existing `khmer-font` CLI

The [font builder](../internal/cells/build.go) uses HarfBuzz to shape Khmer letter groups ahead of time. It fits each outline to the grid and slices it into one-column pieces. A shell wrapper substitutes those pieces for display. Files and commands retain the original Khmer Unicode.

- **Copying and searching.** The terminal receives private-use characters. Mouse selections can copy those characters, and a search for the original Khmer may miss them. Run `khmer-font copy` before pasting into another application. See the [CLI’s known limits](../README.md#known-limits).
- **Group coverage.** When a group has no entry in the generated font, the [converter](../internal/khmer/khmer.go) tries the longest known prefix and processes the remainder separately. Marks may lose their intended position relative to the base letter.
- **Glyph size.** Stacked marks can extend above or below a row, and a group’s natural advance can exceed its allotted columns. Fitting the group can shrink or compress the lettering.
- **Cursor and alignment.** The application and the displayed pieces can occupy different numbers of columns. The [wrapper](../internal/screen/draw.go) maps cursor positions and adjusts spaces around table borders. A full line in Vim can still slide sideways as the cursor moves.
- **Setup and portability.** Output must pass through the wrapper, and the terminal must be able to load the generated Khmer Cells font. Changing the font or size requires restarting the terminal. SSH sessions may also need a width setting for the remote system.

The goal of native rendering is to keep the original Unicode in the terminal grid and position glyphs at draw time. The [rendering tests](requirements.md) must still verify mark placement, cursor movement, selection and copying. The [benchmark plan](build-plan.md#6-decide-whether-to-keep-go) covers performance.

## First experiment

Render `Aក្រB` in Ghostty with a Khmer-capable font. Record each scalar's source cell, the shaping run boundaries, the resulting glyph positions and the column occupied by `B`. Compare the ordinary renderer with a version that keeps the Khmer sequence in one shaping run. Repeat with programming ligatures disabled.

If the grid already lost a scalar before rendering, fix the host's input path first. If native shaping alone solves the issue, keep the library limited to the mapping and segmentation that the hosts actually need.

## Scope

The embedded path receives decoded text from the host. It does not launch a shell, handle terminal escape sequences, install fonts or modify shell configuration. Existing wrapper users keep their current installation and generated fonts. Changes to terminal width rules and replacement of the Go implementation are separate decisions.
