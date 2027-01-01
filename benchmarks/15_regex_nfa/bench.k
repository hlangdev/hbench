// HBench 15 · Thompson NFA · 400,000 input lines
// Alternate two banks of active states as each input byte is consumed.
// Adapted from benchmarks/15_regex_nfa/bench.c (24dd672, BSD-3-Clause).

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

// Thompson program for .*(err|warn)[0-9]+:[a-z]+(dx|vk)[0-9a-f]+
// Opcodes 0 char, 1 range, 2 any, 3 split, 4 jump, 5 match.
// Operands are characters for char/range and destinations for split/jump.
std/grid:new(prog, size: 29) { op: 0[u8], x: 0[u8], y: 0[u8] }
std/grid:new(states, size: 29) { seen: 0[usize] }
// Alternate banks by generation. Each program counter is added at most
// once per generation, so each bank holds at most 29 entries.
std/grid:new(lists, size: 58) { pc: 0[usize] }
std/grid:slice(active) { lists.pc }
std/grid:new(stack, size: 64) { pc: 0[usize] }
std/grid:new(line, size: 64) { ch: 0[u8] }

std/grid:stored { prog[0].op: 3, prog[0].x: 3, prog[0].y: 1 }
std/grid:stored { prog[1].op: 2, prog[1].x: 0, prog[1].y: 0 }
std/grid:stored { prog[2].op: 4, prog[2].x: 0, prog[2].y: 0 }
std/grid:stored { prog[3].op: 3, prog[3].x: 4, prog[3].y: 8 }
std/grid:stored { prog[4].op: 0, prog[4].x: 101, prog[4].y: 0 }
std/grid:stored { prog[5].op: 0, prog[5].x: 114, prog[5].y: 0 }
std/grid:stored { prog[6].op: 0, prog[6].x: 114, prog[6].y: 0 }
std/grid:stored { prog[7].op: 4, prog[7].x: 12, prog[7].y: 0 }
std/grid:stored { prog[8].op: 0, prog[8].x: 119, prog[8].y: 0 }
std/grid:stored { prog[9].op: 0, prog[9].x: 97, prog[9].y: 0 }
std/grid:stored { prog[10].op: 0, prog[10].x: 114, prog[10].y: 0 }
std/grid:stored { prog[11].op: 0, prog[11].x: 110, prog[11].y: 0 }
std/grid:stored { prog[12].op: 1, prog[12].x: 48, prog[12].y: 57 }
std/grid:stored { prog[13].op: 3, prog[13].x: 12, prog[13].y: 14 }
std/grid:stored { prog[14].op: 0, prog[14].x: 58, prog[14].y: 0 }
std/grid:stored { prog[15].op: 1, prog[15].x: 97, prog[15].y: 122 }
std/grid:stored { prog[16].op: 3, prog[16].x: 15, prog[16].y: 17 }
std/grid:stored { prog[17].op: 3, prog[17].x: 18, prog[17].y: 21 }
std/grid:stored { prog[18].op: 0, prog[18].x: 100, prog[18].y: 0 }
std/grid:stored { prog[19].op: 0, prog[19].x: 120, prog[19].y: 0 }
std/grid:stored { prog[20].op: 4, prog[20].x: 23, prog[20].y: 0 }
std/grid:stored { prog[21].op: 0, prog[21].x: 118, prog[21].y: 0 }
std/grid:stored { prog[22].op: 0, prog[22].x: 107, prog[22].y: 0 }
std/grid:stored { prog[23].op: 3, prog[23].x: 24, prog[23].y: 26 }
std/grid:stored { prog[24].op: 1, prog[24].x: 48, prog[24].y: 57 }
std/grid:stored { prog[25].op: 4, prog[25].x: 27, prog[25].y: 0 }
std/grid:stored { prog[26].op: 1, prog[26].x: 97, prog[26].y: 102 }
std/grid:stored { prog[27].op: 3, prog[27].x: 23, prog[27].y: 28 }
std/grid:stored { prog[28].op: 5, prog[28].x: 0, prog[28].y: 0 }

// Expand epsilon transitions depth first. All transitions on one byte
// share a generation, so converging paths enqueue a state only once.
pub tor expand { sp: usize, n: usize, gen: usize } -> usize
expand = if(sp > 0)
| then |> size(v: stack[sp - 1].pc): s
    |> if(states[s].seen == gen)
        | then |> expand(sp: sp - 1, n, gen): r -> r
        | else |> std/grid:stored { states[s].seen: gen }
            |> if(prog[s].op == 3)
                | then |> std/grid:stored { stack[sp - 1].pc: prog[s].y, stack[sp].pc: prog[s].x }
                    |> expand(sp: sp + 1, n, gen): r -> r
                | else |> if(prog[s].op == 4)
                    | then |> std/grid:stored { stack[sp - 1].pc: prog[s].x }
                        |> expand(sp, n, gen): r -> r
                    | else |> std/grid:stored { active[(gen & 1) * 29 + n]: s }
                        |> expand(sp: sp - 1, n: n + 1, gen): r -> r
