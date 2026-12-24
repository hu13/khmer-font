// Append to SharedGridSet.zig only in the benchmark checkout.
test "KhmerFitBench" {
    const io = std.testing.io;
    const alloc = std.heap.page_allocator;
    var set = try SharedGridSet.init(alloc);
    defer set.deinit();
    var cfg = try Config.default(alloc);
    defer cfg.deinit();
    var dc = try DerivedConfig.init(alloc, &cfg);
    defer dc.deinit();
    for (0..32) |iteration| {
        for ([_]u32{ 'A', 'ខ' }) |cp| {
            const key, const grid = try set.ref(&dc, .{ .points = 18, .xdpi = 144, .ydpi = 144 });
            defer set.deref(key);
            const start: std.Io.Timestamp = .now(io, .awake);
            const index = (try grid.getIndex(alloc, cp, .regular, null)).?;
            const face = try grid.resolver.collection.getFace(index);
            const id = face.glyphIndex(cp).?;
            const resolved: std.Io.Timestamp = .now(io, .awake);
            const first = try grid.renderGlyph(alloc, index, id, .{ .grid_metrics = grid.metrics });
            const cold: std.Io.Timestamp = .now(io, .awake);
            for (0..4096) |_| {
                const hit = try grid.renderGlyph(alloc, index, id, .{ .grid_metrics = grid.metrics });
                std.mem.doNotOptimizeAway(hit.glyph.width);
            }
            const warm: std.Io.Timestamp = .now(io, .awake);
            try std.testing.expectEqual(@as(usize, 1), grid.glyphs.count());
            if (iteration >= 2) std.debug.print("FIT,{d},{d},{d},{d},{d},{d}\n", .{
                iteration,                                 cp,                                    first.glyph.height, start.durationTo(resolved).toNanoseconds(),
                resolved.durationTo(cold).toNanoseconds(), cold.durationTo(warm).toNanoseconds(),
            });
        }
    }
}
