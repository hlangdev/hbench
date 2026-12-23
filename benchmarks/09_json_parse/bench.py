def build_json(count: int) -> bytes:
    parts = ["["]
    append = parts.append
    for i in range(count):
        if i > 0:
            append(",")
        active = "true" if (i % 3 != 0) else "false"
        score_i = (i * 17) % 1000
        frac = (i * 31) % 100
        t1 = "alpha" if (i & 1) == 0 else "gamma"
        t2 = "beta" if (i & 2) == 0 else "delta"
        x = (i * 13) % 500
        y = -((i * 7) % 500)
        append(
            f'{{"id":{i},"active":{active},"score":{score_i}.{frac:02d},'
            f'"tags":["{t1}","{t2}"],"meta":{{"x":{x},"y":{y}}}}}'
        )
    append("]")
    return "".join(parts).encode("ascii")


def parse_json(buf: bytes) -> tuple[int, int, int, int, int]:
    n = len(buf)
    pos = 0
    obj_count = 0
    str_bytes = 0
    int_sum = 0
    dec_sum = 0
    true_count = 0

    find = buf.find
    # Container stack: 0 = object (expecting value after key), 1 = array
    # Modes:
    #   0: expect value
    #   1: after object value (expect ',' + key + ':' or '}')
    #   2: after array value (expect ',' or ']')
    stack: list[int] = []
    push = stack.append
    pop = stack.pop

    def skip_ws(p: int) -> int:
        while p < n:
            c = buf[p]
            if c == 32 or c == 10 or c == 13 or c == 9:
                p += 1
            else:
                break
        return p

    def parse_string(p: int) -> int:
        nonlocal str_bytes
        p += 1  # opening '"'
        q = find(34, p)
        if q == -1:
            q = n
        bs = find(92, p, q)
        if bs == -1:
            str_bytes += q - p
            return q + 1 if q < n else n
        while p < n:
            c = buf[p]
            p += 1
            if c == 34:
                return p
            if c == 92 and p < n:
                p += 1
            str_bytes += 1
        return p

    while True:
        # Expect a value
        while pos < n:
            c = buf[pos]
            if c == 32 or c == 10 or c == 13 or c == 9:
                pos += 1
            else:
                break
        if pos >= n:
            break

        c = buf[pos]
        if c == 123:  # '{'
            obj_count += 1
            pos += 1
            if pos < n and buf[pos] <= 32:
                pos = skip_ws(pos)
            if pos < n and buf[pos] == 125:  # '}'
                pos += 1
            else:
                # Parse first key
                if pos < n and buf[pos] <= 32:
                    pos = skip_ws(pos)
                pos = parse_string(pos)
                if pos < n and buf[pos] <= 32:
                    pos = skip_ws(pos)
                if pos < n and buf[pos] == 58:  # ':'
                    pos += 1
                push(1)
                continue
        elif c == 91:  # '['
            pos += 1
            if pos < n and buf[pos] <= 32:
                pos = skip_ws(pos)
            if pos < n and buf[pos] == 93:  # ']'
                pos += 1
            else:
                push(2)
                continue
        elif c == 34:  # '"'
            pos = parse_string(pos)
        elif c == 116:  # 't'
            true_count += 1
            pos += 4
        elif c == 102:  # 'f'
            pos += 5
        elif c == 110:  # 'n'
            pos += 4
        else:
            # Number
            sign = 1
            if c == 45:  # '-'
                sign = -1
                pos += 1
            iv = 0
            while pos < n:
                d = buf[pos]
                if 48 <= d <= 57:
                    iv = iv * 10 + (d - 48)
                    pos += 1
                else:
                    break
            if pos < n and buf[pos] == 46:  # '.'
                pos += 1
                frac = 0
                digits = 0
                while pos < n:
                    d = buf[pos]
                    if 48 <= d <= 57:
                        if digits < 2:
                            frac = frac * 10 + (d - 48)
                            digits += 1
                        pos += 1
                    else:
                        break
                while digits < 2:
                    frac *= 10
                    digits += 1
                dec_sum += sign * (iv * 100 + frac)
            else:
                int_sum += sign * iv

        # Advance enclosing containers
        while stack:
            if pos < n and buf[pos] <= 32:
                pos = skip_ws(pos)
            mode = stack[-1]
            if mode == 1:  # inside object
                if pos < n and buf[pos] == 44:  # ','
                    pos += 1
                    if pos < n and buf[pos] <= 32:
                        pos = skip_ws(pos)
                    pos = parse_string(pos)
                    if pos < n and buf[pos] <= 32:
                        pos = skip_ws(pos)
                    if pos < n and buf[pos] == 58:  # ':'
                        pos += 1
                    break
                elif pos < n and buf[pos] == 125:  # '}'
                    pos += 1
                    pop()
                else:
                    pop()
            else:  # inside array
                if pos < n and buf[pos] == 44:  # ','
                    pos += 1
                    break
                elif pos < n and buf[pos] == 93:  # ']'
                    pos += 1
                    pop()
                else:
                    pop()
        else:
            break

    return obj_count, str_bytes, int_sum, dec_sum, true_count


def main() -> None:
    buf = build_json(100_000)
    obj_count, str_bytes, int_sum, dec_sum, true_count = parse_json(buf)
    print(f"RESULT={obj_count}:{str_bytes}:{int_sum}:{dec_sum}:{true_count}")


if __name__ == "__main__":
    main()
