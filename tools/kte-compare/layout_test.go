package compare

import (
	"testing"
	"unicode/utf8"

	"khmer-font/engine"
)

func TestEngineCorpus(t *testing.T) {
	checkCorpus(t, func(text string) []span {
		// These offsets isolate segmentation from KTE width policy.
		offsets := make([]uint32, utf8.RuneCountInString(text)+1)
		for i := range offsets {
			offsets[i] = uint32(i)
		}
		dst := make([]engine.Cluster, len(offsets)-1)
		n, err := engine.LayoutInto([]byte(text), offsets, dst)
		if err != nil {
			t.Fatal(err)
		}
		var got []span
		for _, c := range dst[:n] {
			got = append(got, span{int(c.ByteStart), int(c.ByteEnd)})
		}
		return got
	})
}
