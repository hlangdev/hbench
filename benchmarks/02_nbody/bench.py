import math


def main() -> None:
    pi = 3.141592653589793
    solar = 4.0 * pi * pi
    days = 365.24

    x0, y0, z0 = 0.0, 0.0, 0.0
    vx0, vy0, vz0 = 0.0, 0.0, 0.0
    m0 = solar

    x1, y1, z1 = 4.8414314424647209, -1.16032004402742839, -0.103622044471123109
    vx1 = 0.00166007664274403694 * days
    vy1 = 0.00769901118419740425 * days
    vz1 = -0.0000690460016972063023 * days
    m1 = 0.000954791938424326609 * solar

    x2, y2, z2 = 8.34336671824457987, 4.12479856412430479, -0.403523417114321381
    vx2 = -0.00276742510726862411 * days
    vy2 = 0.00499852801234917238 * days
    vz2 = 0.0000230417297573763929 * days
    m2 = 0.000285885980666130812 * solar

    x3, y3, z3 = 12.894369562139131, -15.1111514016986312, -0.223307578892655734
    vx3 = 0.00296460137564761618 * days
    vy3 = 0.0023784717395948095 * days
    vz3 = -0.0000296589568540237556 * days
    m3 = 0.0000436624404335156298 * solar

    x4, y4, z4 = 15.3796971148509165, -25.9193146099879641, 0.179258772950371181
    vx4 = 0.00268067772490389322 * days
    vy4 = 0.00162824170038242295 * days
    vz4 = -0.000095159225451971587 * days
    m4 = 0.0000515138902046611451 * solar

    px = vx1 * m1 + vx2 * m2 + vx3 * m3 + vx4 * m4
    py = vy1 * m1 + vy2 * m2 + vy3 * m3 + vy4 * m4
    pz = vz1 * m1 + vz2 * m2 + vz3 * m3 + vz4 * m4
    vx0 = -px / solar
    vy0 = -py / solar
    vz0 = -pz / solar

    dt = 0.01
    sqrt = math.sqrt

    for _ in range(20_000_000):
        dx = x0 - x1; dy = y0 - y1; dz = z0 - z1
        d2 = dx * dx + dy * dy + dz * dz
        mag = dt / (d2 * sqrt(d2))
        mj = m1 * mag; mi = m0 * mag
        vx0 -= dx * mj; vy0 -= dy * mj; vz0 -= dz * mj
        vx1 += dx * mi; vy1 += dy * mi; vz1 += dz * mi

        dx = x0 - x2; dy = y0 - y2; dz = z0 - z2
        d2 = dx * dx + dy * dy + dz * dz
        mag = dt / (d2 * sqrt(d2))
        mj = m2 * mag; mi = m0 * mag
        vx0 -= dx * mj; vy0 -= dy * mj; vz0 -= dz * mj
        vx2 += dx * mi; vy2 += dy * mi; vz2 += dz * mi

        dx = x0 - x3; dy = y0 - y3; dz = z0 - z3
        d2 = dx * dx + dy * dy + dz * dz
        mag = dt / (d2 * sqrt(d2))
        mj = m3 * mag; mi = m0 * mag
        vx0 -= dx * mj; vy0 -= dy * mj; vz0 -= dz * mj
        vx3 += dx * mi; vy3 += dy * mi; vz3 += dz * mi

        dx = x0 - x4; dy = y0 - y4; dz = z0 - z4
        d2 = dx * dx + dy * dy + dz * dz
        mag = dt / (d2 * sqrt(d2))
        mj = m4 * mag; mi = m0 * mag
        vx0 -= dx * mj; vy0 -= dy * mj; vz0 -= dz * mj
        vx4 += dx * mi; vy4 += dy * mi; vz4 += dz * mi

        dx = x1 - x2; dy = y1 - y2; dz = z1 - z2
        d2 = dx * dx + dy * dy + dz * dz
        mag = dt / (d2 * sqrt(d2))
        mj = m2 * mag; mi = m1 * mag
        vx1 -= dx * mj; vy1 -= dy * mj; vz1 -= dz * mj
        vx2 += dx * mi; vy2 += dy * mi; vz2 += dz * mi

        dx = x1 - x3; dy = y1 - y3; dz = z1 - z3
        d2 = dx * dx + dy * dy + dz * dz
        mag = dt / (d2 * sqrt(d2))
        mj = m3 * mag; mi = m1 * mag
        vx1 -= dx * mj; vy1 -= dy * mj; vz1 -= dz * mj
        vx3 += dx * mi; vy3 += dy * mi; vz3 += dz * mi

        dx = x1 - x4; dy = y1 - y4; dz = z1 - z4
        d2 = dx * dx + dy * dy + dz * dz
        mag = dt / (d2 * sqrt(d2))
        mj = m4 * mag; mi = m1 * mag
        vx1 -= dx * mj; vy1 -= dy * mj; vz1 -= dz * mj
        vx4 += dx * mi; vy4 += dy * mi; vz4 += dz * mi

        dx = x2 - x3; dy = y2 - y3; dz = z2 - z3
        d2 = dx * dx + dy * dy + dz * dz
        mag = dt / (d2 * sqrt(d2))
        mj = m3 * mag; mi = m2 * mag
        vx2 -= dx * mj; vy2 -= dy * mj; vz2 -= dz * mj
        vx3 += dx * mi; vy3 += dy * mi; vz3 += dz * mi

        dx = x2 - x4; dy = y2 - y4; dz = z2 - z4
        d2 = dx * dx + dy * dy + dz * dz
        mag = dt / (d2 * sqrt(d2))
        mj = m4 * mag; mi = m2 * mag
        vx2 -= dx * mj; vy2 -= dy * mj; vz2 -= dz * mj
        vx4 += dx * mi; vy4 += dy * mi; vz4 += dz * mi

        dx = x3 - x4; dy = y3 - y4; dz = z3 - z4
        d2 = dx * dx + dy * dy + dz * dz
        mag = dt / (d2 * sqrt(d2))
        mj = m4 * mag; mi = m3 * mag
        vx3 -= dx * mj; vy3 -= dy * mj; vz3 -= dz * mj
        vx4 += dx * mi; vy4 += dy * mi; vz4 += dz * mi

        x0 += vx0 * dt; y0 += vy0 * dt; z0 += vz0 * dt
        x1 += vx1 * dt; y1 += vy1 * dt; z1 += vz1 * dt
        x2 += vx2 * dt; y2 += vy2 * dt; z2 += vz2 * dt
        x3 += vx3 * dt; y3 += vy3 * dt; z3 += vz3 * dt
        x4 += vx4 * dt; y4 += vy4 * dt; z4 += vz4 * dt

    bodies = (
        (x0, y0, z0, vx0, vy0, vz0, m0),
        (x1, y1, z1, vx1, vy1, vz1, m1),
        (x2, y2, z2, vx2, vy2, vz2, m2),
        (x3, y3, z3, vx3, vy3, vz3, m3),
        (x4, y4, z4, vx4, vy4, vz4, m4),
    )
    e = 0.0
    for i in range(5):
        xi, yi, zi, vxi, vyi, vzi, mi = bodies[i]
        e += 0.5 * mi * (vxi * vxi + vyi * vyi + vzi * vzi)
        for j in range(i + 1, 5):
            xj, yj, zj, _, _, _, mj = bodies[j]
            dx = xi - xj
            dy = yi - yj
            dz = zi - zj
            e -= (mi * mj) / sqrt(dx * dx + dy * dy + dz * dz)

    scaled = int(e * 1_000_000_000.0 + (-0.5 if e < 0.0 else 0.5))
    print(f"RESULT={scaled}")


if __name__ == "__main__":
    main()
