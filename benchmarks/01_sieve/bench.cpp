#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <utility>
#include <vector>

namespace {

std::pair<std::uint64_t, std::uint64_t> run_sieve(std::size_t limit) {
    const std::size_t max_k = (limit - 1) >> 1;
    const std::size_t nbytes = (max_k >> 3) + 1;
    std::vector<std::uint8_t> bits(nbytes, 0);

    for (std::size_t k = 1;; ++k) {
        const std::size_t p = (k << 1) + 1;
        if (p * p > limit) break;
        if (((bits[k >> 3] >> (k & 7)) & 1u) == 0u) {
            for (std::size_t j = (p * p - 1) >> 1; j <= max_k; j += p) {
                bits[j >> 3] |= static_cast<std::uint8_t>(1u << (j & 7));
            }
        }
    }

    std::uint64_t count = 1;
    std::uint64_t xsum = 2;
    for (std::size_t k = 1; k <= max_k; ++k) {
        if (((bits[k >> 3] >> (k & 7)) & 1u) == 0u) {
            ++count;
            xsum ^= static_cast<std::uint64_t>((k << 1) + 1);
        }
    }

    return {count, xsum};
}

}  // namespace

int main() {
    const auto [count, xsum] = run_sieve(100'000'000);
    std::printf("RESULT=%llu:%llu\n",
                static_cast<unsigned long long>(count),
                static_cast<unsigned long long>(xsum));
    return 0;
}
