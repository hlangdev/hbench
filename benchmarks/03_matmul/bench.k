// HBench 03 · Matrix product · 512 × 512 doubles
// Keep each dot product in ascending k order, including the last column.
// Adapted from benchmarks/03_matmul/bench.c (24dd672, BSD-3-Clause).

import std/io
import std/grid

const { n: 512 }
std/grid:new(a, size: 262144) { v: 0.0[f64] }
std/grid:new(b, size: 262144) { v: 0.0[f64] }
std/grid:new(c, size: 262144) { v: 0.0[f64] }

pub tor scaled { value: f64 } -> i64
scaled = if(value < 0.0)
| then -> @as(i64, @intFromFloat(value * 1000000.0 - 0.5))
| else -> @as(i64, @intFromFloat(value * 1000000.0 + 0.5))

for(0..n)
! each i |> for(0..n)
    ! each j |> std/grid:stored {
        a[i * n + j].v: (@as(f64, @floatFromInt(@rem(i * 131 + j * 17, 1024))) - 512.0) / 512.0
    } |> std/grid:stored {
        b[i * n + j].v: (@as(f64, @floatFromInt(@rem(i * 37 + j * 97, 1024))) - 512.0) / 512.0
    }

// Accumulate each row in ascending k order, visiting every column.
pub tor multiply { lo: usize, hi: usize }
multiply = for(lo..hi)
    ! each i |> for(0..n)
        ! each col |> std/grid:stored { c[i * n + col].v: 0.0 }
        | done |> for(0..n)
            ! each k |> for(0..n)
                ! each j |> std/grid:stored { c[i * n + j].v: c[i * n + j].v + a[i * n + k].v * b[k * n + j].v }

multiply(lo: 0, hi: n)

// The stride-seven sample continues across row boundaries.
capture { trace: 0.0[f64], sample: 0.0[f64] }
! as sums |> for(0..n)
    ! each i |> captured { trace: sums.trace + c[i * n + i].v }
    | done |> for(0..(n * n + 6) / 7)
        ! each t |> captured { sample: sums.sample + c[t * 7].v }
| captured result |> scaled(value: result.trace): tr
    |> scaled(value: result.sample): sp
    |> std/io:print.ln("RESULT={{ tr:d }}:{{ sp:d }}")
