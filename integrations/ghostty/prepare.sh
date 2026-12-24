#!/bin/sh
# Apply only to a fresh, disposable, native macOS Ghostty worktree.
set -eu
host=$(cd "${1:?pass a clean Ghostty checkout}" && pwd)
cd "$(dirname "$0")/../.."
patch="$PWD/integrations/ghostty/renderer.patch"
test "$(git -C "$host" rev-parse HEAD)" = 3b9972e41e7644502d808d324c3ba61697d490cd || {
    echo "Expected the pinned Ghostty commit 3b9972e41" >&2
    exit 1
}
test -z "$(git -C "$host" status --porcelain)" || {
    echo "Use a clean, separate Ghostty worktree" >&2
    exit 1
}
git -C "$host" apply --check "$patch"
mkdir "$host/khmer-poc"
CGO_ENABLED=1 go build -buildmode=c-archive -o "$host/khmer-poc/libkhmer.a" ./ffi/go
cp include/khmer.h "$host/khmer-poc/"
cp bindings/zig/layout.zig "$host/src/font/shaper/khmer_layout.zig"
cp bindings/zig/ink.zig "$host/src/font/shaper/khmer_ink.zig"
git -C "$host" apply "$patch"
git -C "$host" apply "$PWD/integrations/ghostty/ink.patch"
if [ "${KHMER_SHARED:-1}" = 1 ]; then
    git -C "$host" apply "$PWD/integrations/ghostty/shared.patch"
fi
