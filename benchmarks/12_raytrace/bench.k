// HBench 12 · Ray tracing · 512 × 512 pixels
// Trace the camera ray first, then follow reflections from each new origin.
// Adapted from benchmarks/12_raytrace/bench.c (24dd672, BSD-3-Clause).

import std/io
import std/grid
import std/tree

// Payload-only records passed by value. No node allocation in the ray loop.
std/tree:node(Vec) { x: f64, y: f64, z: f64 }
std/tree:node(Hit) { t: f64, nx: f64, ny: f64, nz: f64, r: f64, g: f64, b: f64, refl: f64 }
std/tree:node(Light) { diff: f64, spec: f64 }

std/grid:new(scene, size: 6) { x: 0.0[f64], y: 0.0[f64], z: 0.0[f64], radius: 0.0[f64], r: 0.0[f64], g: 0.0[f64], b: 0.0[f64], refl: 0.0[f64] }
std/grid:stored { scene[0].x: 0.0, scene[0].y: 0.0, scene[0].z: -4.5, scene[0].radius: 1.0, scene[0].r: 0.90, scene[0].g: 0.25, scene[0].b: 0.20, scene[0].refl: 0.35 }
std/grid:stored { scene[1].x: -2.1, scene[1].y: -0.2, scene[1].z: -5.2, scene[1].radius: 0.8, scene[1].r: 0.20, scene[1].g: 0.85, scene[1].b: 0.30, scene[1].refl: 0.25 }
std/grid:stored { scene[2].x: 2.0, scene[2].y: 0.1, scene[2].z: -5.0, scene[2].radius: 0.9, scene[2].r: 0.20, scene[2].g: 0.45, scene[2].b: 0.95, scene[2].refl: 0.45 }
std/grid:stored { scene[3].x: -0.8, scene[3].y: 1.2, scene[3].z: -6.2, scene[3].radius: 0.7, scene[3].r: 0.95, scene[3].g: 0.85, scene[3].b: 0.20, scene[3].refl: 0.30 }
std/grid:stored { scene[4].x: 1.1, scene[4].y: -0.4, scene[4].z: -3.2, scene[4].radius: 0.45, scene[4].r: 0.85, scene[4].g: 0.30, scene[4].b: 0.90, scene[4].refl: 0.50 }
std/grid:stored { scene[5].x: -1.2, scene[5].y: -0.55, scene[5].z: -3.4, scene[5].radius: 0.35, scene[5].r: 0.25, scene[5].g: 0.90, scene[5].b: 0.90, scene[5].refl: 0.40 }

pub tor scalar { v: f64 } -> f64
scalar -> v

pub tor vec { x: f64, y: f64, z: f64 } -> Vec
vec -> { x, y, z }

pub tor dot { a: Vec, b: Vec } -> f64
dot -> a.x * b.x + a.y * b.y + a.z * b.z

pub tor sub { a: Vec, b: Vec } -> Vec
sub -> { x: a.x - b.x, y: a.y - b.y, z: a.z - b.z }

pub tor scale { a: Vec, s: f64 } -> Vec
scale -> { x: a.x * s, y: a.y * s, z: a.z * s }

pub tor advance { a: Vec, b: Vec, s: f64 } -> Vec
advance -> { x: a.x + b.x * s, y: a.y + b.y * s, z: a.z + b.z * s }

pub tor unit { a: Vec } -> Vec
unit = dot(a, b: a): mag |> scale(a, s: 1.0 / @sqrt(mag)): u -> u

pub tor offset { a: Vec, i: i64 } -> Vec
offset -> { x: a.x - scene[i].x, y: a.y - scene[i].y, z: a.z - scene[i].z }

// A shadow ray tests only the near root. Scene rays may exit a sphere.
pub tor root { ro: Vec, rd: Vec, i: i64, shadow: i64 } -> f64
root = offset(a: ro, i): oc
    |> dot(a: oc, b: rd): b
    |> dot(a: oc, b: oc): sq
    |> scalar(v: sq - scene[i].radius * scene[i].radius): c
    |> scalar(v: b * b - c): disc
    |> if(disc > 0.0)
| then
    |> scalar(v: @sqrt(disc)): s
    |> scalar(v: -b - s): near
    |> if(near < 0.0001 and shadow == 0)
        | then -> -b + s
        | else -> near
