#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <limits>
#include <optional>
#include <utility>
#include <vector>

namespace {

constexpr std::uint64_t mix64(std::uint64_t x) noexcept {
    x += 0x9E3779B97F4A7C15ULL;
    x = (x ^ (x >> 30)) * 0xBF58476D1CE4E5B9ULL;
    x = (x ^ (x >> 27)) * 0x94D049BB133111EBULL;
    return x ^ (x >> 31);
}

class HashMap {
public:
    explicit HashMap(std::size_t initial_cap = 16)
        : keys_(initial_cap), vals_(initial_cap), states_(initial_cap, 0), cap_(initial_cap) {}

    void put(std::uint64_t key, std::uint64_t val) {
        if ((used_ + 1) * 10 >= cap_ * 7) {
            const std::size_t next_cap = (count_ * 2 < cap_) ? cap_ : (cap_ * 2);
            rehash(next_cap);
        }
        const std::size_t mask = cap_ - 1;
        std::size_t idx = static_cast<std::size_t>(mix64(key) & mask);
        constexpr std::size_t kNoTomb = std::numeric_limits<std::size_t>::max();
        std::size_t first_tomb = kNoTomb;

        for (;;) {
            const std::uint8_t st = states_[idx];
            if (st == 0) {
                const std::size_t target = (first_tomb != kNoTomb) ? first_tomb : idx;
                if (first_tomb == kNoTomb) ++used_;
                keys_[target] = key;
                vals_[target] = val;
                states_[target] = 1;
                ++count_;
                return;
            }
            if (st == 1 && keys_[idx] == key) {
                vals_[idx] = val;
                return;
            }
            if (st == 2 && first_tomb == kNoTomb) {
                first_tomb = idx;
            }
            idx = (idx + 1) & mask;
        }
    }

    std::optional<std::uint64_t> get(std::uint64_t key) const noexcept {
        const std::size_t mask = cap_ - 1;
        std::size_t idx = static_cast<std::size_t>(mix64(key) & mask);
        for (;;) {
            const std::uint8_t st = states_[idx];
            if (st == 0) return std::nullopt;
            if (st == 1 && keys_[idx] == key) return vals_[idx];
            idx = (idx + 1) & mask;
        }
    }

    bool erase(std::uint64_t key) noexcept {
        const std::size_t mask = cap_ - 1;
        std::size_t idx = static_cast<std::size_t>(mix64(key) & mask);
        for (;;) {
            const std::uint8_t st = states_[idx];
            if (st == 0) return false;
            if (st == 1 && keys_[idx] == key) {
                states_[idx] = 2;
                --count_;
                return true;
            }
            idx = (idx + 1) & mask;
        }
    }

    std::size_t size() const noexcept { return count_; }

private:
    void rehash(std::size_t new_cap) {
        auto old_keys = std::move(keys_);
        auto old_vals = std::move(vals_);
        auto old_states = std::move(states_);
        const std::size_t old_cap = cap_;

        keys_.assign(new_cap, 0);
        vals_.assign(new_cap, 0);
        states_.assign(new_cap, 0);
        cap_ = new_cap;
        count_ = 0;
        used_ = 0;

        for (std::size_t i = 0; i < old_cap; ++i) {
            if (old_states[i] == 1) {
                put(old_keys[i], old_vals[i]);
            }
        }
    }

    std::vector<std::uint64_t> keys_;
    std::vector<std::uint64_t> vals_;
    std::vector<std::uint8_t> states_;
    std::size_t cap_ = 0;
    std::size_t count_ = 0;
    std::size_t used_ = 0;
};

}  // namespace

int main() {
    HashMap map(16);

    for (std::uint64_t i = 0; i < 1'500'000ULL; ++i) {
        map.put(mix64(i + 1ULL), i * 3ULL + 7ULL);
    }
    for (std::uint64_t i = 0; i < 500'000ULL; ++i) {
        map.erase(mix64(i + 1ULL));
    }
    for (std::uint64_t i = 1'500'000ULL; i < 2'000'000ULL; ++i) {
        map.put(mix64(i + 1ULL), i * 3ULL + 7ULL);
    }

    std::uint64_t found = 0;
    std::uint64_t vsum = 0;
    for (std::uint64_t i = 0; i < 2'000'000ULL; ++i) {
        if (const auto val = map.get(mix64(i + 1ULL))) {
            ++found;
            vsum += *val;
        }
    }

    std::printf("RESULT=%llu:%llu:%llu\n",
                static_cast<unsigned long long>(map.size()),
                static_cast<unsigned long long>(found),
                static_cast<unsigned long long>(vsum));
    return 0;
}
