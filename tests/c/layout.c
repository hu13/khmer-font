/*
 * From the repository root:
 *   mkdir -p bin
 *   CGO_ENABLED=1 go build -buildmode=c-archive -o bin/libkhmer.a ./ffi/go
 *   cc -std=c11 -Iinclude tests/c/layout.c bin/libkhmer.a -pthread -o bin/test-layout
 *   bin/test-layout
 */
#include "khmer.h"

#undef NDEBUG /* Run the checks even with release compiler flags. */
#include <assert.h>
#include <stdio.h>
#include <string.h>

_Static_assert(sizeof(khmer_cluster_t) == 16, "cluster size");
_Static_assert(offsetof(khmer_cluster_t, byte_start) == 0, "byte start");
_Static_assert(offsetof(khmer_cluster_t, byte_end) == 4, "byte end");
_Static_assert(offsetof(khmer_cluster_t, cell_start) == 8, "cell start");
_Static_assert(offsetof(khmer_cluster_t, cell_end) == 12, "cell end");

static void check_mapping(const uint32_t offsets[6]) {
    const uint8_t text[] = "Aក្រB";
    size_t n = SIZE_MAX;
    assert(khmer_layout_v1(text, sizeof(text) - 1, offsets, 6, NULL, 0, &n)
           == KHMER_SHORT_BUFFER);
    assert(n == 1);

    khmer_cluster_t span;
    assert(khmer_layout_v1(text, sizeof(text) - 1, offsets, 6, &span, 1, &n)
           == KHMER_OK);
    assert(n == 1);
    assert(span.byte_start == 1 && span.byte_end == 10);
    assert(span.cell_start == offsets[1] && span.cell_end == offsets[4]);
}

static void check_multiple(void) {
    const uint8_t text[] = "កិកុកេ";
    const uint32_t cols[] = {74, 74, 75, 75, 76, 76, 77};
    const khmer_cluster_t expected[] = {{0, 6, 74, 75}, {6, 12, 75, 76}, {12, 18, 76, 77}};
    khmer_cluster_t dst[4] = {0};
    dst[3].byte_start = UINT32_MAX;
    size_t n = SIZE_MAX;
    assert(khmer_layout_v1(text, sizeof(text) - 1, cols, 7, dst, 4, &n) == KHMER_OK);
    assert(n == 3 && memcmp(dst, expected, sizeof(expected)) == 0);
    assert(dst[3].byte_start == UINT32_MAX);
}

static void check_errors(void) {
    const uint8_t text[] = "កខ";
    const size_t len = sizeof(text) - 1;
    const uint32_t cols[] = {0, 1, 2};
    const uint32_t reversed[] = {0, 2, 1};
    const khmer_cluster_t sentinel = {7, 8, 9, 10};
    khmer_cluster_t dst = sentinel;
    size_t n = SIZE_MAX;

    assert(khmer_layout_v1(text, len, cols, 3, &dst, 1, &n) == KHMER_SHORT_BUFFER);
    assert(n == 2 && memcmp(&dst, &sentinel, sizeof(dst)) == 0);

    // Validation must take precedence over a short buffer.
    n = SIZE_MAX;
    assert(khmer_layout_v1(text, len, reversed, 3, &dst, 1, &n) == KHMER_INVALID_OFFSETS);
    assert(n == 0);
    n = SIZE_MAX;
    assert(khmer_layout_v1(text, len, cols, 2, &dst, 1, &n) == KHMER_INVALID_OFFSETS);
    assert(n == 0);
    n = SIZE_MAX;
    assert(khmer_layout_v1(text, len - 1, cols, 3, &dst, 1, &n) == KHMER_INVALID_UTF8);
    assert(n == 0);

    assert(khmer_layout_v1(text, len, cols, 3, &dst, 1, NULL) == KHMER_INVALID_ARGUMENT);
    n = SIZE_MAX;
    assert(khmer_layout_v1(NULL, len, cols, 3, &dst, 1, &n) == KHMER_INVALID_ARGUMENT);
    assert(n == 0);
    n = SIZE_MAX;
    assert(khmer_layout_v1(text, len, NULL, 3, &dst, 1, &n) == KHMER_INVALID_ARGUMENT);
    assert(n == 0);
    n = SIZE_MAX;
    assert(khmer_layout_v1(text, len, cols, 3, NULL, 1, &n) == KHMER_INVALID_ARGUMENT);
    assert(n == 0);

    n = SIZE_MAX;
    assert(khmer_layout_v1(text, SIZE_MAX, cols, 3, &dst, 1, &n) == KHMER_OVERFLOW);
    assert(n == 0);
    n = SIZE_MAX;
    assert(khmer_layout_v1(text, len, cols, SIZE_MAX, &dst, 1, &n) == KHMER_OVERFLOW);
    assert(n == 0);
    n = SIZE_MAX;
    assert(khmer_layout_v1(text, len, cols, 3, &dst, SIZE_MAX, &n) == KHMER_OVERFLOW);
    assert(n == 0 && memcmp(&dst, &sentinel, sizeof(dst)) == 0);
}

static void check_fit(void) {
    khmer_fit_t fit;
    assert(khmer_fit_v1(-4, -8, 36, 52, 20, 30, 8, &fit) == KHMER_OK);
    assert(fit.sx == 0.5f && fit.sy == 0.5f && fit.dx == 2 && fit.dy == 4);
    assert(khmer_fit_v1(2, 5, 12, 30, 20, 40, 10, &fit) == KHMER_OK);
    assert(fit.dx == 0 && fit.dy == 0);
    assert(khmer_fit_v1(-3, 5, 12, 30, 20, 40, 10, &fit) == KHMER_OK);
    assert(fit.dx == 3 && fit.dy == 0);
    const khmer_fit_t saved = fit;
    assert(khmer_fit_v1(0, 0, 0, 10, 20, 30, 8, &fit) == KHMER_INVALID_ARGUMENT);
    assert(khmer_fit_v1(0, 0, 10, 10, 20, 30, 31, &fit) == KHMER_INVALID_ARGUMENT);
    assert(memcmp(&saved, &fit, sizeof(fit)) == 0);
    assert(khmer_fit_v1(0, 0, 10, 10, 20, 30, 8, NULL) == KHMER_INVALID_ARGUMENT);
}

int main(void) {
    check_fit();
    size_t n = SIZE_MAX;
    const uint32_t start = 12;
    assert(khmer_layout_v1(NULL, 0, &start, 1, NULL, 0, &n) == KHMER_OK);
    assert(n == 0);

    check_errors();
    check_multiple();
    for (int i = 0; i < 1000; i++) {
        check_mapping((const uint32_t[]){0, 1, 1, 2, 3, 4});
        check_mapping((const uint32_t[]){0, 1, 1, 1, 2, 3});
    }
    puts("khmer_layout_v1 C smoke tests passed");
    return 0;
}
