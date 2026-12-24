package main

/*
#include "khmer.h"
typedef const uint8_t khmer_input_byte;
typedef const uint32_t khmer_input_column;
typedef const uint16_t khmer_input_cell;
typedef const khmer_cluster_t khmer_input_span;
typedef const khmer_scalar_t khmer_input_scalar;
typedef const khmer_glyph_t khmer_input_glyph;
*/
import "C"

import (
	"math"
	"unsafe"

	"khmer-font/engine"
	"khmer-font/internal/placement"
)

// Both array strides and field offsets must match before borrowing native data.
var _ struct{ Codepoint, Cluster uint32 } = placement.Scalar{}
var _ struct {
	X, Advance float64
	Source     uint32
} = placement.Glyph{}
var _ [C.sizeof_khmer_scalar_t]byte = [unsafe.Sizeof(placement.Scalar{})]byte{}
var _ [C.sizeof_khmer_glyph_t]byte = [unsafe.Sizeof(placement.Glyph{})]byte{}

// Call directly via defer so a recoverable Go panic cannot unwind into
// the host. Callers must discard output after KHMER_INTERNAL.
func recoverCount(required *C.size_t, status *C.int32_t) {
	if recover() != nil {
		*required = 0
		*status = C.KHMER_INTERNAL
	}
}

//export khmer_place_v1
func khmer_place_v1(p *C.khmer_input_scalar, n C.size_t, g *C.khmer_input_glyph, m C.size_t, cell C.double, cols C.uint16_t, side, mode C.uint8_t, dst *C.double, cap C.size_t, required *C.size_t) (status C.int32_t) {
	if required == nil {
		return C.KHMER_INVALID_ARGUMENT
	}
	*required = 0
	defer recoverCount(required, &status)

	if p == nil || g == nil || n == 0 || m == 0 || (dst == nil && cap != 0) || side > C.KHMER_CONTAINED || mode > C.KHMER_AUTO {
		return C.KHMER_INVALID_ARGUMENT
	}
	if n > math.MaxInt/C.sizeof_khmer_scalar_t || m > math.MaxInt/C.sizeof_khmer_glyph_t || cap > math.MaxInt/8 {
		return C.KHMER_OVERFLOW
	}
	if n > placement.MaxScalars || m > placement.MaxGlyphs {
		return C.KHMER_FALLBACK
	}
	points := unsafe.Slice((*placement.Scalar)(unsafe.Pointer(p)), int(n))
	glyphs := unsafe.Slice((*placement.Glyph)(unsafe.Pointer(g)), int(m))
	for _, v := range glyphs {
		if v.Source >= uint32(n) {
			return C.KHMER_INVALID_ARGUMENT
		}
	}
	if cap < m {
		*required = m
		return C.KHMER_SHORT_BUFFER
	}
	out := unsafe.Slice((*float64)(unsafe.Pointer(dst)), int(m))
	if mode == C.KHMER_NATURAL {
		if !placement.FitsRun(glyphs, float64(cell), uint16(cols)) {
			return C.KHMER_FALLBACK
		}
		for i, v := range glyphs {
			out[i] = v.X
		}
	} else if !placement.PlaceInto(points, glyphs, float64(cell), uint16(cols), placement.Padding(side), out) {
		return C.KHMER_FALLBACK
	}
	*required = m
	return C.KHMER_OK
}

//export khmer_row_metrics_v1
func khmer_row_metrics_v1(height, baseline C.uint32_t, ascent, descent, em C.double, out *C.khmer_padding_t) C.int32_t {
	if out == nil {
		return C.KHMER_INVALID_ARGUMENT
	}
	top, bottom, ok := placement.RowPadding(uint32(height), uint32(baseline), float64(ascent), float64(descent), float64(em))
	if !ok {
		return C.KHMER_INVALID_ARGUMENT
	}
	*out = C.khmer_padding_t{top: C.uint32_t(top), bottom: C.uint32_t(bottom)}
	return C.KHMER_OK
}

//export khmer_sources_v1
func khmer_sources_v1(text *C.khmer_input_byte, length C.size_t, offsets *C.khmer_input_column, count C.size_t, dst *C.khmer_cluster_t, capacity C.size_t, required *C.size_t) (status C.int32_t) {
	if required == nil {
		return C.KHMER_INVALID_ARGUMENT
	}
	*required = 0
	defer recoverCount(required, &status)
	if text == nil || offsets == nil || count < 2 || (dst == nil && capacity != 0) {
		return C.KHMER_INVALID_ARGUMENT
	}
	if length > math.MaxInt || length > math.MaxUint32 || count > math.MaxInt/4 || capacity > math.MaxInt/C.sizeof_khmer_cluster_t {
		return C.KHMER_OVERFLOW
	}
	if count > placement.MaxScalars+1 {
		return C.KHMER_FALLBACK
	}
	var table [placement.MaxScalars]engine.Cluster
	bytes := unsafe.Slice((*byte)(unsafe.Pointer(text)), int(length))
	cols := unsafe.Slice((*uint32)(unsafe.Pointer(offsets)), int(count))
	if !placement.SourcesInto(bytes, cols, table[:]) {
		return C.KHMER_INVALID_ARGUMENT
	}
	*required = count - 1
	if capacity < count-1 {
		return C.KHMER_SHORT_BUFFER
	}
	copy(unsafe.Slice((*engine.Cluster)(unsafe.Pointer(dst)), int(count-1)), table[:count-1])
	return C.KHMER_OK
}

//export khmer_glyphs_at_v1
func khmer_glyphs_at_v1(sources *C.khmer_input_span, n C.size_t, glyphs *C.khmer_input_glyph, m C.size_t, cell C.uint32_t, dst *C.uint32_t, capacity C.size_t, required *C.size_t) (status C.int32_t) {
	if required == nil {
		return C.KHMER_INVALID_ARGUMENT
	}
	*required = 0
	defer recoverCount(required, &status)
	if (sources == nil && n != 0) || (glyphs == nil && m != 0) || (dst == nil && capacity != 0) {
		return C.KHMER_INVALID_ARGUMENT
	}
	if n > math.MaxInt/C.sizeof_khmer_cluster_t || m > math.MaxInt/C.sizeof_khmer_glyph_t || capacity > math.MaxInt/4 {
		return C.KHMER_OVERFLOW
	}
	if n > placement.MaxScalars || m > placement.MaxGlyphs {
		return C.KHMER_FALLBACK
	}
	found := placement.GlyphsAt(unsafe.Slice((*engine.Cluster)(unsafe.Pointer(sources)), int(n)), unsafe.Slice((*placement.Glyph)(unsafe.Pointer(glyphs)), int(m)), uint32(cell), unsafe.Slice((*uint32)(unsafe.Pointer(dst)), int(capacity)))
	if found < 0 {
		return C.KHMER_INVALID_ARGUMENT
	}
	*required = C.size_t(found)
	if *required > capacity {
		return C.KHMER_SHORT_BUFFER
	}
	return C.KHMER_OK
}

//export khmer_available_padding_v1
func khmer_available_padding_v1(start, end C.uint16_t, side C.uint8_t, cursor, selection *C.khmer_input_cell) C.uint8_t {
	return C.uint8_t(placement.AvailablePadding(uint16(start), uint16(end), placement.Padding(side),
		(*uint16)(unsafe.Pointer(cursor)), (*[2]uint16)(unsafe.Pointer(selection))))
}
