package engine

import (
	"math"
	"testing"
)

func TestFitOutlineBlocks(t *testing.T) {
	b := Bounds{-10, -40, 90, 80}
	f := Frame{Width: 140, Bottom: -15, Top: 65, Baseline: 5, MaxX: 1, MaxY: 1}
	p, ok := Fit(b, f, 2)
	if !ok || p.OffsetX(0) != 20 || p.OffsetX(1) != 40 || p.Y(-40) != -15 || p.Y(80) != 65 || p.Y(0) != 5 {
		t.Fatalf("bad block spacing or baseline: %+v", p)
	}
}

func TestFitRaster(t *testing.T) {
	f := Frame{Width: 20, Top: 40, Baseline: 10, MaxX: 1, MaxY: 1, RigidY: true}
	for _, tc := range []struct {
		b            Bounds
		sx, sy, base float64
	}{
		{Bounds{0, -5, 20, 25}, 1, 1, 10},
		{Bounds{-3, -12, 37, 22}, .5, 1, 12},
		{Bounds{2, -5, 12, 34}, 1, 1, 6},
		{Bounds{-5, -30, 15, 50}, 1, .5, 15},
	} {
		p, ok := Fit(tc.b, f, 1)
		if !ok || p.ScaleX != tc.sx || p.Above != tc.sy || p.Below != tc.sy ||
			p.Baseline != tc.base || p.Y(tc.b.Bottom) < 0 || p.Y(tc.b.Top) > f.Top ||
			tc.b.Left*p.ScaleX+p.OffsetX(0) < 0 || tc.b.Right*p.ScaleX+p.OffsetX(0) > f.Width {
			t.Errorf("%+v: %+v", tc, p)
		}
	}
}

func TestFitInvalid(t *testing.T) {
	f := Frame{Width: 20, Top: 40, Baseline: 10, MaxX: 1, MaxY: 1}
	for _, b := range []Bounds{{}, {2, -1, 1, 1}, {0, 1, 2, 1}, {math.NaN(), 0, 1, 1}, {0, 0, 1, math.Inf(1)}} {
		if _, ok := Fit(b, f, 1); ok {
			t.Fatalf("accepted %+v", b)
		}
	}
	if _, ok := Fit(Bounds{0, 0, 1, 1}, f, 0); ok {
		t.Fatal("accepted empty block list")
	}
}
