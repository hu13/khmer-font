const std = @import("std");
const layout = @import("layout.zig");
const c = @import("khmer-c");
const t = std.testing;
const zig = @import("khmer_native.zig");

const Fixtures = struct {
    runs: []const struct {
        name: []const u8,
        fits: bool,
        points: []const struct { codepoint: u32, cluster: u32 },
        positions: []const struct { x: f64 },
        advances: []const struct { width: f64 },
        indices: []const usize,
        cols: u16,
        cell: f64,
        side: u8,
        expected: ?[]const f64,
    },
    rows: []const struct { height: u32, baseline: u32, ascent: f64, descent: f64, em: f64, expected: ?[2]u32 },
    padding: []const struct { start: u16, end: u16, side: u8, cursor: ?usize, selection: ?[2]u16, expected: u8 },
    anchors: []const struct { text: []const u8, offsets: []const u32, expected: []const u32 },
};

test "shared placement fixtures match the live Zig rules" {
    const parsed = try std.json.parseFromSlice(Fixtures, t.allocator, @embedFile("placement.json"), .{});
    defer parsed.deinit();
    const data = parsed.value;
    for (data.runs) |r| {
        errdefer std.debug.print("fixture {s}\n", .{r.name});
        try t.expectEqual(r.fits, layout.fitsRun(r.positions, r.advances, r.cell, r.cols));
        var actual = [_]f64{-999} ** layout.max_glyphs;
        const ok = layout.placeInto(r.positions, r.advances, r.indices, r.points, r.cell, r.cols, @enumFromInt(r.side), true, &actual);
        try t.expectEqual(r.expected != null, ok);
        var pure = [_]f64{-999} ** zig.max_glyphs;
        try t.expectEqual(ok, zig.placeInto(r.positions, r.advances, r.indices, r.points, r.cell, r.cols, @enumFromInt(r.side), true, &pure));
        try t.expectEqualSlices(f64, &actual, &pure);
        if (r.expected) |e| {
            try t.expectEqualSlices(f64, e, actual[0..e.len]);
        } else for (actual) |x| try t.expectEqual(@as(f64, -999), x);
        const origin = layout.phraseOrigin(r.positions, r.advances, r.indices, r.points, r.cell, r.cols, @enumFromInt(r.side));
        if (r.expected) |expected| {
            try t.expect(origin != null);
            var pen: layout.PhrasePen = .{ .shift = origin.? };
            for (r.positions, r.advances, r.indices, expected) |p, a, i, x| {
                try t.expectEqual(x, pen.step(p.x, a.width, r.points[i].codepoint == ' ', r.cell));
            }
        } else try t.expect(origin == null);

        // Geometric fit alone does not validate source indices.
        const natural = layout.placeInto(r.positions, r.advances, r.indices, r.points, r.cell, r.cols, .none, false, &actual);
        try t.expectEqual(natural, zig.placeInto(r.positions, r.advances, r.indices, r.points, r.cell, r.cols, .none, false, &pure));
        try t.expectEqualSlices(f64, &actual, &pure);
    }
    for (data.rows) |r| {
        const pad = layout.rowPadding(r.height, r.baseline, r.ascent, r.descent, r.em);
        const shared = layout.sharedRows(r.height, r.baseline, r.ascent, r.descent, r.em);
        try t.expectEqual(pad == null, shared == null);
        if (r.expected) |e| {
            try t.expectEqual(e, [2]u32{ shared.?.top, shared.?.bottom });
            try t.expect(pad != null);
            try t.expectEqual(e, [2]u32{ pad.?.top, pad.?.bottom });
        } else try t.expect(pad == null);
    }
    for (data.padding) |p| {
        const cursor: ?u16 = if (p.cursor) |x| @intCast(x) else null;
        const native = c.khmer_available_padding_v1(p.start, p.end, p.side, if (cursor) |*x| x else null, if (p.selection) |*s| s else null);
        try t.expectEqual(p.expected, native);
        try t.expectEqual(p.expected, @intFromEnum(layout.availablePadding(p.start, p.end, @enumFromInt(p.side), p.cursor, p.selection)));
    }
    for (data.anchors) |a| {
        var spans: [layout.Run.limit]c.khmer_cluster_t = undefined;
        var n: usize = 0;
        try t.expectEqual(c.KHMER_OK, c.khmer_sources_v1(a.text.ptr, a.text.len, a.offsets.ptr, a.offsets.len, &spans, spans.len, &n));
        try t.expectEqual(a.expected.len, n);
        for (a.expected, spans[0..n]) |col, span| try t.expectEqual(col, span.cell_start);
        var run: layout.Run = .{};
        var iter = (try std.unicode.Utf8View.init(a.text)).iterator();
        while (iter.nextCodepoint()) |cp| try t.expect(run.append(cp, a.offsets[run.count]));
        _ = try run.map(a.offsets[run.count]);
        try t.expectEqualSlices(u32, a.expected, run.columns[0..run.count]);
    }
}

