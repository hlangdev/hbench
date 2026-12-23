#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <vector>

namespace {

constexpr std::uint32_t kNumNodes = 200'000;
constexpr std::size_t kDeg = 6;
constexpr std::size_t kNumEdges = static_cast<std::size_t>(kNumNodes) * kDeg;
constexpr std::uint64_t kInfDist = 0x3fffffffffffffffULL;

constexpr std::uint64_t splitmix64(std::uint64_t& state) noexcept {
    std::uint64_t z = (state += 0x9e3779b97f4a7c15ULL);
    z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
    z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
    return z ^ (z >> 31);
}

struct HeapItem {
    std::uint64_t dist;
    std::uint32_t node;
};

class MinHeap {
public:
    void clear() noexcept { data_.clear(); }
    bool empty() const noexcept { return data_.empty(); }

    void push(std::uint64_t dist, std::uint32_t node) {
        std::size_t i = data_.size();
        data_.push_back({dist, node});
        while (i > 0) {
            const std::size_t p = (i - 1) >> 1;
            if (data_[p].dist <= dist) break;
            data_[i] = data_[p];
            i = p;
        }
        data_[i] = {dist, node};
    }

    HeapItem pop() noexcept {
        const HeapItem top = data_.front();
        const HeapItem last = data_.back();
        data_.pop_back();
        const std::size_t n = data_.size();
        if (n > 0) {
            std::size_t i = 0;
            for (;;) {
                const std::size_t l = (i << 1) + 1;
                if (l >= n) break;
                const std::size_t r = l + 1;
                const std::size_t c = (r < n && data_[r].dist < data_[l].dist) ? r : l;
                if (last.dist <= data_[c].dist) break;
                data_[i] = data_[c];
                i = c;
            }
            data_[i] = last;
        }
        return top;
    }

private:
    std::vector<HeapItem> data_;
};

}  // namespace

int main() {
    std::vector<std::uint32_t> to(kNumEdges);
    std::vector<std::uint32_t> wt(kNumEdges);
    std::vector<std::uint64_t> dist(kNumNodes);

    std::uint64_t rng = 0x123456789abcdef0ULL;
    for (std::uint32_t u = 0; u < kNumNodes; ++u) {
        const std::size_t base = static_cast<std::size_t>(u) * kDeg;
        to[base] = (u + 1 < kNumNodes) ? (u + 1) : 0;
        wt[base] = static_cast<std::uint32_t>((splitmix64(rng) % 997ULL) + 1ULL);
        for (std::size_t k = 1; k < kDeg; ++k) {
            const std::uint64_t r1 = splitmix64(rng);
            const std::uint64_t r2 = splitmix64(rng);
            to[base + k] = static_cast<std::uint32_t>(r1 % kNumNodes);
            wt[base + k] = static_cast<std::uint32_t>((r2 % 997ULL) + 1ULL);
        }
    }

    MinHeap heap;
    std::uint64_t checksum = 0;
    std::uint64_t max_dist = 0;

    for (std::uint32_t src = 0; src < 3; ++src) {
        std::fill(dist.begin(), dist.end(), kInfDist);
        heap.clear();
        dist[src] = 0;
        heap.push(0, src);

        while (!heap.empty()) {
            const HeapItem cur = heap.pop();
            if (cur.dist > dist[cur.node]) continue;
            const std::size_t base = static_cast<std::size_t>(cur.node) * kDeg;
            for (std::size_t k = 0; k < kDeg; ++k) {
                const std::uint32_t v = to[base + k];
                const std::uint64_t nd = cur.dist + static_cast<std::uint64_t>(wt[base + k]);
                if (nd < dist[v]) {
                    dist[v] = nd;
                    heap.push(nd, v);
                }
            }
        }

        for (const std::uint64_t d : dist) {
            checksum += d;
            if (d > max_dist) max_dist = d;
        }
    }

    std::printf("RESULT=%llu %llu\n",
                static_cast<unsigned long long>(checksum),
                static_cast<unsigned long long>(max_dist));
    return 0;
}
