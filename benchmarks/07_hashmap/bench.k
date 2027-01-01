// HBench 07 · Hash map · linear probing with tombstones
// Allocate a new table at each resize. Only rehashing needs both tables live.
// Adapted from benchmarks/07_hashmap/bench.c (24dd672, BSD-3-Clause).

import std/io
import std/grid

// States are empty (0), occupied (1), and deleted (2).
std/grid:pool(front) { key: 0[u64], val: 0[u64], state: 0[u8] }
std/grid:pool(back) { key: 0[u64], val: 0[u64], state: 0[u8] }
std/grid:new(m, size: 1) { side: 0[i64], cap: 16[i64], count: 0[i64], used: 0[i64], found: 0[i64], sum: 0[u64] }

pub tor word { v: u64 } -> u64
word -> v

pub tor mix { x: u64 } -> u64
mix = word(v: x +% 11400714819323198485): z
    |> word(v: (z ^ (z >> 30)) *% 13787848793156543929): a
    |> word(v: (a ^ (a >> 27)) *% 10723151780598845931): b -> b ^ (b >> 31)

pub tor indexval { v: i64 } -> i64
indexval -> v

pub tor home { key: u64 } -> i64
home = mix(x: key): hash -> @as(i64, @intCast(hash & @as(u64, @intCast(m[0].cap - 1))))

pub tor advance { i: i64 } -> i64
advance -> (i + 1) & (m[0].cap - 1)

pub tor store { i: i64, key: u64, val: u64 }
store = if(m[0].side == 0)
| then |> std/grid:stored { front[i].key: key, front[i].val: val, front[i].state: 1 }
| else |> std/grid:stored { back[i].key: key, back[i].val: val, back[i].state: 1 }

pub tor update { i: i64, val: u64 }
update = if(m[0].side == 0)
| then |> std/grid:stored { front[i].val: val }
| else |> std/grid:stored { back[i].val: val }

// A tombstone is reusable only after ruling out an existing key.
pub tor inspect { i: i64, key: u64 } | empty | hit | deleted | collision
inspect = if(m[0].side == 0)
| then |> if(front[i].state == 0)
    | then => empty
    | else |> if(front[i].state == 2)
        | then => deleted
        | else |> if(front[i].key == key)
            | then => hit
            | else => collision
| else |> if(back[i].state == 0)
    | then => empty
    | else |> if(back[i].state == 2)
        | then => deleted
        | else |> if(back[i].key == key)
            | then => hit
            | else => collision

pub tor probe { key: u64, val: u64, i: i64, tomb: i64 } -> i64
probe = inspect(i, key)
| empty |> indexval(v: if (tomb >= 0) tomb else i): target
    |> indexval(v: if (tomb < 0) 1 else 0): fresh
    |> std/grid:stored { m[0].count: m[0].count + 1, m[0].used: m[0].used + fresh }
    |> store(i: target, key, val) -> target
| hit |> update(i, val) -> i
| deleted |> indexval(v: if (tomb < 0) i else tomb): first
    |> advance(i): next
    |> probe(key, val, i: next, tomb: first): r -> r
| collision |> advance(i): next
    |> probe(key, val, i: next, tomb): r -> r

pub tor insert { key: u64, val: u64 } -> i64
insert = home(key): start
    |> probe(key, val, i: start, tomb: -1): r -> r

// Return -1 on a miss. Only insertion needs a reusable slot.
pub tor seek { key: u64, i: i64 } -> i64
seek = inspect(i, key)
| empty -> -1
| hit -> i
| deleted |> advance(i): next
    |> seek(key, i: next): r -> r
| collision |> advance(i): next
    |> seek(key, i: next): r -> r

pub tor lookup { key: u64 } -> i64
lookup = home(key): start
    |> seek(key, i: start): r -> r

// Insert live entries into the new table in old slot order.
pub tor move { i: i64 } -> i64
move = if(m[0].side == 0)
| then |> if(back[i].state == 1)
    | then |> insert(key: back[i].key, val: back[i].val): r -> r
    | else -> i
| else |> if(front[i].state == 1)
    | then |> insert(key: front[i].key, val: front[i].val): r -> r
    | else -> i

pub tor rehash { size: i64, cap: i64 } -> i64
rehash = std/grid:stored { m[0].side: 1 - m[0].side, m[0].cap: size, m[0].count: 0, m[0].used: 0 }
    |> for(0..@as(usize, @intCast(cap)))
        ! each i |> move(i: @as(i64, @intCast(i))): _
        | done -> size

pub tor grow { size: i64, cap: i64 } -> i64
grow = if(m[0].side == 0)
| then |> std/grid:pool-alloc(back, size: @as(usize, @intCast(size)))
    |> rehash(size, cap): n
    |> std/grid:pool-free(front) -> n
| else |> std/grid:pool-alloc(front, size: @as(usize, @intCast(size)))
    |> rehash(size, cap): n
    |> std/grid:pool-free(back) -> n

pub tor reserve { cap: i64 } -> i64
reserve = if((m[0].used + 1) * 10 >= cap * 7)
| then |> grow(size: if (m[0].count * 2 < cap) cap else cap * 2, cap): n -> n
| else -> cap

pub tor put { i: u64 } -> i64
put = mix(x: i + 1): key
    |> reserve(cap: m[0].cap): _
    |> insert(key, val: i * 3 + 7): r -> r

pub tor erase { i: i64 }
erase = if(m[0].side == 0)
| then |> std/grid:stored { front[i].state: 2 }
| else |> std/grid:stored { back[i].state: 2 }

pub tor value-at { i: i64 } -> u64
value-at = if(m[0].side == 0)
| then -> front[i].val
| else -> back[i].val

std/grid:pool-alloc(front, size: 16)

for(0..1500000)
! each i |> put(i: @as(u64, @intCast(i))): _

for(0..500000)
! each i |> mix(x: @as(u64, @intCast(i)) + 1): key
    |> lookup(key): pos
    |> if(pos >= 0)
        | then |> erase(i: pos)
            |> std/grid:stored { m[0].count: m[0].count - 1 }

for(1500000..2000000)
! each i |> put(i: @as(u64, @intCast(i))): _

for(0..2000000)
! each i |> mix(x: @as(u64, @intCast(i)) + 1): key
    |> lookup(key): pos
    |> if(pos >= 0)
        | then |> value-at(i: pos): v
            |> std/grid:stored { m[0].found: m[0].found + 1, m[0].sum: m[0].sum + v }

indexval(v: m[0].count): count
    |> indexval(v: m[0].found): found
    |> word(v: m[0].sum): sum
    |> std/io:print.ln("RESULT={{ count:d }}:{{ found:d }}:{{ sum:d }}")

if(m[0].side == 0)
| then |> std/grid:pool-free(front)
| else |> std/grid:pool-free(back)
