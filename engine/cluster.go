// Package engine groups Khmer Unicode text and maps it onto a host's existing
// terminal cells. It does not choose widths, rewrite text or load fonts.
package engine

// IsKhmer reports whether r is in the Khmer or Khmer Symbols block.
func IsKhmer(r rune) bool { return r >= 0x1780 && r <= 0x17FF || r >= 0x19E0 && r <= 0x19FF }

// IsMark reports whether r attaches to the preceding Khmer base.
func IsMark(r rune) bool { return r >= 0x17B4 && r <= 0x17D3 || r == 0x17DD }

func isBase(r rune) bool { return r >= 0x1780 && r <= 0x17B3 }

// Only groups starting with a base can grow. Coeng also joins the
// immediately following base, even when the subscript arrives in a later redraw.
func continues(prev, r rune) bool {
	const coeng = 0x17D2
	return IsMark(r) || r == 0x200C || r == 0x200D || prev == coeng && isBase(r)
}

// Next returns the rune count of the first group, or zero for empty text.
// Orphan marks and non-Khmer characters each consume one rune.
func Next(text []rune) int {
	if len(text) == 0 {
		return 0
	}
	if !isBase(text[0]) {
		return 1
	}
	n := 1
	for n < len(text) && continues(text[n-1], text[n]) {
		n++
	}
	return n
}
