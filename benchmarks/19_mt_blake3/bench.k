// HBench 19 · Parallel BLAKE3 · 64 tasks
// Keep worker scratch space separate and reduce the output bytes in task order.
// Adapted from benchmarks/19_mt_blake3/bench.c (24dd672, BSD-3-Clause).

import std/io
import std/grid
import std/pump
import std/channel
import std/proto
import std/tree
import std/time

std/grid:new(data, size: 4194304) { b: 0[u8] }
std/grid:slice(view) { data.b }
std/grid:new(iv, size: 8) { v: 0[u32] }

// A worker uses 16 words in each scratch column. Use a 64-word stride between
// writers even when the column starts partway through a 128-byte line.
std/grid:new(cv, size: 1024) { v: 0[u32] }
std/grid:new(msg, size: 1024) { v: 0[u32] }
std/grid:new(stack, size: 4096) { v: 0[u32] }
// One stack pointer per worker, spaced by 128 bytes on 64-bit targets.
std/grid:new(depth, size: 256) { n: 0[usize] }
std/grid:new(digest, size: 32) { b: 0[u8] }
std/grid:new(results, size: 2048) { b: 0[u8] }

std/grid:stored {
    iv[0].v: 0x6a09e667, iv[1].v: 0xbb67ae85, iv[2].v: 0x3c6ef372, iv[3].v: 0xa54ff53a,
    iv[4].v: 0x510e527f, iv[5].v: 0x9b05688c, iv[6].v: 0x1f83d9ab, iv[7].v: 0x5be0cd19
}

pub tor word { v: u32 } -> u32
word -> v

// Four words travel together as values between column and diagonal mixes.
std/tree:node(Quad) { a: u32, b: u32, c: u32, d: u32 }

pub tor quad { a: u32, b: u32, c: u32, d: u32 } -> Quad
quad -> { a, b, c, d }

pub tor mix { a: u32, b: u32, c: u32, d: u32, x: u32, y: u32 } -> Quad
mix = word(v: a +% b +% x): a1
    |> word(v: d ^ a1): dx
    |> word(v: (dx >> 16) +% (dx << 16)): d1
    |> word(v: c +% d1): c1
    |> word(v: b ^ c1): bx
    |> word(v: (bx >> 12) +% (bx << 20)): b1
    |> word(v: a1 +% b1 +% y): a2
    |> word(v: d1 ^ a2): dy
    |> word(v: (dy >> 8) +% (dy << 24)): d2
    |> word(v: c1 +% d2): c2
    |> word(v: b1 ^ c2): by
    |> word(v: (by >> 7) +% (by << 25)): b2 -> { a: a2, b: b2, c: c2, d: d2 }

