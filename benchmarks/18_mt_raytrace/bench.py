import math
import os
import struct
from concurrent.futures import ThreadPoolExecutor

WIDTH = 1024
HEIGHT = 1024
AA = 4
THREADS = 16


def worker(tid: int) -> list[tuple[int, float, float, float]]:
    sqrt = math.sqrt
    floor = math.floor

    spheres = (
        (0.0, 0.0, -4.5, 1.0, 1.0, 0.90, 0.25, 0.20, 0.35),
        (-2.1, -0.2, -5.2, 0.64, 1.0 / 0.8, 0.20, 0.85, 0.30, 0.25),
        (2.0, 0.1, -5.0, 0.81, 1.0 / 0.9, 0.20, 0.45, 0.95, 0.45),
        (-0.8, 1.2, -6.2, 0.49, 1.0 / 0.7, 0.95, 0.85, 0.20, 0.30),
        (1.1, -0.4, -3.2, 0.2025, 1.0 / 0.45, 0.85, 0.30, 0.90, 0.50),
        (-1.2, -0.55, -3.4, 0.1225, 1.0 / 0.35, 0.25, 0.90, 0.90, 0.40),
    )

    cam_x = 0.0
    cam_y = 0.35
    cam_z = 1.2
    lx = 4.0
    ly = 6.0
    lz = -1.0
    inv_aa = 1.0 / (AA * AA)
    aa_offsets = ((0.5 / AA), (1.5 / AA), (2.5 / AA), (3.5 / AA))
    inv_w2 = 2.0 / WIDTH
    inv_h2 = 2.0 / HEIGHT

    # Precompute u values for every (x, sx)
    u_rows = [
        (
            (x + aa_offsets[0]) * inv_w2 - 1.0,
            (x + aa_offsets[1]) * inv_w2 - 1.0,
            (x + aa_offsets[2]) * inv_w2 - 1.0,
            (x + aa_offsets[3]) * inv_w2 - 1.0,
        )
        for x in range(WIDTH)
    ]

    results = []
    for y in range(tid, HEIGHT, THREADS):
        rr = 0.0
        rg = 0.0
        rb = 0.0
        vs = (
            1.0 - (y + aa_offsets[0]) * inv_h2,
            1.0 - (y + aa_offsets[1]) * inv_h2,
            1.0 - (y + aa_offsets[2]) * inv_h2,
            1.0 - (y + aa_offsets[3]) * inv_h2,
        )
        v2s = (
            vs[0] * vs[0] + 2.56,
            vs[1] * vs[1] + 2.56,
            vs[2] * vs[2] + 2.56,
            vs[3] * vs[3] + 2.56,
        )

        for ux in u_rows:
            pr = 0.0
            pg = 0.0
            pb = 0.0
            for sy in range(4):
                v = vs[sy]
                v2_z2 = v2s[sy]
                for u in ux:
                    inv_len = 1.0 / sqrt(u * u + v2_z2)
                    rdx = u * inv_len
                    rdy = v * inv_len
                    rdz = -1.6 * inv_len
                    rox = cam_x
                    roy = cam_y
                    roz = cam_z

                    ar = 0.0
                    ag = 0.0
                    ab = 0.0
                    weight = 1.0

                    for _ in range(4):
                        best_t = 1e30
                        hit = 0
                        nx = 0.0; ny = 0.0; nz = 0.0
                        cr = 0.0; cg = 0.0; cb = 0.0
                        refl = 0.0

                        for scx, scy, scz, sr2, sinvr, scr, scg, scb, srefl in spheres:
                            ocx = rox - scx
                            ocy = roy - scy
                            ocz = roz - scz
                            b = ocx * rdx + ocy * rdy + ocz * rdz
                            c = ocx * ocx + ocy * ocy + ocz * ocz - sr2
                            disc = b * b - c
                            if disc > 0.0:
                                s = sqrt(disc)
                                t = -b - s
                                if t < 1e-4:
                                    t = -b + s
                                if 1e-4 < t < best_t:
                                    best_t = t
                                    nx = (rox + rdx * t - scx) * sinvr
                                    ny = (roy + rdy * t - scy) * sinvr
                                    nz = (roz + rdz * t - scz) * sinvr
                                    cr = scr; cg = scg; cb = scb
                                    refl = srefl
                                    hit = 1

                        if rdy < -1e-6 or rdy > 1e-6:
                            t = (-1.0 - roy) / rdy
                            if 1e-4 < t < best_t:
                                best_t = t
                                px_chk = rox + rdx * t
                                pz_chk = roz + rdz * t
                                if (floor(px_chk * 1.5) + floor(pz_chk * 1.5)) & 1:
                                    cr = 0.85; cg = 0.85; cb = 0.85
                                else:
                                    cr = 0.20; cg = 0.22; cb = 0.26
                                nx = 0.0; ny = 1.0; nz = 0.0
                                refl = 0.20
                                hit = 1

                        if not hit:
                            sky = 0.5 * (rdy + 1.0)
                            ar += (0.15 + 0.35 * sky) * weight
                            ag += (0.25 + 0.45 * sky) * weight
                            ab += (0.45 + 0.50 * sky) * weight
                            break

                        px = rox + rdx * best_t
                        py = roy + rdy * best_t
                        pz = roz + rdz * best_t

                        tlx = lx - px
                        tly = ly - py
                        tlz = lz - pz
                        ldist = sqrt(tlx * tlx + tly * tly + tlz * tlz)
                        inv_ld = 1.0 / ldist
                        ldx = tlx * inv_ld
                        ldy = tly * inv_ld
                        ldz = tlz * inv_ld

                        spx = px + nx * 1e-4
                        spy = py + ny * 1e-4
                        spz = pz + nz * 1e-4

                        shadowed = False
                        for scx, scy, scz, sr2, _, _, _, _, _ in spheres:
                            ocx = spx - scx
                            ocy = spy - scy
                            ocz = spz - scz
                            b = ocx * ldx + ocy * ldy + ocz * ldz
                            c = ocx * ocx + ocy * ocy + ocz * ocz - sr2
                            disc = b * b - c
                            if disc > 0.0:
                                t = -b - sqrt(disc)
                                if 1e-4 < t < ldist:
                                    shadowed = True
                                    break

                        diff = 0.0
                        spec = 0.0
                        if not shadowed:
                            ndl = nx * ldx + ny * ldy + nz * ldz
                            if ndl > 0.0:
                                diff = ndl
                                hx = ldx - rdx
                                hy = ldy - rdy
                                hz = ldz - rdz
                                inv_h = 1.0 / sqrt(hx * hx + hy * hy + hz * hz)
                                ndh = (nx * hx + ny * hy + nz * hz) * inv_h
                                if ndh > 0.0:
                                    p2 = ndh * ndh
                                    p4 = p2 * p2
                                    p8 = p4 * p4
                                    p16 = p8 * p8
                                    spec = p16 * p16 * 0.6

                        shade = 0.14 + 0.86 * diff
                        w1 = weight * (1.0 - refl)
                        ar += (cr * shade + spec) * w1
                        ag += (cg * shade + spec) * w1
                        ab += (cb * shade + spec) * w1

                        weight *= refl
                        if weight < 0.01:
                            break

                        rdn2 = 2.0 * (rdx * nx + rdy * ny + rdz * nz)
                        rrx = rdx - nx * rdn2
                        rry = rdy - ny * rdn2
                        rrz = rdz - nz * rdn2
                        inv_r = 1.0 / sqrt(rrx * rrx + rry * rry + rrz * rrz)
                        rdx = rrx * inv_r
                        rdy = rry * inv_r
                        rdz = rrz * inv_r
                        rox = spx
                        roy = spy
                        roz = spz

                    pr += 1.0 if ar > 1.0 else (0.0 if ar < 0.0 else ar)
                    pg += 1.0 if ag > 1.0 else (0.0 if ag < 0.0 else ag)
                    pb += 1.0 if ab > 1.0 else (0.0 if ab < 0.0 else ab)

            rr += pr * inv_aa
            rg += pg * inv_aa
            rb += pb * inv_aa

        results.append((y, rr, rg, rb))

    return results


