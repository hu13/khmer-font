MARP ?= npx --yes @marp-team/marp-cli@4.5.1

.PHONY: pdf marp artifacts

pdf: ## Compile the Markdown slides with Marp and a local browser
	@mkdir -p bin/deck
	$(MARP) presentation.md --pdf --allow-local-files -o bin/deck/presentation.pdf

marp: ## Compile all Marp Markdown decks to PDFs under bin/deck
	$(PYTHON) -B tools/marp_decks.py $(MARP)

artifacts: pdf ## Bundle existing offline demos and the presentation for sharing
	$(PYTHON) -B tools/demo_bundle.py "$(STYLES)/styles.html" "$(REFERENCE)/four-way.html"
