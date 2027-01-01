// HBench 06 · SHA-256 · 128 MiB
// Stream the input in 1 MiB passes and print the final digest in hexadecimal.
// Adapted from benchmarks/06_sha256/bench.c (24dd672, BSD-3-Clause).

import std/io
import std/grid

std/grid:new(data, size: 1048640) { b: 0[u8] }
std/grid:new(kt, size: 64) { v: 0[u32] }
std/grid:new(w, size: 64) { v: 0[u32] }
std/grid:new(hh, size: 8) { v: 0[u32] }
std/grid:new(digest, size: 32) { b: 0[u8] }

std/grid:stored {
    kt[0].v: 0x428a2f98, kt[1].v: 0x71374491, kt[2].v: 0xb5c0fbcf, kt[3].v: 0xe9b5dba5,
    kt[4].v: 0x3956c25b, kt[5].v: 0x59f111f1, kt[6].v: 0x923f82a4, kt[7].v: 0xab1c5ed5,
    kt[8].v: 0xd807aa98, kt[9].v: 0x12835b01, kt[10].v: 0x243185be, kt[11].v: 0x550c7dc3,
    kt[12].v: 0x72be5d74, kt[13].v: 0x80deb1fe, kt[14].v: 0x9bdc06a7, kt[15].v: 0xc19bf174,
    kt[16].v: 0xe49b69c1, kt[17].v: 0xefbe4786, kt[18].v: 0x0fc19dc6, kt[19].v: 0x240ca1cc,
    kt[20].v: 0x2de92c6f, kt[21].v: 0x4a7484aa, kt[22].v: 0x5cb0a9dc, kt[23].v: 0x76f988da,
    kt[24].v: 0x983e5152, kt[25].v: 0xa831c66d, kt[26].v: 0xb00327c8, kt[27].v: 0xbf597fc7,
    kt[28].v: 0xc6e00bf3, kt[29].v: 0xd5a79147, kt[30].v: 0x06ca6351, kt[31].v: 0x14292967,
    kt[32].v: 0x27b70a85, kt[33].v: 0x2e1b2138, kt[34].v: 0x4d2c6dfc, kt[35].v: 0x53380d13,
    kt[36].v: 0x650a7354, kt[37].v: 0x766a0abb, kt[38].v: 0x81c2c92e, kt[39].v: 0x92722c85,
    kt[40].v: 0xa2bfe8a1, kt[41].v: 0xa81a664b, kt[42].v: 0xc24b8b70, kt[43].v: 0xc76c51a3,
    kt[44].v: 0xd192e819, kt[45].v: 0xd6990624, kt[46].v: 0xf40e3585, kt[47].v: 0x106aa070,
    kt[48].v: 0x19a4c116, kt[49].v: 0x1e376c08, kt[50].v: 0x2748774c, kt[51].v: 0x34b0bcb5,
    kt[52].v: 0x391c0cb3, kt[53].v: 0x4ed8aa4a, kt[54].v: 0x5b9cca4f, kt[55].v: 0x682e6ff3,
    kt[56].v: 0x748f82ee, kt[57].v: 0x78a5636f, kt[58].v: 0x84c87814, kt[59].v: 0x8cc70208,
    kt[60].v: 0x90befffa, kt[61].v: 0xa4506ceb, kt[62].v: 0xbef9a3f7, kt[63].v: 0xc67178f2
}
std/grid:stored {
    hh[0].v: 0x6a09e667, hh[1].v: 0xbb67ae85, hh[2].v: 0x3c6ef372, hh[3].v: 0xa54ff53a,
    hh[4].v: 0x510e527f, hh[5].v: 0x9b05688c, hh[6].v: 0x1f83d9ab, hh[7].v: 0x5be0cd19
}

pub tor idvu { v: u32 } -> u32
idvu -> v

