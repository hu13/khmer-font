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

func TestRasterMovesOnlyForOverflow(t *testing.T) {
	f := Frame{Width: 44, Top: 48, Baseline: 10, MaxX: 1, MaxY: 1, RigidY: true}
	for _, c := range []struct{ left, right, want float64 }{{0, 25, 0}, {2, 12, 0}, {-4, 25, 4}, {25, 48, -4}} {
		p, ok := Fit(Bounds{c.left, -5, c.right, 20}, f, 1)
		if !ok || p.OffsetX(0) != c.want {
			t.Errorf("[%v,%v] got dx=%v want %v", c.left, c.right, p.OffsetX(0), c.want)
		}
	}
}

func BenchmarkLineStep(b *testing.B) {
	b.ReportAllocs()
	for b.Loop() {
		LineStep(LineInk{35, 30}, LineInk{36, 15}, 48, 10)
	}
}

func BenchmarkRasterFit(b *testing.B) {
	b.ReportAllocs()
	for b.Loop() {
		Fit(Bounds{2, -8, 38, 20}, Frame{44, 0, 48, 10, 1, 1, true}, 1)
	}
}
