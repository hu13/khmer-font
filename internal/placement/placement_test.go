package placement

import (
	"encoding/json"
	"math"
	"os"
	"slices"
	"testing"
)

type run struct {
	Fits      bool
	Name      string
	Points    []Scalar
	Positions []struct{ X float64 }
	Advances  []struct{ Width float64 }
	Indices   []uint32
	Cols      uint16
	Cell      float64
	Side      Padding
	Expected  []float64
}

func (r run) glyphs() []Glyph {
	gs := make([]Glyph, len(r.Indices))
	for i, index := range r.Indices {
		gs[i] = Glyph{r.Positions[i].X, r.Advances[i].Width, index}
	}
	return gs
}

type fixtures struct {
	Runs []run
	Rows []struct {
		Height, Baseline    uint32
		Ascent, Descent, Em float64
		Expected            *[2]uint32
	}
	Padding []struct {
		Start, End     uint16
		Side, Expected Padding
		Cursor         *uint16
		Selection      *[2]uint16
	}
	Anchors []struct {
		Text              string
		Offsets, Expected []uint32
	}
}

func load(t testing.TB) fixtures {
	t.Helper()
	data, err := os.ReadFile("../../tests/fixtures/placement.json")
	if err != nil {
		t.Fatal(err)
	}
	var f fixtures
	if err = json.Unmarshal(data, &f); err != nil {
		t.Fatal(err)
	}
	return f
}

func TestReference(t *testing.T) {
	f := load(t)
	for _, r := range f.Runs {
		t.Run(r.Name, func(t *testing.T) {
			gs := r.glyphs()
			if FitsRun(gs, r.Cell, r.Cols) != r.Fits {
				t.Fatal("natural fit mismatch")
			}
			dst := make([]float64, len(gs)+1)
			for i := range dst {
				dst[i] = -999
			}
			want := slices.Clone(dst)
			if r.Expected != nil && len(r.Expected) != len(gs) {
				t.Fatal("invalid fixture")
			}
			copy(want, r.Expected)
			ok := PlaceInto(r.Points, gs, r.Cell, r.Cols, r.Side, dst)
			if ok != (r.Expected != nil) || !slices.Equal(dst, want) {
				t.Fatalf("placed %v, got %v want %v", ok, dst, want)
			}
		})
	}
	for _, r := range f.Rows {
		top, bottom, ok := RowPadding(r.Height, r.Baseline, r.Ascent, r.Descent, r.Em)
		if ok != (r.Expected != nil) || ok && [2]uint32{top, bottom} != *r.Expected {
			t.Errorf("row %+v got %d %d %t", r, top, bottom, ok)
		}
	}
	for _, p := range f.Padding {
		if got := AvailablePadding(p.Start, p.End, p.Side, p.Cursor, p.Selection); got != p.Expected {
			t.Errorf("padding %+v got %d", p, got)
		}
	}
	for _, a := range f.Anchors {
		dst := make([]Scalar, len(a.Expected))
		orig := slices.Clone(a.Offsets)
		if !MapInto([]byte(a.Text), a.Offsets, dst) || !slices.Equal(orig, a.Offsets) {
			t.Fatalf("mapping %+v", a)
		}
		for i, cp := range []rune(a.Text) {
			if dst[i] != (Scalar{uint32(cp), a.Expected[i]}) {
				t.Errorf("anchor %s[%d] got %+v", a.Text, i, dst[i])
			}
		}
	}
}

