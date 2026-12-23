#include <array>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <functional>
#include <thread>
#include <vector>

namespace {

constexpr std::size_t kWidth = 4096;
constexpr std::size_t kHeight = 4096;
constexpr int kMaxIter = 256;
constexpr std::size_t kThreads = 16;

struct WorkerResult {
    std::uint64_t inside = 0;
    std::uint64_t iters = 0;
    std::uint64_t hash = 0;
};

void worker(std::size_t tid, std::uint8_t* img, WorkerResult& out) {
    constexpr std::size_t kRowBytes = kWidth >> 3;
    constexpr double kInvW = 2.0 / static_cast<double>(kWidth);
    constexpr double kInvH = 2.0 / static_cast<double>(kHeight);

    std::uint64_t inside = 0;
    std::uint64_t total_iters = 0;
    std::uint64_t xor_hash = 0;

    for (std::size_t y = tid; y < kHeight; y += kThreads) {
        const double ci = static_cast<double>(y) * kInvH - 1.0;
        std::uint8_t* row = img + y * kRowBytes;
        std::uint8_t byte_acc = 0;
        std::uint64_t rh = 14695981039346656037ULL ^ (static_cast<std::uint64_t>(y + 1) * 0x9E3779B97F4A7C15ULL);
        for (std::size_t x = 0; x < kWidth; ++x) {
            const double cr = static_cast<double>(x) * kInvW - 1.5;
            double zr = 0.0;
            double zi = 0.0;
            int iter = 0;
            while (iter < kMaxIter) {
                const double zr2 = zr * zr;
                const double zi2 = zi * zi;
                if (zr2 + zi2 > 4.0) break;
                zi = 2.0 * zr * zi + ci;
                zr = zr2 - zi2 + cr;
                ++iter;
            }
            total_iters += static_cast<std::uint64_t>(iter);
            byte_acc <<= 1;
            if (iter == kMaxIter) {
                byte_acc |= 1u;
                ++inside;
            }
            if ((x & 7u) == 7u) {
                row[x >> 3] = byte_acc;
                rh = (rh ^ static_cast<std::uint64_t>(byte_acc)) * 1099511628211ULL;
                byte_acc = 0;
            }
        }
        xor_hash ^= rh;
    }

    out.inside = inside;
    out.iters = total_iters;
    out.hash = xor_hash;
}

}  // namespace

int main() {
    std::vector<std::uint8_t> img((kWidth >> 3) * kHeight);
    std::array<WorkerResult, kThreads> results{};
    std::vector<std::thread> threads;
    threads.reserve(kThreads);

    for (std::size_t t = 0; t < kThreads; ++t) {
        threads.emplace_back(worker, t, img.data(), std::ref(results[t]));
    }

    std::uint64_t inside = 0;
    std::uint64_t iters = 0;
    std::uint64_t hash = 0;
    for (std::size_t t = 0; t < kThreads; ++t) {
        threads[t].join();
        inside += results[t].inside;
        iters += results[t].iters;
        hash ^= results[t].hash;
    }

    std::printf("RESULT=%llu:%llu:%llu\n",
                static_cast<unsigned long long>(inside),
                static_cast<unsigned long long>(iters),
                static_cast<unsigned long long>(hash));
    return 0;
}