// m0..m3 hold the sixteen input words in order. Each round selects its
// pairs using the next power of MSG_PERM from the reference implementation.
pub tor compress { p: usize, counter: u64, flags: u32, m0: Quad, m1: Quad, m2: Quad, m3: Quad } -> i64
compress = quad(a: cv[p + 0].v, b: cv[p + 1].v, c: cv[p + 2].v, d: cv[p + 3].v): v0
    |> quad(a: cv[p + 4].v, b: cv[p + 5].v, c: cv[p + 6].v, d: cv[p + 7].v): v1
    |> quad(a: iv[0].v, b: iv[1].v, c: iv[2].v, d: iv[3].v): v2
    |> quad(a: @as(u32, @truncate(counter)), b: @as(u32, @truncate(counter >> 32)), c: 64, d: flags): v3
    // Round 1
    |> mix(v0.a, b: v1.a, c: v2.a, d: v3.a, x: m0.a, y: m0.b): c1_0
    |> mix(a: v0.b, v1.b, c: v2.b, d: v3.b, x: m0.c, y: m0.d): c1_1
    |> mix(a: v0.c, b: v1.c, v2.c, d: v3.c, x: m1.a, y: m1.b): c1_2
    |> mix(a: v0.d, b: v1.d, c: v2.d, v3.d, x: m1.c, y: m1.d): c1_3
    |> mix(c1_0.a, c1_1.b, c1_2.c, c1_3.d, x: m2.a, y: m2.b): d1_0
    |> mix(c1_1.a, c1_2.b, c1_3.c, c1_0.d, x: m2.c, y: m2.d): d1_1
    |> mix(c1_2.a, c1_3.b, c1_0.c, c1_1.d, x: m3.a, y: m3.b): d1_2
    |> mix(c1_3.a, c1_0.b, c1_1.c, c1_2.d, x: m3.c, y: m3.d): d1_3
    // Round 2
    |> mix(d1_0.a, d1_3.b, d1_2.c, d1_1.d, x: m0.c, y: m1.c): c2_0
    |> mix(d1_1.a, d1_0.b, d1_3.c, d1_2.d, x: m0.d, y: m2.c): c2_1
    |> mix(d1_2.a, d1_1.b, d1_0.c, d1_3.d, x: m1.d, y: m0.a): c2_2
    |> mix(d1_3.a, d1_2.b, d1_1.c, d1_0.d, x: m1.a, y: m3.b): c2_3
    |> mix(c2_0.a, c2_1.b, c2_2.c, c2_3.d, x: m0.b, y: m2.d): d2_0
    |> mix(c2_1.a, c2_2.b, c2_3.c, c2_0.d, x: m3.a, y: m1.b): d2_1
    |> mix(c2_2.a, c2_3.b, c2_0.c, c2_1.d, x: m2.b, y: m3.c): d2_2
    |> mix(c2_3.a, c2_0.b, c2_1.c, c2_2.d, x: m3.d, y: m2.a): d2_3
    // Round 3
    |> mix(d2_0.a, d2_3.b, d2_2.c, d2_1.d, x: m0.d, y: m1.a): c3_0
    |> mix(d2_1.a, d2_0.b, d2_3.c, d2_2.d, x: m2.c, y: m3.a): c3_1
    |> mix(d2_2.a, d2_1.b, d2_0.c, d2_3.d, x: m3.b, y: m0.c): c3_2
    |> mix(d2_3.a, d2_2.b, d2_1.c, d2_0.d, x: m1.d, y: m3.c): c3_3
    |> mix(c3_0.a, c3_1.b, c3_2.c, c3_3.d, x: m1.c, y: m1.b): d3_0
    |> mix(c3_1.a, c3_2.b, c3_3.c, c3_0.d, x: m2.b, y: m0.a): d3_1
    |> mix(c3_2.a, c3_3.b, c3_0.c, c3_1.d, x: m2.d, y: m3.d): d3_2
    |> mix(c3_3.a, c3_0.b, c3_1.c, c3_2.d, x: m2.a, y: m0.b): d3_3
    // Round 4
    |> mix(d3_0.a, d3_3.b, d3_2.c, d3_1.d, x: m2.c, y: m1.d): c4_0
    |> mix(d3_1.a, d3_0.b, d3_3.c, d3_2.d, x: m3.a, y: m2.b): c4_1
    |> mix(d3_2.a, d3_1.b, d3_0.c, d3_3.d, x: m3.c, y: m0.d): c4_2
    |> mix(d3_3.a, d3_2.b, d3_1.c, d3_0.d, x: m3.b, y: m3.d): c4_3
    |> mix(c4_0.a, c4_1.b, c4_2.c, c4_3.d, x: m1.a, y: m0.a): d4_0
    |> mix(c4_1.a, c4_2.b, c4_3.c, c4_0.d, x: m2.d, y: m0.c): d4_1
    |> mix(c4_2.a, c4_3.b, c4_0.c, c4_1.d, x: m1.b, y: m2.a): d4_2
    |> mix(c4_3.a, c4_0.b, c4_1.c, c4_2.d, x: m0.b, y: m1.c): d4_3
    // Round 5
    |> mix(d4_0.a, d4_3.b, d4_2.c, d4_1.d, x: m3.a, y: m3.b): c5_0
    |> mix(d4_1.a, d4_0.b, d4_3.c, d4_2.d, x: m2.b, y: m2.d): c5_1
    |> mix(d4_2.a, d4_1.b, d4_0.c, d4_3.d, x: m3.d, y: m2.c): c5_2
    |> mix(d4_3.a, d4_2.b, d4_1.c, d4_0.d, x: m3.c, y: m2.a): c5_3
    |> mix(c5_0.a, c5_1.b, c5_2.c, c5_3.d, x: m1.d, y: m0.c): d5_0
    |> mix(c5_1.a, c5_2.b, c5_3.c, c5_0.d, x: m1.b, y: m0.d): d5_1
    |> mix(c5_2.a, c5_3.b, c5_0.c, c5_1.d, x: m0.a, y: m0.b): d5_2
    |> mix(c5_3.a, c5_0.b, c5_1.c, c5_2.d, x: m1.c, y: m1.a): d5_3
    // Round 6
    |> mix(d5_0.a, d5_3.b, d5_2.c, d5_1.d, x: m2.b, y: m3.c): c6_0
    |> mix(d5_1.a, d5_0.b, d5_3.c, d5_2.d, x: m2.d, y: m1.b): c6_1
    |> mix(d5_2.a, d5_1.b, d5_0.c, d5_3.d, x: m2.a, y: m3.a): c6_2
    |> mix(d5_3.a, d5_2.b, d5_1.c, d5_0.d, x: m3.d, y: m0.b): c6_3
    |> mix(c6_0.a, c6_1.b, c6_2.c, c6_3.d, x: m3.b, y: m0.d): d6_0
    |> mix(c6_1.a, c6_2.b, c6_3.c, c6_0.d, x: m0.a, y: m2.c): d6_1
    |> mix(c6_2.a, c6_3.b, c6_0.c, c6_1.d, x: m0.c, y: m1.c): d6_2
    |> mix(c6_3.a, c6_0.b, c6_1.c, c6_2.d, x: m1.a, y: m1.d): d6_3
    // Round 7
    |> mix(d6_0.a, d6_3.b, d6_2.c, d6_1.d, x: m2.d, y: m3.d): c7_0
    |> mix(d6_1.a, d6_0.b, d6_3.c, d6_2.d, x: m1.b, y: m0.a): c7_1
    |> mix(d6_2.a, d6_1.b, d6_0.c, d6_3.d, x: m0.b, y: m2.b): c7_2
    |> mix(d6_3.a, d6_2.b, d6_1.c, d6_0.d, x: m2.a, y: m1.c): c7_3
    |> mix(c7_0.a, c7_1.b, c7_2.c, c7_3.d, x: m3.c, y: m2.c): d7_0
    |> mix(c7_1.a, c7_2.b, c7_3.c, c7_0.d, x: m0.c, y: m3.a): d7_1
    |> mix(c7_2.a, c7_3.b, c7_0.c, c7_1.d, x: m0.d, y: m1.a): d7_2
    |> mix(c7_3.a, c7_0.b, c7_1.c, c7_2.d, x: m1.d, y: m3.b): d7_3
    |> std/grid:stored {
        cv[p + 8].v: d7_2.c ^ cv[p + 0].v,
        cv[p + 9].v: d7_3.c ^ cv[p + 1].v,
        cv[p + 10].v: d7_0.c ^ cv[p + 2].v,
        cv[p + 11].v: d7_1.c ^ cv[p + 3].v,
        cv[p + 12].v: d7_1.d ^ cv[p + 4].v,
        cv[p + 13].v: d7_2.d ^ cv[p + 5].v,
        cv[p + 14].v: d7_3.d ^ cv[p + 6].v,
        cv[p + 15].v: d7_0.d ^ cv[p + 7].v
    }
        |> std/grid:stored {
            cv[p + 0].v: d7_0.a ^ d7_2.c,
            cv[p + 1].v: d7_1.a ^ d7_3.c,
            cv[p + 2].v: d7_2.a ^ d7_0.c,
            cv[p + 3].v: d7_3.a ^ d7_1.c,
            cv[p + 4].v: d7_3.b ^ d7_1.d,
            cv[p + 5].v: d7_0.b ^ d7_2.d,
            cv[p + 6].v: d7_1.b ^ d7_3.d,
            cv[p + 7].v: d7_2.b ^ d7_0.d
        } -> 0

