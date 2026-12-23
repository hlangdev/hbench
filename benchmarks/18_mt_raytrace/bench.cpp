#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <optional>
#include <thread>
#include <vector>

namespace {

constexpr int kWidth = 1024;
constexpr int kHeight = 1024;
constexpr int kAa = 4;
constexpr int kThreads = 16;

struct Vec3 {
    double x;
    double y;
    double z;

    constexpr Vec3 operator+(Vec3 o) const noexcept { return {x + o.x, y + o.y, z + o.z}; }
    constexpr Vec3 operator-(Vec3 o) const noexcept { return {x - o.x, y - o.y, z - o.z}; }
    constexpr Vec3 operator*(double s) const noexcept { return {x * s, y * s, z * s}; }
};

constexpr double dot(Vec3 a, Vec3 b) noexcept {
    return a.x * b.x + a.y * b.y + a.z * b.z;
}

inline Vec3 normalize(Vec3 a) noexcept {
    return a * (1.0 / std::sqrt(dot(a, a)));
}

struct Sphere {
    Vec3 center;
    double radius;
    Vec3 color;
    double refl;
};

struct Hit {
    double t;
    Vec3 normal;
    Vec3 color;
    double refl;
};

constexpr std::array<Sphere, 6> kSpheres = {{
    {{0.0, 0.0, -4.5}, 1.0, {0.90, 0.25, 0.20}, 0.35},
    {{-2.1, -0.2, -5.2}, 0.8, {0.20, 0.85, 0.30}, 0.25},
    {{2.0, 0.1, -5.0}, 0.9, {0.20, 0.45, 0.95}, 0.45},
    {{-0.8, 1.2, -6.2}, 0.7, {0.95, 0.85, 0.20}, 0.30},
    {{1.1, -0.4, -3.2}, 0.45, {0.85, 0.30, 0.90}, 0.50},
    {{-1.2, -0.55, -3.4}, 0.35, {0.25, 0.90, 0.90}, 0.40},
}};

std::optional<Hit> intersect_scene(Vec3 ro, Vec3 rd) noexcept {
    double best_t = 1e30;
    std::optional<Hit> hit;

    for (const auto& sp : kSpheres) {
        const Vec3 oc = ro - sp.center;
        const double b = dot(oc, rd);
        const double c = dot(oc, oc) - sp.radius * sp.radius;
        const double disc = b * b - c;
        if (disc > 0.0) {
            const double s = std::sqrt(disc);
            double t = -b - s;
            if (t < 1e-4) t = -b + s;
            if (t > 1e-4 && t < best_t) {
                best_t = t;
                const Vec3 p = ro + rd * t;
                hit = Hit{t, (p - sp.center) * (1.0 / sp.radius), sp.color, sp.refl};
            }
        }
    }

    if (rd.y < -1e-6 || rd.y > 1e-6) {
        const double t = (-1.0 - ro.y) / rd.y;
        if (t > 1e-4 && t < best_t) {
            best_t = t;
            const Vec3 p = ro + rd * t;
            const int cx = static_cast<int>(std::floor(p.x * 1.5));
            const int cz = static_cast<int>(std::floor(p.z * 1.5));
            const bool chk = ((cx + cz) & 1) != 0;
            hit = Hit{t, {0.0, 1.0, 0.0}, chk ? Vec3{0.85, 0.85, 0.85} : Vec3{0.20, 0.22, 0.26}, 0.20};
        }
    }

    return hit;
}

bool in_shadow(Vec3 p, Vec3 ldir, double max_d) noexcept {
    for (const auto& sp : kSpheres) {
        const Vec3 oc = p - sp.center;
        const double b = dot(oc, ldir);
        const double c = dot(oc, oc) - sp.radius * sp.radius;
        const double disc = b * b - c;
        if (disc > 0.0) {
            const double s = std::sqrt(disc);
            const double t = -b - s;
            if (t > 1e-4 && t < max_d) return true;
        }
    }
    return false;
}

Vec3 trace_ray(Vec3 ro, Vec3 rd) noexcept {
    constexpr Vec3 kLightPos = {4.0, 6.0, -1.0};
    Vec3 accum = {0.0, 0.0, 0.0};
    double weight = 1.0;

    for (int bounce = 0; bounce < 4; ++bounce) {
        const auto hit = intersect_scene(ro, rd);
        if (!hit) {
            const double sky = 0.5 * (rd.y + 1.0);
            const Vec3 bg = {0.15 + 0.35 * sky, 0.25 + 0.45 * sky, 0.45 + 0.50 * sky};
            accum = accum + bg * weight;
            break;
        }

        const Vec3 p = ro + rd * hit->t;
        const Vec3 to_l = kLightPos - p;
        const double ldist = std::sqrt(dot(to_l, to_l));
        const Vec3 ldir = to_l * (1.0 / ldist);

        double diff = 0.0;
        double spec = 0.0;
        if (!in_shadow(p + hit->normal * 1e-4, ldir, ldist)) {
            const double ndl = dot(hit->normal, ldir);
            if (ndl > 0.0) {
                diff = ndl;
                const Vec3 hvec = normalize(ldir - rd);
                const double ndh = dot(hit->normal, hvec);
                if (ndh > 0.0) {
                    const double p2 = ndh * ndh;
                    const double p4 = p2 * p2;
                    const double p8 = p4 * p4;
                    const double p16 = p8 * p8;
                    spec = p16 * p16 * 0.6;
                }
            }
        }

        const double shade = 0.14 + 0.86 * diff;
        const Vec3 local_c = {
            hit->color.x * shade + spec,
            hit->color.y * shade + spec,
            hit->color.z * shade + spec,
        };
        accum = accum + local_c * (weight * (1.0 - hit->refl));
        weight *= hit->refl;
        if (weight < 0.01) break;

        const double rdn = dot(rd, hit->normal);
        rd = normalize(rd - hit->normal * (2.0 * rdn));
        ro = p + hit->normal * 1e-4;
    }

    return accum;
}

void worker(int tid, double* row_r, double* row_g, double* row_b) {
    constexpr Vec3 kCam = {0.0, 0.35, 1.2};
    constexpr double kInvAa = 1.0 / static_cast<double>(kAa * kAa);

    for (int y = tid; y < kHeight; y += kThreads) {
        double rr = 0.0;
        double rg = 0.0;
        double rb = 0.0;
        for (int x = 0; x < kWidth; ++x) {
            double pr = 0.0;
            double pg = 0.0;
            double pb = 0.0;
            for (int sy = 0; sy < kAa; ++sy) {
                const double v =
                    1.0 - 2.0 * (static_cast<double>(y) + (static_cast<double>(sy) + 0.5) / static_cast<double>(kAa)) /
                              static_cast<double>(kHeight);
                for (int sx = 0; sx < kAa; ++sx) {
                    const double u =
                        2.0 * (static_cast<double>(x) + (static_cast<double>(sx) + 0.5) / static_cast<double>(kAa)) /
                            static_cast<double>(kWidth) -
                        1.0;
                    const Vec3 rd = normalize({u, v, -1.6});
                    const Vec3 c = trace_ray(kCam, rd);
                    pr += std::clamp(c.x, 0.0, 1.0);
                    pg += std::clamp(c.y, 0.0, 1.0);
                    pb += std::clamp(c.z, 0.0, 1.0);
                }
            }
            rr += pr * kInvAa;
            rg += pg * kInvAa;
            rb += pb * kInvAa;
        }
        row_r[y] = rr;
        row_g[y] = rg;
        row_b[y] = rb;
    }
}

}  // namespace

int main() {
    std::vector<double> rr(kHeight);
    std::vector<double> rg(kHeight);
    std::vector<double> rb(kHeight);

    std::vector<std::thread> threads;
    threads.reserve(kThreads);
    for (int t = 0; t < kThreads; ++t) {
        threads.emplace_back(worker, t, rr.data(), rg.data(), rb.data());
    }
    for (auto& th : threads) {
        th.join();
    }

    double sum_r = 0.0;
    double sum_g = 0.0;
    double sum_b = 0.0;
    for (int y = 0; y < kHeight; ++y) {
        sum_r += rr[y];
        sum_g += rg[y];
        sum_b += rb[y];
    }

    const auto qr = static_cast<long long>(sum_r * 100.0 + 0.5);
    const auto qg = static_cast<long long>(sum_g * 100.0 + 0.5);
    const auto qb = static_cast<long long>(sum_b * 100.0 + 0.5);
    std::printf("RESULT=%lld:%lld:%lld\n", qr, qg, qb);
    return 0;
}
