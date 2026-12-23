def run_mandelbrot(w: int, h: int, max_iter: int) -> tuple[int, int]:
    row_bytes = w >> 3
    img = bytearray(row_bytes * h)

    inside = 0
    inv_w = 2.0 / w
    inv_h = 2.0 / h
    crs = [x * inv_w - 1.5 for x in range(w)]
    iter_range = range(max_iter)

    for y in range(h):
        ci = y * inv_h - 1.0
        row_off = y * row_bytes
        byte_acc = 0
        bit_cnt = 0
        for cr in crs:
            zr = 0.0
            zi = 0.0
            for _ in iter_range:
                zr2 = zr * zr
                zi2 = zi * zi
                if zr2 + zi2 > 4.0:
                    byte_acc <<= 1
                    break
                zi = 2.0 * zr * zi + ci
                zr = zr2 - zi2 + cr
            else:
                byte_acc = (byte_acc << 1) | 1
                inside += 1
            bit_cnt += 1
            if bit_cnt == 8:
                img[row_off] = byte_acc
                row_off += 1
                byte_acc = 0
                bit_cnt = 0

    hval = 14695981039346656037
    prime = 1099511628211
    mask64 = 0xFFFFFFFFFFFFFFFF
    for b in img:
        hval = ((hval ^ b) * prime) & mask64

    return inside, hval


def main() -> None:
    inside, hval = run_mandelbrot(2048, 2048, 256)
    print(f"RESULT={inside}:{hval}")


if __name__ == "__main__":
    main()
