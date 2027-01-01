// HBench 02 · N-body · five bodies, 20 million steps
// Apply all ten pair impulses in order before advancing the five positions.
// Adapted from benchmarks/02_nbody/bench.c (24dd672, BSD-3-Clause).

import std/io
import std/grid

std/grid:new(bd, size: 5) { x: 0.0[f64], y: 0.0[f64], z: 0.0[f64], vx: 0.0[f64], vy: 0.0[f64], vz: 0.0[f64], m: 0.0[f64] }

pub tor idv { v: i64 } -> i64
idv -> v

pub tor idd { v: f64 } -> f64
idd -> v

// Based on the NetWasm Koru port.
// Initial conditions from benchmarks/02_nbody/bench.c. Scale velocities by
// days per year and masses by solar mass after decoding the raw f64 values.
// body 0 — Sun: position/velocity zero, mass = SolarMass.
std/grid:stored {
    bd[0].x: 0.0,
    bd[0].y: 0.0,
    bd[0].z: 0.0,
    bd[0].vx: 0.0,
    bd[0].vy: 0.0,
    bd[0].vz: 0.0,
    bd[0].m: (4.0 * 3.141592653589793 * 3.141592653589793)
}
// Jupiter
std/grid:stored {
    bd[1].x: @as(f64, @bitCast(@as(i64, 4617136985637443884))),
    bd[1].y: @as(f64, @bitCast(@as(i64, -4615467600764216452))),
    bd[1].z: @as(f64, @bitCast(@as(i64, -4631240860977730576))),
    bd[1].vx: @as(f64, @bitCast(@as(i64, 4565298575141802505))) * 365.24,
    bd[1].vy: @as(f64, @bitCast(@as(i64, 4575526377712152758))) * 365.24,
    bd[1].vz: @as(f64, @bitCast(@as(i64, -4678648916774830720))) * 365.24,
    bd[1].m: @as(f64, @bitCast(@as(i64, 4561945624537448757))) * (4.0 * 3.141592653589793 * 3.141592653589793)
}
// Saturn
std/grid:stored {
    bd[2].x: @as(f64, @bitCast(@as(i64, 4620886515960171111))),
    bd[2].y: @as(f64, @bitCast(@as(i64, 4616330128746480048))),
    bd[2].z: @as(f64, @bitCast(@as(i64, -4622431185293064580))),
    bd[2].vx: @as(f64, @bitCast(@as(i64, -4654844366491345546))) * 365.24,
    bd[2].vy: @as(f64, @bitCast(@as(i64, 4572412932590500024))) * 365.24,
    bd[2].vz: @as(f64, @bitCast(@as(i64, 4537421943404317376))) * 365.24,
    bd[2].m: @as(f64, @bitCast(@as(i64, 4553909289163810552))) * (4.0 * 3.141592653589793 * 3.141592653589793)
}
// Uranus
std/grid:stored {
    bd[3].x: @as(f64, @bitCast(@as(i64, 4623448502799161807))),
    bd[3].y: @as(f64, @bitCast(@as(i64, -4598675596822288770))),
    bd[3].z: @as(f64, @bitCast(@as(i64, -4626158513131520608))),
    bd[3].vx: @as(f64, @bitCast(@as(i64, 4568982327883454804))) * 365.24,
    bd[3].vy: @as(f64, @bitCast(@as(i64, 4567630804959669473))) * 365.24,
    bd[3].vz: @as(f64, @bitCast(@as(i64, -4683997032734786912))) * 365.24,
    bd[3].m: @as(f64, @bitCast(@as(i64, 4541568263676574678))) * (4.0 * 3.141592653589793 * 3.141592653589793)
}
// Neptune
std/grid:stored {
    bd[4].x: @as(f64, @bitCast(@as(i64, 4624847617829197610))),
    bd[4].y: @as(f64, @bitCast(@as(i64, -4595383180696444384))),
    bd[4].z: @as(f64, @bitCast(@as(i64, 4595626498235032896))),
    bd[4].vx: @as(f64, @bitCast(@as(i64, 4568327644518236960))) * 365.24,
    bd[4].vy: @as(f64, @bitCast(@as(i64, 4565151762383216008))) * 365.24,
    bd[4].vz: @as(f64, @bitCast(@as(i64, -4676722100952656048))) * 365.24,
    bd[4].m: @as(f64, @bitCast(@as(i64, 4542726933152861932))) * (4.0 * 3.141592653589793 * 3.141592653589793)
}

