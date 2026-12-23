#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string_view>
#include <vector>

namespace {

constexpr std::size_t kCorpusLen = 16u * 1024u * 1024u;
constexpr std::size_t kHashSize = 65536u;
constexpr std::size_t kMaxDist = 32767u;
constexpr std::size_t kMaxMatch = 131u;

inline std::uint32_t load_u32_le(const std::uint8_t* p) noexcept {
    return static_cast<std::uint32_t>(p[0]) |
           (static_cast<std::uint32_t>(p[1]) << 8) |
           (static_cast<std::uint32_t>(p[2]) << 16) |
           (static_cast<std::uint32_t>(p[3]) << 24);
}

constexpr std::uint32_t hash4(std::uint32_t v) noexcept {
    return (v * 2654435761u) >> 16;
}

std::size_t lz77_compress(const std::vector<std::uint8_t>& src, std::vector<std::uint8_t>& dst) {
    const std::size_t n = src.size();
    std::vector<std::uint32_t> ht(kHashSize, 0xFFFFFFFFu);

    std::size_t ip = 0;
    std::size_t op = 0;
    std::size_t lit_start = 0;

    while (ip + 4 <= n) {
        const std::uint32_t h = hash4(load_u32_le(src.data() + ip));
        const std::uint32_t cand = ht[h];
        ht[h] = static_cast<std::uint32_t>(ip);

        std::size_t best_len = 0;
        std::size_t best_dist = 0;
        if (cand != 0xFFFFFFFFu && ip > static_cast<std::size_t>(cand) &&
            (ip - static_cast<std::size_t>(cand)) <= kMaxDist) {
            const std::size_t dist = ip - static_cast<std::size_t>(cand);
            const std::size_t max_l = std::min(n - ip, kMaxMatch);
            std::size_t mlen = 0;
            while (mlen < max_l && src[cand + mlen] == src[ip + mlen]) {
                ++mlen;
            }
            if (mlen >= 4) {
                best_len = mlen;
                best_dist = dist;
            }
        }

        if (best_len >= 4) {
            while (lit_start < ip) {
                const std::size_t chunk = std::min<std::size_t>(ip - lit_start, 128);
                dst[op++] = static_cast<std::uint8_t>(chunk - 1);
                std::memcpy(dst.data() + op, src.data() + lit_start, chunk);
                op += chunk;
                lit_start += chunk;
            }
            dst[op++] = static_cast<std::uint8_t>(128u + (best_len - 4u));
            dst[op++] = static_cast<std::uint8_t>(best_dist & 0xFFu);
            dst[op++] = static_cast<std::uint8_t>((best_dist >> 8) & 0xFFu);

            const std::size_t next_ip = ip + best_len;
            for (std::size_t cur = ip + 1; cur < next_ip && cur + 4 <= n; ++cur) {
                ht[hash4(load_u32_le(src.data() + cur))] = static_cast<std::uint32_t>(cur);
            }
            ip = next_ip;
            lit_start = ip;
        } else {
            ++ip;
        }
    }

    while (lit_start < n) {
        const std::size_t chunk = std::min<std::size_t>(n - lit_start, 128);
        dst[op++] = static_cast<std::uint8_t>(chunk - 1);
        std::memcpy(dst.data() + op, src.data() + lit_start, chunk);
        op += chunk;
        lit_start += chunk;
    }

    return op;
}

std::size_t lz77_decompress(const std::vector<std::uint8_t>& src,
                            std::size_t comp_len,
                            std::vector<std::uint8_t>& dst) {
    std::size_t ip = 0;
    std::size_t op = 0;
    while (ip < comp_len) {
        const std::uint8_t tag = src[ip++];
        if (tag < 128u) {
            const std::size_t len = static_cast<std::size_t>(tag) + 1u;
            std::memcpy(dst.data() + op, src.data() + ip, len);
            ip += len;
            op += len;
        } else {
            const std::size_t len = static_cast<std::size_t>(tag - 128u) + 4u;
            const std::size_t dist = static_cast<std::size_t>(src[ip]) |
                                     (static_cast<std::size_t>(src[ip + 1]) << 8);
            ip += 2;
            const std::size_t match_pos = op - dist;
            for (std::size_t k = 0; k < len; ++k) {
                dst[op + k] = dst[match_pos + k];
            }
            op += len;
        }
    }
    return op;
}

}  // namespace

int main() {
    std::vector<std::uint8_t> src(kCorpusLen);
    std::vector<std::uint8_t> comp(kCorpusLen + kCorpusLen / 32u + 64u);
    std::vector<std::uint8_t> dec(kCorpusLen);

    constexpr std::string_view kPhrase =
        "GET /api/v2/telemetry/frame?engine=bitters&shader=spirv16&pass=deferred HTTP/1.1\n";
    std::uint64_t rng = 0x123456789ABCDEF0ULL;
    std::size_t pos = 0;
    while (pos < kCorpusLen) {
        rng += 0x9E3779B97F4A7C15ULL;
        std::uint64_t z = rng;
        z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL;
        z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
        z = z ^ (z >> 31);
        if ((z & 3u) != 0) {
            const std::size_t take = std::min(kCorpusLen - pos, kPhrase.size());
            std::memcpy(src.data() + pos, kPhrase.data(), take);
            if (take > 12) src[pos + 11] = static_cast<std::uint8_t>('0' + ((z >> 4) & 7u));
            pos += take;
        } else {
            const std::size_t run = std::min(8u + static_cast<std::size_t>((z >> 8) & 15u), kCorpusLen - pos);
            for (std::size_t k = 0; k < run; ++k) {
                src[pos + k] = static_cast<std::uint8_t>(((z >> ((k & 7u) * 8u)) ^ (pos + k)) & 0xFFu);
            }
            pos += run;
        }
    }

    const std::size_t comp_len = lz77_compress(src, comp);
    const std::size_t dec_len = lz77_decompress(comp, comp_len, dec);
    if (dec_len != kCorpusLen || std::memcmp(src.data(), dec.data(), kCorpusLen) != 0) {
        std::abort();
    }

    std::uint64_t h = 14695981039346656037ULL;
    for (const std::uint8_t b : dec) {
        h = (h ^ static_cast<std::uint64_t>(b)) * 1099511628211ULL;
    }

    std::printf("RESULT=%zu:%llu\n", comp_len, static_cast<unsigned long long>(h));
    return 0;
}
