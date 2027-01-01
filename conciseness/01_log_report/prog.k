// Service names borrow the input until the report has been printed.
// Each map entry heads a chain of requests for that service.
import std/io
import std/list
import std/proto
import std/regex
import std/store
import std/string
import std/string-map

std/proto(Request) {
    name: string
    prev: i64
    latency: i64
    bytes: i64
    errors: i64
}

std/store:new(total) { matched: 0[i64], filtered: 0[i64], malformed: 0[i64], header: 0[i64] }

tor previous { m: *std/string-map:Map_string_i64<map>, name: string } -> i64
previous = std/string-map:get(m, k: name)
| value pos -> pos
| missing -> -1

tor parse { xs: *List_Request<list>, m: *std/string-map:Map_string_i64<map>, line: string }
parse = std/regex:match(line)
| `[ \t\r]*(#.*)?` _ |> _
| `[ \t]*ts,env,service,path,status,latency_ms,bytes[ \t\r]*` _ |> if(total.header == 0)
    | then |> std/store:stored { total.header: 1 }
    | else |> std/store:stored { total.malformed: total.malformed + 1 }
| `[ \t]*[0-9]+,(?<e>[^,]+),(?<n>[^,]+),(?<p>[^,]+),(?<st>[0-9]+),(?<ms>[0-9]+),(?<b>[0-9]+)[ \t\r]*` { e, n, p, st: i64, ms: i64, b: i64 }
    |> if(st < 100 or st > 599)
        | then |> std/store:stored { total.malformed: total.malformed + 1 }
        | else |> if(e != "prod" or p == "/health")
            | then |> std/store:stored { total.filtered: total.filtered + 1 }
            | else |> previous(m, name: n): prev
                |> std/list:push(xs, name: n, prev, latency: ms, bytes: b, errors: @intFromBool(st >= 500))
                |> std/string-map:set(m, k: n, v: total.matched)
                |> std/store:stored { total.matched: total.matched + 1 }
| no-match |> std/store:stored { total.malformed: total.malformed + 1 }

// Scratch space for one service. Reused across scans regardless of input size.
std/store:new(stats) { count: 0[i64], errors: 0[i64], bytes: 0[i64], sum: 0[i64], low: 0[i64], high: 0[i64] }
std/store:new(best) { pos: 0[i64], errors: 0[i64], p95: 0[i64], printed: 0[i64] }

tor tally { xs: *List_Request<list>, pos: i64 }
tally = if(pos >= 0)
| then |> std/list:get(xs, i: @as(usize, @intCast(pos)))
    | item row |> std/store:stored {
        stats.count: stats.count + 1,
        stats.errors: stats.errors + row.errors,
        stats.bytes: stats.bytes + row.bytes,
        stats.sum: stats.sum + row.latency,
        stats.low: @min(stats.low, row.latency),
        stats.high: @max(stats.high, row.latency)
    }
        |> tally(xs, pos: row.prev)
    | out-of-bounds |> _

tor measure { xs: *List_Request<list>, pos: i64 }
measure = std/store:stored {
    stats.count: 0, stats.errors: 0, stats.bytes: 0, stats.sum: 0,
    stats.low: 9223372036854775807, stats.high: 0
}
    |> tally(xs, pos)

// The nearest-rank latency is the smallest threshold covering the requested rank.
tor below { xs: *List_Request<list>, pos: i64, limit: i64, count: i64 } -> i64
below = if(pos < 0)
| then -> count
| else |> std/list:get(xs, i: @as(usize, @intCast(pos)))
    | item row |> below(xs, pos: row.prev, limit, count: count + @as(i64, @intFromBool(row.latency <= limit))): n -> n
    | out-of-bounds -> count

tor select-ms { xs: *List_Request<list>, pos: i64, rank: i64, lo: i64, hi: i64 } -> i64
select-ms = if(lo == hi)
| then -> lo
| else |> midpoint(lo, hi): mid
    |> below(xs, pos, limit: mid, count: 0): n
    |> if(n >= rank)
        | then |> select-ms(xs, pos, rank, lo, hi: mid): v -> v
        | else |> select-ms(xs, pos, rank, lo: mid + 1, hi): v -> v

