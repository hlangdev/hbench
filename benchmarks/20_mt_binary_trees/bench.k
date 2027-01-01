// HBench 20 · Parallel binary trees · two rounds per worker
// Retain the depth-16 tree until all 16 workers have returned their subtotals.
// Adapted from benchmarks/20_mt_binary_trees/bench.c (24dd672, BSD-3-Clause).

import std/io
import std/tree
import std/grid
import std/pump
import std/channel
import std/proto
import std/time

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

// Across all workers, each round starts with 65,536 trees at depth 4.
// Increasing the depth by two divides the number of trees by four.
pub tor depths { d: i64, count: i64, acc: i64 } -> i64
depths = if(d <= 16)
| then
    |> batch(d, remaining: count, acc: 0): subtotal
    |> depths(d: d + 2, count: @divTrunc(count, 4), acc: acc + subtotal): result -> result
| else -> acc

pub tor worker { count: i64 } -> i64
worker = depths(d: 4, count, acc: 0): first
    |> depths(d: 4, count, acc: first): both -> both

pub tor run {}
run = make(d: 17): stretch
    |> check(t: stretch): short
    |> std/tree:dispose(stretch): _
    |> make(d: 16): lasting
    |> launch0()
    |> launch1()
    |> launch2()
    |> launch3()
    |> launch4()
    |> launch5()
    |> launch6()
    |> launch7()
    |> launch8()
    |> launch9()
    |> launch10()
    |> launch11()
    |> launch12()
    |> launch13()
    |> launch14()
    |> launch15()
    |> collect(left: 16, total: 0): total
    |> check(t: lasting): long
    |> std/tree:dispose(lasting): _
    |> std/io:print.ln("RESULT={{ short:d }}:{{ total:d }}:{{ long:d }}")

// Give each of the 16 workers its own thread. Publish the subtotal
// through the completion channel before retiring the pump.
std/grid:new(finished, size: 16) { v: 0[i64] }
std/proto(Completion) {
    subtotal: i64
}
std/channel:new(completions, capacity: 16) { completed: Completion }

pub tor live { tid: usize } -> i64
live -> 1 - finished[tid].v

pub tor ticket { value: i64 } -> Completion
ticket -> { subtotal: value }

pub tor drive { tid: usize } -> i32
drive = worker(count: 65536 / 16): subtotal
    |> ticket(value: subtotal): t |> std/channel:send(completions, t)
        | ok |> std/grid:stored { finished[tid].v: 1 } -> 1
        | full -> 0
        | closed -> 0

std/pump:create(lane0)
std/pump(lane0)
! step |> drive(tid: 0)
! live |> live(tid: 0)
pub tor launch0 {}
launch0 = std/pump:spawn(lane0)

std/pump:create(lane1)
std/pump(lane1)
! step |> drive(tid: 1)
! live |> live(tid: 1)
pub tor launch1 {}
launch1 = std/pump:spawn(lane1)

std/pump:create(lane2)
std/pump(lane2)
! step |> drive(tid: 2)
! live |> live(tid: 2)
pub tor launch2 {}
launch2 = std/pump:spawn(lane2)

std/pump:create(lane3)
std/pump(lane3)
! step |> drive(tid: 3)
! live |> live(tid: 3)
pub tor launch3 {}
launch3 = std/pump:spawn(lane3)

std/pump:create(lane4)
std/pump(lane4)
! step |> drive(tid: 4)
! live |> live(tid: 4)
pub tor launch4 {}
launch4 = std/pump:spawn(lane4)

std/pump:create(lane5)
std/pump(lane5)
! step |> drive(tid: 5)
! live |> live(tid: 5)
pub tor launch5 {}
launch5 = std/pump:spawn(lane5)

std/pump:create(lane6)
std/pump(lane6)
! step |> drive(tid: 6)
! live |> live(tid: 6)
pub tor launch6 {}
launch6 = std/pump:spawn(lane6)

std/pump:create(lane7)
std/pump(lane7)
! step |> drive(tid: 7)
! live |> live(tid: 7)
pub tor launch7 {}
launch7 = std/pump:spawn(lane7)

std/pump:create(lane8)
std/pump(lane8)
! step |> drive(tid: 8)
! live |> live(tid: 8)
pub tor launch8 {}
launch8 = std/pump:spawn(lane8)

std/pump:create(lane9)
std/pump(lane9)
! step |> drive(tid: 9)
! live |> live(tid: 9)
pub tor launch9 {}
launch9 = std/pump:spawn(lane9)

std/pump:create(lane10)
std/pump(lane10)
! step |> drive(tid: 10)
! live |> live(tid: 10)
pub tor launch10 {}
launch10 = std/pump:spawn(lane10)

std/pump:create(lane11)
std/pump(lane11)
! step |> drive(tid: 11)
! live |> live(tid: 11)
pub tor launch11 {}
launch11 = std/pump:spawn(lane11)

std/pump:create(lane12)
std/pump(lane12)
! step |> drive(tid: 12)
! live |> live(tid: 12)
pub tor launch12 {}
launch12 = std/pump:spawn(lane12)

std/pump:create(lane13)
std/pump(lane13)
! step |> drive(tid: 13)
! live |> live(tid: 13)
pub tor launch13 {}
launch13 = std/pump:spawn(lane13)

std/pump:create(lane14)
std/pump(lane14)
! step |> drive(tid: 14)
! live |> live(tid: 14)
pub tor launch14 {}
launch14 = std/pump:spawn(lane14)

std/pump:create(lane15)
std/pump(lane15)
! step |> drive(tid: 15)
! live |> live(tid: 15)
pub tor launch15 {}
launch15 = std/pump:spawn(lane15)

pub tor collect { left: usize, total: i64 } -> i64
collect = if(left > 0)
| then |> std/channel:recv(completions)
    | some t |> collect(left: left - 1, total: total + t.subtotal): r -> r
    | none |> std/time:sleep-ms(ms: 1) |> collect(left, total): r -> r
    | closed -> 0
| else -> total

run()
