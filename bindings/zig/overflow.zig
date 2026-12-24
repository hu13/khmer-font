// Resolve only transient Metal quads. Neighboring rows retain original bounds
// so a later edit can release a previously blocked extension.
const std = @import("std");

const capacity = 1024;
const Bounds = struct { first: usize, end: usize };

fn span(q: anytype, width: i64, columns: usize) Bounds {
    const x = @as(i64, q.grid_pos[0]) * width + q.bearings[0];
    const pixels = @max(1, @divTrunc(@as(i64, q.glyph_size[0]) * q.fit_x + 127, 255));
    const limit: i64 = @intCast(columns);
    return .{
        .first = @intCast(std.math.clamp(@divFloor(x, width), 0, limit)),
        .end = @intCast(std.math.clamp(@divFloor(x + pixels - 1, width) + 1, 0, limit)),
    };
}

pub fn mark(row: anytype, start: usize, height: u32) void {
    for (row[start..]) |*q| {
        if (q.atlas != .grayscale or q.fit_y != 255) continue;
        if (q.bearings[1] <= height and q.bearings[1] >= q.glyph_size[1]) continue;
        q.bools.khmer_overflow = true;
        row[0].bools.khmer_row = true;
    }
}

// One mask per adjacent boundary, at terminal-column resolution. Treat
// neighboring decorations and other overhanging marks like any other ink.
fn obstacles(mask: []bool, neighbor: anytype, width: u32, height: u32, above: bool) void {
    @memset(mask, false);
    const margin: i64 = height / 10 + 1;
    for (neighbor) |q| {
        const bearing: i64 = q.bearings[1];
        if (above) {
            if (bearing - q.glyph_size[1] >= margin) continue;
        } else if (height - bearing >= margin) continue;
        const extent = span(q, width, mask.len);
        @memset(mask[extent.first..extent.end], true);
    }
}

pub const Cursor = struct { x: usize, y: usize };

pub fn resolve(rows: anytype, bg: anytype, y: usize, cols: usize, width: u32, height: u32, cursor: ?Cursor) void {
    const current = rows[y].items;
    const safe = cols <= capacity and width > 0 and height >= 10;
    var upper: [capacity]bool = undefined;
    var lower: [capacity]bool = undefined;
    if (safe and y > 0) obstacles(upper[0..cols], rows[y - 1].items, width, height, true);
    if (safe and y + 1 < rows.len) obstacles(lower[0..cols], rows[y + 1].items, width, height, false);
    for (current) |*q| {
        if (!q.bools.khmer_overflow) continue;
        q.bools.khmer_bound = true;
        if (!safe) continue;
        const above = q.bearings[1] > height;
        if ((above and y == 0) or (!above and y + 1 == rows.len)) continue;
        const adjacent = if (above) y - 1 else y + 1;
        const bearing: i64 = q.bearings[1];
        const below = @as(i64, q.glyph_size[1]) - bearing;
        if ((above and below > 0) or @max(bearing - height, below) > height / 10) continue;
        const extent = span(q.*, width, cols);
        if (extent.first == extent.end) continue;
        if (cursor) |c| {
            // Include both cells of a wide cursor and its possible tail.
            if ((c.y == adjacent or c.y == y) and c.x + 1 >= extent.first and c.x <= extent.end) continue;
        }
        const mask = if (above) &upper else &lower;
        for (extent.first..extent.end) |x| {
            if (mask[x] or bg[adjacent * cols + x][3] != 0 or bg[y * cols + x][3] != 0) break;
        } else q.bools.khmer_bound = false;
    }
}
