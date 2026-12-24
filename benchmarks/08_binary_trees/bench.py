

class Node:
    __slots__ = ("left", "right")

    def __init__(self, left, right):
        self.left = left
        self.right = right


def make_tree(depth: int):
    if depth > 0:
        d = depth - 1
        return Node(make_tree(d), make_tree(d))
    return Node(None, None)


def check_tree(node) -> int:
    left, right = node.left, node.right
    if left is None:
        return 1
    return 1 + check_tree(left) + check_tree(right)


def main() -> None:
    min_depth = 4
    max_depth = 16
    stretch_depth = max_depth + 1

    stretch = make_tree(stretch_depth)
    stretch_check = check_tree(stretch)
    del stretch

    long_lived = make_tree(max_depth)

    total_check = 0
    mt = make_tree
    ct = check_tree
    for depth in range(min_depth, max_depth + 1, 2):
        iterations = 1 << (max_depth - depth + min_depth)
        check = 0
        for _ in range(iterations):
            check += ct(mt(depth))
        total_check += check

    long_check = check_tree(long_lived)
    del long_lived

    print(f"RESULT={stretch_check}:{total_check}:{long_check}")


if __name__ == "__main__":
    main()
