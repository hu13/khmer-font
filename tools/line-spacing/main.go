// Command line-spacing feeds measured reference lines to the shared Go engine.
package main

import (
	"encoding/json"
	"khmer-font/engine"
	"log"
	"os"
)

type request struct {
	Pages        [][]engine.LineInk
	Minimum, Gap float64
}

func main() {
	var input request
	if err := json.NewDecoder(os.Stdin).Decode(&input); err != nil {
		log.Fatal(err)
	}
	var maximum engine.LineInk
	steps := make([][]float64, len(input.Pages))
	for i, page := range input.Pages {
		steps[i] = make([]float64, len(page))
		for j, line := range page {
			maximum.Ascent = max(maximum.Ascent, line.Ascent)
			maximum.Descent = max(maximum.Descent, line.Descent)
			prev := line
			if j > 0 {
				prev = page[j-1]
			}
			step, ok := engine.LineStep(prev, line, input.Minimum, input.Gap)
			if !ok {
				log.Fatal("invalid metrics")
			}
			if j > 0 {
				steps[i][j] = step
			}
		}
	}
	fixed, ok := engine.LineStep(maximum, maximum, input.Minimum, input.Gap)
	if !ok {
		log.Fatal("invalid grid")
	}
	if err := json.NewEncoder(os.Stdout).Encode(map[string]any{"steps": steps, "fixed": fixed}); err != nil {
		log.Fatal(err)
	}
}
