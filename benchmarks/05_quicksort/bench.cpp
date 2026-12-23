#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <utility>
#include <vector>

namespace {

void insertion_sort(std::vector<std::uint64_t>& a, std::size_t lo, std::size_t hi) {
    for (std::size_t i = lo + 1; i <= hi; ++i) {
        const std::uint64_t key = a[i];
        std::size_t j = i;
        while (j > lo && a[j - 1] > key) {
            a[j] = a[j - 1];
            --j;
        }
        a[j] = key;
    }
}

void quicksort(std::vector<std::uint64_t>& a) {
    if (a.size() <= 1) return;

    std::array<std::size_t, 128> stack_lo{};
    std::array<std::size_t, 128> stack_hi{};
    std::size_t sp = 0;
    stack_lo[sp] = 0;
    stack_hi[sp] = a.size() - 1;
    ++sp;

    while (sp > 0) {
        --sp;
        std::size_t lo = stack_lo[sp];
        std::size_t hi = stack_hi[sp];

        while (hi > lo) {
            if (hi - lo <= 16) {
                insertion_sort(a, lo, hi);
                break;
            }
            const std::size_t mid = lo + ((hi - lo) >> 1);
            if (a[mid] < a[lo]) std::swap(a[lo], a[mid]);
            if (a[hi] < a[lo]) std::swap(a[lo], a[hi]);
            if (a[hi] < a[mid]) std::swap(a[mid], a[hi]);
            const std::uint64_t pivot = a[mid];

            std::size_t i = lo;
            std::size_t j = hi;
            for (;;) {
                while (a[i] < pivot) ++i;
                while (a[j] > pivot) --j;
                if (i >= j) break;
                std::swap(a[i], a[j]);
                ++i;
                --j;
            }

            if (j - lo < hi - (j + 1)) {
                if (j + 1 < hi) {
                    stack_lo[sp] = j + 1;
                    stack_hi[sp] = hi;
                    ++sp;
                }
                hi = j;
            } else {
                if (lo < j) {
                    stack_lo[sp] = lo;
                    stack_hi[sp] = j;
                    ++sp;
                }
                lo = j + 1;
            }
        }
    }
}

}  // namespace

int main() {
    constexpr std::size_t kCount = 2'000'000;
    std::vector<std::uint64_t> a(kCount);

    std::uint64_t s = 0x123456789ABCDEF0ULL;
    for (auto& v : a) {
        s += 0x9E3779B97F4A7C15ULL;
        std::uint64_t z = s;
        z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL;
        z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
        v = z ^ (z >> 31);
    }

    quicksort(a);

    const int ok = std::is_sorted(a.begin(), a.end()) ? 1 : 0;
    std::printf("RESULT=%d:%llu:%llu:%llu\n",
                ok,
                static_cast<unsigned long long>(a.front()),
                static_cast<unsigned long long>(a[kCount >> 1]),
                static_cast<unsigned long long>(a.back()));
    return 0;
}
