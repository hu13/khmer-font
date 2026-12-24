#!/bin/sh
# Apply only to a fresh, disposable, native macOS Ghostty worktree.
set -eu
host=$(cd "${1:?pass a clean Ghostty checkout}" && pwd)
cd "$(dirname "$0")/../.."
patch="$PWD/integrations/ghostty/renderer.patch"
if { [ "${KHMER_GRID:-}" = stock ] || [ "${KHMER_GRID:-}" = overflow ]; } && [ "${KHMER_ENGINE:-go}" != zig ]; then
    echo "stock grid requires KHMER_ENGINE=zig" >&2
    exit 2
fi
test "$(git -C "$host" rev-parse HEAD)" = 3b9972e41e7644502d808d324c3ba61697d490cd || {
    echo "Expected the pinned Ghostty commit 3b9972e41" >&2
    exit 1
}
test -z "$(git -C "$host" status --porcelain)" || {
    echo "Use a clean, separate Ghostty worktree" >&2
    exit 1
}
shaper="$host/src/font/shaper"
case "${KHMER_ENGINE:-go}" in
    go)
        git -C "$host" apply --check "$patch"
        mkdir "$host/khmer-poc"
        CGO_ENABLED=1 go build -buildmode=c-archive -o "$host/khmer-poc/libkhmer.a" ./ffi/go
        cp include/khmer.h "$host/khmer-poc/"
        cp bindings/zig/khmer_native.zig "$shaper/"
        cp bindings/zig/layout.zig "$shaper/khmer_layout.zig"
        git -C "$host" apply "$patch"
        ;;
    zig)
        test "${KHMER_SHARED:-1}" = 1 || { echo "KHMER_SHARED=0 is the legacy Go-backed reference" >&2; exit 2; }
        git -C "$host" apply --exclude='src/build/*' "$patch"
        cp bindings/zig/khmer_native.zig "$shaper/khmer_layout.zig"
        ;;
    *) echo "KHMER_ENGINE must be go or zig" >&2; exit 2 ;;
esac
cp bindings/zig/ink.zig "$host/src/font/shaper/khmer_ink.zig"
git -C "$host" apply "$PWD/integrations/ghostty/ink.patch"
if [ "${KHMER_SHARED:-1}" = 1 ]; then
    git -C "$host" apply "$PWD/integrations/ghostty/shared.patch"
fi
if { [ "${KHMER_GRID:-}" = stock ] || [ "${KHMER_GRID:-}" = overflow ]; }; then
    git -C "$host" apply "$PWD/integrations/ghostty/stock-grid.patch"
fi
if [ "${KHMER_GRID:-}" = overflow ]; then
    cp bindings/zig/overflow.zig "$shaper/khmer_overflow.zig"
    git -C "$host" apply "$PWD/integrations/ghostty/overflow.patch"
fi
