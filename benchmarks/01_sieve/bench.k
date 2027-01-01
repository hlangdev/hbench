// HBench 01 · Odd-only sieve · 100 million integers
// Bit k represents 2k + 1. Skip 1 and seed both accumulators with prime 2.
// Adapted from benchmarks/01_sieve/bench.c (24dd672, BSD-3-Clause).

import std/io
import std/field

const { limit: 100000000 }

// p = 2*k+1 runs from 3 through 9999 (sqrt(limit) = 10000).
// The bit for p*p is 2*k*(k+1). Advance p bits per odd multiple.
std/field:new-heap(bits: limit / 2)
| field f |> for(1..5000)
    ! each k |> std/field:test(f, i: k): composite |> if(composite == 0)
        | then |> for(0..(limit / 2 - 1 - 2 * k * (k + 1)) / (2 * k + 1) + 1)
            ! each j |> std/field:set(f, i: 2 * k * (k + 1) + j * (2 * k + 1))
    | done |> capture { count: 1[i64], xsum: 2[i64] }
        ! as a |> for(1..limit / 2)
            ! each k |> std/field:test(f, i: k): marked |> if(marked == 0)
                | then |> captured { count: a.count + 1, xsum: a.xsum ^ @as(i64, @intCast(2 * k + 1)) }
        | captured r |> std/field:free(f)
            |> std/io:print.ln("RESULT={{ r.count:d }}:{{ r.xsum:d }}")
| err e |> std/io:print.ln("ERR {{ e:s }}")
