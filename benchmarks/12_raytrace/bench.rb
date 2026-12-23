# frozen_string_literal: true

SX = [0.0, -2.1, 2.0, -0.8, 1.1, -1.2].freeze
SY = [0.0, -0.2, 0.1, 1.2, -0.4, -0.55].freeze
SZ = [-4.5, -5.2, -5.0, -6.2, -3.2, -3.4].freeze
SR = [1.0, 0.8, 0.9, 0.7, 0.45, 0.35].freeze
SR2 = SR.map { |r| r * r }.freeze
SINV_R = SR.map { |r| 1.0 / r }.freeze
SCR = [0.90, 0.20, 0.20, 0.95, 0.85, 0.25].freeze
SCG = [0.25, 0.85, 0.45, 0.85, 0.30, 0.90].freeze
SCB = [0.20, 0.30, 0.95, 0.20, 0.90, 0.90].freeze
SREFL = [0.35, 0.25, 0.45, 0.30, 0.50, 0.40].freeze

def trace_ray(rox, roy, roz, rdx, rdy, rdz, out)
  sx = SX
  sy = SY
  sz = SZ
  sr2 = SR2
  sinv_r = SINV_R
  scr = SCR
  scg = SCG
  scb = SCB
  srefl = SREFL

  accum_x = 0.0
  accum_y = 0.0
  accum_z = 0.0
  weight = 1.0

  bounce = 0
  while bounce < 4
    best_t = 1e30
    hit = false
    nx = 0.0
    ny = 0.0
    nz = 0.0
    col_x = 0.0
    col_y = 0.0
    col_z = 0.0
    refl = 0.0

    i = 0
    while i < 6
      ocx = rox - sx[i]
      ocy = roy - sy[i]
      ocz = roz - sz[i]
      b = ocx * rdx + ocy * rdy + ocz * rdz
      c = ocx * ocx + ocy * ocy + ocz * ocz - sr2[i]
      disc = b * b - c
      if disc > 0.0
        s = Math.sqrt(disc)
        t = -b - s
        t = -b + s if t < 1e-4
        if t > 1e-4 && t < best_t
          best_t = t
          px = rox + rdx * t
          py = roy + rdy * t
          pz = roz + rdz * t
          inv_r = sinv_r[i]
          nx = (px - sx[i]) * inv_r
          ny = (py - sy[i]) * inv_r
          nz = (pz - sz[i]) * inv_r
          col_x = scr[i]
          col_y = scg[i]
          col_z = scb[i]
          refl = srefl[i]
          hit = true
        end
      end
      i += 1
    end

    if rdy < -1e-6 || rdy > 1e-6
      t = (-1.0 - roy) / rdy
      if t > 1e-4 && t < best_t
        best_t = t
        px = rox + rdx * t
        pz = roz + rdz * t
        cx = (px * 1.5).floor
        cz = (pz * 1.5).floor
        if ((cx + cz) & 1) != 0
          col_x = 0.85
          col_y = 0.85
          col_z = 0.85
        else
          col_x = 0.20
          col_y = 0.22
          col_z = 0.26
        end
        nx = 0.0
        ny = 1.0
        nz = 0.0
        refl = 0.20
        hit = true
      end
    end

    unless hit
      sky = 0.5 * (rdy + 1.0)
      accum_x += (0.15 + 0.35 * sky) * weight
      accum_y += (0.25 + 0.45 * sky) * weight
      accum_z += (0.45 + 0.50 * sky) * weight
      break
    end

    px = rox + rdx * best_t
    py = roy + rdy * best_t
    pz = roz + rdz * best_t
    tlx = 4.0 - px
    tly = 6.0 - py
    tlz = -1.0 - pz
    ldist = Math.sqrt(tlx * tlx + tly * tly + tlz * tlz)
    inv_ld = 1.0 / ldist
    ldx = tlx * inv_ld
    ldy = tly * inv_ld
    ldz = tlz * inv_ld

    spx = px + nx * 1e-4
    spy = py + ny * 1e-4
    spz = pz + nz * 1e-4
    shadow = false
    i = 0
    while i < 6
      ocx = spx - sx[i]
      ocy = spy - sy[i]
      ocz = spz - sz[i]
      b = ocx * ldx + ocy * ldy + ocz * ldz
      c = ocx * ocx + ocy * ocy + ocz * ocz - sr2[i]
      disc = b * b - c
      if disc > 0.0
        t = -b - Math.sqrt(disc)
        if t > 1e-4 && t < ldist
          shadow = true
          break
        end
      end
      i += 1
    end

    diff = 0.0
    spec = 0.0
    unless shadow
      ndl = nx * ldx + ny * ldy + nz * ldz
      if ndl > 0.0
        diff = ndl
        hx = ldx - rdx
        hy = ldy - rdy
        hz = ldz - rdz
        hinv = 1.0 / Math.sqrt(hx * hx + hy * hy + hz * hz)
        ndh = nx * (hx * hinv) + ny * (hy * hinv) + nz * (hz * hinv)
        if ndh > 0.0
          p2 = ndh * ndh
          p4 = p2 * p2
          p8 = p4 * p4
          p16 = p8 * p8
          spec = p16 * p16 * 0.6
        end
      end
    end

    shade = 0.14 + 0.86 * diff
    wlocal = weight * (1.0 - refl)
    accum_x += (col_x * shade + spec) * wlocal
    accum_y += (col_y * shade + spec) * wlocal
    accum_z += (col_z * shade + spec) * wlocal
    weight *= refl
    break if weight < 0.01

    rdn2 = 2.0 * (rdx * nx + rdy * ny + rdz * nz)
    rx = rdx - nx * rdn2
    ry = rdy - ny * rdn2
    rz = rdz - nz * rdn2
    rinv = 1.0 / Math.sqrt(rx * rx + ry * ry + rz * rz)
    rdx = rx * rinv
    rdy = ry * rinv
    rdz = rz * rinv
    rox = spx
    roy = spy
    roz = spz
    bounce += 1
  end

  out[0] = accum_x
  out[1] = accum_y
  out[2] = accum_z
end

def run_raytrace
  w = 512
  h = 512
  sum_r = 0.0
  sum_g = 0.0
  sum_b = 0.0
  out = [0.0, 0.0, 0.0]

  y = 0
  while y < h
    v = 1.0 - 2.0 * (y + 0.5) / h
    x = 0
    while x < w
      u = 2.0 * (x + 0.5) / w - 1.0
      inv = 1.0 / Math.sqrt(u * u + v * v + 2.56)
      trace_ray(0.0, 0.35, 1.2, u * inv, v * inv, -1.6 * inv, out)
      r = out[0]
      g = out[1]
      b = out[2]
      r = 1.0 if r > 1.0
      r = 0.0 if r < 0.0
      g = 1.0 if g > 1.0
      g = 0.0 if g < 0.0
      b = 1.0 if b > 1.0
      b = 0.0 if b < 0.0
      sum_r += r
      sum_g += g
      sum_b += b
      x += 1
    end
    y += 1
  end

  qr = (sum_r * 100.0 + 0.5).to_i
  qg = (sum_g * 100.0 + 0.5).to_i
  qb = (sum_b * 100.0 + 0.5).to_i
  [qr, qg, qb]
end

qr, qg, qb = run_raytrace
puts "RESULT=#{qr}:#{qg}:#{qb}"