pub tor block-flags { b: usize } -> u32
block-flags = if(b == 0)
| then -> 1
| else |> if(b == 15)
    | then -> 2
    | else -> 0

pub tor load-word { pos: usize } -> u32
load-word = word(v: @as(u32, view[pos]) +% (@as(u32, view[pos + 1]) << 8) +% (@as(u32, view[pos + 2]) << 16) +% (@as(u32, view[pos + 3]) << 24)): r -> r

// Load a little-endian block into value records without staging it in msg.
pub tor load-quad { pos: usize } -> Quad
load-quad = load-word(pos): a
    |> load-word(pos: pos + 4): b
    |> load-word(pos: pos + 8): c
    |> load-word(pos: pos + 12): d -> { a, b, c, d }

pub tor chunk { p: usize, off: usize, counter: u64 } -> i64
chunk = for(0..8)
! each i |> std/grid:stored { cv[p + i].v: iv[i].v }
| done |> for(0..16)
    ! each b |> load-quad(pos: off + b * 64): m0
        |> load-quad(pos: off + b * 64 + 16): m1
        |> load-quad(pos: off + b * 64 + 32): m2
        |> load-quad(pos: off + b * 64 + 48): m3
        |> block-flags(b): fl
        |> compress(p, counter, flags: fl, m0, m1, m2, m3): _
    | done -> 0

