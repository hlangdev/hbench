// HBench 17 · Parallel matrix product · 1024 × 1024 doubles
// Give each worker 64 consecutive rows. Sample only after all 16 report back.
// Adapted from benchmarks/17_mt_matmul/bench.c (24dd672, BSD-3-Clause).

import std/io
import std/grid
import std/pump
import std/channel
import std/proto
import std/time

const { n: 1024 }
std/grid:new(a, size: 1048576) { v: 0.0[f64] }
std/grid:new(b, size: 1048576) { v: 0.0[f64] }
std/grid:new(c, size: 1048576) { v: 0.0[f64] }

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

// A named pump owns one OS thread. Each runs one job, then retires.
// Only its owner touches running[tid]. The bounded channel publishes
// completed writes to the reader before reduction.
std/grid:new(running, size: 16) { finished: 0[i64] }
std/proto(Completion) { id: u64 }
std/channel:new(completed, capacity: 16) { completion: Completion }

pub tor live { tid: usize } -> i64
live -> 1 - running[tid].finished

pub tor ticket { tid: usize } -> Completion
ticket -> { id: @as(u64, tid) }

pub tor worker { tid: usize } -> i32
worker = multiply(lo: tid * 64, hi: (tid + 1) * 64)
    |> std/grid:stored { running[tid].finished: 1 }
    |> ticket(tid): msg |> std/channel:send(completed, msg)
    | ok -> 1
    | full -> 0
    | closed -> 0

pub tor wait-all { left: i64 } -> i64
wait-all = if(left == 0)
| then -> 0
| else |> std/channel:recv(completed)
    | some _ |> wait-all(left: left - 1): r -> r
    | none |> std/time:sleep-ms(ms: 1) |> wait-all(left): r -> r
    | closed -> left

std/pump:create(job0)
std/pump(job0)
! step |> worker(tid: 0)
! live |> live(tid: 0)
std/pump:spawn(job0)

std/pump:create(job1)
std/pump(job1)
! step |> worker(tid: 1)
! live |> live(tid: 1)
std/pump:spawn(job1)

std/pump:create(job2)
std/pump(job2)
! step |> worker(tid: 2)
! live |> live(tid: 2)
std/pump:spawn(job2)

std/pump:create(job3)
std/pump(job3)
! step |> worker(tid: 3)
! live |> live(tid: 3)
std/pump:spawn(job3)

std/pump:create(job4)
std/pump(job4)
! step |> worker(tid: 4)
! live |> live(tid: 4)
std/pump:spawn(job4)

std/pump:create(job5)
std/pump(job5)
! step |> worker(tid: 5)
! live |> live(tid: 5)
std/pump:spawn(job5)

std/pump:create(job6)
std/pump(job6)
! step |> worker(tid: 6)
! live |> live(tid: 6)
std/pump:spawn(job6)

std/pump:create(job7)
std/pump(job7)
! step |> worker(tid: 7)
! live |> live(tid: 7)
std/pump:spawn(job7)

std/pump:create(job8)
std/pump(job8)
! step |> worker(tid: 8)
! live |> live(tid: 8)
std/pump:spawn(job8)

std/pump:create(job9)
std/pump(job9)
! step |> worker(tid: 9)
! live |> live(tid: 9)
std/pump:spawn(job9)

std/pump:create(job10)
std/pump(job10)
! step |> worker(tid: 10)
! live |> live(tid: 10)
std/pump:spawn(job10)

std/pump:create(job11)
std/pump(job11)
! step |> worker(tid: 11)
! live |> live(tid: 11)
std/pump:spawn(job11)

std/pump:create(job12)
std/pump(job12)
! step |> worker(tid: 12)
! live |> live(tid: 12)
std/pump:spawn(job12)

std/pump:create(job13)
std/pump(job13)
! step |> worker(tid: 13)
! live |> live(tid: 13)
std/pump:spawn(job13)

std/pump:create(job14)
std/pump(job14)
! step |> worker(tid: 14)
! live |> live(tid: 14)
std/pump:spawn(job14)

std/pump:create(job15)
std/pump(job15)
! step |> worker(tid: 15)
! live |> live(tid: 15)
std/pump:spawn(job15)

wait-all(left: 16): _

// The stride-seven sample continues across row boundaries.
capture { trace: 0.0[f64], sample: 0.0[f64] }
! as sums |> for(0..n)
    ! each i |> captured { trace: sums.trace + c[i * n + i].v }
    | done |> for(0..(n * n + 6) / 7)
        ! each t |> captured { sample: sums.sample + c[t * 7].v }
| captured result |> scaled(value: result.trace): tr
    |> scaled(value: result.sample): sp
    |> std/io:print.ln("RESULT={{ tr:d }}:{{ sp:d }}")
