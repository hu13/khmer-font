---
marp: true
theme: default
size: 16:9
paginate: true
title: Khmer rendering in Ghostty
description: How we compared text shaping, column widths and line spacing for an embedded Khmer engine
style: |
  section {
    background: #101c29;
    color: #e6eef4;
    font-family: "Helvetica Neue", Arial, "Khmer MN", sans-serif;
    padding: 56px 76px;
    font-size: 29px;
    line-height: 1.36;
    justify-content: center;
  }
  section::after { color: #91acbb; font-size: 18px; }
  h1, h2 { color: #fcfcf8; letter-spacing: -1.3px; line-height: 1.13; margin: 0 0 30px; }
  h1 { font-size: 71px; }
  h2 { font-size: 47px; }
  p { margin: 12px 0; }
  strong { color: #88e1ce; font-weight: 600; }
  em { font-style: normal; color: #b5cbd8; font-size: 23px; }
  section.cover p:first-of-type { font-size: 101px; line-height: 1.7; color: #88e1ce; margin-bottom: 30px; }
  section.cover p:last-of-type { color: #bad0db; font-size: 32px; }
  section.result h3 { color: #88e1ce; font-size: 92px; letter-spacing: -3px; margin: 0; }
  section.split { display: grid; grid-template-columns: 1fr 1fr; column-gap: 42px; align-content: center; }
  section.split h2, section.split p:last-child { grid-column: 1 / -1; }
  section.split p { margin: 7px 0; }
  section.split img { width: 540px; height: 245px; object-fit: cover; object-position: top left; }
  section.figure img { width: 100%; height: 305px; object-fit: cover; object-position: top left; }
  section.sample img { height: 510px; width: 610px; object-fit: contain; }
  table { display: table; width: 100%; font-size: 27px; margin: 20px 0; }
  table tr, table tr:nth-child(2n) { background: transparent; }
  table td, table th { border: none; border-bottom: 1px solid #486071; padding: 14px 6px; }
  table th { color: #88e1ce; }
---

<!-- _class: cover -->
<!-- _paginate: false -->

ភាសាខ្មែរ

# Khmer rendering in Ghostty

How we chose a visual reference for the embedded engine

<!--
Build from the repository root with the images in docs/presentation.
npx --yes @marp-team/marp-cli@4.5.1 presentation.md --pdf --allow-local-files -o presentation.pdf
-->

---

<!-- _class: figure -->

## The Ghostty prototype still crowds stacked marks

Look at the end of line 13 and the marks above line 14. Both lines need room at the same horizontal position.

![Ghostty with the embedded Go fitter at 18 pt](docs/presentation/ghostty.png)

*Live macOS capture with Khmer MN at 18 pt, Core Text and Metal*

<!--
Show how the lower marks meet the next line. This capture comes from the fitted build.
Source: integrations/ghostty/poc.md, Runtime fitting experiment.
-->

---

## The CLI and Ghostty now share a Go library

**The command-line tool** shapes Khmer groups with HarfBuzz when it builds the Khmer Cells font. At runtime, it looks up the finished pieces.

**The Ghostty prototype** calls Go through a Zig adapter and a C interface. Core Text shapes the original Unicode text. Metal draws the glyphs.

Both paths use the same fitting calculations. The prototype changed all four sample pages, but fitting alone still squeezed some groups.

<!--
The generated CLI test font stayed byte-identical. In Ghostty, mapping alone produced identical captures to stock on all four pages. Fitting changed each page.
Sources: internal/cells/build.go, engine/fit.go and integrations/ghostty/renderer.patch.
-->

---

<!-- _class: result -->

## Would switching shapers fix the crowding?

### 103 of 104

Khmer text runs produced the same glyphs in **Core Text and HarfBuzz**. Positions and total advances agreed within half a device pixel.

We held the font and size constant. One run in sample 14 used a different glyph and still needs review.

*Offline comparison across 34 Khmer samples with Khmer MN at 18 pt*

<!--
A run here means a contiguous sequence of Khmer groups. The comparison checks glyph IDs, positions and total advance before terminal spacing.
Sources: integrations/ghostty/reference.swift and integrations/ghostty/poc.md, Shaping and width controls.
-->

---

## One column can be too narrow for a Khmer group

The font needs **32.6 px** to advance past សួ. Ghostty gives it one 22 px cell. The CLI reserves two cells.

| Width policy | Space for សួ | Groups exceeding their space |
| :--- | ---: | ---: |
| Ghostty cursor measurements | 22 px | 67 of 277 |
| CLI column table | 44 px | 31 of 277 |

The CLI gives more groups enough space. Even then, 31 groups need more room than their columns provide.

*The 2× measurements count repeated groups. An advance beyond the cell can still leave the visible strokes clear.*

<!--
The CLI width control uses the existing table and leaves the glyphs unscaled. Natural advance means the distance the drawing position moves after the group.
Sources: integrations/ghostty/width_probe.py, integrations/ghostty/four_way.py and internal/khmer/pieces.txt.
-->

---

<!-- _class: split -->

## Extra line spacing separates the stacked marks

**HarfBuzz with fixed spacing**

**Approved adaptive spacing**

![Natural advances with 48 px between baselines](docs/presentation/natural.png)

![Natural advances with measured line clearance](docs/presentation/spaced.png)

In these offline renders, Go increased the distance between baselines from 48 to **63–74 px**. Horizontal positions and line breaks stayed the same.

<!--
Both panels are offline HarfBuzz renders. The engine measures how far the upper line extends down and how far the next line extends up, then adds clearance. It inserts no newline.
Sources: engine/lines.go and integrations/ghostty/poc.md, Natural advances with line clearance.
-->

---

<!-- _class: sample -->

![bg right:51% contain](docs/presentation/bold-italic.png)

## How the layout scales

All **48 reference pages** passed the edge and line clearance checks across four styles and three sizes.

The smallest gaps between lines were **9 px at 18 pt**, **12 px at 24 pt** and **16 px at 32 pt**.

*The 32 pt example uses Khmer MN Bold with a synthetic 12° slant. The font supplies regular and bold faces.*

<!--
We ran four corpus pages per combination of regular, bold and synthetic italic variants. The test inspects raster pixels on a fixed-width canvas that grows vertically. Mixed styles and live terminal interaction remain open.
Sources: integrations/ghostty/styles.py and integrations/ghostty/reference.swift.
-->

---

## The next Ghostty test is natural spacing

**Keep Core Text for the macOS prototype.** Use HarfBuzz with natural advances and measured line spacing as the approved visual reference.

**Test a stable grid in Ghostty.** Compare the same words and styles while checking cursor position, exact copy, selection and wrapping after resize.

**Choose the backend on each host.** If a shaping defect remains, compare both shapers on that grid. Measure frame time and integration cost before enabling the feature by default.

<!--
Approval covers the reference appearance. M2d remains open. A variable-height reference does not by itself establish compatibility with a terminal grid. Warp follows the Ghostty proof. Evaluate Go versus Rust separately under M6.
Sources: requirement/build-plan.md, Approved rendering target and phase 6.
-->
