// Package placement prototypes shared terminal geometry against the Zig adapter.
// All distances are run-relative device pixels unless identified as columns.
package placement

import (
	"math"
	"unicode/utf8"

	"khmer-font/engine"
)

const MaxScalars = 256
const MaxGlyphs = 512

type Scalar struct{ Codepoint, Cluster uint32 }
type Glyph struct {
	X, Advance float64
	Source     uint32 // scalar index, independent of glyph order
}

// MapInto preserves source offsets. False leaves dst untouched and requests
// native fallback. Each scalar needs one slot, excluding the final column.
func MapInto(text []byte, offsets []uint32, dst []Scalar) bool {
	if len(dst) < len(offsets)-1 {
		return false
	}
	return mapSources(text, offsets, dst, nil)
}

// SourcesInto stores one logical range per original scalar. A glyph's Source
// indexes this table directly. Keep the table with the unmodified host map.
// Shared clusters repeat their full span, even for zero-advance marks.
func SourcesInto(text []byte, offsets []uint32, dst []engine.Cluster) bool {
	if len(dst) < len(offsets)-1 {
		return false
	}
	return mapSources(text, offsets, nil, dst)
}

func mapSources(text []byte, offsets []uint32, points []Scalar, sources []engine.Cluster) bool {
	if len(offsets) < 2 || len(offsets) > MaxScalars+1 {
		return false
	}
	var spans [MaxScalars]engine.Cluster
	n, err := engine.LayoutInto(text, offsets, spans[:])
	if err != nil {
		return false
	}
	for i, pos, j := 0, 0, 0; pos < len(text); i++ {
		cp, size := utf8.DecodeRune(text[pos:])
		span := engine.Cluster{ByteStart: uint32(pos), ByteEnd: uint32(pos + size), CellStart: offsets[i], CellEnd: offsets[i+1]}
		for j < n && spans[j].ByteEnd <= uint32(pos) {
			j++
		}
		if j < n && spans[j].ByteStart <= uint32(pos) {
			span = spans[j]
		}
		if points != nil {
			points[i] = Scalar{uint32(cp), span.CellStart}
		}
		if sources != nil {
			sources[i] = span
		}
		pos += size
	}
	return true
}

// GlyphsAt returns all matching glyph indices in draw order, including
// noncontiguous matches. A negative count signals invalid input. If the
// returned count exceeds len(dst), retry with that capacity. No partial writes.
func GlyphsAt(sources []engine.Cluster, glyphs []Glyph, cell uint32, dst []uint32) int {
	if len(sources) > MaxScalars || len(glyphs) > MaxGlyphs {
		return -1
	}
	count := 0
	for _, g := range glyphs {
		if g.Source >= uint32(len(sources)) {
			return -1
		}
		s := sources[g.Source]
		if cell >= s.CellStart && cell < s.CellEnd {
			count++
		}
	}
	if count == 0 || count > len(dst) {
		return count
	}
	j := 0
	for i, g := range glyphs {
		s := sources[g.Source]
		if cell >= s.CellStart && cell < s.CellEnd {
			dst[j] = uint32(i)
			j++
		}
	}
	return count
}

type Padding uint8

const (
	None Padding = iota
	Before
	After
	Contained // host can fit the complete raster run within its original cells
)

// AvailablePadding checks the run [start,end) and its reserved blank cells.
// Cursor and ordered selection endpoints are inclusive.
func AvailablePadding(start, end uint16, side Padding, cursor *uint16, selection *[2]uint16) Padding {
	if end <= start || (side != Before && side != After && side != Contained) {
		return None
	}
	left, right := int(start), int(end)
	if side == Before {
		left = max(0, left-2)
	} else if side == After {
		right++
	}
	if cursor != nil && int(*cursor) >= left && int(*cursor) < right {
		return None
	}
	if selection != nil && (selection[0] > selection[1] || (int(selection[0]) < right && int(selection[1]) >= left)) {
		return None
	}
	return side
}

// RowPadding returns extra top and bottom pixels. Baseline is measured from
// the bottom of the host cell.
func RowPadding(height, baseline uint32, ascent, descent, em float64) (uint32, uint32, bool) {
	if height == 0 || height > 32767 || baseline > height || !(em > 0 && em <= 4096 && ascent > 0 && descent >= 0 && ascent <= 4*em && descent <= 4*em) {
		return 0, 0, false
	}
	margin := math.Ceil(em/9) + 1
	top := uint32(max(0, math.Ceil(ascent)+margin-float64(height-baseline)))
	bottom := uint32(max(0, math.Ceil(descent)+margin-float64(baseline)))
	if height+top+bottom > 32767 {
		return 0, 0, false
	}
	return top, bottom, true
}

// PlaceInto applies automatic phrase placement. Validate the entire run before
// writing one origin per glyph. False leaves dst untouched for native fallback.
func PlaceInto(points []Scalar, glyphs []Glyph, cell float64, cols uint16, side Padding, dst []float64) bool {
	room := cell * float64(cols)
	if len(points) == 0 || len(points) > MaxScalars || len(glyphs) == 0 || len(dst) < len(glyphs) || side > Contained || !(room > 0 && room <= 32767) {
		return false
	}
	limit := math.Floor(cell * 0.75)
	shift, excess := 0.0, 0.0
	spaces := 0
	for _, g := range glyphs {
		if g.Source >= uint32(len(points)) || !(g.Advance >= 0 && g.Advance <= math.MaxFloat64) {
			return false
		}
		x, w := g.X+shift, g.Advance
		if points[g.Source].Codepoint == ' ' {
			spaces++
			w = cell
			shift += cell - g.Advance
		}
		if !(x >= 0 && x+w <= 32767) {
			return false
		}
		excess = max(excess, x+w-room)
	}
	shift = 0
	if excess > 0 {
		first, last := points[0], points[len(points)-1]
		if (first.Codepoint >= 0x17e0 && first.Codepoint <= 0x17e9) || last.Codepoint == ' ' || side == None || spaces > 1 || (spaces == 0 && first.Cluster == last.Cluster) {
			return false
		}
		// Only hosts that bound the complete raster may exceed the
		// blank allowance. Keep ordinary before/after shifts bounded.
		if side != Contained && math.Ceil(excess) > limit {
			return false
		}
		if side == Contained && (spaces != 0 || (room-1)*255 < (room+excess)*230) {
			return false
		}
		if side == Before {
			shift = -math.Ceil(excess)
		}
	}
	for i, g := range glyphs {
		dst[i] = g.X + shift
		if points[g.Source].Codepoint == ' ' {
			shift += cell - g.Advance
		}
	}
	return true
}

// FitsRun reports whether unadjusted native advances fit the host grid.
// Use this for natural mode without phrase spacing or borrowed padding.
func FitsRun(glyphs []Glyph, cell float64, cols uint16) bool {
	room := cell * float64(cols)
	if len(glyphs) == 0 || !(room > 0 && room <= 32767) {
		return false
	}
	for _, g := range glyphs {
		if !(g.X >= 0 && g.Advance >= 0 && g.X+g.Advance <= room) {
			return false
		}
	}
	return true
}
