// Package main exports the native layout API for -buildmode=c-archive.
package main

/*
#cgo CFLAGS: -I${SRCDIR}/../../include
#include "khmer.h"
typedef const uint8_t khmer_input_byte;
typedef const uint32_t khmer_input_column;
*/
import "C"

import (
	"math"
	"unsafe"

	"khmer-font/engine"
)

// The C buffer is used directly as []engine.Cluster. Reject a change to
// the underlying field types or order at compile time.
var _ struct {
	ByteStart, ByteEnd uint32
	CellStart, CellEnd uint32
} = engine.Cluster{}

//export khmer_layout_v1
func khmer_layout_v1(text *C.khmer_input_byte, textLen C.size_t,
	offsets *C.khmer_input_column, offsetCount C.size_t,
	dst *C.khmer_cluster_t, capacity C.size_t, required *C.size_t) (status C.int32_t) {
	if required == nil {
		return C.KHMER_INVALID_ARGUMENT
	}
	*required = 0
	defer func() {
		if recover() != nil {
			*required = 0
			status = C.KHMER_INTERNAL
		}
	}()
	if (text == nil && textLen != 0) || (offsets == nil && offsetCount != 0) || (dst == nil && capacity != 0) {
		return C.KHMER_INVALID_ARGUMENT
	}

	// Check byte ranges before converting size_t to int or forming slices.
	if textLen > math.MaxUint32 || textLen > math.MaxInt ||
		offsetCount > math.MaxInt/C.sizeof_uint32_t ||
		capacity > math.MaxInt/C.sizeof_khmer_cluster_t {
		return C.KHMER_OVERFLOW
	}

	n, err := engine.LayoutInto(
		unsafe.Slice((*byte)(unsafe.Pointer(text)), int(textLen)),
		unsafe.Slice((*uint32)(unsafe.Pointer(offsets)), int(offsetCount)),
		unsafe.Slice((*engine.Cluster)(unsafe.Pointer(dst)), int(capacity)),
	)
	switch err {
	case nil:
		*required = C.size_t(n)
		return C.KHMER_OK
	case engine.ErrShortBuffer:
		*required = C.size_t(n)
		return C.KHMER_SHORT_BUFFER
	case engine.ErrInvalidUTF8:
		return C.KHMER_INVALID_UTF8
	case engine.ErrInvalidOffsets:
		return C.KHMER_INVALID_OFFSETS
	case engine.ErrOverflow:
		return C.KHMER_OVERFLOW
	default:
		return C.KHMER_INTERNAL
	}
}

func main() {}

//export khmer_fit_v1
func khmer_fit_v1(left, bottom, right, top, width, height, baseline C.int32_t, out *C.khmer_fit_t) C.int32_t {
	if out == nil {
		return C.KHMER_INVALID_ARGUMENT
	}
	base := float64(baseline)
	b := engine.Bounds{Left: float64(left), Bottom: float64(bottom) - base, Right: float64(right), Top: float64(top) - base}
	f := engine.Frame{Width: float64(width), Top: float64(height), Baseline: base, MaxX: 1, MaxY: 1, RigidY: true}
	p, ok := engine.Fit(b, f, 1)
	if !ok {
		return C.KHMER_INVALID_ARGUMENT
	}
	*out = C.khmer_fit_t{sx: C.float(p.ScaleX), sy: C.float(p.Above), dx: C.float(p.OffsetX(0)), dy: C.float(p.Baseline - base*p.Above)}
	return C.KHMER_OK
}
