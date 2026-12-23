#ifndef KHMER_LAYOUT_H
#define KHMER_LAYOUT_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    uint32_t byte_start, byte_end;
    uint32_t cell_start, cell_end;
} khmer_cluster_t;

enum {
    KHMER_OK = 0,
    KHMER_SHORT_BUFFER = 1,
    KHMER_INVALID_ARGUMENT = 2,
    KHMER_INVALID_UTF8 = 3,
    KHMER_INVALID_OFFSETS = 4,
    KHMER_OVERFLOW = 5,
    KHMER_INTERNAL = 6
};

/*
 * Map Khmer clusters in one UTF-8 row fragment to half-open byte and cell
 * ranges. text_len counts bytes, with no terminator. offsets holds one
 * nondecreasing absolute column per Unicode scalar plus the exclusive end
 * column (one entry even for empty text). Equal columns are permitted.
 *
 * The caller owns all buffers. They must be aligned, non-overlapping and
 * valid for the entire call. Nothing is retained. Pass NULL only for arrays
 * with zero length/capacity. required must always be writable.
 *
 * On success *required records were written. On KHMER_SHORT_BUFFER it is
 * the capacity needed, in records, with no writes to dst. Pass NULL and
 * zero capacity to query the count. An empty result returns KHMER_OK.
 * Other errors set *required to zero and leave dst unchanged except for
 * KHMER_INTERNAL, when dst must be discarded.
 */
int32_t khmer_layout_v1(const uint8_t *text, size_t text_len,
                        const uint32_t *offsets, size_t offset_count,
                        khmer_cluster_t *dst, size_t capacity, size_t *required);

/* One rasterized group in device pixels. Both axes start at the lower
 * left of its host span. Apply x*sx+dx and y*sy+dy to every quad corner.
 * The atlas and host columns stay unchanged. Invalid input leaves out intact. */
typedef struct { float sx, sy, dx, dy; } khmer_fit_t;
int32_t khmer_fit_v1(int32_t left, int32_t bottom, int32_t right, int32_t top,
                     int32_t width, int32_t height, int32_t baseline, khmer_fit_t *out);

#ifdef __cplusplus
}
#endif
#endif
