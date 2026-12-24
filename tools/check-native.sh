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
cp bindings/zig/layout.zig tests/zig/placement.zig tests/fixtures/placement.json "$out/"
zig test -lc "$out/libkhmer.a" --dep khmer-c -Mroot="$out/placement.zig" -Mkhmer-c="$out/khmer_c.zig"
zig test bindings/zig/ink.zig
