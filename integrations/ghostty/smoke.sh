#!/bin/sh
# Run the two native app executables sequentially. Each test window exits itself.
set -eu
if [ "$#" -ne 3 ]; then
    echo "Usage: $0 baseline-executable patched-executable new-results-directory" >&2
    exit 2
fi
base=$1
patched=$2
mkdir "$3"
out=$(cd "$3" && pwd)
here=$(cd "$(dirname "$0")" && pwd)
export GHOSTTY_LOG=stderr

modes="baseline shared"
if [ "${KHMER_FULL_MATRIX:-0}" = 1 ]; then
    modes="baseline off on fail"
fi
for mode in $modes; do
    echo "Testing $mode"
    app=$patched
    export KHMER_POC=1 KHMER_POC_TRACE=1
    unset KHMER_POC_FAIL KHMER_MAPPING_ONLY KHMER_NATURAL KHMER_AUTO_ROWS
    case "$mode" in
        baseline) app=$base; unset KHMER_POC KHMER_POC_TRACE ;;
        shared) export KHMER_NATURAL=1 KHMER_AUTO_ROWS=1 ;;
        off) KHMER_POC=0 ;;
        fail) export KHMER_POC_FAIL=1 ;;
    esac
    case "$mode" in
        baseline) label="Stock" ;;
        shared) label="Shared" ;;
        off) label="Disabled" ;;
        on) label="Legacy fit" ;;
        fail) label="Forced failure" ;;
    esac
    "$app" --title="Ghostty · $label · smoke" --config-default-files=false --window-save-state=never \
        --shell-integration=none --quit-after-last-window-closed=true \
        --window-width=40 --window-height=9 --font-size=22 \
        --window-inherit-font-size=false --adjust-cell-height=40% --adjust-cell-width=20% \
        -e /bin/zsh -f -c 'exec /usr/bin/python3 "$@"' fixture \
        "$here/fixture.py" "$out/$mode.json" "${FIXTURE_SECONDS:-4}" > "$out/$mode.log" 2>&1
    test -s "$out/$mode.json"
    cmp "$out/baseline.json" "$out/$mode.json"
done
if [ "${KHMER_FULL_MATRIX:-0}" != 1 ]; then
    grep -q 'khmer-poc: groups=1 end=2 ' "$out/shared.log"
    grep -q 'khmer-poc: auto_rows=true' "$out/shared.log"
    grep -q 'khmer-poc: natural=true' "$out/shared.log"
    echo "Stock and shared cursor reports match. Automatic rows and mapping verified."
    exit 0
fi
if grep -q 'khmer-poc: mapping' "$out/off.log"; then
    echo "Disabled renderer unexpectedly called layout" >&2
    exit 1
fi
grep -q 'khmer-poc: groups=1 end=2 ' "$out/on.log"
grep -q 'forced_error=true' "$out/fail.log"
grep -q 'khmer-poc: groups=0 end=2 ' "$out/fail.log"
echo "Cursor reports and mapping traces passed. Inspect visual output and copy separately."