// offset — the reference's momentum-zeroing pass, k ascending:
// px += vx*mass per body; at k==5 write sun.v = -p / SolarMass.
pub tor offset { k: i64, px: f64, py: f64, pz: f64 } -> i64
offset = if(k < 5)
| then
    |> idd(v: px + bd[k].vx * bd[k].m): npx
    |> idd(v: py + bd[k].vy * bd[k].m): npy
    |> idd(v: pz + bd[k].vz * bd[k].m): npz
    |> idv(v: k + 1): nxt
    |> offset(k: nxt, px: npx, py: npy, pz: npz): r -> r
| else
    |> std/grid:stored { bd[0].vx: -px / (4.0 * 3.141592653589793 * 3.141592653589793), bd[0].vy: -py / (4.0 * 3.141592653589793 * 3.141592653589793), bd[0].vz: -pz / (4.0 * 3.141592653589793 * 3.141592653589793) }
    |> idv(v: k): r -> r

offset(k: 0, px: 0.0, py: 0.0, pz: 0.0): _

// ---- step: pairwise impulses (i asc, j=i+1..5) then drifts (i asc) ----
// Each velocity change uses the mass of the other body.
pub tor impulse { i: i64, j: i64 } -> i64
impulse = if(j < 5)
| then
    |> idd(v: bd[i].x - bd[j].x): dx
    |> idd(v: bd[i].y - bd[j].y): dy
    |> idd(v: bd[i].z - bd[j].z): dz
    |> idd(v: dx * dx + dy * dy + dz * dz): dsq
    |> idd(v: 0.01 / (dsq * @sqrt(dsq))): mag
    |> idd(v: bd[i].m * mag): asc
    |> idd(v: bd[j].m * mag): bsc
    |> std/grid:stored { bd[i].vx: bd[i].vx - dx * bsc, bd[i].vy: bd[i].vy - dy * bsc, bd[i].vz: bd[i].vz - dz * bsc }
    |> std/grid:stored { bd[j].vx: bd[j].vx + dx * asc, bd[j].vy: bd[j].vy + dy * asc, bd[j].vz: bd[j].vz + dz * asc }
    |> idv(v: j + 1): nxt
    |> impulse(i, j: nxt): r -> r
| else -> j

// pairs-i — every j>i for body i, then next i.
pub tor pairs-i { i: i64 } -> i64
pairs-i = if(i < 4)
| then
    |> impulse(i, j: i + 1): _
    |> idv(v: i + 1): nxt
    |> pairs-i(i: nxt): r -> r
| else -> i

// drift — x += dt*vx per body, i ascending (the reference's second loop).
pub tor drift { i: i64 } -> i64
drift = if(i < 5)
| then
    |> std/grid:stored { bd[i].x: bd[i].x + 0.01 * bd[i].vx, bd[i].y: bd[i].y + 0.01 * bd[i].vy, bd[i].z: bd[i].z + 0.01 * bd[i].vz }
    |> idv(v: i + 1): nxt
    |> drift(i: nxt): r -> r
| else -> i

pub tor stepn { s: i64 } -> i64
stepn = if(s < 20000000)
| then
    |> pairs-i(i: 0): _
    |> drift(i: 0): _
    |> idv(v: s + 1): nxt
    |> stepn(s: nxt): r -> r
| else -> s

stepn(s: 0): _

// For each i, add kinetic energy before subtracting each pair potential.
pub tor pe-fold { i: i64, j: i64, acc: f64 } -> f64
pe-fold = if(j < 5)
| then
    |> idd(v: bd[i].x - bd[j].x): dx
    |> idd(v: bd[i].y - bd[j].y): dy
    |> idd(v: bd[i].z - bd[j].z): dz
    |> idd(v: dx * dx + dy * dy + dz * dz): dsq
    |> idd(v: bd[i].m * bd[j].m / @sqrt(dsq)): pe
    |> idd(v: acc - pe): na
    |> idv(v: j + 1): nxt
    |> pe-fold(i, j: nxt, acc: na): r -> r
| else -> acc

pub tor energy { i: i64, acc: f64 } -> f64
energy = if(i < 5)
| then
    |> idd(v: bd[i].vx * bd[i].vx + bd[i].vy * bd[i].vy + bd[i].vz * bd[i].vz): ks
    |> idd(v: 0.5 * bd[i].m * ks): ke
    |> idd(v: acc + ke): a1
    |> pe-fold(i, j: i + 1, acc: a1): a2
    |> idv(v: i + 1): nxt
    |> energy(i: nxt, acc: a2): r -> r
| else -> acc

// Round the signed energy to the nearest billionth, ties away from zero.
pub tor scaled { e: f64 } -> i64
scaled = if(e < 0.0)
| then -> @as(i64, @intFromFloat(e * 1000000000.0 - 0.5))
| else -> @as(i64, @intFromFloat(e * 1000000000.0 + 0.5))

energy(i: 0, acc: 0.0): en
    |> scaled(e: en): result
    |> std/io:print.ln("RESULT={{ result:d }}")
