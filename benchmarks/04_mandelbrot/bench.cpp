#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <utility>
#include <vector>

namespace {

std::pair<std::uint64_t, std::uint64_t> run_mandelbrot(std::size_t w, std::size_t h, int max_iter) {
    const std::size_t row_bytes = w >> 3;
    std::vector<std::uint8_t> img(row_bytes * h, 0);

    std::uint64_t inside = 0;
    const double inv_w = 2.0 / static_cast<double>(w);
    const double inv_h = 2.0 / static_cast<double>(h);

    for (std::size_t y = 0; y < h; ++y) {
        const double ci = static_cast<double>(y) * inv_h - 1.0;
        std::uint8_t* row = img.data() + y * row_bytes;
        std::uint8_t byte_acc = 0;
        for (std::size_t x = 0; x < w; ++x) {
            const double cr = static_cast<double>(x) * inv_w - 1.5;
            double zr = 0.0;
            double zi = 0.0;
            int iter = 0;
            while (iter < max_iter) {
                const double zr2 = zr * zr;
                const double zi2 = zi * zi;
                if (zr2 + zi2 > 4.0) break;
                zi = 2.0 * zr * zi + ci;
                zr = zr2 - zi2 + cr;
                ++iter;
            }
            byte_acc <<= 1;
            if (iter == max_iter) {
                byte_acc |= 1u;
                ++inside;
            }
            if ((x & 7u) == 7u) {
                row[x >> 3] = byte_acc;
                byte_acc = 0;
            }
        }
    }

    std::uint64_t hash = 14695981039346656037ULL;
    for (const std::uint8_t b : img) {
        hash = (hash ^ static_cast<std::uint64_t>(b)) * 1099511628211ULL;
    }

    return {inside, hash};
}

}  // namespace

int main() {
    const auto [inside, hash] = run_mandelbrot(2048, 2048, 256);
    std::printf("RESULT=%llu:%llu\n",
                static_cast<unsigned long long>(inside),
                static_cast<unsigned long long>(hash));
    return 0;
}
