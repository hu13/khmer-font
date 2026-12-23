// Package compare runs an opt-in reference check without adding a KTE dependency.
package compare

import (
	"encoding/json"
	"os"
	"slices"
	"strings"
	"testing"
	"unicode"
	"unicode/utf8"

	"khmer-font/internal/khmer"
)

type fixture struct {
	ID, Text string
	Expected struct{ Clusters []string }
}

func corpus(t testing.TB) []fixture {
	t.Helper()
	path := os.Getenv("KTE_CORPUS")
	if path == "" {
		t.Skip("set KTE_CORPUS to the pinned khmer_corpus.json")
	}
	data, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}
	var cases []fixture
	if !utf8.Valid(data) {
		t.Fatal("invalid UTF-8 corpus")
	}
	if err := json.Unmarshal(data, &cases); err != nil {
		t.Fatal(err)
	}
	if len(cases) == 0 {
		t.Fatal("empty corpus")
	}
	return cases
}

type span struct{ start, end int }

// Compare only Khmer groups. For example, a Latin combining mark may be
// a separate group in the CLI, but must not shift subsequent Khmer offsets.
func checkCorpus(t *testing.T, segment func(string) []span) {
	t.Helper()
	cases := corpus(t)
	total, bytes := 0, 0
	for _, c := range cases {
		if c.ID == "" || strings.Join(c.Expected.Clusters, "") != c.Text {
			t.Fatalf("%q: corpus does not preserve source text", c.ID)
		}
		var want []span
		start := 0
		for _, cluster := range c.Expected.Clusters {
			if cluster == "" {
				t.Fatalf("%s: empty cluster", c.ID)
			}
			// Classify reference spans independently of the Go implementation.
			if strings.ContainsFunc(cluster, func(r rune) bool { return unicode.Is(unicode.Khmer, r) }) {
				want = append(want, span{start, start + len(cluster)})
			}
			start += len(cluster)
		}
		got := segment(c.Text)
		if !slices.Equal(got, want) {
			t.Errorf("%s: Go %v KTE %v", c.ID, got, want)
		}
		total += len(want)
		bytes += len(c.Text)
	}
	if total == 0 {
		t.Fatal("no Khmer groups")
	}
	t.Logf("%d cases, %d UTF-8 bytes, %d Khmer groups", len(cases), bytes, total)
}

func TestCorpus(t *testing.T) {
	checkCorpus(t, func(text string) []span {
		var got []span
		runes := []rune(text)
		start := 0
		for len(runes) > 0 {
			n := khmer.Next(runes)
			if n <= 0 || n > len(runes) {
				t.Fatalf("invalid group size %d", n)
			}
			group := string(runes[:n])
			if strings.ContainsFunc(group, khmer.Is) {
				got = append(got, span{start, start + len(group)})
			}
			start += len(group)
			runes = runes[n:]
		}
		return got
	})
}

func BenchmarkLegacy(b *testing.B) {
	cases := corpus(b)
	b.ReportAllocs()
	for b.Loop() {
		count := 0
		for _, c := range cases {
			for text := []rune(c.Text); len(text) > 0; {
				text = text[khmer.Next(text):]
				count++
			}
		}
		if count == 0 {
			b.Fatal("no groups")
		}
	}
}