pub tor step { t: usize, a: u32, b: u32, c: u32, d: u32, e: u32, f: u32, g: u32, h: u32 } -> { nexta: u32, nexte: u32 }
step = idvu(v: ((e >> @as(u5, 6)) +% (e << @as(u5, 26))) ^ ((e >> @as(u5, 11)) +% (e << @as(u5, 21))) ^ ((e >> @as(u5, 25)) +% (e << @as(u5, 7)))): s1
    |> idvu(v: (e & f) ^ ((e ^ 0xFFFFFFFF) & g)): ch
    |> idvu(v: h +% s1 +% ch +% kt[t].v +% w[t].v): t1
    |> idvu(v: ((a >> @as(u5, 2)) +% (a << @as(u5, 30))) ^ ((a >> @as(u5, 13)) +% (a << @as(u5, 19))) ^ ((a >> @as(u5, 22)) +% (a << @as(u5, 10)))): s0
    |> idvu(v: (a & b) ^ (a & c) ^ (b & c)): mj
    |> idvu(v: s0 +% mj): t2 -> { nexta: t1 +% t2, nexte: d +% t1 }

// Keep the working words on the loop edge until the block is complete.
pub tor rnd { t: usize, a: u32, b: u32, c: u32, d: u32, e: u32, f: u32, g: u32, h: u32 } -> i64
rnd = if(t < 64)
| then
    |> step(t, a, b, c, d, e, f, g, h): p0
    |> step(t: t + 1, a: p0.nexta, b: a, c: b, d: c, e: p0.nexte, f: e, g: f, h: g): p1
    |> step(t: t + 2, a: p1.nexta, b: p0.nexta, c: a, d: b, e: p1.nexte, f: p0.nexte, g: e, h: f): p2
    |> step(t: t + 3, a: p2.nexta, b: p1.nexta, c: p0.nexta, d: a, e: p2.nexte, f: p1.nexte, g: p0.nexte, h: e): p3
    |> step(t: t + 4, a: p3.nexta, b: p2.nexta, c: p1.nexta, d: p0.nexta, e: p3.nexte, f: p2.nexte, g: p1.nexte, h: p0.nexte): p4
    |> step(t: t + 5, a: p4.nexta, b: p3.nexta, c: p2.nexta, d: p1.nexta, e: p4.nexte, f: p3.nexte, g: p2.nexte, h: p1.nexte): p5
    |> step(t: t + 6, a: p5.nexta, b: p4.nexta, c: p3.nexta, d: p2.nexta, e: p5.nexte, f: p4.nexte, g: p3.nexte, h: p2.nexte): p6
    |> step(t: t + 7, a: p6.nexta, b: p5.nexta, c: p4.nexta, d: p3.nexta, e: p6.nexte, f: p5.nexte, g: p4.nexte, h: p3.nexte): p7
    |> rnd(t: t + 8, a: p7.nexta, b: p6.nexta, c: p5.nexta, d: p4.nexta, e: p7.nexte, f: p6.nexte, g: p5.nexte, h: p4.nexte): r -> r
| else |> std/grid:stored {
    hh[0].v: hh[0].v +% a,
    hh[1].v: hh[1].v +% b,
    hh[2].v: hh[2].v +% c,
    hh[3].v: hh[3].v +% d,
    hh[4].v: hh[4].v +% e,
    hh[5].v: hh[5].v +% f,
    hh[6].v: hh[6].v +% g,
    hh[7].v: hh[7].v +% h
} -> 0

