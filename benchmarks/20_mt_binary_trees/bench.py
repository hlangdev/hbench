import os
import struct
from concurrent.futures import ThreadPoolExecutor

MIN_DEPTH = 4
MAX_DEPTH = 16
ROUNDS = 2
THREADS = 16


class Node:
    __slots__ = ("left", "right")

    def __init__(self, left, right):
        self.left = left
        self.right = right


def make_tree(depth: int):
    if depth > 0:
        d = depth - 1
        return Node(make_tree(d), make_tree(d))
    return Node(None, None)


def check_tree(node) -> int:
    left, right = node.left, node.right
    if left is None:
        return 1
    return 1 + check_tree(left) + check_tree(right)


def worker(_tid: int) -> int:
    mt = make_tree
    ct = check_tree
    total = 0
    for _ in range(ROUNDS):
        for depth in range(MIN_DEPTH, MAX_DEPTH + 1, 2):
            iters = (1 << (MAX_DEPTH - depth + MIN_DEPTH)) // THREADS
            for _ in range(iters):
                total += ct(mt(depth))
    return total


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
    stretch_depth = MAX_DEPTH + 1
    stretch = make_tree(stretch_depth)
    stretch_check = check_tree(stretch)
    del stretch

    long_lived = make_tree(MAX_DEPTH)
    total_check = 0

    if hasattr(os, "fork"):
        pipes = []
        for t in range(THREADS):
            rfd, wfd = os.pipe()
            pid = os.fork()
            if pid == 0:
                os.close(rfd)
                for pr, _ in pipes:
                    os.close(pr)
                s = worker(t)
                os.write(wfd, struct.pack("<q", s))
                os.close(wfd)
                os._exit(0)
            os.close(wfd)
            pipes.append((rfd, pid))

        for rfd, pid in pipes:
            raw = _read_exact(rfd, 8)
            os.close(rfd)
            os.waitpid(pid, 0)
            total_check += struct.unpack("<q", raw)[0]
    else:
        with ThreadPoolExecutor(max_workers=THREADS) as ex:
            for s in ex.map(worker, range(THREADS)):
                total_check += s

    long_check = check_tree(long_lived)
    del long_lived

    print(f"RESULT={stretch_check}:{total_check}:{long_check}")


if __name__ == "__main__":
    main()
