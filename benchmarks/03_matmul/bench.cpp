#include <cstddef>
#include <cstdio>
#include <utility>
#include <vector>

namespace {

std::pair<long long, long long> run_matmul(std::size_t n) {
    const std::size_t nn = n * n;
    std::vector<double> a(nn);
    std::vector<double> b(nn);
    std::vector<double> c(nn, 0.0);

    for (std::size_t i = 0; i < n; ++i) {
        for (std::size_t j = 0; j < n; ++j) {
            a[i * n + j] = (static_cast<double>((i * 131 + j * 17) % 1024) - 512.0) / 512.0;
            b[i * n + j] = (static_cast<double>((i * 37 + j * 97) % 1024) - 512.0) / 512.0;
        }
    }

    for (std::size_t i = 0; i < n; ++i) {
        double* ci = c.data() + i * n;
        for (std::size_t k = 0; k < n; ++k) {
            const double aik = a[i * n + k];
            const double* bk = b.data() + k * n;
            for (std::size_t j = 0; j < n; ++j) {
                ci[j] += aik * bk[j];
            }
        }
    }

    double trace = 0.0;
    for (std::size_t i = 0; i < n; ++i) {
        trace += c[i * n + i];
    }
    double sample = 0.0;
    for (std::size_t idx = 0; idx < nn; idx += 7) {
        sample += c[idx];
    }

    const auto tr = static_cast<long long>(trace * 1'000'000.0 + (trace < 0.0 ? -0.5 : 0.5));
    const auto sp = static_cast<long long>(sample * 1'000'000.0 + (sample < 0.0 ? -0.5 : 0.5));
    return {tr, sp};
}

}  // namespace

int main() {
    const auto [tr, sp] = run_matmul(512);
    std::printf("RESULT=%lld:%lld\n", tr, sp);
    return 0;
}
