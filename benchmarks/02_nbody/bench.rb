# frozen_string_literal: true

def advance(px, py, pz, vx, vy, vz, mass, n, dt)
  i = 0
  while i < n
    bix = px[i]
    biy = py[i]
    biz = pz[i]
    bivx = vx[i]
    bivy = vy[i]
    bivz = vz[i]
    bim = mass[i]

    j = i + 1
    while j < n
      dx = bix - px[j]
      dy = biy - py[j]
      dz = biz - pz[j]
      dist2 = dx * dx + dy * dy + dz * dz
      dist = Math.sqrt(dist2)
      mag = dt / (dist2 * dist)
      mj = mass[j] * mag
      mi = bim * mag
      bivx -= dx * mj
      bivy -= dy * mj
      bivz -= dz * mj
      vx[j] += dx * mi
      vy[j] += dy * mi
      vz[j] += dz * mi
      j += 1
    end

    vx[i] = bivx
    vy[i] = bivy
    vz[i] = bivz
    i += 1
  end

  i = 0
  while i < n
    px[i] += vx[i] * dt
    py[i] += vy[i] * dt
    pz[i] += vz[i] * dt
    i += 1
  end
end

def energy(px, py, pz, vx, vy, vz, mass, n)
  e = 0.0
  i = 0
  while i < n
    bix = px[i]
    biy = py[i]
    biz = pz[i]
    bivx = vx[i]
    bivy = vy[i]
    bivz = vz[i]
    bim = mass[i]
    e += 0.5 * bim * (bivx * bivx + bivy * bivy + bivz * bivz)

    j = i + 1
    while j < n
      dx = bix - px[j]
      dy = biy - py[j]
      dz = biz - pz[j]
      e -= (bim * mass[j]) / Math.sqrt(dx * dx + dy * dy + dz * dz)
      j += 1
    end
    i += 1
  end
  e
end

def run_nbody(steps)
  pi = 3.141592653589793
  solar = 4.0 * pi * pi
  days = 365.24

  px = [0.0, 4.8414314424647209, 8.34336671824457987, 12.894369562139131, 15.3796971148509165]
  py = [0.0, -1.16032004402742839, 4.12479856412430479, -15.1111514016986312, -25.9193146099879641]
  pz = [0.0, -0.103622044471123109, -0.403523417114321381, -0.223307578892655734, 0.179258772950371181]

  vx = [
    0.0,
    0.00166007664274403694 * days,
    -0.00276742510726862411 * days,
    0.00296460137564761618 * days,
    0.00268067772490389322 * days
  ]
  vy = [
    0.0,
    0.00769901118419740425 * days,
    0.00499852801234917238 * days,
    0.0023784717395948095 * days,
    0.00162824170038242295 * days
  ]
  vz = [
    0.0,
    -0.0000690460016972063023 * days,
    0.0000230417297573763929 * days,
    -0.0000296589568540237556 * days,
    -0.000095159225451971587 * days
  ]
  mass = [
    solar,
    0.000954791938424326609 * solar,
    0.000285885980666130812 * solar,
    0.0000436624404335156298 * solar,
    0.0000515138902046611451 * solar
  ]

  mx = 0.0
  my = 0.0
  mz = 0.0
  i = 0
  while i < 5
    mx += vx[i] * mass[i]
    my += vy[i] * mass[i]
    mz += vz[i] * mass[i]
    i += 1
  end
  vx[0] = -mx / solar
  vy[0] = -my / solar
  vz[0] = -mz / solar

  s = 0
  while s < steps
    advance(px, py, pz, vx, vy, vz, mass, 5, 0.01)
    s += 1
  end

  energy(px, py, pz, vx, vy, vz, mass, 5)
end

e = run_nbody(20_000_000)
scaled = (e * 1_000_000_000.0 + (e < 0.0 ? -0.5 : 0.5)).to_i
puts "RESULT=#{scaled}"