func TestFallback(t *testing.T) {
	points := []Scalar{{'ក', 0}}
	gs := []Glyph{{0, 12, 0}, {12, 0, 0}}
	dst := [2]float64{77, 88}
	if PlaceInto(points, gs, 22, 1, None, dst[:1]) || PlaceInto(make([]Scalar, 257), gs, 22, 1, None, dst[:]) || PlaceInto(points, gs, 22, 2000, None, dst[:]) {
		t.Fatal("accepted unsupported size")
	}
	for _, v := range []float64{-1, math.NaN(), math.Inf(1)} {
		gs[1].Advance = v
		if PlaceInto(points, gs, 22, 1, None, dst[:]) {
			t.Fatal("accepted invalid advance")
		}
		if _, _, ok := RowPadding(48, 12, v, 28, 36); ok {
			t.Fatal("accepted invalid ascent")
		}
	}
	if dst != [2]float64{77, 88} {
		t.Fatal("partial placement")
	}
	if MapInto([]byte("កខ"), []uint32{0, 1, 2}, points) || MapInto([]byte("ក"), []uint32{1, 0}, points) || MapInto([]byte{255}, []uint32{0, 1}, points) || points[0] != (Scalar{'ក', 0}) {
		t.Fatal("invalid map changed anchors")
	}
	if !PlaceInto(points, make([]Glyph, 257), 22, 1, None, make([]float64, 257)) {
		t.Fatal("scalar limit applied to glyphs")
	}
}

func TestNoAllocations(t *testing.T) {
	r := load(t).Runs[0]
	gs := r.glyphs()
	dst := make([]float64, len(gs))
	var mapped [3]Scalar
	if n := testing.AllocsPerRun(1000, func() {
		if !MapInto([]byte("ក្រ"), []uint32{0, 0, 1, 2}, mapped[:]) {
			t.Fatal("map")
		}
		side := AvailablePadding(3, 13, Before, nil, nil)
		if !PlaceInto(r.Points, gs, r.Cell, r.Cols, side, dst) {
			t.Fatal("place")
		}
		if _, _, ok := RowPadding(48, 12, 38, 28, 36); !ok {
			t.Fatal("row")
		}
	}); n != 0 {
		t.Fatalf("%v allocations/run", n)
	}
}

func BenchmarkPlacement(b *testing.B) {
	f := load(b)
	b.Run("dense256", func(b *testing.B) {
		var points [MaxScalars]Scalar
		var gs [MaxScalars]Glyph
		var dst [MaxScalars]float64
		for i := range points {
			points[i] = Scalar{'ក', uint32(i)}
			gs[i] = Glyph{float64(i * 22), 22, uint32(i)}
		}
		for b.Loop() {
			PlaceInto(points[:], gs[:], 22, 256, None, dst[:])
		}
	})
	b.Run("fit", func(b *testing.B) {
		gs := f.Runs[0].glyphs()
		for b.Loop() {
			FitsRun(gs, 22, 10)
		}
	})
	for _, r := range f.Runs {
		b.Run(r.Name, func(b *testing.B) {
			gs := r.glyphs()
			dst := make([]float64, len(gs))
			for b.Loop() {
				PlaceInto(r.Points, gs, r.Cell, r.Cols, r.Side, dst)
			}
		})
	}
	b.Run("anchors", func(b *testing.B) {
		var dst [MaxScalars]Scalar
		a := f.Anchors[0]
		text := []byte(a.Text)
		for b.Loop() {
			MapInto(text, a.Offsets, dst[:])
		}
	})
	b.Run("padding", func(b *testing.B) {
		p := f.Padding[0]
		for b.Loop() {
			AvailablePadding(p.Start, p.End, p.Side, p.Cursor, p.Selection)
		}
	})
	b.Run("row", func(b *testing.B) {
		for b.Loop() {
			RowPadding(48, 12, 38, 28, 36)
		}
	})
}

func TestContainedAdvanceLimit(t *testing.T) {
	points := []Scalar{{'ស', 0}, {'ល', 5}, {'ិ', 5}}
	glyphs := []Glyph{{0, 108, 0}, {108, 37, 1}, {120, 0, 2}}
	dst := []float64{-1, -1, -1}
	if !PlaceInto(points, glyphs, 22, 6, Contained, dst) || !slices.Equal(dst, []float64{0, 108, 120}) {
		t.Fatalf("expected intact origins below the advance limit, got %v", dst)
	}
	glyphs[1].Advance++
	if PlaceInto(points, glyphs, 22, 6, Contained, dst) || !slices.Equal(dst, []float64{0, 108, 120}) {
		t.Fatalf("expected whole-run rejection without writes, got %v", dst)
	}
}
