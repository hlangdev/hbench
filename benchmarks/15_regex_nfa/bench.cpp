#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <cstdio>

namespace {

enum class Op : std::uint8_t {
    Char = 0,
    Range = 1,
    Any = 2,
    Split = 3,
    Jmp = 4,
    Match = 5,
};

struct Inst {
    Op op;
    std::uint8_t c1;
    std::uint8_t c2;
    std::uint8_t pad;
    std::uint16_t x;
    std::uint16_t y;
};

constexpr std::size_t kNumStates = 29;
constexpr std::uint32_t kNumLines = 400'000;
constexpr std::size_t kLineLen = 64;

// Pattern: .*(err|warn)[0-9]+:[a-z]+(dx|vk)[0-9a-f]+
constexpr std::array<Inst, kNumStates> kProg = {{
    {Op::Split, 0, 0, 0, 3, 1},
    {Op::Any, 0, 0, 0, 0, 0},
    {Op::Jmp, 0, 0, 0, 0, 0},
    {Op::Split, 0, 0, 0, 4, 8},
    {Op::Char, 'e', 0, 0, 0, 0},
    {Op::Char, 'r', 0, 0, 0, 0},
    {Op::Char, 'r', 0, 0, 0, 0},
    {Op::Jmp, 0, 0, 0, 12, 0},
    {Op::Char, 'w', 0, 0, 0, 0},
    {Op::Char, 'a', 0, 0, 0, 0},
    {Op::Char, 'r', 0, 0, 0, 0},
    {Op::Char, 'n', 0, 0, 0, 0},
    {Op::Range, '0', '9', 0, 0, 0},
    {Op::Split, 0, 0, 0, 12, 14},
    {Op::Char, ':', 0, 0, 0, 0},
    {Op::Range, 'a', 'z', 0, 0, 0},
    {Op::Split, 0, 0, 0, 15, 17},
    {Op::Split, 0, 0, 0, 18, 21},
    {Op::Char, 'd', 0, 0, 0, 0},
    {Op::Char, 'x', 0, 0, 0, 0},
    {Op::Jmp, 0, 0, 0, 23, 0},
    {Op::Char, 'v', 0, 0, 0, 0},
    {Op::Char, 'k', 0, 0, 0, 0},
    {Op::Split, 0, 0, 0, 24, 26},
    {Op::Range, '0', '9', 0, 0, 0},
    {Op::Jmp, 0, 0, 0, 27, 0},
    {Op::Range, 'a', 'f', 0, 0, 0},
    {Op::Split, 0, 0, 0, 23, 28},
    {Op::Match, 0, 0, 0, 0, 0},
}};

inline void add_state(std::array<std::uint16_t, kNumStates>& list,
                      std::uint32_t& len,
                      std::array<std::uint32_t, kNumStates>& visited,
                      std::uint32_t gen,
                      std::uint16_t pc) noexcept {
    std::array<std::uint16_t, 64> stack{};
    std::uint32_t sp = 0;
    stack[sp++] = pc;
    while (sp > 0) {
        const std::uint16_t s = stack[--sp];
        if (visited[s] == gen) continue;
        visited[s] = gen;
        const Op op = kProg[s].op;
        if (op == Op::Split) {
            stack[sp++] = kProg[s].y;
            stack[sp++] = kProg[s].x;
        } else if (op == Op::Jmp) {
            stack[sp++] = kProg[s].x;
        } else {
            list[len++] = s;
        }
    }
}

bool nfa_match(const std::array<std::uint8_t, kLineLen>& line,
               std::array<std::uint32_t, kNumStates>& visited,
               std::uint32_t& gen_io) noexcept {
    std::array<std::uint16_t, kNumStates> cur{};
    std::array<std::uint16_t, kNumStates> nxt{};
    std::uint32_t cur_len = 0;
    std::uint32_t gen = ++gen_io;
    add_state(cur, cur_len, visited, gen, 0);

    for (const std::uint8_t ch : line) {
        std::uint32_t nxt_len = 0;
        gen = ++gen_io;
        for (std::uint32_t k = 0; k < cur_len; ++k) {
            const std::uint16_t s = cur[k];
            const Inst& inst = kProg[s];
            switch (inst.op) {
                case Op::Match:
                    return true;
                case Op::Char:
                    if (ch == inst.c1) add_state(nxt, nxt_len, visited, gen, static_cast<std::uint16_t>(s + 1));
                    break;
                case Op::Range:
                    if (ch >= inst.c1 && ch <= inst.c2) {
                        add_state(nxt, nxt_len, visited, gen, static_cast<std::uint16_t>(s + 1));
                    }
                    break;
                case Op::Any:
                    add_state(nxt, nxt_len, visited, gen, static_cast<std::uint16_t>(s + 1));
                    break;
                default:
                    break;
            }
        }
        cur_len = nxt_len;
        std::copy_n(nxt.begin(), cur_len, cur.begin());
        if (cur_len == 0) return false;
    }

    for (std::uint32_t k = 0; k < cur_len; ++k) {
        if (kProg[cur[k]].op == Op::Match) return true;
    }
    return false;
}

constexpr std::uint64_t splitmix64(std::uint64_t& st) noexcept {
    const std::uint64_t s = (st += 0x9E3779B97F4A7C15ULL);
    std::uint64_t z = s;
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
    return z ^ (z >> 31);
}

}  // namespace

