#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <utility>
#include <vector>

namespace {

constexpr std::size_t kFftN = 262'144;
constexpr std::size_t kFftPasses = 12;
constexpr double kPi = 3.14159265358979323846;

void fft_inplace(std::vector<double>& re, std::vector<double>& im) {
    const std::size_t n = re.size();
    std::size_t j = 0;
    for (std::size_t i = 1; i < n; ++i) {
        std::size_t bit = n >> 1;
        while ((j & bit) != 0) {
            j ^= bit;
            bit >>= 1;
        }
        j ^= bit;
        if (i < j) {
            std::swap(re[i], re[j]);
            std::swap(im[i], im[j]);
        }
    }

    for (std::size_t len = 2; len <= n; len <<= 1) {
        const std::size_t half = len >> 1;
        const double ang = -2.0 * kPi / static_cast<double>(len);
        const double wlen_r = std::cos(ang);
        const double wlen_i = std::sin(ang);
        for (std::size_t i = 0; i < n; i += len) {
            double wr = 1.0;
            double wi = 0.0;
            for (std::size_t k = 0; k < half; ++k) {
                const std::size_t u = i + k;
                const std::size_t v = u + half;
                const double vr = re[v] * wr - im[v] * wi;
                const double vi = re[v] * wi + im[v] * wr;
                const double ur = re[u];
                const double ui = im[u];
                re[u] = ur + vr;
                im[u] = ui + vi;
                re[v] = ur - vr;
                im[v] = ui - vi;
                const double nwr = wr * wlen_r - wi * wlen_i;
                const double nwi = wr * wlen_i + wi * wlen_r;
                wr = nwr;
                wi = nwi;
            }
        }
    }
}

}  // namespace

int main() {
    std::vector<double> re(kFftN);
    std::vector<double> im(kFftN);

    double sum_r = 0.0;
    double sum_i = 0.0;
    for (std::size_t p = 0; p < kFftPasses; ++p) {
        for (std::size_t i = 0; i < kFftN; ++i) {
            const std::size_t v1 = (i * 73u + p * 31u + 19u) & 1023u;
            const std::size_t v2 = (i * 19u + p * 97u + 7u) & 1023u;
            re[i] = (static_cast<double>(v1) - 512.0) / 512.0;
            im[i] = (static_cast<double>(v2) - 512.0) / 1024.0;
        }
        fft_inplace(re, im);
        for (std::size_t i = 0; i < kFftN; i += 17u) {
            sum_r += re[i];
            sum_i += im[i];
        }
    }

    const auto qr = static_cast<std::int64_t>(sum_r * 100.0 + (sum_r < 0.0 ? -0.5 : 0.5));
    const auto qi = static_cast<std::int64_t>(sum_i * 100.0 + (sum_i < 0.0 ? -0.5 : 0.5));
    std::printf("RESULT=%lld:%lld\n", static_cast<long long>(qr), static_cast<long long>(qi));
    return 0;
}
