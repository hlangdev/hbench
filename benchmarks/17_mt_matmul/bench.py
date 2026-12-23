import os
import struct
from concurrent.futures import ThreadPoolExecutor
from operator import mul

MAT_N = 1024
THREADS = 16


def worker_rows(r0: int, r1: int, a: list[list[float]], b_t: list[list[float]]) -> tuple[float, float]:
    n = MAT_N
    fsum = sum
    fmap = map
    fmul = mul
    trace = 0.0
    sample = 0.0

    for i in range(r0, r1):
        ai = a[i]
        ci = [fsum(fmap(fmul, ai, bj)) for bj in b_t]
        trace += ci[i]
        row_start = i * n
        rem = row_start % 7
        first_j = 0 if rem == 0 else (7 - rem)
        for j in range(first_j, n, 7):
            sample += ci[j]

    return trace, sample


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
    n = MAT_N
    inv512 = 1.0 / 512.0
    a = [[(((i * 131 + j * 17) & 1023) - 512.0) * inv512 for j in range(n)] for i in range(n)]
    b_t = [[(((k * 37 + j * 97) & 1023) - 512.0) * inv512 for k in range(n)] for j in range(n)]

    rows_per = n // THREADS
    trace = 0.0
    sample = 0.0

    if hasattr(os, "fork"):
        pipes = []
        for t in range(THREADS):
            r0 = t * rows_per
            r1 = r0 + rows_per
            rfd, wfd = os.pipe()
            pid = os.fork()
            if pid == 0:
                os.close(rfd)
                for pr, _ in pipes:
                    os.close(pr)
                wt, ws = worker_rows(r0, r1, a, b_t)
                os.write(wfd, struct.pack("<2d", wt, ws))
                os.close(wfd)
                os._exit(0)
            os.close(wfd)
            pipes.append((rfd, pid))

        for rfd, pid in pipes:
            raw = _read_exact(rfd, 16)
            os.close(rfd)
            os.waitpid(pid, 0)
            wt, ws = struct.unpack("<2d", raw)
            trace += wt
            sample += ws
    else:
        with ThreadPoolExecutor(max_workers=THREADS) as ex:
            futs = [ex.submit(worker_rows, t * rows_per, (t + 1) * rows_per, a, b_t) for t in range(THREADS)]
            for f in futs:
                wt, ws = f.result()
                trace += wt
                sample += ws

    tr = int(trace * 1_000_000.0 + (-0.5 if trace < 0.0 else 0.5))
    sp = int(sample * 1_000_000.0 + (-0.5 if sample < 0.0 else 0.5))
    print(f"RESULT={tr}:{sp}")


if __name__ == "__main__":
    main()
