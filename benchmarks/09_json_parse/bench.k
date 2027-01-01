// HBench 09 · JSON · generate and parse 100,000 records
// Pass the end of the generated document to the parser as its read limit.
// Adapted from benchmarks/09_json_parse/bench.c (24dd672, BSD-3-Clause).

import std/io
import std/grid
import std/store

std/grid:new(buf, size: 12800064) { b: 0[u8] }
std/grid:slice(text) { buf.b }
std/store:new(stats) { objects: 0[i64], bytes: 0[i64], ints: 0[i64], cents: 0[i64], truths: 0[i64] }

pub tor size { v: usize } -> usize
size -> v

pub tor num { v: i64 } -> i64
num -> v

pub tor put { p: usize, c: u8 } -> usize
put = std/grid:stored { buf[p].b: c }
    |> size(v: p + 1): r -> r

// Check the span once so adjacent bytes can use wide stores.
// Preserve checked grid writes if the span does not fit.
pub tor append { p: usize, s: string } -> usize
append = if(p <= text.len and s.len <= text.len - p)
| then |> for(0..s.len)
    ! each i |> std/grid:stored { text[p + i]: s[i] }
    | done |> size(v: p + s.len): r -> r
| else |> for(0..s.len)
    ! each i |> std/grid:stored { buf[p + i].b: s[i] }
    | done |> size(v: p + s.len): r -> r

// Write the low pair with its leading zero, including fractional cents.
pub tor pair { p: usize, v: i64 } -> usize
pair = put(p, c: @as(u8, @intCast(48 + @divTrunc(v, 10)))): q
    |> put(p: q, c: @as(u8, @intCast(48 + @rem(v, 10)))): r -> r

// Emit up to four digits directly. Recurse only for higher pairs.
pub tor digits { p: usize, v: i64 } -> usize
digits = if(v >= 10000)
| then |> digits(p, v: @divTrunc(v, 100)): q
    |> pair(p: q, v: @rem(v, 100)): r -> r
| else |> small(p, v): r -> r

pub tor small { p: usize, v: i64 } -> usize
small = if(v >= 100)
| then |> leading(p, v: @divTrunc(v, 100)): q
    |> pair(p: q, v: @rem(v, 100)): r -> r
| else |> leading(p, v): r -> r

pub tor leading { p: usize, v: i64 } -> usize
leading = if(v >= 10)
| then |> pair(p, v): r -> r
| else |> put(p, c: @as(u8, @intCast(48 + v))): r -> r

pub tor integer { p: usize, v: i64 } -> usize
integer = if(v < 0)
| then |> put(p, c: 45): q
    |> digits(p: q, v: -v): r -> r
| else |> digits(p, v): r -> r

pub tor active { p: usize, i: i64 } -> usize
active = if(@rem(i, 3) != 0)
| then |> append(p, s: ",\"active\":true,\"score\":"): r -> r
| else |> append(p, s: ",\"active\":false,\"score\":"): r -> r

pub tor tag1 { p: usize, i: i64 } -> usize
tag1 = if((i & 1) == 0)
| then |> append(p, s: ",\"tags\":[\"alpha\","): r -> r
| else |> append(p, s: ",\"tags\":[\"gamma\","): r -> r

pub tor tag2 { p: usize, i: i64 } -> usize
tag2 = if((i & 2) == 0)
| then |> append(p, s: "\"beta\"],\"meta\":{\"x\":"): r -> r
| else |> append(p, s: "\"delta\"],\"meta\":{\"x\":"): r -> r

pub tor generate { p: usize, i: i64 } -> usize
generate = if(i < 100000)
| then |> put(p, c: if (i == 0) @as(u8, 91) else 44): a
    |> append(p: a, s: "{\"id\":"): b
    |> integer(p: b, v: i): d
    |> active(p: d, i): e
    |> integer(p: e, v: @rem(i * 17, 1000)): f
    |> put(p: f, c: 46): g
    |> pair(p: g, v: @rem(i * 31, 100)): h
    |> tag1(p: h, i): j
    |> tag2(p: j, i): k
    |> integer(p: k, v: @rem(i * 13, 500)): m
    |> append(p: m, s: ",\"y\":"): n
    |> integer(p: n, v: -@rem(i * 7, 500)): o
    |> append(p: o, s: "}}"): q
    |> generate(p: q, i: i + 1): r -> r
| else |> put(p, c: 93): r -> r

// Generation uses checked writes. The parser borrows the resulting bytes
// and checks each read against the end returned by generate.
// Each parser returns the first unconsumed byte. Count escaped pairs as
// a single string byte, for keys as well as string values.
pub tor ws { p: usize, end: usize } -> usize
ws = if(p < end and text[p] > 32)
| then -> p
| else |> spaces(p, end): r -> r

pub tor spaces { p: usize, end: usize } -> usize
spaces = if(p < end and (text[p] == 32 or text[p] == 10 or text[p] == 13 or text[p] == 9))
| then |> spaces(p: p + 1, end): r -> r
| else -> p

