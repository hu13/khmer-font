package engine

import (
	"errors"
	"math"
	"unicode/utf8"
)

var (
	ErrInvalidUTF8    = errors.New("engine: invalid UTF-8")
	ErrInvalidOffsets = errors.New("engine: expected one nondecreasing column per scalar plus an end column")
	ErrShortBuffer    = errors.New("engine: insufficient cluster storage")
	ErrOverflow       = errors.New("engine: byte range exceeds uint32")
)

// Cluster maps a half-open byte range in the input to a half-open range
// of host columns. A zero-width cluster has equal CellStart and CellEnd.
type Cluster struct {
	ByteStart, ByteEnd uint32
	CellStart, CellEnd uint32
}

// LayoutInto writes only Khmer groups in source order, without retaining the
// caller's storage. offsets contains a starting column per Unicode scalar and
// an exclusive end column. Repeated columns are allowed, including for marks.
//
// If len(dst) is too small, LayoutInto returns the required count and
// ErrShortBuffer. Other errors return zero. All errors leave dst untouched.
func LayoutInto(text []byte, offsets []uint32, dst []Cluster) (int, error) {
	if uint64(len(text)) > math.MaxUint32 {
		return 0, ErrOverflow
	}
	// Count before writing so even a late input error leaves dst unchanged.
	n, err := scan(text, offsets, nil)
	if err != nil {
		return 0, err
	}
	if n > len(dst) {
		return n, ErrShortBuffer
	}
	if n == 0 {
		return 0, nil
	}
	return scan(text, offsets, dst)
}

// scan counts groups with a nil destination, or writes to a pre-sized buffer.
// Keep byte and scalar positions separate without allocating a []rune.
func scan(text []byte, offsets []uint32, dst []Cluster) (int, error) {
	var prev rune
	var anchored bool
	scalar, n := 0, 0
	for pos := 0; pos < len(text); {
		r, size := utf8.DecodeRune(text[pos:])
		if r == utf8.RuneError && size == 1 {
			return 0, ErrInvalidUTF8
		}
		if scalar+1 >= len(offsets) || offsets[scalar+1] < offsets[scalar] {
			return 0, ErrInvalidOffsets
		}
		if anchored && continues(prev, r) {
			if dst != nil {
				dst[n-1].ByteEnd = uint32(pos + size)
				dst[n-1].CellEnd = offsets[scalar+1]
			}
		} else {
			anchored = isBase(r)
			if IsKhmer(r) {
				if dst != nil {
					dst[n] = Cluster{uint32(pos), uint32(pos + size), offsets[scalar], offsets[scalar+1]}
				}
				n++
			}
		}
		prev = r
		pos += size
		scalar++
	}
	if scalar+1 != len(offsets) {
		return 0, ErrInvalidOffsets
	}
	return n, nil
}
