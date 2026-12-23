#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdio>

namespace {

struct Vec3 {
    double x;
    double y;
    double z;
};

struct Body {
    Vec3 pos;
    Vec3 vel;
    double mass;
};

template <std::size_t N>
void advance(std::array<Body, N>& bodies, double dt) {
    for (std::size_t i = 0; i < N; ++i) {
        Body bi = bodies[i];
        for (std::size_t j = i + 1; j < N; ++j) {
            Body bj = bodies[j];
            const double dx = bi.pos.x - bj.pos.x;
            const double dy = bi.pos.y - bj.pos.y;
            const double dz = bi.pos.z - bj.pos.z;
            const double dist2 = dx * dx + dy * dy + dz * dz;
            const double dist = std::sqrt(dist2);
            const double mag = dt / (dist2 * dist);
            const double mj = bj.mass * mag;
            const double mi = bi.mass * mag;
            bi.vel.x -= dx * mj;
            bi.vel.y -= dy * mj;
            bi.vel.z -= dz * mj;
            bj.vel.x += dx * mi;
            bj.vel.y += dy * mi;
            bj.vel.z += dz * mi;
            bodies[j] = bj;
        }
        bodies[i] = bi;
    }
    for (auto& b : bodies) {
        b.pos.x += b.vel.x * dt;
        b.pos.y += b.vel.y * dt;
        b.pos.z += b.vel.z * dt;
    }
}

template <std::size_t N>
double energy(const std::array<Body, N>& bodies) {
    double e = 0.0;
    for (std::size_t i = 0; i < N; ++i) {
        const Body& bi = bodies[i];
        e += 0.5 * bi.mass * (bi.vel.x * bi.vel.x + bi.vel.y * bi.vel.y + bi.vel.z * bi.vel.z);
        for (std::size_t j = i + 1; j < N; ++j) {
            const Body& bj = bodies[j];
            const double dx = bi.pos.x - bj.pos.x;
            const double dy = bi.pos.y - bj.pos.y;
            const double dz = bi.pos.z - bj.pos.z;
            e -= (bi.mass * bj.mass) / std::sqrt(dx * dx + dy * dy + dz * dz);
        }
    }
    return e;
}

}  // namespace

int main() {
    constexpr double kPi = 3.141592653589793;
    constexpr double kSolar = 4.0 * kPi * kPi;
    constexpr double kDays = 365.24;

    std::array<Body, 5> bodies = {{
        {{0.0, 0.0, 0.0}, {0.0, 0.0, 0.0}, kSolar},
        {{4.8414314424647209, -1.16032004402742839, -0.103622044471123109},
         {0.00166007664274403694 * kDays, 0.00769901118419740425 * kDays, -0.0000690460016972063023 * kDays},
         0.000954791938424326609 * kSolar},
        {{8.34336671824457987, 4.12479856412430479, -0.403523417114321381},
         {-0.00276742510726862411 * kDays, 0.00499852801234917238 * kDays, 0.0000230417297573763929 * kDays},
         0.000285885980666130812 * kSolar},
        {{12.894369562139131, -15.1111514016986312, -0.223307578892655734},
         {0.00296460137564761618 * kDays, 0.0023784717395948095 * kDays, -0.0000296589568540237556 * kDays},
         0.0000436624404335156298 * kSolar},
        {{15.3796971148509165, -25.9193146099879641, 0.179258772950371181},
         {0.00268067772490389322 * kDays, 0.00162824170038242295 * kDays, -0.000095159225451971587 * kDays},
         0.0000515138902046611451 * kSolar},
    }};

    double px = 0.0;
    double py = 0.0;
    double pz = 0.0;
    for (const auto& b : bodies) {
        px += b.vel.x * b.mass;
        py += b.vel.y * b.mass;
        pz += b.vel.z * b.mass;
    }
    bodies[0].vel.x = -px / kSolar;
    bodies[0].vel.y = -py / kSolar;
    bodies[0].vel.z = -pz / kSolar;

    for (std::int64_t step = 0; step < 20'000'000; ++step) {
        advance(bodies, 0.01);
    }

    const double e = energy(bodies);
    const auto scaled = static_cast<long long>(e * 1'000'000'000.0 + (e < 0.0 ? -0.5 : 0.5));
    std::printf("RESULT=%lld\n", scaled);
    return 0;
}
