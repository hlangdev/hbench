// HBench 13 · LZ77 · 16 MiB round trip
// Verify the entire decoded buffer before reporting its hash and compressed size.
// Adapted from benchmarks/13_lz77/bench.c (24dd672, BSD-3-Clause).

import std/io
import std/grid

pub tor size { v: usize } -> usize
size -> v

pub tor word { v: u64 } -> u64
word -> v

// SplitMix64 after adding the Weyl increment to the generator state.
pub tor mix { z: u64 } -> u64
mix = word(v: (z ^ (z >> 30)) *% 0xBF58476D1CE4E5B9): a
    |> word(v: (a ^ (a >> 27)) *% 0x94D049BB133111EB): b -> b ^ (b >> 31)

std/grid:new(src, size: 16777216) { b: 0[u8] }
std/grid:new(comp, size: 17301568) { b: 0[u8] }
std/grid:new(dec, size: 16777216) { b: 0[u8] }
std/grid:new(ht, size: 65536) { pos: 0[u32] }

// Corpus writes are clipped to the remaining input. Each literal adds one
// header per 128 bytes and each match saves at least one byte, covering
// the preceding partial literal header. Decode only this encoder’s output.
std/grid:slice(raw) { src.b }
std/grid:slice(packedbytes) { comp.b }
std/grid:slice(decodedbytes) { dec.b }

pub tor phrase { p: usize, s: string, z: u64 } -> usize
phrase = size(v: @min(s.len, 16777216 - p)): n
    |> for(0..n)
        ! each i |> std/grid:stored { raw[p + i]: s[i] }
        | done |> if(n > 12)
            | then |> std/grid:stored { raw[p + 11]: @as(u8, @intCast(48 + ((z >> 4) & 7))) }
                |> size(v: p + n): end -> end
            | else -> p + n

pub tor chunk { p: usize, z: u64 } -> usize
chunk = if((z & 3) != 0)
| then |> phrase(p, s: "GET /api/v2/telemetry/frame?engine=bitters&shader=spirv16&pass=deferred HTTP/1.1\n", z): end -> end
| else |> size(v: @min(8 + ((z >> 8) & 15), 16777216 - p)): n
    |> for(0..n)
        ! each k |> word(v: z >> @as(u6, @intCast((k & 7) * 8))): bits
            |> std/grid:stored { raw[p + k]: @as(u8, @truncate(bits ^ (p + k))) }
        | done |> size(v: p + n): end -> end

pub tor corpus { p: usize, rng: u64 } -> usize
corpus = if(p < 16777216)
| then |> word(v: rng +% 0x9E3779B97F4A7C15): state
    |> mix(z: state): z
    |> chunk(p, z): end
    |> corpus(p: end, rng: state): r -> r
| else -> p

// Remember the most recent position for every 4-byte window.
pub tor insert { p: usize } -> usize
insert = word(v: @as(u64, raw[p]) + (@as(u64, raw[p + 1]) << 8) + (@as(u64, raw[p + 2]) << 16) + (@as(u64, raw[p + 3]) << 24)): le
    |> size(v: ((le *% 2654435761) >> 16) & 65535): h
    |> size(v: ht[h].pos): prev
    |> std/grid:stored { ht[h].pos: @as(u32, @intCast(p)) }
    |> size(v: prev): r -> r

// Compare one byte at a time, stopping at the first mismatch or the cap.
// A match may extend past the starting position of the current window.
pub tor extend { p: usize, prev: usize, n: usize, cap: usize } -> usize
extend = if(n < cap and raw[prev + n] == raw[p + n])
| then |> extend(p, prev, n: n + 1, cap): r -> r
| else -> n

pub tor length { p: usize, prev: usize } -> usize
length = if(prev < p and p - prev <= 32767)
| then |> extend(p, prev, n: 0, cap: @min(131, 16777216 - p)): r -> r
| else -> 0

pub tor literals { start: usize, end: usize, out: usize } -> usize
literals = if(start < end)
| then |> size(v: @min(128, end - start)): n
    |> std/grid:stored { packedbytes[out]: @as(u8, @intCast(n - 1)) }
    |> for(0..n)
        ! each i |> std/grid:stored { packedbytes[out + 1 + i]: raw[start + i] }
        | done |> literals(start: start + n, end, out: out + 1 + n): r -> r
| else -> out

pub tor compress { p: usize, start: usize, out: usize } -> usize
compress = if(p + 4 <= 16777216)
| then |> insert(p): prev
    |> length(p, prev): n
    |> if(n >= 4)
        | then |> literals(start, end: p, out): q
            |> size(v: p - prev): dist
            |> std/grid:stored { packedbytes[q]: @as(u8, @intCast(128 + n - 4)), packedbytes[q + 1]: @as(u8, @truncate(dist)), packedbytes[q + 2]: @as(u8, @intCast(dist >> 8)) }
            |> size(v: p + n): end
            |> size(v: @min(end, 16777213)): stop
            |> for(p + 1..stop)
                ! each i |> insert(p: i): _
                | done |> compress(p: end, start: end, out: q + 3): r -> r
        | else |> compress(p: p + 1, start, out): r -> r
| else |> literals(start, end: 16777216, out): r -> r

// Copy matches forward one byte at a time, including overlapping runs.
pub tor decompress { p: usize, out: usize, end: usize } -> usize
decompress = if(p < end)
| then |> size(v: packedbytes[p]): tag
    |> if(tag < 128)
        | then |> size(v: tag + 1): n
            |> for(0..n)
                ! each k |> std/grid:stored { decodedbytes[out + k]: packedbytes[p + 1 + k] }
                | done |> decompress(p: p + 1 + n, out: out + n, end): r -> r
        | else |> size(v: tag - 128 + 4): n
            |> size(v: packedbytes[p + 1] + (@as(usize, packedbytes[p + 2]) << 8)): dist
            |> for(0..n)
                ! each k |> std/grid:stored { decodedbytes[out + k]: decodedbytes[out - dist + k] }
                | done |> decompress(p: p + 3, out: out + n, end): r -> r
| else -> out

pub tor digest { p: usize, h: u64 } -> u64
digest = if(p < 16777216)
| then |> word(v: (h ^ decodedbytes[p]) *% 1099511628211): next
    |> digest(p: p + 1, h: next): r -> r
| else -> h

corpus(p: 0, rng: 0x123456789ABCDEF0): _
    |> for(0..65536)
        ! each i |> std/grid:stored { ht[i].pos: 4294967295 }
        | done |> compress(p: 0, start: 0, out: 0): packedlen
            |> decompress(p: 0, out: 0, end: packedlen): decoded
            |> if(decoded == 16777216 and raw == decodedbytes)
                | then |> digest(p: 0, h: 0xcbf29ce484222325): hash
                    |> std/io:print.ln("RESULT={{ packedlen:d }}:{{ hash:d }}")
                | else |> std/io:print.ln("ERR LZ77 round trip")
