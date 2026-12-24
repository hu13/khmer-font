test "KhmerStock fallback placement" {
    const testing = std.testing;
    const stock = try traceKhmerStock(false, false);
    _ = try traceKhmerStock(false, true);
    _ = try traceKhmerStock(true, false);
    try testing.expectEqual(@as(usize, 0), stock);
}

fn traceKhmerStock(sangam: bool, disable: bool) !usize {
    const terminal = @import("../terminal/main.zig");
    const testing = std.testing;
    const alloc = testing.allocator;
    var arena = std.heap.ArenaAllocator.init(alloc);
    defer arena.deinit();
    var set = try SharedGridSet.init(alloc);
    defer set.deinit();
    var cfg = try Config.default(alloc);
    defer cfg.deinit();
    if (sangam) try cfg.@"font-codepoint-map".parseCLI(arena.allocator(), "U+1780-U+17FF=Khmer Sangam MN");
    std.debug.print("sangam={} disable={}\n", .{ sangam, disable });
    var dc = try DerivedConfig.init(alloc, &cfg);
    defer dc.deinit();
    const key, const grid = try set.ref(&dc, .{ .points = 18, .xdpi = 144, .ydpi = 144 });
    defer set.deref(key);
    const m = grid.metrics;
    std.debug.print("grid {d}x{d} baseline from bottom {d}\n", .{ m.cell_width, m.cell_height, m.cell_baseline });
    var shaper = try font.shape.Shaper.init(alloc, .{ .features = if (disable) &.{ "-liga", "-calt" } else &.{} });
    defer shaper.deinit();
    // Isolated top, base-only control and next row share a padded canvas.
    const Mask = std.StaticBitSet(128 * 256);
    var masks: [3]Mask = @splat(.empty);
    for ([_][]const u8{ "ខ", "ខ្ញុំ", "ក្រ", "សក្តានុពល|", "Aក្រB", "ដំណើរ" }, 0..) |text, idx| {
        var t = try terminal.Terminal.init(testing.io, alloc, .{ .cols = 64, .rows = 3, .default_modes = .{ .grapheme_cluster = true } });
        defer t.deinit(alloc);
        var s = t.vtStream();
        defer s.deinit();
        s.nextSlice(text);
        var state: terminal.RenderState = .empty;
        defer state.deinit(alloc);
        try state.update(alloc, &t);
        const row = state.row_data.get(0).cells.slice();
        std.debug.print("grid UTF-32", .{});
        for (row.items(.raw), row.items(.grapheme)) |raw, extra| {
            if (raw.isBlank()) break;
            std.debug.print(" [{x}", .{raw.codepoint()});
            if (raw.content_tag == .codepoint_grapheme) {
                for (extra) |cp| std.debug.print("+{x}", .{cp});
            }
            std.debug.print("]", .{});
        }
        std.debug.print("\n", .{});
        var it = shaper.runIterator(.{ .grid = grid, .cells = row });
        while (try it.next(alloc)) |run| {
            const face = try grid.resolver.collection.getFace(run.font_index);
            var buf: [256]u8 = undefined;
            std.debug.print("{s} {s} px={d} offset={d} cells={d}\n", .{ text, try face.name(&buf), face.font.getSize(), run.offset, run.cells });
            for (try shaper.shape(run)) |cell| {
                const g = (try grid.renderGlyph(alloc, run.font_index, cell.glyph_index, .{ .grid_metrics = m })).glyph;
                if (idx < 3) {
                    const atlas = &grid.atlas_grayscale;
                    const x0: i32 = @as(i32, @intCast((run.offset + cell.x) * m.cell_width)) + cell.x_offset + g.offset_x + 32;
                    const y0: i32 = @as(i32, @intCast(m.cell_height)) * @as(i32, if (idx == 2) 3 else 2) - g.offset_y - cell.y_offset;
                    try testing.expect(x0 >= 0 and @as(i64, x0) + g.width <= 128);
                    try testing.expect(y0 >= 0 and @as(i64, y0) + g.height <= 256);
                    for (0..g.height) |y| for (0..g.width) |x| {
                        if (atlas.data[(g.atlas_y + y) * atlas.size + g.atlas_x + x] >= 128)
                            masks[idx].set((@as(usize, @intCast(y0)) + y) * 128 + @as(usize, @intCast(x0)) + x);
                    };
                }
                std.debug.print("  id={d} col={d} delta={d},{d} bearing={d},{d} size={d}x{d}\n", .{ cell.glyph_index, cell.x, cell.x_offset, cell.y_offset, g.offset_x, g.offset_y, g.width, g.height });
            }
        }
    }
    for (masks) |mask| try testing.expect(mask.count() > 0);
    const control = masks[0].intersectWith(masks[2]).count();
    const overlap = masks[1].intersectWith(masks[2]).count();
    std.debug.print("control={d} overlap={d}\n", .{ control, overlap });
    if (!sangam) try testing.expectEqual(@as(usize, 0), control);
    return overlap;
}
