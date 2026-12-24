FUZZTIME ?= 30s
BENCHTIME ?= 1s
COUNT ?= 3

.PHONY: test test-engine vet fmt-check check race native verify bench fuzz corpus

test: ## Run all Go tests without cached results
	$(GO) test -count=1 ./...

test-engine: ## Test the engine and screen model without cgo
	CGO_ENABLED=0 $(GO) test -count=1 ./engine ./internal/placement ./internal/khmer ./internal/screen

vet: ## Check Go packages
	$(GO) vet ./...

fmt-check: ## Report unformatted Go source without editing it
	@files=$$(gofmt -l .) || exit 1; test -z "$$files" || { echo "$$files"; exit 1; }

check: fmt-check vet test ## Run routine Go checks

race: ## Check the engine and CLI font builder for races
	$(GO) test -race -count=1 ./engine ./internal/placement ./internal/cells

native: ## Test the C ABI and Zig consumers with Zig 0.16
	zig fmt --check bindings/zig tests/zig
	tools/check-native.sh

verify: check test-engine race native ## Run Go and native checks

bench: ## Benchmark Go layout with allocation counts (COUNT and BENCHTIME)
	$(GO) test ./engine ./internal/placement -run '^$$' -bench . -benchmem -count=$(COUNT) -benchtime=$(BENCHTIME)

fuzz: ## Fuzz the layout API for FUZZTIME (default 30s)
	$(GO) test ./engine -run '^$$' -fuzz '^FuzzLayoutInto$$' -fuzztime=$(FUZZTIME)

corpus: require-corpus ## Check segmentation against KTE_CORPUS
	KTE_CORPUS="$$(cd "$$(dirname "$(KTE_CORPUS)")" && pwd)/$$(basename "$(KTE_CORPUS)")" $(GO) test -v -count=1 ./tools/kte-compare

.PHONY: bench-native
bench-native: ## Compare complete Zig placement with batched C/Go placement
	@mkdir -p bin/placement
	CGO_ENABLED=1 $(GO) build -buildmode=c-archive -o bin/placement/libkhmer.a ./ffi/go
	zig translate-c -lc include/khmer.h >bin/placement/khmer_c.zig
	zig run -O ReleaseFast -lc bin/placement/libkhmer.a --dep khmer-c -Mroot=bindings/zig/native_bench.zig -Mkhmer-c=bin/placement/khmer_c.zig
	zig run -O ReleaseFast -lc bindings/zig/ink_bench.zig
	zig run -O ReleaseFast -lc bindings/zig/overflow_bench.zig

.PHONY: test-headless
test-headless: verify ## Run Go, native and Ghostty harness tests without opening any windows
	$(PYTHON) -B -m unittest discover -s $(GHOSTTY)
