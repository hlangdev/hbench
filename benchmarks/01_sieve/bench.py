def run_sieve(limit: int) -> tuple[int, int]:
    max_k = (limit - 1) >> 1
    bits = bytearray(max_k + 1)
    bits[0] = 1
    ones = b"\x01" * (max_k // 3 + 2)
    ones_mv = memoryview(ones)

    k = 1
    while True:
        p = (k << 1) + 1
        p2 = p * p
        if p2 > limit:
            break
        if bits[k] == 0:
            j = (p2 - 1) >> 1
            cnt = (max_k - j) // p + 1
            bits[j::p] = ones_mv[:cnt]
        k += 1

    count = 1 + bits.count(0)
    xsum = 2
    find = bits.find
    pos = find(0, 1)
    while pos != -1:
        xsum ^= (pos << 1) + 1
        pos = find(0, pos + 1)

    return count, xsum


def main() -> None:
    count, xsum = run_sieve(100_000_000)
    print(f"RESULT={count}:{xsum}")


if __name__ == "__main__":
    main()
