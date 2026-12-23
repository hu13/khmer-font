.PHONY: build all archive clean

build: ## Build the standalone CLI (default)
	@mkdir -p bin
	$(GO) build -trimpath -o bin/khmer-font ./cmd/khmer-font

all: build archive ## Build the CLI and native archive

archive: ## Build the Go static library for C and Zig
	@mkdir -p bin
	CGO_ENABLED=1 $(GO) build -buildmode=c-archive -o bin/libkhmer.a ./ffi/go
	cp include/khmer.h bin/khmer.h

clean: ## Remove compiled outputs while preserving captures and demo evidence
	rm -f bin/khmer-font bin/libkhmer.a bin/libkhmer.h bin/khmer.h bin/deck/presentation.pdf bin/khmer-rendering.zip
