#include <array>
#include <bit>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <functional>
#include <thread>
#include <vector>

namespace {

constexpr std::array<std::uint32_t, 8> kIv = {
    0x6A09E667u, 0xBB67AE85u, 0x3C6EF372u, 0xA54FF53Au,
    0x510E527Fu, 0x9B05688Cu, 0x1F83D9ABu, 0x5BE0CD19u,
};

constexpr std::array<std::uint8_t, 16> kMsgPerm = {
    2, 6, 3, 10, 7, 0, 4, 13, 1, 11, 12, 5, 9, 14, 15, 8,
};

constexpr std::uint32_t kFlagChunkStart = 1u;
constexpr std::uint32_t kFlagChunkEnd = 2u;
constexpr std::uint32_t kFlagParent = 4u;
constexpr std::uint32_t kFlagRoot = 8u;

constexpr int kThreads = 16;
constexpr std::size_t kChunkBytes = 4u * 1024u * 1024u;
constexpr int kNumTasks = 64;

inline std::uint32_t load_u32_le(const std::uint8_t* p) noexcept {
    return static_cast<std::uint32_t>(p[0]) |
           (static_cast<std::uint32_t>(p[1]) << 8) |
           (static_cast<std::uint32_t>(p[2]) << 16) |
           (static_cast<std::uint32_t>(p[3]) << 24);
}

inline void g_fn(std::array<std::uint32_t, 16>& st,
                 int a, int b, int c, int d,
                 std::uint32_t mx, std::uint32_t my) noexcept {
    st[a] = st[a] + st[b] + mx;
    st[d] = std::rotr(st[d] ^ st[a], 16);
    st[c] = st[c] + st[d];
    st[b] = std::rotr(st[b] ^ st[c], 12);
    st[a] = st[a] + st[b] + my;
    st[d] = std::rotr(st[d] ^ st[a], 8);
    st[c] = st[c] + st[d];
    st[b] = std::rotr(st[b] ^ st[c], 7);
}

std::array<std::uint32_t, 16> blake3_compress(const std::array<std::uint32_t, 8>& cv,
                                              const std::array<std::uint32_t, 16>& block_words,
                                              std::uint64_t counter,
                                              std::uint32_t block_len,
                                              std::uint32_t flags) noexcept {
    std::array<std::uint32_t, 16> st{};
    for (int i = 0; i < 8; ++i) st[i] = cv[i];
    st[8] = kIv[0];
    st[9] = kIv[1];
    st[10] = kIv[2];
    st[11] = kIv[3];
    st[12] = static_cast<std::uint32_t>(counter);
    st[13] = static_cast<std::uint32_t>(counter >> 32);
    st[14] = block_len;
    st[15] = flags;

    std::array<std::uint32_t, 16> m = block_words;

    for (int r = 0; r < 7; ++r) {
        g_fn(st, 0, 4, 8, 12, m[0], m[1]);
        g_fn(st, 1, 5, 9, 13, m[2], m[3]);
        g_fn(st, 2, 6, 10, 14, m[4], m[5]);
        g_fn(st, 3, 7, 11, 15, m[6], m[7]);
        g_fn(st, 0, 5, 10, 15, m[8], m[9]);
        g_fn(st, 1, 6, 11, 12, m[10], m[11]);
        g_fn(st, 2, 7, 8, 13, m[12], m[13]);
        g_fn(st, 3, 4, 9, 14, m[14], m[15]);
        if (r < 6) {
            std::array<std::uint32_t, 16> tmp{};
            for (int i = 0; i < 16; ++i) tmp[i] = m[kMsgPerm[i]];
            m = tmp;
        }
    }

    std::array<std::uint32_t, 16> out{};
    for (int i = 0; i < 8; ++i) {
        out[i] = st[i] ^ st[i + 8];
        out[i + 8] = st[i + 8] ^ cv[i];
    }
    return out;
}

std::array<std::uint32_t, 8> hash_chunk_1024(const std::uint8_t* chunk,
                                             std::uint64_t chunk_counter) noexcept {
    std::array<std::uint32_t, 8> cv = kIv;
    std::array<std::uint32_t, 16> words{};
    for (int b = 0; b < 16; ++b) {
        const std::uint8_t* bp = chunk + static_cast<std::size_t>(b) * 64u;
        for (int i = 0; i < 16; ++i) {
            words[i] = load_u32_le(bp + static_cast<std::size_t>(i) * 4u);
        }
        std::uint32_t fl = 0;
        if (b == 0) fl |= kFlagChunkStart;
        if (b == 15) fl |= kFlagChunkEnd;
        const auto out = blake3_compress(cv, words, chunk_counter, 64u, fl);
        for (int i = 0; i < 8; ++i) cv[i] = out[i];
    }
    return cv;
}

void worker(int tid,
            const std::uint8_t* buf,
            std::array<std::array<std::uint8_t, 32>, kNumTasks>& digests) {
    for (int task_id = tid; task_id < kNumTasks; task_id += kThreads) {
        std::array<std::array<std::uint32_t, 8>, 32> cv_stack{};
        int stack_len = 0;
        std::uint64_t local_chunks = 0;
        const std::uint64_t base_counter = static_cast<std::uint64_t>(task_id) * 4096ULL;

        for (std::size_t off = 0; off < kChunkBytes; off += 1024u) {
            auto new_cv = hash_chunk_1024(buf + off, base_counter + local_chunks);
            ++local_chunks;
            std::uint64_t total_chunks = local_chunks;
            while ((total_chunks & 1ULL) == 0) {
                std::array<std::uint32_t, 16> words{};
                --stack_len;
                for (int i = 0; i < 8; ++i) words[i] = cv_stack[stack_len][i];
                for (int i = 0; i < 8; ++i) words[8 + i] = new_cv[i];
                std::uint32_t fl = kFlagParent;
                if (total_chunks == 4096ULL && stack_len == 0) fl |= kFlagRoot;
                const auto out = blake3_compress(kIv, words, 0, 64u, fl);
                for (int i = 0; i < 8; ++i) new_cv[i] = out[i];
                total_chunks >>= 1;
            }
            cv_stack[stack_len++] = new_cv;
        }

        auto& dst = digests[task_id];
        for (int i = 0; i < 8; ++i) {
            const std::uint32_t word = cv_stack[0][i];
            dst[i * 4 + 0] = static_cast<std::uint8_t>(word & 0xFFu);
            dst[i * 4 + 1] = static_cast<std::uint8_t>((word >> 8) & 0xFFu);
            dst[i * 4 + 2] = static_cast<std::uint8_t>((word >> 16) & 0xFFu);
            dst[i * 4 + 3] = static_cast<std::uint8_t>((word >> 24) & 0xFFu);
        }
    }
}

}  // namespace

int main() {
    std::vector<std::uint8_t> buf(kChunkBytes);
    for (std::size_t i = 0; i < kChunkBytes; ++i) {
        buf[i] = static_cast<std::uint8_t>(((i * 31u + 17u) ^ (i >> 7)) & 0xFFu);
    }

    std::array<std::array<std::uint8_t, 32>, kNumTasks> digests{};
    std::vector<std::thread> threads;
    threads.reserve(kThreads);
    for (int t = 0; t < kThreads; ++t) {
        threads.emplace_back(worker, t, buf.data(), std::ref(digests));
    }
    for (auto& th : threads) {
        th.join();
    }

    std::array<std::uint8_t, 32> xor_d{};
    std::uint64_t fnv = 14695981039346656037ULL;
    for (const auto& d : digests) {
        for (int k = 0; k < 32; ++k) {
            xor_d[k] ^= d[k];
            fnv = (fnv ^ static_cast<std::uint64_t>(d[k])) * 1099511628211ULL;
        }
    }

    std::printf("RESULT=");
    for (const std::uint8_t b : xor_d) {
        std::printf("%02x", b);
    }
    std::printf(":%llu\n", static_cast<unsigned long long>(fnv));
    return 0;
}
