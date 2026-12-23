#include <array>
#include <cstdint>
#include <cstdio>
#include <functional>
#include <memory>
#include <thread>
#include <vector>

namespace {

constexpr int kMinDepth = 4;
constexpr int kMaxDepth = 16;
constexpr int kRounds = 2;
constexpr int kThreads = 16;

struct Node {
    std::unique_ptr<Node> left;
    std::unique_ptr<Node> right;
};

std::unique_ptr<Node> make_tree(int depth) {
    auto node = std::make_unique<Node>();
    if (depth > 0) {
        node->left = make_tree(depth - 1);
        node->right = make_tree(depth - 1);
    }
    return node;
}

std::int64_t check_tree(const Node& node) {
    if (!node.left) return 1;
    return 1 + check_tree(*node.left) + check_tree(*node.right);
}

void worker(std::int64_t& out_sum) {
    std::int64_t sum = 0;
    for (int r = 0; r < kRounds; ++r) {
        for (int depth = kMinDepth; depth <= kMaxDepth; depth += 2) {
            const int iters = (1 << (kMaxDepth - depth + kMinDepth)) / kThreads;
            for (int i = 0; i < iters; ++i) {
                const auto tree = make_tree(depth);
                sum += check_tree(*tree);
            }
        }
    }
    out_sum = sum;
}

}  // namespace

int main() {
    constexpr int kStretchDepth = kMaxDepth + 1;
    std::int64_t stretch_check = 0;
    {
        const auto stretch = make_tree(kStretchDepth);
        stretch_check = check_tree(*stretch);
    }

    const auto long_lived = make_tree(kMaxDepth);

    std::array<std::int64_t, kThreads> sums{};
    std::vector<std::thread> threads;
    threads.reserve(kThreads);
    for (int t = 0; t < kThreads; ++t) {
        threads.emplace_back(worker, std::ref(sums[t]));
    }

    std::int64_t total_check = 0;
    for (int t = 0; t < kThreads; ++t) {
        threads[t].join();
        total_check += sums[t];
    }

    const std::int64_t long_check = check_tree(*long_lived);

    std::printf("RESULT=%lld:%lld:%lld\n",
                static_cast<long long>(stretch_check),
                static_cast<long long>(total_check),
                static_cast<long long>(long_check));
    return 0;
}