// The pinned benchmark tests the shifting merge count at each level.
// At the last pop the count has fallen to two, so this yields PARENT.
pub tor parent-flags { total: usize, remaining: usize } -> u32
parent-flags = if(total == 4096)
| then |> if(remaining == 0)
    | then -> 12
    | else -> 4
| else -> 4

pub tor merge { tid: usize, p: usize, base: usize, total: usize } -> i64
merge = if((total & 1) == 0)
| then |> std/grid:stored { depth[tid * 16].n: depth[tid * 16].n - 1 }
    |> for(0..8)
        ! each i |> std/grid:stored {
                msg[p + i].v: stack[base + depth[tid * 16].n * 8 + i].v,
                msg[p + 8 + i].v: cv[p + i].v
            }
            |> std/grid:stored { cv[p + i].v: iv[i].v }
        | done |> parent-flags(total, remaining: depth[tid * 16].n): fl
            |> quad(a: msg[p + 0].v, b: msg[p + 1].v, c: msg[p + 2].v, d: msg[p + 3].v): m0
            |> quad(a: msg[p + 4].v, b: msg[p + 5].v, c: msg[p + 6].v, d: msg[p + 7].v): m1
            |> quad(a: msg[p + 8].v, b: msg[p + 9].v, c: msg[p + 10].v, d: msg[p + 11].v): m2
            |> quad(a: msg[p + 12].v, b: msg[p + 13].v, c: msg[p + 14].v, d: msg[p + 15].v): m3
            |> compress(p, counter: 0, flags: fl, m0, m1, m2, m3): _
            |> merge(tid, p, base, total: total >> 1): r -> r
| else |> for(0..8)
    ! each j |> std/grid:stored { stack[base + depth[tid * 16].n * 8 + j].v: cv[p + j].v }
    | done |> std/grid:stored { depth[tid * 16].n: depth[tid * 16].n + 1 } -> 0

for(0..4194304)
! each i |> std/grid:stored { data[i].b: @as(u8, @intCast(((i * 31 + 17) ^ (i >> 7)) & 255)) }

// Each pump drives one worker on its own OS thread. The 16-word regions
// and 32-entry CV stacks are disjoint. Only the input and constants are shared.
std/grid:new(finished, size: 16) { v: 0[i64] }
std/proto(Completion) {
    id: u64
}
std/channel:new(completions, capacity: 16) { completed: Completion }

pub tor ticket { tid: usize } -> Completion
ticket -> { id: tid }

pub tor live { tid: usize } -> i64
live -> 1 - finished[tid].v

pub tor task { tid: usize, id: usize } -> i64
task = std/grid:stored { depth[tid * 16].n: 0 }
    |> for(0..4096)
        ! each i |> chunk(p: tid * 64, off: i * 1024, counter: id * 4096 + i): _
            |> merge(tid, p: tid * 64, base: tid * 256, total: i + 1): _
        | done |> for(0..32)
            ! each j |> std/grid:stored { results[id * 32 + j].b: @as(u8, @truncate(stack[tid * 256 + (j >> 2)].v >> @as(u5, @intCast((j & 3) * 8)))) }
            | done -> 0

