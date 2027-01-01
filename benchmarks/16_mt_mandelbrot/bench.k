// HBench 16 · Parallel Mandelbrot · 4096 × 4096 pixels
// Interleave rows across 16 workers. Count every iteration as well as pixels.
// Adapted from benchmarks/16_mt_mandelbrot/bench.c (24dd672, BSD-3-Clause).

import std/io
import std/grid
import std/pump
import std/channel
import std/proto
import std/time

const { width: 4096 }
std/grid:new(image, size: 2097152) { bits: 0[u8] }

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
coordinate -> @as(f64, @floatFromInt(pos)) * (2.0 / 4096.0) - offset

pub tor fnv { hash: u64, octet: u8 } -> u64
fnv -> (hash ^ @as(u64, octet)) *% 1099511628211

std/grid:new(partial, size: 16) { inside: 0[i64], iters: 0[i64], digest: 0[u64] }

pub tor row-seed { y: usize } -> u64
row-seed -> @as(u64, 14695981039346656037) ^ (@as(u64, y + 1) *% 0x9E3779B97F4A7C15)

// Worker tid owns rows tid, tid+16, ... and a single result slot.
pub tor render { tid: usize }
render = capture { inside: 0[i64], iters: 0[i64], byte: 0[u8], rh: 0[u64], digest: 0[u64] }
    ! as state |> for(0..256)
        ! each block |> coordinate(pos: tid + block * 16, offset: 1.0): ci
            |> row-seed(y: tid + block * 16): seed
            |> captured { rh: seed }
            |> for(0..width / 2)
                ! each x |> coordinate(pos: x * 2, offset: 1.5): ca
                    |> coordinate(pos: x * 2 + 1, offset: 1.5): cb
                    |> pair(ca, cb, ci, ar: 0.0, ai: 0.0, br: 0.0, bi: 0.0, iter: 0): steps
                    |> captured {
                        inside: state.inside + @as(i64, @intFromBool(steps.left == 256)) + @as(i64, @intFromBool(steps.right == 256)),
                        iters: state.iters + steps.left + steps.right,
                        byte: (state.byte << 2) | (@as(u8, @intFromBool(steps.left == 256)) << 1) | @as(u8, @intFromBool(steps.right == 256))
                    }
                    |> if((x & 3) == 3)
                    | then |> std/grid:stored { image[(tid + block * 16) * 512 + x / 4].bits: state.byte }
                        |> fnv(hash: state.rh, octet: state.byte): next
                        |> captured { rh: next, byte: 0 }
                | done |> captured { digest: state.digest ^ state.rh }
    | captured r |> std/grid:stored { partial[tid].inside: r.inside, partial[tid].iters: r.iters, partial[tid].digest: r.digest }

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
worker = render(tid)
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

capture { inside: 0[i64], iters: 0[i64], digest: 0[u64] }
! as total |> for(0..16)
    ! each t |> captured { inside: total.inside + partial[t].inside, iters: total.iters + partial[t].iters, digest: total.digest ^ partial[t].digest }
| captured result |> std/io:print.ln("RESULT={{ result.inside:d }}:{{ result.iters:d }}:{{ result.digest:d }}")
