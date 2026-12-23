package engine

import (
	"math"
	"testing"
)

func TestLineStep(t *testing.T) {
	a, b := LineInk{27, 18.1}, LineInk{38.3, 4}
	for _, c := range []struct {
		upper, lower LineInk
		want         float64
	}{
		{a, b, 66}, {b, a, 48}, {LineInk{}, LineInk{}, 48},
	} {
		step, ok := LineStep(c.upper, c.lower, 48, 8)
		if !ok || step != c.want {
			t.Errorf("%+v got %v, %t", c, step, ok)
		}
	}
	for _, bad := range []float64{-1, math.NaN(), math.Inf(1)} {
		if _, ok := LineStep(LineInk{Descent: bad}, b, 48, 8); ok {
			t.Error("accepted invalid metrics")
		}
	}
}
