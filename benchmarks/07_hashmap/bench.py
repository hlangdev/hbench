def main() -> None:
    M64 = 0xFFFFFFFFFFFFFFFF
    C1 = 0x9E3779B97F4A7C15
    C2 = 0xBF58476D1CE4E5B9
    C3 = 0x94D049BB133111EB

    cap = 16
    mask = cap - 1
    keys = [0] * cap
    vals = [0] * cap
    states = [0] * cap
    count = 0
    used = 0

    def rehash(new_cap: int) -> None:
        nonlocal cap, mask, keys, vals, states, count, used
        ok = keys
        ov = vals
        os_ = states
        ocap = cap
        cap = new_cap
        mask = new_cap - 1
        keys = [0] * new_cap
        vals = [0] * new_cap
        states = [0] * new_cap
        count = 0
        used = 0
        k_arr = keys
        v_arr = vals
        s_arr = states
        m = mask
        for j in range(ocap):
            if os_[j] == 1:
                key = ok[j]
                val = ov[j]
                x = (key + C1) & M64
                x = ((x ^ (x >> 30)) * C2) & M64
                x = ((x ^ (x >> 27)) * C3) & M64
                idx = (x ^ (x >> 31)) & m
                while s_arr[idx] != 0:
                    idx = (idx + 1) & m
                k_arr[idx] = key
                v_arr[idx] = val
                s_arr[idx] = 1
                count += 1
                used += 1

    # Phase 1: insert 0 .. 1,500,000
    for i in range(1_500_000):
        x = (i + 1 + C1) & M64
        x = ((x ^ (x >> 30)) * C2) & M64
        x = ((x ^ (x >> 27)) * C3) & M64
        key = x ^ (x >> 31)
        val = i * 3 + 7

        if (used + 1) * 10 >= cap * 7:
            rehash(cap if count * 2 < cap else cap * 2)

        x = (key + C1) & M64
        x = ((x ^ (x >> 30)) * C2) & M64
        x = ((x ^ (x >> 27)) * C3) & M64
        idx = (x ^ (x >> 31)) & mask
        first_tomb = -1
        while True:
            st = states[idx]
            if st == 0:
                if first_tomb != -1:
                    target = first_tomb
                else:
                    target = idx
                    used += 1
                keys[target] = key
                vals[target] = val
                states[target] = 1
                count += 1
                break
            if st == 1 and keys[idx] == key:
                vals[idx] = val
                break
            if st == 2 and first_tomb == -1:
                first_tomb = idx
            idx = (idx + 1) & mask

    # Phase 2: delete 0 .. 500,000
    for i in range(500_000):
        x = (i + 1 + C1) & M64
        x = ((x ^ (x >> 30)) * C2) & M64
        x = ((x ^ (x >> 27)) * C3) & M64
        key = x ^ (x >> 31)

        x = (key + C1) & M64
        x = ((x ^ (x >> 30)) * C2) & M64
        x = ((x ^ (x >> 27)) * C3) & M64
        idx = (x ^ (x >> 31)) & mask
        while True:
            st = states[idx]
            if st == 0:
                break
            if st == 1 and keys[idx] == key:
                states[idx] = 2
                count -= 1
                break
            idx = (idx + 1) & mask

    # Phase 3: insert 1,500,000 .. 2,000,000
    for i in range(1_500_000, 2_000_000):
        x = (i + 1 + C1) & M64
        x = ((x ^ (x >> 30)) * C2) & M64
        x = ((x ^ (x >> 27)) * C3) & M64
        key = x ^ (x >> 31)
        val = i * 3 + 7

        if (used + 1) * 10 >= cap * 7:
            rehash(cap if count * 2 < cap else cap * 2)

        x = (key + C1) & M64
        x = ((x ^ (x >> 30)) * C2) & M64
        x = ((x ^ (x >> 27)) * C3) & M64
        idx = (x ^ (x >> 31)) & mask
        first_tomb = -1
        while True:
            st = states[idx]
            if st == 0:
                if first_tomb != -1:
                    target = first_tomb
                else:
                    target = idx
                    used += 1
                keys[target] = key
                vals[target] = val
                states[target] = 1
                count += 1
                break
            if st == 1 and keys[idx] == key:
                vals[idx] = val
                break
            if st == 2 and first_tomb == -1:
                first_tomb = idx
            idx = (idx + 1) & mask

    # Phase 4: lookup 0 .. 2,000,000
    found = 0
    vsum = 0
    for i in range(2_000_000):
        x = (i + 1 + C1) & M64
        x = ((x ^ (x >> 30)) * C2) & M64
        x = ((x ^ (x >> 27)) * C3) & M64
        key = x ^ (x >> 31)

        x = (key + C1) & M64
        x = ((x ^ (x >> 30)) * C2) & M64
        x = ((x ^ (x >> 27)) * C3) & M64
        idx = (x ^ (x >> 31)) & mask
        while True:
            st = states[idx]
            if st == 0:
                break
            if st == 1 and keys[idx] == key:
                found += 1
                vsum += vals[idx]
                break
            idx = (idx + 1) & mask

    print(f"RESULT={count}:{found}:{vsum}")


if __name__ == "__main__":
    main()
