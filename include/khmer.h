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
    KHMER_INTERNAL = 6,
    KHMER_FALLBACK = 7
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

/* Experimental M2e. Borrowed, aligned, disjoint buffers as for layout.
 * Source is a Unicode scalar index. Cluster is a run-relative grid column.
 * Natural mode checks native advances. Automatic mode preserves grid spaces.
 * On success write glyph_count run-relative pixel origins in input order.
 * Query with NULL/0. Short buffer reports glyph_count without writing.
 * Unsupported runs return FALLBACK, invalid references INVALID_ARGUMENT.
 * Both leave dst untouched and reset required. Discard dst on INTERNAL.
 * At most 256 scalars and 512 glyphs per call. Never split a longer run. */
typedef struct { uint32_t codepoint, cluster; } khmer_scalar_t;
typedef struct { double x, advance; uint32_t source; } khmer_glyph_t;
/* CONTAINED requires the host to bound the final raster quads as a group.
 * Natural origins may exceed the grid. Never draw them unadjusted. */
enum { KHMER_NONE, KHMER_BEFORE, KHMER_AFTER, KHMER_CONTAINED };
enum { KHMER_NATURAL, KHMER_AUTO };
int32_t khmer_place_v1(const khmer_scalar_t *points, size_t point_count,
                       const khmer_glyph_t *glyphs, size_t glyph_count,
                       double cell, uint16_t columns, uint8_t padding, uint8_t mode,
                       double *dst, size_t capacity, size_t *required);

/* Pre-cache eligibility probe. Run is [start,end). Pass NULL for an
 * absent cursor or selection. Selection is two ordered inclusive cells.
 * Invalid ranges and unavailable padding both yield KHMER_NONE. */
uint8_t khmer_available_padding_v1(uint16_t start, uint16_t end, uint8_t side,
                                   const uint16_t *cursor, const uint16_t *selection);

/* Baseline measured from bottom. All values in pixels. Errors preserve out. */
typedef struct { uint32_t top, bottom; } khmer_padding_t;
int32_t khmer_row_metrics_v1(uint32_t height, uint32_t baseline, double ascent,
                             double descent, double em, khmer_padding_t *out);

/* Optional logical interaction queries. Retain original text and offsets.
 * sources[glyphs[i].source] gives glyph i's full cluster span. Each scalar
 * has one entry (including non-Khmer scalars). Zero-width spans own no cell.
 * glyphs_at returns matching glyph indices in draw order, even if disjoint.
 * Same ownership, count and short-buffer rules as layout. No ink inference. */
int32_t khmer_sources_v1(const uint8_t *text, size_t text_len,
                         const uint32_t *offsets, size_t offset_count,
                         khmer_cluster_t *sources, size_t capacity, size_t *required);
int32_t khmer_glyphs_at_v1(const khmer_cluster_t *sources, size_t source_count,
                           const khmer_glyph_t *glyphs, size_t glyph_count,
                           uint32_t cell, uint32_t *dst, size_t capacity, size_t *required);

#ifdef __cplusplus
}
#endif
#endif
