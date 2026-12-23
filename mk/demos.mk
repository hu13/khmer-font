.PHONY: styles compare

styles: require-corpus ## Render all 48 style panels and check clearance on macOS
	$(PYTHON) -B $(GHOSTTY)/styles.py "$(KTE_CORPUS)" "$(STYLES)"

compare: require-corpus ## Rebuild the comparison using CAPTURES and REFERENCE/widths.json
	@test -f "$(REFERENCE)/widths.json" && test -f "$(CAPTURES)/baseline0.png" || { echo 'See integrations/ghostty/poc.md for width probe and capture instructions' >&2; exit 2; }
	$(PYTHON) -B $(GHOSTTY)/four_way.py "$(KTE_CORPUS)" "$(CAPTURES)" "$(REFERENCE)"
