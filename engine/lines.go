package engine

import "math"

// LineInk gives the maximum distances from a baseline to the upper and
// lower ink edges of one visual line, in device pixels. Include every font.
type LineInk struct {
	Ascent, Descent float64
}

// LineStep returns the minimum integral distance to the next baseline.
// Measure after wrapping, including continuation lines. Use this only where
// the host owns line placement. A fixed grid needs a common step derived
// from the maximum ascent and descent over its supported repertoire.
func LineStep(upper, lower LineInk, minimum, gap float64) (float64, bool) {
	for _, n := range [...]float64{upper.Ascent, upper.Descent, lower.Ascent, lower.Descent, minimum, gap} {
		if !(n >= 0) || math.IsInf(n, 0) {
			return 0, false
		}
	}
	step := math.Max(math.Ceil(minimum), math.Ceil(upper.Descent)+math.Ceil(lower.Ascent)+math.Ceil(gap))
	if minimum == 0 || math.IsInf(step, 0) {
		return 0, false
	}
	return step, true
}