pub tor compress { off: usize } -> i64
compress = for(0..16)
! each i |> std/grid:stored { w[i].v: (@as(u32, data[off + i * 4].b) << 24) +% (@as(u32, data[off + i * 4 + 1].b) << 16) +% (@as(u32, data[off + i * 4 + 2].b) << 8) +% @as(u32, data[off + i * 4 + 3].b) }
| done |> for(0..12)
    ! each i |> idvu(v: w[i * 4 + 1].v): x0
        |> idvu(v: w[i * 4 + 14].v): y0
        |> idvu(v: ((x0 >> 7) +% (x0 << 25)) ^ ((x0 >> 18) +% (x0 << 14)) ^ (x0 >> 3)): s00
        |> idvu(v: ((y0 >> 17) +% (y0 << 15)) ^ ((y0 >> 19) +% (y0 << 13)) ^ (y0 >> 10)): s10
        |> std/grid:stored { w[i * 4 + 16].v: w[i * 4 + 0].v +% s00 +% w[i * 4 + 9].v +% s10 }
        |> idvu(v: w[i * 4 + 2].v): x1
        |> idvu(v: w[i * 4 + 15].v): y1
        |> idvu(v: ((x1 >> 7) +% (x1 << 25)) ^ ((x1 >> 18) +% (x1 << 14)) ^ (x1 >> 3)): s01
        |> idvu(v: ((y1 >> 17) +% (y1 << 15)) ^ ((y1 >> 19) +% (y1 << 13)) ^ (y1 >> 10)): s11
        |> std/grid:stored { w[i * 4 + 17].v: w[i * 4 + 1].v +% s01 +% w[i * 4 + 10].v +% s11 }
        |> idvu(v: w[i * 4 + 3].v): x2
        |> idvu(v: w[i * 4 + 16].v): y2
        |> idvu(v: ((x2 >> 7) +% (x2 << 25)) ^ ((x2 >> 18) +% (x2 << 14)) ^ (x2 >> 3)): s02
        |> idvu(v: ((y2 >> 17) +% (y2 << 15)) ^ ((y2 >> 19) +% (y2 << 13)) ^ (y2 >> 10)): s12
        |> std/grid:stored { w[i * 4 + 18].v: w[i * 4 + 2].v +% s02 +% w[i * 4 + 11].v +% s12 }
        |> idvu(v: w[i * 4 + 4].v): x3
        |> idvu(v: w[i * 4 + 17].v): y3
        |> idvu(v: ((x3 >> 7) +% (x3 << 25)) ^ ((x3 >> 18) +% (x3 << 14)) ^ (x3 >> 3)): s03
        |> idvu(v: ((y3 >> 17) +% (y3 << 15)) ^ ((y3 >> 19) +% (y3 << 13)) ^ (y3 >> 10)): s13
        |> std/grid:stored { w[i * 4 + 19].v: w[i * 4 + 3].v +% s03 +% w[i * 4 + 12].v +% s13 }
    | done |> rnd(t: 0, a: hh[0].v, b: hh[1].v, c: hh[2].v, d: hh[3].v, e: hh[4].v, f: hh[5].v, g: hh[6].v, h: hh[7].v): r -> r

for(0..1048576)
! each i |> std/grid:stored { data[i].b: @as(u8, @intCast(((i * 31 + 17) ^ (i >> 7)) & 255)) }

for(0..128)
! each _ |> for(0..16384)
    ! each block |> compress(off: block * 64): _

// The input is block aligned. Append a single padding block in the zeroed tail.
std/grid:stored { data[1048576].b: 128 }
for(0..8)
! each i |> std/grid:stored { data[1048639 - i].b: @as(u8, @truncate(@as(u64, 128 * 1048576 * 8) >> @as(u6, @intCast(i * 8)))) }
compress(off: 1048576): _

for(0..32)
! each i |> std/grid:stored { digest[i].b: @as(u8, @truncate(hh[i >> 2].v >> @as(u5, @intCast(24 - (i & 3) * 8)))) }

std/grid:new(hexbuf, size: 64) { b: 0[u8] }
std/grid:slice(hextext) { hexbuf.b }

pub tor digit { x: u8 } -> u8
digit = if(x < 10)
| then -> x + 48
| else -> x + 87

for(0..32)
! each j |> digit(x: digest[j].b >> 4): hi
    |> digit(x: digest[j].b & 15): lo
    |> std/grid:stored { hexbuf[j * 2].b: hi, hexbuf[j * 2 + 1].b: lo }

std/io:print.ln("RESULT={{ hextext:s }}")
