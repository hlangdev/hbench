def lz77_compress(src: bytearray) -> bytearray:
    n = len(src)
    MAX_DIST = 32767
    MAX_MATCH = 131
    M32 = 0xFFFFFFFF
    K = 2654435761

    ht = [-1] * 65536
    dst = bytearray()
    append = dst.append
    extend = dst.extend

    ip = 0
    lit_start = 0
    limit = n - 4

    while ip <= limit:
        v = src[ip] | (src[ip + 1] << 8) | (src[ip + 2] << 16) | (src[ip + 3] << 24)
        h = ((v * K) & M32) >> 16
        cand = ht[h]
        ht[h] = ip

        best_len = 0
        best_dist = 0
        if cand != -1 and ip > cand:
            dist = ip - cand
            if dist <= MAX_DIST and src[cand:cand + 4] == src[ip:ip + 4]:
                max_l = n - ip
                if max_l > MAX_MATCH:
                    max_l = MAX_MATCH
                mlen = 4
                while mlen + 8 <= max_l and src[cand + mlen:cand + mlen + 8] == src[ip + mlen:ip + mlen + 8]:
                    mlen += 8
                while mlen < max_l and src[cand + mlen] == src[ip + mlen]:
                    mlen += 1
                best_len = mlen
                best_dist = dist

        if best_len >= 4:
            while lit_start < ip:
                chunk = ip - lit_start
                if chunk > 128:
                    chunk = 128
                append(chunk - 1)
                extend(src[lit_start:lit_start + chunk])
                lit_start += chunk

            append(128 + (best_len - 4))
            append(best_dist & 0xFF)
            append((best_dist >> 8) & 0xFF)

            next_ip = ip + best_len
            cur_end = next_ip if next_ip <= limit + 1 else limit + 1
            for cur in range(ip + 1, cur_end):
                cv = src[cur] | (src[cur + 1] << 8) | (src[cur + 2] << 16) | (src[cur + 3] << 24)
                ht[((cv * K) & M32) >> 16] = cur
            ip = next_ip
            lit_start = ip
        else:
            ip += 1

    while lit_start < n:
        chunk = n - lit_start
        if chunk > 128:
            chunk = 128
        append(chunk - 1)
        extend(src[lit_start:lit_start + chunk])
        lit_start += chunk

    return dst


def lz77_decompress(src: bytearray) -> bytearray:
    comp_len = len(src)
    dst = bytearray()
    append = dst.append
    extend = dst.extend
    ip = 0
    op = 0

    while ip < comp_len:
        tag = src[ip]
        ip += 1
        if tag < 128:
            length = tag + 1
            extend(src[ip:ip + length])
            ip += length
            op += length
        else:
            length = (tag - 128) + 4
            dist = src[ip] | (src[ip + 1] << 8)
            ip += 2
            match_pos = op - dist
            if dist >= length:
                extend(dst[match_pos:match_pos + length])
            else:
                for k in range(length):
                    append(dst[match_pos + k])
            op += length

    return dst


def main() -> None:
    CORPUS_LEN = 16 * 1024 * 1024
    phrase = b"GET /api/v2/telemetry/frame?engine=bitters&shader=spirv16&pass=deferred HTTP/1.1\n"
    plen = len(phrase)

    src = bytearray(CORPUS_LEN)
    rng = 0x123456789ABCDEF0
    M64 = 0xFFFFFFFFFFFFFFFF
    C1 = 0x9E3779B97F4A7C15
    C2 = 0xBF58476D1CE4E5B9
    C3 = 0x94D049BB133111EB

    pos = 0
    while pos < CORPUS_LEN:
        rng = (rng + C1) & M64
        z = ((rng ^ (rng >> 30)) * C2) & M64
        z = ((z ^ (z >> 27)) * C3) & M64
        z = z ^ (z >> 31)
        if z & 3:
            take = CORPUS_LEN - pos
            if take > plen:
                take = plen
            src[pos:pos + take] = phrase[:take]
            if take > 12:
                src[pos + 11] = 48 + ((z >> 4) & 7)
            pos += take
        else:
            run = 8 + ((z >> 8) & 15)
            rem = CORPUS_LEN - pos
            if run > rem:
                run = rem
            for k in range(run):
                src[pos + k] = ((z >> ((k & 7) * 8)) ^ (pos + k)) & 0xFF
            pos += run

    comp = lz77_compress(src)
    dec = lz77_decompress(comp)
    if len(dec) != CORPUS_LEN or dec != src:
        raise SystemExit(1)

    h = 14695981039346656037
    prime = 1099511628211
    for b in dec:
        h = ((h ^ b) * prime) & M64

    print(f"RESULT={len(comp)}:{h}")


if __name__ == "__main__":
    main()