int main() {
    std::array<std::uint8_t, kLineLen> line{};
    std::array<std::uint32_t, kNumStates> visited{};
    std::uint32_t gen = 0;
    std::uint64_t rng = 0xCAFEBABE12345678ULL;
    std::uint64_t matches = 0;
    std::uint64_t checksum = 14695981039346656037ULL;

    constexpr char kHex[] = "0123456789abcdef";

    for (std::uint32_t idx = 0; idx < kNumLines; ++idx) {
        const std::uint64_t r0 = splitmix64(rng);
        const std::uint64_t r1 = splitmix64(rng);
        for (std::uint32_t i = 0; i < kLineLen; ++i) {
            line[i] = static_cast<std::uint8_t>('a' + ((r0 + i * 7u + idx) % 26u));
        }

        std::uint32_t pos = static_cast<std::uint32_t>(r0 & 31u);
        const std::uint32_t kind = static_cast<std::uint32_t>((r0 >> 8) & 7u);
        if (kind < 5u) {
            if ((kind & 1u) == 0) {
                line[pos++] = 'e';
                line[pos++] = 'r';
                line[pos++] = 'r';
            } else {
                line[pos++] = 'w';
                line[pos++] = 'a';
                line[pos++] = 'r';
                line[pos++] = 'n';
            }
            line[pos++] = static_cast<std::uint8_t>('0' + (r1 % 10u));
            line[pos++] = static_cast<std::uint8_t>('0' + ((r1 >> 4) % 10u));
            line[pos++] = (kind == 4u) ? '_' : ':';
            line[pos++] = 's';
            line[pos++] = 'h';
            line[pos++] = 'd';
            if ((r1 & 3u) == 0) {
                line[pos++] = 'd';
                line[pos++] = 'x';
            } else if ((r1 & 3u) == 1) {
                line[pos++] = 'v';
                line[pos++] = 'k';
            } else {
                line[pos++] = 'g';
                line[pos++] = 'l';
            }
            line[pos++] = static_cast<std::uint8_t>(kHex[(r1 >> 8) & 15u]);
            line[pos++] = static_cast<std::uint8_t>(kHex[(r1 >> 12) & 15u]);
        }

        if (nfa_match(line, visited, gen)) {
            ++matches;
            checksum = (checksum ^ static_cast<std::uint64_t>(idx)) * 1099511628211ULL;
        }
    }

    std::printf("RESULT=%llu:%llu\n",
                static_cast<unsigned long long>(matches),
                static_cast<unsigned long long>(checksum));
    return 0;
}
