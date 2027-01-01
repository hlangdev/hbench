// HBench 04 · Mandelbrot · 2048 × 2048 pixels
// Pack each group of eight pixels into a byte, most significant bit first.
// Adapted from benchmarks/04_mandelbrot/bench.c (24dd672, BSD-3-Clause).

import std/io
import std/grid

const { width: 2048 }
std/grid:new(image, size: 524288) { bits: 0[u8] }

// Test the old orbit before updating both coordinates. Reaching 256
// counts as inside even when the final update crosses the radius.
pub tor orbit { cr: f64, ci: f64, zr: f64, zi: f64, iter: i64 } -> i64
orbit = if(iter < 256 and zr * zr + zi * zi <= 4.0)
| then |> orbit(cr, ci, zr: zr * zr - zi * zi + cr, zi: 2.0 * zr * zi + ci, iter: iter + 1): r -> r
| else -> iter

// Adjacent pixels have independent recurrences. Advance both until one
// escapes, then finish the other from its current position and count.

pub tor pair { ca: f64, cb: f64, ci: f64, ar: f64, ai: f64, br: f64, bi: f64, iter: i64 } -> { left: i64, right: i64 }
pair = if(iter < 256 and ar * ar + ai * ai <= 4.0 and br * br + bi * bi <= 4.0)
| then |> pair(ca, cb, ci, ar: ar * ar - ai * ai + ca, ai: 2.0 * ar * ai + ci, br: br * br - bi * bi + cb, bi: 2.0 * br * bi + ci, iter: iter + 1): r -> r
| else |> orbit(cr: ca, ci, zr: ar, zi: ai, iter): a
    |> orbit(cr: cb, ci, zr: br, zi: bi, iter): b -> { left: a, right: b }

pub tor coordinate { pos: usize, offset: f64 } -> f64
coordinate -> @as(f64, @floatFromInt(pos)) * (2.0 / 2048.0) - offset

pub tor fnv { hash: u64, octet: u8 } -> u64
fnv -> (hash ^ @as(u64, octet)) *% 1099511628211

capture { inside: 0[i64], byte: 0[u8] }
! as state |> for(0..width)
    ! each y |> coordinate(pos: y, offset: 1.0): ci |> for(0..width / 2)
        ! each x |> coordinate(pos: x * 2, offset: 1.5): ca
            |> coordinate(pos: x * 2 + 1, offset: 1.5): cb
            |> pair(ca, cb, ci, ar: 0.0, ai: 0.0, br: 0.0, bi: 0.0, iter: 0): steps
            |> captured {
                inside: state.inside + @as(i64, @intFromBool(steps.left == 256)) + @as(i64, @intFromBool(steps.right == 256)),
                byte: (state.byte << 2) | (@as(u8, @intFromBool(steps.left == 256)) << 1) | @as(u8, @intFromBool(steps.right == 256))
            }
            |> if((x & 3) == 3)
            | then |> std/grid:stored { image[y * 256 + x / 4].bits: state.byte }
                |> captured { byte: 0 }
| captured result |> capture { hash: 14695981039346656037[u64] }
    ! as h |> for(0..524288)
        ! each i |> fnv(h.hash, octet: image[i].bits): next |> captured { hash: next }
    | captured digest |> std/io:print.ln("RESULT={{ result.inside:d }}:{{ digest.hash:d }}")