| else -> 0.0

pub tor blocked { ro: Vec, rd: Vec, dist: f64, i: i64 } -> i64
blocked = if(i < 6)
| then |> root(ro, rd, i, shadow: 1): t |> if(t > 0.0001 and t < dist)
    | then -> 1
    | else |> blocked(ro, rd, dist, i: i + 1): r -> r
| else -> 0

pub tor surface { t: f64, normal: Vec, color: Vec, refl: f64 } -> Hit
surface -> { t, nx: normal.x, ny: normal.y, nz: normal.z, r: color.x, g: color.y, b: color.z, refl }

pub tor nearer { ro: Vec, rd: Vec, i: i64, best: Hit } -> Hit
nearer = root(ro, rd, i, shadow: 0): t |> if(t > 0.0001 and t < best.t)
| then
    |> advance(a: ro, b: rd, s: t): p
    |> offset(a: p, i): delta
    |> scale(a: delta, s: 1.0 / scene[i].radius): n
    |> vec(x: scene[i].r, y: scene[i].g, z: scene[i].b): col
    |> surface(t, normal: n, color: col, refl: scene[i].refl): hit -> hit
| else -> best

pub tor tile { p: Vec } -> Vec
tile = if(((@as(i64, @intFromFloat(@floor(p.x * 1.5))) + @as(i64, @intFromFloat(@floor(p.z * 1.5)))) & 1) != 0)
| then -> { x: 0.85, y: 0.85, z: 0.85 }
| else -> { x: 0.20, y: 0.22, z: 0.26 }

pub tor ground { ro: Vec, rd: Vec, best: Hit } -> Hit
ground = if(rd.y < -0.000001 or rd.y > 0.000001)
| then |> scalar(v: (-1.0 - ro.y) / rd.y): t |> if(t > 0.0001 and t < best.t)
    | then
        |> advance(a: ro, b: rd, s: t): p
        |> tile(p): col
        |> vec(x: 0.0, y: 1.0, z: 0.0): n
        |> surface(t, normal: n, color: col, refl: 0.20): hit -> hit
    | else -> best
| else -> best

// A back-facing surface receives neither diffuse nor specular light.
pub tor lighting { start: Vec, n: Vec, rd: Vec, ld: Vec, dist: f64 } -> Light
lighting = dot(a: n, b: ld): diff |> if(diff > 0.0)
| then |> blocked(ro: start, rd: ld, dist, i: 0): dark |> if(dark == 0)
    | then
        |> sub(a: ld, b: rd): delta
        |> unit(a: delta): half
        |> dot(a: n, b: half): h
        |> if(h > 0.0)
            | then
                |> scalar(v: h * h): p2
                |> scalar(v: p2 * p2): p4
                |> scalar(v: p4 * p4): p8
                |> scalar(v: p8 * p8): p16 -> { diff, spec: p16 * p16 * 0.6 }
            | else -> { diff, spec: 0.0 }
    | else -> { diff: 0.0, spec: 0.0 }
| else -> { diff: 0.0, spec: 0.0 }

// Keep the first intersection at the camera call site so its fixed
// origin can be folded into the sphere tests.
pub tor camera-hit { ro: Vec, rd: Vec } -> Hit
camera-hit = vec(x: 0.0, y: 0.0, z: 0.0): zero
    |> surface(t: 1.0e30, normal: zero, color: zero, refl: 0.0): miss
    |> nearer(ro, rd, i: 0, best: miss): a
    |> nearer(ro, rd, i: 1, best: a): b
    |> nearer(ro, rd, i: 2, best: b): c
    |> nearer(ro, rd, i: 3, best: c): d
    |> nearer(ro, rd, i: 4, best: d): e
    |> nearer(ro, rd, i: 5, best: e): nearest
    |> ground(ro, rd, best: nearest): hit -> hit

