const std = @import("std");
const ink = @import("ink.zig");
const c = @cImport(@cInclude("time.h"));

fn now() i64 {
    var t: c.struct_timespec = undefined;
    if (c.clock_gettime(c.CLOCK_MONOTONIC, &t) != 0) unreachable;
    return t.tv_sec * 1_000_000_000 + t.tv_nsec;
}

pub fn main() void {
    var faces: ink.Faces = .{};
    for (&faces.entries, 0..) |*entry, i| entry.* = .{ .source = @intCast(i), .fitted = @intCast(i + 10) };
    faces.count = 4;
    for ([_]u16{ 0, 3, 4 }) |idx| {
        std.debug.print("four faces lookup {d} ps/run", .{idx});
        for (0..5) |_| {
            const start = now();
            for (0..100000) |_| {
                std.mem.doNotOptimizeAway(&faces);
                std.mem.doNotOptimizeAway(faces.lookup(idx));
            }
            std.debug.print(" {d}", .{@divTrunc(now() - start, 100)});
        }
        std.debug.print("\n", .{});
    }
    std.debug.print("stock grid size and baseline ps/grid", .{});
    for (0..5) |_| {
        const start = now();
        for (0..100000) |i| {
            const height: u32 = @intCast(32 + i % 20);
            const fit = ink.GridFit.init(height, 10, 33.5, 17.25).?;
            std.mem.doNotOptimizeAway(fit.scale);
            std.mem.doNotOptimizeAway(fit.shift);
        }
        std.debug.print(" {d}", .{@divTrunc(now() - start, 100)});
    }
    std.debug.print("\n", .{});
    const Quad = struct { grid_pos: [2]u16, bearings: [2]i16, glyph_size: [2]u32, fit_x: u8 = 255, bools: struct { khmer_scaled: bool = false } = .{}, atlas: enum { grayscale, color } = .grayscale };
    const Cell = struct {
        cp: u21,
        marked: bool = false,
        pub fn codepoint(self: @This()) u21 {
            return self.cp;
        }
        pub fn hasGrapheme(self: @This()) bool {
            return self.marked;
        }
    };
    var cells = [_]Cell{.{ .cp = '៣' }} ** 10;
    std.debug.print("classify 10 Khmer digits ns/run", .{});
    for (0..5) |_| {
        const start = now();
        for (0..100000) |_| {
            std.mem.doNotOptimizeAway(&cells);
            std.mem.doNotOptimizeAway(ink.digitsOnly(&cells));
        }
        std.debug.print(" {d}", .{@divTrunc(now() - start, 100000)});
    }
    std.debug.print("\n", .{});
    for ([_]u32{ 14, 23 }) |width| {
        const digit: Quad = .{ .grid_pos = .{ 6, 0 }, .bearings = .{ 2, 16 }, .glyph_size = .{ width, 20 } };
        std.debug.print("single Khmer digit width {d} ns/digit", .{width});
        for (0..5) |_| {
            const start = now();
            for (0..100000) |_| {
                var q = [_]Quad{digit};
                std.mem.doNotOptimizeAway(&q);
                std.mem.doNotOptimizeAway(ink.fitDigit(&q, '៣', 18));
                std.mem.doNotOptimizeAway(&q);
            }
            std.debug.print(" {d}", .{@divTrunc(now() - start, 100000)});
        }
        std.debug.print("\n", .{});
    }
    inline for (.{ 6, 62 }) |n| {
        var original: [n]Quad = undefined;
        for (&original, 0..) |*q, i| q.* = .{ .grid_pos = .{ @intCast(i), 0 }, .bearings = .{ 0, 12 }, .glyph_size = .{ 20, 14 } };
        for ([_]u32{ 20, 29, 38, 220 }) |width| {
            original[n - 1].glyph_size[0] = width;
            std.debug.print("{d} quads final width {d} ns/run", .{ n, width });
            for (0..5) |_| {
                const start = now();
                for (0..100000) |_| {
                    std.mem.doNotOptimizeAway(&original);
                    var q = original;
                    const adjusted = ink.contain(&q, 0, n, 22);
                    std.mem.doNotOptimizeAway(adjusted);
                    std.mem.doNotOptimizeAway(&q);
                }
                std.debug.print(" {d}", .{@divTrunc(now() - start, 100000)});
            }
            std.debug.print("\n", .{});
        }
    }
}
