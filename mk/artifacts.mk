MARP ?= npx --yes @marp-team/marp-cli@4.5.1

.PHONY: pdf artifacts

pdf: ## Compile the Markdown slides with Marp and a local browser
	@mkdir -p bin/deck
	$(MARP) presentation.md --pdf --allow-local-files -o bin/deck/presentation.pdf

artifacts: pdf ## Bundle existing offline demos and the presentation for sharing
	$(PYTHON) -B tools/demo_bundle.py "$(STYLES)/styles.html" "$(REFERENCE)/four-way.html"
