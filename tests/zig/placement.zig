const std = @import("std");
const layout = @import("layout.zig");
const c = @import("khmer-c");
const t = std.testing;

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
            try t.expectEqual(try expected.map(end), try cache.map(&actual, end));
            try t.expectEqualSlices(u32, expected.columns[0 .. len + 1], actual.columns[0 .. len + 1]);
            try t.expectEqualSlices(u21, input.points[0..len], actual.points[0..len]);
        }
    }
}
