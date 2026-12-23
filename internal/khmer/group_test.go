package khmer

import (
	"encoding/json"
	"os"
	"testing"
	"unicode/utf8"
)

// Verify the CLI rune-count API against the same byte boundaries as the renderer.
func TestGroupBoundaries(t *testing.T) {
	data, err := os.ReadFile("../../tests/fixtures/layout.json")
	if err != nil {
		t.Fatal(err)
	}
	var fixtures []struct {
		ID, Text string
		Clusters [][4]uint32
	}
	if err := json.Unmarshal(data, &fixtures); err != nil {
		t.Fatal(err)
	}
	for _, f := range fixtures {
		t.Run(f.ID, func(t *testing.T) {
			chars := []rune(f.Text)
			var pos uint32
			n := 0
			for len(chars) > 0 {
				size := Next(chars)
				if size < 1 || size > len(chars) {
					t.Fatalf("invalid group length %d", size)
				}
				end := pos
				for _, r := range chars[:size] {
					end += uint32(utf8.RuneLen(r))
				}
				if Is(chars[0]) {
					if n >= len(f.Clusters) || pos != f.Clusters[n][0] || end != f.Clusters[n][1] {
						t.Fatalf("unexpected group %d at bytes [%d,%d)", n, pos, end)
					}
					n++
				}
				chars = chars[size:]
				pos = end
			}
			if n != len(f.Clusters) {
				t.Fatalf("got %d groups, want %d", n, len(f.Clusters))
			}
		})
	}
}
