// HBench 05 · Quicksort · two million unsigned keys
// Hoare partitioning with scalar scans. Both cursors stop on equal keys.
// Adapted from benchmarks/05_quicksort/bench.c (24dd672, BSD-3-Clause).

import std/io
import std/grid

std/grid:new(data, size: 2000000) { v: 0[u64] }
std/grid:new(stack, size: 128) { lo: 0[i64], hi: 0[i64] }

pub tor word { v: u64 } -> u64
word -> v

pub tor mix { x: u64 } -> u64
mix = word(v: x +% 11400714819323198485): z
    |> word(v: (z ^ (z >> 30)) *% 13787848793156543929): a
    |> word(v: (a ^ (a >> 27)) *% 10723151780598845931): b -> b ^ (b >> 31)

pub tor fill { i: i64, seed: u64 } -> i64
fill = if(i < 2000000)
| then |> mix(x: seed): value
    |> std/grid:stored { data[i].v: value }
    |> fill(i: i + 1, seed: seed +% 11400714819323198485): r -> r
| else -> i

pub tor shift { j: i64, lo: i64, key: u64 } -> i64
shift = if(j > lo and data[j - 1].v > key)
| then |> std/grid:stored { data[j].v: data[j - 1].v }
    |> shift(j: j - 1, lo, key): r -> r
| else |> std/grid:stored { data[j].v: key } -> j

pub tor insertion { lo: i64, hi: i64, i: i64 } -> i64
insertion = if(i <= hi)
| then |> shift(j: i, lo, key: data[i].v): _
    |> insertion(lo, hi, i: i + 1): r -> r
| else -> i

pub tor swap { i: i64, j: i64 } -> i64
swap = word(v: data[i].v): tmp
    |> std/grid:stored { data[i].v: data[j].v, data[j].v: tmp } -> i

pub tor order { i: i64, j: i64 } -> i64
order = if(data[j].v < data[i].v)
| then |> swap(i, j): r -> r
| else -> i

pub tor left { i: i64, pivot: u64 } -> i64
left = if(data[i].v < pivot)
| then |> left(i: i + 1, pivot): r -> r
| else -> i

pub tor right { j: i64, pivot: u64 } -> i64
right = if(data[j].v > pivot)
| then |> right(j: j - 1, pivot): r -> r
| else -> j

pub tor partition { lo: i64, hi: i64, pivot: u64 } -> i64
partition = left(i: lo, pivot): i
    |> right(j: hi, pivot): j
    |> if(i < j)
        | then |> swap(i, j): _
            |> partition(lo: i + 1, hi: j - 1, pivot): r -> r
        | else -> j

// Keep the smaller partition on top, including the right side on ties.
pub tor split { lo: i64, hi: i64, mid: i64, sp: i64 } -> i64
split = order(i: lo, j: mid): _
    |> order(i: lo, j: hi): _
    |> order(i: mid, j: hi): _
    |> partition(lo, hi, pivot: data[mid].v): j
    |> if(j - lo < hi - (j + 1))
        | then |> std/grid:stored { stack[sp].lo: j + 1, stack[sp].hi: hi, stack[sp + 1].lo: lo, stack[sp + 1].hi: j } -> sp + 1
        | else |> std/grid:stored { stack[sp].lo: lo, stack[sp].hi: j, stack[sp + 1].lo: j + 1, stack[sp + 1].hi: hi } -> sp + 1

pub tor process { sp: i64, lo: i64, hi: i64 } -> i64
process = if(hi - lo <= 16)
| then |> insertion(lo, hi, i: lo + 1): _ -> sp - 1
| else |> split(lo, hi, mid: lo + ((hi - lo) >> 1), sp): r -> r

pub tor quicksort { sp: i64 } -> i64
quicksort = if(sp >= 0)
| then |> process(sp, lo: stack[sp].lo, hi: stack[sp].hi): next
    |> quicksort(sp: next): r -> r
| else -> sp

pub tor indexval { v: i64 } -> i64
indexval -> v

pub tor sorted { i: i64 } -> i64
sorted = if(i < 2000000 and data[i - 1].v <= data[i].v)
| then |> sorted(i: i + 1): r -> r
| else |> indexval(v: if (i == 2000000) 1 else 0): r -> r

fill(i: 0, seed: 1311768467463790320): _
std/grid:stored { stack[0].lo: 0, stack[0].hi: 1999999 }
quicksort(sp: 0): _
sorted(i: 1): ok
    |> word(v: data[0].v): first
    |> word(v: data[1000000].v): middle
    |> word(v: data[1999999].v): last
    |> std/io:print.ln("RESULT={{ ok:d }}:{{ first:d }}:{{ middle:d }}:{{ last:d }}")