// Scan ordinary bytes one at a time. A backslash consumes the following
// byte when present. The whole pair contributes one byte to the total.
pub tor scan { p: usize, end: usize, count: i64 } -> usize
scan = if(p < end and text[p] != 34 and text[p] != 92)
| then |> scan(p: p + 1, end, count: count + 1): r -> r
| else |> if(p < end and text[p] == 92)
    | then |> scan(p: @min(p + 2, end), end, count: count + 1): r -> r
    | else |> std/store:stored { stats.bytes: stats.bytes + count }
        |> size(v: @min(p + 1, end)): r -> r

pub tor decimal { p: usize, end: usize, sign: i64, whole: i64, frac: i64, places: usize } -> usize
decimal = if(p < end and text[p] >= 48 and text[p] <= 57)
| then |> num(v: if (places < 2) frac * 10 + (text[p] - 48) else frac): f
    |> decimal(p: p + 1, end, sign, whole, frac: f, places: places + 1): r -> r
| else |> num(v: if (places == 1) frac * 10 else frac): cents
    |> std/store:stored { stats.cents: stats.cents + sign * (whole * 100 + cents) }
    |> size(v: p): r -> r

pub tor number { p: usize, end: usize, sign: i64, whole: i64 } -> usize
number = if(p < end and text[p] >= 48 and text[p] <= 57)
| then |> num(v: whole * 10 + (text[p] - 48)): v
    |> number(p: p + 1, end, sign, whole: v): r -> r
| else |> if(p < end and text[p] == 46)
    | then |> decimal(p: p + 1, end, sign, whole, frac: 0, places: 0): r -> r
    | else |> std/store:stored { stats.ints: stats.ints + sign * whole }
        |> size(v: p): r -> r

// Arrays and objects share the delimiter loop. Only objects read a
// quoted key and colon before descending into the member value.
pub tor member { p: usize, end: usize, close: u8 } -> usize
member = if(close == 125)
| then |> scan(p: p + 1, end, count: 0): keyend
    |> if(keyend < end and text[keyend] == 58)
        | then -> keyend + 1
        | else |> ws(p: keyend, end): q
            |> size(v: if (q < end and text[q] == 58) q + 1 else q): r -> r
| else -> p

pub tor sequence { p: usize, end: usize, close: u8 } -> usize
sequence = ws(p, end): start
    |> if(start < end and text[start] != close)
        | then |> member(p: start, end, close): pos
            |> element(p: pos, end): after
            |> ws(p: after, end): q
            |> if(q < end and text[q] == 44)
                | then |> sequence(p: q + 1, end, close): r -> r
                | else |> size(v: if (q < end and text[q] == close) q + 1 else q): r -> r
        | else -> @min(start + 1, end)

pub tor scalar { p: usize, end: usize, c: u8 } -> usize
scalar = if(c == 116)
| then |> std/store:stored { stats.truths: stats.truths + 1 }
    |> size(v: p + 4): r -> r
| else |> if(c == 102)
    | then -> p + 5
    | else |> if(c == 110)
        | then -> p + 4
        | else |> if(c == 45)
            | then |> number(p: p + 1, end, sign: -1, whole: 0): r -> r
            | else |> number(p, end, sign: 1, whole: 0): r -> r

// Dispatch digits and strings directly in the member loop. Other tokens
// and leading whitespace go through the general value parser.
pub tor element { p: usize, end: usize } -> usize
element = if(p < end and text[p] >= 48 and text[p] <= 57)
| then |> number(p: p + 1, end, sign: 1, whole: text[p] - 48): r -> r
| else |> if(p < end and text[p] == 34)
    | then |> scan(p: p + 1, end, count: 0): r -> r
    | else |> value(p, end): r -> r

pub tor value { p: usize, end: usize } -> usize
value = if(p < end)
| then |> if(text[p] == 123)
    | then |> std/store:stored { stats.objects: stats.objects + 1 }
        |> sequence(p: p + 1, end, close: 125): r -> r
    | else |> if(text[p] == 91)
        | then |> sequence(p: p + 1, end, close: 93): r -> r
        | else |> if(text[p] == 34)
            | then |> scan(p: p + 1, end, count: 0): r -> r
            | else |> if(text[p] == 32 or text[p] == 10 or text[p] == 13 or text[p] == 9)
                | then |> value(p: p + 1, end): r -> r
                | else |> scalar(p, end, c: text[p]): r -> r
| else -> p

generate(p: 0, i: 0): end
    |> value(p: 0, end): consumed
    |> if(consumed == end)
        | then |> std/io:print.ln("RESULT={{ stats.objects:d }}:{{ stats.bytes:d }}:{{ stats.ints:d }}:{{ stats.cents:d }}:{{ stats.truths:d }}")
        | else |> std/io:print.ln("ERR incomplete JSON parse")
