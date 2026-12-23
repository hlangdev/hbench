#include <cstddef>
#include <cstdio>
#include <thread>
#include <vector>

namespace {

constexpr std::size_t kMatN = 1024;
constexpr std::size_t kThreads = 16;

void worker(std::size_t r0, std::size_t r1, const double* a, const double* b, double* c) {
    for (std::size_t i = r0; i < r1; ++i) {
        double* ci = c + i * kMatN;
        for (std::size_t j = 0; j < kMatN; ++j) {
            ci[j] = 0.0;
        }
        const double* ai = a + i * kMatN;
        for (std::size_t k = 0; k < kMatN; ++k) {
            const double aik = ai[k];
            const double* bk = b + k * kMatN;
            for (std::size_t j = 0; j < kMatN; ++j) {
                ci[j] += aik * bk[j];
            }
        }
    }
}

}  // namespace

int main() {
    constexpr std::size_t kNN = kMatN * kMatN;
    std::vector<double> a(kNN);
    std::vector<double> b(kNN);
    std::vector<double> c(kNN);

    for (std::size_t i = 0; i < kMatN; ++i) {
        for (std::size_t j = 0; j < kMatN; ++j) {
            a[i * kMatN + j] = (static_cast<double>((i * 131 + j * 17) % 1024) - 512.0) / 512.0;
            b[i * kMatN + j] = (static_cast<double>((i * 37 + j * 97) % 1024) - 512.0) / 512.0;
        }
    }

    std::vector<std::thread> threads;
    threads.reserve(kThreads);
    constexpr std::size_t kRowsPer = kMatN / kThreads;
    for (std::size_t t = 0; t < kThreads; ++t) {
        const std::size_t r0 = t * kRowsPer;
        threads.emplace_back(worker, r0, r0 + kRowsPer, a.data(), b.data(), c.data());
    }
    for (auto& th : threads) {
        th.join();
    }

    double trace = 0.0;
    for (std::size_t i = 0; i < kMatN; ++i) {
        trace += c[i * kMatN + i];
    }
    double sample = 0.0;
    for (std::size_t idx = 0; idx < kNN; idx += 7) {
        sample += c[idx];
    }

    const auto tr = static_cast<long long>(trace * 1'000'000.0 + (trace < 0.0 ? -0.5 : 0.5));
    const auto sp = static_cast<long long>(sample * 1'000'000.0 + (sample < 0.0 ? -0.5 : 0.5));
    std::printf("RESULT=%lld:%lld\n", tr, sp);
    return 0;
}
