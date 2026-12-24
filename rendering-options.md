---
marp: true
size: 16:9
title: Khmer rendering in Ghostty — choosing a row layout
paginate: true
footer: 'GHOSTTY   /   KHMER RENDERING                                     DESIGN REVIEW     •     DEC 2026'
style: |
  section {background:#101e2b;color:#d3e0e9;font:25px/1.35 "Helvetica Neue","Khmer MN",sans-serif;padding:52px 68px 68px;justify-content:center;}
  h2 {font-size:48px;letter-spacing:-1.5px;color:#f6f9fc;line-height:1.1;margin:0 0 16px}
  h3 {color:#7de2c8;font-size:18px;text-transform:uppercase;letter-spacing:2.3px;margin:0 0 16px}
  p {margin:6px 0 12px}
  strong {color:#fff}
  a {color:#82e4ce;text-underline-offset:4px}
  em {color:#a9bfce;font-size:20px;font-style:normal}
  footer,section:after {color:#89a9bd;font:600 14px "Helvetica Neue";letter-spacing:1.7px;bottom:23px}
  footer {left:68px}section:after {right:68px}
  table {display:table;width:100%;font-size:22px;line-height:1.26;margin:14px 0 19px}
  table tr, table tr:nth-child(2n) {background:transparent;border:0}
  table th,table td {text-align:left;border:0;border-bottom:1px solid #405769;padding:10px 14px 10px 0}
  table th {color:#7de2c8} table td:first-child {font-weight:600;color:white;}
  section.overview table tr:nth-child(5) td {color:#91f0d8;background:#183a41;font-weight:bold}
  section.pair {display:grid;grid-template-columns:556px 556px;column-gap:32px;align-content:center;align-items:start;justify-content:start}
  section.pair h3,section.pair h2,section.pair p:first-of-type,section.pair p:last-of-type {grid-column:1/-1}
  section.pair p {font-size:23px;line-height:1.31;margin:5px 0 9px}
  section.pair p:nth-of-type(2),section.pair p:nth-of-type(3) {font-size:25px;color:#83e3cd;margin-top:13px}
  section.pair p:last-of-type {margin-top:13px;font-size:20px}
  section.pair img {display:block;width:556px;height:200px;object-fit:none;object-position:0 0;max-width:none}
  section.demo img {width:2880px;height:auto;max-width:none;display:block;transform:translateY(-240px)}
  section.demo p:nth-of-type(4), section.demo p:nth-of-type(5) {overflow:hidden;width:556px;height:240px;}
  section.demo p:nth-of-type(4):after,section.demo p:nth-of-type(5):after {content:"";display:block;position:absolute;left:0;right:0;top:80px;height:79px;border-block:1px dashed #80ead2}
  section.demo p:nth-of-type(4),section.demo p:nth-of-type(5){position:relative}
  section:not(.pair) {font-size:23px;line-height:1.28}
  section:not(.pair) table {font-size:21px;margin:10px 0 12px}
  section:not(.pair) td,section:not(.pair) th {padding:9px 10px 9px 0}
  section:not(.pair) p:last-of-type,section:not(.pair) em {font-size:19px;}
  section.pair p {font-size:21px;line-height:1.25;margin:4px 0 8px;}
  section.pair p:nth-of-type(2),section.pair p:nth-of-type(3) {margin-top:8px;font-size:23px}
  section.pair p:last-of-type,section.pair em {margin-top:10px;font-size:18px;}
  section.pair h2 {margin-bottom:9px;}
  section.pair h3 {margin-bottom:12px;}
  section.demo img {position:absolute;top:-240px;left:0;transform:none;width:2880px!important;height:3200px!important;max-width:none!important;max-height:none!important;object-fit:fill!important;}
  section.demo p:nth-of-type(4),section.demo p:nth-of-type(5) {margin-bottom:14px;}
  section.overview th:first-child {width:24%;}
---

<!-- _class: overview -->

### Decision guide  /  Six measured modes

## Why we chose Balanced for Khmer

**Balanced keeps letters a consistent size and makes room for stacked marks.** The cost is 20% taller rows across the terminal, including lines that contain only English.

| Mode | Row height | Height of ក | Rows¹ | Main trade-off |
| --- | --- | --- | --- | --- |
| Stock | 40 px | 23 px | 40 | Large letters can collide across rows. |
| Original | 65 px | 19 px | 24 | Generous clearance costs the most space. |
| Compact | 40 px | 13–19 px | 40 | The same letter changes size with its neighbors. |
| Uniform | 40 px | 12 px | 40 | Consistent letters proved too small to read. |
| Balanced | 48 px | 15 px | 33 | Stable, larger letters cost seven lines here. |
| Controlled overflow | 40 px | 15 px | 40 | Nearby content can change the drawn shape. |

*¹ Whole rows in an illustrative 1,600 px text area. We measured the visible height of ក beside eight stacks at 15 pt on a 2× Mac. All six modes used 18 px columns.* [Measurements](https://github.com/hu13/khmer-font/tree/7c5b2ae/benchmarks/results/zig-native/overflow)

---

<!-- _class: pair -->

### 01  /  The starting points

## Large letters or more room between lines?

Compare the lowest marks on the first line with the space before the next one.

**Stock Ghostty** · 40 px rows

**Original Go prototype** · 65 px rows

![Stock terminal with tightly packed marks](benchmarks/results/zig-native/overflow/stock.png)

![Original prototype with additional vertical clearance](benchmarks/results/zig-native/overflow/original.png)

**Benefit** — Stock keeps the familiar terminal density. Its 23 px ក is the largest of the six.

**Benefit** — The prototype reserves room for fallback glyphs across the grid. A 19 px ក leaves space for tall combinations.

**Cost** — Marks can cross row boundaries and touch the next line. The largest base letter can still be hard to read in a paragraph.

**Cost** — Even ASCII rows expand by 62.5%. Only 24 full rows fit where stock shows 40. Balanced recovers nine of those rows.

*Same text, same image scale. Each panel shows the upper-left portion of a real 80-column capture.* [Tall-row measurements](https://github.com/hu13/khmer-font/tree/7c5b2ae/benchmarks/results/zig-native/stock-grid)

---

<!-- _class: pair -->

### 02  /  Keeping stock row height

## Should each line choose its own size?

Compact fits each group separately. Uniform chooses one scale and baseline across four styles.

**Compact** · 13–19 px letter height

**Uniform** · 12 px letter height

![Compact rendering of the same Khmer passage](benchmarks/results/zig-native/uniform/compact.png)

![Uniform rendering of the same Khmer passage](benchmarks/results/zig-native/uniform/uniform.png)

**Benefit** — Short combinations can stay relatively large. All 40 rows fit, and English text keeps its usual spacing.

**Benefit** — All eight copies of ក matched pixel for pixel. The seven sample lines cleared their row edges while retaining 40 rows.

**Cost** — A taller neighboring stack can shrink the same base letter by six pixels. The reader noticed uneven size across lines.

**Cost** — The native Khmer reader found 12 px too small. Balanced raised the visible letter height to 15 px, a 25% increase.

*The font setting stayed at 15 pt. The pixel values describe the visible letter, measured separately from the row.* [Size tests](https://github.com/hu13/khmer-font/tree/7c5b2ae/benchmarks/results/zig-native/uniform)

---

<!-- _class: pair -->

### 03  /  The closest alternatives

## Two ways to reach a 15 px letter

Balanced reserves space up front. Overflow borrows it from adjacent rows when they are clear.

**Balanced** · 48 px rows

**Controlled overflow** · 40 px rows

![Balanced rendering with a taller fixed row](benchmarks/results/zig-native/balanced/shared-review.png)

![Overflow rendering with standard row spacing](benchmarks/results/zig-native/overflow/overflow.png)

**Benefit** — One scale and baseline keep the text stable as nearby rows change. The engine also adjusts horizontal spacing within Khmer words.

**Benefit** — The eight sampled base cells matched one another at 15 px. It preserves stock English spacing and fits seven more rows than Balanced.

**Cost** — Every row gains eight pixels at this size. That reduces the number of visible lines for code, logs and tables too.

**Cost** — A cursor, decoration or painted background can remove the extra room. Individual glyphs may compress differently within the same word.

*Balanced is the selected profile. Small text, dense passages and foreground timing still need review.* [Balanced evidence](https://github.com/hu13/khmer-font/tree/7c5b2ae/benchmarks/results/zig-native/balanced)

---

<!-- _class: pair demo -->

### 04  /  Controlled overflow in detail

## The neighbors can change the same glyph

In this test, the Khmer text stayed fixed. Only the backgrounds above and below it changed. The dashed lines mark the boundaries of its 40 px row.

**Clear neighbors** · room to borrow

**Painted neighbors** · protected space

![Marks borrowing clear space above and below the row](benchmarks/results/zig-native/overflow/clear.png)

![The same text constrained between protected rows](benchmarks/results/zig-native/overflow/blocked.png)

The ink spans pixels 158–200 in a 160–199 row. It borrows two pixels above and one below.

With the blue backgrounds in place, the ink fits within pixels 161–198. Clearing them restores the first image exactly.

*Both details are enlarged equally. The check works by column and does not inspect separate image overlays.* [Collision test](https://github.com/hu13/khmer-font/blob/7c5b2ae/benchmarks/results/zig-native/overflow/README.md)

---

### 05  /  Other approaches

## What about adaptive row height?

Balanced adapts glyph placement inside a fixed grid. **Adaptive grid metrics** would change the grid itself when content requires more space. We discussed that idea but have no measured build.

| Approach | Potential benefit | Cost or limitation |
| --- | --- | --- |
| Adaptive grid · proposed | English-only screens could keep their density. Khmer screens could gain space when needed. | A change in row height could resize the terminal, reflow text or move the cursor on screen. The trigger and transition would need testing. |
| Vertical-only patch · tested separately | The small Z7.3 change removed the measured vertical collisions at 12 and 18 pt for two macOS fonts, with stock row height. | The letters looked smaller and gaps remained inside words. At 18 pt, five Khmer MN pixels still entered the neighboring bar cell. |
| Balanced · selected | A known row height and native horizontal placement address both stacked marks and word spacing. | It always uses more vertical space. The remaining review covers legibility, occupied cells and render time. |

*Z7.3 used a different fixture and Ghostty revision.* [Z7.3 tests](https://github.com/hu13/khmer-font/tree/7c5b2ae/integrations/ghostty/evidence/z73) · [Balanced engine guide](https://github.com/hu13/khmer-font/blob/7c5b2ae/balanced-engine.pdf)
