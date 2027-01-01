// HBench 08 · Binary trees · construction, traversal and disposal
// Keep one depth-16 tree alive while the shorter-lived batches run.
// Adapted from benchmarks/08_binary_trees/bench.c (24dd672, BSD-3-Clause).

import std/io
import std/tree

std/tree:node(Node) { left: ?Node, right: ?Node }

pub tor make { d: i64 } -> *Node<owned!>
make = if(d > 0)
| then
    |> make(d: d - 1): l
    |> make(d: d - 1): r
    |> std/tree:mint(Node) { left: l, right: r }: n -> n
| else |> std/tree:mint(Node) { left: null, right: null }: n -> n

pub tor check { t: ?*Node<*> } -> i64
check = if(t.?.left != null)
| then |> check(t: t.?.left): l |> check(t: t.?.right): r -> 1 + l + r
| else -> 1

pub tor batch { d: i64, remaining: i64, acc: i64 } -> i64
batch = if(remaining > 0)
| then
    |> make(d): t
    |> check(t): c
    |> std/tree:dispose(t): _
    |> batch(d, remaining: remaining - 1, acc: acc + c): result -> result
| else -> acc

// Start with 65,536 trees at depth 4. Every two levels, quarter the count.
pub tor depths { d: i64, count: i64, acc: i64 } -> i64
depths = if(d <= 16)
| then
    |> batch(d, remaining: count, acc: 0): subtotal
    |> depths(d: d + 2, count: @divTrunc(count, 4), acc: acc + subtotal): result -> result
| else -> acc

make(d: 17): stretch
    |> check(t: stretch): short
    |> std/tree:dispose(stretch): _
    |> make(d: 16): lasting
    |> depths(d: 4, count: 65536, acc: 0): total
    |> check(t: lasting): long
    |> std/tree:dispose(lasting): _
    |> std/io:print.ln("RESULT={{ short:d }}:{{ total:d }}:{{ long:d }}")