def _read_exact(fd: int, n: int) -> bytes:
    chunks = []
    rem = n
    while rem > 0:
        data = os.read(fd, rem)
        if not data:
            break
        chunks.append(data)
        rem -= len(data)
    return b"".join(chunks)


def main() -> None:
    row_r = [0.0] * HEIGHT
    row_g = [0.0] * HEIGHT
    row_b = [0.0] * HEIGHT

    rows_per = HEIGHT // THREADS
    payload_size = rows_per * 28  # <i3d = 4 + 24 = 28 bytes (64 * 28 = 1792 bytes)

    if hasattr(os, "fork"):
        pipes = []
        for t in range(THREADS):
            rfd, wfd = os.pipe()
            pid = os.fork()
            if pid == 0:
                os.close(rfd)
                for pr, _ in pipes:
                    os.close(pr)
                res = worker(t)
                buf = bytearray(payload_size)
                off = 0
                pack_into = struct.pack_into
                for y, rr, rg, rb in res:
                    pack_into("<i3d", buf, off, y, rr, rg, rb)
                    off += 28
                os.write(wfd, buf)
                os.close(wfd)
                os._exit(0)
            os.close(wfd)
            pipes.append((rfd, pid))

        unpack_from = struct.Struct("<i3d").unpack_from
        for rfd, pid in pipes:
            raw = _read_exact(rfd, payload_size)
            os.close(rfd)
            os.waitpid(pid, 0)
            for off in range(0, payload_size, 28):
                y, rr, rg, rb = unpack_from(raw, off)
                row_r[y] = rr
                row_g[y] = rg
                row_b[y] = rb
    else:
        with ThreadPoolExecutor(max_workers=THREADS) as ex:
            for res in ex.map(worker, range(THREADS)):
                for y, rr, rg, rb in res:
                    row_r[y] = rr
                    row_g[y] = rg
                    row_b[y] = rb

    sum_r = 0.0
    sum_g = 0.0
    sum_b = 0.0
    for y in range(HEIGHT):
        sum_r += row_r[y]
        sum_g += row_g[y]
        sum_b += row_b[y]

    qr = int(sum_r * 100.0 + 0.5)
    qg = int(sum_g * 100.0 + 0.5)
    qb = int(sum_b * 100.0 + 0.5)
    print(f"RESULT={qr}:{qg}:{qb}")


if __name__ == "__main__":
    main()