tor midpoint { lo: i64, hi: i64 } -> i64
midpoint -> lo + @divTrunc(hi - lo, 2)

tor choose { pos: i64, p95: i64 }
choose = std/store:stored { best.pos: pos, best.errors: stats.errors, best.p95: p95 }

tor consider { xs: *List_Request<list>, pos: i64, name: string }
consider = measure(xs, pos)
    |> select-ms(xs, pos, rank: @divTrunc(95 * stats.count + 99, 100), lo: stats.low, hi: stats.high): p95
    |> if(stats.errors > best.errors or (stats.errors == best.errors and p95 > best.p95))
        | then |> choose(pos, p95)
        | else |> if(stats.errors == best.errors and p95 == best.p95)
            | then |> std/list:get(xs, i: @as(usize, @intCast(best.pos)))
                | item old |> std/string:cmp(a: name, b: old.name)
                    | lt |> choose(pos, p95)
                    | eq |> _
                    | gt |> _
                | out-of-bounds |> _

tor escape { s: string, i: usize }
escape = if(s[i] == 34 or s[i] == 92)
| then |> std/io:print("\\{{ s[i..i+1]:s }}")
| else |> if(s[i] < 32)
    | then |> control(ch: s[i])
    | else |> std/io:print("{{ s[i..i+1]:s }}")

tor control { ch: u8 }
control = if(ch == 8)
| then |> std/io:print("\\b")
| else |> if(ch == 9)
    | then |> std/io:print("\\t")
    | else |> if(ch == 10)
        | then |> std/io:print("\\n")
        | else |> if(ch == 12)
            | then |> std/io:print("\\f")
            | else |> if(ch == 13)
                | then |> std/io:print("\\r")
                | else |> std/io:print("\\u00{{ ch:x:0>2 }}")

tor write-row { name: string }
write-row = std/io:print("{\"service\":\"")
    |> for(0..name.len)
        ! each i |> escape(s: name, i)
        | done |> std/io:print("\",\"count\":{{ stats.count:d }},\"errors\":{{ stats.errors:d }},\"bytes\":{{ stats.bytes:d }}")
            |> std/io:print(",\"min_ms\":{{ stats.low:d }},\"avg_ms\":{{ @divTrunc(stats.sum, stats.count):d }}")
            |> std/io:print(",\"p95_ms\":{{ best.p95:d }},\"max_ms\":{{ stats.high:d }}}")

// Choose in report order and remove the winner only after iteration ends.
tor report { xs: *List_Request<list>, m: *std/string-map:Map_string_i64<map> }
report = std/store:stored { best.errors: -1 }
    |> std/string-map:each(m)
        ! pair { k, v } |> consider(xs, pos: v, name: k)
        | done n |> if(n > 0)
            | then |> std/list:get(xs, i: @as(usize, @intCast(best.pos)))
                | item winner |> measure(xs, best.pos)
                    |> separator()
                    |> write-row(winner.name)
                    |> std/string-map:del(m, k: winner.name)
                        | value _ |> report(xs, m)
                        | missing |> _
                | out-of-bounds |> _

tor separator {}
separator = if(best.printed > 0)
| then |> std/io:print(",")
| else |> std/store:stored { best.printed: 1 }

tor run { input: string<*> }
run = std/string-map:new()
| map m |> std/list:new(Request)
    | list xs |> std/string:split(s: input, sep: "\n")
        ! piece line |> parse(xs, m, line)
        | done _ |> std/io:print("RESULT={\"matched\":{{ total.matched:d }},\"filtered\":{{ total.filtered:d }}")
            |> std/io:print(",\"malformed\":{{ total.malformed:d }},\"services\":[")
            |> report(xs, m)
            |> std/io:print.ln("]}")
            |> std/list:free(xs)
            |> std/string-map:free(m)
    | err e |> std/io:print.ln("{{ e:s }}") |> std/string-map:free(m)
| err e |> std/io:print.ln("{{ e:s }}")

std/io:read-stdin()
| ok content |> run(input: content) |> std/io:free(content)
| eof |> run(input: "")
| failed e |> std/io:print.ln("{{ e:s }}")
