// HBench 10 · Dijkstra · three searches over 1.2 million edges
// Each vertex has one ring edge and five edges drawn from the seeded stream.
// Adapted from benchmarks/10_dijkstra/bench.c (24dd672, BSD-3-Clause).

import std/io
import std/grid

std/grid:new(edges, size: 1200000) { dest: 0[u32], weight: 0[u32] }
std/grid:new(nodes, size: 200000) { dist: 0[u64] }
// Every settled shortest path is simple, so even one further relaxation
// costs at most 200000 * 997. Move both fields in a single word and
// compare only the upper half to preserve the original tie ordering.
std/grid:pool(heap) { entry: 0[u64] }
std/grid:pool(scratch) { entry: 0[u64] }
std/grid:new(st, size: 1) { seed: 1311768467463790320[u64], len: 0[usize], cap: 0[usize], sum: 0[u64], longest: 0[u64] }

pub tor word { v: u64 } -> u64
word -> v

pub tor mix { x: u64 } -> u64
mix = word(v: x +% 11400714819323198485): z
    |> word(v: (z ^ (z >> 30)) *% 13787848793156543929): a
    |> word(v: (a ^ (a >> 27)) *% 10723151780598845931): b -> b ^ (b >> 31)

pub tor position { v: usize } -> usize
position -> v

pub tor draw { modulus: u64 } -> u32
draw = mix(x: st[0].seed): value
    |> std/grid:stored { st[0].seed: st[0].seed +% 11400714819323198485 } -> @as(u32, @intCast(@rem(value, modulus)))

// A ring edge followed by five random edges, eleven draws per node.
for(0..200000)
! each u |> draw(modulus: 997): w
    |> std/grid:stored { edges[u * 6].dest: @as(u32, @intCast(@rem(u + 1, 200000))), edges[u * 6].weight: w + 1 }
    |> for(1..6)
        ! each k |> draw(modulus: 200000): v
            |> draw(modulus: 997): weight
            |> std/grid:stored { edges[u * 6 + k].dest: v, edges[u * 6 + k].weight: weight + 1 }

// Start at 1024 on first push. Keep the capacity across all three searches.
// A pool has a fixed extent while live. Preserve the full heap while replacing it.
pub tor reserve { cap: usize } -> usize
reserve = if(st[0].len == cap)
| then |> if(cap == 0)
    | then |> std/grid:pool-alloc(heap, size: 1024)
        |> std/grid:stored { st[0].cap: 1024 } -> 1024
    | else |> std/grid:pool-alloc(scratch, size: cap)
        |> for(0..cap)
            ! each i |> std/grid:stored { scratch[i].entry: heap[i].entry }
            | done |> std/grid:pool-free(heap)
                |> std/grid:pool-alloc(heap, size: cap * 2)
                |> for(0..cap)
                    ! each j |> std/grid:stored { heap[j].entry: scratch[j].entry }
                    | done |> std/grid:pool-free(scratch)
                        |> std/grid:stored { st[0].cap: cap * 2 } -> cap * 2
| else -> cap

pub tor rise { i: usize, d: u64 } -> usize
rise = if(i > 0 and (heap[(i - 1) >> 1].entry >> 32) > d)
| then |> position(v: (i - 1) >> 1): p
    |> std/grid:stored { heap[i].entry: heap[p].entry }
    |> rise(i: p, d): r -> r
| else -> i

pub tor push { node: u32, d: u64 } -> usize
push = reserve(cap: st[0].cap): _
    |> rise(i: st[0].len, d): pos
    |> std/grid:stored { heap[pos].entry: (d << 32) | node }
    |> std/grid:stored { st[0].len: st[0].len + 1 } -> pos

// Load each child once. A missing right child aliases the left value,
// so the strict comparison still selects the left index on a tie.
pub tor sink { i: usize, n: usize, d: u64 } -> usize
sink = if(i < (n >> 1))
| then |> position(v: i * 2 + 1): l
    |> word(v: heap[l].entry): a
    |> word(v: if (l + 1 < n) heap[l + 1].entry else a): b
    |> word(v: if ((b >> 32) < (a >> 32)) b else a): best
    |> if(d <= (best >> 32))
        | then -> i
        | else |> std/grid:stored { heap[i].entry: best }
            |> position(v: if ((b >> 32) < (a >> 32)) l + 1 else l): c
            |> sink(i: c, n, d): r -> r
| else -> i

pub tor pop { n: usize } -> usize
pop = std/grid:stored { st[0].len: n }
    |> if(n > 0)
        | then |> sink(i: 0, n, d: (heap[n].entry >> 32)): pos
            |> std/grid:stored { heap[pos].entry: heap[n].entry } -> pos
        | else -> n

pub tor relax { v: u32, d: u64 } -> usize
relax = if(d < nodes[v].dist)
| then |> std/grid:stored { nodes[v].dist: d }
    |> push(node: v, d): r -> r
| else -> 0

pub tor visit { i: usize, end: usize, d: u64 } -> usize
visit = if(i < end)
| then |> relax(v: edges[i].dest, d: d + edges[i].weight): _
    |> visit(i: i + 1, end, d): r -> r
| else -> i

pub tor expand { node: u32, d: u64 } -> usize
expand = pop(n: st[0].len - 1): _
    |> if(d > nodes[node].dist)
        | then -> 0
        | else |> position(v: @as(usize, node) * 6): base
            |> visit(i: base, end: base + 6, d): r -> r

pub tor drain { len: usize } -> usize
drain = if(len > 0)
| then |> expand(node: @as(u32, @truncate(heap[0].entry)), d: (heap[0].entry >> 32)): _
    |> drain(len: st[0].len): r -> r
| else -> len

pub tor reset { i: usize } -> usize
reset = if(i < 200000)
| then |> std/grid:stored { nodes[i].dist: 4611686018427387903 }
    |> reset(i: i + 1): r -> r
| else -> i

for(0..3)
! each src |> reset(i: 0): _
    |> std/grid:stored { nodes[src].dist: 0 }
    |> push(node: @as(u32, @intCast(src)), d: 0): _
    |> drain(len: st[0].len): _
    |> for(0..200000)
        ! each i |> word(v: nodes[i].dist): distance
            |> std/grid:stored { st[0].sum: st[0].sum + distance, st[0].longest: @max(st[0].longest, distance) }

std/grid:pool-free(heap)
    |> word(v: st[0].sum): sum
    |> word(v: st[0].longest): longest
    |> std/io:print.ln("RESULT={{ sum:d }} {{ longest:d }}")
