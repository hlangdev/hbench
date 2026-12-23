#include <cstdint>
#include <cstdio>
#include <memory>

namespace {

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

}  // namespace

int main() {
    constexpr int kMinDepth = 4;
    constexpr int kMaxDepth = 16;
    constexpr int kStretchDepth = kMaxDepth + 1;

    std::int64_t stretch_check = 0;
    {
        const auto stretch = make_tree(kStretchDepth);
        stretch_check = check_tree(*stretch);
    }

    const auto long_lived = make_tree(kMaxDepth);

    std::int64_t total_check = 0;
    for (int depth = kMinDepth; depth <= kMaxDepth; depth += 2) {
        const int iterations = 1 << (kMaxDepth - depth + kMinDepth);
        std::int64_t check = 0;
        for (int i = 0; i < iterations; ++i) {
            const auto tree = make_tree(depth);
            check += check_tree(*tree);
        }
        total_check += check;
    }

    const std::int64_t long_check = check_tree(*long_lived);

    std::printf("RESULT=%lld:%lld:%lld\n",
                static_cast<long long>(stretch_check),
                static_cast<long long>(total_check),
                static_cast<long long>(long_check));
    return 0;
}
