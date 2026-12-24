#!/bin/sh
# Run from any directory with Go, a C compiler and Zig 0.16 on PATH.
set -eu
cd "$(dirname "$0")/.."
out=$(mktemp -d "${TMPDIR:-/tmp}/khmer-native.XXXXXXXX")
trap 'rm -rf "$out"' EXIT
CGO_ENABLED=1 go build -buildmode=c-archive -o "$out/libkhmer.a" ./ffi/go
"${CC:-cc}" -std=c11 -Wall -Wextra -Werror -Iinclude -include "$out/libkhmer.h" \
    tests/c/layout.c "$out/libkhmer.a" -pthread -o "$out/check-layout"
"$out/check-layout"
zig translate-c -lc include/khmer.h > "$out/khmer_c.zig"
cp bindings/zig/khmer_native.zig bindings/zig/layout.zig tests/zig/placement.zig tests/fixtures/placement.json "$out/"
printf '[]\n' > "$out/corpus.json"
if [ -n "${KTE_CORPUS:-}" ]; then
    python3 - "$KTE_CORPUS" "$out/corpus.json" <<'PYTHON'
import hashlib, json, pathlib, sys
raw = pathlib.Path(sys.argv[1]).read_bytes()
if hashlib.sha256(raw).hexdigest() != "9b1c7a810d4c38f8d5345fe5748ddd9b9c935c73252bb9aefe2f89a37e737977":
    raise SystemExit("unexpected KTE corpus")
texts = [row["text"] for row in json.loads(raw)]
pathlib.Path(sys.argv[2]).write_text(json.dumps(texts))
print(f"Go/Zig differential test using {len(texts)} KTE inputs")
PYTHON
else
    echo "KTE corpus differential skipped (0 inputs). Set KTE_CORPUS to run all 34."
fi
zig test -lc "$out/libkhmer.a" --dep khmer-c -Mroot="$out/placement.zig" -Mkhmer-c="$out/khmer_c.zig"
zig test bindings/zig/ink.zig
zig test bindings/zig/overflow_test.zig
