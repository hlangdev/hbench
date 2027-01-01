// HBench 11 · FFT · twelve 262,144-point transforms
// Restart the rotation recurrence for each block. Sample every seventeenth bin.
// Adapted from benchmarks/11_fft/bench.c (24dd672, BSD-3-Clause).

import std/io
import std/grid

[layout(row)]std/grid:new(data, size: 262144) { re: 0.0[f64], im: 0.0[f64] }
std/grid:new(total, size: 1) { re: 0.0[f64], im: 0.0[f64] }

pub tor idv { v: i64 } -> i64
idv -> v
pub tor idf { v: f64 } -> f64
idf -> v

pub tor fill { p: i64, i: i64 } -> i64
fill = if(i < 262144)
| then
    |> idv(v: (i * 73 + p * 31 + 19) & 1023): a
    |> idv(v: (i * 19 + p * 97 + 7) & 1023): b
    |> std/grid:stored {
        data[i].re: (@as(f64, @floatFromInt(a)) - 512.0) / 512.0,
        data[i].im: (@as(f64, @floatFromInt(b)) - 512.0) / 1024.0
    }
    |> fill(p, i: i + 1): r -> r
| else -> i

// Increment the reversed index, propagating carries from the high bit.
pub tor advance { j: i64, bit: i64 } -> i64
advance = if((j & bit) != 0)
| then
    |> advance(j: j ^ bit, bit: bit >> 1): r -> r
| else -> j ^ bit

pub tor exchange { i: i64, j: i64 } -> i64
exchange = idf(v: data[i].re): tr
    |> idf(v: data[i].im): ti
    |> std/grid:stored { data[i].re: data[j].re, data[i].im: data[j].im }
    |> std/grid:stored { data[j].re: tr, data[j].im: ti } -> j

pub tor visit { i: i64, j: i64 } -> i64
visit = if(i < j)
| then |> exchange(i, j): r -> r
| else -> j

pub tor permute { i: i64, prev: i64 } -> i64
permute = if(i < 262144)
| then
    |> advance(j: prev, bit: 131072): j
    |> visit(i, j): _
    |> permute(i: i + 1, prev: j): r -> r
| else -> i

pub tor butterflies { i: i64, half: i64, k: i64, cr: f64, ci: f64, wr: f64, wi: f64 } -> i64
butterflies = if(k < half)
| then
    |> idv(v: i + k): u
    |> idv(v: u + half): v
    |> idf(v: data[v].re * wr - data[v].im * wi): vr
    |> idf(v: data[v].re * wi + data[v].im * wr): vi
    |> idf(v: data[u].re): ur
    |> idf(v: data[u].im): ui
    |> std/grid:stored { data[u].re: ur + vr, data[u].im: ui + vi, data[v].re: ur - vr, data[v].im: ui - vi }
    |> idf(v: wr * cr - wi * ci): nr
    |> idf(v: wr * ci + wi * cr): ni
    |> butterflies(i, half, k: k + 1, cr, ci, wr: nr, wi: ni): r -> r
| else -> k

pub tor blocks { i: i64, half: i64, cr: f64, ci: f64 } -> i64
blocks = if(i < 262144)
| then
    |> butterflies(i, half, k: 0, cr, ci, wr: 1.0, wi: 0.0): _
    |> blocks(i: i + 2 * half, half, cr, ci): r -> r
| else -> i

pub tor stages { width: i64 } -> i64
stages = if(width <= 262144)
| then
    |> idf(v: -2.0 * 3.141592653589793 / @as(f64, @floatFromInt(width))): angle
    |> blocks(i: 0, half: width >> 1, cr: @cos(angle), ci: @sin(angle)): _
    |> stages(width: width * 2): r -> r
| else -> width

// Carry the running sums across passes without regrouping the additions.
pub tor sample { i: i64, sr: f64, si: f64 } -> i64
sample = if(i < 262144)
| then
    |> sample(i: i + 17, sr: sr + data[i].re, si: si + data[i].im): r -> r
| else
    |> std/grid:stored { total[0].re: sr, total[0].im: si }
    |> idv(v: i): r -> r

pub tor passes { p: i64 } -> i64
passes = if(p < 12)
| then
    |> fill(p, i: 0): _
    |> permute(i: 1, prev: 0): _
    |> stages(width: 2): _
    |> sample(i: 0, sr: total[0].re, si: total[0].im): _
    |> passes(p: p + 1): r -> r
| else -> p

pub tor scaled { x: f64 } -> i64
scaled = if(x < 0.0)
| then -> @as(i64, @intFromFloat(x * 100.0 - 0.5))
| else -> @as(i64, @intFromFloat(x * 100.0 + 0.5))

std/grid:stored { total[0].re: 0.0, total[0].im: 0.0 }
    |> passes(p: 0): _
    |> scaled(x: total[0].re): qr
    |> scaled(x: total[0].im): qi
    |> std/io:print.ln("RESULT={{ qr:d }}:{{ qi:d }}")
