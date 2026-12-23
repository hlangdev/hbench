def quicksort(a: list[int], n: int) -> None:
    if n <= 1:
        return
    stack_lo = [0] * 128
    stack_hi = [0] * 128
    stack_lo[0] = 0
    stack_hi[0] = n - 1
    sp = 1

    while sp > 0:
        sp -= 1
        lo = stack_lo[sp]
        hi = stack_hi[sp]

        while hi > lo:
            if hi - lo <= 16:
                for i in range(lo + 1, hi + 1):
                    key = a[i]
                    j = i
                    while j > lo and a[j - 1] > key:
                        a[j] = a[j - 1]
                        j -= 1
                    a[j] = key
                break

            mid = lo + ((hi - lo) >> 1)
            alo = a[lo]
            amid = a[mid]
            ahi = a[hi]
            if amid < alo:
                alo, amid = amid, alo
            if ahi < alo:
                alo, ahi = ahi, alo
            if ahi < amid:
                amid, ahi = ahi, amid
            a[lo] = alo
            a[mid] = amid
            a[hi] = ahi
            pivot = amid

            i = lo
            j = hi
            while True:
                while a[i] < pivot:
                    i += 1
                while a[j] > pivot:
                    j -= 1
                if i >= j:
                    break
                a[i], a[j] = a[j], a[i]
                i += 1
                j -= 1

            if j - lo < hi - (j + 1):
                if j + 1 < hi:
                    stack_lo[sp] = j + 1
                    stack_hi[sp] = hi
                    sp += 1
                hi = j
            else:
                if lo < j:
                    stack_lo[sp] = lo
                    stack_hi[sp] = j
                    sp += 1
                lo = j + 1


def main() -> None:
    n = 2_000_000
    a = [0] * n
    s = 0x123456789ABCDEF0
    m64 = 0xFFFFFFFFFFFFFFFF
    c1 = 0x9E3779B97F4A7C15
    c2 = 0xBF58476D1CE4E5B9
    c3 = 0x94D049BB133111EB

    for i in range(n):
        s = (s + c1) & m64
        z = ((s ^ (s >> 30)) * c2) & m64
        z = ((z ^ (z >> 27)) * c3) & m64
        a[i] = z ^ (z >> 31)

    quicksort(a, n)

    ok = 1
    prev = a[0]
    for v in a:
        if prev > v:
            ok = 0
            break
        prev = v

    print(f"RESULT={ok}:{a[0]}:{a[n >> 1]}:{a[n - 1]}")


if __name__ == "__main__":
    main()
