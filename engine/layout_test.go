package engine

import (
	"encoding/json"
	"fmt"
	"os"
	"slices"
	"strings"
	"testing"
	"unicode/utf8"
)

// Each JSON record is [byteStart, byteEnd, cellStart, cellEnd], with exclusive ends.
func TestLayoutFixtures(t *testing.T) {
	data, err := os.ReadFile("../tests/fixtures/layout.json")
	if err != nil {
		t.Fatal(err)
	}
	var cases []struct {
		ID, Text string
		Offsets  []uint32
		Clusters [][4]uint32
	}
	if err := json.Unmarshal(data, &cases); err != nil {
		t.Fatal(err)
	}
	if len(cases) == 0 {
		t.Fatal("empty corpus")
	}
	for _, c := range cases {
		t.Run(c.ID, func(t *testing.T) {
			t.Parallel()
			text := []byte(c.Text)
			n, err := LayoutInto(text, c.Offsets, nil)
			if n != len(c.Clusters) || n > 0 && err != ErrShortBuffer || n == 0 && err != nil {
				t.Fatalf("sizing returned (%d,%v), want %d records", n, err, len(c.Clusters))
			}
			dst := make([]Cluster, n+1)
			sentinel := Cluster{1, 2, 3, 4}
			dst[n] = sentinel
			got, err := LayoutInto(text, c.Offsets, dst)
			if err != nil || got != n {
				t.Fatalf("layout returned (%d,%v), want (%d,nil)", got, err, n)
			}
			for i, r := range c.Clusters {
				want := Cluster{r[0], r[1], r[2], r[3]}
				if dst[i] != want {
					t.Errorf("record %d: got %+v, want %+v", i, dst[i], want)
				}
			}
			if dst[n] != sentinel || string(text) != c.Text {
				t.Fatal("unexpected overwrite")
			}
		})
	}
}

func TestLayoutErrorsLeaveOutputUntouched(t *testing.T) {
	for _, tc := range []struct {
		name, text string
		offsets    []uint32
		count      int
		err        error
	}{
		{"empty without end", "", nil, 0, ErrInvalidOffsets},
		{"too few", "កក", []uint32{2, 3}, 0, ErrInvalidOffsets},
		{"too many", "ក", []uint32{2, 3, 4}, 0, ErrInvalidOffsets},
		{"decreasing", "កកក", []uint32{1, 2, 3, 1}, 0, ErrInvalidOffsets},
		{"truncated", "កក\xe1\x80", []uint32{1, 2, 3, 4}, 0, ErrInvalidUTF8},
		{"short", "កកក", []uint32{1, 2, 3, 4}, 3, ErrShortBuffer},
	} {
		t.Run(tc.name, func(t *testing.T) {
			saved := Cluster{1, 2, 3, 4}
			dst := []Cluster{saved}
			n, err := LayoutInto([]byte(tc.text), tc.offsets, dst)
			if n != tc.count || err != tc.err || dst[0] != saved {
				t.Fatalf("got (%d,%v), dst=%v", n, err, dst)
			}
		})
	}
}

func TestLongGroup(t *testing.T) {
	text := []byte("ក" + strings.Repeat("ិ", 65536))
	offsets := make([]uint32, utf8.RuneCount(text)+1)
	offsets[len(offsets)-1] = 1
	var dst [1]Cluster
	if n, err := LayoutInto(text, offsets, dst[:]); err != nil || n != 1 || dst[0] != (Cluster{0, uint32(len(text)), 0, 1}) {
		t.Fatalf("got (%d,%v), dst=%v", n, err, dst)
	}
}

// Compare the UTF-8 scanner with the rune-based CLI grouping path.
func FuzzLayoutInto(f *testing.F) {
	f.Add("Aក្រB", []byte{0, 1, 1, 2, 3, 4}, uint8(1))
	f.Add("ក\u200d្រ", []byte{0, 0, 0, 1, 2}, uint8(0))
	f.Add("ក\xff", []byte{0, 1, 2}, uint8(2))
	f.Add("កក", []byte{0, 1, 0}, uint8(2))
	f.Add("ក\u17d2", []byte{0}, uint8(1))
	f.Fuzz(func(t *testing.T, text string, cells []byte, capacity uint8) {
		offsets := make([]uint32, len(cells))
		for i, v := range cells {
			offsets[i] = uint32(v)
		}
		dst := make([]Cluster, capacity)
		for i := range dst {
			dst[i] = Cluster{1, 2, 3, 4}
		}
		saved := slices.Clone(dst)
		n, err := LayoutInto([]byte(text), offsets, dst)
		if err != nil && !slices.Equal(dst, saved) {
			t.Fatal("output changed on error")
		}
		if !utf8.ValidString(text) || len(offsets) != utf8.RuneCountInString(text)+1 || !slices.IsSorted(offsets) {
			if n != 0 || (err != ErrInvalidUTF8 && err != ErrInvalidOffsets) {
				t.Fatalf("bad input returned (%d,%v)", n, err)
			}
			return
		}
		var want []Cluster
		runes := []rune(text)
		var pos uint32
		for i := 0; i < len(runes); {
			end := i + Next(runes[i:])
			next := pos + uint32(len(string(runes[i:end])))
			if IsKhmer(runes[i]) {
				want = append(want, Cluster{pos, next, offsets[i], offsets[end]})
			}
			i, pos = end, next
		}
		if len(want) > len(dst) {
			if err != ErrShortBuffer || n != len(want) {
				t.Fatalf("wrong sizing result (%d,%v)", n, err)
			}
			return
		}
		if err != nil || n != len(want) || !slices.Equal(dst[:n], want) {
			t.Fatalf("layout returned (%d,%v), want %v", n, err, want)
		}
	})
}

func BenchmarkLayoutInto(b *testing.B) {
	for _, cols := range []int{80, 120, 160} {
		for _, row := range []struct {
			name, unit string
			starts     []uint32
			width      int
		}{
			{"ascii", "a", []uint32{0}, 1},
			{"mixed", "Aក្រB", []uint32{0, 1, 1, 2, 3}, 4},
			{"dense", "ក្រ", []uint32{0, 0, 1}, 2},
		} {
			b.Run(fmt.Sprintf("%s/%d", row.name, cols), func(b *testing.B) {
				text := []byte(strings.Repeat(row.unit, cols/row.width))
				var offsets []uint32
				for x := 0; x < cols; x += row.width {
					for _, col := range row.starts {
						offsets = append(offsets, uint32(x)+col)
					}
				}
				offsets = append(offsets, uint32(cols))
				dst := make([]Cluster, cols)
				b.ReportAllocs()
				b.SetBytes(int64(len(text)))
				for b.Loop() {
					if _, err := LayoutInto(text, offsets, dst); err != nil {
						b.Fatal(err)
					}
				}
			})
		}
	}
}