test "cached origins match direct Go across capacity, grid and text changes" {
    var cache: layout.MappingCache = .{};
    var pure_cache: zig.MappingCache = .{};
    for ([_]usize{ 3, 255, 256, 3 }) |len| {
        var input: layout.Run = .{};
        for (0..len) |i| {
            const cp = ([_]u21{ 'ក', '្', 'រ' })[i % 3];
            try t.expect(input.append(cp, @intCast((i / 3) * 2 + @intFromBool(i % 3 == 2))));
        }
        if (len == layout.Run.limit) {
            try t.expect(!input.append('ខ', 999));
            try t.expectEqual(len, input.count);
        }

        for ([_]u32{ 0, 3, 0, 65535, 1 }) |offset| {
            var actual = input;
            for (actual.columns[0..len]) |*col| col.* += offset;
            const end = actual.columns[len - 1] + 1;
            var expected = actual;
            var pure: zig.Run = .{};
            for (actual.points[0..len], actual.columns[0..len]) |cp, col| try t.expect(pure.append(cp, col));
            if (len == zig.Run.limit) try t.expect(!pure.append('ខ', 999));
            const groups = try expected.map(end);
            try t.expectEqual(groups, try cache.map(&actual, end));
            try t.expectEqual(groups, try pure_cache.map(&pure, end));
            try t.expectEqualSlices(u32, expected.columns[0 .. len + 1], pure.columns[0 .. len + 1]);
            try t.expectEqualSlices(u32, expected.columns[0 .. len + 1], actual.columns[0 .. len + 1]);
            try t.expectEqualSlices(u21, input.points[0..len], actual.points[0..len]);
        }
    }
}

fn compareMap(points: []const u21, offsets: []const u32) !void {
    var go: layout.Run = .{};
    var pure: zig.Run = .{};
    for (points, 0..) |cp, i| {
        try t.expect(go.append(cp, offsets[i]));
        try t.expect(pure.append(cp, offsets[i]));
    }
    const end = offsets[points.len];
    try t.expectEqual(try go.map(end), try pure.map(end));
    try t.expectEqualSlices(u32, go.columns[0..offsets.len], pure.columns[0..offsets.len]);
}

test "native segmentation matches Go for boundary scalars and repeated columns" {
    const chars = [_]u21{ 'A', 0x177f, 0x1780, 0x17b3, 0x17b4, 0x17d2, 0x17d3, 0x17d4, 0x17dd, 0x17e0, 0x17ff, 0x1800, 0x19e0, 0x19ff, 0x200c, 0x200d, 0x1f600 };
    for (chars) |a| for (chars) |b| for (chars) |c1| {
        try compareMap(&.{ a, b, c1 }, &.{ 7, 8, 8, 10 });
        try compareMap(&.{ a, b, c1 }, &.{ 0, 0, 0, 0 });
    };
}

test "decoded corpus matches Go with narrow, repeated and wide host offsets" {
    const inputs = try std.json.parseFromSlice([]const []const u8, t.allocator, @embedFile("corpus.json"), .{});
    defer inputs.deinit();
    if (inputs.value.len == 0) return error.SkipZigTest;
    try t.expectEqual(@as(usize, 34), inputs.value.len);
    for (inputs.value) |text| {
        var points: [zig.Run.limit]u21 = undefined;
        var offsets: [zig.Run.limit + 1]u32 = undefined;
        var iter = (try std.unicode.Utf8View.init(text)).iterator();
        var n: usize = 0;
        while (iter.nextCodepoint()) |cp| {
            try t.expect(n < points.len);
            points[n] = cp;
            n += 1;
        }
        for (0..3) |mode| {
            for (offsets[0 .. n + 1], 0..) |*col, i| col.* = @intCast(switch (mode) {
                0 => i,
                1 => i / 2,
                else => i * 2,
            });
            try compareMap(points[0..n], offsets[0 .. n + 1]);
        }
    }
}

test "rigid raster transform matches Go for clipping, overhang and invalid frames" {
    for ([_]i32{ -8, 0, 4 }) |left| for ([_]i32{ -11, 0, 5 }) |bottom| for ([_]i32{ 0, 16, 30, 42 }) |width| {
        const a = layout.fitRaster(left, bottom, 24, 28, width, 30, 8);
        const b = zig.fitRaster(left, bottom, 24, 28, width, 30, 8);
        try t.expectEqual(a == null, b == null);
        if (a) |fit| inline for (.{ "sx", "sy", "dx", "dy" }) |field| try t.expectEqual(@field(fit, field), @field(b.?, field));
    };
}