pub tor worker { tid: usize } -> i32
worker = for(0..4)
! each k |> task(tid, id: tid + 16 * k): _
| done |> ticket(tid): t |> std/channel:send(completions, t)
    | ok |> std/grid:stored { finished[tid].v: 1 } -> 1
    | full -> 0
    | closed -> 0

std/pump:create(lane0)
std/pump(lane0)
! step |> worker(tid: 0)
! live |> live(tid: 0)
std/pump:spawn(lane0)

std/pump:create(lane1)
std/pump(lane1)
! step |> worker(tid: 1)
! live |> live(tid: 1)
std/pump:spawn(lane1)

std/pump:create(lane2)
std/pump(lane2)
! step |> worker(tid: 2)
! live |> live(tid: 2)
std/pump:spawn(lane2)

std/pump:create(lane3)
std/pump(lane3)
! step |> worker(tid: 3)
! live |> live(tid: 3)
std/pump:spawn(lane3)

std/pump:create(lane4)
std/pump(lane4)
! step |> worker(tid: 4)
! live |> live(tid: 4)
std/pump:spawn(lane4)

std/pump:create(lane5)
std/pump(lane5)
! step |> worker(tid: 5)
! live |> live(tid: 5)
std/pump:spawn(lane5)

std/pump:create(lane6)
std/pump(lane6)
! step |> worker(tid: 6)
! live |> live(tid: 6)
std/pump:spawn(lane6)

std/pump:create(lane7)
std/pump(lane7)
! step |> worker(tid: 7)
! live |> live(tid: 7)
std/pump:spawn(lane7)

std/pump:create(lane8)
std/pump(lane8)
! step |> worker(tid: 8)
! live |> live(tid: 8)
std/pump:spawn(lane8)

std/pump:create(lane9)
std/pump(lane9)
! step |> worker(tid: 9)
! live |> live(tid: 9)
std/pump:spawn(lane9)

std/pump:create(lane10)
std/pump(lane10)
! step |> worker(tid: 10)
! live |> live(tid: 10)
std/pump:spawn(lane10)

std/pump:create(lane11)
std/pump(lane11)
! step |> worker(tid: 11)
! live |> live(tid: 11)
std/pump:spawn(lane11)

std/pump:create(lane12)
std/pump(lane12)
! step |> worker(tid: 12)
! live |> live(tid: 12)
std/pump:spawn(lane12)

std/pump:create(lane13)
std/pump(lane13)
! step |> worker(tid: 13)
! live |> live(tid: 13)
std/pump:spawn(lane13)

std/pump:create(lane14)
std/pump(lane14)
! step |> worker(tid: 14)
! live |> live(tid: 14)
std/pump:spawn(lane14)

std/pump:create(lane15)
std/pump(lane15)
! step |> worker(tid: 15)
! live |> live(tid: 15)
std/pump:spawn(lane15)

// One completion per worker publishes all four output slots.
pub tor collect { left: usize } -> i64
collect = if(left > 0)
| then |> std/channel:recv(completions)
    | some t |> collect(left: left - 1): r -> r
    | none |> std/time:sleep-us(us: 100) |> collect(left): r -> r
    | closed -> 0
| else -> 1

collect(left: 16): _

std/grid:new(hexbuf, size: 64) { b: 0[u8] }
std/grid:slice(hextext) { hexbuf.b }

pub tor digit { x: u8 } -> u8
digit = if(x < 10)
| then -> x + 48
| else -> x + 87

// Reduce bytes in task order, independent of completion order.
capture { fnv: 14695981039346656037[u64] }
! as a |> for(0..2048)
    ! each i |> std/grid:stored { digest[i & 31].b: digest[i & 31].b ^ results[i].b }
        |> captured { fnv: (a.fnv ^ @as(u64, results[i].b)) *% 1099511628211 }
| captured result |> for(0..32)
    ! each j |> digit(x: digest[j].b >> 4): hi
        |> digit(x: digest[j].b & 15): lo
        |> std/grid:stored { hexbuf[j * 2].b: hi, hexbuf[j * 2 + 1].b: lo }
    | done |> std/io:print.ln("RESULT={{ hextext:s }}:{{ result.fnv:d }}")
