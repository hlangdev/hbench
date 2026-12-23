import os
import struct
from concurrent.futures import ThreadPoolExecutor

WIDTH = 4096
HEIGHT = 4096
MAX_ITER = 256
THREADS = 16


def worker(tid: int) -> tuple[int, int, int]:
    row_bytes = WIDTH >> 3
    inv_w = 2.0 / WIDTH
    inv_h = 2.0 / HEIGHT
    crs = [x * inv_w - 1.5 for x in range(WIDTH)]
    row = bytearray(row_bytes)
    mask64 = 0xFFFFFFFFFFFFFFFF
    fnv_offset = 14695981039346656037
    fnv_prime = 1099511628211
    c_mix = 0x9E3779B97F4A7C15

    inside = 0
    total_iters = 0
    xor_hash = 0
    iter_range = range(MAX_ITER)

    for y in range(tid, HEIGHT, THREADS):
        ci = y * inv_h - 1.0
        byte_acc = 0
        bit_cnt = 0
        ridx = 0
        rh = fnv_offset ^ (((y + 1) * c_mix) & mask64)
        for cr in crs:
            zr = 0.0
            zi = 0.0
            iters = 0
            for iters in iter_range:
                zr2 = zr * zr
                zi2 = zi * zi
                if zr2 + zi2 > 4.0:
                    total_iters += iters
                    byte_acc <<= 1
                    break
                zi = 2.0 * zr * zi + ci
                zr = zr2 - zi2 + cr
            else:
                total_iters += MAX_ITER
                byte_acc = (byte_acc << 1) | 1
                inside += 1
            bit_cnt += 1
            if bit_cnt == 8:
                row[ridx] = byte_acc
                ridx += 1
                rh = ((rh ^ byte_acc) * fnv_prime) & mask64
                byte_acc = 0
                bit_cnt = 0
        xor_hash ^= rh

    return inside, total_iters, xor_hash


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
    inside = 0
    iters = 0
    hval = 0

    if hasattr(os, "fork"):
        pipes = []
        pids = []
        for t in range(THREADS):
            rfd, wfd = os.pipe()
            pid = os.fork()
            if pid == 0:
                os.close(rfd)
                for pr, _ in pipes:
                    os.close(pr)
                res = worker(t)
                os.write(wfd, struct.pack("<3Q", *res))
                os.close(wfd)
                os._exit(0)
            os.close(wfd)
            pipes.append((rfd, pid))
            pids.append(pid)

        for rfd, pid in pipes:
            raw = _read_exact(rfd, 24)
            os.close(rfd)
            os.waitpid(pid, 0)
            w_in, w_it, w_h = struct.unpack("<3Q", raw)
            inside += w_in
            iters += w_it
            hval ^= w_h
    else:
        with ThreadPoolExecutor(max_workers=THREADS) as ex:
            for w_in, w_it, w_h in ex.map(worker, range(THREADS)):
                inside += w_in
                iters += w_it
                hval ^= w_h

    print(f"RESULT={inside}:{iters}:{hval}")


if __name__ == "__main__":
    main()
