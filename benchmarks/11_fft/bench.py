import math


def fft_inplace(re: list[float], im: list[float], n: int) -> None:
    j = 0
    half_n = n >> 1
    for i in range(1, n):
        bit = half_n
        while j & bit:
            j ^= bit
            bit >>= 1
        j ^= bit
        if i < j:
            re[i], re[j] = re[j], re[i]
            im[i], im[j] = im[j], im[i]

    pi = 3.14159265358979323846
    cos = math.cos
    sin = math.sin
    length = 2
    while length <= n:
        half = length >> 1
        ang = -2.0 * pi / length
        wlen_r = cos(ang)
        wlen_i = sin(ang)
        for i in range(0, n, length):
            wr = 1.0
            wi = 0.0
            for u in range(i, i + half):
                v = u + half
                rv = re[v]
                iv = im[v]
                vr = rv * wr - iv * wi
                vi = rv * wi + iv * wr
                ur = re[u]
                ui = im[u]
                re[u] = ur + vr
                im[u] = ui + vi
                re[v] = ur - vr
                im[v] = ui - vi
                wr, wi = wr * wlen_r - wi * wlen_i, wr * wlen_i + wi * wlen_r
        length <<= 1


def main() -> None:
    FFT_N = 262_144
    FFT_PASSES = 12
    re = [0.0] * FFT_N
    im = [0.0] * FFT_N
    inv512 = 1.0 / 512.0
    inv1024 = 1.0 / 1024.0

    sum_r = 0.0
    sum_i = 0.0
    for p in range(FFT_PASSES):
        p31 = p * 31 + 19
        p97 = p * 97 + 7
        for i in range(FFT_N):
            re[i] = (((i * 73 + p31) & 1023) - 512.0) * inv512
            im[i] = (((i * 19 + p97) & 1023) - 512.0) * inv1024
        fft_inplace(re, im, FFT_N)
        for i in range(0, FFT_N, 17):
            sum_r += re[i]
            sum_i += im[i]

    qr = int(sum_r * 100.0 + (-0.5 if sum_r < 0.0 else 0.5))
    qi = int(sum_i * 100.0 + (-0.5 if sum_i < 0.0 else 0.5))
    print(f"RESULT={qr}:{qi}")


if __name__ == "__main__":
    main()
