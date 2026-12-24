package placement

import (
	"khmer-font/engine"
	"testing"
)

func TestSourceGeometry(t *testing.T) {
	text := []byte("Aក្រB")
	offsets := []uint32{0, 1, 1, 2, 3, 4}
	var sources [5]engine.Cluster
	if !SourcesInto(text, offsets, sources[:]) {
		t.Fatal("mapping")
	}
	glyphs := []Glyph{{7, 0, 3}, {0, 12, 0}, {10, 22, 1}, {12, 0, 3}, {45, 10, 4}}
	for _, i := range []int{0, 2, 3} {
		span := sources[glyphs[i].Source]
		if span.ByteStart != 1 || span.ByteEnd != 10 || span.CellStart != 1 || span.CellEnd != 3 || string(text[span.ByteStart:span.ByteEnd]) != "ក្រ" {
			t.Fatal(span)
		}
	}
	for _, cell := range []uint32{1, 2} {
		dst := [3]uint32{77, 77, 77}
		if GlyphsAt(sources[:], glyphs, cell, dst[:2]) != 3 || dst[0] != 77 {
			t.Fatal("short output")
		}
		if GlyphsAt(sources[:], glyphs, cell, dst[:]) != 3 || dst != [3]uint32{0, 2, 3} {
			t.Fatal(dst)
		}
	}
	var out [3]uint32
	if GlyphsAt(sources[:], glyphs, 3, out[:]) != 1 || out[0] != 4 || GlyphsAt(sources[:], glyphs, 4, out[:]) != 0 {
		t.Fatal("exclusive end")
	}
	glyphs[4].Source = 5
	if GlyphsAt(sources[:], glyphs, 1, out[:]) != -1 || out[0] != 4 {
		t.Fatal("invalid source")
	}
	if SourcesInto(text, offsets, sources[:4]) || SourcesInto(text, []uint32{0, 1, 1, 2, 3, 2}, sources[:]) {
		t.Fatal("invalid map")
	}
	if !SourcesInto([]byte("កិ"), []uint32{2, 2, 2}, sources[:]) || GlyphsAt(sources[:2], []Glyph{{Source: 1}}, 2, out[:]) != 0 {
		t.Fatal("zero-width group claimed a cell")
	}
}

func BenchmarkGeometry(b *testing.B) {
	text := []byte("Aក្រB")
	offsets := []uint32{0, 1, 1, 2, 3, 4}
	var sources [5]engine.Cluster
	var out [3]uint32
	glyphs := []Glyph{{Source: 3}, {Source: 0}, {Source: 1}, {Source: 3}}
	for b.Loop() {
		if !SourcesInto(text, offsets, sources[:]) || GlyphsAt(sources[:], glyphs, 1, out[:]) != 3 {
			b.Fatal("geometry")
		}
	}
}
