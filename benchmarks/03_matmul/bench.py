from operator import mul


def run_matmul(n: int) -> tuple[int, int]:
    inv512 = 1.0 / 512.0
    a = [[(((i * 131 + j * 17) & 1023) - 512.0) * inv512 for j in range(n)] for i in range(n)]
    b_t = [[(((k * 37 + j * 97) & 1023) - 512.0) * inv512 for k in range(n)] for j in range(n)]

    c = [None] * n
    fsum = sum
    fmap = map
    fmul = mul
    for i in range(n):
        ai = a[i]
        c[i] = [fsum(fmap(fmul, ai, bj)) for bj in b_t]

    trace = 0.0
    for i in range(n):
        trace += c[i][i]

    sample = 0.0
    nn = n * n
    for idx in range(0, nn, 7):
        sample += c[idx // n][idx % n]

    tr = int(trace * 1_000_000.0 + (-0.5 if trace < 0.0 else 0.5))
    sp = int(sample * 1_000_000.0 + (-0.5 if sample < 0.0 else 0.5))
    return tr, sp


def main() -> None:
    tr, sp = run_matmul(512)
    print(f"RESULT={tr}:{sp}")


if __name__ == "__main__":
    main()
