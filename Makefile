# GNU Make 3.81+ and a POSIX shell. The default build needs only Go.
.DEFAULT_GOAL := build
GO ?= go
PYTHON ?= python3
GHOSTTY := integrations/ghostty
STYLES ?= bin/fit/styles
REFERENCE ?= bin/fit/spacing
CAPTURES ?= bin/fit/demo4

include mk/build.mk
include mk/test.mk
include mk/ghostty.mk
include mk/demos.mk
include mk/artifacts.mk

.PHONY: help require-corpus

help: ## List available commands
	@awk 'BEGIN {FS=":.*## "} /^[a-z-]+:.*## / {printf "  %-20s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

require-corpus:
	@test -f "$(KTE_CORPUS)" || { echo 'Set KTE_CORPUS to the pinned khmer_corpus.json' >&2; exit 2; }
