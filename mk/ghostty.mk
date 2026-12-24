GHOSTTY_ZIG ?= zig

.PHONY: require-host require-apps ghostty-prepare ghostty-build ghostty-smoke ghostty-capture

# Native macOS experiment. Keep baseline and patched worktrees separate.
require-host:
	@test -n "$(HOST)" && test -f "$(HOST)/build.zig" || { echo 'Set HOST to a pinned Ghostty worktree' >&2; exit 2; }

ghostty-prepare: require-host ## Apply the experimental patch to a clean disposable HOST
	$(GHOSTTY)/prepare.sh "$(HOST)"

ghostty-build: require-host ## Build HOST with GHOSTTY_ZIG and Xcode on macOS
	cd "$(HOST)" && "$(GHOSTTY_ZIG)" build -Doptimize=ReleaseFast -Dxcframework-target=native -Demit-macos-app=false -Demit-xcframework=true
	cd "$(HOST)/macos" && xcodebuild -target Ghostty -configuration ReleaseLocal -arch arm64

require-apps:
	@test -f "$(BASE_APP)" && test -x "$(BASE_APP)" && test -f "$(PATCHED_APP)" && test -x "$(PATCHED_APP)" || { echo 'Set BASE_APP and PATCHED_APP to Ghostty executables' >&2; exit 2; }

ghostty-smoke: require-apps ## Compare stock and shared cursor reports
	@mkdir -p bin
	@out=$$(mktemp -d bin/smoke.XXXXXX) && echo "Results in $$out/run" && $(GHOSTTY)/smoke.sh "$(BASE_APP)" "$(PATCHED_APP)" "$$out/run"

ghostty-capture: require-apps require-corpus ## Capture stock and shared windows into a new CAPTURES directory
	@mkdir -p "$$(dirname "$(CAPTURES)")"
	$(PYTHON) -B $(GHOSTTY)/corpus.py "$(BASE_APP)" "$(PATCHED_APP)" "$(KTE_CORPUS)" "$(CAPTURES)"

.PHONY: ghostty-natural
EXTRA_HEIGHT ?= 0
ghostty-natural: require-apps require-corpus ## Compare natural advances with stock at matched EXTRA_HEIGHT percent
	@mkdir -p "$$(dirname "$(CAPTURES)")"
	$(PYTHON) -B $(GHOSTTY)/corpus.py --natural --extra-height "$(EXTRA_HEIGHT)" "$(BASE_APP)" "$(PATCHED_APP)" "$(KTE_CORPUS)" "$(CAPTURES)"

.PHONY: ghostty-rows
REPEATS ?= 3
POINTS ?= 18
STYLE ?= regular
ghostty-rows: require-apps require-corpus ## Check automatic row metrics and repeated full-window captures (Pillow)
	@mkdir -p "$$(dirname "$(CAPTURES)")"
	$(PYTHON) -B $(GHOSTTY)/corpus.py --auto --repeats "$(REPEATS)" --points "$(POINTS)" --style "$(STYLE)" $(if $(FAMILY),--family "$(FAMILY)") "$(BASE_APP)" "$(PATCHED_APP)" "$(KTE_CORPUS)" "$(CAPTURES)"

.PHONY: ghostty-interaction ghostty-horizontal
ghostty-interaction ghostty-horizontal: require-apps require-corpus ## Check cursor stability or all four requested styles at POINTS
	@mkdir -p "$$(dirname "$(CAPTURES)")"
	$(PYTHON) -B $(GHOSTTY)/corpus.py --auto --repeats "$(REPEATS)" --points "$(POINTS)" $(if $(filter ghostty-interaction,$@),--interaction,--matrix) "$(BASE_APP)" "$(PATCHED_APP)" "$(KTE_CORPUS)" "$(CAPTURES)"

.PHONY: ghostty-ink
ghostty-ink: require-apps require-corpus ## Measure sample 6 and its painted neighbour
	@mkdir -p "$$(dirname "$(CAPTURES)")"
	$(PYTHON) -B $(GHOSTTY)/corpus.py --auto --ink --repeats "$(REPEATS)" --points "$(POINTS)" "$(BASE_APP)" "$(PATCHED_APP)" "$(KTE_CORPUS)" "$(CAPTURES)"

.PHONY: ghostty-neighbours
ghostty-neighbours: require-apps require-corpus ## Compare both occupied neighbours for every corpus entry
	@mkdir -p "$$(dirname "$(CAPTURES)")"
	$(PYTHON) -B $(GHOSTTY)/corpus.py --auto --neighbours --repeats "$(REPEATS)" --points "$(POINTS)" "$(BASE_APP)" "$(PATCHED_APP)" "$(KTE_CORPUS)" "$(CAPTURES)"

.PHONY: ghostty-background
BACKGROUND_ROOT ?= bin/live/background
ghostty-background: ## Check 12 macOS redraw captures behind the desktop with dedicated test apps
	@mkdir -p bin/live
	@out=$$(mktemp -d bin/live/background.XXXXXX) && echo "Results in $$out/run" && \
	$(PYTHON) -B $(GHOSTTY)/background_check.py \
	  "$(abspath $(BACKGROUND_ROOT))/stock/Ghostty.app/Contents/MacOS/ghostty" \
	  "$(abspath $(BACKGROUND_ROOT))/full/Ghostty.app/Contents/MacOS/ghostty" "$$out/run"

.PHONY: ghostty-dynamic
DYNAMIC_ROOT ?= bin/live
ghostty-dynamic: ## Measure scrolling, edits and unchanged callbacks behind the macOS desktop
	@mkdir -p bin/live
	@out=$$(mktemp -d bin/live/dynamic.XXXXXX) && echo "Results in $$out/run" && \
	$(PYTHON) -B $(GHOSTTY)/dynamic.py "$(DYNAMIC_ROOT)" "$$out/run" 10 && \
	$(PYTHON) -B $(GHOSTTY)/dynamic_report.py "$$out/run" > "$$out/summary.json" && \
	echo "Background diagnostics in $$out/summary.json"

.PHONY: ghostty-scroll
ghostty-scroll: ## Interleave background ASCII scrolls at default and matched grid heights
	@mkdir -p bin/live
	@set -e; out=$$(mktemp -d bin/live/scroll.XXXXXX); echo "Results in $$out"; \
	$(PYTHON) -B $(GHOSTTY)/scroll.py "$(DYNAMIC_ROOT)" "$$out/default"; \
	$(PYTHON) -B $(GHOSTTY)/scroll_report.py "$$out/default"; \
	$(PYTHON) -B $(GHOSTTY)/scroll.py "$(DYNAMIC_ROOT)" "$$out/tall" --match-height; \
	$(PYTHON) -B $(GHOSTTY)/scroll_report.py "$$out/tall"