| else -> n

pub tor add { pc: usize, n: usize, gen: usize } -> usize
add = std/grid:stored { stack[0].pc: pc }
    |> expand(sp: 1, n, gen): r -> r

// A length above the state count signals an early MATCH.
pub tor advance { k: usize, count: usize, n: usize, gen: usize, ch: u8 } -> usize
advance = if(k < count)
| then |> size(v: active[((gen - 1) & 1) * 29 + k]): s
    |> size(v: prog[s].op): op
    |> if(op == 5)
        | then -> 30
        | else |> if(op == 2 or (op == 0 and ch == prog[s].x) or (op == 1 and ch >= prog[s].x and ch <= prog[s].y))
            | then |> add(pc: s + 1, n, gen): more
                |> advance(k: k + 1, count, n: more, gen, ch): r -> r
            | else |> advance(k: k + 1, count, n, gen, ch): r -> r
| else -> n

pub tor accepting { k: usize, count: usize, gen: usize } -> usize
accepting = if(k < count)
| then |> size(v: active[(gen & 1) * 29 + k]): s
    |> if(prog[s].op == 5)
        | then -> 1
        | else |> accepting(k: k + 1, count, gen): r -> r
| else -> 0

pub tor scan { i: usize, count: usize, gen: usize } -> usize
scan = if(count == 30)
| then -> 1
| else |> if(count == 0)
    | then -> 0
    | else |> if(i < 64)
        | then |> advance(k: 0, count, n: 0, gen: gen + 1, ch: line[i].ch): more
            |> scan(i: i + 1, count: more, gen: gen + 1): r -> r
        | else |> accepting(k: 0, count, gen): r -> r

pub tor prefix { p: usize, kind: usize } -> usize
prefix = if((kind & 1) == 0)
| then |> std/grid:stored { line[p].ch: 101, line[p + 1].ch: 114, line[p + 2].ch: 114 }
    |> size(v: p + 3): end -> end
| else |> std/grid:stored { line[p].ch: 119, line[p + 1].ch: 97, line[p + 2].ch: 114, line[p + 3].ch: 110 }
    |> size(v: p + 4): end -> end

pub tor inject { start: usize, kind: usize, bits: u64, hex: string } -> usize
inject = prefix(p: start, kind): p
    |> size(v: if (kind == 4) @as(usize, 95) else 58): sep
    |> std/grid:stored { line[p].ch: @as(u8, @intCast(48 + @rem(bits, 10))), line[p + 1].ch: @as(u8, @intCast(48 + @rem(bits >> 4, 10))), line[p + 2].ch: @as(u8, @intCast(sep)) }
    |> std/grid:stored { line[p + 3].ch: 115, line[p + 4].ch: 104, line[p + 5].ch: 100 }
    |> size(v: bits & 3): mode
    |> size(v: if (mode == 0) @as(usize, 100) else if (mode == 1) @as(usize, 118) else 103): first
    |> size(v: if (mode == 0) @as(usize, 120) else if (mode == 1) @as(usize, 107) else 108): second
    |> std/grid:stored { line[p + 6].ch: @as(u8, @intCast(first)), line[p + 7].ch: @as(u8, @intCast(second)), line[p + 8].ch: hex[(bits >> 8) & 15], line[p + 9].ch: hex[(bits >> 12) & 15] }
    |> size(v: p + 10): end -> end

pub tor generate { idx: usize, a: u64, b: u64 } -> usize
generate = for(0..64)
    ! each i |> word(v: a +% (i * 7) +% idx): v
        |> std/grid:stored { line[i].ch: @as(u8, @intCast(97 + @rem(v, 26))) }
    | done |> size(v: (a >> 8) & 7): kind
        |> if(kind < 5)
            | then |> inject(start: a & 31, kind, bits: b, hex: "0123456789abcdef"): r -> r
            | else -> 0

pub tor run { idx: usize, rng: u64, matches: usize, hash: u64 } -> u64
run = if(idx < 400000)
| then |> word(v: rng +% 0x9E3779B97F4A7C15): s1
    |> word(v: s1 +% 0x9E3779B97F4A7C15): s2
    |> mix(z: s1): a
    |> mix(z: s2): b
    |> generate(idx, a, b): _
    // Reserve distinct generations even when a line accepts early.
    |> size(v: idx * 65 + 1): gen
    |> add(pc: 0, n: 0, gen): count
    |> scan(i: 0, count, gen): hit
    |> word(v: if (hit == 1) (hash ^ idx) *% 1099511628211 else hash): checksum
    |> run(idx: idx + 1, rng: s2, matches: matches + hit, hash: checksum): r -> r
| else |> std/io:print.ln("RESULT={{ matches:d }}:{{ hash:d }}")
    |> word(v: hash): r -> r

run(idx: 0, rng: 0xCAFEBABE12345678, matches: 0, hash: 0xcbf29ce484222325): _
