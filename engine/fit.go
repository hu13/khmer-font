package engine

import "math"

// Bounds describes one shaped group, with Y increasing upwards from the baseline.
// Use the same units for the bounds and the frame.
type Bounds struct{ Left, Bottom, Right, Top float64 }

// Frame is the available space. Baseline is measured in the frame's Y coordinates.
// RigidY keeps a single vertical scale for already rasterized groups.
type Frame struct {
	Width, Bottom, Top, Baseline float64
	MaxX, MaxY                   float64
	RigidY                       bool
}

// Placement transforms a group without changing its allocated columns.
type Placement struct {
	ScaleX, Above, Below, Baseline float64
	left, gap, shift               float64
}

// OffsetX returns the translation for a zero-based block in left-to-right order.
// Pass one block to Fit for a group whose internal spacing must stay intact.
func (p Placement) OffsetX(block int) float64 {
	return p.shift + p.gap/2 + float64(block)*p.gap - p.left*p.ScaleX
}

// Y preserves the baseline while fitting ascenders and descenders.
func (p Placement) Y(y float64) float64 {
	if y > 0 {
		return y*p.Above + p.Baseline
	}
	return y*p.Below + p.Baseline
}

// Fit computes the CLI's block spacing and baseline-relative outline fit.
// RigidY instead moves the baseline the minimum distance needed to fit the
// full group at its largest permitted vertical scale. No font or text is retained.
func Fit(b Bounds, f Frame, blocks int) (Placement, bool) {
	for _, v := range [...]float64{b.Left, b.Right, b.Top, b.Bottom, f.Width, f.Top, f.Bottom, f.Baseline, f.MaxX, f.MaxY} {
		if math.IsNaN(v) || math.IsInf(v, 0) {
			return Placement{}, false
		}
	}
	w, h := b.Right-b.Left, b.Top-b.Bottom
	if blocks < 1 || w <= 0 || h <= 0 || f.Width <= 0 || f.Top <= f.Bottom || f.MaxX <= 0 || f.MaxY <= 0 || f.Baseline < f.Bottom || f.Baseline > f.Top {
		return Placement{}, false
	}
	sx := math.Min(f.Width/w, f.MaxX)
	p := Placement{ScaleX: sx, Above: f.MaxY, Below: f.MaxY, Baseline: f.Baseline, left: b.Left, gap: (f.Width - w*sx) / float64(blocks)}
	if f.RigidY {
		// A single raster group has a host-provided origin. Preserve it
		// unless an edge overflows, then translate only as far as necessary.
		if blocks == 1 {
			p.left, p.gap = 0, 0
			p.shift = max(-b.Left*sx, min(0, f.Width-b.Right*sx))
		}
		p.Above = math.Min(f.MaxY, (f.Top-f.Bottom)/h)
		p.Below = p.Above
		p.Baseline = math.Max(f.Bottom-b.Bottom*p.Above, math.Min(f.Baseline, f.Top-b.Top*p.Above))
	} else {
		if b.Top*p.Above > f.Top-f.Baseline {
			p.Above = (f.Top - f.Baseline) / b.Top
		}
		if b.Bottom*p.Below < f.Bottom-f.Baseline {
			p.Below = (f.Bottom - f.Baseline) / b.Bottom
		}
	}
	if !(sx > 0 && p.Above > 0 && p.Below > 0) || math.IsNaN(p.OffsetX(0)) || math.IsInf(p.OffsetX(0), 0) || math.IsInf(p.Baseline, 0) {
		return Placement{}, false
	}
	return p, true
}
