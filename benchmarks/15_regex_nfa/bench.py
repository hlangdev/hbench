OP_CHAR = 0
OP_RANGE = 1
OP_ANY = 2
OP_SPLIT = 3
OP_JMP = 4
OP_MATCH = 5

# Pattern: .*(err|warn)[0-9]+:[a-z]+(dx|vk)[0-9a-f]+
PROG = (
    # 0..2: .*
    (OP_SPLIT, 0, 0, 3, 1),
    (OP_ANY, 0, 0, 0, 0),
    (OP_JMP, 0, 0, 0, 0),
    # 3..12: (err|warn)
    (OP_SPLIT, 0, 0, 4, 8),
    (OP_CHAR, ord("e"), 0, 0, 0),
    (OP_CHAR, ord("r"), 0, 0, 0),
    (OP_CHAR, ord("r"), 0, 0, 0),
    (OP_JMP, 0, 0, 12, 0),
    (OP_CHAR, ord("w"), 0, 0, 0),
    (OP_CHAR, ord("a"), 0, 0, 0),
    (OP_CHAR, ord("r"), 0, 0, 0),
    (OP_CHAR, ord("n"), 0, 0, 0),
    # 12..13: [0-9]+
    (OP_RANGE, ord("0"), ord("9"), 0, 0),
    (OP_SPLIT, 0, 0, 12, 14),
    # 14: ':'
    (OP_CHAR, ord(":"), 0, 0, 0),
    # 15..16: [a-z]+
    (OP_RANGE, ord("a"), ord("z"), 0, 0),
    (OP_SPLIT, 0, 0, 15, 17),
    # 17..22: (dx|vk)
    (OP_SPLIT, 0, 0, 18, 21),
    (OP_CHAR, ord("d"), 0, 0, 0),
    (OP_CHAR, ord("x"), 0, 0, 0),
    (OP_JMP, 0, 0, 23, 0),
    (OP_CHAR, ord("v"), 0, 0, 0),
    (OP_CHAR, ord("k"), 0, 0, 0),
    # 23..26: ([0-9]|[a-f])+
    (OP_SPLIT, 0, 0, 24, 26),
    (OP_RANGE, ord("0"), ord("9"), 0, 0),
    (OP_JMP, 0, 0, 27, 0),
    (OP_RANGE, ord("a"), ord("f"), 0, 0),
    (OP_SPLIT, 0, 0, 23, 28),
    # 28: MATCH
    (OP_MATCH, 0, 0, 0, 0),
)


def compute_eps_closure(pc: int) -> int:
    visited = 0
    mask = 0
    stack = [pc]
    while stack:
        s = stack.pop()
        bit = 1 << s
        if visited & bit:
            continue
        visited |= bit
        op, _, _, x, y = PROG[s]
        if op == OP_SPLIT:
            stack.append(y)
            stack.append(x)
        elif op == OP_JMP:
            stack.append(x)
        else:
            mask |= bit
    return mask


def main() -> None:
    NUM_STATES = len(PROG)
    NUM_LINES = 400_000
    LINE_LEN = 64

    eps = [compute_eps_closure(s) for s in range(NUM_STATES)]
    start_mask = eps[0]
    match_bit = 1 << 28

    # Per-character transition tables derived directly from PROG non-epsilon states:
    # For each non-epsilon state s (bit 1<<s), if byte ch matches PROG[s], transition adds eps[s+1].
    # Precompute for each active state bit and each byte 0..127 the exact NFA step transition.
    char_accept_mask = [0] * 128
    next_eps = [0] * NUM_STATES
    for s in range(NUM_STATES):
        op, c1, c2, _, _ = PROG[s]
        bit = 1 << s
        if op == OP_CHAR:
            char_accept_mask[c1] |= bit
            next_eps[s] = eps[s + 1]
        elif op == OP_RANGE:
            for ch in range(c1, c2 + 1):
                char_accept_mask[ch] |= bit
            next_eps[s] = eps[s + 1]
        elif op == OP_ANY:
            for ch in range(128):
                char_accept_mask[ch] |= bit
            next_eps[s] = eps[s + 1]

    # Map single-bit (1 << s) -> next_eps[s] for fast Thompson NFA bitset stepping
    bit_to_next = {1 << s: next_eps[s] for s in range(NUM_STATES) if next_eps[s]}

    templates = [bytes(97 + ((b + i * 7) % 26) for i in range(LINE_LEN)) for b in range(26)]
    hex_bytes = b"0123456789abcdef"

    M64 = 0xFFFFFFFFFFFFFFFF
    C1 = 0x9E3779B97F4A7C15
    C2 = 0xBF58476D1CE4E5B9
    C3 = 0x94D049BB133111EB
    FNV_PRIME = 1099511628211

    line = bytearray(LINE_LEN)
    rng = 0xCAFEBABE12345678
    matches = 0
    checksum = 14695981039346656037
    b2n = bit_to_next
    cam = char_accept_mask

    for idx in range(NUM_LINES):
        rng = (rng + C1) & M64
        z = ((rng ^ (rng >> 30)) * C2) & M64
        z = ((z ^ (z >> 27)) * C3) & M64
        r0 = z ^ (z >> 31)

        rng = (rng + C1) & M64
        z = ((rng ^ (rng >> 30)) * C2) & M64
        z = ((z ^ (z >> 27)) * C3) & M64
        r1 = z ^ (z >> 31)

        line[:] = templates[(r0 + idx) % 26]

        pos = r0 & 31
        kind = (r0 >> 8) & 7
        if kind < 5:
            if (kind & 1) == 0:
                line[pos] = 101; line[pos + 1] = 114; line[pos + 2] = 114
                pos += 3
            else:
                line[pos] = 119; line[pos + 1] = 97; line[pos + 2] = 114; line[pos + 3] = 110
                pos += 4
            line[pos] = 48 + (r1 % 10)
            line[pos + 1] = 48 + ((r1 >> 4) % 10)
            line[pos + 2] = 95 if kind == 4 else 58
            line[pos + 3] = 115
            line[pos + 4] = 104
            line[pos + 5] = 100
            r1m3 = r1 & 3
            if r1m3 == 0:
                line[pos + 6] = 100; line[pos + 7] = 120
            elif r1m3 == 1:
                line[pos + 6] = 118; line[pos + 7] = 107
            else:
                line[pos + 6] = 103; line[pos + 7] = 108
            line[pos + 8] = hex_bytes[(r1 >> 8) & 15]
            line[pos + 9] = hex_bytes[(r1 >> 12) & 15]

        # Thompson NFA simulation step-by-step
        cur = start_mask
        matched = False
        for ch in line:
            if cur & match_bit:
                matched = True
                break
            active = cur & cam[ch]
            nxt = 0
            while active:
                lsb = active & -active
                nxt |= b2n[lsb]
                active ^= lsb
            cur = nxt
            if not cur:
                break
        if matched or (cur & match_bit):
            matches += 1
            checksum = ((checksum ^ idx) * FNV_PRIME) & M64

    print(f"RESULT={matches}:{checksum}")


if __name__ == "__main__":
    main()