// Reflections have a different origin on each bounce. Test the same
// six spheres in the same order to preserve ties.
pub tor intersect { ro: Vec, rd: Vec } -> Hit
intersect = vec(x: 0.0, y: 0.0, z: 0.0): zero
    |> surface(t: 1.0e30, normal: zero, color: zero, refl: 0.0): miss
    |> nearer(ro, rd, i: 0, best: miss): a
    |> nearer(ro, rd, i: 1, best: a): b
    |> nearer(ro, rd, i: 2, best: b): c
    |> nearer(ro, rd, i: 3, best: c): d
    |> nearer(ro, rd, i: 4, best: d): e
    |> nearer(ro, rd, i: 5, best: e): nearest
    |> ground(ro, rd, best: nearest): hit -> hit

pub tor trace { ro: Vec, rd: Vec, hit: Hit, bounce: i64, weight: f64, acc: Vec } -> Vec
trace = if(hit.t == 1.0e30)
| then
    |> scalar(v: 0.5 * (rd.y + 1.0)): sky
    |> vec(x: 0.15 + 0.35 * sky, y: 0.25 + 0.45 * sky, z: 0.45 + 0.50 * sky): bg
    |> advance(a: acc, b: bg, s: weight): result -> result
| else
    |> vec(x: hit.nx, y: hit.ny, z: hit.nz): normal
    |> advance(a: ro, b: rd, s: hit.t): p
    |> advance(a: p, b: normal, s: 0.0001): start
    |> vec(x: 4.0 - p.x, y: 6.0 - p.y, z: -1.0 - p.z): delta
    |> dot(a: delta, b: delta): sq
    |> scalar(v: @sqrt(sq)): dist
    |> scale(a: delta, s: 1.0 / dist): ld
    |> lighting(start, n: normal, rd, ld, dist): light
    |> scalar(v: 0.14 + 0.86 * light.diff): shade
    |> vec(x: hit.r * shade + light.spec, y: hit.g * shade + light.spec, z: hit.b * shade + light.spec): local
    |> advance(a: acc, b: local, s: weight * (1.0 - hit.refl)): sum
    |> scalar(v: weight * hit.refl): next
    |> if(next < 0.01 or bounce == 3)
        | then -> sum
        | else
            |> dot(a: rd, b: normal): rdn
            |> advance(a: rd, b: normal, s: -2.0 * rdn): reflected
            |> unit(a: reflected): direction
            |> intersect(ro: start, rd: direction): nextHit
            |> trace(ro: start, rd: direction, hit: nextHit, bounce: bounce + 1, weight: next, acc: sum): result -> result

pub tor clamp { v: f64 } -> f64
clamp = if(v > 1.0)
| then -> 1.0
| else |> if(v < 0.0)
    | then -> 0.0
    | else -> v

pub tor sample { u: f64, v: f64, acc: Vec } -> Vec
sample = vec(x: u, y: v, z: -1.6): ray
    |> unit(a: ray): rd
    |> vec(x: 0.0, y: 0.35, z: 1.2): cam
    |> vec(x: 0.0, y: 0.0, z: 0.0): zero
    |> camera-hit(ro: cam, rd): first
    |> trace(ro: cam, rd, hit: first, bounce: 0, weight: 1.0, acc: zero): c
    |> clamp(v: c.x): r
    |> clamp(v: c.y): g
    |> clamp(v: c.z): b -> { x: acc.x + r, y: acc.y + g, z: acc.z + b }

pub tor quantize { value: f64 } -> i64
quantize -> @as(i64, @intFromFloat(value * 100.0 + 0.5))

pub tor scan { x: i64, v: f64, acc: Vec } -> Vec
scan = if(x < 512)
| then
    |> scalar(v: 2.0 * (@as(f64, @floatFromInt(x)) + 0.5) / 512.0 - 1.0): u
    |> sample(u, v, acc): sum
    |> scan(x: x + 1, v, acc: sum): result -> result
| else -> acc

pub tor render { y: i64, acc: Vec } -> Vec
render = if(y < 512)
| then
    |> scalar(v: 1.0 - 2.0 * (@as(f64, @floatFromInt(y)) + 0.5) / 512.0): v
    |> scan(x: 0, v, acc): sum
    |> render(y: y + 1, acc: sum): result -> result
| else -> acc

vec(x: 0.0, y: 0.0, z: 0.0): zero
    |> render(y: 0, acc: zero): total
    |> quantize(value: total.x): r
    |> quantize(value: total.y): g
    |> quantize(value: total.z): b
    |> std/io:print.ln("RESULT={{ r:d }}:{{ g:d }}:{{ b:d }}")
